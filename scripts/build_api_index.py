#!/usr/bin/env python3
"""Build a static API index for BioSTEAM skills.

Usage:
    python scripts/build_api_index.py

Output:
    .agents/skills/biosteam-api-lookup/api_index_v{version}.json
"""
import sys
import json
import inspect
import os
from pathlib import Path

# Add local source to path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "thermosteam"))

# Try to import thermosteam
try:
    import thermosteam as tmo
    TMO_VERSION = getattr(tmo, '__version__', 'unknown')
except Exception as e:
    print(f"Warning: could not import thermosteam: {e}")
    tmo = None
    TMO_VERSION = 'unknown'

# Try to import biosteam
try:
    import biosteam as bst
    BST_VERSION = getattr(bst, '__version__', 'unknown')
except Exception as e:
    print(f"Warning: could not import biosteam: {e}")
    bst = None
    BST_VERSION = 'unknown'


THMOSTEAM_CLASSES = [
    'Stream', 'MultiStream', 'Chemical', 'Chemicals',
    'Thermo', 'ThermalCondition',
]

BIOSTEAM_CLASSES = ['Unit', 'System', 'TEA', 'Flowsheet']

BIOSTEAM_UNITS = [
    'Mixer', 'MixTank', 'Flash', 'Distillation',
    'Pump', 'HXutility', 'HXprocess',
    'StorageTank', 'Splitter', 'Separator',
]


def get_signature(obj):
    """Extract parameter info from __init__ or _init."""
    init = getattr(obj, '_init', getattr(obj, '__init__', None))
    if init is None:
        return []
    try:
        sig = inspect.signature(init)
    except (ValueError, TypeError):
        return []
    params = []
    for name, param in sig.parameters.items():
        if name == 'self':
            continue
        params.append({
            'name': name,
            'default': None if param.default is inspect.Parameter.empty else repr(param.default),
            'annotation': None if param.annotation is inspect.Parameter.empty else str(param.annotation),
            'kind': str(param.kind),
        })
    return params


def get_docstring(obj, max_lines=3):
    """Extract first paragraph of docstring."""
    doc = inspect.getdoc(obj)
    if not doc:
        return ""
    lines = doc.strip().split('\n')
    para = []
    for line in lines:
        if line.strip() == '':
            break
        para.append(line.strip())
        if len(para) >= max_lines:
            break
    return ' '.join(para)


def index_class(obj, module_name=''):
    """Index a single class."""
    entry = {
        'module': getattr(obj, '__module__', module_name),
        'doc': get_docstring(obj),
        'signature': get_signature(obj),
    }
    if hasattr(obj, '_N_ins'):
        entry['N_ins'] = obj._N_ins
    if hasattr(obj, '_N_outs'):
        entry['N_outs'] = obj._N_outs
    return entry


def index_module(module, names):
    """Index selected names from a module."""
    result = {}
    for name in names:
        obj = getattr(module, name, None)
        if obj is None:
            continue
        result[name] = index_class(obj, module.__name__)
    return result


def index_units_from_module(module, unit_names):
    """Index unit operations from a module."""
    result = {}
    for name in unit_names:
        obj = getattr(module, name, None)
        if obj is None:
            continue
        result[name] = index_class(obj, getattr(module, '__name__', 'biosteam.units'))
    return result


def build_static_biosteam_index():
    """Build biosteam index from static knowledge when import fails."""
    return {
        'classes': {
            'Unit': {
                'module': 'biosteam',
                'doc': 'Base class for unit operations.',
                'signature': [
                    {'name': 'ID', 'default': None, 'annotation': 'str', 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'ins', 'default': None, 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'outs', 'default': None, 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                ],
            },
            'System': {
                'module': 'biosteam',
                'doc': 'A system is a flowsheet of connected units.',
                'signature': [
                    {'name': 'ID', 'default': None, 'annotation': 'str', 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'path', 'default': None, 'annotation': 'tuple', 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'recycle', 'default': None, 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                ],
            },
            'TEA': {
                'module': 'biosteam',
                'doc': 'Techno-economic analysis.',
                'signature': [
                    {'name': 'system', 'default': None, 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'IRR', 'default': '0.1', 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'duration', 'default': '10', 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'depreciation', 'default': 'MACRS', 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'income_tax', 'default': '0.21', 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                ],
            },
            'Flowsheet': {
                'module': 'biosteam',
                'doc': 'Named collection of units and streams.',
                'signature': [
                    {'name': 'ID', 'default': None, 'annotation': 'str', 'kind': 'POSITIONAL_OR_KEYWORD'},
                ],
            },
        },
        'units': {
            'Mixer': {
                'module': 'biosteam.units',
                'doc': 'Mix multiple inlet streams into one outlet stream.',
                'signature': [
                    {'name': 'ID', 'default': None, 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'ins', 'default': None, 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'outs', 'default': None, 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                ],
                'N_ins': '2+',
                'N_outs': 1,
            },
            'Flash': {
                'module': 'biosteam.units',
                'doc': 'Vapor-liquid equilibrium flash separation.',
                'signature': [
                    {'name': 'ID', 'default': None, 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'ins', 'default': None, 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'outs', 'default': None, 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'P', 'default': '101325', 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'T', 'default': None, 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'V', 'default': None, 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'Q', 'default': None, 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                ],
                'N_ins': 1,
                'N_outs': 2,
            },
            'Distillation': {
                'module': 'biosteam.units',
                'doc': 'Binary distillation column with shortcut method.',
                'signature': [
                    {'name': 'ID', 'default': None, 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'ins', 'default': None, 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'outs', 'default': None, 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'LHK', 'default': None, 'annotation': 'tuple', 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'P', 'default': '101325', 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'Rmin', 'default': '2.0', 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'y_top', 'default': '0.95', 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'x_bot', 'default': '0.01', 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                ],
                'N_ins': 1,
                'N_outs': 2,
            },
            'Pump': {
                'module': 'biosteam.units',
                'doc': 'Increase pressure of a liquid stream.',
                'signature': [
                    {'name': 'ID', 'default': None, 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'ins', 'default': None, 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'outs', 'default': None, 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'P', 'default': None, 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'pump_type', 'default': "'Default'", 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                ],
                'N_ins': 1,
                'N_outs': 1,
            },
            'HXutility': {
                'module': 'biosteam.units',
                'doc': 'Heat exchanger using a utility agent.',
                'signature': [
                    {'name': 'ID', 'default': None, 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'ins', 'default': None, 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'outs', 'default': None, 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'T', 'default': None, 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'V', 'default': None, 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'U', 'default': None, 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'H', 'default': None, 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                ],
                'N_ins': 1,
                'N_outs': 1,
            },
            'StorageTank': {
                'module': 'biosteam.units',
                'doc': 'Storage vessel with residence time.',
                'signature': [
                    {'name': 'ID', 'default': None, 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'ins', 'default': None, 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'outs', 'default': None, 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'tau', 'default': '0.5', 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'vessel_type', 'default': "'Vertical'", 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                ],
                'N_ins': 1,
                'N_outs': 1,
            },
            'Splitter': {
                'module': 'biosteam.units',
                'doc': 'Split a stream into multiple outlets.',
                'signature': [
                    {'name': 'ID', 'default': None, 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'ins', 'default': None, 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'outs', 'default': None, 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                    {'name': 'split', 'default': '0.5', 'annotation': None, 'kind': 'POSITIONAL_OR_KEYWORD'},
                ],
                'N_ins': 1,
                'N_outs': '2+',
            },
        },
    }


def main():
    # Build thermosteam index (runtime extraction)
    thermosteam_index = {'classes': {}, 'functions': {}, 'settings': {}}
    if tmo is not None:
        thermosteam_index['classes'] = index_module(tmo, THMOSTEAM_CLASSES)
        # Index settings.set_thermo
        if hasattr(tmo, 'settings') and hasattr(tmo.settings, 'set_thermo'):
            thermosteam_index['settings']['set_thermo'] = {
                'doc': get_docstring(tmo.settings.set_thermo),
                'signature': get_signature(tmo.settings.set_thermo),
            }
        # Index equilibrium subpackage
        eq_names = []
        if hasattr(tmo, 'equilibrium'):
            for name in dir(tmo.equilibrium):
                if not name.startswith('_') and name[0].isupper():
                    eq_names.append(name)
            # Limit to key equilibrium classes
            key_eq = [n for n in eq_names if any(k in n for k in [
                'BubblePoint', 'DewPoint', 'VLE', 'LLE', 'Flash',
                'ActivityCoefficients', 'FugacityCoefficients',
                'Clapeyron', 'Equilibrium',
            ])]
            thermosteam_index['equilibrium'] = index_module(
                tmo.equilibrium, key_eq[:20]
            )
        print(f"Indexed {len(thermosteam_index['classes'])} thermosteam classes")
    else:
        print("thermosteam not available; using empty thermosteam index")

    # Build biosteam index
    if bst is not None:
        biosteam_index = {
            'classes': index_module(bst, BIOSTEAM_CLASSES),
            'units': index_units_from_module(bst.units, BIOSTEAM_UNITS),
        }
        print(f"Indexed {len(biosteam_index['classes'])} biosteam classes, "
              f"{len(biosteam_index['units'])} units")
    else:
        biosteam_index = build_static_biosteam_index()
        print("biosteam not available; using static fallback index")

    index = {
        'metadata': {
            'biosteam_version': BST_VERSION,
            'thermosteam_version': TMO_VERSION,
            'generated': str(__import__('datetime').datetime.now()),
        },
        'thermosteam': thermosteam_index,
        'biosteam': biosteam_index,
    }

    out_dir = ROOT / '.agents' / 'skills' / 'biosteam-api-lookup'
    out_dir.mkdir(parents=True, exist_ok=True)

    # Write versioned file
    version_str = TMO_VERSION.replace('.', '_')
    out_file = out_dir / f'api_index_v{version_str}.json'
    with open(out_file, 'w') as f:
        json.dump(index, f, indent=2, default=str)
    print(f"Wrote API index: {out_file}")

    # Write unversioned symlink/copy for convenience
    unversioned = out_dir / 'api_index.json'
    with open(unversioned, 'w') as f:
        json.dump(index, f, indent=2, default=str)
    print(f"Wrote unversioned copy: {unversioned}")

    # Stats
    n_ts_classes = len(thermosteam_index.get('classes', {}))
    n_bs_classes = len(biosteam_index.get('classes', {}))
    n_units = len(biosteam_index.get('units', {}))
    print(f"  thermosteam classes: {n_ts_classes}")
    print(f"  biosteam classes: {n_bs_classes}")
    print(f"  unit operations: {n_units}")


if __name__ == '__main__':
    main()
