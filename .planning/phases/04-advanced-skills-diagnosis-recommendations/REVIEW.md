---
phase: 04-advanced-skills-diagnosis-recommendations
reviewed: 2026-06-10T12:00:00Z
depth: standard
files_reviewed: 6
files_reviewed_list:
  - .agents/skills/thermo-failure-diagnosis/SKILL.md
  - .agents/skills/thermo-model-recommend/SKILL.md
  - .agents/skills/tests/test_thermo_failure_diagnosis.py
  - .agents/skills/tests/test_thermo_model_recommend.py
  - CLAUDE.md
  - .planning/phases/04-advanced-skills-diagnosis-recommendations/PLAN.md
findings:
  critical: 0
  warning: 3
  info: 4
  total: 7
status: issues_found
---

# Phase 4: Code Review Report

**Reviewed:** 2026-06-10
**Depth:** standard
**Files Reviewed:** 6
**Status:** issues_found

## Summary

Phase 4 introduces two new Claude Code skills (`thermo-failure-diagnosis`, `thermo-model-recommend`) and their verification tests, plus updates to `CLAUDE.md`. The deliverables are well-structured, follow the established SKILL.md format, and the tests pass (26/26). However, there are factual inconsistencies between the skills and the actual Clapeyron.jl bridge API, gaps in test coverage, and a documentation inconsistency in `CLAUDE.md` that should be addressed before the phase is considered complete.

## Warnings

### WR-01: Skill references `ClapeyronBackend` import path that may not exist

**File:** `.agents/skills/thermo-failure-diagnosis/SKILL.md:34`, `.agents/skills/thermo-model-recommend/SKILL.md:32`
**Issue:** Both skills instruct users to use `from thermosteam.equilibrium import ClapeyronBackend`. The actual implementation is located at `thermosteam/thermosteam/equilibrium/clapeyron_backend.py`. Unless there is a re-export in `thermosteam/equilibrium/__init__.py`, this import will fail with `ImportError` for users following the skill's code examples.
**Fix:** Verify the re-export exists:

```python
# In thermosteam/equilibrium/__init__.py
from .clapeyron_backend import ClapeyronBackend
```

If it does not exist, update both SKILL.md files to use the correct import:

```python
from thermosteam.equilibrium.clapeyron_backend import ClapeyronBackend
```

### WR-02: `thermo-model-recommend` uses `COSMO-SAC` as Clapeyron name, but bridge maps it to `COSMOSAC10`

**File:** `.agents/skills/thermo-model-recommend/SKILL.md:50`
**Issue:** The Model Catalog lists `COSMO-SAC` with Clapeyron Name `COSMOSAC10`. This is correct. However, the skill's code snippet template (Template D) and process text tell users to call `ClapeyronBackend.describe_params('NRTL')` and `model_name='NRTL'`. If a user follows the recommendation table and passes `model_name='COSMO-SAC'`, the bridge's `_MODEL_MAP` accepts the hyphenated alias and maps it to `COSMOSAC10`, but `describe_model_params('COSMO-SAC')` will fail because `model_params.py` only registers `COSMOSAC`, not the hyphenated alias.
**Fix:** Add the `COSMO-SAC` alias to `model_params.py` or change the skill to consistently recommend `COSMOSAC` (the registered name) in code snippets. Also test that `ClapeyronBackend.describe_params('COSMO-SAC')` works if the skill promotes that spelling.

### WR-03: Tests only assert string presence; they do not validate YAML frontmatter schema or code snippet correctness

**File:** `.agents/skills/tests/test_thermo_failure_diagnosis.py:20-26`, `.agents/skills/tests/test_thermo_model_recommend.py:20-26`
**Issue:** `_parse_frontmatter` returns `body` but the test suite never validates that the body contains well-formed sections, that code snippets are syntactically valid Python, or that the YAML frontmatter includes all required keys (e.g., no `model` key is checked). The tests are therefore brittle: they guarantee keyword presence but not correctness or completeness. For example, a malformed `---` inside the body could break frontmatter parsing, and the tests would still pass.
**Fix:** Add assertions for:

1. Required frontmatter keys: `name`, `description`, `argument-hint`, `allowed-tools`.
2. That `body` is non-empty and contains balanced XML-like section tags.
3. That Python code blocks inside the skill are syntactically valid (use `ast.parse`).

Example addition:

```python
import ast

def test_code_snippets_are_valid_python():
    text = _read_skill(DIAGNOSIS_SKILL)
    # Extract fenced python blocks and parse them
    for block in re.findall(r'```python\n(.*?)\n```', text, re.DOTALL):
        ast.parse(block)
```

## Info

### IN-01: `thermo-failure-diagnosis` suggests `tmo.settings.thermo_safeguards = False` without warning about propagation of bad results

**File:** `.agents/skills/thermo-failure-diagnosis/SKILL.md:63`
**Issue:** The skill lists "Disable safeguards temporarily" as a convergence fix and includes a generic note that safeguards catch near-critical conditions. It does not explicitly warn that disabling safeguards can allow NaN/Inf to propagate downstream and corrupt simulation results. Beginners may leave safeguards disabled.
**Fix:** Strengthen the safeguard note in Branch A and the global note at step 5:

```markdown
> Only disable safeguards for debugging a single calculation. Re-enable
> immediately after: `tmo.settings.thermo_safeguards = True`. Disabled
> safeguards allow NaN/Inf to propagate and can corrupt recycle loops.
```

### IN-02: `thermo-model-recommend` decision matrix lacks guidance for electrolytes/ions

**File:** `.agents/skills/thermo-model-recommend/SKILL.md:58-98`
**Issue:** The decision matrix covers polarity, molecular size, T/P range, data availability, and number of components, but does not mention electrolytes, salts, or ionic systems. Clapeyron.jl has limited electrolyte support, and recommending standard EOS/activity models for ionic systems could mislead users.
**Fix:** Add an explicit note in the Model Catalog or Decision Matrix:

```markdown
> Electrolytes and ionic species are not covered by this decision matrix.
> For electrolyte systems, use specialized models outside Clapeyron.jl
> or consult the thermosteam fallback path.
```

### IN-03: CLAUDE.md Project Skills table description for `thermo-failure-diagnosis` is missing newer triggers

**File:** `CLAUDE.md:338`
**Issue:** The `CLAUDE.md` Project Skills table lists triggers: `"convergence", "failed to converge", "bubble point", "flash failed", "Clapeyron", "numerical error", "NaN", "model error", "Julia not available"`. The actual SKILL.md frontmatter includes additional triggers (`"dew point"`, `"not supported"`, `"pyclapeyron"`, `"thermo backend error"`, `"calculation failed"`, `"property method"`, `"equilibrium error"`) that are omitted from the project documentation. This inconsistency may reduce skill discoverability.
**Fix:** Synchronize the trigger list in `CLAUDE.md` with the SKILL.md frontmatter, or simply reference the SKILL.md for the canonical trigger list.

### IN-04: `thermo-model-recommend` uses `DortmundUNIFAC` in Rule 1 but catalog only lists `UNIFAC`

**File:** `.agents/skills/thermo-model-recommend/SKILL.md:64`
**Issue:** Rule 1 says "Has only group contribution data (UNIFAC groups) → **UNIFAC** or **DortmundUNIFAC** (Quick start)", but the 12-core Model Catalog table does not include `DortmundUNIFAC`. Users may search for it and not find parameter guidance.
**Fix:** Add `DortmundUNIFAC` to the Model Catalog table with its Clapeyron name (`UNIFAC` via Dortmund parameter set) and a note distinguishing it from standard UNIFAC.

---

_Reviewed: 2026-06-10_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
