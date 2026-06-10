# Requirements: BioSTEAM Clapeyron.jl Integration & AI Skills

**Defined:** 2026-06-10
**Core Value:** A robust, well-integrated Clapeyron.jl thermodynamic backend paired with intelligent skills that make chemical process simulation accessible through natural language

## v1 Requirements

### Thermodynamic Integration (THERMO)

- [ ] **THERMO-01**: Unified bridge interface — All thermosteam/Clapeyron.jl switch points use a consistent API pattern with clear separation of concerns
- [ ] **THERMO-02**: Enhanced error handling — When Clapeyron.jl calculation fails, provide clear, actionable error messages (not raw Julia stack traces)
- [ ] **THERMO-03**: Edge case robustness — Handle extreme temperature/pressure conditions with numerical stability safeguards
- [ ] **THERMO-04**: Documentation & examples — Usage documentation and runnable examples for the new thermodynamic backend
- [ ] **THERMO-05**: Regression test hardening — All 42 existing tests continue passing; add dedicated bridge-layer unit tests

### Skills Ecosystem (SKILL)

- [ ] **SKILL-01**: API navigation skill — Quick lookup of BioSTEAM classes/methods/parameters with correct usage patterns
- [ ] **SKILL-02**: Flow construction skill — Generate BioSTEAM process simulation code frameworks from natural language descriptions
- [x] **SKILL-03**: Failure diagnosis skill — Analyze thermodynamic calculation failures and provide actionable repair suggestions
- [x] **SKILL-04**: Property method recommendation skill — Recommend appropriate EOS/activity coefficient models based on system characteristics
- [ ] **SKILL-05**: Skill packaging & distribution — Standardized skill installation and update mechanism for the .claude/skills/ system

## v2 Requirements (Deferred)

### Advanced Skills

- **SKILL-06**: Process optimization advisory skill — Suggest flowsheet improvements based on thermodynamic insights
- **SKILL-07**: External database integration skill — Interface with NIST REFPROP, Dortmund DDBST, or other property databases
- **SKILL-08**: Batch simulation automation skill — Generate and manage parametric sweep configurations

## Out of Scope

| Feature | Reason |
|---------|--------|
| GUI/visual process designer | BioSTEAM already has its own UI layer; out of scope for backend/skills work |
| General Julia/Python interop improvements | Upstream concern for Clapeyron.jl/PythonCall.jl |
| Training data / ML model generation | Not related to simulation assistance goals |
| Mobile app or web frontend for skills | Skills are CLI/IDE integrations only |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| THERMO-01 | Phase 1 | Pending |
| THERMO-02 | Phase 1 | Pending |
| THERMO-03 | Phase 2 | Completed |
| THERMO-04 | Phase 2 | Completed |
| THERMO-05 | Phase 2 | Completed |
| SKILL-01 | Phase 3 | Completed |
| SKILL-02 | Phase 3 | Completed |
| SKILL-03 | Phase 4 | Completed |
| SKILL-04 | Phase 4 | Completed |
| SKILL-05 | Phase 5 | Pending |

**Coverage:**
- v1 requirements: 10 total
- Mapped to phases: 10
- Unmapped: 0

---
*Requirements defined: 2026-06-10*
*Last updated: 2026-06-10 after roadmap creation*
