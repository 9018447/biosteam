# Phase 2: Robustness, Documentation & Test Hardening - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-06-10
**Phase:** 2-robustness-documentation-test-hardening
**Areas discussed:** Extreme-condition safeguards, Regression test strategy, Documentation format & location, Existing test backend compatibility

---

## 1. Extreme-Condition Numerical Safeguards

| Option | Description | Selected |
|--------|-------------|----------|
| A. ClapeyronBackend layer | Unified checks inside `_wrap_clapeyron_call` covering all 20+ methods | ✓ |
| B. VLE/LLE caller layer | Pre-flight checks in vle.py / lle.py | |
| C. Both layers | Backend + caller checks | |

**User's choice:** A — ClapeyronBackend layer
**Follow-up Q2 (failure handling):** 抛异常 (raise ClapeyronNumericalError)
**Follow-up Q3 (check items):** All four — T/P near-critical threshold, NaN/Inf detection, iterative convergence context, component-model compatibility
**Follow-up Q4 (configuration):** Toggleable via `tmo.settings.thermo_safeguards` (default True)
**Notes:** Leverages existing `_wrap_clapeyron_call` from Phase 1 as the natural extension point.

---

## 2. Regression Test Strategy

| Option | Description | Selected |
|--------|-------------|----------|
| A. Shallow | Verify factory functions return correct type | ✓ |
| B. Medium | Verify results within reasonable range | |
| C. Deep | Verify numerical consistency between backends | |

**User's choice:** A — Shallow
**Follow-up Q2 (unavailable pyclapeyron):** Mock the module with unittest.mock
**Follow-up Q3 (coverage scope):** All switch points (factory functions + _thermo + settings + exceptions + availability)
**Follow-up Q4 (existing 42 tests):** Leave unchanged; new tests cover backend switching
**Notes:** Numerical consistency between backends rejected as out-of-scope for regression; different models inherently give different results.

---

## 3. Documentation Format & Location

| Option | Description | Selected |
|--------|-------------|----------|
| Python script | `.py` file, runnable directly | ✓ |
| Jupyter notebook | `.ipynb` with outputs | |
| Sphinx doctest | Inline docstring examples | |

**User's choice:** Python script
**Follow-up Q2 (location):** Both `docs/tutorial/` and `examples/`
**Follow-up Q3 (content depth):** Standard flow (install → set backend → Stream → VLE flash → results)
**Follow-up Q4 (installation instructions):** Link to external docs (not inline)
**Notes:** Tutorial version in docs/ is streamlined; examples/ version is canonical runnable script.

---

## 4. Existing Test Backend Compatibility

| Option | Description | Selected |
|--------|-------------|----------|
| VLE/LLE related | Tests involving phase equilibrium | ✓ |
| Property calculation | Tests involving thermodynamic properties | ✓ |
| All 42 | Every existing test | ✓ |
| Known COSMO gaps | Only tests with missing data | ✓ |

**User's choice:** All options selected (comprehensive coverage of affected tests)
**Follow-up Q2 (failure handling):** Auto-skip with reason
**Follow-up Q3 (skip diagnostics):** Always show reason (never silent)
**Follow-up Q4 (long-term goal):** No dual-backend mandate for existing tests
**Notes:** User selected all impact-scope options; interpreted as "comprehensively identify affected tests, then skip with reason."

---

## Claude's Discretion

- Exact near-critical threshold values (0.95×Tc/Pc starting point)
- Exact wording of error/skip messages
- Example script structure (procedural vs class-based)
- Whether to add a pytest fixture for backend switching

## Deferred Ideas

- Numerical consistency testing between backends (out of scope)
- Jupyter notebook tutorial version (defer to Phase 4)
- Full flowsheet example (too deep for 10-min onboarding)
- CI matrix testing across both backends (out of scope)
