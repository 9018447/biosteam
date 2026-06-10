---
name: biosteam-api-lookup
description: |
  Look up BioSTEAM and thermosteam APIs — classes, methods, parameters, and usage patterns.
  Use this skill when the user asks about BioSTEAM classes (Stream, Chemical, Distillation,
  Flash, Mixer, Pump, System, TEA), thermosteam settings, or how to use any BioSTEAM API.
  Triggers: "how do I", "what is", "BioSTEAM API", "distillation column", "flash unit",
  "stream properties", "thermosteam", "unit operation", "TEA", "System".
argument-hint: "[query about BioSTEAM API usage]"
allowed-tools:
  - Read
  - Bash
---

<objective>
Answer BioSTEAM API questions by looking up classes, methods, and parameters from the
project's API index. Return the class name, import path, brief description, key parameters,
and a minimal working code snippet.
</objective>

<execution_context>
- API index: `.agents/skills/biosteam-api-lookup/api_index.json`
- Versioned index: `.agents/skills/biosteam-api-lookup/api_index_v*.json`
- Condensed reference: embedded in `<context>` below
</execution_context>

<context>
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

### Clapeyron.jl Bridge (Phase 1-2)

| Setting | Usage | Description |
|---------|-------|-------------|
| `tmo.settings.thermo_backend` | `'clapeyron'` or `'thermosteam'` | Select thermodynamic backend |
| `tmo.settings.thermo_safeguards` | `True` (default) or `False` | Enable numerical safeguards |
| `ClapeyronBackend` | `thermosteam.equilibrium.ClapeyronBackend` | Direct Clapeyron.jl access |

## Default Parameter Values

| Parameter | Default | Unit | Description |
|-----------|---------|------|-------------|
| T | 298.15 | K | Temperature |
| P | 101325 | Pa | Pressure |
| phase | 'l' | — | Phase ('l'=liquid, 'g'=gas) |
| y_top | 0.95 | — | Distillate purity (mole fraction) |
| x_bot | 0.01 | — | Bottoms impurity (mole fraction) |
| split | 0.5 | — | Splitter fraction to first outlet |
| tau | 0.5 | hr | Residence time |
| IRR | 0.1 | — | Internal rate of return |
| duration | 10 | yr | Plant lifetime |
</context>

<process>
When the user asks about a BioSTEAM API:

1. **Parse the query** — identify the class or concept.
   - "distillation column" → `Distillation`
   - "how do I create a stream" → `Stream`
   - "flash separation" → `Flash`
   - "heat exchanger" → `HXutility`
   - "pump" → `Pump`
   - "mixer" → `Mixer`
   - "system" or "flowsheet" → `System`
   - "chemicals" or "components" → `Chemical` / `Chemicals`
   - "thermo package" → `Thermo` / `settings.set_thermo`
   - "cost analysis" or "economics" → `TEA`
   - "clapeyron" or "backend" → `thermo_backend` / `ClapeyronBackend`

2. **Look up the entry** in the Core API Reference above.
   - If the class is not in the condensed reference, read the full index:
     ```bash
     cat .agents/skills/biosteam-api-lookup/api_index.json | python3 -m json.tool | head -100
     ```

3. **Check version** — include version info:
   ```bash
   python3 -c "import thermosteam; print(thermosteam.__version__)"
   ```
   If the installed version differs from the index version, append a warning.

4. **Format the response** with:
   - **Class name** and import path
   - **One-line description**
   - **Parameters table** (name, default, description for key params)
   - **Minimal working code snippet** that creates the object
   - **Related classes** (2-3 links to commonly used together classes)

### Response Template

```markdown
## `ClassName`

**Import:** `from module import ClassName`

**Description:** One-line description.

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
</process>
