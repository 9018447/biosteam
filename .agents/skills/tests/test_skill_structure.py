"""Structure validation tests for all BioSTEAM skills.

Validates that every SKILL.md file in the suite:
- Exists on disk
- Has valid YAML frontmatter with required keys
- Contains all required sections
- Has no TODO or FIXME markers
- References only existing bundled resources
"""
import json
import pytest
import yaml
from conftest import SKILLS_DIR, skill_path, read_skill, parse_frontmatter

REQUIRED_SECTIONS = ('<objective>', '<execution_context>', '<context>', '<process>')
SKILL_NAMES = [
    'biosteam-api-lookup',
    'biosteam-flow-construct',
    'thermo-failure-diagnosis',
    'thermo-model-recommend',
]


@pytest.mark.parametrize('skill_name', SKILL_NAMES)
def test_skill_file_exists(skill_name):
    """Each skill's SKILL.md file must exist."""
    assert skill_path(skill_name).is_file(), f"Missing {skill_name}/SKILL.md"


@pytest.mark.parametrize('skill_name', SKILL_NAMES)
def test_yaml_frontmatter_valid(skill_name):
    """Each skill must have parseable YAML frontmatter with name and description."""
    text = read_skill(skill_path(skill_name))
    fm, body = parse_frontmatter(text)
    assert fm is not None, f"{skill_name}: missing or invalid frontmatter"
    assert 'name' in fm, f"{skill_name}: frontmatter missing 'name' key"
    assert fm['name'] == skill_name, f"{skill_name}: frontmatter name mismatch"
    assert 'description' in fm, f"{skill_name}: frontmatter missing 'description' key"


@pytest.mark.parametrize('skill_name', SKILL_NAMES)
def test_required_sections_present(skill_name):
    """Each skill must contain all four required sections."""
    text = read_skill(skill_path(skill_name))
    for section in REQUIRED_SECTIONS:
        assert section in text, f"{skill_name}: missing section {section}"


@pytest.mark.parametrize('skill_name', SKILL_NAMES)
def test_no_todo_markers(skill_name):
    """No published skill should contain TODO or FIXME markers."""
    text = read_skill(skill_path(skill_name))
    upper = text.upper()
    assert 'TODO' not in upper, f"{skill_name}: contains TODO marker"
    assert 'FIXME' not in upper, f"{skill_name}: contains FIXME marker"


@pytest.mark.parametrize('skill_name', SKILL_NAMES)
def test_referenced_resources_exist(skill_name):
    """Files referenced in <execution_context> or <context> must exist."""
    text = read_skill(skill_path(skill_name))

    # biosteam-api-lookup: api_index.json must exist
    if skill_name == 'biosteam-api-lookup':
        api_index = SKILLS_DIR / 'biosteam-api-lookup' / 'api_index.json'
        assert api_index.is_file(), "biosteam-api-lookup: api_index.json missing"

    # biosteam-flow-construct: at least one template JSON must exist
    if skill_name == 'biosteam-flow-construct':
        templates_dir = SKILLS_DIR / 'biosteam-flow-construct' / 'templates'
        json_files = list(templates_dir.glob('*.json'))
        assert len(json_files) > 0, "biosteam-flow-construct: no template JSON files found"
        # Validate each template is valid JSON and has required fields
        for template_file in json_files:
            with open(template_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            required_keys = ('name', 'display_name', 'tags', 'description',
                             'chemicals', 'units', 'system_id', 'template_code')
            for key in required_keys:
                assert key in data, f"{template_file.name}: missing key '{key}'"
            assert isinstance(data['template_code'], str) and data['template_code'], \
                f"{template_file.name}: template_code must be non-empty string"
            assert isinstance(data['chemicals'], list) and all(isinstance(c, str) for c in data['chemicals']), \
                f"{template_file.name}: chemicals must be list of strings"
            assert isinstance(data['tags'], list), \
                f"{template_file.name}: tags must be a list"
