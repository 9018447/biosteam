# Phase 2: Robustness, Documentation & Test Hardening — Execution Plan

**Phase:** 2  
**Goal:** The thermodynamic backend is numerically robust, well-documented, and protected against regressions  
**Requirements:** THERMO-03, THERMO-04, THERMO-05  
**Success Criteria:**
1. A user can run VLE/LLE calculations at near-critical conditions without numerical instability or silent wrong answers
2. A new user can follow a runnable example that sets up a Clapeyron.jl-powered simulation from scratch in under 10 minutes
3. All 42 existing tests pass, plus new bridge-layer unit tests cover every switch point between thermosteam and Clapeyron.jl

---

## Decisions Snapshot

| ID | Decision | Location |
|----|----------|----------|
| D-01 | Safeguard layer: ClapeyronBackend — all checks inside `ClapeyronBackend` calculation methods, leveraging `_wrap_clapeyron_call` | `clapeyron_backend.py` |
| D-02 | Failure behavior: Raise `ClapeyronNumericalError` with actionable suggestion. No silent degradation. | `clapeyron_backend.py`, `exceptions.py` |
| D-03 | Check items (all enabled): near-critical T/P, NaN/Inf results, convergence context, component-model compatibility | `clapeyron_backend.py` |
| D-04 | Configuration: Toggleable via `tmo.settings.thermo_safeguards` — default True | `_settings.py` |
| D-05 | Test depth: Shallow — verify factory functions return correct type for active backend | `test_clapeyron_bridge.py` |
| D-06 | Unavailable pyclapeyron: Mock with `unittest.mock` to simulate ImportError | `test_clapeyron_bridge.py` |
| D-07 | Coverage scope: All switch points — factory functions, _thermo default path, __init__ exports, settings setter, exception classifiers, `clapeyron_available()` | `test_clapeyron_bridge.py` |
| D-08 | Existing 42 tests: Leave unchanged; new dedicated tests cover backend switching | `tests/` |
| D-09 | Format: Standalone Python script (.py), runnable with `python example.py` | `docs/tutorial/`, `examples/` |
| D-10 | Location: Both `docs/tutorial/` and `examples/` | `docs/tutorial/`, `examples/` |
| D-11 | Content depth: Standard flow — install → set backend → define chemicals → create Stream → run VLE flash → inspect vapor/liquid compositions | `docs/tutorial/clapeyron_getting_started.py` |
| D-12 | Installation instructions: Link to external docs; script header references `pip install pyclapeyron` | `docs/tutorial/`, `examples/` |
| D-13 | Affected tests: VLE/LLE-related and property-calculation tests | `tests/` |
| D-14 | Failure handling: Auto-skip with reason if backend-specific failure | `tests/` |
| D-15 | Skip diagnostics: Always show reason, never silent-skip | `tests/` |
| D-16 | Long-term goal: No dual-backend mandate for existing 42 tests | `tests/` |

---

## Task Overview

| Task | Description | Estimated Effort | Dependencies |
|------|-------------|------------------|--------------|
| T-1 | Add `thermo_safeguards` setting to `ProcessSettings` | Small | None |
| T-2 | Implement near-critical T/P detection in `_wrap_clapeyron_call` | Medium | T-1 |
| T-3 | Implement NaN/Inf result validation in `_wrap_clapeyron_call` | Small | T-1 |
| T-4 | Implement component-model compatibility checks in `ClapeyronBackend._build_model` | Medium | T-1 |
| T-5 | Enrich error messages with convergence context in `_wrap_clapeyron_call` | Small | T-1 |
| T-6 | Add regression tests — mock unavailable backend, shallow factory tests, all switch points | Medium | T-1–T-5 |
| T-7 | Add skip conditions to existing 42 tests for backend-specific failures | Medium | T-1 |
| T-8 | Create runnable example script in `docs/tutorial/` and `examples/` | Small | None |
| T-9 | Run full regression suite (42 tests + new tests) | Small | T-6, T-7 |

---

## Task T-1: Add `thermo_safeguards` Setting to `ProcessSettings`

**File:** `thermosteam/thermosteam/_settings.py`

### Steps

1. Add `_thermo_safeguards` to `ProcessSettings.__slots__` (default: `True`)
2. Add `thermo_safeguards` property with getter/setter following the same pattern as `thermo_backend`:
   - Getter: returns `self._thermo_safeguards`
   - Setter: validates value is boolean; non-boolean coerces via `bool()`
3. Add `set_thermo_safeguards()` convenience method for backward compatibility

### Implementation Details

```python
# In ProcessSettings.__slots__, add:
'_thermo_safeguards',

# Property (after thermo_backend):
@property
def thermo_safeguards(self) -> bool:
    """Enable numerical safeguards for Clapeyron backend calculations.
    
    When True (default), the backend checks for near-critical conditions,
    NaN/Inf results, and component-model compatibility before and after
    each calculation. Set to False to skip these checks (advanced users only).
    """
    try:
        return self._thermo_safeguards
    except AttributeError:
        self._thermo_safeguards = True
        return self._thermo_safeguards

@thermo_safeguards.setter
def thermo_safeguards(self, value):
    self._thermo_safeguards = bool(value)

def set_thermo_safeguards(self, value: bool):
    """Enable or disable numerical safeguards for the Clapeyron backend."""
    self.thermo_safeguards = value
```

### Verification
- `settings.thermo_safeguards` returns `True` by default
- `settings.thermo_safeguards = False` sets correctly
- `settings.thermo_safeguards = 0` coerces to `False`
- `settings.thermo_safeguards = 1` coerces to `True`
- Setting is independent of `thermo_backend` (can have safeguards on with either backend)

---

## Task T-2: Implement Near-Critical T/P Detection

**File:** `thermosteam/thermosteam/equilibrium/clapeyron_backend.py`

### Steps

1. Add `_check_near_critical(T, P, chemicals)` helper function:
   - Extracts `Tc` and `Pc` from each chemical in `self.chemicals`
   - Computes `T_ratio = T / max(Tc)` and `P_ratio = P / max(Pc)`
   - If `T_ratio > NEAR_CRITICAL_THRESHOLD` or `P_ratio > NEAR_CRITICAL_THRESHOLD`, raises `ClapeyronNumericalError`
2. Modify `_wrap_clapeyron_call` to accept optional `context` dict with `T`, `P`, `chemicals`
3. In each `ClapeyronBackend` calculation method, pass T/P context to `_wrap_clapeyron_call`
4. Inside `_wrap_clapeyron_call`, if `tmo.settings.thermo_safeguards` is True and context is provided, run pre-flight check

### Implementation Details

```python
# Module-level constant
NEAR_CRITICAL_THRESHOLD = 0.95  # D-03: flag when T > 0.95*Tc or P > 0.95*Pc


def _check_near_critical(T, P, chemicals):
    """Check if T or P is near the critical point of any component.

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
    from ..exceptions import ClapeyronNumericalError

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
                f"  {chem.ID}: P={P:.1e} Pa > {NEAR_CRITICAL_THRESHOLD:.0%}*Pc={NEAR_CRITICAL_THRESHOLD*pc:.1e} Pa"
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
```

### Modified `_wrap_clapeyron_call` signature

```python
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
    """
    import thermosteam as tmo

    # Pre-flight: near-critical check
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
        # Enrich with context if available
        if context:
            enriched = _enrich_error_message(exc, context)
            if enriched is not exc:
                raise enriched from exc
        raise _classify_julia_error(exc)

    # Post-calculation: NaN/Inf check (see T-3)
    if context and tmo.settings.thermo_safeguards:
        _validate_result(result, context)

    return result
```

### Updated calculation methods (example: `bubble_pressure`)

```python
def bubble_pressure(self, T, z):
    cl = self._get_cl()
    z_np = np.asarray(z, dtype=float)
    context = {
        'T': float(T),
        'P': None,  # P is the output
        'chemicals': self.chemicals,
        'model_name': self.model_name,
    }
    return _wrap_clapeyron_call(
        cl.bubble_pressure, self.model, float(T), z_np, context=context
    )
```

Apply the same pattern to all calculation methods that accept T and/or P:
- `bubble_pressure`, `bubble_temperature` (T or P input)
- `dew_pressure`, `dew_temperature` (T or P input)
- `tp_flash` (T and P input)
- `ph_flash` (P input)
- `ps_flash` (P input)
- `lle_pressure`, `lle_temperature` (T or P input)
- `enthalpy`, `entropy`, `volume`, `gibbs_free_energy`, `heat_capacity_cp`, `heat_capacity_cv` (T and P input)
- `activity_coefficient`, `ln_activity_coefficient`, `fugacity_coefficient` (T and P input)
- `saturation_pressure`, `saturation_temperature` (T or P input)

### Verification
- Calling `backend.bubble_pressure(620, [0.5, 0.5])` with Water (Tc=647.1 K) raises `ClapeyronNumericalError` when safeguards are enabled
- Calling with `settings.thermo_safeguards = False` skips the check and proceeds normally
- Error message includes specific chemical ID, actual T/P, and threshold T/P

---

## Task T-3: Implement NaN/Inf Result Validation

**File:** `thermosteam/thermosteam/equilibrium/clapeyron_backend.py`

### Steps

1. Add `_validate_result(result, context)` helper function:
   - Recursively inspects result for NaN or Inf values
   - Supports tuple, list, numpy array, and scalar results
   - Raises `ClapeyronNumericalError` if any NaN/Inf found
2. Call `_validate_result` inside `_wrap_clapeyron_call` after successful calculation

### Implementation Details

```python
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
    from ..exceptions import ClapeyronNumericalError
    import numpy as np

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
```

### Verification
- A mock function returning `(np.nan, 1.0, 2.0)` raises `ClapeyronNumericalError`
- A mock function returning `(1.0, np.inf, 2.0)` raises `ClapeyronNumericalError`
- A mock function returning valid numeric data passes through unchanged
- When `thermo_safeguards = False`, NaN/Inf results are NOT rejected (allowing advanced users to handle them)

---

## Task T-4: Implement Component-Model Compatibility Checks

**File:** `thermosteam/thermosteam/equilibrium/clapeyron_backend.py`

### Steps

1. Add `_check_component_model_compatibility(chemicals, model_name)` helper:
   - Maps model categories to compatibility rules
   - Checks polarity (dipole moment) alignment for activity coefficient models
   - Checks molecular weight range alignment for SAFT models
   - Warns (via `warnings.warn`) rather than raises, since compatibility is heuristic
2. Call the check inside `ClapeyronBackend._build_model` after model construction

### Implementation Details

```python
import warnings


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
    # Group contribution models (UNIFAC, NRTL, etc.) — generally robust
    gc_models = ('UNIFAC', 'DortmundUNIFAC', 'NIST', 'NRTL', 'Wilson',
                 'UNIQUAC', 'VanLaar', 'Margules', 'FH')

    # SAFT-family models — sensitive to molecular size/shape
    saft_models = ('PCSAFT', 'PC-SAFT', 'SAFTgammaMie', 'SAFT-VR-Mie',
                   'CPA', 'softSAFT')

    # Cubic EOS — generally robust but less accurate for polar systems
    cubic_models = ('PR', 'SRK', 'RK', 'vdW', 'PR78', 'PRSV', 'PRSV2')

    # COSMO-SAC — requires sigma profiles
    cosmo_models = ('COSMOSAC', 'COSMO-SAC', 'COSMOSAC02',
                    'COSMOSAC10', 'COSMOSACdsp')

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

    elif model_name in cosmo_models:
        # COSMO-SAC: all components need sigma profiles
        # This is already handled by _build_model's KeyError catch;
        # this check adds a pre-emptive warning for known problematic cases.
        pass  # _build_model handles missing profiles explicitly

    if msgs:
        warnings.warn(
            f"Model '{model_name}' may have compatibility issues:\n"
            + "\n".join(msgs)
            + "\nYou can suppress this warning by setting "
            "tmo.settings.thermo_safeguards = False.",
            RuntimeWarning,
            stacklevel=4,
        )
```

### Integration in `_build_model`

Add at the end of `_build_model`, after model construction:

```python
        # Component-model compatibility check
        if thermosteam.settings.thermo_safeguards:
            _check_component_model_compatibility(self.chemicals, self.model_name)

        return model
```

Note: `_check_component_model_compatibility` must be called after `self._model_cache[key] = model` but before `return model` so the model is still cached even if a warning is issued.

### Verification
- Creating a `ClapeyronBackend` with `model_name='PR'` and Water+Ethanol issues a `RuntimeWarning` about polar components
- Creating with `model_name='PCSAFT'` and a large molecule (e.g., triacontane, MW=422) issues a `RuntimeWarning` about molecular size
- Setting `thermo_safeguards = False` suppresses all warnings
- Model is still constructed and cached regardless of warnings

---

## Task T-5: Enrich Error Messages with Convergence Context

**File:** `thermosteam/thermosteam/equilibrium/clapeyron_backend.py`

### Steps

1. Add `_enrich_error_message(exc, context)` helper:
   - Takes the original exception and context dict
   - Appends model name, T/P conditions, and component list to the message
   - Returns a new `ClapeyronConvergenceError` (or re-raises original if not convergence-related)
2. Call `_enrich_error_message` inside `_wrap_clapeyron_call` when an exception occurs and context is available

### Implementation Details

```python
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
    from ..exceptions import ClapeyronConvergenceError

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

    parts = [f"Clapeyron calculation failed to converge."]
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
```

### Integration in `_wrap_clapeyron_call`

The enrichment is already shown in the T-2 `_wrap_clapeyron_call` implementation. The key addition is:

```python
    except Exception as exc:
        # Re-raise already-classified errors
        if isinstance(exc, (ClapeyronConvergenceError, ...)):
            raise
        # Enrich with context if available
        if context:
            enriched = _enrich_error_message(exc, context)
            if enriched is not exc:
                raise enriched from exc
        raise _classify_julia_error(exc)
```

### Verification
- A mock function raising `RuntimeError('did not converge')` with context produces a `ClapeyronConvergenceError` containing model name, component list, T, and P
- A mock function raising `RuntimeError('some other error')` with context is classified normally (not enriched)
- Without context, exceptions are classified as before (backward compatible)

---

## Task T-6: Add Regression Tests

**File:** `tests/test_clapeyron_bridge.py` (extend existing)

### Steps

1. Add a new test section "F. Safeguard Tests" after the existing sections
2. Add a new test section "G. Mock Unavailable Backend Tests" using `unittest.mock.patch`
3. Add a new test section "H. Switch Point Coverage Tests" covering all factory functions
4. Add a `backend_switch` pytest fixture (optional but recommended per D-Claude discretion)

### Implementation Details

#### F. Safeguard Tests

```python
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
            ClapeyronBackend, _check_near_critical,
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

        water = Chemical('Water')    # dipole ~1.85 D
        ethanol = Chemical('Ethanol')  # dipole ~1.69 D
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            _check_component_model_compatibility((water, ethanol), 'PR')
            assert len(w) == 1
            assert "polar" in str(w[0].message).lower()

    def test_saft_with_large_molecule_warns(self):
        from thermosteam.equilibrium.clapeyron_backend import (
            _check_component_model_compatibility,
        )
        from thermosteam import Chemical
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
```

#### G. Mock Unavailable Backend Tests

```python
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

    def test_import_clapeyron_raises_when_unavailable(self):
        from unittest.mock import patch
        from thermosteam.equilibrium.clapeyron_backend import _import_clapeyron
        from thermosteam.exceptions import JuliaNotAvailableError

        with patch.object(
            'thermosteam.equilibrium.clapeyron_backend',
            'clapeyron_available',
            return_value=False,
        ):
            with pytest.raises(JuliaNotAvailableError):
                _import_clapeyron()
```

#### H. Switch Point Coverage Tests

```python
# %% H. Switch Point Coverage Tests

class TestAllSwitchPoints:
    """Verify every backend switch point returns the correct type."""

    def test_switch_point_create_vle(self):
        from thermosteam import settings
        from thermosteam.equilibrium import create_vle
        from thermosteam import Chemicals

        chemicals = Chemicals(['Water', 'Ethanol'])
        chemicals.compile()

        settings.thermo_backend = 'clapeyron'
        vle_cl = create_vle(chemicals=chemicals)
        assert 'Clapeyron' in type(vle_cl).__name__ or 'VLE' in type(vle_cl).__name__

        settings.thermo_backend = 'thermosteam'
        vle_ts = create_vle(chemicals=chemicals)
        assert type(vle_ts).__name__ == 'VLE'

        settings.thermo_backend = 'clapeyron'  # restore

    def test_switch_point_create_lle(self):
        from thermosteam import settings
        from thermosteam.equilibrium import create_lle
        from thermosteam import Chemicals

        chemicals = Chemicals(['Water', 'Ethanol'])
        chemicals.compile()

        settings.thermo_backend = 'clapeyron'
        lle_cl = create_lle(chemicals=chemicals)
        assert 'LLE' in type(lle_cl).__name__

        settings.thermo_backend = 'thermosteam'
        lle_ts = create_lle(chemicals=chemicals)
        assert type(lle_ts).__name__ == 'LLE'

        settings.thermo_backend = 'clapeyron'  # restore

    def test_switch_point_create_bubble_point(self):
        from thermosteam import settings
        from thermosteam.equilibrium import create_bubble_point
        from thermosteam import Chemicals

        chemicals = Chemicals(['Water', 'Ethanol'])
        chemicals.compile()

        settings.thermo_backend = 'clapeyron'
        bp_cl = create_bubble_point(chemicals=chemicals)
        assert 'Clapeyron' in type(bp_cl).__name__ or 'BubblePoint' in type(bp_cl).__name__

        settings.thermo_backend = 'thermosteam'
        bp_ts = create_bubble_point(chemicals=chemicals)
        assert type(bp_ts).__name__ == 'BubblePoint'

        settings.thermo_backend = 'clapeyron'  # restore

    def test_switch_point_create_dew_point(self):
        from thermosteam import settings
        from thermosteam.equilibrium import create_dew_point
        from thermosteam import Chemicals

        chemicals = Chemicals(['Water', 'Ethanol'])
        chemicals.compile()

        settings.thermo_backend = 'clapeyron'
        dp_cl = create_dew_point(chemicals=chemicals)
        assert 'Clapeyron' in type(dp_cl).__name__ or 'DewPoint' in type(dp_cl).__name__

        settings.thermo_backend = 'thermosteam'
        dp_ts = create_dew_point(chemicals=chemicals)
        assert type(dp_ts).__name__ == 'DewPoint'

        settings.thermo_backend = 'clapeyron'  # restore

    def test_switch_point_thermo_default_path(self):
        """Test that Thermo() respects backend setting for default Gamma/Phi."""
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
```

### Optional: pytest fixture for backend switching

```python
import pytest

@pytest.fixture
def backend_switch():
    """Temporarily switch thermo_backend and restore after test."""
    from thermosteam import settings
    original = settings.thermo_backend
    def _switch(value):
        settings.thermo_backend = value
    yield _switch
    settings.thermo_backend = original
```

### Verification
- All new tests pass when pyclapeyron is available
- Mock-based tests pass regardless of pyclapeyron availability
- `pytest -v tests/test_clapeyron_bridge.py` shows all sections A-H

---

## Task T-7: Add Skip Conditions to Existing 42 Tests

**Files:** Various in `tests/` (affected tests only)

### Steps

1. Identify existing tests that may fail under the `'clapeyron'` backend due to:
   - Missing COSMO-SAC sigma profiles
   - Different numerical results from legacy backend
   - Backend-specific API differences
2. Add `pytest.skip` with descriptive reason when a backend-specific failure occurs
3. Use `clapeyron_available()` to conditionally skip when pyclapeyron is not installed

### Implementation Pattern

For tests that use VLE/LLE and may fail under clapeyron backend:

```python
import pytest

try:
    import pyclapeyron
    HAS_PYCLAPEYRON = True
except ImportError:
    HAS_PYCLAPEYRON = False

requires_pyclapeyron = pytest.mark.skipif(
    not HAS_PYCLAPEYRON,
    reason="pyclapeyron not installed — install with: pip install pyclapeyron",
)


# In test classes that may hit backend-specific issues:
class TestSomeFeature:
    def test_vle_calculation(self):
        from thermosteam import settings
        if settings.thermo_backend == 'clapeyron' and not HAS_PYCLAPEYRON:
            pytest.skip("Clapeyron backend requires pyclapeyron")
        # ... rest of test
```

### Affected Test Files to Review

Based on D-13 (VLE/LLE-related and property-calculation tests), review these files for backend-specific failures:

| Test File | Likely Affected? | Action |
|-----------|-----------------|--------|
| `test_flash.py` | Yes | Add skip if COSMO data missing |
| `test_equilibrium_stages.py` | Yes | Add skip if backend-specific failure |
| `test_model.py` | Maybe | Review property calculation tests |
| `test_unit.py` | Maybe | Review stream VLE/LLE tests |
| `test_compressor.py` | Maybe | Review thermo property tests |
| `test_turbine.py` | Maybe | Review thermo property tests |
| `test_clapeyron_bridge.py` | No | Already handles availability |
| `test_cosmo_sac.py` | No | Already has `@requires_pyclapeyron` |

### Skip Message Template

```python
pytest.skip(
    "Backend-specific failure: {reason}. "
    "To run this test with the clapeyron backend, {action}. "
    "To use the legacy backend, set tmo.settings.thermo_backend = 'thermosteam'."
)
```

Example messages:
- `"COSMO-SAC sigma profiles missing for component X — add via add_cosmo_profile() or switch to thermosteam backend"`
- `"Numerical divergence at test conditions with Clapeyron backend — try adjusting T/P or switch to thermosteam backend"`

### Verification
- Run `python -m pytest tests/ -v` and verify no unexpected failures
- All skips show descriptive reasons (never silent)
- Tests pass on both `'clapeyron'` and `'thermosteam'` backends (with appropriate skips)

---

## Task T-8: Create Runnable Example Script

**Files:**
- `docs/tutorial/clapeyron_getting_started.py`
- `examples/clapeyron_getting_started.py` (identical copy)

### Steps

1. Create a standalone Python script that demonstrates the standard flow
2. Include inline comments explaining each step
3. Add a script header with requirements and installation hint
4. Copy to both locations

### Implementation

```python
# -*- coding: utf-8 -*-
"""
Getting Started with Clapeyron.jl in BioSTEAM
=============================================

This example shows how to run a VLE flash calculation using the
Clapeyron.jl thermodynamic backend in under 10 minutes.

Requirements:
  - biosteam + thermosteam (pip install biosteam)
  - pyclapeyron (pip install pyclapeyron)

For full Clapeyron.jl setup instructions, see:
  https://biosteam.readthedocs.io/en/latest/tutorial/Thermodynamic_engine.html
"""

import thermosteam as tmo

# ------------------------------------------------------------------
# Step 1: Set the thermodynamic backend
# ------------------------------------------------------------------
# 'clapeyron' uses Clapeyron.jl (default since Phase 1)
# 'thermosteam' uses the legacy thermo package
tmo.settings.thermo_backend = 'clapeyron'

# ------------------------------------------------------------------
# Step 2: Define chemicals
# ------------------------------------------------------------------
# Use standard chemical names ( lookups via PubChem/CAS )
chemicals = tmo.Chemicals(['Water', 'Ethanol'])
chemicals.compile()  # Required before use in Thermo

# ------------------------------------------------------------------
# Step 3: Create a Thermo property package
# ------------------------------------------------------------------
# Default model is COSMO-SAC (activity coefficients) + ideal gas (fugacity)
thermo = tmo.Thermo(chemicals)
print("Thermo package created:")
print(f"  Backend: {thermo._clapeyron_backend.model_name if thermo._clapeyron_backend else 'thermosteam'}")
print(f"  Chemicals: {[c.ID for c in thermo.chemicals]}")

# ------------------------------------------------------------------
# Step 4: Set as default for subsequent Stream creation
# ------------------------------------------------------------------
tmo.settings.set_thermo(thermo)

# ------------------------------------------------------------------
# Step 5: Create a Stream and run VLE flash
# ------------------------------------------------------------------
# 50/50 Water-Ethanol mixture at 351 K, 1 atm
stream = tmo.Stream('mixture', Water=50, Ethanol=50, T=351, P=101325)
print("\n--- Before VLE ---")
stream.show()

# Run isothermal-isobaric VLE flash
stream.vle(T=351, P=101325)

print("\n--- After VLE ---")
stream.show()

# ------------------------------------------------------------------
# Step 6: Inspect vapor and liquid compositions
# ------------------------------------------------------------------
vapor = stream['g']
liquid = stream['l']

print("\n--- Phase Compositions ---")
print(f"Vapor fraction: {stream.vapor_fraction:.3f}")
print(f"Vapor:   Water={vapor.imol['Water']:.2f}, Ethanol={vapor.imol['Ethanol']:.2f} mol/hr")
print(f"Liquid:  Water={liquid.imol['Water']:.2f}, Ethanol={liquid.imol['Ethanol']:.2f} mol/hr")

# ------------------------------------------------------------------
# Step 7: Compare with legacy backend (optional)
# ------------------------------------------------------------------
print("\n--- Comparison with thermosteam backend ---")
tmo.settings.thermo_backend = 'thermosteam'
thermo_ts = tmo.Thermo(chemicals)
tmo.settings.set_thermo(thermo_ts)

stream_ts = tmo.Stream('mixture_ts', Water=50, Ethanol=50, T=351, P=101325)
stream_ts.vle(T=351, P=101325)
print(f"thermosteam vapor fraction: {stream_ts.vapor_fraction:.3f}")
print(f"clapeyron vapor fraction:   {stream.vapor_fraction:.3f}")

# Restore default backend
tmo.settings.thermo_backend = 'clapeyron'
```

### Verification
- `python docs/tutorial/clapeyron_getting_started.py` runs without errors (when pyclapeyron is installed)
- `python examples/clapeyron_getting_started.py` produces identical output
- Script completes in under 30 seconds on a typical workstation
- Output shows meaningful VLE results (non-trivial vapor fraction for Water+Ethanol at 351 K)

---

## Task T-9: Run Full Regression Suite

### Steps

1. Run the expanded test suite:
   ```bash
   python -m pytest tests/test_clapeyron_bridge.py -v
   ```
2. Run all existing tests:
   ```bash
   python -m pytest tests/ -v --tb=short
   ```
3. Run the example script:
   ```bash
   python examples/clapeyron_getting_started.py
   ```
4. Document any failures and fix

### Verification
- All new tests in `test_clapeyron_bridge.py` pass (sections A-H)
- All 42 existing tests pass (zero regressions)
- Any skips show descriptive reasons
- Example script runs and produces expected output
- `tmo.settings.thermo_safeguards` toggles correctly

---

## Execution Order

```
T-1 (settings) ──┬──→ T-2 (near-critical) ──┐
                 ├──→ T-3 (NaN/Inf) ────────┤
                 ├──→ T-4 (compatibility) ──┼──→ T-6 (regression tests)
                 ├──→ T-5 (enrichment) ─────┤      │
                 │                          │      ↓
                 │                          └──→ T-9 (full suite)
                 │
T-8 (example) ───┘ (independent, can run in parallel with T-2–T-5)

T-7 (skip conditions) ──→ T-9 (full suite)
```

**Recommended wave execution:**
- **Wave 1:** T-1 (foundation — all other tasks depend on it)
- **Wave 2:** T-2, T-3, T-4, T-5 (safeguard implementations — independent of each other)
- **Wave 3:** T-8 (example script — independent)
- **Wave 4:** T-6 (regression tests — depends on T-1–T-5)
- **Wave 5:** T-7 (skip conditions — identify affected tests)
- **Wave 6:** T-9 (full suite — depends on T-6, T-7)

---

## Risks & Mitigations

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| Near-critical threshold (0.95) too aggressive | Medium | Medium | Threshold is a module constant; easy to tune. Start conservative, adjust based on test feedback. |
| Component-model compatibility warnings are noisy | Medium | Low | Warnings (not exceptions) allow users to proceed. Can be suppressed via `thermo_safeguards = False`. |
| `_wrap_clapeyron_call` signature change breaks existing callers | Low | High | The `context` parameter is keyword-only and optional. All existing calls without `context=` continue working. |
| Mock-based tests fail on different Python versions | Low | Medium | Use standard `unittest.mock` (stdlib) which is stable across Python 3.8+. Avoid `mock` backport. |
| Existing tests silently skip too much | Medium | Medium | D-15 mandates always showing skip reasons. Review skip messages in test output. |
| Example script requires pyclapeyron to verify | High | Low | Script is documentation; verification is manual. CI can skip if pyclapeyron unavailable. |

---

## Definition of Done

- [ ] `tmo.settings.thermo_safeguards` exists, defaults to `True`, and is toggleable
- [ ] Near-critical T/P detection raises `ClapeyronNumericalError` with specific chemical, threshold, and suggestion
- [ ] NaN/Inf result validation raises `ClapeyronNumericalError` with model and condition context
- [ ] Component-model compatibility checks issue `RuntimeWarning` for known problematic combinations
- [ ] Convergence errors are enriched with model name, component list, T, and P
- [ ] All safeguard checks respect `thermo_safeguards` setting (enabled = checks run, disabled = skipped)
- [ ] New regression tests cover: safeguards setting, near-critical detection, NaN/Inf validation, compatibility warnings, mock unavailable backend, all switch points
- [ ] Existing 42 tests pass with zero regressions
- [ ] Any backend-specific test skips show descriptive reasons (never silent)
- [ ] Runnable example script exists in both `docs/tutorial/` and `examples/`
- [ ] Example script demonstrates: set backend → define chemicals → create Thermo → create Stream → VLE flash → inspect results
- [ ] Full test suite (`pytest tests/`) passes

---

## Critical Files for Implementation

- `thermosteam/thermosteam/_settings.py` — T-1: `thermo_safeguards` setting
- `thermosteam/thermosteam/equilibrium/clapeyron_backend.py` — T-2 through T-5: safeguard implementations
- `thermosteam/thermosteam/exceptions.py` — Already has `ClapeyronNumericalError`; may need message refinement
- `tests/test_clapeyron_bridge.py` — T-6: extend with safeguard and mock tests
- `docs/tutorial/clapeyron_getting_started.py` — T-8: runnable example
