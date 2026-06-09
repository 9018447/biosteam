# Phase 1: Bridge Interface & Error Handling - Context

**Gathered:** 2026-06-10
**Status:** Ready for planning

<domain>
## Phase Boundary

Unify thermosteam/Clapeyron.jl switch points across all 9 migrated modules (vle, lle, bubble_point, dew_point, activity_coefficients, fugacity_coefficients, poyinting_correction, _thermo, __init__) using a single consistent API pattern. Replace raw Julia stack traces with actionable error messages in process-engineering terms. Ensure the fallback path to thermosteam is well-defined when Clapeyron.jl is unavailable.

</domain>

<decisions>
## Implementation Decisions

### Bridge API Unification
- **D-01:** Core mechanism: **Global settings mode** — `tmo.settings.thermo_backend = 'clapeyron' | 'thermosteam'` controls backend selection. Follows BioSTEAM's existing `tmo.settings` pattern.
- **D-02:** Control granularity: **All unified** — a single `thermo_backend` setting controls all 9 migrated modules simultaneously. No per-module or per-category overrides in Phase 1.
- **D-03:** Default value: **`'clapeyron'`** — the enhanced backend is the default. Aligns with project decision to use Clapeyron.jl as primary thermo backend.
- **D-04:** Backward compatibility: **Preserve explicit class names** — `ClapeyronFugacityCoefficients`, `PRFugacityCoefficients`, etc. remain directly instantiable. Global setting only affects automatic/default creation paths.

### Error Message Design
- **D-05:** Core strategy: **Custom exception hierarchy** — create `ClapeyronError` base class with subclasses, unified into thermosteam's existing exception ecosystem (`thermosteam/thermosteam/exceptions.py`).
- **D-06:** Suggestion depth: **Generic suggestions** — predefined message templates (e.g., "Try a different EOS", "Check your temperature/pressure range"). Low maintenance, covers main scenarios.
- **D-07:** Traceback exposure: **Environment variable control** — `BIOSTEAM_VERBOSE_ERRORS=1` shows full original Julia traceback; default shows only cleaned messages.
- **D-08:** Exception taxonomy: **Minimal + dynamic** — core subclasses for common cases (convergence, model incompatible, numerical instability, Julia not available) plus `UnknownClapeyronError` with dynamic `error_type` attribute for edge cases.

### Automatic Fallback Strategy
- **D-09:** Fallback behavior: **Explicit failure** — when `thermo_backend='clapeyron'` and Julia/pyclapeyron is unavailable, raise `JuliaNotAvailableError` with installation guidance. No silent degradation.
- **D-10:** Detection timing: **Import-time detection** — check pyclapeyron availability when thermosteam equilibrium module is imported. Fail early, fail clearly.
- **D-11:** Installation guidance: **Simple reference** — error message includes `pip install pyclapeyron` and pointer to docs. Concise, not a full installation guide.
- **D-12:** `auto` behavior: **`auto` ≡ `clapeyron`** — auto detects Julia availability and fails explicitly if unavailable. Same behavior as explicit `'clapeyron'` for consistency.

### Configuration Control Interface
- **D-13:** Configuration method: **Code-only** — `tmo.settings.thermo_backend = '...'` is the only supported configuration mechanism. No env vars or config files in Phase 1.
- **D-14:** Invalid value handling: **Silent fallback to default** — invalid values silently fall back to `'clapeyron'`. Non-blocking behavior.
- **D-15:** Effect timing: **Immediate global** — setting change affects all existing and future objects immediately. Simplest semantic.
- **D-16:** Valid values: **`'clapeyron'`, `'thermosteam'`** — two explicit values only. No `auto` or `legacy` aliases.

### Claude's Discretion
- Exception subclass naming and exact hierarchy depth (within the "minimal + dynamic" constraint).
- Exact wording of generic suggestion templates.
- Where to inject the `thermo_backend` check in the existing `tmo.settings` property chain.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project Documents
- `.planning/ROADMAP.md` § "Phase 1: Bridge Interface & Error Handling" — Goal, success criteria, requirements mapping (THERMO-01, THERMO-02)
- `.planning/REQUIREMENTS.md` § "Thermodynamic Integration" — THERMO-01 (Unified bridge interface) and THERMO-02 (Enhanced error handling) definitions
- `.planning/PROJECT.md` § "Key Decisions" — Prior decisions on Clapeyron.jl as primary backend, thermosteam as fallback

### Code Files
- `thermosteam/thermosteam/equilibrium/clapeyron_backend.py` — `ClapeyronBackend` class, `_import_clapeyron()`, `_build_model()`, all calculation methods. Core implementation to wrap/unify.
- `thermosteam/thermosteam/equilibrium/__init__.py` — Module exports and entry points. Where unified factory/selection logic will be exposed.
- `thermosteam/thermosteam/exceptions.py` — Existing exception hierarchy (`InfeasibleRegion`, `NoEquilibrium`, `InvalidMethod`, etc.). New `ClapeyronError` hierarchy must integrate here.
- `thermosteam/thermosteam/_settings.py` — `Settings` class with `thermo` property. `thermo_backend` setting will be added here.

### Migrated Modules (9 total — all need unified switch points)
- `thermosteam/thermosteam/equilibrium/vle.py` — VLE calculations
- `thermosteam/thermosteam/equilibrium/lle.py` — LLE calculations
- `thermosteam/thermosteam/equilibrium/bubble_point.py` — Bubble point calculations
- `thermosteam/thermosteam/equilibrium/dew_point.py` — Dew point calculations
- `thermosteam/thermosteam/equilibrium/activity_coefficients.py` — `ClapeyronActivityCoefficients`
- `thermosteam/thermosteam/equilibrium/fugacity_coefficients.py` — `ClapeyronFugacityCoefficients`
- `thermosteam/thermosteam/equilibrium/poyinting_correction_factors.py` — `ClapeyronPoyintingCorrectionFactors`
- `thermosteam/thermosteam/equilibrium/_thermo.py` — Thermo integration point
- `thermosteam/thermosteam/equilibrium/__init__.py` — Module initialization

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- **`ClapeyronBackend` class** (`clapeyron_backend.py:146`): Already handles all Clapeyron.jl calculations (VLE, LLE, bubble/dew points, activity/fugacity coefficients, enthalpy, entropy, volume, etc.). Model caching via `_model_cache`. Can be wrapped/extended rather than rewritten.
- **`_import_clapeyron()`** (`clapeyron_backend.py:14`): Lazy import with ImportError. Can be extended to include fallback logic or error classification.
- **`tmo.settings` infrastructure** (`_settings.py`): Has `thermo`, `chemicals`, `mixture` properties. Adding `thermo_backend` follows established pattern.
- **Existing exception classes** (`exceptions.py`): `InfeasibleRegion`, `NoEquilibrium`, `InvalidMethod`, `DimensionError`, etc. New `ClapeyronError` should subclass `RuntimeError` or integrate with existing hierarchy.

### Established Patterns
- **Explicit class selection**: Each module exports both legacy (e.g., `PRFugacityCoefficients`) and Clapeyron (`ClapeyronFugacityCoefficients`) variants. User code selects explicitly. Global setting will add an automatic selection layer on top.
- **`thermo_user` decorator**: Classes decorated with `@thermo_user` access `self.thermo` which resolves through `tmo.settings`. The settings chain is the natural place to inject backend selection.
- **Module-level `__all__` exports**: Each equilibrium module explicitly lists exported classes. New unified factory functions should be added here.

### Integration Points
- **`tmo.settings.thermo_backend`**: New property on Settings class. When accessed, returns/sets backend string. When `set_thermo()` is called, this setting influences which backend classes are instantiated.
- **Factory functions in `__init__.py`**: Each equilibrium module can expose `create_xxx(chemicals)` that reads `tmo.settings.thermo_backend` and returns the appropriate implementation.
- **Error wrapping in `ClapeyronBackend` methods**: Each calculation method (bubble_pressure, tp_flash, activity_coefficient, etc.) should wrap Clapeyron calls in try/except, catch common Julia error patterns, and raise appropriate `ClapeyronError` subclass.
- **Import-time check**: In `clapeyron_backend.py` or `__init__.py`, check pyclapeyron availability and set a module-level flag. This flag is consulted when `thermo_backend='clapeyron'` is set.

</code_context>

<specifics>
## Specific Ideas

- The `ClapeyronBackend` `_build_model()` method already has a fallback pattern (lines 260-268): if component name lookup fails, it falls back to `userlocations` with critical properties. This pattern of graceful degradation within Clapeyron itself is useful precedent.
- The `_MODEL_MAP` (line 28) maps thermosteam model names to pyclapeyron function names. This mapping is the bridge layer's "knowledge" — new error messages can reference it (e.g., "Model 'PR' not found in Clapeyron backend").
- The `cosmo_models` special handling (lines 228-236) shows that some models need preprocessing before model creation. Error handling should account for these special paths.
</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope.

</deferred>

---

*Phase: 1-Bridge Interface & Error Handling*
*Context gathered: 2026-06-10*
