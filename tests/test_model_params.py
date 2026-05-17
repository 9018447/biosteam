# -*- coding: utf-8 -*-
"""Tests for the user-friendly model parameter interface."""
import pytest
import sys
import os

# Apply editable finder fix
try:
    import __editable___thermosteam_0_53_4_finder as _tm_finder
    if _tm_finder._EditableFinder in sys.meta_path:
        sys.meta_path.remove(_tm_finder._EditableFinder)
    sys.meta_path.insert(0, _tm_finder._EditableFinder)
except ImportError:
    pass

import thermosteam as tmo
from thermosteam.equilibrium.model_params import (
    ParamSpec, ModelParamSpec, validate_params, describe_model_params,
    format_params_help, get_model_spec, auto_fill_from_chemicals,
)


class TestParamSpec:
    def test_create_param_spec(self):
        p = ParamSpec('Tc', 'Critical temperature', param_type=float,
                       unit='K', source='chemical.Tc', example='514.0')
        assert p.name == 'Tc'
        assert p.param_type is float
        assert p.required is True
        assert p.unit == 'K'

    def test_optional_param(self):
        p = ParamSpec('kijs', 'Binary interaction parameters',
                       param_type=list, required=False, default=None)
        assert p.required is False
        assert p.default is None


class TestModelParamSpec:
    def test_required_and_optional(self):
        spec = ModelParamSpec('test', 'Test model', params=[
            ParamSpec('a', 'param a', required=True),
            ParamSpec('b', 'param b', required=False),
        ])
        assert len(spec.required_params) == 1
        assert len(spec.optional_params) == 1
        assert spec.required_params[0].name == 'a'


class TestGetModelSpec:
    def test_known_models(self):
        for name in ('PR', 'SRK', 'NRTL', 'Wilson', 'UNIQUAC',
                      'PCSAFT', 'UNIFAC', 'DortmundUNIFAC', 'COSMOSAC'):
            spec = get_model_spec(name)
            assert spec is not None
            assert spec.model_name == name

    def test_unknown_model(self):
        assert get_model_spec('UNKNOWN') is None


class TestDescribeModelParams:
    def test_describe_pr(self):
        text = describe_model_params('PR')
        assert 'Peng-Robinson' in text
        assert 'Tc' in text
        assert 'Critical temperature' in text

    def test_describe_nrtl(self):
        text = describe_model_params('NRTL')
        assert 'Non-Random Two-Liquid' in text
        assert 'alpha' in text

    def test_describe_cosmosac(self):
        text = describe_model_params('COSMOSAC')
        assert 'COSMO-SAC' in text

    def test_describe_unknown(self):
        text = describe_model_params('UNKNOWN')
        assert 'Unknown model' in text
        assert 'Available:' in text


class TestFormatParamsHelp:
    def test_lists_all_models(self):
        text = format_params_help()
        for name in ('PR', 'NRTL', 'COSMOSAC', 'UNIQUAC'):
            assert name in text

    def test_single_model(self):
        text = format_params_help('NRTL')
        assert 'NRTL' in text
        assert 'alpha' in text


class TestValidateParams:
    def test_pr_missing_all(self):
        result = validate_params('PR', {})
        assert not result.valid
        assert 'Tc' in result.missing_required
        assert 'Pc' in result.missing_required
        assert 'omega' in result.missing_required

    def test_pr_complete(self):
        result = validate_params('PR', {
            'Tc': [514.0], 'Pc': [6.14e6], 'omega': [0.644]
        })
        assert result.valid
        assert len(result.missing_required) == 0

    def test_cosmosac_no_required(self):
        result = validate_params('COSMOSAC', {})
        assert result.valid
        assert len(result.missing_required) == 0

    def test_nrtl_no_required(self):
        result = validate_params('NRTL', {})
        assert result.valid  # all params are optional

    def test_unknown_model(self):
        result = validate_params('UNKNOWN', {})
        assert result.valid  # unknown model → no validation

    def test_validation_result_str_valid(self):
        result = validate_params('COSMOSAC', {})
        assert 'All required parameters satisfied' in str(result)

    def test_validation_result_str_invalid(self):
        result = validate_params('PR', {})
        s = str(result)
        assert 'Missing required parameters' in s
        assert 'Tc' in s


class TestAutoFill:
    def test_auto_fill_from_chemicals(self):
        chemicals = tmo.Chemicals(['water', 'ethanol'], cache=True)
        chemicals.compile()
        spec = get_model_spec('PR')
        filled = auto_fill_from_chemicals(spec, chemicals, {})
        assert 'Tc' in filled
        assert 'Pc' in filled
        assert 'omega' in filled
        assert len(filled['Tc']) == 2

    def test_auto_fill_doesnt_override(self):
        chemicals = tmo.Chemicals(['water', 'ethanol'], cache=True)
        chemicals.compile()
        spec = get_model_spec('PR')
        filled = auto_fill_from_chemicals(spec, chemicals, {'Tc': [100, 200]})
        assert 'Tc' not in filled  # user-provided, not overridden
        assert 'Pc' in filled


class TestThermoDescribeParams:
    def test_describe_params_static(self):
        text = tmo.Thermo.describe_params('PR')
        assert 'Peng-Robinson' in text

    def test_describe_params_cosmosac(self):
        text = tmo.Thermo.describe_params('COSMOSAC')
        assert 'COSMO-SAC' in text


class TestClapeyronBackendDescribeParams:
    def test_describe_params(self):
        from thermosteam.equilibrium.clapeyron_backend import ClapeyronBackend
        # Should not raise
        ClapeyronBackend.describe_params('NRTL')
