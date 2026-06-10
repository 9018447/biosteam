"""Verification tests for thermo-model-recommend skill.

These tests validate the structure and content of the SKILL.md file against
the conversational UAT cases defined in the phase plan (T-5). They do not
invoke the Claude Code skill runtime; instead they assert that the required
models, decision rules, and code snippets are present in the skill prompt.
"""
import os
import yaml

SKILLS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RECOMMEND_SKILL = os.path.join(SKILLS_DIR, 'thermo-model-recommend', 'SKILL.md')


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
    assert os.path.isfile(RECOMMEND_SKILL)


def test_yaml_frontmatter_valid():
    text = _read_skill(RECOMMEND_SKILL)
    fm, body = _parse_frontmatter(text)
    assert fm is not None
    assert fm.get('name') == 'thermo-model-recommend'
    assert 'thermodynamic model' in fm.get('description', '').lower()
    assert fm.get('allowed-tools') == ['Read', 'Bash']


def test_required_sections_present():
    text = _read_skill(RECOMMEND_SKILL)
    for section in ('<objective>', '<execution_context>', '<context>', '<process>'):
        assert section in text, f"Missing section {section}"


def test_model_catalog_present():
    text = _read_skill(RECOMMEND_SKILL)
    for model in ('PCSAFT', 'NRTL', 'UNIFAC', 'COSMO-SAC', 'SAFT-gamma-Mie', 'PR', 'SRK'):
        assert model in text, f"Missing model {model}"


def test_decision_matrix_rules_present():
    text = _read_skill(RECOMMEND_SKILL)
    for rule in (
        'Data availability',
        'Polarity',
        'Molecular size',
        'Temperature/Pressure range',
        'Number of components',
    ):
        assert rule in text, f"Missing rule {rule}"


def test_three_tier_ranking_present():
    text = _read_skill(RECOMMEND_SKILL)
    assert 'Best fit' in text
    assert 'Good alternative' in text or 'Good alt' in text
    assert 'Quick start' in text


def test_integration_references_present():
    text = _read_skill(RECOMMEND_SKILL)
    assert 'tmo.settings.thermo_backend' in text
    assert 'tmo.settings.thermo_safeguards' in text
    assert 'ClapeyronBackend' in text


def test_clapeyron_differentiators_present():
    text = _read_skill(RECOMMEND_SKILL)
    assert 'Clapeyron.jl differentiators' in text
    for diff in ('PCSAFT', 'SAFT-VR-Mie', 'CPA', 'COSMO-SAC'):
        assert diff in text, f"Missing differentiator {diff}"


class TestRecommendSkillCases:
    """Conversational UAT cases rendered as content assertions."""

    def test_case_polar_with_data(self):
        text = _read_skill(RECOMMEND_SKILL)
        assert 'NRTL' in text
        assert 'UNIQUAC' in text
        assert 'UNIFAC' in text

    def test_case_nonpolar_no_data(self):
        text = _read_skill(RECOMMEND_SKILL)
        assert 'PR' in text
        assert 'SRK' in text
        assert 'kij=0' in text or 'kij = 0' in text or 'kij from correlations' in text

    def test_case_large_molecules(self):
        text = _read_skill(RECOMMEND_SKILL)
        assert 'PCSAFT' in text
        assert 'SAFT-gamma-Mie' in text or 'SAFTgammaMie' in text

    def test_case_near_critical(self):
        text = _read_skill(RECOMMEND_SKILL)
        assert 'PCSAFT' in text
        assert 'near-critical' in text.lower() or 'near critical' in text.lower()
        assert 'thermo_safeguards' in text

    def test_case_no_data_predictive(self):
        text = _read_skill(RECOMMEND_SKILL)
        assert 'COSMO-SAC' in text
        assert 'UNIFAC' in text


if __name__ == '__main__':
    import pytest
    pytest.main([__file__, '-v'])
