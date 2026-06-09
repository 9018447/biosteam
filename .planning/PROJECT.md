# BioSTEAM: Clapeyron.jl Integration & AI Skills Ecosystem

## What This Is

Enhance the BioSTEAM biorefinery simulation platform by elegantly integrating the Clapeyron.jl thermodynamic backend, then create a suite of Claude Code skills that enable LLM-assisted chemical process simulation development and debugging for both beginners and automated workflows.

## Core Value

A robust, well-integrated Clapeyron.jl thermodynamic backend that seamlessly powers BioSTEAM's simulation capabilities, paired with intelligent skills that make chemical process simulation accessible and debuggable through natural language interaction.

## Requirements

### Validated

- ✓ Core thermodynamic backend migration (thermosteam → Clapeyron.jl) — Phase 0
- ✓ VLE/LLE equilibrium calculations via Clapeyron.jl — existing
- ✓ Bubble point / dew point calculations — existing
- ✓ Activity coefficient models (NRTL, Wilson, UNIQUAC) — existing
- ✓ Fugacity coefficient calculations (PR, SRK EOS) — existing
- ✓ Poynting correction support — existing
- ✓ E2E validation: 42 tests passing across PR/SRK/NRTL/Wilson models — existing
- ✓ 9 equation modules updated (vle, lle, bubble_point, dew_point, activity_coefficients, fugacity_coefficients, poynting_correction, _thermo, __init__) — existing

### Active

- [ ] Elegant integration polish: clean up interfaces, consistent error handling, unified API surface between thermosteam legacy and Clapeyron.jl
- [ ] Edge case handling and robustness improvements for Clapeyron.jl bridge
- [ ] Documentation and examples for the new thermodynamic backend
- [ ] Skills suite for BioSTEAM API navigation and quick lookup
- [ ] Skills suite for chemical process flow construction assistance
- [ ] Skills suite for thermodynamic calculation failure diagnosis and repair
- [ ] Skills suite for property method and EOS recommendation
- [ ] Skills packaging and distribution setup

### Out of Scope

- New thermodynamic models not supported by Clapeyron.jl — defer to Clapeyron.jl upstream
- GUI/visual process designer — BioSTEAM already has its own UI layer
- General Julia/Python interop improvements outside BioSTEAM context — upstream concern
- Training data generation for ML models — not related to simulation assistance
- Mobile app or web frontend for skills — skills are CLI/IDE integrations only

## Context

BioSTEAM is an open-source Python framework for biorefinery simulation and techno-economic analysis. Its thermodynamic calculations were historically powered by thermosteam (a custom Python package). Clapeyron.jl is a modern Julia thermodynamics library supporting 100+ equations of state and comprehensive phase equilibrium methods.

The backend migration to Clapeyron.jl has been completed for core modules with zero test regressions. The remaining work is integration polish (making the bridge feel native, not bolted-on) and then building AI assistance skills that help users leverage this enhanced capability.

Previous work established patterns for:
- Python ↔ Julia interop via PythonCall.jl
- Fallback behavior when Clapeyron.jl is unavailable
- Test-driven validation across multiple EOS and activity coefficient models

## Constraints

- **Tech stack**: Python (BioSTEAM) + Julia (Clapeyron.jl via PythonCall.jl/PyJulia), must not break existing Python-only installations
- **Compatibility**: All 42 existing tests must continue passing; no regression in thermosteam fallback path
- **Skills runtime**: Claude Code skill system (.claude/skills/ directory, SKILL.md format)
- **Skills dependency**: Skills work must follow Clapeyron.jl integration completion to ensure accuracy
- **Open source**: All work contributes to public BioSTEAM repository under UIUC license

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Use Clapeyron.jl as primary thermo backend | Superior EOS coverage, active development, modern Julia implementation | ✓ Good — zero regressions, expanded model support |
| Maintain thermosteam as fallback | Not all users have Julia installed; gradual migration path | — Pending |
| Build skills after integration complete | Skills must reference accurate, finalized API surface | — Pending |
| Target Claude Code beginners + automation | Two complementary use cases: learning assistance and batch/automated workflows | — Pending |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd-complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-06-10 after initialization*
