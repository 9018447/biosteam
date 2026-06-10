# -*- coding: utf-8 -*-
"""
User-friendly parameter interface for thermodynamic models.

Provides parameter specification, validation, auto-fill from databases,
and interactive prompts for missing parameters.
"""
from dataclasses import dataclass, field
from typing import Any, Optional
from warnings import warn

__all__ = (
    'ParamSpec', 'ModelParamSpec', 'validate_params', 'prompt_missing_params',
    'describe_model_params', 'auto_fill_from_chemicals',
)


@dataclass
class ParamSpec:
    """Specification for a single model parameter."""
    name: str
    description: str
    param_type: type = float
    required: bool = True
    default: Any = None
    unit: str = ''
    source: str = ''  # Where to get it (e.g., 'chemical.Tc', 'IPDB')
    example: str = ''


@dataclass
class ModelParamSpec:
    """Full parameter specification for a thermodynamic model."""
    model_name: str
    description: str
    params: list[ParamSpec] = field(default_factory=list)

    @property
    def required_params(self):
        return [p for p in self.params if p.required]

    @property
    def optional_params(self):
        return [p for p in self.params if not p.required]


# --- Model parameter specifications ---

_MODEL_SPECS = {}

def _register(spec: ModelParamSpec, aliases=()):
    _MODEL_SPECS[spec.model_name] = spec
    for alias in aliases:
        _MODEL_SPECS[alias] = spec
    return spec

_register(ModelParamSpec(
    model_name='COSMOSAC',
    description='COSMO-SAC: Conductor-like Screening Model (sigma-profile based)',
    params=[
        ParamSpec('sigma_profiles', 'COSMO sigma profiles (51-point vectors)',
                  param_type=list, required=False,
                  source='cosmosac_database.json (user-editable)',
                  example='see add_cosmo_profile() or input_cosmo_profile()'),
    ],
), aliases=('COSMOSAC10', 'COSMO-SAC'))

_register(ModelParamSpec(
    model_name='PR',
    description='Peng-Robinson cubic equation of state',
    params=[
        ParamSpec('Tc', 'Critical temperature', unit='K',
                  source='chemical.Tc', example='514.0 (ethanol)'),
        ParamSpec('Pc', 'Critical pressure', unit='Pa',
                  source='chemical.Pc', example='6.14e6 (ethanol)'),
        ParamSpec('omega', 'Acentric factor', unit='',
                  source='chemical.omega', example='0.644 (ethanol)'),
        ParamSpec('kijs', 'Binary interaction parameters (N×N matrix)',
                  param_type=list, required=False, default=None,
                  source='IPDB or literature',
                  example='[[0, 0.01], [0.01, 0]]'),
    ],
))

_register(ModelParamSpec(
    model_name='SRK',
    description='Soave-Redlich-Kwong cubic equation of state',
    params=[
        ParamSpec('Tc', 'Critical temperature', unit='K',
                  source='chemical.Tc'),
        ParamSpec('Pc', 'Critical pressure', unit='Pa',
                  source='chemical.Pc'),
        ParamSpec('omega', 'Acentric factor', unit='',
                  source='chemical.omega'),
        ParamSpec('kijs', 'Binary interaction parameters',
                  param_type=list, required=False, default=None,
                  source='IPDB or literature'),
    ],
))

_register(ModelParamSpec(
    model_name='NRTL',
    description='Non-Random Two-Liquid activity coefficient model',
    params=[
        ParamSpec('alpha', 'Non-randomness parameter (N×N matrix)',
                  param_type=list, required=False, default=0.3,
                  source='literature or regression',
                  example='[[0, 0.3], [0.3, 0]]'),
        ParamSpec('tau', 'Binary interaction parameters (N×N, temperature-dependent)',
                  param_type=list, required=False,
                  source='literature or regression',
                  example='[[0, -0.5], [0.8, 0]]'),
    ],
))

_register(ModelParamSpec(
    model_name='Wilson',
    description='Wilson activity coefficient model',
    params=[
        ParamSpec('lambda_ij', 'Wilson binary interaction parameters (N×N)',
                  param_type=list,
                  source='literature or VLE regression',
                  example='[[0, 0.5], [1.2, 0]]'),
    ],
))

_register(ModelParamSpec(
    model_name='UNIQUAC',
    description='UNIQUAC (Universal Quasi-Chemical) activity coefficient model',
    params=[
        ParamSpec('r', 'Volume parameter per molecule (N-vector)',
                  param_type=list, source='chemical databases',
                  example='[2.11, 0.92] (ethanol, water)'),
        ParamSpec('q', 'Surface area parameter per molecule (N-vector)',
                  param_type=list, source='chemical databases',
                  example='[1.97, 1.40] (ethanol, water)'),
        ParamSpec('tau', 'Binary interaction parameters (N×N)',
                  param_type=list, required=False,
                  source='literature or VLE regression'),
    ],
))

_register(ModelParamSpec(
    model_name='PCSAFT',
    description='Perturbed-Chain SAFT equation of state',
    params=[
        ParamSpec('m', 'Number of segments per molecule',
                  param_type=list, source='chemical databases'),
        ParamSpec('sigma', 'Segment diameter', unit='Angstrom',
                  param_type=list, source='chemical databases'),
        ParamSpec('epsilon_k', 'Segment energy parameter', unit='K',
                  param_type=list, source='chemical databases'),
        ParamSpec('kappa_ab', 'Association parameter',
                  param_type=list, required=False, default=None),
        ParamSpec('epsilon_ab', 'Association energy parameter',
                  param_type=list, required=False, default=None),
    ],
))

_register(ModelParamSpec(
    model_name='UNIFAC',
    description='UNIFAC group contribution method',
    params=[
        ParamSpec('groups', 'UNIFAC functional groups per molecule',
                  param_type=dict, source='chemical.UNIFAC attribute',
                  example='{CH3: 1, CH2: 1, OH: 1}'),
    ],
))

_register(ModelParamSpec(
    model_name='DortmundUNIFAC',
    description='Dortmund-modified UNIFAC group contribution method',
    params=[
        ParamSpec('groups', 'Dortmund functional groups per molecule',
                  param_type=dict, source='chemical.Dortmund attribute',
                  example='{CH3: 1, CH2: 1, OH: 1}'),
    ],
))


def get_model_spec(model_name: str) -> Optional[ModelParamSpec]:
    """Get parameter specification for a model."""
    return _MODEL_SPECS.get(model_name)


def describe_model_params(model_name: str) -> str:
    """Return a human-readable description of model parameters.

    Parameters
    ----------
    model_name : str
        Name of the thermodynamic model (e.g., 'NRTL', 'PR', 'COSMOSAC').

    Returns
    -------
    str
        Formatted description of required and optional parameters.
    """
    spec = _MODEL_SPECS.get(model_name)
    if spec is None:
        available = ', '.join(sorted(_MODEL_SPECS.keys()))
        return f"Unknown model '{model_name}'. Available: {available}"

    lines = [
        f"Model: {spec.model_name}",
        f"Description: {spec.description}",
        "",
        "Required parameters:",
    ]
    if spec.required_params:
        for p in spec.required_params:
            unit = f" [{p.unit}]" if p.unit else ""
            src = f" (source: {p.source})" if p.source else ""
            lines.append(f"  - {p.name}{unit}: {p.description}{src}")
            if p.example:
                lines.append(f"    example: {p.example}")
    else:
        lines.append("  (none — all parameters have defaults or are auto-estimated)")

    lines.append("")
    lines.append("Optional parameters:")
    if spec.optional_params:
        for p in spec.optional_params:
            unit = f" [{p.unit}]" if p.unit else ""
            default = f" (default: {p.default})" if p.default is not None else ""
            src = f" (source: {p.source})" if p.source else ""
            lines.append(f"  - {p.name}{unit}: {p.description}{default}{src}")
            if p.example:
                lines.append(f"    example: {p.example}")
    else:
        lines.append("  (none)")

    return '\n'.join(lines)


@dataclass
class ValidationResult:
    """Result of parameter validation."""
    model_name: str
    valid: bool
    missing_required: list[str]
    missing_optional: list[str]
    provided: dict
    auto_filled: dict
    warnings: list[str]

    def __str__(self):
        if self.valid:
            msg = f"[{self.model_name}] All required parameters satisfied."
            if self.auto_filled:
                msg += f"\nAuto-filled: {', '.join(self.auto_filled.keys())}"
            if self.missing_optional:
                msg += f"\nOptional (not provided): {', '.join(self.missing_optional)}"
            if self.warnings:
                msg += '\n' + '\n'.join(f"  Warning: {w}" for w in self.warnings)
            return msg

        lines = [
            f"[{self.model_name}] Missing required parameters:",
        ]
        spec = _MODEL_SPECS.get(self.model_name)
        if spec:
            for name in self.missing_required:
                p = next((x for x in spec.params if x.name == name), None)
                if p:
                    unit = f" [{p.unit}]" if p.unit else ""
                    lines.append(f"  ✗ {name}{unit}: {p.description}")
                    if p.source:
                        lines.append(f"    → source: {p.source}")
                    if p.example:
                        lines.append(f"    → example: {p.example}")
        else:
            for name in self.missing_required:
                lines.append(f"  ✗ {name}")

        if self.auto_filled:
            lines.append(f"\nAuto-filled: {', '.join(self.auto_filled.keys())}")
        if self.missing_optional:
            lines.append(f"Optional (not provided): {', '.join(self.missing_optional)}")
        if self.warnings:
            lines.extend(f"  Warning: {w}" for w in self.warnings)

        return '\n'.join(lines)


def validate_params(model_name: str, provided_params: dict,
                    chemicals=None) -> ValidationResult:
    """Validate parameters for a thermodynamic model.

    Parameters
    ----------
    model_name : str
        Name of the thermodynamic model.
    provided_params : dict
        Parameters provided by the user.
    chemicals : Chemicals, optional
        Chemical objects for auto-filling from databases.

    Returns
    -------
    ValidationResult
        Validation result with missing params and auto-filled values.
    """
    spec = _MODEL_SPECS.get(model_name)
    if spec is None:
        return ValidationResult(
            model_name=model_name, valid=True,
            missing_required=[], missing_optional=[],
            provided=provided_params, auto_filled={}, warnings=[],
        )

    missing_required = []
    missing_optional = []
    auto_filled = {}
    warnings_list = []

    # Try auto-fill from chemicals if available
    if chemicals is not None:
        auto_filled = auto_fill_from_chemicals(spec, chemicals, provided_params)

    merged = {**auto_filled, **provided_params}

    for p in spec.params:
        if p.name not in merged:
            if p.required:
                missing_required.append(p.name)
            else:
                missing_optional.append(p.name)

    valid = len(missing_required) == 0
    return ValidationResult(
        model_name=model_name, valid=valid,
        missing_required=missing_required, missing_optional=missing_optional,
        provided=provided_params, auto_filled=auto_filled,
        warnings=warnings_list,
    )


def auto_fill_from_chemicals(spec: ModelParamSpec, chemicals,
                              provided_params: dict) -> dict:
    """Auto-fill parameters from chemical databases.

    Parameters
    ----------
    spec : ModelParamSpec
        Model parameter specification.
    chemicals : Chemicals
        Chemical objects.
    provided_params : dict
        Already-provided parameters (won't be overridden).

    Returns
    -------
    dict
        Auto-filled parameters.
    """
    filled = {}

    for p in spec.params:
        if p.name in provided_params:
            continue

        if p.name == 'Tc' and all(hasattr(c, 'Tc') and c.Tc for c in chemicals):
            filled['Tc'] = [c.Tc for c in chemicals]
        elif p.name == 'Pc' and all(hasattr(c, 'Pc') and c.Pc for c in chemicals):
            filled['Pc'] = [c.Pc for c in chemicals]
        elif p.name == 'omega' and all(hasattr(c, 'omega') and c.omega is not None for c in chemicals):
            filled['omega'] = [c.omega for c in chemicals]
        elif p.name == 'r' and all(hasattr(c, 'UNIQUAC_r') and c.UNIQUAC_r is not None for c in chemicals):
            filled['r'] = [c.UNIQUAC_r for c in chemicals]
        elif p.name == 'q' and all(hasattr(c, 'UNIQUAC_q') and c.UNIQUAC_q is not None for c in chemicals):
            filled['q'] = [c.UNIQUAC_q for c in chemicals]
        elif p.name == 'groups':
            group_attr = 'UNIFAC' if spec.model_name == 'UNIFAC' else 'Dortmund'
            groups = [getattr(c, group_attr, None) for c in chemicals]
            if all(g for g in groups):
                filled['groups'] = groups

    return filled


def prompt_missing_params(model_name: str, provided_params: dict,
                          chemicals=None, auto_fill=True,
                          interactive=True) -> dict:
    """Validate and prompt for missing model parameters.

    Parameters
    ----------
    model_name : str
        Name of the thermodynamic model.
    provided_params : dict
        Parameters provided by the user.
    chemicals : Chemicals, optional
        Chemical objects for auto-filling.
    auto_fill : bool
        Whether to auto-fill from databases.
    interactive : bool
        If True, prompt user for missing params via input().

    Returns
    -------
    dict
        Complete parameter set (user-provided + auto-filled + prompted).

    Raises
    ------
    ValueError
        If required parameters are missing and interactive=False.
    """
    spec = _MODEL_SPECS.get(model_name)
    if spec is None:
        return provided_params

    result = validate_params(model_name, provided_params, chemicals)

    if result.valid:
        if result.warnings:
            for w in result.warnings:
                warn(w, RuntimeWarning, stacklevel=2)
        return {**result.auto_filled, **provided_params}

    # Print validation report
    print(result)
    print()

    if not interactive:
        help_text = describe_model_params(model_name)
        raise ValueError(
            f"Missing required parameters for {model_name} model.\n"
            f"{help_text}\n\n"
            f"Provide them via: Thermo(chemicals, clapeyron_kwargs={{...}})"
        )

    # Interactive prompt
    filled = {**result.auto_filled, **provided_params}
    for name in result.missing_required:
        p = next((x for x in spec.params if x.name == name), None)
        if p is None:
            continue

        unit = f" [{p.unit}]" if p.unit else ""
        hint = f" (example: {p.example})" if p.example else ""
        source = f"\n  Source: {p.source}" if p.source else ""

        print(f"  Parameter: {name}{unit}")
        print(f"  Description: {p.description}{hint}{source}")

        import json as _json
        while True:
            val = input(f"  Enter {name}{unit}: ").strip()
            if not val:
                if not p.required:
                    print("  → Skipped (optional)")
                    break
                print(f"  → {name} is required. Please enter a value.")
                continue
            try:
                if p.param_type in (list, dict):
                    filled[name] = _json.loads(val)
                else:
                    filled[name] = p.param_type(val)
                break
            except (ValueError, _json.JSONDecodeError) as e:
                print(f"  → Invalid input: {e}. Try again.")

        print()

    return filled


def format_params_help(model_name: str = None) -> str:
    """Format help text for one or all models.

    Parameters
    ----------
    model_name : str, optional
        If None, list all available models.

    Returns
    -------
    str
        Formatted help text.
    """
    if model_name:
        return describe_model_params(model_name)

    lines = ["Available thermodynamic models:", ""]
    for name, spec in sorted(_MODEL_SPECS.items()):
        required = len(spec.required_params)
        optional = len(spec.optional_params)
        lines.append(f"  {name:20s} — {spec.description}")
        lines.append(f"                       ({required} required, {optional} optional params)")
    lines.append("")
    lines.append("Use describe_model_params('MODEL_NAME') for details.")
    return '\n'.join(lines)
