# Phase 2: Robustness, Documentation & Test Hardening - Context

**Gathered:** 2026-06-10
**Status:** Ready for planning

<domain>
## Phase Boundary

Safeguard the Clapeyron.jl thermodynamic backend against numerical instability at extreme conditions (near-critical T/P), provide runnable getting-started documentation for new users, and harden the test suite against regressions across all thermosteam/Clapeyron.jl switch points.

**Requirements:** THERMO-03 (Edge case robustness), THERMO-04 (Documentation & examples), THERMO-05 (Regression test hardening)

**Success criteria:**
1. VLE/LLE calculations at near-critical conditions run without numerical instability or silent wrong answers
2. A new user can set up a Clapeyron.jl-powered simulation from scratch in under 10 minutes following a runnable example
3. All 42 existing tests pass; new bridge-layer tests cover every switch point between backends

</domain>

<decisions>
## Implementation Decisions

### 1. Extreme-Condition Numerical Safeguards (THERMO-03)

- **D-01:** Safeguard layer: **ClapeyronBackend layer** — all checks live inside `ClapeyronBackend` calculation methods (bubble_pressure, tp_flash, etc.), leveraging the existing `_wrap_clapeyron_call` as the unified entry point.
- **D-02:** Failure behavior: **Raise exception** — on detection of extreme conditions or numerical failure, raise `ClapeyronNumericalError` with actionable suggestion. No silent degradation or automatic fallback.
- **D-03:** Check items (all enabled):
  - T/P near-critical threshold: flag when T > 0.95×Tc or P > 0.95×Pc
  - NaN/Inf result detection: validate calculation outputs
  - Iterative convergence context: enrich existing `_wrap_clapeyron_call` failure messages with specific context (model, conditions, suggested fix)
  - Component-model compatibility: verify polarity/molecular weight alignment with selected EOS/activity model
- **D-04:** Configuration: **Toggleable via `tmo.settings.thermo_safeguards`** — default `True`, advanced users can disable. Follows existing `tmo.settings` pattern from Phase 1.

### 2. Regression Test Strategy (THERMO-05)

- **D-05:** Test depth: **Shallow** — verify factory functions return correct type for the active backend. Do NOT verify numerical consistency between backends (different models give different results; that comparison belongs in model validation, not regression testing).
- **D-06:** Unavailable pyclapeyron: **Mock the module** — use `unittest.mock` to simulate ImportError and verify `JuliaNotAvailableError` is raised correctly. Cover both available and unavailable paths.
- **D-07:** Coverage scope: **All switch points** — factory functions (`create_*`), `_thermo` default path, `__init__` exports, `settings` setter, exception classifiers, and `clapeyron_available()`.
- **D-08:** Existing 42 tests: **Leave unchanged** — they run on the default backend. New dedicated tests cover backend switching. Do NOT duplicate the 42 tests across both backends.

### 3. Documentation & Examples (THERMO-04)

- **D-09:** Format: **Standalone Python script** — `.py` file, no Jupyter dependency. Runnable with `python example.py`.
- **D-10:** Location: **Both `docs/tutorial/` and `examples/`** — tutorial version is streamlined with inline comments; examples/ version is the canonical runnable script.
- **D-11:** Content depth: **Standard flow** — install → set backend → define chemicals → create Stream → run VLE flash → inspect vapor/liquid compositions. Not a full flowsheet (that's too deep for 10-minute onboarding).
- **D-12:** Installation instructions: **Link to external docs** — script header references `pip install pyclapeyron` and points to thermosteam docs for full Julia/Clapeyron setup. Keep script focused on API usage.

### 4. Existing Test Backend Compatibility

- **D-13:** Affected tests: **VLE/LLE-related and property-calculation tests** — tests involving phase equilibrium or thermodynamic property calculations may behave differently under `'clapeyron'` backend.
- **D-14:** Failure handling: **Auto-skip with reason** — if a test fails under `'clapeyron'` due to missing COSMO data or other backend-specific issue, `pytest.skip` with descriptive message (e.g., "COSMO-SAC profiles missing — install pyclapeyron or add sigma profiles").
- **D-15:** Skip diagnostics: **Always show reason** — never silent-skip. The skip message helps users understand why certain tests didn't run.
- **D-16:** Long-term goal: **No dual-backend mandate** — the 42 existing tests are backend-agnostic in intent; backend selection is covered by new dedicated tests. Do NOT require all 42 tests to pass on both backends.

### Claude's Discretion

- Exact threshold values for near-critical detection (0.95×Tc/Pc is a starting point; can be refined during implementation).
- Exact wording of skip messages and safeguard error messages.
- Structure of the example script (class-based vs procedural, helper functions, etc.).
- Whether to add a `pytest` fixture for backend switching (recommended but not mandated).

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project Documents
- `.planning/ROADMAP.md` § "Phase 2: Robustness, Documentation & Test Hardening" — Goal, success criteria, requirements mapping (THERMO-03, THERMO-04, THERMO-05)
- `.planning/REQUIREMENTS.md` § "Thermodynamic Integration" — THERMO-03, THERMO-04, THERMO-05 definitions
- `.planning/phases/01-bridge-interface-error-handling/01-CONTEXT.md` — Phase 1 decisions (thermo_backend setting, exception hierarchy, factory functions) that Phase 2 builds upon

### Code Files
- `thermosteam/thermosteam/equilibrium/clapeyron_backend.py` — `ClapeyronBackend` class, `_wrap_clapeyron_call()` — where safeguards are injected
- `thermosteam/thermosteam/exceptions.py` — Existing and new `ClapeyronError` hierarchy
- `thermosteam/thermosteam/_settings.py` — Where `thermo_safeguards` setting is added
- `tests/test_clapeyron_bridge.py` — Phase 1 tests to extend
- `tests/` — Existing 42 test files to analyze for backend impact

### Documentation
- `docs/` — Sphinx documentation structure for tutorial placement
- `docs/tutorial/` — Target location for Clapeyron.jl getting-started tutorial

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- **`_wrap_clapeyron_call()`** (`clapeyron_backend.py`): Already wraps all Clapeyron calculations. Natural extension point for adding NaN/Inf validation and near-critical pre-flight checks.
- **`ClapeyronError` hierarchy** (`exceptions.py`): `ClapeyronNumericalError` already exists. Safeguard failures raise this subclass directly.
- **`tmo.settings` infrastructure** (`_settings.py`): Adding `thermo_safeguards` follows the same pattern as `thermo_backend` from Phase 1.
- **`test_clapeyron_bridge.py`**: Phase 1 tests provide the test scaffold to extend with mock-based unavailable-backend tests.

### Established Patterns
- **Unified wrapping**: All Clapeyron calculations go through `_wrap_clapeyron_call`. Adding checks there covers all 20+ methods at once.
- **Settings-based toggles**: Phase 1 established `tmo.settings.thermo_backend`. Phase 2 follows with `tmo.settings.thermo_safeguards`.
- **Exception subclassing**: All Clapeyron errors subclass `ClapeyronError` which subclasses `RuntimeError`. Safeguards follow this pattern.
- **Phase 1's `_chemical_to_clapeyron_name` and `_build_model`**: Used for component-model compatibility checks (know chemical properties → check against model requirements).

### Integration Points
- **`ClapeyronBackend.__init__` / `_build_model`**: Component-model compatibility checks happen at model construction time.
- **`ClapeyronBackend` calculation methods** (bubble_pressure, tp_flash, etc.): Near-critical and NaN/Inf checks happen inside `_wrap_clapeyron_call`.
- **`pytest` suite**: New tests extend `test_clapeyron_bridge.py`. Skip conditions use `clapeyron_available()` from Phase 1.
- **`docs/tutorial/` and `examples/`**: New example script integrates with existing documentation structure.

</code_context>

<specifics>
## Specific Ideas

- The `_wrap_clapeyron_call` wrapper from Phase 1 is the ideal single point to add NaN/Inf detection — one change covers all 20 calculation methods.
- Critical property data (Tc, Pc) is already available on `Chemical` objects via `thermosteam`'s built-in database. Near-critical checks can use `chemicals.Tc` and `chemicals.Pc` arrays.
- The example script should use Water+Ethanol (familiar to chemical engineers) and show the difference between `'clapeyron'` and `'thermosteam'` backends by toggling the setting.
- Skip messages should reference Phase 1's `JuliaNotAvailableError` suggestion format for consistency.

</specifics>

<deferred>
## Deferred Ideas

- **Numerical consistency testing between backends** — comparing thermosteam vs Clapeyron.jl results for identical inputs. Rejected as regression scope; belongs in model-validation or benchmarking work.
- **Jupyter notebook version of the tutorial** — deferred to Phase 4 (skills) where interactive examples may be more relevant.
- **Full flowsheet example** (Mixer + Flash + distillation) — too deep for 10-minute onboarding; belongs in BioSTEAM's existing tutorial series, not Phase 2.
- **CI matrix testing across both backends** — deferred; current scope covers unit-level backend switching, not full CI matrix.

</deferred>

---

*Phase: 2-Robustness, Documentation & Test Hardening*
*Context gathered: 2026-06-10*
