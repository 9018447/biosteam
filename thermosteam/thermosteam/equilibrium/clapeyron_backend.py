# -*- coding: utf-8 -*-
"""
Clapeyron.jl backend for thermosteam via pyclapeyron.

This module wraps pyclapeyron to provide thermodynamic calculations
(bubble/dew point, flash, activity/fugacity coefficients, properties)
while preserving thermosteam's API contracts.
"""
import numpy as np
from warnings import warn

_cl = None  # Lazy-loaded pyclapeyron module

def _import_clapeyron():
    global _cl
    if _cl is None:
        try:
            import pyclapeyron as _cl_mod
            _cl = _cl_mod
        except ImportError:
            raise ImportError(
                "pyclapeyron is required for the Clapeyron backend. "
                "Install it with: pip install pyclapeyron"
            )
    return _cl

# Model name mapping: thermosteam/pkg names → pyclapeyron function names
_MODEL_MAP = {
    # Cubic EOS
    'PR': 'PR',
    'Peng Robinson': 'PR',
    'Peng-Robinson': 'PR',
    'SRK': 'SRK',
    'RK': 'RK',
    'vdW': 'vdW',
    'PR78': 'PR78',
    'PRSV': 'PRSV',
    'PRSV2': 'PRSV2',
    # SAFT
    'PCSAFT': 'PCSAFT',
    'PC-SAFT': 'PCSAFT',
    'SAFTgammaMie': 'SAFTgammaMie',
    'SAFT-VR-Mie': 'SAFTVRMie',
    'CPA': 'CPA',
    'softSAFT': 'softSAFT',
    # Activity coefficient models
    'NRTL': 'NRTL',
    'Wilson': 'Wilson',
    'UNIQUAC': 'UNIQUAC',
    'UNIFAC': 'UNIFAC',
    'DortmundUNIFAC': 'UNIFAC',
    'COSMOSAC': 'COSMOSAC02',
    'COSMO-SAC': 'COSMOSAC02',
    'VanLaar': 'VanLaar',
    'Margules': 'Margules',
    'FH': 'FH',
}

# Map Dortmund UNIFAC subgroup IDs to Clapeyron group names
# thermosteam uses numerical IDs; Clapeyron uses string names
_DORTMUND_ID_TO_NAME = {}
_UNIFAC_ID_TO_NAME = {}


def _build_group_name_maps():
    """Build ID→name maps from thermosteam's subgroup databases."""
    from .unifac import DOUFSG, UFSG
    global _DORTMUND_ID_TO_NAME, _UNIFAC_ID_TO_NAME
    if not _DORTMUND_ID_TO_NAME:
        for gid, subgroup in DOUFSG.items():
            _DORTMUND_ID_TO_NAME[gid] = subgroup.group
    if not _UNIFAC_ID_TO_NAME:
        for gid, subgroup in UFSG.items():
            _UNIFAC_ID_TO_NAME[gid] = subgroup.group


def _chemical_to_clapeyron_name(chemical):
    """Convert a thermosteam Chemical to a Clapeyron-recognizable identifier."""
    # Prefer common name (Clapeyron uses lowercase names, not CAS)
    name = chemical.common_name or chemical.iupac_name
    if name:
        return name.lower()
    # Fall back to ID
    return chemical.ID.lower()


def _chemicals_to_group_dict(chemicals, group_type='Dortmund'):
    """Convert thermosteam Chemical group counts to pyclapeyron GC format.

    Returns list of tuples: [("component_name", {"group1": n1, ...}), ...]
    """
    _build_group_name_maps()

    if group_type == 'Dortmund':
        id_to_name = _DORTMUND_ID_TO_NAME
        attr = 'Dortmund'
    elif group_type == 'UNIFAC':
        id_to_name = _UNIFAC_ID_TO_NAME
        attr = 'UNIFAC'
    elif group_type == 'NIST':
        from .unifac import NISTUFSG
        id_to_name = {gid: sg.group for gid, sg in NISTUFSG.items()}
        attr = 'NIST'
    else:
        raise ValueError(f"Unknown group type: {group_type}")

    components = []
    for chem in chemicals:
        gc = getattr(chem, attr, None)
        if gc:
            group_dict = {}
            for gid, count in gc.items():
                name = id_to_name.get(gid)
                if name:
                    group_dict[name] = int(count)
            if group_dict:
                name = _chemical_to_clapeyron_name(chem)
                components.append((name, group_dict))
            else:
                warn(f"Chemical {chem.ID} has no recognized {group_type} groups",
                     RuntimeWarning, stacklevel=3)
                components.append(_chemical_to_clapeyron_name(chem))
        else:
            components.append(_chemical_to_clapeyron_name(chem))
    return components


def _chemicals_to_userlocations(chemicals):
    """Build userlocations dict from thermosteam Chemical data for custom chemicals."""
    Tc, Pc, Vc, omega, Mw = [], [], [], [], []
    for chem in chemicals:
        Tc.append(chem.Tc)
        Pc.append(chem.Pc)
        Vc.append(chem.Vc or 0.0)
        omega.append(chem.omega or 0.0)
        Mw.append(chem.MW)
    return {
        'Tc': np.array(Tc, dtype=float),
        'Pc': np.array(Pc, dtype=float),
        'Vc': np.array(Vc, dtype=float),
        'omega': np.array(omega, dtype=float),
        'Mw': np.array(Mw, dtype=float),
    }


class ClapeyronBackend:
    """Wraps pyclapeyron to provide Clapeyron.jl thermodynamic calculations.

    Parameters
    ----------
    chemicals : CompiledChemicals
        thermosteam chemical objects.
    model_name : str
        Clapeyron model name: 'PR', 'SRK', 'PCSAFT', 'NRTL', 'Wilson',
        'UNIFAC', 'DortmundUNIFAC', 'COSMOSAC', etc.
    model_kwargs : dict, optional
        Extra kwargs passed to model constructor.
    """

    _model_cache = {}  # (chemicals_key, model_name) → model

    def __init__(self, chemicals, model_name='PR', model_kwargs=None):
        self.chemicals = tuple(chemicals)
        self.model_name = model_name
        self.model_kwargs = model_kwargs or {}
        self._model = None
        self._cl = None
        self._validate_params()

    def _validate_params(self):
        """Validate model parameters and warn about missing ones."""
        from .model_params import validate_params, describe_model_params
        result = validate_params(
            self.model_name, self.model_kwargs, self.chemicals
        )
        if not result.valid:
            warn(
                f"Missing parameters for {self.model_name} model:\n{result}\n"
                f"Use ClapeyronBackend.describe_params('{self.model_name}') for details.",
                RuntimeWarning, stacklevel=3,
            )

    @staticmethod
    def describe_params(model_name):
        """Return parameter requirements for a model.

        Parameters
        ----------
        model_name : str
            Name of the thermodynamic model (e.g., 'NRTL', 'PR', 'COSMOSAC').

        Returns
        -------
        str
            Formatted description of required and optional parameters.
        """
        from .model_params import describe_model_params
        return describe_model_params(model_name)

    def _get_cl(self):
        if self._cl is None:
            self._cl = _import_clapeyron()
        return self._cl

    @property
    def model(self):
        """Lazily create and cache the Clapeyron model."""
        if self._model is None:
            self._model = self._build_model()
        return self._model

    def _build_model(self):
        """Construct the Clapeyron model from thermosteam chemicals."""
        cl = self._get_cl()
        key = (self.chemicals, self.model_name)
        if key in self._model_cache:
            return self._model_cache[key]

        model_fn_name = _MODEL_MAP.get(self.model_name, self.model_name)
        model_fn = getattr(cl, model_fn_name, None)
        if model_fn is None:
            raise ValueError(
                f"Unknown Clapeyron model: '{self.model_name}'. "
                f"Available: {list(_MODEL_MAP.keys())}"
            )

        # COSMO-SAC: use FastSigma for sigma profile estimation,
        # fall back to pyclapeyron's built-in database if FastSigma unavailable
        cosmo_models = ('COSMOSAC', 'COSMO-SAC', 'COSMOSAC02', 'COSMOSAC10', 'COSMOSACdsp')
        if self.model_name in cosmo_models:
            components = [_chemical_to_clapeyron_name(c) for c in self.chemicals]
            # Primary: FastSigma sigma profiles
            from .fast_sigma import estimate_sigma_profiles, write_cosmosac_csv
            try:
                profiles = estimate_sigma_profiles(self.chemicals)
                csv_path = write_cosmosac_csv(profiles)
                model = model_fn(components, userlocations=[csv_path], **self.model_kwargs)
                self._model_cache[key] = model
                return model
            except Exception:
                pass
            # Fallback: pyclapeyron's built-in COSMO-SAC database
            warn("FastSigma unavailable, falling back to pyclapeyron built-in COSMO-SAC database",
                 RuntimeWarning, stacklevel=3)
            model = model_fn(components, **self.model_kwargs)
            self._model_cache[key] = model
            return model

        is_gc_model = self.model_name in (
            'UNIFAC', 'DortmundUNIFAC', 'NIST',
            'NRTL', 'Wilson', 'UNIQUAC', 'VanLaar', 'Margules', 'FH'
        )

        if is_gc_model:
            # For GC models, try group dict format first
            group_type = {
                'DortmundUNIFAC': 'Dortmund',
                'UNIFAC': 'UNIFAC',
                'NIST': 'NIST',
            }.get(self.model_name, 'Dortmund')

            if self.model_name in ('NRTL', 'Wilson', 'UNIQUAC', 'VanLaar', 'Margules', 'FH'):
                # These are composition models; pass CAS names
                components = [_chemical_to_clapeyron_name(c) for c in self.chemicals]
            else:
                components = _chemicals_to_group_dict(self.chemicals, group_type)
        else:
            # For cubic/SAFT models, use CAS numbers
            components = [_chemical_to_clapeyron_name(c) for c in self.chemicals]

        try:
            model = model_fn(components, **self.model_kwargs)
        except Exception:
            # Fallback: use userlocations with critical properties
            warn(f"Failed to create {self.model_name} with component names, "
                 "falling back to userlocations", RuntimeWarning, stacklevel=3)
            components = [_chemical_to_clapeyron_name(c) for c in self.chemicals]
            ulocs = _chemicals_to_userlocations(self.chemicals)
            model = model_fn(components, userlocations=ulocs, **self.model_kwargs)

        self._model_cache[key] = model
        return model

    # --- VLE ---

    def bubble_pressure(self, T, z):
        """Bubble point at given T.

        Parameters
        ----------
        T : float - Temperature [K]
        z : array - Mole fractions

        Returns
        -------
        (P, Vl, Vv, y) in (Pa, m3/mol, m3/mol, array)
        """
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        return cl.bubble_pressure(self.model, float(T), z_np)

    def bubble_temperature(self, P, z):
        """Bubble point at given P."""
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        return cl.bubble_temperature(self.model, float(P), z_np)

    def dew_pressure(self, T, z):
        """Dew point at given T."""
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        return cl.dew_pressure(self.model, float(T), z_np)

    def dew_temperature(self, P, z):
        """Dew point at given P."""
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        return cl.dew_temperature(self.model, float(P), z_np)

    def saturation_pressure(self, T):
        """Pure component saturation pressure."""
        cl = self._get_cl()
        return cl.saturation_pressure(self.model, T)

    def saturation_temperature(self, P):
        """Pure component saturation temperature."""
        cl = self._get_cl()
        return cl.saturation_temperature(self.model, P)

    # --- Flash ---

    def tp_flash(self, P, T, z):
        """Isothermal-isobaric flash.

        Returns
        -------
        (x_ij, n_ij, G) - phase compositions, moles per phase, Gibbs energy
        """
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        return cl.tp_flash(self.model, float(P), float(T), z_np)

    def ph_flash(self, P, H, z):
        """Isobaric-isoenthalpic flash."""
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        return cl.ph_flash(self.model, float(P), float(H), z_np)

    def ps_flash(self, P, S, z):
        """Isobaric-isentropic flash."""
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        return cl.ps_flash(self.model, float(P), float(S), z_np)

    # --- Activity / Fugacity ---

    def activity_coefficient(self, P, T, z):
        """Activity coefficients gamma_i."""
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        return np.array(cl.activity_coefficient(self.model, P, T, z_np))

    def ln_activity_coefficient(self, P, T, z):
        """Natural log of activity coefficients."""
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        return np.array(cl.ln_gamma(self.model, P, T, z_np))

    def fugacity_coefficient(self, P, T, z):
        """Fugacity coefficients phi_i."""
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        return np.array(cl.fugacity_coefficient(self.model, P, T, z_np))

    # --- LLE ---

    def lle_pressure(self, T, z):
        """LLE at given T.

        Returns
        -------
        (P, Vl1, Vl2, x2)
        """
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        return cl.LLE_pressure(self.model, float(T), z_np)

    def lle_temperature(self, P, z):
        """LLE at given P."""
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        return cl.LLE_temperature(self.model, float(P), z_np)

    # --- Thermodynamic Properties ---

    def enthalpy(self, P, T, z, phase='liquid'):
        """Molar enthalpy [J/mol]."""
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        phase_str = 'liquid' if phase in ('l', 'L') else 'vapour'
        return float(cl.enthalpy(self.model, P, T, z_np, phase=phase_str))

    def entropy(self, P, T, z, phase='liquid'):
        """Molar entropy [J/(mol*K)]."""
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        phase_str = 'liquid' if phase in ('l', 'L') else 'vapour'
        return float(cl.entropy(self.model, P, T, z_np, phase=phase_str))

    def volume(self, P, T, z, phase='liquid'):
        """Molar volume [m3/mol]."""
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        phase_str = 'liquid' if phase in ('l', 'L') else 'vapour'
        return float(cl.volume(self.model, P, T, z_np, phase=phase_str))

    def gibbs_free_energy(self, P, T, z, phase='liquid'):
        """Molar Gibbs free energy [J/mol]."""
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        phase_str = 'liquid' if phase in ('l', 'L') else 'vapour'
        return float(cl.gibbs_free_energy(self.model, P, T, z_np, phase=phase_str))

    def heat_capacity_cp(self, P, T, z, phase='liquid'):
        """Isobaric heat capacity [J/(mol*K)]."""
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        phase_str = 'liquid' if phase in ('l', 'L') else 'vapour'
        return float(cl.isobaric_heat_capacity(self.model, P, T, z_np, phase=phase_str))

    def heat_capacity_cv(self, P, T, z, phase='liquid'):
        """Isochoric heat capacity [J/(mol*K)]."""
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        phase_str = 'liquid' if phase in ('l', 'L') else 'vapour'
        return float(cl.isochoric_heat_capacity(self.model, P, T, z_np, phase=phase_str))
