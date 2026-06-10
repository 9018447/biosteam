# Plan 05-02 Summary: biosteam-flow-construct Test + test_skills.py Wrapper

**Status:** Completed
**Wave:** 2
**Date:** 2026-06-10

## Deliverables

### `.agents/skills/tests/test_biosteam_flow_construct.py`
Skill-specific self-tests for flow-construct:
- `test_skill_file_exists` — SKILL.md exists
- `test_yaml_frontmatter_valid` — name + flowsheet/simulation in description
- `test_required_sections_present` — all 4 sections
- `test_templates_referenced` — references templates directory
- `test_templates_valid_json` — all JSON files parse without error
- `test_no_todo_markers` — no TODO/FIXME
- `test_templates_have_required_fields[*.json]` — parametrized: each template has `name`, `display_name`, `tags`, `description`, `chemicals`, `units`, `system_id`, `template_code`; `template_code` is non-empty string; `chemicals` is list of strings; `tags` is a list

### `scripts/test_skills.py`
Thin user-facing wrapper:
- Runs `pytest .agents/skills/tests/` with `-o addopts= -p no:nbval -p no:papis`
- `--quick` / `-x` — stop on first failure
- `--quiet` / `-q` — omit `-v`
- `--pattern` / `-k` — filter tests by expression
- Prints helpful message before running
- Exits with pytest's return code
- Handles missing pytest gracefully

## Test Results

```
64 passed in 2.81s
```

## Notes

- The wrapper must use `-o addopts=` to override `pytest.ini`'s default `--nbval --current-env` flags, which cause errors when the nbval plugin is disabled with `-p no:nbval`.
- All 6 templates pass validation: `distillation_train.json`, `fermentation_distillation.json`, `heat_exchange_network.json`, `mix_flash_separate.json`, `oil_extraction_transesterification.json`, `pretreatment_eh_fermentation.json`.
