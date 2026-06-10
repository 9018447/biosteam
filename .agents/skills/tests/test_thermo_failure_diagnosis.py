"""Verification tests for thermo-failure-diagnosis skill.

These tests validate the structure and content of the SKILL.md file against
the conversational UAT cases defined in the phase plan (T-4). They do not
invoke the Claude Code skill runtime; instead they assert that the required
keywords, branches, and code snippets are present in the skill prompt.
"""
import os
import yaml

SKILLS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIAGNOSIS_SKILL = os.path.join(SKILLS_DIR, 'thermo-failure-diagnosis', 'SKILL.md')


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
    assert os.path.isfile(DIAGNOSIS_SKILL)


def test_yaml_frontmatter_valid():
    text = _read_skill(DIAGNOSIS_SKILL)
    fm, body = _parse_frontmatter(text)
    assert fm is not None
    assert fm.get('name') == 'thermo-failure-diagnosis'
    assert 'Clapeyron' in fm.get('description', '')
    assert fm.get('allowed-tools') == ['Read', 'Bash']


def test_required_sections_present():
    text = _read_skill(DIAGNOSIS_SKILL)
    for section in ('<objective>', '<execution_context>', '<context>', '<process>'):
        assert section in text, f"Missing section {section}"


def test_exception_branches_present():
    text = _read_skill(DIAGNOSIS_SKILL)
    for branch in (
        'ClapeyronConvergenceError',
        'ClapeyronModelError',
        'ClapeyronNumericalError',
        'JuliaNotAvailableError',
        'UnknownClapeyronError',
    ):
        assert branch in text, f"Missing branch {branch}"


def test_integration_references_present():
    text = _read_skill(DIAGNOSIS_SKILL)
    assert 'tmo.settings.thermo_backend' in text
    assert 'tmo.settings.thermo_safeguards' in text
    assert 'ClapeyronBackend' in text
    assert 'ClapeyronError' in text
    assert 'suggestion' in text


def test_common_mistakes_table_present():
    text = _read_skill(DIAGNOSIS_SKILL)
    assert 'Temperature in Celsius' in text
    assert 'Forgot `chemicals.compile()`' in text
    assert "Mole fractions don't sum to 1" in text


def test_graceful_fallback_present():
    text = _read_skill(DIAGNOSIS_SKILL)
    assert 'graceful fallback' in text.lower() or 'Graceful fallback' in text
    assert 'biosteam-api-lookup' in text


class TestDiagnosisSkillCases:
    """Conversational UAT cases rendered as content assertions."""

    def test_case_convergence_error(self):
        text = _read_skill(DIAGNOSIS_SKILL)
        assert 'near-critical' in text.lower() or 'critical point' in text.lower()
        assert 'Switch model' in text or 'switch model' in text
        assert 'thermo_safeguards = False' in text

    def test_case_model_error(self):
        text = _read_skill(DIAGNOSIS_SKILL)
        assert 'UNIFAC' in text
        assert 'component names' in text.lower() or 'Clapeyron recognizes' in text

    def test_case_numerical_error(self):
        text = _read_skill(DIAGNOSIS_SKILL)
        assert '0.95*Tc' in text or 'near-critical' in text.lower()
        assert '`Tc`, `Pc`, and `omega`' in text or 'Tc, Pc, and omega' in text
        assert 'thermo_safeguards = True' in text

    def test_case_julia_not_available(self):
        text = _read_skill(DIAGNOSIS_SKILL)
        assert 'pip install pyclapeyron' in text
        assert "tmo.settings.thermo_backend = 'thermosteam'" in text
        assert 'julia --version' in text

    def test_case_unknown_error(self):
        text = _read_skill(DIAGNOSIS_SKILL)
        assert 'T is in Kelvin' in text or 'Kelvin' in text
        assert 'mole fractions sum to 1' in text
        assert 'report the issue' in text.lower() or 'traceback' in text.lower()

    def test_case_non_clapeyron_fallback(self):
        text = _read_skill(DIAGNOSIS_SKILL)
        assert 'not a Clapeyron.jl-specific error' in text or 'NOT a ClapeyronError' in text


if __name__ == '__main__':
    import pytest
    pytest.main([__file__, '-v'])
