"""Self-tests for the biosteam-flow-construct skill.

Validates skill structure and all template JSON files.
"""
import json
import pytest
from conftest import SKILLS_DIR, read_skill, parse_frontmatter

SKILL_PATH = SKILLS_DIR / 'biosteam-flow-construct' / 'SKILL.md'
TEMPLATES_DIR = SKILLS_DIR / 'biosteam-flow-construct' / 'templates'


def test_skill_file_exists():
    """SKILL.md file must exist."""
    assert SKILL_PATH.is_file()


def test_yaml_frontmatter_valid():
    """Frontmatter must have correct name and flowsheet/simulation description."""
    text = read_skill(SKILL_PATH)
    fm, body = parse_frontmatter(text)
    assert fm is not None, "missing or invalid frontmatter"
    assert fm.get('name') == 'biosteam-flow-construct', "frontmatter name mismatch"
    desc = fm.get('description', '').lower()
    assert 'flowsheet' in desc or 'simulation' in desc, \
        "description must mention flowsheet or simulation"


def test_required_sections_present():
    """All four required sections must be present."""
    text = read_skill(SKILL_PATH)
    for section in ('<objective>', '<execution_context>', '<context>', '<process>'):
        assert section in text, f"Missing section {section}"


def test_templates_referenced():
    """Skill text must reference templates."""
    text = read_skill(SKILL_PATH)
    assert 'templates/' in text or 'templates' in text, \
        "skill must reference templates directory"


def test_templates_valid_json():
    """All JSON files in templates/ must be valid JSON."""
    json_files = list(TEMPLATES_DIR.glob('*.json'))
    assert len(json_files) > 0, "no template JSON files found"
    for json_file in json_files:
        with open(json_file, 'r', encoding='utf-8') as f:
            json.load(f)  # raises JSONDecodeError on invalid JSON


def test_no_todo_markers():
    """No TODO or FIXME markers in skill text."""
    text = read_skill(SKILL_PATH)
    upper = text.upper()
    assert 'TODO' not in upper, "contains TODO marker"
    assert 'FIXME' not in upper, "contains FIXME marker"


# Build the list of template files for parametrization
_TEMPLATE_FILES = [p for p in sorted(TEMPLATES_DIR.glob('*.json'))]


@pytest.mark.parametrize('template_file', _TEMPLATE_FILES, ids=[p.name for p in _TEMPLATE_FILES])
def test_templates_have_required_fields(template_file):
    """Each template must have all required fields with correct types."""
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
