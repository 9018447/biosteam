# Phase 5: Skills Packaging & Distribution - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-06-10
**Phase:** 5-skills-packaging-distribution
**Areas discussed:** Distribution mechanism, Version synchronization, Self-test scope, Installation/update UX

---

## 1. Distribution Mechanism

| Option | Description | Selected |
|--------|-------------|----------|
| Keep project-level auto-discovery | Continue using `.agents/skills/`; GSD/Claude Code discover automatically; no install step | ✓ |
| Provide install script | `scripts/install_skills.py` or `install.sh` to copy into `~/.claude/skills/` | |
| Package as Claude Code plugin | Create `.claude-plugin/plugin.json`; `claude plugin install biosteam` | |
| You decide | Let implementation team choose | |

**User's choice:** 保持项目级自动发现
**Notes:** User then clarified "zero-install — clone and use" as the desired experience.

---

## 2. Installation / Update UX

| Option | Description | Selected |
|--------|-------------|----------|
| README + CLAUDE.md documentation | Document auto-discovery and the `scripts/build_api_index.py` refresh command | ✓ (via Claude's discretion) |
| Makefile target | `make skills-check` / `make skills-refresh` | |
| Python CLI command | `python -m biosteam.skills check/refresh` | |
| You decide | Let implementation team choose | ✓ (user selected) |

**User's choice:** 你决定
**Resolution:** Documented in CLAUDE.md and README.md; keep existing `scripts/build_api_index.py`; add thin `scripts/test_skills.py` wrapper.

---

## 3. Version Synchronization

| Option | Description | Selected |
|--------|-------------|----------|
| setup.py trigger | Post-install hook runs `build_api_index.py` on install/upgrade | |
| Startup check | `biosteam/__init__.py` compares version and warns | |
| CI/CD auto-update | GitHub Actions opens PR with refreshed index on release | ✓ (via Claude's discretion) |
| You decide | Let implementation team choose | ✓ (user selected) |

**User's choice:** 你决定
**Resolution:** Primary mechanism is CI/CD (GitHub Actions PR on release). Local fallback is manual `scripts/build_api_index.py`. Light runtime version check in self-test.

---

## 4. Self-Test Scope

| Option | Description | Selected |
|--------|-------------|----------|
| Structure & content tests | Validate SKILL.md frontmatter, sections, keywords like existing pytest | |
| Structure + executability | Also parse and run fenced Python examples | |
| Structure + runtime trigger | Also verify loading in Claude Code runtime | |
| Follow skill-creator conventions | Use Claude Code skill-creator validation standards | ✓ |

**User's choice:** 使用 skill-creator skills 规范进行
**Resolution:** Tests validate YAML frontmatter, required sections, bundled resources, no TODOs, and safe Python code-block compilation/execution. Bridge reachability checked by importing `ClapeyronBackend`. No runtime trigger testing.

---

## Claude's Discretion

- Version sync mechanism: CI/CD auto-update was selected on the user's behalf.
- Installation/update UX: README/CLAUDE.md documentation + existing refresh script was selected on the user's behalf.
- Exact CI trigger conditions, Makefile inclusion, and number of code examples to execute are left to implementer judgment.

## Deferred Ideas

- Marketplace plugin packaging (`.claude-plugin/plugin.json`) — v2
- Cross-project install script (`~/.claude/skills/`) — v2
- LLM-driven auto-regeneration of skill prompts when APIs change — v2
- Remote git-based skill marketplace — v2
