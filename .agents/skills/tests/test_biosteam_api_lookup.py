"""Self-tests for the biosteam-api-lookup skill.

Validates skill structure, ClapeyronBackend bridge reachability,
and API index version freshness against installed packages.
"""
import json
import warnings
import pytest
from pathlib import Path
from conftest import SKILLS_DIR, read_skill, parse_frontmatter

SKILL_PATH = SKILLS_DIR / 'biosteam-api-lookup' / 'SKILL.md'
API_INDEX_PATH = SKILLS_DIR / 'biosteam-api-lookup' / 'api_index.json'


def test_skill_file_exists():
    """SKILL.md file must exist."""
    assert SKILL_PATH.is_file()


def test_yaml_frontmatter_valid():
    """Frontmatter must have correct name and API-related description."""
    text = read_skill(SKILL_PATH)
    fm, body = parse_frontmatter(text)
    assert fm is not None, "missing or invalid frontmatter"
    assert fm.get('name') == 'biosteam-api-lookup', "frontmatter name mismatch"
    assert 'API' in fm.get('description', ''), "description must mention API"


def test_required_sections_present():
    """All four required sections must be present."""
    text = read_skill(SKILL_PATH)
    for section in ('<objective>', '<execution_context>', '<context>', '<process>'):
        assert section in text, f"Missing section {section}"


def test_api_index_referenced():
    """Skill text must reference the API index file."""
    text = read_skill(SKILL_PATH)
    assert 'api_index.json' in text, "skill must reference api_index.json"


def test_clapeyron_bridge_reachable():
    """ClapeyronBackend can be imported and instantiated (skip if Julia unavailable)."""
    try:
        import thermosteam as tmo
        from thermosteam.equilibrium import ClapeyronBackend
        from thermosteam.exceptions import JuliaNotAvailableError
    except ImportError as e:
        pytest.skip(f"Required imports unavailable: {e}")

    chemicals = tmo.Chemicals(['Water', 'Ethanol'])
    chemicals.compile()
    try:
        backend = ClapeyronBackend(chemicals, model_name='PR')
    except JuliaNotAvailableError:
        pytest.skip("Julia/Clapeyron.jl not available on this machine")
    assert backend is not None, "ClapeyronBackend instantiation returned None"


def test_api_index_version_fresh():
    """Emit a warning if API index versions drift from installed packages."""
    # Skip if we can't read the index
    if not API_INDEX_PATH.is_file():
        pytest.skip("api_index.json not found")

    try:
        import thermosteam as tmo
    except ImportError:
        pytest.skip("thermosteam not installed")

    try:
        import biosteam as bst
    except Exception:
        bst = None

    with open(API_INDEX_PATH, 'r', encoding='utf-8') as f:
        index = json.load(f)

    metadata = index.get('metadata', {})
    index_tmo = metadata.get('thermosteam_version', 'unknown')
    index_bst = metadata.get('biosteam_version', 'unknown')

    installed_tmo = getattr(tmo, '__version__', 'unknown')
    installed_bst = getattr(bst, '__version__', 'unknown') if bst else 'unknown'

    if index_tmo != installed_tmo and installed_tmo != 'unknown':
        warnings.warn(
            f"API index thermosteam version ({index_tmo}) does not match "
            f"installed ({installed_tmo}). Run: python scripts/build_api_index.py",
            UserWarning,
        )

    if index_bst != installed_bst and installed_bst != 'unknown':
        warnings.warn(
            f"API index biosteam version ({index_bst}) does not match "
            f"installed ({installed_bst}). Run: python scripts/build_api_index.py",
            UserWarning,
        )

    # Test always passes — the warning is the signal, not a failure
    assert True
