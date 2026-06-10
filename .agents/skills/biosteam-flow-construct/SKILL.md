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
allowed-tools:
  - Read
  - Bash
---

<objective>
Convert a user's natural language process description into a runnable BioSTEAM Python
script. Select the best matching flow template, fill placeholders with user-provided values
or sensible defaults, and output a standalone `.py` file with imports, chemicals, units,
and a System.
</objective>

<execution_context>
- Templates: `.agents/skills/biosteam-flow-construct/templates/*.json`
- Available templates: fermentation_distillation, pretreatment_eh_fermentation,
  oil_extraction_transesterification, mix_flash_separate, distillation_train,
  heat_exchange_network
</execution_context>

<context>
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
| heat_T | 373.15 | Heat exchanger target temperature [K] |
| d1_y_top | 0.95 | Column 1 distillate purity |
| d1_x_bot | 0.01 | Column 1 bottoms impurity |
| d2_y_top | 0.95 | Column 2 distillate purity |
| d2_x_bot | 0.01 | Column 2 bottoms impurity |
| d3_y_top | 0.95 | Column 3 distillate purity |
| d3_x_bot | 0.01 | Column 3 bottoms impurity |
| feed_composition | Water=100, Ethanol=50 | Default feed flow rates [kmol/hr] |
| water_flow | 100 | Water makeup flow [kmol/hr] |
| enzyme_flow | 10 | Enzyme flow [kmol/hr] |
| oil_composition | TriOlein=10 | Oil feed composition [kmol/hr] |
| methanol_flow | 50 | Methanol flow [kmol/hr] |
| biomass_composition | Glucose=10, Water=90 | Biomass composition [kmol/hr] |
| feed1_composition | Water=50 | Feed 1 composition [kmol/hr] |
| feed2_composition | Ethanol=50 | Feed 2 composition [kmol/hr] |
| LHK | ['Ethanol', 'Water'] | Light/Heavy Key for distillation |
</context>

<process>
When the user describes a process to simulate:

1. **Parse the description** for keywords that match template tags (case-insensitive).
   - Count tag matches for each template.
   - Select the template with the highest match count.
   - If no match > 0, default to `mix_flash_separate` (simplest, most generic).

2. **Read the selected template**:
   ```bash
   cat .agents/skills/biosteam-flow-construct/templates/{template_name}.json
   ```

3. **Extract user-provided values** from the description:
   - Chemicals mentioned by name (e.g., "water and ethanol")
   - Temperatures (e.g., "at 350 K", "100 C" → convert to K)
   - Pressures (e.g., "1 atm", "101325 Pa")
   - Flow rates (e.g., "100 kg/hr")
   - Target purities (e.g., "95% ethanol")
   - Special units mentioned (e.g., "distillation column", "pump")

4. **Fill template placeholders** using this priority:
   1. User-provided value from the description
   2. Sensible default from the Default Parameter Values table
   3. Template-specific default from the JSON file

5. **Check version**:
   ```bash
   python3 -c "import thermosteam; print(thermosteam.__version__)"
   ```

6. **Generate the output script** by substituting all `{{placeholder}}` values in the template code.

7. **Add header comments** with:
   - Generated by `biosteam-flow-construct` skill
   - thermosteam version (from runtime check)
   - Template used
   - Notes on what the user should customize

8. **Format the response**:
   - Brief explanation of the selected template
   - The generated Python code in a fenced code block
   - A "Next Steps" section telling the user what to adjust

### Response Template

```markdown
## Process Flowsheet: {Template Display Name}

Based on your description, I selected the **{template}** template.

```python
# Generated by biosteam-flow-construct skill
# thermosteam version: {version}
# Template: {template}
# NOTE: Adjust flow rates, temperatures, and pressures to match your process.

{generated_code}
```

### Next Steps

1. **Adjust feed conditions** — modify the feed stream composition, T, and P.
2. **Tune unit parameters** — change `y_top`, `x_bot`, `P`, `T` for your separation targets.
3. **Add more units** — extend the `path` list in `System(...)`.
4. **Run the simulation** — save as `.py` and run with `python script.py`.
```
</process>
