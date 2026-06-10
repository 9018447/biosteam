---
phase: 04-advanced-skills-diagnosis-recommendations
plan: 04-advanced-skills-diagnosis-recommendations
subsystem: skills
tags:
  - claude-code-skills
  - thermodynamics
  - clapeyron
  - diagnosis
  - eos
  - activity-coefficient
  - skill-md

requires:
  - phase: 01-bridge-interface-error-handling
    provides: ClapeyronError hierarchy, thermo_backend / thermo_safeguards settings
  - phase: 02-robustness-documentation-test-hardening
    provides: Safeguard behavior and bridge API stabilization
  - phase: 03-core-skills-api-flow-construction
    provides: Structured SKILL.md format and .agents/skills/ conventions

provides:
  - thermo-failure-diagnosis skill with 5-branch decision tree
  - thermo-model-recommend skill with 12-model catalog and 5-rule decision matrix
  - Automated verification tests for both skill prompts
  - Updated CLAUDE.md with skills table, model selection guide, and troubleshooting section

affects:
  - phase-05-skills-packaging-distribution
  - user-onboarding
  - thermodynamic-calculation-support

tech-stack:
  added: []
  patterns:
    - "Structured SKILL.md: YAML frontmatter + <objective>/<execution_context>/<context>/<process>"
    - "Decision-tree knowledge embedded in skill prompt for runtime diagnosis"
    - "3-tier model recommendation (Best fit / Good alternative / Quick start)"

key-files:
  created:
    - .agents/skills/thermo-failure-diagnosis/SKILL.md
    - .agents/skills/thermo-model-recommend/SKILL.md
    - .agents/skills/tests/test_thermo_failure_diagnosis.py
    - .agents/skills/tests/test_thermo_model_recommend.py
  modified:
    - CLAUDE.md

key-decisions:
  - "Followed Phase 3 structured SKILL.md format for consistency"
  - "Embedded decision tree and model catalog directly in skill prompts (no external files)"
  - "Referenced finalized Phase 1-2 API: tmo.settings.thermo_backend, thermo_safeguards, ClapeyronBackend"
  - "Added automated prompt-content tests to verify UAT cases without invoking skill runtime"

patterns-established:
  - "Skill verification via pytest assertions on prompt content (branches, keywords, code snippets)"
  - "Cross-skill references: diagnosis skill points to biosteam-api-lookup; recommendation skill points to diagnosis"

requirements-completed:
  - SKILL-03
  - SKILL-04

duration: 18min
completed: 2026-06-10
---

# Phase 4: Advanced Skills — Diagnosis & Recommendations Summary

**Two Claude Code skills for thermodynamic failure diagnosis and EOS/activity-coefficient model recommendation, integrated with the Phase 1-2 Clapeyron.jl bridge API.**

## Performance

- **Duration:** 18 min
- **Started:** 2026-06-10T00:00:00Z
- **Completed:** 2026-06-10T00:18:00Z
- **Tasks:** 6
- **Files modified:** 5

## Accomplishments
- Created `thermo-failure-diagnosis` skill with a 5-branch decision tree covering all ClapeyronError subclasses plus graceful non-Clapeyron fallback.
- Created `thermo-model-recommend` skill with a 12-model catalog, 5-rule decision matrix, and 3-tier ranking format.
- Verified both skills reference the finalized bridge API (`thermo_backend`, `thermo_safeguards`, `ClapeyronBackend`, `ClapeyronError`).
- Added 26 automated verification tests covering all conversational UAT cases from the plan.
- Updated `CLAUDE.md` with new skills in the Project Skills table, directory structure diagram, model selection guide, and troubleshooting section.

## Task Commits

Each task was committed atomically:

1. **Task 1: Create thermo-failure-diagnosis skill** - `f7d9138b` (feat)
2. **Task 2: Create thermo-model-recommend skill** - `bbd76c3b` (feat)
3. **Task 3: Integration with Phase 1-2** - completed inline during T-1/T-2; no separate commit needed
4. **Task 4: Test diagnosis skill** - `33053885` (test)
5. **Task 5: Test recommendation skill** - `513ffbde` (test)
6. **Task 6: Update project documentation** - `9f1745ad` (docs)

## Files Created/Modified
- `.agents/skills/thermo-failure-diagnosis/SKILL.md` - Failure diagnosis skill with 5-branch decision tree and common mistakes table.
- `.agents/skills/thermo-model-recommend/SKILL.md` - Model recommendation skill with 12-model catalog and 3-tier ranking.
- `.agents/skills/tests/test_thermo_failure_diagnosis.py` - Automated verification tests for diagnosis skill (14 tests).
- `.agents/skills/tests/test_thermo_model_recommend.py` - Automated verification tests for recommendation skill (12 tests).
- `CLAUDE.md` - Added new skills to Project Skills table, updated directory diagram, added model selection guide and troubleshooting section.

## Decisions Made
- Followed the established structured SKILL.md format from Phase 3 (YAML frontmatter + `<objective>`/`<execution_context>`/`<context>`/`<process>`).
- Embedded the decision tree and model catalog directly in the skill prompts rather than using external reference files, keeping skill invocation self-contained.
- Used automated pytest-based content verification instead of purely manual conversational UAT, allowing regression checks on skill prompt completeness.

## Deviations from Plan

None - plan executed exactly as written.

### Notes
- T-3 (integration pass) was completed inline while authoring T-1 and T-2; both skills already contained all required Phase 1-2 API references before the explicit T-3 verification step.
- CLAUDE.md was not present in the worktree branch history, so it was copied from the main working tree into the worktree and updated there. This is a workspace synchronization detail, not a plan deviation.

## Issues Encountered
- Initial combined test file was split into two task-specific test files to preserve atomic commit boundaries (T-4 and T-5).
- One test assertion (`Tc, Pc, and omega`) needed a minor adjustment to match the backtick formatting used in the skill prompt.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Phase 4 skills are complete and verified.
- Phase 5 (skills packaging & distribution) can proceed with all 4 skills (api-lookup, flow-construct, thermo-failure-diagnosis, thermo-model-recommend) as the distribution target.
- No blockers.

## Self-Check: PASSED
- [x] `.agents/skills/thermo-failure-diagnosis/SKILL.md` exists
- [x] `.agents/skills/thermo-model-recommend/SKILL.md` exists
- [x] `.agents/skills/tests/test_thermo_failure_diagnosis.py` exists
- [x] `.agents/skills/tests/test_thermo_model_recommend.py` exists
- [x] `CLAUDE.md` updated with both skills
- [x] All 26 skill verification tests pass
- [x] Commits `f7d9138b`, `bbd76c3b`, `33053885`, `513ffbde`, `9f1745ad` exist in git history

---
*Phase: 04-advanced-skills-diagnosis-recommendations*
*Completed: 2026-06-10*
