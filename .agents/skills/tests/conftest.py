"""Shared pytest fixtures for BioSTEAM skill self-tests."""
from pathlib import Path
import yaml
import pytest

SKILLS_DIR = Path(__file__).resolve().parent.parent


def skill_path(skill_name: str) -> Path:
    """Return the path to a skill's SKILL.md file."""
    return SKILLS_DIR / skill_name / 'SKILL.md'


def read_skill(path: Path) -> str:
    """Read a SKILL.md file as UTF-8 text."""
    with open(path, 'r', encoding='utf-8') as f:
        return f.read()


def parse_frontmatter(text: str):
    """Split YAML frontmatter from the body of a SKILL.md file.

    Returns (frontmatter_dict, body_text) or (None, text) if no valid
    frontmatter is found.
    """
    if not text.startswith('---'):
        return None, text
    parts = text.split('---', 2)
    if len(parts) < 3:
        return None, text
    try:
        frontmatter = yaml.safe_load(parts[1])
    except yaml.YAMLError:
        return None, text
    return frontmatter, parts[2]


@pytest.fixture
def all_skill_names():
    """Return the list of all skill names in the suite."""
    return [
        'biosteam-api-lookup',
        'biosteam-flow-construct',
        'thermo-failure-diagnosis',
        'thermo-model-recommend',
    ]


@pytest.fixture
def api_index_path():
    """Return the path to the API index JSON file."""
    return SKILLS_DIR / 'biosteam-api-lookup' / 'api_index.json'
