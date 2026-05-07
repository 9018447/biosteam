# -*- coding: utf-8 -*-
"""
Ethanol-Water Distillation using COSMO-SAC (via FastSigma + Clapeyron backend).

This example demonstrates:
  1. FastSigma sigma-profile estimation for water and ethanol
  2. COSMO-SAC activity coefficients via Clapeyron.jl backend
  3. VLE calculations and distillation column design

Requirements:
  - pyclapeyron (pip install pyclapeyron)
  - AMS SCM FastSigma (fast_sigma on PATH)
  - biosteam + thermosteam (editable install from this worktree)
"""
import thermosteam as tmo
import biosteam as bst

# === Step 1: Create chemicals ===
chemicals = tmo.Chemicals(['water', 'ethanol'])
chemicals.compile()

# === Step 2: Create Thermo with COSMO-SAC default ===
# Default: COSMO-SAC via Clapeyron backend + ideal gas EOS
# FastSigma estimates sigma profiles from SMILES
thermo = tmo.Thermo(chemicals)
print("Thermodynamic property package:")
thermo.show()

# === Step 3: Set as default ===
tmo.settings.set_thermo(thermo)

# === Step 4: Create feed stream ===
# 100 kmol/hr of 10 mol% ethanol in water
feed = tmo.Stream('feed', Water=90, Ethanol=10, T=350, P=101325)
feed.show()

# === Step 5: VLE demonstration ===
print("\n--- VLE at T=351 K, P=101325 Pa ---")
stream_vle = tmo.Stream('vle_test', Water=50, Ethanol=50, T=351, P=101325)
stream_vle.vle(T=351, P=101325)
stream_vle.show()

# === Step 6: Distillation column ===
print("\n--- Distillation Column (Shortcut) ---")
# Ethanol-water distillation using Fenske-Underwood-Gilliland shortcut
# Feed: 10 mol% ethanol
# Distillate: ~80 mol% ethanol
# Bottoms: ~1 mol% ethanol

D1 = bst.ShortcutColumn(
    'D1',
    ins=feed,
    outs=('distillate', 'bottoms'),
    LHK=('Ethanol', 'Water'),
    Lr=0.99,   # Light key recovery in distillate
    Hr=0.01,   # Heavy key recovery in distillate
    k=2,       # Condenser type (0=partial, 1=total, 2=partial-vapor)
    P=101325,  # Operating pressure [Pa]
)

# Simulate
D1.simulate()
D1.show()

# === Step 7: Results ===
print("\n--- Results ---")
distillate = D1.outs[0]
bottoms = D1.outs[1]

print(f"Distillate: T={distillate.T:.1f} K, P={distillate.P:.0f} Pa")
distillate.show()
print(f"Bottoms: T={bottoms.T:.1f} K, P={bottoms.P:.0f} Pa")
bottoms.show()

# === Step 8: COSMO-SAC specific info ===
print("\n--- COSMO-SAC Backend Info ---")
print(f"Clapeyron backend: {thermo._clapeyron_backend}")
if thermo._clapeyron_backend:
    print(f"Model name: {thermo._clapeyron_backend.model_name}")
    print(f"Chemicals: {[c.ID for c in thermo._clapeyron_backend.chemicals]}")
