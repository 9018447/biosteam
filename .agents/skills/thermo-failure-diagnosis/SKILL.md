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

<objective>
Analyze thermodynamic calculation failures reported by the user, identify the
underlying exception type from the ClapeyronError hierarchy, and return a
clear diagnosis with 2-3 ranked fixes and minimal code examples. If the error
is not Clapeyron.jl-related, provide a graceful fallback that points the user
to the right resource.
</objective>

<execution_context>
- Exception hierarchy: `thermosteam/thermosteam/exceptions.py`
- Backend settings: `thermosteam/thermosteam/_settings.py`
- Related skill: `.agents/skills/biosteam-api-lookup/SKILL.md`
- Both skills use the finalized Phase 1-2 bridge API:
  - `tmo.settings.thermo_backend` (`'clapeyron'` | `'thermosteam'`)
  - `tmo.settings.thermo_safeguards` (`True` | `False`)
  - `from thermosteam.equilibrium import ClapeyronBackend`
</execution_context>

<context>
## Exception Hierarchy Reference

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

## Decision Tree: Error Type → Cause → Fixes

### Branch A: ClapeyronConvergenceError
- Likely causes:
  1. T/P too close to critical point (convergence is hardest near Tc/Pc)
  2. Poor initial guesses (especially for multi-component systems)
  3. Model choice inappropriate for the mixture (e.g., cubic EOS for highly non-ideal)
- Fixes (ranked):
  1. **Adjust T/P away from critical**: reduce T by 5-10 K or increase P by 10%
  2. **Switch model**: try an activity coefficient model (NRTL, UNIQUAC) for polar mixtures, or SAFT for associating fluids
  3. **Disable safeguards temporarily** to see the raw Julia error: `tmo.settings.thermo_safeguards = False`

### Branch B: ClapeyronModelError
- Likely causes:
  1. Component not in Clapeyron's built-in database
  2. Missing model-specific parameters (e.g., NRTL interaction parameters, COSMO-SAC sigma profiles)
  3. Model does not support the requested calculation type for these components
- Fixes (ranked):
  1. **Switch to a model with broader coverage**: UNIFAC (group contribution) or PR/SRK (cubic EOS)
  2. **Add missing data**: provide `userlocations` with critical properties or switch to thermosteam backend
  3. **Check component names**: ensure Clapeyron recognizes the chemical (use `chemical.common_name` or `chemical.iupac_name`)

### Branch C: ClapeyronNumericalError
- Likely causes:
  1. Near-critical conditions (T > 0.95*Tc or P > 0.95*Pc)
  2. Division by zero or singular matrix in iterative solver
  3. Missing critical properties (Tc, Pc) for one or more components
- Fixes (ranked):
  1. **Move away from critical point**: reduce T or P by at least 5% from Tc/Pc
  2. **Verify component data**: check that all chemicals have `Tc`, `Pc`, and `omega` defined
  3. **Enable/disable safeguards**: `tmo.settings.thermo_safeguards = True` (default) catches these early; disable only to debug

### Branch D: JuliaNotAvailableError
- Likely cause: pyclapeyron is not installed or Julia is not on PATH
- Fixes (ranked):
  1. **Install pyclapeyron**: `pip install pyclapeyron`
  2. **Switch to thermosteam backend**: `tmo.settings.thermo_backend = 'thermosteam'`
  3. **Verify Julia installation**: `julia --version` should work in your shell

### Branch E: UnknownClapeyronError (fallback)
- Likely cause: unclassified Julia exception — could be anything from a bug to an edge case
- Fixes (ranked):
  1. **Check inputs**: verify T is in Kelvin, P is in Pa, mole fractions sum to 1
  2. **Try a different model**: simplest first (PR, then SRK, then activity coefficients)
  3. **Report the issue**: include the full traceback and the code that triggered it

## Common Mistakes Reference

| Mistake | Symptom | Fix |
|---------|---------|-----|
| Temperature in Celsius | Very wrong results or convergence failure | Use Kelvin: `T = 25 + 273.15` |
| Forgot `chemicals.compile()` | `UndefinedChemical` or empty properties | Call `chemicals.compile()` before `set_thermo` |
| Missing `tmo.settings.set_thermo()` | `raise_no_thermo_error` | Call `tmo.settings.set_thermo(chemicals)` |
| Mole fractions don't sum to 1 | Wrong phase split or convergence failure | Normalize: `z = z / z.sum()` |
| Using `thermo_backend='clapeyron'` without pyclapeyron | `JuliaNotAvailableError` | Install pyclapeyron or switch backend |
| Pressure in atm instead of Pa | Orders-of-magnitude error | Use Pa: `P = 1 * 101325` |
</context>

<process>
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

### Code Snippet Templates

**Switch backend / enable safeguards:**
```python
import thermosteam as tmo

# Use Clapeyron.jl backend
tmo.settings.thermo_backend = 'clapeyron'

# Enable safeguards (default)
tmo.settings.thermo_safeguards = True
```

**Adjust T/P away from critical:**
```python
# If water Tc = 647.1 K, stay below ~620 K for robust convergence
T = 620.0  # K
P = 1.1 * 101325  # Pa, 10% above reference pressure
```

**Switch model:**
```python
from thermosteam.equilibrium import ClapeyronBackend

# Try UNIFAC for polar mixtures without fitted parameters
backend = ClapeyronBackend(chemicals, model_name='UNIFAC')

# Or NRTL if you have BIP data
backend = ClapeyronBackend(chemicals, model_name='NRTL',
                           model_kwargs={'alpha': [[0.0, 0.2], [0.2, 0.0]],
                                         'tau': [[0.0, 0.5], [0.8, 0.0]]})
```

**Verify component data:**
```python
for chem in chemicals:
    print(chem.ID, chem.Tc, chem.Pc, chem.omega)
```

**Install / verify Julia:**
```bash
pip install pyclapeyron
julia --version
```
</process>
