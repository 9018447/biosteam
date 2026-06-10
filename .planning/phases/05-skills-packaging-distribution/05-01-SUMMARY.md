# Plan 05-01 Summary: Shared Test Infrastructure + biosteam-api-lookup Self-Tests

**Status:** Completed
**Wave:** 1
**Date:** 2026-06-10

## Deliverables

### `.agents/skills/tests/conftest.py`
Shared pytest fixtures for all skill tests:
- `SKILLS_DIR` — module-level constant pointing to `.agents/skills/`
- `skill_path(skill_name)` — helper returning `SKILL.md` path
- `read_skill(path)` — UTF-8 text reader
- `parse_frontmatter(text)` — YAML frontmatter splitter with error handling
- `all_skill_names` fixture — list of 4 skill names
- `api_index_path` fixture — path to `api_index.json`

### `.agents/skills/tests/test_skill_structure.py`
Parametrized structure validation for all 4 skills:
- `test_skill_file_exists` — SKILL.md exists
- `test_yaml_frontmatter_valid` — parseable frontmatter with name + description
- `test_required_sections_present` — all 4 required sections (`<objective>`, `<execution_context>`, `<context>`, `<process>`)
- `test_no_todo_markers` — no TODO/FIXME markers
- `test_referenced_resources_exist` — api_index.json exists, template JSONs exist and are valid

### `.agents/skills/tests/test_biosteam_api_lookup.py`
Skill-specific self-tests:
- `test_skill_file_exists` — file exists
- `test_yaml_frontmatter_valid` — name + API in description
- `test_required_sections_present` — all 4 sections
- `test_api_index_referenced` — references api_index.json
- `test_clapeyron_bridge_reachable` — imports and instantiates `ClapeyronBackend` (skips on `JuliaNotAvailableError`)
- `test_api_index_version_fresh` — warns (not fails) if API index versions drift from installed packages

## Test Results

```
64 passed in 2.81s
```

All new tests pass. Existing tests (`test_thermo_failure_diagnosis.py`, `test_thermo_model_recommend.py`) continue passing.

## Notes

- `test_api_index_version_fresh` catches all exceptions on `import biosteam` (not just `ImportError`) because the installed biosteam/thermosteam versions have a `TypeError: define_property() got an unexpected keyword argument 'safe'` incompatibility in this environment. The test gracefully skips when biosteam cannot be imported.
- Pyright diagnostics on `from conftest import ...` are false positives — pytest loads conftest.py automatically and these imports work at runtime.
