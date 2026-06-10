# Phase 3: Core Skills — API Navigation & Flow Construction — Execution Plan

**Phase:** 3
**Goal:** Users can discover BioSTEAM APIs and scaffold process simulations through natural language
**Requirements:** SKILL-01, SKILL-02
**Success Criteria:**
1. A user typing "how do I set up a distillation column in BioSTEAM?" receives the correct class name, key parameters, and a minimal working code snippet
2. A user describing a process in plain English (e.g., "fermentation followed by distillation to recover ethanol") receives a runnable BioSTEAM flowsheet skeleton with the right unit operations connected in the right order
3. Each skill response includes version-aware API references that match the currently installed BioSTEAM version

---

## Decisions Snapshot

| ID | Decision | Location |
|----|----------|----------|
| D-01 | Structured SKILL.md format (YAML frontmatter + `<objective>`/`<process>` sections) | `.agents/skills/biosteam-*/SKILL.md` |
| D-02 | Skill location: `.agents/skills/biosteam-*/` | `.agents/skills/biosteam-api-lookup/`, `.agents/skills/biosteam-flow-construct/` |
| D-03 | Two separate skills: `api-lookup` (SKILL-01) and `flow-construct` (SKILL-02) | Separate SKILL.md files |
| D-04 | Subdirectory naming: `biosteam-api-lookup/` and `biosteam-flow-construct/` | `.agents/skills/` |
| D-05 | Coverage: Core simulation API — thermosteam (Stream, Chemical, Chemicals, Thermo, settings, equilibrium) + biosteam (Mixer, Flash, Distillation, Pump, HXutility, System, TEA) | `api_index.json` |
| D-06 | Data source: Hybrid — static JSON index (`api_index.json`) + runtime `inspect` validation | `scripts/build_api_index.py` + skill runtime |
| D-07 | Index generation: One-time Python script (`scripts/build_api_index.py`) using `inspect` + `ast` | `scripts/` |
| D-08 | Lookup: Fuzzy keyword matching (no semantic search) | Skill `<process>` section |
| D-09 | Response: Code snippet + parameters table | Skill output format |
| D-10 | Templates: 5-7 hardcoded JSON flow patterns | `.agents/skills/biosteam-flow-construct/templates/` |
| D-11 | Template selection: Keyword matching against template tags | Skill `<process>` section |
| D-12 | Code generation: Jinja2-style string templates with `{{placeholder}}` variables | Template JSON files |
| D-13 | Output quality: Runnable standalone `.py` script with imports, chemicals, units, System | Skill output format |
| D-14 | Version detection: Runtime check of `biosteam.__version__` and `thermosteam.__version__` | Skill `<process>` section |
| D-15 | Mismatch handling: Warn but don't block; manual index regeneration | Skill `<process>` section |
| D-16 | Index versioning: `api_index_vX.Y.json` naming | `scripts/build_api_index.py` |
| D-17 | Out of scope: GUI/visual designer, real-time execution, parametric sweeps, detailed cost estimation | — |
| D-18 | No semantic search / embeddings | — |
| D-19 | No external API calls | — |

---

## Task Overview

| Task | Description | Estimated Effort | Dependencies |
|------|-------------|------------------|--------------|
| T-1 | Create API index extraction script (`scripts/build_api_index.py`) | Medium | None |
| T-2 | Build `api_index.json` — run extraction script, verify coverage | Small | T-1 |
| T-3 | Create `biosteam-api-lookup` skill (`SKILL.md`) | Medium | T-2 |
| T-4 | Create flow template JSON files (5-7 templates) | Medium | None |
| T-5 | Create `biosteam-flow-construct` skill (`SKILL.md`) | Medium | T-4 |
| T-6 | Add version awareness to both skills | Small | T-3, T-5 |
| T-7 | Test both skills — verify API lookup returns correct classes, verify flow construction produces runnable code | Medium | T-3, T-5, T-6 |
| T-8 | Update project documentation — add skills to README/CLAUDE.md, document how to regenerate API index | Small | T-7 |

---

## Task T-1: Create API Index Extraction Script

**File:** `scripts/build_api_index.py` (new)

### Steps

1. Create `scripts/` directory if it does not exist
2. Write `build_api_index.py` that:
   - Imports `biosteam` and `thermosteam` (with `sys.path` manipulation for local source)
   - Uses `inspect` to enumerate public classes and functions from:
     - `thermosteam`: `Stream`, `MultiStream`, `Chemical`, `Chemicals`, `Thermo`, `settings`, `ThermalCondition`, `equilibrium` subpackage
     - `biosteam`: `Unit`, `System`, `TEA`, `Flowsheet`, `settings`, `Stream` (re-export), plus unit operations from `biosteam.units`
   - For each class, extracts:
     - `__init__` or `_init` signature (parameter names, defaults, type hints if available)
     - First paragraph of docstring (brief description)
     - Module path for import
   - For each function, extracts signature and docstring
   - For each unit operation class (e.g., `Distillation`, `Flash`, `Mixer`, `Pump`, `HXutility`), extracts:
     - Key parameters (those with non-None defaults or commonly set by users)
     - `_N_ins` / `_N_outs` (inlet/outlet counts)
     - Line number in source file for reference
   - Writes output as JSON with versioned filename: `api_index_v{biosteam_version}.json`

### Implementation Details

```python
#!/usr/bin/env python3
"""Build a static API index for BioSTEAM skills.

Usage:
    python scripts/build_api_index.py

Output:
    .agents/skills/biosteam-api-lookup/api_index_v2.53.10.json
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

import biosteam as bst
import thermosteam as tmo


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
    # Take lines up to first blank line or max_lines
    para = []
    for line in lines:
        if line.strip() == '':
            break
        para.append(line.strip())
        if len(para) >= max_lines:
            break
    return ' '.join(para)


def index_module(module, names):
    """Index selected names from a module."""
    result = {}
    for name in names:
        obj = getattr(module, name, None)
        if obj is None:
            continue
        entry = {
            'module': getattr(obj, '__module__', module.__name__),
            'doc': get_docstring(obj),
            'signature': get_signature(obj),
        }
        # Add unit-specific metadata
        if hasattr(obj, '_N_ins'):
            entry['N_ins'] = obj._N_ins
        if hasattr(obj, '_N_outs'):
            entry['N_outs'] = obj._N_outs
        result[name] = entry
    return result


def index_units():
    """Index key unit operations from biosteam.units."""
    unit_names = [
        'Mixer', 'MixTank', 'Flash', 'Distillation',
        'Pump', 'HXutility', 'HXprocess',
        'StorageTank', 'Splitter', 'Separator',
        'Fermentation', ' enzymatic hydrolysis'  # if available
    ]
    result = {}
    for name in unit_names:
        obj = getattr(bst.units, name, None)
        if obj is None:
            continue
        entry = {
            'module': getattr(obj, '__module__', 'biosteam.units'),
            'doc': get_docstring(obj),
            'signature': get_signature(obj),
        }
        if hasattr(obj, '_N_ins'):
            entry['N_ins'] = obj._N_ins
        if hasattr(obj, '_N_outs'):
            entry['N_outs'] = obj._N_outs
        result[name] = entry
    return result


def main():
    bst_version = getattr(bst, '__version__', 'unknown')
    tmo_version = getattr(tmo, '__version__', 'unknown')

    index = {
        'metadata': {
            'biosteam_version': bst_version,
            'thermosteam_version': tmo_version,
            'generated': str(__import__('datetime').datetime.now()),
        },
        'thermosteam': {
            'classes': index_module(tmo, [
                'Stream', 'MultiStream', 'Chemical', 'Chemicals',
                'Thermo', 'ThermalCondition',
            ]),
            'functions': {},
            'settings': {
                'set_thermo': {
                    'doc': 'Set the default thermodynamic property package.',
                    'signature': [],  # populated by inspect
                }
            },
        },
        'biosteam': {
            'classes': index_module(bst, [
                'Unit', 'System', 'TEA', 'Flowsheet',
            ]),
            'units': index_units(),
        },
    }

    # Also index equilibrium subpackage
    eq_names = []
    if hasattr(tmo, 'equilibrium'):
        for name in dir(tmo.equilibrium):
            if not name.startswith('_'):
                eq_names.append(name)
    index['thermosteam']['equilibrium'] = index_module(
        tmo.equilibrium, eq_names
    ) if eq_names else {}

    out_dir = ROOT / '.agents' / 'skills' / 'biosteam-api-lookup'
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f'api_index_v{bst_version}.json'

    with open(out_file, 'w') as f:
        json.dump(index, f, indent=2, default=str)

    print(f"Wrote API index: {out_file}")
    print(f"  biosteam: {bst_version}")
    print(f"  thermosteam: {tmo_version}")
    print(f"  Classes indexed: {len(index['thermosteam']['classes']) + len(index['biosteam']['classes'])}")
    print(f"  Units indexed: {len(index['biosteam']['units'])}")


if __name__ == '__main__':
    main()
```

### Verification
- Script runs without errors: `python scripts/build_api_index.py`
- Output JSON file is created in `.agents/skills/biosteam-api-lookup/`
- JSON contains entries for: `Stream`, `Chemical`, `Chemicals`, `Thermo`, `Distillation`, `Flash`, `Mixer`, `Pump`, `HXutility`, `System`, `TEA`
- Each entry has `signature` (list of params), `doc` (brief description), `module` (import path)
- `metadata` block contains both version strings

---

## Task T-2: Build `api_index.json`

**File:** `.agents/skills/biosteam-api-lookup/api_index_v2.53.10.json`

### Steps

1. Run `python scripts/build_api_index.py`
2. Verify the output file exists and is valid JSON
3. Do a spot-check on 3-4 key entries:
   - `Distillation` should have `LHK`, `P`, `Rmin`, `y_top`, `x_bot` in signature
   - `Stream` should have `ID`, `T`, `P`, `phase`, `**chemical_flows` in signature
   - `System` should have `ID`, `path`, `recycle` in signature
   - `TEA` should have `system`, `IRR`, `duration`, `depreciation` in signature
4. Create a symlink or copy named `api_index.json` (unversioned) for skill convenience

### Verification
- `python -c "import json; d=json.load(open('.agents/skills/biosteam-api-lookup/api_index_v2.53.10.json')); print('Entries:', len(d['biosteam']['units']))"` returns > 5
- `Distillation` entry has `N_ins` and `N_outs` metadata
- No empty `signature` lists for the core classes listed above

---

## Task T-3: Create `biosteam-api-lookup` Skill

**File:** `.agents/skills/biosteam-api-lookup/SKILL.md`

### Steps

1. Create directory `.agents/skills/biosteam-api-lookup/`
2. Write `SKILL.md` following the structured format from `mcp2cli/SKILL.md`:
   - YAML frontmatter with `name`, `description`, `argument-hint`, `allowed-tools`
   - `<objective>` section: what the skill does
   - `<execution_context>` section: available tools and files
   - `<context>` section: embedded API index (or reference to JSON file)
   - `<process>` section: step-by-step lookup workflow
3. The skill must:
   - Accept a user query about BioSTEAM API usage
   - Match keywords against the API index (fuzzy matching logic in the prompt)
   - Return: class name, import path, brief description, key parameters table, minimal code snippet
   - Include version awareness: check `biosteam.__version__` at runtime, warn if index version differs
4. Embed a condensed API reference directly in the `<context>` section (top 15-20 most-used classes) so the skill works even if the JSON file is not present
5. Reference the full JSON file for less-common lookups

### Skill Frontmatter

```yaml
---
name: biosteam-api-lookup
description: |
  Look up BioSTEAM and thermosteam APIs — classes, methods, parameters, and usage patterns.
  Use this skill when the user asks about BioSTEAM classes (Stream, Chemical, Distillation,
  Flash, Mixer, Pump, System, TEA), thermosteam settings, or how to use any BioSTEAM API.
  Triggers: "how do I", "what is", "BioSTEAM API", "distillation column", "flash unit",
  "stream properties", "thermosteam", "unit operation", "TEA", "System".
argument-hint: "[query about BioSTEAM API usage]"
allowed-tools: Bash(bash *), Read(read *), Python(python *)
---
```

### Skill `<context>` Section (Condensed API Reference)

Embed the following condensed reference for the 15 most common API entries:

```
## Core API Reference (Condensed)

### thermosteam — Streams & Thermodynamics

| Class | Import | Key Parameters | Description |
|-------|--------|----------------|-------------|
| Stream | `thermosteam.Stream` | `ID, T=298.15, P=101325, phase='l', **flows` | Material stream with flow rates, T, P |
| MultiStream | `thermosteam.MultiStream` | `ID, phases=('l','g'), T, P, **phase_flows` | Multi-phase stream |
| Chemical | `thermosteam.Chemical` | `ID, **data` | Single chemical component |
| Chemicals | `thermosteam.Chemicals` | `[IDs], **data` | Collection of chemicals; call `.compile()` before use |
| Thermo | `thermosteam.Thermo` | `chemicals, **kwargs` | Thermodynamic property package |
| settings.set_thermo | `thermosteam.settings.set_thermo` | `thermo or [chemical IDs]` | Set default thermo for new streams |

### biosteam — Unit Operations

| Class | Import | Key Parameters | N_ins | N_outs | Description |
|-------|--------|----------------|-------|--------|-------------|
| Mixer | `biosteam.Mixer` | `ID, ins, outs` | 2+ | 1 | Mix multiple streams |
| Flash | `biosteam.Flash` | `ID, ins, outs, P, T, V, Q` | 1 | 2 | VLE flash (vapor + liquid) |
| Distillation | `biosteam.Distillation` | `ID, ins, outs, LHK, P, Rmin, y_top, x_bot` | 1 | 2 | Binary distillation column |
| Pump | `biosteam.Pump` | `ID, ins, outs, P, pump_type` | 1 | 1 | Pressure increase |
| HXutility | `biosteam.HXutility` | `ID, ins, outs, T, V, U, H` | 1 | 1 | Heat exchanger (utility) |
| StorageTank | `biosteam.StorageTank` | `ID, ins, outs, tau, vessel_type` | 1 | 1 | Storage vessel |
| Splitter | `biosteam.Splitter` | `ID, ins, outs, split` | 1 | 2+ | Flow split |

### biosteam — Systems & Economics

| Class | Import | Key Parameters | Description |
|-------|--------|----------------|-------------|
| System | `biosteam.System` | `ID, path, recycle=None` | Flowsheet of connected units |
| System.from_units | `biosteam.System.from_units` | `ID, units, ends` | Auto-build system from units |
| TEA | `biosteam.TEA` | `system, IRR, duration, depreciation, income_tax, ...` | Techno-economic analysis |
| Flowsheet | `biosteam.Flowsheet` | `ID` | Named collection of units/streams |
```

### Skill `<process>` Section

```
## Process

When the user asks about a BioSTEAM API:

1. **Parse the query** — identify the class or concept the user is asking about.
   - "distillation column" -> `Distillation`
   - "how do I create a stream" -> `Stream`
   - "flash separation" -> `Flash`
   - "heat exchanger" -> `HXutility` or `HXprocess`
   - "pump" -> `Pump`
   - "mixer" -> `Mixer`
   - "system" or "flowsheet" -> `System`
   - "chemicals" or "components" -> `Chemical` / `Chemicals`
   - "thermo package" -> `Thermo` / `settings.set_thermo`
   - "cost analysis" or "economics" -> `TEA`

2. **Look up the entry** in the Core API Reference above.
   - If not found in the condensed reference, read the full index:
     ```bash
     python3 -c "import json; d=json.load(open('.agents/skills/biosteam-api-lookup/api_index.json')); print(json.dumps(d, indent=2))"
     ```

3. **Check version** — include version info in the response:
   ```bash
   python3 -c "import biosteam, thermosteam; print(biosteam.__version__, thermosteam.__version__)"
   ```
   If the index version differs from the installed version, append a warning:
   > Note: This API reference was built for biosteam X.Y.Z. Your installed version is A.B.C. Some parameters may differ.

4. **Format the response** with:
   - **Class name** and import path
   - **One-line description**
   - **Parameters table** (name, type/default, description for key params)
   - **Minimal working code snippet** that creates the object
   - **Related classes** (2-3 links to commonly used together classes)

### Response Template

```markdown
## `ClassName`

**Import:** `from module import ClassName`

**Description:** One-line description from docstring.

**Key Parameters:**

| Parameter | Default | Description |
|-----------|---------|-------------|
| param1 | default | What it does |
| param2 | default | What it does |

**Minimal Example:**
```python
import biosteam as bst
# ... minimal runnable example
```

**See also:** `RelatedClass1`, `RelatedClass2`
```
```

### Verification
- Skill file parses correctly (YAML frontmatter is valid)
- Skill description is keyword-rich for triggering
- Query "how do I set up a distillation column in BioSTEAM?" produces response containing:
  - Class name: `Distillation`
  - Import: `from biosteam import Distillation` or `import biosteam as bst; bst.Distillation`
  - Key parameters: `LHK`, `P`, `Rmin`, `y_top`, `x_bot`
  - Code snippet with `ins`, `outs`, and `LHK` parameter
- Query "how do I create a stream?" produces response containing `Stream`, `T`, `P`, `**chemical_flows`

---

## Task T-4: Create Flow Template JSON Files

**Directory:** `.agents/skills/biosteam-flow-construct/templates/`

### Steps

1. Create `templates/` subdirectory
2. Create 6 template JSON files:

#### Template 1: `fermentation_distillation.json`

```json
{
  "name": "fermentation_distillation",
  "display_name": "Fermentation + Distillation",
  "tags": ["ferment", "ethanol", "distill", "biofuel", "sugar", "yeast", "recovery"],
  "description": "Sugar fermentation followed by distillation to recover ethanol",
  "chemicals": ["Water", "Ethanol", "Glucose"],
  "units": [
    {"id": "M1", "type": "Mixer", "ins": ["feed", "water"], "outs": ["broth"]},
    {"id": "F1", "type": "Flash", "ins": ["broth"], "outs": ["vent", "liquid"], "params": {"P": 101325, "T": 323.15}},
    {"id": "D1", "type": "Distillation", "ins": ["liquid"], "outs": ["ethanol", "wastewater"], "params": {"LHK": ["Ethanol", "Water"], "P": 101325, "y_top": 0.95, "x_bot": 0.01}}
  ],
  "system_id": "ferm_dist_sys",
  "template_code": "import biosteam as bst\nimport thermosteam as tmo\n\n# Set thermodynamic property package\nchemicals = tmo.Chemicals(['{{chemicals}}'])\nchemicals.compile()\ntmo.settings.set_thermo(chemicals)\n\n# Streams\nfeed = bst.Stream('feed', {{feed_composition}}, T={{feed_T}}, P={{feed_P}})\nwater = bst.Stream('water', Water={{water_flow}}, T=298.15)\n\n# Unit operations\nM1 = bst.Mixer('M1', ins=[feed, water])\nF1 = bst.Flash('F1', ins=M1-0, outs=['vent', 'liquid'], P={{flash_P}}, T={{flash_T}})\nD1 = bst.Distillation('D1', ins=F1-1, outs=['ethanol', 'wastewater'],\n                       LHK={{LHK}}, P={{dist_P}}, y_top={{y_top}}, x_bot={{x_bot}})\n\n# System\nsys = bst.System('sys', path=[M1, F1, D1])\nsys.simulate()\nsys.diagram()\n"
}
```

#### Template 2: `pretreatment_eh_fermentation.json`

```json
{
  "name": "pretreatment_eh_fermentation",
  "display_name": "Pretreatment + EH + Fermentation",
  "tags": ["pretreat", "hydrolysis", "enzymatic", "cellulosic", "lignocellulose", "bioethanol", "biomass"],
  "description": "Lignocellulosic biomass pretreatment, enzymatic hydrolysis, and fermentation",
  "chemicals": ["Water", "Ethanol", "Glucose", "Xylose", "AceticAcid", "Furfural", "HMF", "Lignin"],
  "units": [
    {"id": "P1", "type": "Pump", "ins": ["biomass_slurry"], "outs": ["pressurized"], "params": {"P": 1013250}},
    {"id": "HX1", "type": "HXutility", "ins": ["pressurized"], "outs": ["heated"], "params": {"T": 433.15}},
    {"id": "M1", "type": "MixTank", "ins": ["heated", "enzyme"], "outs": ["hydrolysate"], "params": {"tau": 0.5}},
    {"id": "F1", "type": "Flash", "ins": ["hydrolysate"], "outs": ["flash_vapor", "flash_liquid"], "params": {"P": 101325, "T": 323.15}},
    {"id": "D1", "type": "Distillation", "ins": ["flash_liquid"], "outs": ["ethanol_product", "stillage"], "params": {"LHK": ["Ethanol", "Water"], "P": 101325}}
  ],
  "system_id": "peh_ferm_sys",
  "template_code": "import biosteam as bst\nimport thermosteam as tmo\n\nchemicals = tmo.Chemicals(['{{chemicals}}'])\nchemicals.compile()\ntmo.settings.set_thermo(chemicals)\n\n# Feed streams\nbiomass = bst.Stream('biomass', {{biomass_composition}}, T=298.15, P=101325)\nenzyme = bst.Stream('enzyme', Water={{enzyme_flow}}, T=298.15)\n\n# Pretreatment\nP1 = bst.Pump('P1', ins=biomass, P={{pretreat_P}})\nHX1 = bst.HXutility('HX1', ins=P1-0, T={{pretreat_T}})\n\n# Enzymatic hydrolysis (modeled as MixTank)\nM1 = bst.MixTank('M1', ins=[HX1-0, enzyme], tau={{eh_tau}})\n\n# Flash to remove inhibitors\nF1 = bst.Flash('F1', ins=M1-0, outs=['flash_vapor', 'flash_liquid'], P=101325, T={{flash_T}})\n\n# Distillation for ethanol recovery\nD1 = bst.Distillation('D1', ins=F1-1, outs=['ethanol_product', 'stillage'],\n                       LHK=['Ethanol', 'Water'], P=101325, y_top={{y_top}}, x_bot={{x_bot}})\n\n# System\nsys = bst.System('sys', path=[P1, HX1, M1, F1, D1])\nsys.simulate()\n"
}
```

#### Template 3: `oil_extraction_transesterification.json`

```json
{
  "name": "oil_extraction_transesterification",
  "display_name": "Oil Extraction + Transesterification",
  "tags": ["biodiesel", "oil", "extraction", "transesterification", "methanol", "fatty acid", "lipid", "FAME"],
  "description": "Vegetable oil extraction followed by transesterification to produce biodiesel",
  "chemicals": ["Water", "Methanol", "Glycerol", "TriOlein", "OleicAcid", "MethylOleate"],
  "units": [
    {"id": "M1", "type": "Mixer", "ins": ["oil_feed", "methanol"], "outs": ["mixture"]},
    {"id": "HX1", "type": "HXutility", "ins": ["mixture"], "outs": ["heated"], "params": {"T": 333.15}},
    {"id": "F1", "type": "Flash", "ins": ["heated"], "outs": ["methanol_recycle", "biodiesel_crude"], "params": {"P": 101325, "T": 333.15}},
    {"id": "D1", "type": "Distillation", "ins": ["biodiesel_crude"], "outs": ["biodiesel", "glycerol"], "params": {"LHK": ["MethylOleate", "Glycerol"], "P": 5000}}
  ],
  "system_id": "biodiesel_sys",
  "template_code": "import biosteam as bst\nimport thermosteam as tmo\n\nchemicals = tmo.Chemicals(['{{chemicals}}'])\nchemicals.compile()\ntmo.settings.set_thermo(chemicals)\n\n# Feed streams\noil = bst.Stream('oil', {{oil_composition}}, T=298.15)\nmethanol = bst.Stream('methanol', Methanol={{methanol_flow}}, T=298.15)\n\n# Mixing\nM1 = bst.Mixer('M1', ins=[oil, methanol])\n\n# Heating to reaction temperature\nHX1 = bst.HXutility('HX1', ins=M1-0, T={{reaction_T}})\n\n# Flash to separate excess methanol\nF1 = bst.Flash('F1', ins=HX1-0, outs=['methanol_recycle', 'biodiesel_crude'],\n               P=101325, T={{flash_T}})\n\n# Distillation to purify biodiesel\nD1 = bst.Distillation('D1', ins=F1-1, outs=['biodiesel', 'glycerol'],\n                       LHK=['MethylOleate', 'Glycerol'], P={{dist_P}})\n\n# System\nsys = bst.System('sys', path=[M1, HX1, F1, D1])\nsys.simulate()\n"
}
```

#### Template 4: `mix_flash_separate.json`

```json
{
  "name": "mix_flash_separate",
  "display_name": "Mix + Flash + Separate",
  "tags": ["mix", "flash", "separate", "simple", "basic", "VLE", "separator", "starter"],
  "description": "Simple process: mix feeds, flash to separate vapor/liquid, then split liquid",
  "chemicals": ["Water", "Ethanol"],
  "units": [
    {"id": "M1", "type": "Mixer", "ins": ["feed1", "feed2"], "outs": ["mixed"]},
    {"id": "F1", "type": "Flash", "ins": ["mixed"], "outs": ["vapor", "liquid"], "params": {"P": 101325, "T": 351.15}},
    {"id": "S1", "type": "Splitter", "ins": ["liquid"], "outs": ["product", "waste"], "params": {"split": 0.9}}
  ],
  "system_id": "mix_flash_sys",
  "template_code": "import biosteam as bst\nimport thermosteam as tmo\n\nchemicals = tmo.Chemicals(['{{chemicals}}'])\nchemicals.compile()\ntmo.settings.set_thermo(chemicals)\n\n# Feed streams\nfeed1 = bst.Stream('feed1', {{feed1_composition}}, T={{feed1_T}}, P=101325)\nfeed2 = bst.Stream('feed2', {{feed2_composition}}, T={{feed2_T}}, P=101325)\n\n# Mix\nM1 = bst.Mixer('M1', ins=[feed1, feed2])\n\n# Flash separation\nF1 = bst.Flash('F1', ins=M1-0, outs=['vapor', 'liquid'], P={{flash_P}}, T={{flash_T}})\n\n# Split liquid product\nS1 = bst.Splitter('S1', ins=F1-1, outs=['product', 'waste'], split={{split_fraction}})\n\n# System\nsys = bst.System('sys', path=[M1, F1, S1])\nsys.simulate()\nsys.diagram()\n"
}
```

#### Template 5: `distillation_train.json`

```json
{
  "name": "distillation_train",
  "display_name": "Distillation Train",
  "tags": ["distillation", "train", "multi-column", "separation", "purification", "azeotrope", "sequence"],
  "description": "Multi-column distillation train for separating a multi-component mixture",
  "chemicals": ["Water", "Ethanol", "Methanol", "Acetone"],
  "units": [
    {"id": "D1", "type": "Distillation", "ins": ["feed"], "outs": ["lights", "heavies1"], "params": {"LHK": ["Methanol", "Acetone"], "P": 101325}},
    {"id": "D2", "type": "Distillation", "ins": ["lights"], "outs": ["methanol", "ethanol_water"], "params": {"LHK": ["Methanol", "Ethanol"], "P": 101325}},
    {"id": "D3", "type": "Distillation", "ins": ["ethanol_water"], "outs": ["ethanol", "water"], "params": {"LHK": ["Ethanol", "Water"], "P": 101325}}
  ],
  "system_id": "dist_train_sys",
  "template_code": "import biosteam as bst\nimport thermosteam as tmo\n\nchemicals = tmo.Chemicals(['{{chemicals}}'])\nchemicals.compile()\ntmo.settings.set_thermo(chemicals)\n\n# Feed stream\nfeed = bst.Stream('feed', {{feed_composition}}, T={{feed_T}}, P=101325)\n\n# Distillation train\nD1 = bst.Distillation('D1', ins=feed, outs=['lights', 'heavies1'],\n                       LHK=['Methanol', 'Acetone'], P=101325, y_top={{d1_y_top}}, x_bot={{d1_x_bot}})\nD2 = bst.Distillation('D2', ins=D1-0, outs=['methanol', 'ethanol_water'],\n                       LHK=['Methanol', 'Ethanol'], P=101325, y_top={{d2_y_top}}, x_bot={{d2_x_bot}})\nD3 = bst.Distillation('D3', ins=D2-1, outs=['ethanol', 'water'],\n                       LHK=['Ethanol', 'Water'], P=101325, y_top={{d3_y_top}}, x_bot={{d3_x_bot}})\n\n# System\nsys = bst.System('sys', path=[D1, D2, D3])\nsys.simulate()\nsys.diagram()\n"
}
```

#### Template 6: `heat_exchange_network.json`

```json
{
  "name": "heat_exchange_network",
  "display_name": "Heat Exchange Network",
  "tags": ["heat", "exchange", "HX", "cooling", "heating", "utility", "temperature", "network"],
  "description": "Process with heating, cooling, and heat integration using HX utilities",
  "chemicals": ["Water", "Ethanol"],
  "units": [
    {"id": "HX1", "type": "HXutility", "ins": ["cold_feed"], "outs": ["heated"], "params": {"T": 373.15}},
    {"id": "F1", "type": "Flash", "ins": ["heated"], "outs": ["vapor", "liquid"], "params": {"P": 101325, "T": 373.15}},
    {"id": "HX2", "type": "HXutility", "ins": ["vapor"], "outs": ["condensed"], "params": {"V": 0}},
    {"id": "P1", "type": "Pump", "ins": ["liquid"], "outs": ["pressurized"], "params": {"P": 202650}}
  ],
  "system_id": "hx_network_sys",
  "template_code": "import biosteam as bst\nimport thermosteam as tmo\n\nchemicals = tmo.Chemicals(['{{chemicals}}'])\nchemicals.compile()\ntmo.settings.set_thermo(chemicals)\n\n# Feed stream\ncold_feed = bst.Stream('cold_feed', {{feed_composition}}, T={{feed_T}}, P=101325)\n\n# Heat to boiling\nHX1 = bst.HXutility('HX1', ins=cold_feed, T={{heat_T}})\n\n# Flash\nF1 = bst.Flash('F1', ins=HX1-0, outs=['vapor', 'liquid'], P=101325, T={{flash_T}})\n\n# Condense vapor\nHX2 = bst.HXutility('HX2', ins=F1-0, V=0)  # fully condense\n\n# Pump liquid\nP1 = bst.Pump('P1', ins=F1-1, P={{pump_P}})\n\n# System\nsys = bst.System('sys', path=[HX1, F1, HX2, P1])\nsys.simulate()\n"
}
```

### Verification
- All 6 JSON files are valid JSON (parse without errors)
- Each template has: `name`, `display_name`, `tags` (list), `description`, `chemicals`, `units`, `system_id`, `template_code`
- `template_code` contains `{{placeholder}}` variables for user-customizable values
- Tags cover the expected user vocabulary for each process type

---

## Task T-5: Create `biosteam-flow-construct` Skill

**File:** `.agents/skills/biosteam-flow-construct/SKILL.md`

### Steps

1. Create directory `.agents/skills/biosteam-flow-construct/`
2. Write `SKILL.md` following the structured format:
   - YAML frontmatter with `name`, `description`, `argument-hint`, `allowed-tools`
   - `<objective>` section: what the skill does
   - `<execution_context>` section: available tools and template files
   - `<context>` section: embedded template catalog and parameter defaults
   - `<process>` section: step-by-step flow construction workflow
3. The skill must:
   - Accept a user description of a process in plain English
   - Match keywords against template tags to select the best template
   - Fill `{{placeholder}}` variables from the user's description or use sensible defaults
   - Output a runnable standalone `.py` script
   - Include version awareness (same as T-3)

### Skill Frontmatter

```yaml
---
name: biosteam-flow-construct
description: |
  Generate runnable BioSTEAM process simulation code from a natural language description.
  Use this skill when the user describes a chemical process, biorefinery flowsheet,
  or asks to "build a simulation", "create a flowsheet", "model a process", or
  describes unit operations they want connected.
  Triggers: "fermentation", "distillation", "pretreatment", "biodiesel", "mix and flash",
  "process simulation", "flowsheet", "biorefinery", "separation train", "heat exchanger".
argument-hint: "[natural language process description]"
allowed-tools: Bash(bash *), Read(read *), Python(python *)
---
```

### Skill `<context>` Section (Template Catalog)

Embed the template catalog directly in the skill context:

```
## Template Catalog

| Template | Tags | Default Chemicals | Description |
|----------|------|-------------------|-------------|
| fermentation_distillation | ferment, ethanol, distill, biofuel, sugar, yeast | Water, Ethanol, Glucose | Sugar fermentation + distillation |
| pretreatment_eh_fermentation | pretreat, hydrolysis, enzymatic, cellulosic, biomass | Water, Ethanol, Glucose, Xylose, Lignin | Lignocellulosic biorefinery |
| oil_extraction_transesterification | biodiesel, oil, extraction, transesterification, methanol | Water, Methanol, Glycerol, TriOlein | Biodiesel production |
| mix_flash_separate | mix, flash, separate, simple, VLE, starter | Water, Ethanol | Simple mix-flash-split |
| distillation_train | distillation, train, multi-column, purification | Water, Ethanol, Methanol, Acetone | Multi-column separation |
| heat_exchange_network | heat, exchange, HX, cooling, heating, utility | Water, Ethanol | Heating/cooling network |

## Default Parameter Values

| Placeholder | Default | Description |
|-------------|---------|-------------|
| chemicals | Template-specific | List of chemical component names |
| feed_T | 298.15 | Feed temperature [K] |
| feed_P | 101325 | Feed pressure [Pa] |
| flash_P | 101325 | Flash pressure [Pa] |
| flash_T | 323.15 | Flash temperature [K] |
| dist_P | 101325 | Distillation pressure [Pa] |
| y_top | 0.95 | Distillate purity (mole fraction) |
| x_bot | 0.01 | Bottoms impurity (mole fraction) |
| split_fraction | 0.9 | Splitter fraction to product |
| reaction_T | 333.15 | Reaction temperature [K] |
| pretreat_T | 433.15 | Pretreatment temperature [K] |
| pretreat_P | 1013250 | Pretreatment pressure [Pa] |
| eh_tau | 0.5 | Enzymatic hydrolysis residence time [hr] |
| pump_P | 202650 | Pump outlet pressure [Pa] |
```

### Skill `<process>` Section

```
## Process

When the user describes a process to simulate:

1. **Parse the description** for keywords that match template tags.
   - Count tag matches for each template (case-insensitive).
   - Select the template with the highest match count.
   - If no match > 0, default to `mix_flash_separate` (simplest).

2. **Read the selected template** from the templates directory:
   ```bash
   cat .agents/skills/biosteam-flow-construct/templates/{template_name}.json
   ```

3. **Extract user-provided values** from the description:
   - Chemicals mentioned by name (e.g., "water and ethanol")
   - Temperatures (e.g., "at 350 K", "100 C" -> convert to K)
   - Pressures (e.g., "1 atm", "101325 Pa")
   - Flow rates (e.g., "100 kg/hr")
   - Target purities (e.g., "95% ethanol")
   - Special units mentioned (e.g., "distillation column", "pump")

4. **Fill template placeholders** using this priority:
   1. User-provided value from the description
   2. Sensible default from the Default Parameter Values table
   3. Template-specific default from the JSON file

5. **Generate the output script** by substituting all `{{placeholder}}` values in the template code.

6. **Add header comments** with:
   - Generated by `biosteam-flow-construct` skill
   - BioSTEAM version (from runtime check)
   - Template used
   - Notes on what the user should customize

7. **Format the response**:
   - Brief explanation of the selected template
   - The generated Python code in a fenced code block
   - A "Next Steps" section telling the user what to adjust

### Response Template

```markdown
## Process Flowsheet: {Template Display Name}

Based on your description, I selected the **{template}** template.

```python
# Generated by biosteam-flow-construct skill
# BioSTEAM version: {version}
# Template: {template}
# NOTE: Adjust flow rates, temperatures, and pressures to match your process.

{generated_code}
```

### Next Steps

1. **Adjust feed conditions** — modify the `feed` stream composition, T, and P.
2. **Tune unit parameters** — change `y_top`, `x_bot`, `P`, `T` for your separation targets.
3. **Add more units** — extend the `path` list in `System(...)`.
4. **Run the simulation** — save as `.py` and run with `python script.py`.
```
```

### Verification
- Skill file parses correctly
- Query "fermentation followed by distillation to recover ethanol" produces:
  - Template selected: `fermentation_distillation`
  - Output contains `Distillation`, `Flash`, `Mixer`
  - Output contains `LHK=['Ethanol', 'Water']` or similar
  - Output is a runnable Python script with imports, chemicals, units, System
- Query "mix water and ethanol then flash them" produces:
  - Template selected: `mix_flash_separate`
  - Output contains `Mixer`, `Flash`, `Splitter`

---

## Task T-6: Add Version Awareness to Both Skills

**Files:** Both `SKILL.md` files

### Steps

1. In each skill's `<process>` section, add a version-check step:
   ```bash
   python3 -c "import biosteam, thermosteam; print(biosteam.__version__, thermosteam.__version__)"
   ```
2. In the `biosteam-api-lookup` skill, compare the runtime version against the index filename:
   - Read the index directory to find `api_index_v*.json` files
   - If the exact version match exists, use it
   - If not, use the closest version and append a warning
3. In the `biosteam-flow-construct` skill, include the version in the generated script header
4. Add a `version_mismatch_warning` template to both skills:
   ```markdown
   > **Version Note:** This reference was built for biosteam {index_version}. Your installed version is {installed_version}. Some APIs may differ. Run `python scripts/build_api_index.py` to regenerate.
   ```

### Verification
- Both skills include a version check in their `<process>` section
- The API lookup skill warns when index version != installed version
- The flow construct skill includes version in generated script header
- Version check command is valid Python that runs successfully

---

## Task T-7: Test Both Skills

### Test A: API Lookup Skill

**Test cases:**

1. **Distillation query:**
   - Input: "how do I set up a distillation column in BioSTEAM?"
   - Expected output contains: `Distillation`, `LHK`, `P`, `Rmin`, `y_top`, `x_bot`, code snippet

2. **Stream query:**
   - Input: "how do I create a stream with water and ethanol?"
   - Expected output contains: `Stream`, `Water=`, `Ethanol=`, `T=`, `P=`

3. **System query:**
   - Input: "how do I connect units into a system?"
   - Expected output contains: `System`, `path=`, `from_units`, code snippet

4. **TEA query:**
   - Input: "how do I do economic analysis?"
   - Expected output contains: `TEA`, `IRR`, `duration`, `depreciation`

5. **Version check:**
   - Verify the response includes version info or a mismatch warning

### Test B: Flow Construction Skill

**Test cases:**

1. **Fermentation + distillation:**
   - Input: "I want to ferment glucose to ethanol and then distill it"
   - Expected: selects `fermentation_distillation` template
   - Output contains: `Mixer`, `Flash`, `Distillation`, `System`, imports
   - Output is syntactically valid Python

2. **Biodiesel:**
   - Input: "biodiesel production from vegetable oil"
   - Expected: selects `oil_extraction_transesterification` template
   - Output contains: `Mixer`, `HXutility`, `Flash`, `Distillation`

3. **Simple separation:**
   - Input: "mix two streams and separate them"
   - Expected: selects `mix_flash_separate` template
   - Output contains: `Mixer`, `Flash`, `Splitter`

4. **Distillation train:**
   - Input: "multi-column distillation for methanol ethanol water"
   - Expected: selects `distillation_train` template
   - Output contains multiple `Distillation` units connected in series

5. **Runnability check:**
   - For each generated script, verify it is syntactically valid Python:
     ```bash
     python3 -m py_compile generated_script.py
     ```
   - (Full execution may fail due to missing dependencies; syntax check is sufficient)

### Verification
- All 5 API lookup test cases produce correct class names and parameters
- All 5 flow construction test cases select the right template
- All generated scripts pass `python3 -m py_compile`
- Version info appears in all responses

---

## Task T-8: Update Project Documentation

**Files:** `CLAUDE.md`, `README.md` (or create if missing)

### Steps

1. Add a "Skills" section to `CLAUDE.md`:
   - List the two skills: `biosteam-api-lookup` and `biosteam-flow-construct`
   - Describe what each skill does
   - Show example invocations
   - Document how to regenerate the API index: `python scripts/build_api_index.py`
2. Add a note about the `.agents/skills/` directory structure
3. Document the dependency on Phase 1-2 Clapeyron.jl bridge (skills reference `tmo.settings.thermo_backend`)

### Verification
- `CLAUDE.md` contains a "Skills" section with both skills listed
- Regeneration command is documented
- Example invocations are present

---

## Execution Order

```
T-1 (index script) ──→ T-2 (build index)
                          │
T-4 (flow templates) ─────┤
                          ↓
                    T-3 (api skill) ──┐
                    T-5 (flow skill) ─┼──→ T-6 (version awareness)
                                       │
                                       ↓
                                  T-7 (testing)
                                       │
                                       ↓
                                  T-8 (docs)
```

**Recommended wave execution:**
- **Wave 1:** T-1, T-4 (independent foundation tasks)
- **Wave 2:** T-2 (depends on T-1), T-3 (depends on T-2), T-5 (depends on T-4)
- **Wave 3:** T-6 (depends on T-3, T-5)
- **Wave 4:** T-7 (depends on T-3, T-5, T-6)
- **Wave 5:** T-8 (depends on T-7)

---

## Risks & Mitigations

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| `build_api_index.py` fails due to import errors in local biosteam | Medium | High | Script uses try/except around each import; skips unimportable modules and logs warnings. Local source path manipulation in `sys.path`. |
| API index becomes stale after biosteam updates | Medium | Medium | Versioned filenames (`api_index_vX.Y.json`) + mismatch warning in skill. Document regeneration command in CLAUDE.md. |
| Flow templates don't cover user's process | High | Low | Default to `mix_flash_separate` (most generic). Skill tells user to customize. Templates are starting points, not final solutions. |
| Generated code has syntax errors | Low | High | Template code is pre-validated. `py_compile` check in T-7. Placeholder substitution only replaces values, not structure. |
| Skill context too large for Claude Code | Medium | Medium | Condensed API reference (15-20 entries) embedded; full index read on demand. Flow templates stored as JSON, not embedded. |
| User describes process with no matching tags | Medium | Low | Fuzzy fallback: if no tag matches, use keyword presence in description ("distill" -> distillation template). Final fallback: `mix_flash_separate`. |
| Version `__version__` not available at runtime | Low | Low | Fallback to `"unknown"` in both skills. Index uses unversioned filename as last resort. |

---

## Definition of Done

- [ ] `scripts/build_api_index.py` exists and runs without errors
- [ ] `api_index_v2.53.10.json` exists in `.agents/skills/biosteam-api-lookup/` with entries for all core classes
- [ ] `.agents/skills/biosteam-api-lookup/SKILL.md` exists with structured format, condensed API reference, and lookup process
- [ ] `.agents/skills/biosteam-flow-construct/templates/` contains 6 valid JSON template files
- [ ] `.agents/skills/biosteam-flow-construct/SKILL.md` exists with structured format, template catalog, and code generation process
- [ ] Both skills include version awareness (runtime check + mismatch warning)
- [ ] API lookup skill returns correct class + parameters + code snippet for: Distillation, Stream, System, TEA, Flash
- [ ] Flow construction skill selects correct template and generates syntactically valid Python for: fermentation+distillation, biodiesel, mix+flash+separate, distillation train
- [ ] All generated scripts pass `python3 -m py_compile`
- [ ] `CLAUDE.md` updated with Skills section and regeneration instructions
- [ ] Skills reference finalized Clapeyron.jl bridge API (`tmo.settings.thermo_backend`) not legacy internals

---

## Critical Files for Implementation

- `scripts/build_api_index.py` — T-1: API index extraction script
- `.agents/skills/biosteam-api-lookup/SKILL.md` — T-3: API lookup skill
- `.agents/skills/biosteam-api-lookup/api_index_v2.53.10.json` — T-2: Generated API index
- `.agents/skills/biosteam-flow-construct/SKILL.md` — T-5: Flow construction skill
- `.agents/skills/biosteam-flow-construct/templates/fermentation_distillation.json` — T-4: Example flow template (all 6 templates are critical)
