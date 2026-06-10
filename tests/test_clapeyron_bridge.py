# -*- coding: utf-8 -*-
"""Tests for Clapeyron.jl bridge interface and error handling."""
import os
import pytest
import numpy as np


# %% A. Settings Tests

class TestThermoBackendSetting:
    """Test tmo.settings.thermo_backend behavior."""

    def test_default_backend_is_clapeyron(self):
        from thermosteam import settings
        assert settings.thermo_backend == 'clapeyron'

    def test_set_backend_thermosteam(self):
        from thermosteam import settings
        original = settings.thermo_backend
        settings.thermo_backend = 'thermosteam'
        assert settings.thermo_backend == 'thermosteam'
        settings.thermo_backend = original  # restore

    def test_set_backend_auto_resolves_to_clapeyron(self):
        from thermosteam import settings
        original = settings.thermo_backend
        settings.thermo_backend = 'auto'
        assert settings.thermo_backend == 'clapeyron'
        settings.thermo_backend = original  # restore

    def test_set_backend_invalid_silently_falls_back(self):
        from thermosteam import settings
        original = settings.thermo_backend
        settings.thermo_backend = 'invalid_value'
        assert settings.thermo_backend == 'clapeyron'
        settings.thermo_backend = original  # restore

    def test_backend_change_clears_cached_thermo(self):
        from thermosteam import settings
        original_backend = settings.thermo_backend
        # Ensure a thermo is cached
        settings.set_thermo(['Water'], cache=True)
        assert hasattr(settings, '_thermo')
        settings.thermo_backend = 'thermosteam'
        # _thermo should be cleared so next access re-creates
        assert not hasattr(settings, '_thermo')
        # Restore: set backend first (this also clears _thermo), then re-create
        settings.thermo_backend = original_backend
        settings.set_thermo(['Water'], cache=True)

    def test_backend_affects_new_thermo_objects(self):
        from thermosteam import settings, Thermo, Chemicals
        chemicals = Chemicals(['Water', 'Ethanol'])
        chemicals.compile()

        settings.thermo_backend = 'clapeyron'
        thermo_cl = Thermo(chemicals)
        assert thermo_cl._clapeyron_backend is not None

        settings.thermo_backend = 'thermosteam'
        thermo_ts = Thermo(chemicals)
        assert thermo_ts._clapeyron_backend is None

        settings.thermo_backend = 'clapeyron'  # restore


# %% B. Exception Hierarchy Tests

class TestClapeyronExceptions:
    """Test ClapeyronError exception hierarchy."""

    def test_clapeyron_error_has_suggestion(self):
        from thermosteam.exceptions import ClapeyronError
        e = ClapeyronError('test error')
        assert hasattr(e, 'suggestion')
        assert e.suggestion == ClapeyronError.default_suggestion
        assert hasattr(e, 'original_error')
        assert e.original_error is None

    def test_convergence_error_suggestion(self):
        from thermosteam.exceptions import ClapeyronConvergenceError
        e = ClapeyronConvergenceError('did not converge')
        assert 'convergence' in e.suggestion.lower() or 'initial guesses' in e.suggestion.lower()

    def test_model_error_suggestion(self):
        from thermosteam.exceptions import ClapeyronModelError
        e = ClapeyronModelError('model not supported')
        assert 'model' in e.suggestion.lower() or 'different' in e.suggestion.lower()

    def test_numerical_error_suggestion(self):
        from thermosteam.exceptions import ClapeyronNumericalError
        e = ClapeyronNumericalError('nan encountered')
        assert 'numerical' in e.suggestion.lower()

    def test_julia_not_available_error(self):
        from thermosteam.exceptions import JuliaNotAvailableError
        e = JuliaNotAvailableError('pyclapeyron not found')
        assert 'install' in e.suggestion.lower() or 'pip' in e.suggestion.lower()

    def test_unknown_error_dynamic_type(self):
        from thermosteam.exceptions import UnknownClapeyronError
        orig = ValueError('something weird')
        e = UnknownClapeyronError('unknown', original_error=orig, error_type='ValueError')
        assert e.error_type == 'ValueError'
        assert e.original_error is orig

    def test_verbose_errors_includes_traceback(self):
        from thermosteam.exceptions import ClapeyronConvergenceError
        os.environ['BIOSTEAM_VERBOSE_ERRORS'] = '1'
        try:
            orig = RuntimeError('original')
            e = ClapeyronConvergenceError('wrapped', original_error=orig)
            msg = str(e)
            assert 'Original traceback' in msg or 'original' in msg
        finally:
            del os.environ['BIOSTEAM_VERBOSE_ERRORS']


# %% C. Error Wrapping Tests

class TestErrorWrapping:
    """Test _classify_julia_error and _wrap_clapeyron_call."""

    def test_classify_convergence_error(self):
        from thermosteam.equilibrium.clapeyron_backend import _classify_julia_error
        from thermosteam.exceptions import ClapeyronConvergenceError
        e = _classify_julia_error(RuntimeError('did not converge'))
        assert isinstance(e, ClapeyronConvergenceError)

    def test_classify_model_error(self):
        from thermosteam.equilibrium.clapeyron_backend import _classify_julia_error
        from thermosteam.exceptions import ClapeyronModelError
        e = _classify_julia_error(RuntimeError('model not supported'))
        assert isinstance(e, ClapeyronModelError)

    def test_classify_numerical_error(self):
        from thermosteam.equilibrium.clapeyron_backend import _classify_julia_error
        from thermosteam.exceptions import ClapeyronNumericalError
        e = _classify_julia_error(RuntimeError('nan encountered'))
        assert isinstance(e, ClapeyronNumericalError)

    def test_classify_unknown_error(self):
        from thermosteam.equilibrium.clapeyron_backend import _classify_julia_error
        from thermosteam.exceptions import UnknownClapeyronError
        e = _classify_julia_error(RuntimeError('something else entirely'))
        assert isinstance(e, UnknownClapeyronError)
        assert e.error_type == 'RuntimeError'

    def test_wrap_clapeyron_call_success(self):
        from thermosteam.equilibrium.clapeyron_backend import _wrap_clapeyron_call
        def fake_fn(a, b):
            return a + b
        result = _wrap_clapeyron_call(fake_fn, 1, 2)
        assert result == 3

    def test_wrap_clapeyron_call_failure(self):
        from thermosteam.equilibrium.clapeyron_backend import _wrap_clapeyron_call
        from thermosteam.exceptions import UnknownClapeyronError
        def fake_fn():
            raise RuntimeError('test failure')
        with pytest.raises(UnknownClapeyronError):
            _wrap_clapeyron_call(fake_fn)

    def test_error_message_contains_suggestion(self):
        from thermosteam.exceptions import ClapeyronConvergenceError
        e = ClapeyronConvergenceError('failed')
        assert 'Suggestion:' in str(e)

    def test_original_error_stored_in_attribute(self):
        from thermosteam.exceptions import ClapeyronModelError
        orig = ValueError('original')
        e = ClapeyronModelError('wrapped', original_error=orig)
        assert e.original_error is orig


# %% D. Availability Tests

class TestAvailability:
    """Test pyclapeyron availability detection."""

    def test_clapeyron_available_returns_bool(self):
        from thermosteam.equilibrium.clapeyron_backend import clapeyron_available
        result = clapeyron_available()
        assert isinstance(result, bool)

    def test_backend_method_raises_when_unavailable(self):
        # If pyclapeyron is available, skip this test
        from thermosteam.equilibrium.clapeyron_backend import clapeyron_available
        if clapeyron_available():
            pytest.skip("pyclapeyron is installed; cannot test unavailable case")
        from thermosteam.equilibrium.clapeyron_backend import ClapeyronBackend
        from thermosteam.exceptions import JuliaNotAvailableError
        backend = ClapeyronBackend([])
        with pytest.raises(JuliaNotAvailableError):
            backend.bubble_pressure(300, [1.0])


# %% E. Factory/Integration Tests

class TestFactoryFunctions:
    """Test factory functions respect thermo_backend setting."""

    def test_factory_activity_coefficients_clapeyron(self):
        from thermosteam import settings
        from thermosteam.equilibrium import create_activity_coefficients
        from thermosteam import Chemicals
        settings.thermo_backend = 'clapeyron'
        chemicals = Chemicals(['Water', 'Ethanol'])
        chemicals.compile()
        gamma = create_activity_coefficients(chemicals)
        # Should be Clapeyron variant when backend is clapeyron
        assert 'Clapeyron' in type(gamma).__name__

    def test_factory_activity_coefficients_thermosteam(self):
        from thermosteam import settings
        from thermosteam.equilibrium import create_activity_coefficients
        from thermosteam import Chemicals
        settings.thermo_backend = 'thermosteam'
        chemicals = Chemicals(['Water', 'Ethanol'])
        chemicals.compile()
        gamma = create_activity_coefficients(chemicals)
        # Should be Dortmund (legacy) variant when backend is thermosteam
        assert type(gamma).__name__ == 'DortmundActivityCoefficients'
        settings.thermo_backend = 'clapeyron'  # restore

    def test_factory_fugacity_coefficients(self):
        from thermosteam import settings
        from thermosteam.equilibrium import create_fugacity_coefficients
        from thermosteam import Chemicals
        chemicals = Chemicals(['Water', 'Ethanol'])
        chemicals.compile()

        settings.thermo_backend = 'clapeyron'
        phi_cl = create_fugacity_coefficients(chemicals)
        assert 'Clapeyron' in type(phi_cl).__name__

        settings.thermo_backend = 'thermosteam'
        phi_ts = create_fugacity_coefficients(chemicals)
        # Legacy default is PR
        assert 'PR' in type(phi_ts).__name__ or 'Ideal' in type(phi_ts).__name__
        settings.thermo_backend = 'clapeyron'  # restore

    def test_factory_poyinting_correction(self):
        from thermosteam import settings
        from thermosteam.equilibrium import create_poyinting_correction
        from thermosteam import Chemicals
        chemicals = Chemicals(['Water', 'Ethanol'])
        chemicals.compile()

        settings.thermo_backend = 'clapeyron'
        pcf_cl = create_poyinting_correction(chemicals)
        assert 'Clapeyron' in type(pcf_cl).__name__

        settings.thermo_backend = 'thermosteam'
        pcf_ts = create_poyinting_correction(chemicals)
        assert type(pcf_ts).__name__ == 'MockPoyintingCorrectionFactors'
        settings.thermo_backend = 'clapeyron'  # restore

    def test_explicit_class_ignores_global_setting(self):
        from thermosteam import settings
        from thermosteam.equilibrium import (
            DortmundActivityCoefficients,
            ClapeyronActivityCoefficients,
        )
        from thermosteam import Chemicals
        chemicals = Chemicals(['Water', 'Ethanol'])
        chemicals.compile()

        settings.thermo_backend = 'clapeyron'
        # Explicitly creating legacy class should still work
        gamma = DortmundActivityCoefficients(chemicals)
        assert type(gamma).__name__ == 'DortmundActivityCoefficients'

        settings.thermo_backend = 'thermosteam'
        # Explicitly creating Clapeyron class should still work
        gamma = ClapeyronActivityCoefficients(chemicals)
        assert 'Clapeyron' in type(gamma).__name__
        settings.thermo_backend = 'clapeyron'  # restore


# %% F. Safeguard Tests

class TestSafeguardsSetting:
    """Test tmo.settings.thermo_safeguards behavior."""

    def test_default_safeguards_is_true(self):
        from thermosteam import settings
        assert settings.thermo_safeguards is True

    def test_set_safeguards_false(self):
        from thermosteam import settings
        original = settings.thermo_safeguards
        settings.thermo_safeguards = False
        assert settings.thermo_safeguards is False
        settings.thermo_safeguards = original  # restore

    def test_set_safeguards_coerces_int(self):
        from thermosteam import settings
        original = settings.thermo_safeguards
        settings.thermo_safeguards = 0
        assert settings.thermo_safeguards is False
        settings.thermo_safeguards = 1
        assert settings.thermo_safeguards is True
        settings.thermo_safeguards = original  # restore


class TestNearCriticalDetection:
    """Test near-critical T/P detection."""

    def test_near_critical_temperature_raises(self):
        from thermosteam.equilibrium.clapeyron_backend import (
            _check_near_critical,
        )
        from thermosteam.exceptions import ClapeyronNumericalError
        from thermosteam import Chemical

        water = Chemical('Water')
        # Water Tc = 647.1 K; 0.95*Tc = 614.7 K
        with pytest.raises(ClapeyronNumericalError, match="Near-critical"):
            _check_near_critical(620, None, (water,))

    def test_near_critical_pressure_raises(self):
        from thermosteam.equilibrium.clapeyron_backend import (
            _check_near_critical,
        )
        from thermosteam.exceptions import ClapeyronNumericalError
        from thermosteam import Chemical

        water = Chemical('Water')
        # Water Pc = 2.206e7 Pa; 0.95*Pc = 2.096e7 Pa
        with pytest.raises(ClapeyronNumericalError, match="Near-critical"):
            _check_near_critical(None, 2.1e7, (water,))

    def test_safe_conditions_pass(self):
        from thermosteam.equilibrium.clapeyron_backend import (
            _check_near_critical,
        )
        from thermosteam import Chemical

        water = Chemical('Water')
        # Normal conditions: T=298 K, P=1 atm — should not raise
        _check_near_critical(298, 101325, (water,))  # no exception

    def test_safeguards_disabled_skips_check(self):
        from thermosteam import settings
        from thermosteam.equilibrium.clapeyron_backend import (
            _check_near_critical,
        )
        from thermosteam import Chemical

        original = settings.thermo_safeguards
        try:
            settings.thermo_safeguards = False
            water = Chemical('Water')
            # Even at near-critical T, should not raise when disabled
            _check_near_critical(620, None, (water,))  # no exception
        finally:
            settings.thermo_safeguards = original


class TestNaNInfDetection:
    """Test NaN/Inf result validation."""

    def test_nan_result_raises(self):
        from thermosteam.equilibrium.clapeyron_backend import _validate_result
        from thermosteam.exceptions import ClapeyronNumericalError
        import numpy as np

        with pytest.raises(ClapeyronNumericalError, match="NaN"):
            _validate_result((np.nan, 1.0, 2.0), {'model_name': 'PR'})

    def test_inf_result_raises(self):
        from thermosteam.equilibrium.clapeyron_backend import _validate_result
        from thermosteam.exceptions import ClapeyronNumericalError
        import numpy as np

        with pytest.raises(ClapeyronNumericalError, match="Inf"):
            _validate_result((1.0, np.inf, 2.0), {'model_name': 'PR'})

    def test_valid_result_passes(self):
        from thermosteam.equilibrium.clapeyron_backend import _validate_result
        import numpy as np

        result = (101325.0, 1.8e-5, 2.4e-2, np.array([0.5, 0.5]))
        _validate_result(result, {'model_name': 'PR'})  # no exception


class TestComponentModelCompatibility:
    """Test component-model compatibility warnings."""

    def test_pr_with_polar_components_warns(self):
        from thermosteam.equilibrium.clapeyron_backend import (
            _check_component_model_compatibility,
        )
        from thermosteam import Chemical
        import warnings

        water = Chemical('Water')      # dipole ~1.85 D
        methanol = Chemical('Methanol')  # dipole ~1.7 D
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            _check_component_model_compatibility((water, methanol), 'PR')
            assert len(w) == 1
            assert "polar" in str(w[0].message).lower()

    def test_saft_with_large_molecule_warns(self):
        from thermosteam.equilibrium.clapeyron_backend import (
            _check_component_model_compatibility,
        )
        import warnings

        # Use a mock-like chemical with high MW
        class MockChem:
            ID = 'BigMol'
            MW = 600.0

        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            _check_component_model_compatibility((MockChem(),), 'PCSAFT')
            assert len(w) == 1
            assert "large" in str(w[0].message).lower()


# %% G. Mock Unavailable Backend Tests

class TestMockUnavailableBackend:
    """Test behavior when pyclapeyron is not available using mocks."""

    def test_clapeyron_available_false_when_import_fails(self):
        from unittest.mock import patch
        from thermosteam.equilibrium.clapeyron_backend import clapeyron_available

        # Reset cached state
        import thermosteam.equilibrium.clapeyron_backend as cb
        cb._clapeyron_available = None

        with patch('builtins.__import__', side_effect=ImportError("No module named 'pyclapeyron'")):
            result = clapeyron_available()
            assert result is False

        # Restore
        cb._clapeyron_available = None

    def test_julia_not_available_error_on_use(self):
        from unittest.mock import patch
        from thermosteam.equilibrium.clapeyron_backend import ClapeyronBackend
        from thermosteam.exceptions import JuliaNotAvailableError
        from thermosteam import Chemical

        water = Chemical('Water')
        backend = ClapeyronBackend([water])

        # Mock _get_cl to simulate unavailable pyclapeyron
        with patch.object(backend, '_get_cl', side_effect=JuliaNotAvailableError("mock")):
            with pytest.raises(JuliaNotAvailableError):
                backend.bubble_pressure(300, [1.0])


# %% H. Switch Point Coverage Tests

class TestAllSwitchPoints:
    """Verify every backend switch point returns the correct type."""

    def test_switch_point_create_vle(self):
        from thermosteam import settings, Thermo, Chemicals
        from thermosteam.equilibrium import create_vle

        chemicals = Chemicals(['Water', 'Ethanol'])
        chemicals.compile()

        settings.thermo_backend = 'clapeyron'
        thermo_cl = Thermo(chemicals)
        vle_cl = create_vle(thermo=thermo_cl)
        assert 'Clapeyron' in type(vle_cl).__name__ or 'VLE' in type(vle_cl).__name__

        settings.thermo_backend = 'thermosteam'
        thermo_ts = Thermo(chemicals)
        vle_ts = create_vle(thermo=thermo_ts)
        assert type(vle_ts).__name__ == 'VLE'

        settings.thermo_backend = 'clapeyron'  # restore

    def test_switch_point_create_lle(self):
        from thermosteam import settings, Thermo, Chemicals
        from thermosteam.equilibrium import create_lle

        chemicals = Chemicals(['Water', 'Ethanol'])
        chemicals.compile()

        settings.thermo_backend = 'clapeyron'
        thermo_cl = Thermo(chemicals)
        lle_cl = create_lle(thermo=thermo_cl)
        assert 'LLE' in type(lle_cl).__name__

        settings.thermo_backend = 'thermosteam'
        thermo_ts = Thermo(chemicals)
        lle_ts = create_lle(thermo=thermo_ts)
        assert type(lle_ts).__name__ == 'LLE'

        settings.thermo_backend = 'clapeyron'  # restore

    def test_switch_point_create_bubble_point(self):
        from thermosteam import settings, Chemicals, Thermo
        from thermosteam.equilibrium import create_bubble_point

        chemicals = Chemicals(['Water', 'Ethanol'])
        chemicals.compile()

        settings.thermo_backend = 'clapeyron'
        settings.set_thermo(Thermo(chemicals))
        bp_cl = create_bubble_point(chemicals)
        assert 'Clapeyron' in type(bp_cl).__name__ or 'BubblePoint' in type(bp_cl).__name__

        settings.thermo_backend = 'thermosteam'
        settings.set_thermo(Thermo(chemicals))
        bp_ts = create_bubble_point(chemicals)
        assert type(bp_ts).__name__ == 'BubblePoint'

        settings.thermo_backend = 'clapeyron'  # restore

    def test_switch_point_create_dew_point(self):
        from thermosteam import settings, Chemicals, Thermo
        from thermosteam.equilibrium import create_dew_point

        chemicals = Chemicals(['Water', 'Ethanol'])
        chemicals.compile()

        settings.thermo_backend = 'clapeyron'
        settings.set_thermo(Thermo(chemicals))
        dp_cl = create_dew_point(chemicals)
        assert 'Clapeyron' in type(dp_cl).__name__ or 'DewPoint' in type(dp_cl).__name__

        settings.thermo_backend = 'thermosteam'
        settings.set_thermo(Thermo(chemicals))
        dp_ts = create_dew_point(chemicals)
        assert type(dp_ts).__name__ == 'DewPoint'

        settings.thermo_backend = 'clapeyron'  # restore

    def test_switch_point_settings_setter(self):
        from thermosteam import settings
        original = settings.thermo_backend

        settings.thermo_backend = 'thermosteam'
        assert settings.thermo_backend == 'thermosteam'

        settings.thermo_backend = 'clapeyron'
        assert settings.thermo_backend == 'clapeyron'

        settings.thermo_backend = original  # restore if different

    def test_switch_point_exception_classifiers(self):
        from thermosteam.equilibrium.clapeyron_backend import _classify_julia_error
        from thermosteam.exceptions import (
            ClapeyronConvergenceError,
            ClapeyronModelError,
            ClapeyronNumericalError,
            UnknownClapeyronError,
        )

        assert isinstance(_classify_julia_error(RuntimeError('convergence')), ClapeyronConvergenceError)
        assert isinstance(_classify_julia_error(RuntimeError('not supported')), ClapeyronModelError)
        assert isinstance(_classify_julia_error(RuntimeError('nan')), ClapeyronNumericalError)
        assert isinstance(_classify_julia_error(RuntimeError('other')), UnknownClapeyronError)

    def test_switch_point_clapeyron_available_returns_bool(self):
        from thermosteam.equilibrium.clapeyron_backend import clapeyron_available
        result = clapeyron_available()
        assert isinstance(result, bool)

    def test_switch_point_init_exports(self):
        """Verify all factory functions are importable from equilibrium package."""
        from thermosteam.equilibrium import (
            create_activity_coefficients,
            create_fugacity_coefficients,
            create_poyinting_correction,
            create_vle,
            create_lle,
            create_bubble_point,
            create_dew_point,
        )
        assert callable(create_activity_coefficients)
        assert callable(create_fugacity_coefficients)
        assert callable(create_poyinting_correction)
        assert callable(create_vle)
        assert callable(create_lle)
        assert callable(create_bubble_point)
        assert callable(create_dew_point)


# %% Run tests if executed directly
if __name__ == '__main__':
    pytest.main([__file__, '-v'])
