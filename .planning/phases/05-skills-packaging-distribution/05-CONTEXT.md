# Phase 5: Skills Packaging & Distribution - Context

**Gathered:** 2026-06-10
**Status:** Ready for planning

<domain>
## Phase Boundary

Deliver the packaging, distribution, and self-test infrastructure for the BioSTEAM Claude Code skills suite. The phase does NOT add new skills — it makes the existing four skills (biosteam-api-lookup, biosteam-flow-construct, thermo-failure-diagnosis, thermo-model-recommend) easy to keep in sync with BioSTEAM releases and verifies they remain valid as the codebase evolves.

**Requirement:** SKILL-05

**Success criteria:**
1. A user cloning the BioSTEAM repository can use the skills without a separate install step
2. A mechanism detects or automates refresh of skill knowledge when BioSTEAM APIs change
3. Each skill has a self-test that validates it can reach the BioSTEAM codebase and Clapeyron.jl bridge on the user's machine

</domain>

<decisions>
## Implementation Decisions

### 1. Skill Distribution Format (SKILL-05)

- **D-01:** Distribution model: **Project-level auto-discovery** — skills stay in `.agents/skills/` and are discovered automatically when a user opens the BioSTEAM repository in Claude Code. No marketplace packaging, no `claude plugin install` step.
- **D-02:** "Install" experience: **Zero-install / clone-and-use**. The skills are part of the repository. No separate command is required to make them available. This intentionally trades cross-project portability for simplicity and avoids runtime-specific plugin manifests.
- **D-03:** Optional user-level copy: **Not required for MVP**. A future v2 phase can add `scripts/install_skills.py` to copy skills into `~/.claude/skills/` if users request project-agnostic availability.

### 2. Version Synchronization (SKILL-05)

- **D-04:** Primary sync mechanism: **CI/CD auto-update on release**. A GitHub Actions workflow triggers when `biosteam/__init__.py` version changes (or on release publish), runs `python scripts/build_api_index.py`, and opens a PR with the updated `api_index.json` and versioned copy.
- **D-05:** Local fallback: **Manual refresh script**. Users and contributors can always run `python scripts/build_api_index.py` locally to regenerate the API index. This is documented in `CLAUDE.md` and `README.md`.
- **D-06:** Runtime prompt: **Lightweight version check in skill self-test**. The biosteam-api-lookup self-test compares the installed BioSTEAM version against the `api_index.json` version field and emits a warning if they drift, pointing the user to `scripts/build_api_index.py`.
- **D-07:** Out of scope for Phase 5: Auto-updating skill prompts themselves (wording, examples) — that requires an AI evaluation pipeline deferred to v2.

### 3. Self-Test Strategy (SKILL-05)

- **D-08:** Test standard: **Claude Code skill-creator conventions**. Each skill must pass structure validation: valid YAML frontmatter (`name`, `description`), required sections (`<objective>`, `<execution_context>`, `<context>`, `<process>`), reachable bundled resources (`scripts/`, `references/`, `assets/`), and no TODO markers in published text.
- **D-09:** Functional coverage: **Static validation + code-block executability**. Tests parse `SKILL.md`, assert frontmatter schema, assert required sections, assert referenced files exist, and compile/execute fenced Python examples where safe. No runtime Claude Code trigger testing (that requires the Claude Code runtime itself).
- **D-10:** Bridge reachability: **biosteam-api-lookup self-test imports `thermosteam` and `ClapeyronBackend`** and confirms the bridge can be instantiated without `JuliaNotAvailableError`. This proves the skill can "reach the BioSTEAM codebase and Clapeyron.jl bridge" per the success criterion.
- **D-11:** Test runner: **pytest under `.agents/skills/tests/`**, invoked with the same flags used for existing skill tests (`-o "addopts=" -p no:nbval -p no:papis` because `pytest.ini` includes nbval).

### 4. Installation / Update UX (SKILL-05)

- **D-12:** User-facing documentation: Update `CLAUDE.md` and repository `README.md` with a "Skills" section explaining (a) skills are available automatically on clone, (b) how to refresh the API index after upgrading BioSTEAM, (c) how to run self-tests.
- **D-13:** Refresh command: Keep the existing `python scripts/build_api_index.py` as the canonical way to regenerate the API index. Do not introduce a new `python -m biosteam.skills` subcommand for MVP — that adds package surface area and import-time side effects.
- **D-14:** Verification command: Add a single entry-point script or Makefile target so users can run all skill self-tests in one command. Prefer `python -m pytest .agents/skills/tests/` (documented) or a thin `scripts/test_skills.py` wrapper.

### Claude's Discretion

- Exact wording of the "Skills" section in README/CLAUDE.md.
- Exact CI/CD trigger conditions (release publish vs. version-bump commit vs. scheduled weekly).
- Whether to include a Makefile target in addition to the pytest command.
- How many Python code examples to execute as part of self-tests (safe subset only).

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project Documents
- `.planning/ROADMAP.md` § "Phase 5: Skills Packaging & Distribution"
- `.planning/REQUIREMENTS.md` § "Skills Ecosystem" — SKILL-05 definition
- `CLAUDE.md` § "Skills Maintenance" and "Project Skills" — existing skills directory conventions and API index regeneration instructions

### Code Files
- `.agents/skills/biosteam-api-lookup/SKILL.md` — skill format reference and API index usage
- `.agents/skills/biosteam-flow-construct/SKILL.md` — skill format reference with templates
- `.agents/skills/thermo-failure-diagnosis/SKILL.md` — skill format reference
- `.agents/skills/thermo-model-recommend/SKILL.md` — skill format reference
- `.agents/skills/tests/test_thermo_failure_diagnosis.py` — existing verification test pattern
- `.agents/skills/tests/test_thermo_model_recommend.py` — existing verification test pattern
- `scripts/build_api_index.py` — API index regeneration script

### External Conventions
- Claude Code skill-creator plugin conventions (SKILL.md frontmatter + required sections + bundled resources). No external spec file is stored in this repo; downstream agents should apply the conventions described in D-08/D-09.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- **`.agents/skills/tests/test_thermo_failure_diagnosis.py` and `test_thermo_model_recommend.py`** — pytest-based skill content assertions. Extend this pattern to the remaining two skills and add structure/executability tests.
- **`scripts/build_api_index.py`** — regenerates the API index used by `biosteam-api-lookup`. Reused as the local refresh mechanism.
- **`biosteam-api-lookup/api_index.json` and `api_index_v*.json`** — versioned and unversioned index files produced by the script. The CI workflow must commit updates to both.
- **`.github/workflows/`** (if it exists) — natural place to add the release-triggered index refresh workflow.

### Established Patterns
- **Project-level skills**: `.agents/skills/<skill-name>/SKILL.md` is the project convention already established in Phases 3–4.
- **SKILL.md format**: YAML frontmatter + `<objective>` + `<execution_context>` + `<context>` + `<process>`.
- **Static pytest verification**: Existing tests parse frontmatter with PyYAML and assert keyword/section presence. New tests should follow the same runner invocation to avoid `pytest.ini` nbval conflicts.

### Integration Points
- **CI/CD → `scripts/build_api_index.py` → `api_index.json`**: the refresh pipeline.
- **Self-test → `thermosteam` import → `ClapeyronBackend`**: the bridge-reachability check.
- **Documentation → `CLAUDE.md` + `README.md`**: the user-facing "zero install" messaging.

</code_context>

<specifics>
## Specific Ideas

- The success criterion mentioning "single command" should be interpreted as "clone the repo and the skills are already there" rather than `claude skills install biosteam`. The single user action is `git clone`.
- Self-tests should be runnable locally without a working Claude Code runtime — this keeps CI fast and contributor-friendly.
- Consider adding a lightweight `scripts/test_skills.py` wrapper that runs `pytest .agents/skills/tests/` with the correct `-p no:nbval -p no:papis` flags so users don't need to remember the incantation.
- The CI workflow should only open a PR, never commit directly to `master`, so maintainers can review regenerated index diffs.

</specifics>

<deferred>
## Deferred Ideas

- Marketplace packaging as a Claude Code plugin (`.claude-plugin/plugin.json`) — deferred to v2; would require restructuring skills and maintaining a separate plugin manifest.
- `scripts/install_skills.py` to copy skills into `~/.claude/skills/` for cross-project use — deferred to v2; not needed if skills remain project-level.
- Auto-regeneration of skill prompt text or examples via LLM when APIs change — deferred to v2; out of scope for a packaging phase.
- Integration with external skill marketplaces or remote git-based skill installation — deferred to v2.

</deferred>

---

*Phase: 5-Skills Packaging & Distribution*
*Context gathered: 2026-06-10*
