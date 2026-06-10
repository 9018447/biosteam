# Phase 4: Advanced Skills — Diagnosis & Recommendations - Context

**Gathered:** 2026-06-10
**Status:** Ready for planning

<domain>
## Phase Boundary

Build two Claude Code skills that help users recover from thermodynamic calculation failures and select appropriate property methods: (1) a failure diagnosis skill that analyzes error messages and suggests fixes; (2) a property method recommendation skill that ranks EOS and activity coefficient models based on system characteristics.

**Requirements:** SKILL-03 (Failure diagnosis), SKILL-04 (Property method recommendation)

**Success criteria:**
1. When a thermodynamic calculation fails (e.g., bubble point not converging), the skill identifies the likely cause and proposes 2-3 specific fixes with code examples
2. A user can describe their chemical system (components, temperature/pressure range, polarity) and receive a ranked recommendation of EOS and activity coefficient models with justification
3. Both skills reference the finalized Clapeyron.jl bridge API from Phase 1-2, not the legacy thermosteam internals

</domain>

<decisions>
## Implementation Decisions

### 1. Skill Format & Structure (SKILL-03 + SKILL-04)

- **D-01:** Skill format: **Structured SKILL.md** — YAML frontmatter + `<objective>`/`<process>` sections. Consistent with Phase 3 skills.
- **D-02:** Skill location: **`.agents/skills/`** — project-level skills directory.
- **D-03:** Skill count: **Two separate skills** — `thermo-failure-diagnosis` (SKILL-03) and `thermo-model-recommend` (SKILL-04).
- **D-04:** File naming: `SKILL.md` per skill, placed in subdirectories: `.agents/skills/thermo-failure-diagnosis/SKILL.md` and `.agents/skills/thermo-model-recommend/SKILL.md`.

### 2. Failure Diagnosis Skill — Knowledge Strategy (SKILL-03)

- **D-05:** Knowledge source: **Hybrid** — structured decision tree embedded in the skill prompt + runtime inspection of the actual exception. The skill uses the exception type (`ClapeyronConvergenceError`, `ClapeyronModelError`, `ClapeyronNumericalError`, `JuliaNotAvailableError`) to select the diagnosis branch.
- **D-06:** Diagnosis branches:
  - `ClapeyronConvergenceError` → suggest adjusting T/P away from critical, changing initial guesses, switching models
  - `ClapeyronModelError` → suggest checking component compatibility, adding missing data (COSMO profiles), switching EOS/activity model
  - `ClapeyronNumericalError` → suggest checking for near-critical conditions (safeguards), reducing T/P, verifying critical properties
  - `JuliaNotAvailableError` → suggest installing pyclapeyron, switching to thermosteam backend
  - `UnknownClapeyronError` → generic fallback: check inputs, try different model, report issue
- **D-07:** Response format: **Cause + 2-3 fixes + code examples** — for each failure, explain the root cause in process-engineering terms, then provide 2-3 ranked fixes with minimal code snippets.
- **D-08:** Context enrichment: The skill reads the `original_error` attribute and `suggestion` from the exception hierarchy (Phase 1) to augment its own diagnosis.

### 3. Property Method Recommendation Skill — Knowledge Strategy (SKILL-04)

- **D-09:** Knowledge source: **Static rules table** embedded in the skill prompt — a decision matrix mapping chemical system characteristics to recommended models. No external API calls or dynamic lookups.
- **D-10:** Recommendation dimensions:
  - **Polarity**: Highly polar (water, alcohols) → activity coefficient models (NRTL, UNIQUAC, COSMO-SAC) or SAFT. Non-polar hydrocarbons → cubic EOS (PR, SRK).
  - **Molecular size**: Small molecules (<200 g/mol) → cubic EOS or activity coefficients. Large/polarizable molecules → SAFT (PC-SAFT). Polymers → SAFT-gamma-Mie.
  - **Temperature/Pressure range**: Near-critical → cubic EOS with volume translation or SAFT. Very high P → SAFT or advanced EOS. Low T → check for solid formation.
  - **Data availability**: Has VLE/LLE data → NRTL/UNIQUAC with fitted parameters. No data → UNIFAC (group contribution) or COSMO-SAC (quantum chemistry). Pure prediction → PR/SRK with kij from correlations.
- **D-11:** Ranking: **3-tier** — (1) Best fit (highest accuracy for this system), (2) Good alternative (slightly less accurate but easier to parameterize), (3) Quick start (works with minimal data, good for screening).
- **D-12:** Response format: **Ranked list + justification + code snippet** — for each recommendation, show the model name, why it fits, required parameters, and a minimal code example using `tmo.settings.thermo_backend = 'clapeyron'` + `ClapeyronBackend`.

### 4. Integration with Phase 1-2

- **D-13:** Both skills reference `ClapeyronError` hierarchy and `tmo.settings.thermo_backend` / `tmo.settings.thermo_safeguards` (Phase 1-2 API).
- **D-14:** Diagnosis skill leverages `suggestion` attribute from exceptions (Phase 1) as the first-line recommendation.
- **D-15:** Recommendation skill suggests models that are known to work with the Clapeyron.jl bridge (PR, SRK, PCSAFT, NRTL, Wilson, UNIQUAC, UNIFAC, COSMO-SAC).

### 5. Scope Fences

- **D-16:** Out of scope for Phase 4: Automatic parameter fitting (e.g., regressing NRTL parameters from VLE data), multi-objective optimization of model selection, uncertainty quantification.
- **D-17:** No external databases: Skills do not query NIST REFPROP, Dortmund DDBST, or other external property databases.
- **D-18:** No real-time simulation: Skills suggest fixes and models but do not execute simulations to validate them.

### Claude's Discretion

- Exact wording of diagnosis messages and recommendation justifications.
- Exact number of models in the recommendation table (10-15 core models).
- Whether to include binary interaction parameter (kij) guidance.
- Whether to add a combined "troubleshoot + recommend" convenience skill.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project Documents
- `.planning/ROADMAP.md` § "Phase 4: Advanced Skills — Diagnosis & Recommendations"
- `.planning/REQUIREMENTS.md` § "Skills Ecosystem" — SKILL-03, SKILL-04 definitions
- `.planning/phases/01-bridge-interface-error-handling/01-CONTEXT.md` — Exception hierarchy (ClapeyronError, subclasses, suggestion attribute)
- `.planning/phases/02-robustness-documentation-test-hardening/02-CONTEXT.md` — Safeguard decisions (thermo_safeguards, near-critical checks, NaN/Inf detection)

### Code Files
- `thermosteam/thermosteam/exceptions.py` — `ClapeyronError` hierarchy with `suggestion` attribute
- `thermosteam/thermosteam/equilibrium/clapeyron_backend.py` — `_wrap_clapeyron_call`, `_classify_julia_error`, safeguard functions
- `thermosteam/thermosteam/_settings.py` — `thermo_backend` and `thermo_safeguards` settings

### Prior Skills (Phase 3)
- `.agents/skills/biosteam-api-lookup/SKILL.md` — Skill format reference
- `.agents/skills/biosteam-flow-construct/SKILL.md` — Skill format reference

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- **`ClapeyronError` hierarchy** (`exceptions.py`): 5 subclasses with `suggestion` attributes. Diagnosis skill maps each subclass to a diagnosis branch.
- **`_classify_julia_error()`** (`clapeyron_backend.py`): Error classification heuristics. Diagnosis skill extends these with actionable fixes.
- **`_check_near_critical()`, `_validate_result()`, `_check_component_model_compatibility()`** (`clapeyron_backend.py`): Safeguard functions. Diagnosis skill references these when suggesting numerical fixes.
- **`tmo.settings.thermo_backend` / `tmo.settings.thermo_safeguards`** (`_settings.py`): Both skills reference these settings in their code examples.
- **Phase 3 skills**: Established structured SKILL.md format and `.agents/skills/` location.

### Established Patterns
- **Structured skill format**: YAML frontmatter + `<objective>` + `<execution_context>` + `<context>` + `<process>`.
- **Exception subclassing**: `ClapeyronError` → specific subclasses → `suggestion` attribute.
- **Settings toggles**: `tmo.settings.thermo_backend` / `thermo_safeguards`.

### Integration Points
- **Diagnosis skill** reads exception type and message → maps to fix branch → references `suggestion` from exception.
- **Recommendation skill** reads user-described system characteristics → maps to decision matrix → outputs ranked models with code using `ClapeyronBackend`.
- **Both skills** output code examples using the finalized bridge API (`tmo.settings.thermo_backend = 'clapeyron'`).

</code_context>

<specifics>
## Specific Ideas

- The diagnosis skill should include a "decision tree" in its `<context>` section: a flowchart-like mapping from error type → likely cause → fixes.
- The recommendation skill's decision matrix should be formatted as a markdown table for easy readability in the skill prompt.
- Include a "common mistakes" section in the diagnosis skill: e.g., forgetting to call `chemicals.compile()`, using `T` in Celsius instead of Kelvin, missing `tmo.settings.set_thermo()`.
- Both skills should remind users to check `tmo.settings.thermo_safeguards` when numerical issues occur.
- The recommendation skill should mention Clapeyron.jl-specific models that thermosteam doesn't support (e.g., PCSAFT, SAFT-VR-Mie, CPA) as differentiators.

</specifics>

<deferred>
## Deferred Ideas

- **Automatic parameter fitting guidance** — suggesting tools or workflows for regressing model parameters from experimental data. Too complex for MVP; defer.
- **Multi-objective model selection** — balancing accuracy, computational cost, and data requirements. Out of scope.
- **Uncertainty quantification** — estimating prediction uncertainty for recommended models. Out of scope.
- **External database integration** — querying NIST or DDBST for parameter lookup. Deferred to SKILL-07 (v2 requirement).

</deferred>

---

*Phase: 4-Advanced Skills — Diagnosis & Recommendations*
*Context gathered: 2026-06-10*
