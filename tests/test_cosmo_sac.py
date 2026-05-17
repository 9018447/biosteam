# -*- coding: utf-8 -*-
"""
Tests for COSMO-SAC integration:
  - Default Thermo uses Clapeyron COSMO-SAC backend
  - FastSigma parameter estimation module
  - Backward compatibility with existing pkg options
"""
import pytest
import importlib
import thermosteam as tmo
from thermosteam.equilibrium.activity_coefficients import (
    DortmundActivityCoefficients,
    IdealActivityCoefficients,
)
from thermosteam.equilibrium.fugacity_coefficients import IdealFugacityCoefficients

try:
    import pyclapeyron
    has_pyclapeyron = True
except ImportError:
    has_pyclapeyron = False

requires_pyclapeyron = pytest.mark.skipif(
    not has_pyclapeyron, reason="pyclapeyron not installed"
)


@requires_pyclapeyron
class TestCOSMOSACDefault:
    """Test that COSMO-SAC is the new default model."""

    def test_default_thermo_uses_clapeyron_backend(self):
        """Thermo() with no pkg should use Clapeyron COSMO-SAC backend."""
        chemicals = tmo.Chemicals(['water', 'ethanol'])
        thermo = tmo.Thermo(chemicals)
        assert thermo._clapeyron_backend is not None
        assert 'COSMOSAC' in str(thermo._clapeyron_backend.model_name)

    def test_default_uses_ideal_gas_phi(self):
        """Default Phi should be IdealFugacityCoefficients."""
        chemicals = tmo.Chemicals(['water', 'ethanol'])
        thermo = tmo.Thermo(chemicals)
        assert thermo.Phi is IdealFugacityCoefficients

    def test_dortmund_unifac_backward_compat(self):
        """pkg='Dortmund-UNIFAC' should still work."""
        chemicals = tmo.Chemicals(['water', 'ethanol'])
        thermo = tmo.Thermo(chemicals, pkg='Dortmund-UNIFAC')
        assert thermo.Gamma is DortmundActivityCoefficients
        assert thermo.Phi is IdealFugacityCoefficients
        assert thermo._clapeyron_backend is None

    def test_ideal_gas_pkg(self):
        """pkg='ideal gas' should still work."""
        chemicals = tmo.Chemicals(['water', 'ethanol'])
        thermo = tmo.Thermo(chemicals, pkg='ideal gas')
        assert thermo.Gamma is IdealActivityCoefficients
        assert thermo.Phi is IdealFugacityCoefficients

    def test_explicit_cosmo_sac_pkg(self):
        """pkg='COSMO-SAC' is not a valid pkg option (it goes through clapeyron_model)."""
        # COSMO-SAC is the default, not a pkg option
        chemicals = tmo.Chemicals(['water', 'ethanol'])
        thermo = tmo.Thermo(chemicals)  # default = COSMO-SAC
        assert thermo._clapeyron_backend is not None


class TestFastSigma:
    """Test COSMO-SAC sigma profile database."""

    def test_fast_sigma_import(self):
        """fast_sigma module should be importable."""
        fast_sigma = importlib.import_module('thermosteam.equilibrium.fast_sigma')
        assert callable(fast_sigma.estimate_sigma_profiles)
        assert callable(fast_sigma.write_cosmosac_csv)
        assert callable(fast_sigma.add_cosmo_profile)

    def test_write_cosmosac_csv(self, tmp_path):
        """CSV writer should produce correct format."""
        fast_sigma = importlib.import_module('thermosteam.equilibrium.fast_sigma')
        profiles = {
            'water': {
                'A': 127.5, 'V': 122.1,
                'Pnhb': [0.0] * 51, 'POH': [0.0] * 51, 'POT': [0.0] * 51
            }
        }
        csv_path = fast_sigma.write_cosmosac_csv(profiles, path=str(tmp_path / 'test.csv'))
        with open(csv_path) as f:
            lines = f.readlines()
            assert lines[0].strip() == 'Clapeyron Database File,,,,,,'
            assert lines[1].strip() == 'COSMOSAC Like Parameters,,,,,,'
            header = lines[2].strip()
            assert header == 'species,DIPPR Number,A,V,Pnhb,POH,POT,source'
            row = lines[3].strip()
            assert row.startswith('water,0,')

    def test_estimate_from_user_db(self):
        """Should find species in user database."""
        fast_sigma = importlib.import_module('thermosteam.equilibrium.fast_sigma')
        # Use a mock chemical object
        class MockChem:
            common_name = 'water'
            ID = 'Water'
        profiles = fast_sigma.estimate_sigma_profiles([MockChem()])
        assert 'water' in profiles
        assert 'A' in profiles['water']
        assert 'Pnhb' in profiles['water']

    def test_estimate_missing_raises(self):
        """Should raise KeyError for missing species."""
        fast_sigma = importlib.import_module('thermosteam.equilibrium.fast_sigma')
        class MockChem:
            common_name = 'nonexistent_chemical_xyz'
            ID = 'nonexistent_chemical_xyz'
        with pytest.raises(KeyError, match="nonexistent_chemical_xyz"):
            fast_sigma.estimate_sigma_profiles([MockChem()])
