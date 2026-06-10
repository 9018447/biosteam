# -*- coding: utf-8 -*-
"""
Clapeyron.jl backend for thermosteam via pyclapeyron.

This module wraps pyclapeyron to provide thermodynamic calculations
(bubble/dew point, flash, activity/fugacity coefficients, properties)
while preserving thermosteam's API contracts.
"""
import numpy as np
import os
import traceback
from warnings import warn
from ..exceptions import (
    ClapeyronConvergenceError,
    ClapeyronModelError,
    ClapeyronNumericalError,
    JuliaNotAvailableError,
    UnknownClapeyronError,
)

_cl = None  # Lazy-loaded pyclapeyron module
_clapeyron_available = None  # None = not checked yet, True/False = cached result


# Module-level constant for near-critical threshold (D-03)
NEAR_CRITICAL_THRESHOLD = 0.95  # flag when T > 0.95*Tc or P > 0.95*Pc


def _check_near_critical(T, P, chemicals):
    """Check if T or P is near the critical point of any component.

    This check respects ``tmo.settings.thermo_safeguards``. When disabled,
    the function returns immediately without raising.

    Parameters
    ----------
    T : float or None
        Temperature [K]. None skips T check.
    P : float or None
        Pressure [Pa]. None skips P check.
    chemicals : tuple[Chemical]
        Chemicals in the system.

    Raises
    ------
    ClapeyronNumericalError
        If T > 0.95*Tc or P > 0.95*Pc for any component.
    """
    import thermosteam as tmo
    if not tmo.settings.thermo_safeguards:
        return

    flagged = []
    for chem in chemicals:
        tc = getattr(chem, 'Tc', None)
        pc = getattr(chem, 'Pc', None)
        if T is not None and tc and tc > 0 and T > NEAR_CRITICAL_THRESHOLD * tc:
            flagged.append(
                f"  {chem.ID}: T={T:.1f} K > {NEAR_CRITICAL_THRESHOLD:.0%}*Tc={NEAR_CRITICAL_THRESHOLD*tc:.1f} K"
            )
        if P is not None and pc and pc > 0 and P > NEAR_CRITICAL_THRESHOLD * pc:
            flagged.append(
                f"  {chem.ID}: P={P:.2e} Pa > {NEAR_CRITICAL_THRESHOLD:.0%}*Pc={NEAR_CRITICAL_THRESHOLD*pc:.2e} Pa"
            )

    if flagged:
        raise ClapeyronNumericalError(
            "Near-critical condition detected:\n" + "\n".join(flagged),
            suggestion=(
                "Calculations near the critical point are numerically unstable. "
                "Try reducing T/P further from critical, use a supercritical EOS, "
                "or disable safeguards with tmo.settings.thermo_safeguards = False (advanced users only)."
            ),
        )


def _validate_result(result, context):
    """Check calculation result for NaN or Inf values.

    Parameters
    ----------
    result : any
        The result returned by the Clapeyron calculation.
    context : dict
        Safeguard context with keys: 'T', 'P', 'chemicals', 'model_name'.

    Raises
    ------
    ClapeyronNumericalError
        If result contains NaN or Inf values.
    """
    import thermosteam as tmo
    if not tmo.settings.thermo_safeguards:
        return

    def _has_naninf(val):
        if val is None:
            return False
        if isinstance(val, (tuple, list)):
            return any(_has_naninf(v) for v in val)
        if hasattr(val, '__array__'):
            arr = np.asarray(val)
            return np.isnan(arr).any() or np.isinf(arr).any()
        if isinstance(val, (float, int)):
            return np.isnan(val) or np.isinf(val)
        return False

    if _has_naninf(result):
        model = context.get('model_name', 'unknown')
        T = context.get('T', 'N/A')
        P = context.get('P', 'N/A')
        raise ClapeyronNumericalError(
            f"Calculation returned NaN or Inf values. "
            f"Model: {model}, T={T}, P={P}",
            suggestion=(
                "The calculation produced invalid numerical output. "
                "Try a different thermodynamic model, adjust temperature/pressure, "
                "or check that all components have required critical properties."
            ),
        )


def _check_component_model_compatibility(chemicals, model_name):
    """Warn if the selected model may be incompatible with the chemical system.

    This is a heuristic check — false positives are expected. It warns rather
    than raises so users can proceed if they believe the model is appropriate.

    Parameters
    ----------
    chemicals : tuple[Chemical]
        Chemicals in the system.
    model_name : str
        Selected Clapeyron model name.
    """
    import thermosteam as tmo
    if not tmo.settings.thermo_safeguards:
        return

    # SAFT-family models — sensitive to molecular size/shape
    saft_models = ('PCSAFT', 'PC-SAFT', 'SAFTgammaMie', 'SAFT-VR-Mie',
                   'CPA', 'softSAFT')

    # Cubic EOS — generally robust but less accurate for polar systems
    cubic_models = ('PR', 'SRK', 'RK', 'vdW', 'PR78', 'PRSV', 'PRSV2')

    msgs = []

    if model_name in saft_models:
        # SAFT: flag very large molecules (MW > 500) or missing dipole data
        for chem in chemicals:
            mw = getattr(chem, 'MW', 0)
            if mw and mw > 500:
                msgs.append(
                    f"  {chem.ID}: MW={mw:.1f} g/mol — SAFT models may be "
                    f"inaccurate for very large molecules."
                )

    elif model_name in cubic_models:
        # Cubic EOS: flag highly polar systems (water + alcohols)
        polar_count = 0
        for chem in chemicals:
            dipole = getattr(chem, 'dipole', None)
            if dipole and dipole > 1.5:  # Debye
                polar_count += 1
        if polar_count >= 2:
            msgs.append(
                f"  System contains {polar_count} highly polar components "
                f"(dipole > 1.5 D). Cubic EOS may underestimate activity "
                f"deviations. Consider an activity coefficient model or COSMO-SAC."
            )

    if msgs:
        warn(
            f"Model '{model_name}' may have compatibility issues:\n"
            + "\n".join(msgs)
            + "\nYou can suppress this warning by setting "
            "tmo.settings.thermo_safeguards = False.",
            RuntimeWarning,
            stacklevel=4,
        )


def _enrich_error_message(exc, context):
    """Enrich a convergence error with context about the calculation.

    Parameters
    ----------
    exc : Exception
        The original exception from Julia/Clapeyron.
    context : dict
        Safeguard context with keys: 'T', 'P', 'chemicals', 'model_name'.

    Returns
    -------
    Exception
        Enriched exception (ClapeyronConvergenceError) or original if not
        convergence-related.
    """
    msg = str(exc).lower()
    is_convergence = any(k in msg for k in (
        'convergence', 'did not converge', 'failed to converge', 'not converged'
    ))

    if not is_convergence:
        return exc  # Let normal classification handle it

    model = context.get('model_name', 'unknown')
    T = context.get('T')
    P = context.get('P')
    chemicals = context.get('chemicals', ())
    chem_names = [c.ID for c in chemicals]

    parts = ["Clapeyron calculation failed to converge."]
    parts.append(f"  Model: {model}")
    parts.append(f"  Components: {chem_names}")
    if T is not None:
        parts.append(f"  Temperature: {T:.2f} K")
    if P is not None:
        parts.append(f"  Pressure: {P:.2e} Pa")

    suggestion = (
        "Try one of the following:\n"
        "  - Adjust temperature/pressure further from the critical point\n"
        "  - Use a different thermodynamic model (e.g., switch from cubic EOS to activity coefficients)\n"
        "  - Provide better initial guesses if the API supports them\n"
        "  - Disable safeguards temporarily to see the raw error: "
        "tmo.settings.thermo_safeguards = False"
    )

    return ClapeyronConvergenceError(
        "\n".join(parts),
        original_error=exc,
        suggestion=suggestion,
    )


def _classify_julia_error(exc):
    """Classify a Julia/Clapeyron exception into the appropriate ClapeyronError subclass.

    Parameters
    ----------
    exc : Exception
        The original exception from Julia/Clapeyron.

    Returns
    -------
    ClapeyronError
        The appropriate subclass with suggestion and original_error attached.
    """
    msg = str(exc).lower()

    if any(k in msg for k in ('convergence', 'did not converge', 'failed to converge', 'not converged')):
        return ClapeyronConvergenceError(str(exc), original_error=exc)
    elif any(k in msg for k in ('not supported', 'unknown model', 'no method', 'component not found',
                                 'not available for', 'missing data')):
        return ClapeyronModelError(str(exc), original_error=exc)
    elif any(k in msg for k in ('nan', 'inf', 'singular', 'domain error', 'overflow', 'underflow',
                                 'division by zero')):
        return ClapeyronNumericalError(str(exc), original_error=exc)
    else:
        return UnknownClapeyronError(str(exc), original_error=exc, error_type=type(exc).__name__)


def _wrap_clapeyron_call(fn, *args, context=None, **kwargs):
    """Wrap a pyclapeyron call with error classification and safeguard checks.

    Parameters
    ----------
    fn : callable
        The pyclapeyron function to call.
    *args
        Arguments to pass to fn.
    context : dict, optional
        Safeguard context with keys: 'T', 'P', 'chemicals', 'model_name'.
    **kwargs
        Keyword arguments to pass to fn.

    Returns
    -------
    Result of fn(*args, **kwargs).

    Raises
    ------
    ClapeyronError subclass
        On any exception from the Julia side.
    """
    import thermosteam as tmo

    # Pre-flight: near-critical check (T-2)
    if context and tmo.settings.thermo_safeguards:
        _check_near_critical(
            context.get('T'),
            context.get('P'),
            context.get('chemicals', ()),
        )

    try:
        result = fn(*args, **kwargs)
    except Exception as exc:
        # Re-raise already-classified errors
        if isinstance(exc, (ClapeyronConvergenceError, ClapeyronModelError,
                            ClapeyronNumericalError, JuliaNotAvailableError,
                            UnknownClapeyronError)):
            raise
        # Enrich with context if available (T-5)
        if context:
            enriched = _enrich_error_message(exc, context)
            if enriched is not exc:
                raise enriched from exc
        raise _classify_julia_error(exc)

    # Post-calculation: NaN/Inf check (T-3)
    if context and tmo.settings.thermo_safeguards:
        _validate_result(result, context)

    return result


def clapeyron_available():
    """Return True if pyclapeyron is installed and importable."""
    global _clapeyron_available
    if _clapeyron_available is None:
        try:
            import pyclapeyron
            _clapeyron_available = True
        except ImportError:
            _clapeyron_available = False
    return _clapeyron_available


def _import_clapeyron():
    global _cl
    if _cl is None:
        try:
            import pyclapeyron as _cl_mod
            _cl = _cl_mod
        except ImportError:
            raise JuliaNotAvailableError(
                "The Clapeyron backend requires pyclapeyron. "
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
    'COSMOSAC': 'COSMOSAC10',
    'COSMO-SAC': 'COSMOSAC10',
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
        resolved = _MODEL_MAP.get(model_name, model_name)
        return describe_model_params(resolved)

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

        # COSMO-SAC: load sigma profiles from user database
        cosmo_models = ('COSMOSAC', 'COSMO-SAC', 'COSMOSAC02', 'COSMOSAC10', 'COSMOSACdsp')
        if self.model_name in cosmo_models:
            components = [_chemical_to_clapeyron_name(c) for c in self.chemicals]
            from .fast_sigma import estimate_sigma_profiles, write_cosmosac_csv
            try:
                profiles = estimate_sigma_profiles(self.chemicals)
            except KeyError as exc:
                from ..exceptions import ClapeyronModelError
                missing = str(exc).split(':')[-1].strip().strip('[]').strip()
                raise ClapeyronModelError(
                    f"COSMO-SAC sigma profiles missing for: {missing}",
                    original_error=exc,
                    suggestion="Add profiles via add_cosmo_profile() or switch to thermosteam backend with tmo.settings.thermo_backend='thermosteam'"
                )
            csv_path = write_cosmosac_csv(profiles)
            model = model_fn(components, userlocations=[csv_path], **self.model_kwargs)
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

        # Component-model compatibility check (T-4)
        import thermosteam as tmo
        if tmo.settings.thermo_safeguards:
            _check_component_model_compatibility(self.chemicals, self.model_name)

        return model

    def _make_context(self, T=None, P=None):
        """Build safeguard context dict for _wrap_clapeyron_call."""
        return {
            'T': float(T) if T is not None else None,
            'P': float(P) if P is not None else None,
            'chemicals': self.chemicals,
            'model_name': self.model_name,
        }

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
        return _wrap_clapeyron_call(
            cl.bubble_pressure, self.model, float(T), z_np,
            context=self._make_context(T=T),
        )

    def bubble_temperature(self, P, z):
        """Bubble point at given P."""
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        return _wrap_clapeyron_call(
            cl.bubble_temperature, self.model, float(P), z_np,
            context=self._make_context(P=P),
        )

    def dew_pressure(self, T, z):
        """Dew point at given T."""
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        return _wrap_clapeyron_call(
            cl.dew_pressure, self.model, float(T), z_np,
            context=self._make_context(T=T),
        )

    def dew_temperature(self, P, z):
        """Dew point at given P."""
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        return _wrap_clapeyron_call(
            cl.dew_temperature, self.model, float(P), z_np,
            context=self._make_context(P=P),
        )

    def saturation_pressure(self, T):
        """Pure component saturation pressure."""
        cl = self._get_cl()
        return _wrap_clapeyron_call(
            cl.saturation_pressure, self.model, T,
            context=self._make_context(T=T),
        )

    def saturation_temperature(self, P):
        """Pure component saturation temperature."""
        cl = self._get_cl()
        return _wrap_clapeyron_call(
            cl.saturation_temperature, self.model, P,
            context=self._make_context(P=P),
        )

    # --- Flash ---

    def tp_flash(self, P, T, z):
        """Isothermal-isobaric flash.

        Returns
        -------
        (x_ij, n_ij, G) - phase compositions, moles per phase, Gibbs energy
        """
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        return _wrap_clapeyron_call(
            cl.tp_flash, self.model, float(P), float(T), z_np,
            context=self._make_context(T=T, P=P),
        )

    def ph_flash(self, P, H, z):
        """Isobaric-isoenthalpic flash."""
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        return _wrap_clapeyron_call(
            cl.ph_flash, self.model, float(P), float(H), z_np,
            context=self._make_context(P=P),
        )

    def ps_flash(self, P, S, z):
        """Isobaric-isentropic flash."""
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        return _wrap_clapeyron_call(
            cl.ps_flash, self.model, float(P), float(S), z_np,
            context=self._make_context(P=P),
        )

    # --- Activity / Fugacity ---

    def activity_coefficient(self, P, T, z):
        """Activity coefficients gamma_i."""
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        return np.array(_wrap_clapeyron_call(
            cl.activity_coefficient, self.model, P, T, z_np,
            context=self._make_context(T=T, P=P),
        ))

    def ln_activity_coefficient(self, P, T, z):
        """Natural log of activity coefficients."""
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        return np.array(_wrap_clapeyron_call(
            cl.ln_gamma, self.model, P, T, z_np,
            context=self._make_context(T=T, P=P),
        ))

    def fugacity_coefficient(self, P, T, z):
        """Fugacity coefficients phi_i."""
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        return np.array(_wrap_clapeyron_call(
            cl.fugacity_coefficient, self.model, P, T, z_np,
            context=self._make_context(T=T, P=P),
        ))

    # --- LLE ---

    def lle_pressure(self, T, z):
        """LLE at given T.

        Returns
        -------
        (P, Vl1, Vl2, x2)
        """
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        return _wrap_clapeyron_call(
            cl.LLE_pressure, self.model, float(T), z_np,
            context=self._make_context(T=T),
        )

    def lle_temperature(self, P, z):
        """LLE at given P."""
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        return _wrap_clapeyron_call(
            cl.LLE_temperature, self.model, float(P), z_np,
            context=self._make_context(P=P),
        )

    # --- Thermodynamic Properties ---

    def enthalpy(self, P, T, z, phase='liquid'):
        """Molar enthalpy [J/mol]."""
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        phase_str = 'liquid' if phase in ('l', 'L') else 'vapour'
        return float(_wrap_clapeyron_call(
            cl.enthalpy, self.model, P, T, z_np, phase=phase_str,
            context=self._make_context(T=T, P=P),
        ))

    def entropy(self, P, T, z, phase='liquid'):
        """Molar entropy [J/(mol*K)]."""
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        phase_str = 'liquid' if phase in ('l', 'L') else 'vapour'
        return float(_wrap_clapeyron_call(
            cl.entropy, self.model, P, T, z_np, phase=phase_str,
            context=self._make_context(T=T, P=P),
        ))

    def volume(self, P, T, z, phase='liquid'):
        """Molar volume [m3/mol]."""
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        phase_str = 'liquid' if phase in ('l', 'L') else 'vapour'
        return float(_wrap_clapeyron_call(
            cl.volume, self.model, P, T, z_np, phase=phase_str,
            context=self._make_context(T=T, P=P),
        ))

    def gibbs_free_energy(self, P, T, z, phase='liquid'):
        """Molar Gibbs free energy [J/mol]."""
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        phase_str = 'liquid' if phase in ('l', 'L') else 'vapour'
        return float(_wrap_clapeyron_call(
            cl.gibbs_free_energy, self.model, P, T, z_np, phase=phase_str,
            context=self._make_context(T=T, P=P),
        ))

    def heat_capacity_cp(self, P, T, z, phase='liquid'):
        """Isobaric heat capacity [J/(mol*K)]."""
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        phase_str = 'liquid' if phase in ('l', 'L') else 'vapour'
        return float(_wrap_clapeyron_call(
            cl.isobaric_heat_capacity, self.model, P, T, z_np, phase=phase_str,
            context=self._make_context(T=T, P=P),
        ))

    def heat_capacity_cv(self, P, T, z, phase='liquid'):
        """Isochoric heat capacity [J/(mol*K)]."""
        cl = self._get_cl()
        z_np = np.asarray(z, dtype=float)
        phase_str = 'liquid' if phase in ('l', 'L') else 'vapour'
        return float(_wrap_clapeyron_call(
            cl.isochoric_heat_capacity, self.model, P, T, z_np, phase=phase_str,
            context=self._make_context(T=T, P=P),
        ))
