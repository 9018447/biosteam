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
        # Ensure a thermo is cached
        settings.set_thermo(['Water'], cache=True)
        assert hasattr(settings, '_thermo')
        settings.thermo_backend = 'thermosteam'
        # _thermo should be cleared so next access re-creates
        assert not hasattr(settings, '_thermo')
        # Restore
        settings.thermo_backend = 'clapeyron'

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


# %% Run tests if executed directly
if __name__ == '__main__':
    pytest.main([__file__, '-v'])
