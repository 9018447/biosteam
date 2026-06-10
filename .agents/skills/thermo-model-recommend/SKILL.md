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

<objective>
Recommend a ranked list of thermodynamic models (EOS and activity coefficient)
for the user's chemical system based on polarity, molecular size, T/P range,
data availability, and number of components. Return a 3-tier recommendation
(Best fit / Good alternative / Quick start) with justifications, required
parameters, and runnable code snippets using the finalized Clapeyron.jl bridge API.
</objective>

<execution_context>
- Backend settings: `thermosteam/thermosteam/_settings.py`
- Bridge API: `thermosteam/thermosteam/equilibrium/clapeyron_backend.py`
- Related skill: `.agents/skills/thermo-failure-diagnosis/SKILL.md`
- All code examples use:
  - `tmo.settings.thermo_backend = 'clapeyron'`
  - `tmo.settings.thermo_safeguards = True`
  - `from thermosteam.equilibrium import ClapeyronBackend`
</execution_context>

<context>
## Model Catalog (12 Core Models)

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

## Decision Matrix

The matrix maps system characteristics to recommended models. Use these rules in priority order:

### Rule 1: Data availability (highest priority)
- Has VLE/LLE experimental data + fitted BIP → **NRTL** or **UNIQUAC** (Best fit)
- Has only group contribution data (UNIFAC groups) → **UNIFAC** or **DortmundUNIFAC** (Quick start)
- Has quantum chemistry sigma profiles → **COSMO-SAC** (Best fit, fully predictive)
- No data at all → **UNIFAC** (Quick start) or **PR/SRK** with kij=0 (Quick start)

### Rule 2: Polarity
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

### Rule 3: Molecular size
- Small molecules (MW < 100 g/mol): any cubic EOS or activity coefficient model works
- Medium molecules (100 < MW < 500 g/mol): **PR**, **PCSAFT**, **NRTL**
- Large molecules / polymers (MW > 500 g/mol): **PCSAFT**, **SAFT-gamma-Mie**
- Very large / biomolecules: **SAFT-gamma-Mie** (group contribution handles complexity)

### Rule 4: Temperature/Pressure range
- Subcritical, moderate P (< 50 bar): any model
- Near-critical (T > 0.9*Tc or P > 0.9*Pc): **PR** with volume translation or **PCSAFT**
- Supercritical (T > Tc): **PR**, **SRK**, or **PCSAFT** (cubic EOS are well-validated here)
- Very high P (> 200 bar): **PCSAFT** or **SAFT-VR-Mie** (cubic EOS less accurate)
- Low T (near triple point): check for solid formation; **PCSAFT** handles this better than cubic

### Rule 5: Number of components
- Binary: any model; activity coefficients shine with fitted BIP
- Ternary+: **UNIFAC** or **COSMO-SAC** (no combinatorial explosion of BIP)
- Many components (>5): **UNIFAC** or **PR** with kij=0 (simplicity wins)

## Code Snippet Templates

### Template A: Switch backend to Clapeyron
```python
import thermosteam as tmo

# Use Clapeyron.jl backend
tmo.settings.thermo_backend = 'clapeyron'

# Enable safeguards (default)
tmo.settings.thermo_safeguards = True
```

### Template B: Create a ClapeyronBackend with a specific model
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

### Template C: Run a calculation
```python
import numpy as np

z = np.array([0.5, 0.5])  # mole fractions
T = 350.0  # K

# Bubble point pressure
P, Vl, Vv, y = backend.bubble_pressure(T, z)
print(f"Bubble pressure: {P:.2f} Pa")
print(f"Vapor composition: {y}")
```

### Template D: Check model parameters
```python
# Before creating the backend, check what parameters a model needs
ClapeyronBackend.describe_params('NRTL')
```
</context>

<process>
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
   - If the calculation fails, use the `thermo-failure-diagnosis` skill for troubleshooting
   ```

### Response Examples

**Example 1 — Water + Ethanol with VLE data:**
```markdown
## Recommended Models for Water + Ethanol at 1 atm

### 1. Best Fit — NRTL
**Why:** NRTL is the standard for polar binary VLE when fitted BIPs are available.
**Needs:** BIP matrices `alpha` and `tau` regressed from experimental data.

```python
backend = ClapeyronBackend(chemicals, model_name='NRTL',
                           model_kwargs={'alpha': [[0.0, 0.2], [0.2, 0.0]],
                                         'tau': [[0.0, 0.5], [0.8, 0.0]]})
```

### 2. Good Alternative — UNIQUAC
**Why:** Similar accuracy to NRTL with a slightly different theoretical basis.
**Needs:** Surface-area (q) and volume (r) parameters plus BIP matrix `tau`.

### 3. Quick Start — UNIFAC
**Why:** No fitted parameters needed; group-contribution estimates are sufficient for screening.
**Needs:** UNIFAC group assignments (auto-generated by Clapeyron for common molecules).
```

**Example 2 — Hydrocarbons, no data:**
```markdown
## Recommended Models for Methane / Ethane / Propane

### 1. Best Fit — PR with kij from correlations
**Why:** Peng-Robinson is well-validated for non-polar hydrocarbons; kij correlations improve predictions without experimental data.
**Needs:** Tc, Pc, omega for each component; kij from correlations or literature.

### 2. Good Alternative — SRK
**Why:** Slightly simpler than PR with comparable accuracy for light hydrocarbons.
**Needs:** Tc, Pc, omega.

### 3. Quick Start — PR with kij=0
**Why:** Zero fitted parameters, fast, and reasonable for screening.
**Needs:** Tc, Pc, omega only.
```
</process>
