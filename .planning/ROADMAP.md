# Roadmap: BioSTEAM Clapeyron.jl Integration & AI Skills Ecosystem

**Project mode:** mvp
**Granularity:** standard
**Phases:** 5
**Requirements mapped:** 10 of 10 v1

## Phases

- [x] **Phase 1: Bridge Interface & Error Handling** — Unify thermosteam/Clapeyron.jl switch points and replace raw Julia stack traces with actionable messages
- [x] **Phase 2: Robustness, Documentation & Test Hardening** — Safeguard extreme conditions, document the backend, and lock in regression coverage
- [x] **Phase 3: Core Skills — API Navigation & Flow Construction** — Enable users to look up BioSTEAM APIs and generate process flows from natural language
- [x] **Phase 4: Advanced Skills — Diagnosis & Recommendations** — Help users fix thermodynamic failures and choose the right EOS or activity model
- [x] **Phase 5: Skills Packaging & Distribution** — Deliver installable, updatable skills for the Claude Code ecosystem

## Phase Details

### Phase 1: Bridge Interface & Error Handling
**Goal:** The Clapeyron.jl bridge feels like a native BioSTEAM component, not a bolt-on, and every failure tells the user what to do next
**Mode:** mvp
**Depends on:** Nothing (first phase)
**Requirements:** THERMO-01, THERMO-02
**Success Criteria** (what must be TRUE):
  1. A developer can switch between thermosteam and Clapeyron.jl backends using a single, consistent API pattern across all 9 migrated modules
  2. When a Clapeyron.jl calculation fails, the error message explains the failure in process-engineering terms and suggests a concrete next step (e.g., "Try SRK instead of PR for this polar mixture")
  3. The fallback path to thermosteam activates automatically and silently when Julia is unavailable, with no user code changes required
**Plans:** [PLAN.md](phases/01-bridge-interface-error-handling/PLAN.md) — 7 tasks (T-1 through T-7), verified

### Phase 2: Robustness, Documentation & Test Hardening
**Goal:** The thermodynamic backend is numerically robust, well-documented, and protected against regressions
**Mode:** mvp
**Depends on:** Phase 1
**Requirements:** THERMO-03, THERMO-04, THERMO-05
**Success Criteria** (what must be TRUE):
  1. A user can run VLE/LLE calculations at near-critical conditions without numerical instability or silent wrong answers
  2. A new user can follow a runnable example that sets up a Clapeyron.jl-powered simulation from scratch in under 10 minutes
  3. All 42 existing tests pass, plus new bridge-layer unit tests cover every switch point between thermosteam and Clapeyron.jl
**Plans:** 3 plans (05-01, 05-02, 05-03)

### Phase 3: Core Skills — API Navigation & Flow Construction
**Goal:** Users can discover BioSTEAM APIs and scaffold process simulations through natural language
**Mode:** mvp
**Depends on:** Phase 2
**Requirements:** SKILL-01, SKILL-02
**Success Criteria** (what must be TRUE):
  1. A user typing "how do I set up a distillation column in BioSTEAM?" receives the correct class name, key parameters, and a minimal working code snippet
  2. A user describing a process in plain English (e.g., "fermentation followed by distillation to recover ethanol") receives a runnable BioSTEAM flowsheet skeleton with the right unit operations connected in the right order
  3. Each skill response includes version-aware API references that match the currently installed BioSTEAM version
**Plans:** 3 plans (05-01, 05-02, 05-03)

### Phase 4: Advanced Skills — Diagnosis & Recommendations
**Goal:** Users can recover from thermodynamic calculation failures and select appropriate property methods with confidence
**Mode:** mvp
**Depends on:** Phase 3
**Requirements:** SKILL-03, SKILL-04
**Success Criteria** (what must be TRUE):
  1. When a thermodynamic calculation fails (e.g., bubble point not converging), the skill identifies the likely cause and proposes 2-3 specific fixes with code examples
  2. A user can describe their chemical system (components, temperature/pressure range, polarity) and receive a ranked recommendation of EOS and activity coefficient models with justification
  3. Both skills reference the finalized Clapeyron.jl bridge API from Phase 1-2, not the legacy thermosteam internals
**Plans:** 3 plans (05-01, 05-02, 05-03)

### Phase 5: Skills Packaging & Distribution
**Goal:** The skills are installable, versioned, and automatically kept in sync with BioSTEAM releases
**Mode:** mvp
**Depends on:** Phase 4
**Requirements:** SKILL-05
**Success Criteria** (what must be TRUE):
  1. A user can install all BioSTEAM skills with a single command (e.g., `claude skills install biosteam` or equivalent)
  2. A skill update mechanism checks for new BioSTEAM versions and prompts to refresh skill knowledge when APIs change
  3. Each skill has a self-test that validates it can reach the BioSTEAM codebase and Clapeyron.jl bridge on the user's machine
**Plans:** 3 plans (05-01, 05-02, 05-03)

## Current Phase

All 5 phases completed — ready for milestone completion / shipping

## Phase History

- **Phase 4** completed 2026-06-10 — 2 skills (`thermo-failure-diagnosis`, `thermo-model-recommend`) + 2 verification tests; all 26 skill assertions and 49 bridge tests pass; commit `3fe6f18c`.
- **Phase 5** completed 2026-06-10 — 3 plans (05-01, 05-02, 05-03); shared test infrastructure + 4 skill self-tests + test wrapper; CI workflow for API index refresh; CLAUDE.md and README.rst updated; 64 skill tests pass.

## Upcoming Milestones

- **Milestone 1: Clapeyron.jl Integration Complete** (after Phase 2) — Bridge is polished, documented, and regression-hardened
- **Milestone 2: Skills Ecosystem Ready** (after Phase 5) — All skills packaged, distributed, and self-testing

## Progress Table

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Bridge Interface & Error Handling | 1/1 | **Completed** | All tasks done, 27 tests passing |
| 2. Robustness, Documentation & Test Hardening | 1/1 | **Completed** | T-1~T-6, T-8 done; 49 tests passing |
| 3. Core Skills — API Navigation & Flow Construction | 1/1 | **Completed** | T-1~T-8 done; 2 skills + 6 templates |
| 4. Advanced Skills — Diagnosis & Recommendations | 1/1 | **Completed** | 3fe6f18c; 2 skills + 2 tests; 26 assertions pass |
| 5. Skills Packaging & Distribution | 3/3 | **Completed** | 64 skill tests pass; CI workflow + docs |
