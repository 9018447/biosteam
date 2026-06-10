---
status: complete
phase: 01-bridge-interface-error-handling
source: PLAN.md
started: 2026-06-10T00:00:00Z
updated: 2026-06-10T00:00:00Z
---

## Current Test

[testing complete]

## Tests

### 1. Backend setting defaults to clapeyron
expected: `settings.thermo_backend` returns 'clapeyron' on a fresh import
result: pass

### 2. Switch backend to thermosteam
expected: `settings.thermo_backend = 'thermosteam'` then reading it returns 'thermosteam'
result: pass

### 3. Auto backend resolves to clapeyron
expected: `settings.thermo_backend = 'auto'` then reading it returns 'clapeyron'
result: pass

### 4. Invalid backend value silently falls back
expected: `settings.thermo_backend = 'magic'` then reading it returns 'clapeyron'
result: pass

### 5. Backend change clears cached Thermo
expected: After `settings.set_thermo(...)` and then `settings.thermo_backend = 'thermosteam'`, `settings._thermo` is removed so the next access rebuilds with the new backend
result: pass

### 6. Factory function creates Clapeyron-backed activity coefficients
expected: With `settings.thermo_backend = 'clapeyron'`, `create_activity_coefficients(chemicals)` returns a ClapeyronActivityCoefficients instance
result: pass

### 7. Factory function falls back to Dortmund under thermosteam backend
expected: With `settings.thermo_backend = 'thermosteam'`, `create_activity_coefficients(chemicals)` returns a DortmundActivityCoefficients instance
result: pass

### 8. Explicit class creation ignores global backend setting
expected: Even when `settings.thermo_backend = 'clapeyron'`, explicitly calling `DortmundActivityCoefficients(chemicals)` still works
result: pass

### 9. Wrapped Clapeyron error includes actionable suggestion
expected: A simulated ClapeyronBackend failure raises a ClapeyronError subclass and its `str(e)` contains "Suggestion:"
result: pass

### 10. JuliaNotAvailableError has installation guidance
expected: Importing and inspecting `JuliaNotAvailableError` shows a suggestion mentioning pip install pyclapeyron
result: pass

### 11. BIOSTEAM_VERBOSE_ERRORS includes original traceback
expected: With the env var set, a wrapped error's string includes traceback-like text
result: pass

### 12. New unit tests pass
expected: Running `tests/test_clapeyron_bridge.py` reports all 27 tests passing
result: pass

### 13. Core regression tests still pass
expected: Existing biosteam/thermosteam smoke tests (chemicals, streams, VLE) still pass under both backends
result: pass

## Summary

total: 13
passed: 13
issues: 0
pending: 0
skipped: 0
blocked: 0

## Gaps

[none]
