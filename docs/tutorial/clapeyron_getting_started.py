# -*- coding: utf-8 -*-
"""
Getting Started with Clapeyron.jl in BioSTEAM
=============================================

This example shows how to run a VLE flash calculation using the
Clapeyron.jl thermodynamic backend in under 10 minutes.

Requirements:
  - biosteam + thermosteam (pip install biosteam)
  - pyclapeyron (pip install pyclapeyron)

For full Clapeyron.jl setup instructions, see:
  https://biosteam.readthedocs.io/en/latest/tutorial/Thermodynamic_engine.html
"""

import thermosteam as tmo

# ------------------------------------------------------------------
# Step 1: Set the thermodynamic backend
# ------------------------------------------------------------------
# 'clapeyron' uses Clapeyron.jl (default since Phase 1)
# 'thermosteam' uses the legacy thermo package
tmo.settings.thermo_backend = 'clapeyron'

# ------------------------------------------------------------------
# Step 2: Define chemicals
# ------------------------------------------------------------------
# Use standard chemical names (lookups via PubChem/CAS)
chemicals = tmo.Chemicals(['Water', 'Ethanol'])
chemicals.compile()  # Required before use in Thermo

# ------------------------------------------------------------------
# Step 3: Create a Thermo property package
# ------------------------------------------------------------------
# Default model is PR (cubic EOS) for fugacity + ideal gas
tmo.settings.thermo_safeguards = True  # Enable numerical safeguards
thermo = tmo.Thermo(chemicals)
print("Thermo package created:")
print(f"  Chemicals: {[c.ID for c in thermo.chemicals]}")

# ------------------------------------------------------------------
# Step 4: Set as default for subsequent Stream creation
# ------------------------------------------------------------------
tmo.settings.set_thermo(thermo)

# ------------------------------------------------------------------
# Step 5: Create a Stream and run VLE flash
# ------------------------------------------------------------------
# 50/50 Water-Ethanol mixture at 351 K, 1 atm
stream = tmo.Stream('mixture', Water=50, Ethanol=50, T=351, P=101325)
print("\n--- Before VLE ---")
stream.show()

# Run isothermal-isobaric VLE flash
stream.vle(T=351, P=101325)

print("\n--- After VLE ---")
stream.show()

# ------------------------------------------------------------------
# Step 6: Inspect vapor and liquid compositions
# ------------------------------------------------------------------
vapor = stream['g']
liquid = stream['l']

print("\n--- Phase Compositions ---")
print(f"Vapor fraction: {stream.vapor_fraction:.3f}")
print(f"Vapor:   Water={vapor.imol['Water']:.2f}, Ethanol={vapor.imol['Ethanol']:.2f} mol/hr")
print(f"Liquid:  Water={liquid.imol['Water']:.2f}, Ethanol={liquid.imol['Ethanol']:.2f} mol/hr")

# ------------------------------------------------------------------
# Step 7: Safeguards in action — near-critical warning
# ------------------------------------------------------------------
print("\n--- Safeguard demo ---")
# The safeguards flag conditions near the critical point:
# T > 0.95 * Tc or P > 0.95 * Pc for any component.
# Uncomment the line below to see a safeguard-raised error:
#
#   stream2 = tmo.Stream('hot', Water=50, Ethanol=50, T=620, P=101325)
#   stream2.vle(T=620, P=101325)   # T > 0.95*Tc(Water) → ClapeyronNumericalError

# Advanced users can disable safeguards if needed:
# tmo.settings.thermo_safeguards = False

# ------------------------------------------------------------------
# Step 8: Compare with legacy backend (optional)
# ------------------------------------------------------------------
print("\n--- Comparison with thermosteam backend ---")
tmo.settings.thermo_backend = 'thermosteam'
thermo_ts = tmo.Thermo(chemicals)
tmo.settings.set_thermo(thermo_ts)

stream_ts = tmo.Stream('mixture_ts', Water=50, Ethanol=50, T=351, P=101325)
stream_ts.vle(T=351, P=101325)
print(f"thermosteam vapor fraction: {stream_ts.vapor_fraction:.3f}")
print(f"clapeyron vapor fraction:   {stream.vapor_fraction:.3f}")

# Restore default backend
tmo.settings.thermo_backend = 'clapeyron'
print("\nDone! You've run a Clapeyron.jl-powered VLE calculation in BioSTEAM.")
