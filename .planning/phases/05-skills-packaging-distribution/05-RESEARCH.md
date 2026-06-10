# Phase 5: Skills Packaging & Distribution - Research

**Researched:** 2026-06-10
**Domain:** Claude Code skills ecosystem, GitHub Actions CI/CD, Python static testing
**Confidence:** MEDIUM

## Summary

Phase 5 delivers packaging, distribution, and self-test infrastructure for the BioSTEAM Claude Code skills suite. The phase does NOT add new skills — it makes the existing four skills (biosteam-api-lookup, biosteam-flow-construct, thermo-failure-diagnosis, thermo-model-recommend) easy to keep in sync with BioSTEAM releases and verifies they remain valid as the codebase evolves.

The primary technical domains are: (1) GitHub Actions workflow design for release-triggered automation, (2) Claude Code skill format validation (frontmatter, sections, bundled resources), (3) static and functional self-test design for SKILL.md files, and (4) user-facing documentation updates. All four skills already exist and conform to the established `.agents/skills/<name>/SKILL.md` convention with YAML frontmatter and required sections.

**Primary recommendation:** Use a GitHub Actions workflow triggered on `release: types: [published]` that runs `scripts/build_api_index.py` and opens a PR via `peter-evans/create-pull-request@v7`. Implement skill self-tests as pytest modules under `.agents/skills/tests/` that validate structure (frontmatter, sections, no TODOs), resource reachability (referenced files exist), and bridge functionality (ClapeyronBackend instantiation). Document the zero-install experience in both `CLAUDE.md` and `README.rst`.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Skill auto-discovery | Repository / VCS | — | Skills live in `.agents/skills/`; discovered by Claude Code on repo open |
| API index regeneration | CI/CD (GitHub Actions) | Local script | Release trigger runs script; local fallback for developers |
| Skill structure validation | Test layer (pytest) | — | Static assertions on SKILL.md content, no runtime needed |
| Bridge reachability test | Test layer (pytest) | — | Imports and instantiates ClapeyronBackend, catches JuliaNotAvailableError |
| Version drift detection | Test layer (pytest) | — | Compares api_index.json metadata against installed package versions |
| User documentation | Documentation (CLAUDE.md, README.rst) | — | Explains zero-install and refresh workflow |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| pytest | 9.0.2 | Test runner for skill self-tests | Already used in project; existing skill tests use it |
| PyYAML | 6.0.3 | Parse SKILL.md YAML frontmatter | Already installed; existing tests use `yaml.safe_load` |
| peter-evans/create-pull-request | v7 | Open PR from GitHub Actions workflow | De-facto standard for automated PR creation (50k+ stars) [CITED: github.com/marketplace/actions/create-pull-request] |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `scripts/build_api_index.py` | existing | Regenerate API index from installed BioSTEAM/thermosteam | Local refresh and CI regeneration |
| `pytest -p no:nbval -p no:papis` | existing flags | Run skill tests without nbval notebook validation | Avoids pytest.ini `addopts` conflict with skill tests |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| peter-evans/create-pull-request@v7 | `gh pr create` CLI in workflow | `gh` CLI requires auth setup; peter-evans action handles branch creation, commit, and PR in one step with better error handling |
| `release: types: [published]` | `push: paths: [biosteam/__init__.py]` | Push trigger is simpler but fires on every version bump commit, not just releases; release trigger is the semantically correct event per D-04 |
| pytest-markdown-docs | Custom regex parser | pytest-markdown-docs expects runnable code blocks; skill blocks contain placeholders like `{code snippet}` and pseudo-code; custom parsing is more appropriate |

**Installation:** No new packages required. PyYAML and pytest are already available.

**Version verification:**
```bash
pytest --version          # 9.0.2
python -c "import yaml; print(yaml.__version__)"  # 6.0.3
```

## Package Legitimacy Audit

> No new external packages are installed by this phase. All tools (pytest, PyYAML) are already project dependencies. The GitHub Action `peter-evans/create-pull-request` is a marketplace action, not a package.

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| pytest | PyPI | 15+ yrs | Very high | github.com/pytest-dev/pytest | OK | Already in project |
| PyYAML | PyPI | 20+ yrs | Very high | github.com/yaml/pyyaml | OK | Already in project |

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### System Architecture Diagram

```
User clones repo
       |
       v
+----------------------------------+
|  .agents/skills/                 |
|  (auto-discovered by Claude Code)|
|  No install step required        |
+----------------------------------+
       |
       |  User runs self-tests
       v
+----------------------------------+
|  pytest .agents/skills/tests/    |
|  -p no:nbval -p no:papis         |
|                                  |
|  + Structure validation          |
|  |   (frontmatter, sections)     |
|  + Resource reachability         |
|  |   (files exist)               |
|  + Bridge reachability           |
|  |   (ClapeyronBackend import)   |
|  + Version drift check           |
|      (api_index vs installed)    |
+----------------------------------+
       |
       |  BioSTEAM releases new version
       v
+----------------------------------+
|  GitHub Actions                  |
|  on: release: published          |
|                                  |
|  1. Checkout repo                |
|  2. Install dependencies         |
|  3. Run build_api_index.py       |
|  4. Create PR with changes       |
|     (peter-evans/create-pr@v7)   |
+----------------------------------+
       |
       v
  Maintainer reviews & merges PR
```

### Recommended Project Structure

```
.agents/skills/
├── biosteam-api-lookup/
│   ├── SKILL.md
│   ├── api_index.json              # unversioned (convenience copy)
│   └── api_index_v{version}.json   # versioned
├── biosteam-flow-construct/
│   ├── SKILL.md
│   └── templates/
│       └── *.json
├── thermo-failure-diagnosis/
│   └── SKILL.md
├── thermo-model-recommend/
│   └── SKILL.md
└── tests/                          # NEW in Phase 5
    ├── test_biosteam_api_lookup.py       # NEW
    ├── test_biosteam_flow_construct.py   # NEW
    ├── test_thermo_failure_diagnosis.py  # EXISTING
    ├── test_thermo_model_recommend.py    # EXISTING
    ├── test_skill_structure.py           # NEW (shared validation)
    └── conftest.py                       # NEW (shared fixtures)

scripts/
├── build_api_index.py              # EXISTING (regenerate API index)
└── test_skills.py                  # NEW (thin wrapper)

.github/workflows/
├── build.yml                       # EXISTING
├── publish-release.yml             # EXISTING
└── refresh-api-index.yml           # NEW
```

### Pattern 1: Skill Structure Validation
**What:** Parse SKILL.md YAML frontmatter and assert required fields/sections.
**When to use:** Every skill self-test must validate its own structure.
**Example:**
```python
# Source: Existing test pattern from Phase 4
import yaml

def _parse_frontmatter(text):
    if not text.startswith('---'):
        return None, text
    parts = text.split('---', 2)
    if len(parts) < 3:
        return None, text
    return yaml.safe_load(parts[1]), parts[2]

def test_yaml_frontmatter_valid():
    text = _read_skill(SKILL_PATH)
    fm, body = _parse_frontmatter(text)
    assert fm is not None
    assert fm.get('name') == 'expected-skill-name'
    assert 'description' in fm
    assert fm.get('allowed-tools') == ['Read', 'Bash']

def test_required_sections_present():
    text = _read_skill(SKILL_PATH)
    for section in ('<objective>', '<execution_context>', '<context>', '<process>'):
        assert section in text, f"Missing section {section}"
```

### Pattern 2: Release-Triggered PR Workflow
**What:** GitHub Actions workflow that regenerates files on release and opens a PR.
**When to use:** Automated API index refresh after BioSTEAM releases.
**Example:**
```yaml
# Source: github.com/marketplace/actions/create-pull-request
name: Refresh API Index on Release

on:
  release:
    types: [published]

jobs:
  refresh:
    runs-on: ubuntu-latest
    permissions:
      contents: write
      pull-requests: write

    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - name: Install dependencies
        run: |
          pip install -e .
          pip install git+https://github.com/BioSTEAMDevelopmentGroup/thermosteam.git
      - name: Regenerate API index
        run: python scripts/build_api_index.py
      - name: Create Pull Request
        uses: peter-evans/create-pull-request@v7
        with:
          token: ${{ secrets.GITHUB_TOKEN }}
          commit-message: "chore: regenerate API index for ${{ github.event.release.tag_name }}"
          title: "chore: regenerate API index for ${{ github.event.release.tag_name }}"
          body: |
            Automated API index refresh triggered by release ${{ github.event.release.name }}.
          branch: auto/api-index-${{ github.event.release.tag_name }}
          base: master
          labels: automated-pr, skills
          delete-branch: true
```

### Pattern 3: Bridge Reachability Self-Test
**What:** Import ClapeyronBackend and attempt instantiation to verify the bridge is reachable.
**When to use:** biosteam-api-lookup self-test to prove skill can reach the codebase.
**Example:**
```python
# Source: Verified against local thermosteam installation
def test_bridge_reachability():
    """Verify Clapeyron.jl bridge can be instantiated."""
    from thermosteam import Chemicals
    from thermosteam.equilibrium import ClapeyronBackend
    from thermosteam.exceptions import JuliaNotAvailableError

    chemicals = Chemicals(['Water', 'Ethanol'])
    chemicals.compile()

    try:
        backend = ClapeyronBackend(chemicals, model_name='PR')
        assert backend is not None
    except JuliaNotAvailableError:
        pytest.skip("Julia/Clapeyron.jl not available on this machine")
```

### Pattern 4: Version Drift Detection
**What:** Compare api_index.json metadata against installed package versions.
**When to use:** Warn users when their API index is stale relative to installed BioSTEAM.
**Example:**
```python
def test_api_index_version_fresh():
    """Warn if api_index.json is older than installed packages."""
    import json
    import thermosteam as tmo
    import biosteam as bst

    index_path = Path(SKILLS_DIR) / 'biosteam-api-lookup' / 'api_index.json'
    with open(index_path) as f:
        index = json.load(f)

    meta = index.get('metadata', {})
    index_tmo_version = meta.get('thermosteam_version', 'unknown')
    installed_tmo = getattr(tmo, '__version__', 'unknown')

    if index_tmo_version != installed_tmo:
        pytest.warns(UserWarning, match="API index may be stale")
```

### Anti-Patterns to Avoid
- **Direct commit to master from CI:** Always open a PR for maintainer review. The workflow must never push directly to `master`.
- **Using `GITHUB_TOKEN` for downstream triggers:** If the PR merge needs to trigger another workflow, use a PAT instead of `GITHUB_TOKEN` (actions performed with `GITHUB_TOKEN` do not trigger new workflow runs).
- **Running all skill tests through the main pytest suite:** The main `pytest.ini` includes `--nbval` which conflicts with skill tests. Always use `-p no:nbval -p no:papis` when running skill tests.
- **Executing placeholder code blocks:** Skill code blocks contain `{placeholder}` syntax and pseudo-code. Do not attempt to execute them directly; validate structure and syntax only.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| PR creation from GitHub Actions | Custom `git push` + `gh pr create` script | `peter-evans/create-pull-request@v7` | Handles branch creation, commit signing, PR body, labels, and cleanup; battle-tested across 50k+ repos [CITED: github.com/marketplace/actions/create-pull-request] |
| Markdown frontmatter parsing | Regex-based YAML extraction | `yaml.safe_load` (PyYAML) | Proper YAML parsing handles multiline strings, lists, and escaping correctly |
| Release event detection | Polling or scheduled cron | `on: release: types: [published]` | Native GitHub event; fires exactly once per release publication |
| Test runner for skill tests | Custom test harness | pytest with existing `-p no:nbval` flag | Consistent with project; existing skill tests already use pytest |

**Key insight:** The skill self-test domain is fundamentally about static validation (structure, content, reachability), not dynamic behavior testing. Custom test harnesses add complexity without value when pytest + PyYAML already cover all needs.

## Runtime State Inventory

> This phase is infrastructure/packaging only — no rename, refactor, or migration. No runtime state inventory required.

## Common Pitfalls

### Pitfall 1: `GITHUB_TOKEN` Cannot Trigger Downstream Workflows
**What goes wrong:** The PR created by the refresh workflow merges successfully, but the merge does not trigger the `build.yml` workflow because GitHub prevents recursive workflow triggers with `GITHUB_TOKEN`.
**Why it happens:** GitHub Actions explicitly blocks workflows triggered by `GITHUB_TOKEN` from triggering additional workflow runs to prevent infinite loops.
**How to avoid:** Either (a) use a PAT (Personal Access Token) stored as a repository secret, or (b) manually trigger the build workflow after merging the PR, or (c) accept that the build will run on the next push event.
**Warning signs:** Merged PRs show no CI checks; `build.yml` status is missing on the merge commit.

### Pitfall 2: pytest.ini `addopts` Conflicts with Skill Tests
**What goes wrong:** Running `pytest .agents/skills/tests/` fails because `pytest.ini` includes `--nbval` (notebook validation) which tries to validate SKILL.md as a notebook.
**Why it happens:** The project's `pytest.ini` has `addopts = ... --nbval --current-env` which applies globally.
**How to avoid:** Always run skill tests with `-o "addopts=" -p no:nbval -p no:papis` to override the global config for the skill test directory.
**Warning signs:** `pytest` fails with nbval-related errors when run on skill tests.

### Pitfall 3: Draft Releases Do Not Trigger `published` Event
**What goes wrong:** A maintainer creates a draft release, edits it, then publishes it — but the workflow does not fire.
**Why it happens:** The `published` event only fires when a release is published from a non-draft state. Draft releases transitioning to published may not trigger reliably.
**How to avoid:** Create the release directly as non-draft, or use `types: [published, released]` as a broader trigger.
**Warning signs:** Workflow run history shows no runs for release events.

### Pitfall 4: Skill Code Blocks Contain Non-Executable Placeholders
**What goes wrong:** A self-test attempts to `exec()` fenced Python code from SKILL.md and fails because blocks contain `{placeholder}` syntax, incomplete snippets, or pseudo-code.
**Why it happens:** Skills use template syntax (`{minimal code snippet showing the fix}`, `{code snippet}`) for generative prompts; these are not meant to execute.
**How to avoid:** Only validate that code blocks are syntactically valid Python (use `ast.parse` or `compile`), do not attempt to execute them. For executable verification, maintain a separate `examples/` directory with fully runnable scripts.
**Warning signs:** `SyntaxError` or `NameError` when exec-ing skill code blocks.

## Code Examples

### Skill Structure Test (Shared Pattern)
```python
# Source: Existing Phase 4 test pattern
import os
import yaml

SKILLS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL_PATH = os.path.join(SKILLS_DIR, 'biosteam-api-lookup', 'SKILL.md')


def _read_skill(path):
    with open(path, 'r', encoding='utf-8') as f:
        return f.read()


def _parse_frontmatter(text):
    if not text.startswith('---'):
        return None, text
    parts = text.split('---', 2)
    if len(parts) < 3:
        return None, text
    return yaml.safe_load(parts[1]), parts[2]


def test_skill_file_exists():
    assert os.path.isfile(SKILL_PATH)


def test_yaml_frontmatter_valid():
    text = _read_skill(SKILL_PATH)
    fm, body = _parse_frontmatter(text)
    assert fm is not None
    assert fm.get('name') == 'biosteam-api-lookup'
    assert 'description' in fm


def test_required_sections_present():
    text = _read_skill(SKILL_PATH)
    for section in ('<objective>', '<execution_context>', '<context>', '<process>'):
        assert section in text, f"Missing section {section}"


def test_no_todo_markers():
    text = _read_skill(SKILL_PATH)
    assert 'TODO' not in text.upper()
    assert 'FIXME' not in text.upper()
```

### Bridge Reachability Test
```python
# Source: Verified against local thermosteam installation
import pytest


def test_clapeyron_bridge_reachable():
    """Verify the Clapeyron.jl bridge can be imported and instantiated."""
    from thermosteam import Chemicals
    from thermosteam.equilibrium import ClapeyronBackend
    from thermosteam.exceptions import JuliaNotAvailableError

    chemicals = Chemicals(['Water', 'Ethanol'])
    chemicals.compile()

    try:
        backend = ClapeyronBackend(chemicals, model_name='PR')
        assert backend is not None
    except JuliaNotAvailableError:
        pytest.skip("Julia/Clapeyron.jl not available on this machine")
```

### API Index Version Drift Test
```python
# Source: Derived from api_index.json metadata structure
import json
from pathlib import Path


def test_api_index_version_matches_installed():
    """Warn if the API index was generated for a different thermosteam version."""
    import thermosteam as tmo

    skills_dir = Path(__file__).resolve().parent.parent
    index_path = skills_dir / 'biosteam-api-lookup' / 'api_index.json'

    with open(index_path) as f:
        index = json.load(f)

    meta = index.get('metadata', {})
    index_version = meta.get('thermosteam_version', 'unknown')
    installed_version = getattr(tmo, '__version__', 'unknown')

    if index_version != installed_version:
        pytest.warns(
            UserWarning,
            match=f"API index version ({index_version}) does not match "
                  f"installed thermosteam ({installed_version}). "
                  f"Run: python scripts/build_api_index.py"
        )
```

### GitHub Actions Refresh Workflow
```yaml
# Source: github.com/marketplace/actions/create-pull-request
name: Refresh API Index on Release

on:
  release:
    types: [published]

jobs:
  refresh:
    runs-on: ubuntu-latest
    permissions:
      contents: write
      pull-requests: write

    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - name: Install dependencies
        run: |
          pip install -e .
          pip install git+https://github.com/BioSTEAMDevelopmentGroup/thermosteam.git
      - name: Regenerate API index
        run: python scripts/build_api_index.py
      - name: Create Pull Request
        uses: peter-evans/create-pull-request@v7
        with:
          token: ${{ secrets.GITHUB_TOKEN }}
          commit-message: "chore: regenerate API index for ${{ github.event.release.tag_name }}"
          title: "chore: regenerate API index for ${{ github.event.release.tag_name }}"
          body: |
            Automated API index refresh triggered by release ${{ github.event.release.name }}.

            - Release tag: `${{ github.event.release.tag_name }}`
            - Published by: @${{ github.event.release.author.login }}

            Please review the diff for accuracy before merging.
          branch: auto/api-index-${{ github.event.release.tag_name }}
          base: master
          labels: automated-pr, skills
          delete-branch: true
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Manual API index updates | CI-triggered regeneration + PR | Phase 5 | Reduces maintainer toil; ensures index stays in sync |
| No skill self-tests | pytest-based structure + reachability tests | Phase 5 | Catches skill breakage early; validates bridge availability |
| Skills only in CLAUDE.md table | Zero-install auto-discovery via `.agents/skills/` | Phase 3-4 (established) | Users get skills automatically on clone |

**Deprecated/outdated:**
- None identified for this phase.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Claude Code auto-discovers skills from `.agents/skills/` without additional configuration | Standard Stack | If wrong, users would need manual skill registration; but this is the documented convention per web research [ASSUMED] |
| A2 | `peter-evans/create-pull-request@v7` supports the `delete-branch: true` input | Code Examples | If wrong, branches would accumulate; but this is documented in the action README [CITED: github.com/marketplace/actions/create-pull-request] |
| A3 | The `release: types: [published]` event fires when a GitHub release is published (not draft) | Code Examples | If wrong, the workflow might not trigger; verified via GitHub Docs [CITED: docs.github.com/actions/using-workflows/events-that-trigger-workflows] |
| A4 | `thermosteam.exceptions.JuliaNotAvailableError` exists and is the correct exception to catch for missing Julia | Code Examples | If wrong, bridge reachability test would misclassify failures; verified by import test in this session [VERIFIED: local import] |
| A5 | Existing pytest invocation `-p no:nbval -p no:papis` is sufficient to avoid pytest.ini conflicts | Common Pitfalls | If wrong, skill tests might still fail due to other plugins; but this matches the existing Phase 4 test pattern [VERIFIED: existing tests] |

## Open Questions

1. **Should the CI workflow also run skill tests after regenerating the index?**
   - What we know: The workflow regenerates the API index; skill tests validate skill integrity.
   - What's unclear: Whether running the full skill test suite in the CI workflow adds value or just duplicates the build.yml test run.
   - Recommendation: Include a skill test step in the refresh workflow to catch index-generation failures that break skill assumptions. This is a low-cost addition.

2. **What happens when `biosteam` is not importable during CI (e.g., due to complex dependency chain)?**
   - What we know: `build_api_index.py` has a fallback static index when biosteam is not available.
   - What's unclear: Whether the CI environment can successfully install biosteam and thermosteam within workflow time limits.
   - Recommendation: Test the workflow on a fork first. The script's static fallback ensures the workflow won't fail entirely, but the generated index would be stale.

3. **Should the version drift test be a warning or a hard failure?**
   - What we know: D-06 specifies "emits a warning" not "fails the test."
   - What's unclear: Whether `pytest.warns()` is the right mechanism or if a custom warning via `warnings.warn()` is better.
   - Recommendation: Use `warnings.warn()` with `UserWarning` category; this emits a visible warning without failing the test suite. Document this behavior in CLAUDE.md.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | build_api_index.py, pytest | Yes | 3.12.3 | — |
| pytest | Skill self-tests | Yes | 9.0.2 | — |
| PyYAML | Frontmatter parsing | Yes | 6.0.3 | — |
| git | CI workflow, local dev | Yes | 2.43.0 | — |
| GitHub Actions | CI automation | Yes (remote) | — | Manual PR creation |
| thermosteam | API index generation, bridge tests | Yes (local) | 0.53.4 | Static fallback index |
| biosteam | API index generation | Partial (import issues) | 2.53.10 | Static fallback index |
| Julia/Clapeyron.jl | Bridge reachability test | Yes | — | pytest.skip with reason |

**Missing dependencies with no fallback:**
- None identified.

**Missing dependencies with fallback:**
- If Julia/Clapeyron.jl is unavailable: `pytest.skip("Julia not available")` per D-10.
- If biosteam import fails during CI: `build_api_index.py` uses static fallback per existing script logic.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.0.2 |
| Config file | `pytest.ini` (project root) — skill tests override with `-p no:nbval -p no:papis` |
| Quick run command | `pytest .agents/skills/tests/ -p no:nbval -p no:papis -x` |
| Full suite command | `pytest .agents/skills/tests/ -p no:nbval -p no:papis -v` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| SKILL-05 | Skills auto-discovered on clone | manual-only | Clone repo, open in Claude Code, verify skills appear | N/A — runtime behavior |
| SKILL-05 | API index refresh on release | integration | Test workflow on fork with dummy release | No — new workflow file needed |
| SKILL-05 | Skill structure valid (frontmatter, sections) | unit | `pytest .agents/skills/tests/test_skill_structure.py -x` | Partial — exists for 2 skills |
| SKILL-05 | No TODO markers in skills | unit | `pytest .agents/skills/tests/test_skill_structure.py -x` | Partial — exists for 2 skills |
| SKILL-05 | Bridge reachability (ClapeyronBackend) | unit | `pytest .agents/skills/tests/test_biosteam_api_lookup.py -x` | No — new test needed |
| SKILL-05 | Version drift detection | unit | `pytest .agents/skills/tests/test_biosteam_api_lookup.py -x` | No — new test needed |
| SKILL-05 | Referenced resource files exist | unit | `pytest .agents/skills/tests/test_skill_structure.py -x` | No — new test needed |

### Sampling Rate
- **Per task commit:** `pytest .agents/skills/tests/ -p no:nbval -p no:papis -x`
- **Per wave merge:** Full skill test suite + existing project tests
- **Phase gate:** Full skill test suite green before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `.agents/skills/tests/test_biosteam_api_lookup.py` — covers bridge reachability, version drift
- [ ] `.agents/skills/tests/test_biosteam_flow_construct.py` — covers template validation
- [ ] `.agents/skills/tests/test_skill_structure.py` — shared structure validation (frontmatter, sections, TODOs, resources)
- [ ] `.agents/skills/tests/conftest.py` — shared fixtures (SKILLS_DIR, _read_skill, _parse_frontmatter)
- [ ] `scripts/test_skills.py` — thin wrapper for user convenience
- [ ] `.github/workflows/refresh-api-index.yml` — CI workflow for release-triggered regeneration

## Security Domain

> Phase 5 is infrastructure/packaging with minimal security surface. The CI workflow uses `GITHUB_TOKEN` with `contents: write` and `pull-requests: write` permissions — these are standard and scoped to the repository. No user input is processed. No secrets are exposed in skill files.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | No | N/A — no auth in this phase |
| V3 Session Management | No | N/A |
| V4 Access Control | No | N/A — GITHUB_TOKEN permissions are repository-scoped by design |
| V5 Input Validation | Yes | Skill tests validate that SKILL.md files contain no unexpected executable content; code blocks are parsed but not executed |
| V6 Cryptography | No | N/A — no crypto operations |

### Known Threat Patterns

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Malicious PR from compromised CI | Tampering | PR requires maintainer review before merge; workflow never commits directly to master |
| Skill prompt injection | Tampering | Skills are static files in version control; no dynamic user input is embedded in prompts |

## Sources

### Primary (HIGH confidence)
- Existing test patterns: `.agents/skills/tests/test_thermo_failure_diagnosis.py`, `test_thermo_model_recommend.py` — verified structure validation approach
- Local environment verification: pytest 9.0.2, PyYAML 6.0.3, thermosteam 0.53.4, ClapeyronBackend instantiation successful
- `scripts/build_api_index.py` — verified output format and version metadata structure
- `biosteam/__init__.py` — version is `2.53.10`

### Secondary (MEDIUM confidence)
- [GitHub Docs: Events that trigger workflows](https://docs.github.com/actions/using-workflows/events-that-trigger-workflows) — release event behavior
- [GitHub Marketplace: Create Pull Request](https://github.com/marketplace/actions/create-pull-request) — action inputs and permissions
- [Baeldung: Create PR with GitHub Actions](https://www.baeldung.com/ops/github-actions-create-pr) — workflow patterns

### Tertiary (LOW confidence)
- Web search results for Claude Code skills ecosystem (Firecrawl blog, arxiv paper) — general skills landscape
- Web search for pytest-markdown-docs and markdown-pytest — tool existence and versions verified via PyPI, but usage patterns not deeply explored

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — all tools already exist in the project; no new dependencies
- Architecture: HIGH — patterns derived from existing code and verified against local environment
- Pitfalls: MEDIUM — GHA behavior documented but not tested on this specific repository
- CI workflow: MEDIUM — pattern is well-documented but needs testing on a fork

**Research date:** 2026-06-10
**Valid until:** 2026-07-10 (stable ecosystem — GitHub Actions and pytest are mature)
