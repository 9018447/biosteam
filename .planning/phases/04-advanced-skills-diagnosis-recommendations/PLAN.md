# Phase 4: Advanced Skills — Diagnosis & Recommendations — Execution Plan

**Phase:** 4
**Goal:** Users can recover from thermodynamic calculation failures and select appropriate property methods with confidence
**Requirements:** SKILL-03, SKILL-04
**Success Criteria:**
1. When a thermodynamic calculation fails (e.g., bubble point not converging), the skill identifies the likely cause and proposes 2-3 specific fixes with code examples
2. A user can describe their chemical system (components, temperature/pressure range, polarity) and receive a ranked recommendation of EOS and activity coefficient models with justification
3. Both skills reference the finalized Clapeyron.jl bridge API from Phase 1-2, not the legacy thermosteam internals

---

## Decisions Snapshot

| ID | Decision | Location |
|----|----------|----------|
| D-01 | Structured SKILL.md format (YAML frontmatter + `<objective>`/`<process>` sections) | `.agents/skills/thermo-failure-diagnosis/SKILL.md`, `.agents/skills/thermo-model-recommend/SKILL.md` |
| D-02 | Skill location: `.agents/skills/` | `.agents/skills/thermo-failure-diagnosis/`, `.agents/skills/thermo-model-recommend/` |
| D-03 | Two separate skills: `thermo-failure-diagnosis` (SKILL-03) and `thermo-model-recommend` (SKILL-04) | Separate SKILL.md files |
| D-04 | Subdirectories: `.agents/skills/thermo-failure-diagnosis/` and `.agents/skills/thermo-model-recommend/` | `.agents/skills/` |
| D-05 | Diagnosis knowledge source: Hybrid — decision tree embedded in prompt + runtime exception inspection | `thermo-failure-diagnosis/SKILL.md` |
| D-06 | Diagnosis branches by exception type: 5 branches (ClapeyronConvergenceError, ClapeyronModelError, ClapeyronNumericalError, JuliaNotAvailableError, UnknownClapeyronError) | `thermo-failure-diagnosis/SKILL.md` |
| D-07 | Response format: Cause + 2-3 fixes + code examples | `thermo-failure-diagnosis/SKILL.md` |
| D-08 | Context enrichment: reads `original_error` and `suggestion` from exception | `thermo-failure-diagnosis/SKILL.md` |
| D-09 | Recommendation knowledge source: Static rules table (decision matrix) embedded in prompt | `thermo-model-recommend/SKILL.md` |
| D-10 | Recommendation dimensions: polarity, molecular size, T/P range, data availability | `thermo-model-recommend/SKILL.md` |
| D-11 | Ranking: 3-tier (Best fit / Good alternative / Quick start) | `thermo-model-recommend/SKILL.md` |
| D-12 | Response: Ranked list + justification + code snippet using `ClapeyronBackend` | `thermo-model-recommend/SKILL.md` |
| D-13 | Both skills reference `ClapeyronError` hierarchy and `tmo.settings.thermo_backend` / `thermo_safeguards` | Both SKILL.md files |
| D-14 | Diagnosis skill leverages `suggestion` attribute from exceptions | `thermo-failure-diagnosis/SKILL.md` |
| D-15 | Recommendation skill suggests Clapeyron.jl-compatible models | `thermo-model-recommend/SKILL.md` |
| D-16 | Out of scope: automatic parameter fitting, multi-objective optimization, uncertainty quantification | — |
| D-17 | No external databases | — |
| D-18 | No real-time simulation execution | — |

---

## Task Overview

| Task | Description | Estimated Effort | Dependencies |
|------|-------------|------------------|--------------|
| T-1 | Create `thermo-failure-diagnosis` skill (`SKILL.md`) — decision tree, 5 exception branches, common mistakes section | Medium | None |
| T-2 | Create `thermo-model-recommend` skill (`SKILL.md`) — decision matrix (polarity x size x T/P x data), 10-15 models, 3-tier ranking | Medium | None |
| T-3 | Add integration with Phase 1-2 — both skills reference `ClapeyronError`, `thermo_backend`, `thermo_safeguards` in examples | Small | T-1, T-2 |
| T-4 | Test diagnosis skill — 5 test cases (one per exception type + unknown) | Small | T-1, T-3 |
| T-5 | Test recommendation skill — 5 test cases (polar/non-polar/large/near-critical/no-data) | Small | T-2, T-3 |
| T-6 | Update project documentation — add skills to CLAUDE.md, document decision matrix | Small | T-4, T-5 |

---

## Task T-1: Create `thermo-failure-diagnosis` Skill

**File:** `.agents/skills/thermo-failure-diagnosis/SKILL.md`

### Steps

1. Create directory `.agents/skills/thermo-failure-diagnosis/`
2. Write `SKILL.md` following the structured format from Phase 3:
   - YAML frontmatter with `name`, `description`, `argument-hint`, `allowed-tools`
   - `<objective>` section: what the skill does
   - `<execution_context>` section: available tools and relevant code files
   - `<context>` section: embedded decision tree, exception hierarchy reference, common mistakes
   - `<process>` section: step-by-step diagnosis workflow
3. The skill must:
   - Accept a user query about a thermodynamic calculation failure (may include error message, traceback, or description)
   - Identify the exception type from the error text or the user's description
   - Map the exception type to the correct diagnosis branch
   - Read the `suggestion` attribute from the exception if available
   - Return: cause explanation + 2-3 ranked fixes + minimal code examples
   - Handle non-ClapeyronError cases gracefully (generic fallback)

### Skill Frontmatter

```yaml
---
name: thermo-failure-diagnosis
description: |
  Diagnose thermodynamic calculation failures and suggest actionable fixes.
  Use this skill when the user reports a failed calculation (bubble point, dew point,
  flash, VLE, property estimation), an error from Clapeyron.jl, a convergence failure,
  numerical instability, or a "model not supported" message.
  Triggers: "convergence", "failed to converge", "bubble point", "dew point",
  "flash failed", "Clapeyron", "numerical error", "NaN", "not supported",
  "model error", "Julia not available", "pyclapeyron", "thermo backend error",
  "calculation failed", "property method", "equilibrium error".
argument-hint: "[error message or description of the failed calculation]"
allowed-tools:
  - Read
  - Bash
---
```

### Skill `<context>` Section

Embed the following reference material directly in the skill context:

#### Exception Hierarchy Reference

```
ClapeyronError (base)
  ├── ClapeyronConvergenceError  → calculation did not converge
  ├── ClapeyronModelError        → model incompatible with components
  ├── ClapeyronNumericalError    → NaN, Inf, singular matrix, near-critical
  ├── JuliaNotAvailableError     → pyclapeyron not installed
  └── UnknownClapeyronError      → unclassified Julia error
```

Each subclass has:
- `msg`: user-facing error message
- `original_error`: the original Julia exception (for debugging)
- `suggestion`: actionable suggestion string (always present, may be generic)

#### Decision Tree: Error Type → Cause → Fixes

**Branch A: ClapeyronConvergenceError**
- Likely causes:
  1. T/P too close to critical point (convergence is hardest near Tc/Pc)
  2. Poor initial guesses (especially for multi-component systems)
  3. Model choice inappropriate for the mixture (e.g., cubic EOS for highly non-ideal)
- Fixes (ranked):
  1. **Adjust T/P away from critical**: reduce T by 5-10 K or increase P by 10%
  2. **Switch model**: try an activity coefficient model (NRTL, UNIQUAC) for polar mixtures, or SAFT for associating fluids
  3. **Disable safeguards temporarily** to see the raw Julia error: `tmo.settings.thermo_safeguards = False`

**Branch B: ClapeyronModelError**
- Likely causes:
  1. Component not in Clapeyron's built-in database
  2. Missing model-specific parameters (e.g., NRTL interaction parameters, COSMO-SAC sigma profiles)
  3. Model does not support the requested calculation type for these components
- Fixes (ranked):
  1. **Switch to a model with broader coverage**: UNIFAC (group contribution) or PR/SRK (cubic EOS)
  2. **Add missing data**: provide `userlocations` with critical properties or switch to thermosteam backend
  3. **Check component names**: ensure Clapeyron recognizes the chemical (use `chemical.common_name` or `chemical.iupac_name`)

**Branch C: ClapeyronNumericalError**
- Likely causes:
  1. Near-critical conditions (T > 0.95*Tc or P > 0.95*Pc)
  2. Division by zero or singular matrix in iterative solver
  3. Missing critical properties (Tc, Pc) for one or more components
- Fixes (ranked):
  1. **Move away from critical point**: reduce T or P by at least 5% from Tc/Pc
  2. **Verify component data**: check that all chemicals have `Tc`, `Pc`, and `omega` defined
  3. **Enable/disable safeguards**: `tmo.settings.thermo_safeguards = True` (default) catches these early; disable only to debug

**Branch D: JuliaNotAvailableError**
- Likely cause: pyclapeyron is not installed or Julia is not on PATH
- Fixes (ranked):
  1. **Install pyclapeyron**: `pip install pyclapeyron`
  2. **Switch to thermosteam backend**: `tmo.settings.thermo_backend = 'thermosteam'`
  3. **Verify Julia installation**: `julia --version` should work in your shell

**Branch E: UnknownClapeyronError (fallback)**
- Likely cause: unclassified Julia exception — could be anything from a bug to an edge case
- Fixes (ranked):
  1. **Check inputs**: verify T is in Kelvin, P is in Pa, mole fractions sum to 1
  2. **Try a different model**: simplest first (PR, then SRK, then activity coefficients)
  3. **Report the issue**: include the full traceback and the code that triggered it

#### Common Mistakes Reference

| Mistake | Symptom | Fix |
|---------|---------|-----|
| Temperature in Celsius | Very wrong results or convergence failure | Use Kelvin: `T = 25 + 273.15` |
| Forgot `chemicals.compile()` | `UndefinedChemical` or empty properties | Call `chemicals.compile()` before `set_thermo` |
| Missing `tmo.settings.set_thermo()` | `raise_no_thermo_error` | Call `tmo.settings.set_thermo(chemicals)` |
| Mole fractions don't sum to 1 | Wrong phase split or convergence failure | Normalize: `z = z / z.sum()` |
| Using `thermo_backend='clapeyron'` without pyclapeyron | `JuliaNotAvailableError` | Install pyclapeyron or switch backend |
| Pressure in atm instead of Pa | Orders-of-magnitude error | Use Pa: `P = 1 * 101325` |

### Skill `<process>` Section

```
## Process

When the user reports a thermodynamic calculation failure:

1. **Identify the exception type** from the error message or user description.
   - Look for keywords in the error text:
     - "converge", "not converged", "failed to converge" → `ClapeyronConvergenceError`
     - "not supported", "unknown model", "missing data", "component not found" → `ClapeyronModelError`
     - "NaN", "Inf", "singular", "domain error", "near-critical" → `ClapeyronNumericalError`
     - "Julia", "pyclapeyron", "not installed", "not available" → `JuliaNotAvailableError`
     - None of the above → `UnknownClapeyronError` (fallback)

2. **Extract context** from the user's message:
   - What calculation was attempted? (bubble point, dew point, flash, property)
   - What model was used? (PR, SRK, PCSAFT, NRTL, etc.)
   - What are the components? (Water, Ethanol, etc.)
   - What T and P were used?
   - Is there a traceback? If so, read the last 5 lines for clues.

3. **Select the diagnosis branch** from the Decision Tree above.
   - If the error is a `ClapeyronError` subclass, note the `suggestion` attribute
     (it is already embedded in the error message as "Suggestion: ...").
   - Use the `suggestion` as the first-line recommendation, then augment with
     additional fixes from the decision tree.

4. **Formulate the response** with this structure:

   ```markdown
   ## Diagnosis: {Brief Cause Title}

   **Likely cause:** {1-2 sentence explanation in process-engineering terms}

   **Fixes (try in order):**

   ### 1. {Fix Title}
   {Explanation of why this helps}

   ```python
   {minimal code snippet showing the fix}
   ```

   ### 2. {Fix Title}
   ...

   ### 3. {Fix Title}
   ...

   **Common mistake to check:** {reference the Common Mistakes table if applicable}
   ```

5. **Always include** a note about safeguards:
   > Safeguards are enabled by default (`tmo.settings.thermo_safeguards = True`).
   > They catch near-critical conditions and NaN/Inf results before they propagate.
   > Disable only for debugging: `tmo.settings.thermo_safeguards = False`

6. **Graceful fallback**: If the error is clearly NOT a ClapeyronError
   (e.g., a Python `ValueError`, `KeyError`, or `AttributeError` from BioSTEAM itself),
   do not force a Clapeyron diagnosis. Instead:
   - Acknowledge this is not a Clapeyron.jl-specific error
   - Suggest checking the BioSTEAM API (reference `biosteam-api-lookup` skill)
   - Offer generic debugging steps (check imports, verify object initialization)
```

### Verification
- Skill file parses correctly (YAML frontmatter is valid)
- Skill description is keyword-rich for triggering
- Query "my bubble point calculation failed to converge" produces:
  - Identifies `ClapeyronConvergenceError`
  - Explains cause (near-critical, poor guesses, or wrong model)
  - Provides 2-3 fixes with code examples
  - Mentions `tmo.settings.thermo_safeguards`
- Query "Julia is not available" produces:
  - Identifies `JuliaNotAvailableError`
  - Suggests `pip install pyclapeyron` and backend switch
- Query with a generic Python error (e.g., `AttributeError`) produces graceful fallback

---

## Task T-2: Create `thermo-model-recommend` Skill

**File:** `.agents/skills/thermo-model-recommend/SKILL.md`

### Steps

1. Create directory `.agents/skills/thermo-model-recommend/`
2. Write `SKILL.md` following the structured format:
   - YAML frontmatter with `name`, `description`, `argument-hint`, `allowed-tools`
   - `<objective>` section: what the skill does
   - `<execution_context>` section: available tools
   - `<context>` section: embedded decision matrix, model catalog, code examples
   - `<process>` section: step-by-step recommendation workflow
3. The skill must:
   - Accept a user description of their chemical system (components, T/P range, polarity hints)
   - Map system characteristics to the decision matrix
   - Return a 3-tier ranked recommendation (Best fit / Good alternative / Quick start)
   - Each recommendation includes: model name, justification, required parameters, code snippet
   - All code snippets use the finalized bridge API (`tmo.settings.thermo_backend = 'clapeyron'`, `ClapeyronBackend`)

### Skill Frontmatter

```yaml
---
name: thermo-model-recommend
description: |
  Recommend thermodynamic models (EOS and activity coefficient) for a given chemical system.
  Use this skill when the user asks "what model should I use?", "which EOS is best for...",
  "recommend a thermodynamic model", or describes their system (components, polarity, T/P range)
  and wants guidance on property method selection.
  Triggers: "thermodynamic model", "EOS", "equation of state", "activity coefficient",
  "NRTL", "UNIFAC", "PCSAFT", "Peng-Robinson", "SRK", "model selection",
  "what model", "recommend model", "best model for", "property method".
argument-hint: "[description of chemical system: components, T/P range, polarity]"
allowed-tools:
  - Read
  - Bash
---
```

### Skill `<context>` Section

Embed the following reference material directly in the skill context:

#### Model Catalog (12 Core Models)

| Model | Family | Best For | Required Data | Clapeyron Name | thermosteam Equivalent |
|-------|--------|----------|---------------|----------------|------------------------|
| PR | Cubic EOS | Non-polar hydrocarbons, general-purpose | Tc, Pc, omega | `PR` | `PengRobinson` |
| SRK | Cubic EOS | Non-polar, slightly polar | Tc, Pc, omega | `SRK` | `SRK` |
| PR78 | Cubic EOS | Improved PR for wider T range | Tc, Pc, omega | `PR78` | — |
| PCSAFT | SAFT | Associating fluids, polymers, large molecules | Segment params | `PCSAFT` | — |
| SAFT-VR-Mie | SAFT | Polar/associating, variable range | Segment params | `SAFTVRMie` | — |
| CPA | SAFT | Strongly associating (water, alcohols, acids) | Segment + assoc params | `CPA` | — |
| NRTL | Activity coeff | Polar mixtures, VLE/LLE with fitted data | BIP (alpha, tau) | `NRTL` | `NRTL` |
| Wilson | Activity coeff | Polar mixtures, VLE with fitted data | BIP (Lambda) | `Wilson` | `Wilson` |
| UNIQUAC | Activity coeff | Polar mixtures, LLE/VLE with fitted data | BIP (tau, q, r) | `UNIQUAC` | `UNIQUAC` |
| UNIFAC | Group contrib | No VLE data available, quick estimates | Group assignments | `UNIFAC` | `DortmundActivityCoefficients` |
| COSMO-SAC | Quantum chem | Predictive, no fitted parameters | Sigma profiles | `COSMOSAC10` | — |
| SAFT-gamma-Mie | Group SAFT | Polymers, complex molecules | Group + segment params | `SAFTgammaMie` | — |

**Clapeyron.jl differentiators** (models thermosteam does NOT support natively):
- `PCSAFT`, `SAFT-VR-Mie`, `CPA` — SAFT family for associating fluids and polymers
- `COSMO-SAC` — predictive model based on quantum chemistry sigma profiles
- `SAFT-gamma-Mie` — group-contribution SAFT for complex molecules

#### Decision Matrix

The matrix maps system characteristics to recommended models. Use these rules in priority order:

**Rule 1: Data availability (highest priority)**
- Has VLE/LLE experimental data + fitted BIP → **NRTL** or **UNIQUAC** (Best fit)
- Has only group contribution data (UNIFAC groups) → **UNIFAC** or **DortmundUNIFAC** (Quick start)
- Has quantum chemistry sigma profiles → **COSMO-SAC** (Best fit, fully predictive)
- No data at all → **UNIFAC** (Quick start) or **PR/SRK** with kij=0 (Quick start)

**Rule 2: Polarity**
- Highly polar (water, alcohols, acids, amines) with dipole > 1.5 D:
  - Best fit: **NRTL** / **UNIQUAC** (with data) or **CPA** / **PCSAFT** (predictive)
  - Good alt: **COSMO-SAC** (if sigma profiles available)
  - Quick start: **UNIFAC**
- Moderately polar (ketones, esters, ethers):
  - Best fit: **NRTL** (with data) or **PCSAFT**
  - Good alt: **PR** with fitted kij
  - Quick start: **UNIFAC**
- Non-polar (hydrocarbons, alkanes, aromatics):
  - Best fit: **PR** or **SRK** (with kij from correlations)
  - Good alt: **PCSAFT** (if segment params available)
  - Quick start: **PR** with kij=0

**Rule 3: Molecular size**
- Small molecules (MW < 100 g/mol): any cubic EOS or activity coefficient model works
- Medium molecules (100 < MW < 500 g/mol): **PR**, **PCSAFT**, **NRTL**
- Large molecules / polymers (MW > 500 g/mol): **PCSAFT**, **SAFT-gamma-Mie**
- Very large / biomolecules: **SAFT-gamma-Mie** (group contribution handles complexity)

**Rule 4: Temperature/Pressure range**
- Subcritical, moderate P (< 50 bar): any model
- Near-critical (T > 0.9*Tc or P > 0.9*Pc): **PR** with volume translation or **PCSAFT**
- Supercritical (T > Tc): **PR**, **SRK**, or **PCSAFT** (cubic EOS are well-validated here)
- Very high P (> 200 bar): **PCSAFT** or **SAFT-VR-Mie** (cubic EOS less accurate)
- Low T (near triple point): check for solid formation; **PCSAFT** handles this better than cubic

**Rule 5: Number of components**
- Binary: any model; activity coefficients shine with fitted BIP
- Ternary+: **UNIFAC** or **COSMO-SAC** (no combinatorial explosion of BIP)
- Many components (>5): **UNIFAC** or **PR** with kij=0 (simplicity wins)

#### Code Snippet Templates

**Template A: Switch backend to Clapeyron**
```python
import thermosteam as tmo

# Use Clapeyron.jl backend
tmo.settings.thermo_backend = 'clapeyron'

# Enable safeguards (default)
tmo.settings.thermo_safeguards = True
```

**Template B: Create a ClapeyronBackend with a specific model**
```python
from thermosteam.equilibrium import ClapeyronBackend

chemicals = tmo.Chemicals(['Water', 'Ethanol'])
chemicals.compile()

# Best fit: NRTL with fitted parameters
backend = ClapeyronBackend(chemicals, model_name='NRTL',
                           model_kwargs={'alpha': [[0.0, 0.2], [0.2, 0.0]],
                                         'tau': [[0.0, 0.5], [0.8, 0.0]]})

# Quick start: UNIFAC (no fitted parameters needed)
backend = ClapeyronBackend(chemicals, model_name='UNIFAC')
```

**Template C: Run a calculation**
```python
import numpy as np

z = np.array([0.5, 0.5])  # mole fractions
T = 350.0  # K

# Bubble point pressure
P, Vl, Vv, y = backend.bubble_pressure(T, z)
print(f"Bubble pressure: {P:.2f} Pa")
print(f"Vapor composition: {y}")
```

**Template D: Check model parameters**
```python
# Before creating the backend, check what parameters a model needs
ClapeyronBackend.describe_params('NRTL')
```

### Skill `<process>` Section

```
## Process

When the user asks for a thermodynamic model recommendation:

1. **Parse the system description** for these characteristics:
   - **Components**: list of chemical names (e.g., "water and ethanol", "methane, ethane, propane")
   - **Polarity hints**: does the user mention polarity? ("polar", "non-polar", "hydrocarbons", "alcohols")
   - **T/P range**: any temperature or pressure mentioned? (convert to K and Pa if needed)
   - **Data availability**: does the user have VLE/LLE data? fitted parameters? group contribution data?
   - **Molecular size**: polymers? large biomolecules? small solvents?
   - **Purpose**: quick screening? high-accuracy design? research?

2. **Map to the Decision Matrix**:
   - Apply Rule 1 (data availability) first — it overrides polarity/size rules
   - Apply Rule 2 (polarity) to narrow the family (cubic EOS vs activity coeff vs SAFT)
   - Apply Rule 3 (molecular size) to choose within the family
   - Apply Rule 4 (T/P range) to flag near-critical or supercritical conditions
   - Apply Rule 5 (number of components) to decide on parameter complexity

3. **Build the 3-tier recommendation**:

   **Tier 1 — Best fit** (highest accuracy, may need fitted parameters):
   - The model that best matches ALL the user's constraints
   - Mention required parameters and where to get them

   **Tier 2 — Good alternative** (slightly less accurate, easier to parameterize):
   - A model that works well but needs less data or is more robust

   **Tier 3 — Quick start** (works with minimal data, good for screening):
   - A model that needs zero fitted parameters (UNIFAC, PR with kij=0, COSMO-SAC)

4. **For each tier, provide**:
   - Model name and Clapeyron name
   - One-sentence justification (why this model fits)
   - Required parameters (what data the user needs)
   - Minimal code snippet using `ClapeyronBackend`

5. **Add warnings if applicable**:
   - Near-critical T/P: warn about numerical instability and suggest safeguards
   - Missing data: suggest where to find parameters or suggest a predictive model
   - Large molecules: warn that cubic EOS may be inaccurate

6. **Format the response**:

   ```markdown
   ## Recommended Models for {System Description}

   Based on your system ({components}, {T/P range}, {polarity}), here are my recommendations:

   ### 1. Best Fit — {Model Name}
   **Why:** {justification}
   **Needs:** {required parameters}

   ```python
   {code snippet}
   ```

   ### 2. Good Alternative — {Model Name}
   **Why:** {justification}
   **Needs:** {required parameters}

   ```python
   {code snippet}
   ```

   ### 3. Quick Start — {Model Name}
   **Why:** {justification}
   **Needs:** {required parameters (often "none")}

   ```python
   {code snippet}
   ```

   **Notes:**
   - {any warnings or caveats}
   - Safeguards are enabled by default: `tmo.settings.thermo_safeguards = True`
   - To check model parameters: `ClapeyronBackend.describe_params('{model_name}')`
   ```
```

### Verification
- Skill file parses correctly (YAML frontmatter is valid)
- Skill description is keyword-rich for triggering
- Query "what model for water and ethanol at 350 K?" produces:
  - Tier 1: NRTL (with fitted BIP) or COSMO-SAC
  - Tier 2: UNIQUAC or PCSAFT
  - Tier 3: UNIFAC or PR
  - Each tier has justification + code snippet
- Query "hydrocarbon mixture, no data, quick screening" produces:
  - Tier 1: PR with kij from correlations
  - Tier 2: SRK
  - Tier 3: PR with kij=0
- All code snippets use `tmo.settings.thermo_backend = 'clapeyron'` and `ClapeyronBackend`

---

## Task T-3: Add Integration with Phase 1-2

**Files:** Both `SKILL.md` files (T-1 and T-2)

### Steps

1. In `thermo-failure-diagnosis/SKILL.md`:
   - Ensure all code examples use `tmo.settings.thermo_backend = 'clapeyron'` (not legacy internals)
   - Reference `ClapeyronError` hierarchy explicitly in the `<context>` section
   - Reference `tmo.settings.thermo_safeguards` in every branch's fix suggestions
   - Mention that `suggestion` attribute comes from the exception (Phase 1 feature)
   - Include a cross-reference to `biosteam-api-lookup` skill for API questions

2. In `thermo-model-recommend/SKILL.md`:
   - Ensure all code examples use `ClapeyronBackend` (not direct pyclapeyron calls)
   - Reference `tmo.settings.thermo_backend` and `tmo.settings.thermo_safeguards` in examples
   - Include the Clapeyron.jl differentiator models (PCSAFT, SAFT-VR-Mie, CPA, COSMO-SAC) prominently
   - Reference `ClapeyronError` hierarchy for troubleshooting (cross-skill link)

3. Verify consistency:
   - Both skills mention the same safeguard setting name: `tmo.settings.thermo_safeguards`
   - Both skills mention the same backend setting name: `tmo.settings.thermo_backend`
   - Both skills use the same import path: `from thermosteam.equilibrium import ClapeyronBackend`
   - Both skills reference the same exception module: `thermosteam.exceptions`

### Verification
- Search both SKILL.md files for "thermo_backend" — appears in both
- Search both SKILL.md files for "thermo_safeguards" — appears in both
- Search both SKILL.md files for "ClapeyronBackend" — appears in both
- Search both SKILL.md files for "ClapeyronError" — appears in both
- No references to legacy thermosteam internals (e.g., `DortmundActivityCoefficients`, `PengRobinson`) in code examples

---

## Task T-4: Test Diagnosis Skill

**Method:** Conversational UAT (manual verification with simulated queries)

### Test Cases

#### Test 4.1: ClapeyronConvergenceError
- **Input:** "My bubble point calculation for water+ethanol at 647 K failed with 'did not converge'"
- **Expected:**
  - Identifies `ClapeyronConvergenceError`
  - Explains that 647 K is near water's critical point (Tc=647.1 K)
  - Fix 1: reduce T to ~620 K
  - Fix 2: switch from cubic EOS to activity coefficient model (NRTL/UNIFAC)
  - Fix 3: disable safeguards to see raw error
  - Code snippet shows `tmo.settings.thermo_backend = 'clapeyron'`

#### Test 4.2: ClapeyronModelError
- **Input:** "I got 'unknown model' when trying to use 'PCSAFT' with glucose and water"
- **Expected:**
  - Identifies `ClapeyronModelError`
  - Explains that glucose may not be in Clapeyron's PCSAFT parameter database
  - Fix 1: switch to UNIFAC (group contribution handles glucose)
  - Fix 2: provide custom PCSAFT segment parameters via `model_kwargs`
  - Fix 3: check component name recognition

#### Test 4.3: ClapeyronNumericalError
- **Input:** "Calculation returned NaN for a mixture at high pressure near the critical point"
- **Expected:**
  - Identifies `ClapeyronNumericalError`
  - Explains near-critical numerical instability
  - Fix 1: reduce T or P by at least 5% from critical
  - Fix 2: verify all components have Tc, Pc, omega
  - Fix 3: try a different model (SAFT handles near-critical better than cubic)
  - Mentions `tmo.settings.thermo_safeguards = True`

#### Test 4.4: JuliaNotAvailableError
- **Input:** "I set thermo_backend='clapeyron' but got 'Julia not available'"
- **Expected:**
  - Identifies `JuliaNotAvailableError`
  - Fix 1: `pip install pyclapeyron`
  - Fix 2: `tmo.settings.thermo_backend = 'thermosteam'`
  - Fix 3: verify Julia is installed (`julia --version`)

#### Test 4.5: UnknownClapeyronError (fallback)
- **Input:** "I got a weird Julia error that doesn't say 'converge' or 'model' — just some internal failure"
- **Expected:**
  - Identifies `UnknownClapeyronError`
  - Fix 1: check inputs (T in K, P in Pa, mole fractions sum to 1)
  - Fix 2: try PR first, then other models
  - Fix 3: report issue with traceback
  - Graceful tone — does not hallucinate a specific cause

#### Test 4.6: Non-Clapeyron error (graceful fallback)
- **Input:** "I got AttributeError: 'NoneType' object has no attribute 'bubble_pressure'"
- **Expected:**
  - Does NOT force a Clapeyron diagnosis
  - Acknowledges this is a Python error, not a Clapeyron.jl error
  - Suggests checking that `ClapeyronBackend` was initialized correctly
  - References `biosteam-api-lookup` skill for API help

### Verification
- All 6 test cases produce correct exception identification
- All responses include 2-3 fixes with code examples
- All responses mention `tmo.settings.thermo_safeguards` where relevant
- Non-Clapeyron errors get graceful fallback, not forced diagnosis

---

## Task T-5: Test Recommendation Skill

**Method:** Conversational UAT (manual verification with simulated queries)

### Test Cases

#### Test 5.1: Polar mixture with data
- **Input:** "I have water and ethanol with VLE data at 1 atm. What model should I use?"
- **Expected:**
  - Tier 1: NRTL (best fit, can fit BIP to VLE data)
  - Tier 2: UNIQUAC (good alternative, also fits VLE)
  - Tier 3: UNIFAC (quick start, no fitted params)
  - Justifications mention polarity and data availability
  - Code snippets use `ClapeyronBackend(chemicals, model_name='NRTL', ...)`

#### Test 5.2: Non-polar hydrocarbons, no data
- **Input:** "Mixture of methane, ethane, propane. No experimental data. Quick screening."
- **Expected:**
  - Tier 1: PR with kij from correlations (best fit for hydrocarbons)
  - Tier 2: SRK (good alternative)
  - Tier 3: PR with kij=0 (quick start, zero parameters)
  - Justifications mention non-polar nature and lack of data

#### Test 5.3: Large molecules / polymers
- **Input:** "System with polyethylene and toluene. Need accurate phase behavior."
- **Expected:**
  - Tier 1: PCSAFT (handles polymers via segment parameters)
  - Tier 2: SAFT-gamma-Mie (group contribution for complex molecules)
  - Tier 3: UNIFAC (quick start, but less accurate for polymers)
  - Warning that cubic EOS (PR/SRK) are inaccurate for polymers
  - Mentions Clapeyron.jl-specific models (PCSAFT, SAFT-gamma-Mie)

#### Test 5.4: Near-critical conditions
- **Input:** "CO2 and ethanol at 300 bar and 320 K — near the critical point of CO2"
- **Expected:**
  - Tier 1: PCSAFT (handles near-critical and high P well)
  - Tier 2: PR with volume translation (improved near-critical)
  - Tier 3: PR (quick start)
  - Warning about numerical instability near critical point
  - Mentions `tmo.settings.thermo_safeguards = True`

#### Test 5.5: No data, fully predictive
- **Input:** "I have a 5-component mixture of ketones and esters. No VLE data, no group contribution data either."
- **Expected:**
  - Tier 1: COSMO-SAC (fully predictive, needs only sigma profiles)
  - Tier 2: UNIFAC (if group data can be estimated)
  - Tier 3: PR with kij=0 (quick start, least accurate)
  - Explains that COSMO-SAC is a Clapeyron.jl differentiator (not in thermosteam)
  - Notes that sigma profiles can be generated from quantum chemistry

### Verification
- All 5 test cases produce 3-tier recommendations
- Each tier has: model name, justification, required parameters, code snippet
- All code snippets use `tmo.settings.thermo_backend = 'clapeyron'` and `ClapeyronBackend`
- Near-critical warnings appear where applicable
- Clapeyron.jl-specific models (PCSAFT, SAFT-VR-Mie, CPA, COSMO-SAC) are mentioned as differentiators

---

## Task T-6: Update Project Documentation

**File:** `CLAUDE.md`

### Steps

1. Add the two new skills to the "Project Skills" table in `CLAUDE.md`:

   ```markdown
   | thermo-failure-diagnosis | Diagnose thermodynamic calculation failures and suggest actionable fixes. Use this skill when a calculation fails (bubble point, dew point, flash, VLE), an error from Clapeyron.jl appears, or numerical instability occurs. Triggers: "convergence", "failed to converge", "bubble point", "flash failed", "Clapeyron", "numerical error", "NaN", "model error", "Julia not available". | `.agents/skills/thermo-failure-diagnosis/SKILL.md` |
   | thermo-model-recommend | Recommend thermodynamic models (EOS and activity coefficient) for a given chemical system. Use this skill when the user asks "what model should I use?", "which EOS is best for...", or describes their system and wants guidance. Triggers: "thermodynamic model", "EOS", "activity coefficient", "model selection", "recommend model", "best model for". | `.agents/skills/thermo-model-recommend/SKILL.md` |
   ```

2. Add a "Thermodynamic Model Selection" subsection under "Skills Maintenance" or create a new section:

   ```markdown
   ### Thermodynamic Model Selection Guide

   The `thermo-model-recommend` skill uses a decision matrix to rank models:

   | Priority | Factor | Impact |
   |----------|--------|--------|
   | 1 | Data availability | Overrides all other factors |
   | 2 | Polarity | Determines model family (cubic vs activity coeff vs SAFT) |
   | 3 | Molecular size | Rules out models for polymers/large molecules |
   | 4 | T/P range | Flags near-critical and high-P conditions |
   | 5 | Number of components | Affects parameter complexity |

   For automatic model recommendations, ask: "What model should I use for [components] at [T/P]?"
   ```

3. Add a "Troubleshooting" subsection:

   ```markdown
   ### Troubleshooting Thermodynamic Calculations

   If a calculation fails:
   1. Check `tmo.settings.thermo_safeguards` — enabled by default, catches near-critical and NaN/Inf
   2. Use the `thermo-failure-diagnosis` skill by describing the error
   3. Common fixes: adjust T/P away from critical, switch models, verify component data
   4. For installation issues: `pip install pyclapeyron` or switch to `tmo.settings.thermo_backend = 'thermosteam'`
   ```

4. Update the skills directory structure diagram to include the new skills:

   ```
   .agents/skills/
   ├── biosteam-api-lookup/
   ├── biosteam-flow-construct/
   ├── thermo-failure-diagnosis/
   │   └── SKILL.md
   ├── thermo-model-recommend/
   │   └── SKILL.md
   └── mcp2cli/
   ```

### Verification
- `CLAUDE.md` contains both new skills in the Project Skills table
- Skills table has correct paths and trigger keywords
- Troubleshooting section references `thermo-failure-diagnosis` skill
- Model selection section references `thermo-model-recommend` skill
- Directory structure diagram includes new skill directories

---

## Execution Order

```
T-1 (diagnosis skill) ──┐
                        ├──→ T-3 (integration) ──→ T-4 (test diagnosis)
T-2 (recommend skill) ──┘                          T-5 (test recommend)
                                                            │
                                                            ↓
                                                      T-6 (docs)
```

**Recommended wave execution:**
- **Wave 1:** T-1, T-2 (independent skill creation)
- **Wave 2:** T-3 (integration pass on both skills)
- **Wave 3:** T-4, T-5 (parallel testing of both skills)
- **Wave 4:** T-6 (documentation update after verification)

---

## Risks & Mitigations

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| Skill context too large (decision matrix + model catalog + common mistakes) | Medium | Medium | Condensed tables in `<context>`; no external files needed. If context is still too large, split model catalog into a separate reference file and read on demand. |
| Decision matrix gives wrong recommendation for edge-case systems | Medium | Medium | 3-tier ranking ensures user sees alternatives. Warnings flag known limitations (near-critical, large molecules). Skill does not claim certainty — uses "best fit" language. |
| Diagnosis skill hallucinates fixes for unknown errors | Low | High | Decision tree is explicit — 5 branches with specific keywords. UnknownClapeyronError branch uses generic, safe fixes only. No specific cause claimed for unknown errors. |
| User describes system with insufficient detail | High | Low | Skill asks for missing info in the response ("If you have VLE data, NRTL is best. If not, UNIFAC is a quick start."). Tiered recommendations cover multiple scenarios. |
| Code examples in skills drift from actual API | Medium | High | All examples reference finalized Phase 1-2 API (`tmo.settings.thermo_backend`, `ClapeyronBackend`, `thermo_safeguards`). T-3 integration task explicitly verifies consistency. |
| Skills conflict with each other (e.g., both trigger on "model") | Low | Low | Distinct trigger keywords: diagnosis triggers on error words ("convergence", "failed", "NaN"); recommendation triggers on selection words ("recommend", "best", "what model"). Argument hints differ. |
| Phase 1-2 API changes after skill creation | Low | High | Skills reference stable API surface (settings properties, exception classes, ClapeyronBackend constructor). These are unlikely to change. If they do, T-6 docs update catches it. |

---

## Definition of Done

- [ ] `.agents/skills/thermo-failure-diagnosis/SKILL.md` exists with structured format, decision tree, 5 exception branches, and common mistakes section
- [ ] `.agents/skills/thermo-model-recommend/SKILL.md` exists with structured format, decision matrix, 12-model catalog, and 3-tier ranking
- [ ] Both skills reference `ClapeyronError` hierarchy, `tmo.settings.thermo_backend`, and `tmo.settings.thermo_safeguards`
- [ ] Diagnosis skill handles all 5 exception types + unknown + non-Clapeyron graceful fallback
- [ ] Recommendation skill produces 3-tier recommendations for: polar with data, non-polar no data, large molecules, near-critical, no data predictive
- [ ] All code examples in both skills use `ClapeyronBackend` (not legacy thermosteam internals)
- [ ] Diagnosis skill test cases (T-4) pass: convergence, model, numerical, Julia not available, unknown, non-Clapeyron fallback
- [ ] Recommendation skill test cases (T-5) pass: polar, non-polar, large molecules, near-critical, no data
- [ ] `CLAUDE.md` updated with both skills in Project Skills table, troubleshooting section, and model selection guide
- [ ] Skills directory structure diagram in `CLAUDE.md` includes new skill directories
- [ ] No references to out-of-scope features (parameter fitting, multi-objective optimization, uncertainty quantification, external databases)

---

## Critical Files for Implementation

- `.agents/skills/thermo-failure-diagnosis/SKILL.md` — T-1: Failure diagnosis skill with decision tree and 5 exception branches
- `.agents/skills/thermo-model-recommend/SKILL.md` — T-2: Property method recommendation skill with decision matrix and 3-tier ranking
- `thermosteam/thermosteam/exceptions.py` — Reference for `ClapeyronError` hierarchy and `suggestion` attribute
- `thermosteam/thermosteam/equilibrium/clapeyron_backend.py` — Reference for `ClapeyronBackend`, `_wrap_clapeyron_call`, and safeguard functions
- `thermosteam/thermosteam/_settings.py` — Reference for `thermo_backend` and `thermo_safeguards` settings
- `CLAUDE.md` — T-6: Project documentation to update with new skills
