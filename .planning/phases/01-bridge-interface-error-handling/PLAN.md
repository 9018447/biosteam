# Phase 1: Bridge Interface & Error Handling — Execution Plan

**Phase:** 1  
**Goal:** The Clapeyron.jl bridge feels like a native BioSTEAM component, not a bolt-on, and every failure tells the user what to do next  
**Requirements:** THERMO-01, THERMO-02  
**Success Criteria:**
1. A developer can switch between thermosteam and Clapeyron.jl backends using a single, consistent API pattern across all 9 migrated modules
2. When a Clapeyron.jl calculation fails, the error message explains the failure in process-engineering terms and suggests a concrete next step
3. When `thermo_backend='clapeyron'` and Julia/pyclapeyron is unavailable, a clear `JuliaNotAvailableError` is raised with installation guidance. The legacy thermosteam backend is used only when the user explicitly sets `thermo_backend='thermosteam'`.

---

## Decisions Snapshot

| ID | Decision | Location |
|----|----------|----------|
| D-01 | Global settings mode: `tmo.settings.thermo_backend` | `_settings.py` |
| D-03 | Default: `'clapeyron'` | `_settings.py` |
| D-05 | Custom exception hierarchy with `ClapeyronError` base | `exceptions.py` |
| D-08 | Minimal + dynamic: 4 core subclasses + `UnknownClapeyronError` | `exceptions.py` |
| D-09 | Explicit failure on unavailable backend | `clapeyron_backend.py`, `__init__.py` |
| D-10 | Import-time detection | `clapeyron_backend.py` |
| D-12 | `auto` ≡ `clapeyron` — fails explicitly if unavailable | `_settings.py` |
| D-13 | Code-only configuration | `_settings.py` |
| D-14 | Invalid value handling: silent fallback to default | `_settings.py` |
| D-15 | Effect timing: immediate global — affects existing and future objects | `_settings.py`, `_thermo.py` |
| D-16 | Valid values: `'clapeyron'`, `'thermosteam'`, `'auto'` | `_settings.py` |

---

## Task Overview

| Task | Description | Estimated Effort | Dependencies |
|------|-------------|------------------|--------------|
| T-1 | Add `thermo_backend` setting to `ProcessSettings` | Small | None |
| T-2 | Create `ClapeyronError` exception hierarchy | Small | None |
| T-3 | Add error wrapping and classification to `ClapeyronBackend` | Medium | T-2 |
| T-4 | Add import-time availability detection | Small | None |
| T-5a | Unify switch points — property coefficient modules (3) | Small | T-1, T-4 |
| T-5b | Unify switch points — equilibrium modules + wiring (6) | Medium | T-1, T-4, T-5a |
| T-6 | Add unit tests for bridge interface and error handling | Medium | T-1–T-5b |
| T-7 | Run full regression test suite (42 tests) | Small | T-6 |

---

## Task T-1: Add `thermo_backend` Setting to `ProcessSettings`

**File:** `thermosteam/thermosteam/_settings.py`

### Steps

1. Add `_thermo_backend` to `ProcessSettings.__slots__` (default: `'clapeyron'`)
2. Add `thermo_backend` property with getter/setter:
   - Getter: returns `self._thermo_backend`
   - Setter: validates value is `'clapeyron'` or `'thermosteam'`; invalid values silently fall back to `'clapeyron'`
3. Add `_clapeyron_available` module-level flag (set during import based on pyclapeyron availability)
4. Add `set_thermo_backend()` convenience method for backward compatibility

### Implementation Details

```python
# In ProcessSettings.__slots__, add:
'_thermo_backend',

# Property:
@property
def thermo_backend(self) -> str:
    return self._thermo_backend

@thermo_backend.setter
def thermo_backend(self, value: str):
    if value == 'auto':
        value = 'clapeyron'  # D-12: auto ≡ clapeyron
    elif value not in ('clapeyron', 'thermosteam'):
        value = 'clapeyron'  # D-14: invalid values silently fall back
    self._thermo_backend = value
    # D-15: immediate global effect — clear cached thermo so next access re-creates
    if hasattr(self, '_thermo'):
        delattr(self, '_thermo')

# In __init__ or default setup:
settings._thermo_backend = 'clapeyron'
```

### Verification
- `settings.thermo_backend` returns `'clapeyron'` by default
- `settings.thermo_backend = 'thermosteam'` sets correctly
- `settings.thermo_backend = 'auto'` resolves to `'clapeyron'`
- `settings.thermo_backend = 'invalid'` silently falls back to `'clapeyron'`
- After changing `thermo_backend`, `settings._thermo` is cleared (if cached) so next access re-creates with the new backend

---

## Task T-2: Create `ClapeyronError` Exception Hierarchy

**File:** `thermosteam/thermosteam/exceptions.py`

### Steps

1. Add `ClapeyronError` base class (subclass of `RuntimeError`)
2. Add 4 core subclasses:
   - `ClapeyronConvergenceError` — Iteration did not converge
   - `ClapeyronModelError` — Model incompatible with chemical system
   - `ClapeyronNumericalError` — Numerical instability (NaN, Inf, singular matrix)
   - `JuliaNotAvailableError` — pyclapeyron/Julia not installed or importable
3. Add `UnknownClapeyronError` — Catch-all with dynamic `error_type` attribute
4. Each exception stores:
   - `original_error`: the original Julia exception (for debugging)
   - `suggestion`: actionable suggestion string
5. Add all new exceptions to `__all__`

### Suggestion Templates

| Exception | Default Suggestion |
|-----------|-------------------|
| `ClapeyronConvergenceError` | "Try adjusting initial guesses or temperature/pressure conditions." |
| `ClapeyronModelError` | "This model may not support the given components. Try a different EOS or activity coefficient model." |
| `ClapeyronNumericalError` | "The calculation encountered numerical issues. Try a different model or check input ranges." |
| `JuliaNotAvailableError` | "Install pyclapeyron: pip install pyclapeyron" |
| `UnknownClapeyronError` | "An unexpected error occurred. Try a different model or check your inputs." |

### Verification
- All exception classes are importable from `thermosteam.exceptions`
- Each exception carries `original_error` and `suggestion` attributes
- `str(e)` returns the user-facing message (not the Julia traceback)
- `BIOSTEAM_VERBOSE_ERRORS=1` includes original traceback in message

---

## Task T-3: Add Error Wrapping to `ClapeyronBackend`

**File:** `thermosteam/thermosteam/equilibrium/clapeyron_backend.py`

### Steps

1. Add `_classify_julia_error(exc)` helper function:
   - Inspect exception type, message, and traceback
   - Map to appropriate `ClapeyronError` subclass
   - Return classified exception instance
2. Add `_wrap_clapeyron_call(fn, *args, **kwargs)` helper:
   - Wraps any pyclapeyron call in try/except
   - Catches exceptions, classifies them, re-raises as `ClapeyronError`
   - Respects `BIOSTEAM_VERBOSE_ERRORS` environment variable
3. Apply wrapping to all `ClapeyronBackend` calculation methods:
   - `bubble_pressure`, `bubble_temperature`
   - `dew_pressure`, `dew_temperature`
   - `tp_flash`, `ph_flash`, `ps_flash`
   - `activity_coefficient`, `ln_activity_coefficient`, `fugacity_coefficient`
   - `lle_pressure`, `lle_temperature`
   - `enthalpy`, `entropy`, `volume`, `gibbs_free_energy`, `heat_capacity_cp`, `heat_capacity_cv`
   - `saturation_pressure`, `saturation_temperature`
4. Add `_get_error_suggestion(error_type, original_msg)` helper for context-aware suggestions

### Error Classification Heuristics

```python
def _classify_julia_error(exc):
    msg = str(exc).lower()
    tb = traceback.format_exc() if os.getenv('BIOSTEAM_VERBOSE_ERRORS') else ''

    if 'convergence' in msg or 'did not converge' in msg or 'failed to converge' in msg:
        return ClapeyronConvergenceError(str(exc), original_error=exc)
    elif 'not supported' in msg or 'model' in msg or 'component' in msg:
        return ClapeyronModelError(str(exc), original_error=exc)
    elif 'nan' in msg or 'inf' in msg or 'singular' in msg or 'domain error' in msg:
        return ClapeyronNumericalError(str(exc), original_error=exc)
    else:
        return UnknownClapeyronError(str(exc), original_error=exc, error_type=type(exc).__name__)
```

### Verification
- Each wrapped method raises `ClapeyronError` subclass (not raw Julia exception)
- Error messages contain actionable suggestions
- `BIOSTEAM_VERBOSE_ERRORS=1` preserves full traceback
- Existing functionality unchanged (same return values on success)

---

## Task T-4: Add Import-Time Availability Detection

**File:** `thermosteam/thermosteam/equilibrium/clapeyron_backend.py`

### Steps

1. At module level, add `_clapeyron_available` boolean flag
2. In `_import_clapeyron()`, on ImportError:
   - Set `_clapeyron_available = False`
   - Raise `JuliaNotAvailableError` with installation guidance
3. Add `clapeyron_available()` public function:
   - Returns `True` if pyclapeyron is importable
   - Used by settings and other modules to check backend availability
4. In `__init__.py`, import `clapeyron_available` and expose it

### Implementation

```python
_clapeyron_available = None  # None = not checked yet, True/False = cached result

def clapeyron_available():
    global _clapeyron_available
    if _clapeyron_available is None:
        try:
            import pyclapeyron
            _clapeyron_available = True
        except ImportError:
            _clapeyron_available = False
    return _clapeyron_available

def _import_clapeyron():
    if not clapeyron_available():
        raise JuliaNotAvailableError(
            "The Clapeyron backend requires pyclapeyron. "
            "Install it with: pip install pyclapeyron"
        )
    global _cl
    if _cl is None:
        import pyclapeyron as _cl_mod
        _cl = _cl_mod
    return _cl
```

### Verification
- `clapeyron_available()` returns `True` when pyclapeyron is installed
- `clapeyron_available()` returns `False` when pyclapeyron is not installed
- Calling any `ClapeyronBackend` method without pyclapeyron raises `JuliaNotAvailableError`

---

## Task T-5a: Unify Switch Points — Property Coefficient Modules

**Files:** `activity_coefficients.py`, `fugacity_coefficients.py`, `poyinting_correction_factors.py`

### Steps

1. **In each module**, add `get_backend_class()` helper:
   - Reads `settings.thermo_backend`
   - Returns Clapeyron class when `'clapeyron'`, legacy class when `'thermosteam'`
   - Applied to automatic/default creation paths only

2. **Add factory functions to each module's `__all__`:**
   - `create_activity_coefficients(chemicals, **kwargs)`
   - `create_fugacity_coefficients(chemicals, **kwargs)`
   - `create_poyinting_correction(chemicals, **kwargs)`

3. **Factory function pattern:**
   ```python
   def create_activity_coefficients(chemicals, **kwargs):
       if settings.thermo_backend == 'clapeyron':
           return ClapeyronActivityCoefficients(chemicals, **kwargs)
       return DortmundActivityCoefficients(chemicals, **kwargs)
   ```

## Task T-5b: Unify Switch Points — Equilibrium Modules + Wiring

**Files:** `vle.py`, `lle.py`, `bubble_point.py`, `dew_point.py`, `_thermo.py`, `__init__.py`

### Steps

1. **In each equilibrium module** (`vle.py`, `lle.py`, `bubble_point.py`, `dew_point.py`):
   - Add `get_backend_class()` helper following same pattern as T-5a
   - Add factory function: `create_vle()`, `create_lle()`, `create_bubble_point()`, `create_dew_point()`

2. **In `__init__.py`:**
   - Import and expose all factory functions from submodules
   - Document that explicit class names bypass the global setting
   - Keep existing explicit classes in `__all__` for backward compatibility

3. **In `_thermo.py`:**
   - When `Thermo` object is constructed with default `Gamma`, `Phi`, `PCF`:
   - Check `settings.thermo_backend` and select appropriate defaults
   - Default when `'clapeyron'`: `ClapeyronActivityCoefficients`, `ClapeyronFugacityCoefficients`
   - Default when `'thermosteam'`: existing defaults (`DortmundActivityCoefficients`, etc.)
   - When backend setting changes (T-1 clears `_thermo`), next `settings.thermo` access creates fresh `Thermo` with new defaults

### Module-by-Module Mapping

| Module | Clapeyron Class | Legacy Class | Factory Function |
|--------|----------------|--------------|------------------|
| `activity_coefficients.py` | `ClapeyronActivityCoefficients` | `DortmundActivityCoefficients` | `create_activity_coefficients()` |
| `fugacity_coefficients.py` | `ClapeyronFugacityCoefficients` | `PRFugacityCoefficients` | `create_fugacity_coefficients()` |
| `poyinting_correction_factors.py` | `ClapeyronPoyintingCorrectionFactors` | `MockPoyintingCorrectionFactors` | `create_poyinting_correction()` |
| `vle.py` | `ClapeyronVLE` | `VLE` | `create_vle()` |
| `lle.py` | `ClapeyronLLE` | `LLE` | `create_lle()` |
| `bubble_point.py` | `ClapeyronBubblePoint` | `BubblePoint` | `create_bubble_point()` |
| `dew_point.py` | `ClapeyronDewPoint` | `DewPoint` | `create_dew_point()` |

### Verification
- `settings.thermo_backend = 'clapeyron'` → new `Thermo` objects use Clapeyron classes by default
- `settings.thermo_backend = 'thermosteam'` → new `Thermo` objects use legacy classes by default
- Explicit class instantiation (e.g., `PRFugacityCoefficients(...)`) works regardless of setting
- **D-15 (Immediate Global):** Changing `thermo_backend` clears cached `settings._thermo`; next access to `settings.thermo` creates a fresh `Thermo` with the new backend. Existing `Thermo` objects held by user code retain their original backend (Python object reference semantics — cannot be overridden without breaking object identity).

---

## Task T-6: Add Unit Tests

**File:** `tests/test_clapeyron_bridge.py` (new — follows existing project test location convention)

### Test Categories

#### A. Settings Tests
- `test_default_backend_is_clapeyron` — Verify default value
- `test_set_backend_thermosteam` — Verify setter works
- `test_set_backend_auto_resolves_to_clapeyron` — D-12: auto ≡ clapeyron
- `test_set_backend_invalid_silently_falls_back` — Invalid value handling (D-14)
- `test_backend_change_clears_cached_thermo` — D-15: immediate global effect
- `test_backend_affects_new_thermo_objects` — Integration with Thermo creation

#### B. Exception Hierarchy Tests
- `test_clapeyron_error_has_suggestion` — Base class behavior
- `test_convergence_error_suggestion` — Specific subclass
- `test_model_error_suggestion` — Specific subclass
- `test_numerical_error_suggestion` — Specific subclass
- `test_julia_not_available_error` — Availability error
- `test_unknown_error_dynamic_type` — Unknown fallback
- `test_verbose_errors_includes_traceback` — Environment variable behavior

#### C. Error Wrapping Tests
- `test_bubble_pressure_raises_clapeyron_error_on_failure` — Method-level wrapping
- `test_error_message_contains_suggestion` — User-facing message quality
- `test_original_error_stored_in_attribute` — Debuggability

#### D. Availability Tests
- `test_clapeyron_available_when_installed` — Positive case
- `test_clapeyron_unavailable_when_not_installed` — Negative case
- `test_backend_method_raises_when_unavailable` — Error on use

#### E. Factory/Integration Tests
- `test_factory_returns_clapeyron_when_backend_is_clapeyron` — Factory function
- `test_factory_returns_legacy_when_backend_is_thermosteam` — Factory function
- `test_explicit_class_ignores_global_setting` — Backward compatibility
- `test_all_nine_modules_respect_setting` — End-to-end

### Verification
- All new tests pass
- Test file follows existing test conventions (pytest, fixtures)

---

## Task T-7: Run Full Regression Test Suite

### Steps

1. Run existing 42 tests:
   ```bash
   python -m pytest thermosteam/thermosteam/equilibrium/tests/ -v
   ```
2. Verify zero regressions (all 42 tests pass)
3. Document any failures and fix

### Verification
- All 42 existing tests pass
- No changes in test output (same pass/fail status as before Phase 1)

---

## Execution Order

```
T-1 (settings) ──┐
                 ├──→ T-5a (property modules) ──→ T-5b (equilibrium + wiring)
T-4 (detection) ─┘                                      │
                                                        ↓
T-2 (exceptions) ──→ T-3 (error wrapping) ───────────→ T-6 (tests) ──→ T-7 (regression)
```

**Recommended wave execution:**
- **Wave 1:** T-1, T-2, T-4 (independent foundation tasks)
- **Wave 2:** T-3 (depends on T-2), T-5a (depends on T-1, T-4)
- **Wave 3:** T-5b (depends on T-5a)
- **Wave 4:** T-6 (depends on T-3, T-5b)
- **Wave 5:** T-7 (depends on T-6)

---

## Risks & Mitigations

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| Changing `_settings.py` breaks existing settings usage | Low | High | T-1 adds only a new property; existing properties untouched. Verify with regression tests. |
| Exception wrapping catches too broadly | Medium | Medium | Use specific Julia error patterns; reserve `UnknownClapeyronError` for truly unknown cases. Test with mock exceptions. |
| Factory functions create naming conflicts | Low | Low | Use `create_` prefix to avoid collision with class names. |
| `BIOSTEAM_VERBOSE_ERRORS` env var not respected | Low | Low | Test explicitly in T-6. |

---

## Definition of Done

- [ ] `tmo.settings.thermo_backend` works with `'clapeyron'` and `'thermosteam'`
- [ ] All 5 exception classes are defined and importable
- [ ] All `ClapeyronBackend` calculation methods wrap errors with suggestions
- [ ] Import-time pyclapeyron detection works
- [ ] All 9 migrated modules respect the global backend setting (T-5a + T-5b)
- [ ] New unit tests cover settings, exceptions, error wrapping, availability, and factories
- [ ] All 42 existing tests pass (zero regressions)
- [ ] `BIOSTEAM_VERBOSE_ERRORS=1` shows full Julia traceback
