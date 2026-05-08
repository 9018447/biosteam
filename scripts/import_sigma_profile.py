#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Parse COSMO sigma-profile .out files and import into the user database.

.out format (51 rows, space-separated columns):
    sigma   total   HB   HB-OH   HB-OT

Profile mapping:
    Pnhb = total - HB-OH - HB-OT   (non-hydrogen-bonding)
    POH  = HB-OH                     (OH hydrogen-bonding)
    POT  = HB-OT                     (OT hydrogen-bonding)

Usage:
    # Interactive (prompts for A, V):
    python scripts/import_sigma_profile.py ethylene_glycol eg.out

    # With A, V from command line:
    python scripts/import_sigma_profile.py ethylene_glycol eg.out --A 110.0 --V 85.0

    # Batch import all .out files in a directory:
    python scripts/import_sigma_profile.py --batch ./profiles/
"""
import argparse
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from thermosteam.equilibrium.fast_sigma import (
    add_cosmo_profile,
    NUM_SIGMA_POINTS,
)


def parse_out_file(path):
    """Parse a COSMO sigma-profile .out file.

    Returns
    -------
    tuple of (list, list, list, list)
        (sigma_values, total, hb_oh, hb_ot) each with NUM_SIGMA_POINTS elements.
    """
    lines = Path(path).read_text().strip().split('\n')

    sigma_values = []
    total = []
    hb_oh = []
    hb_ot = []

    for line in lines:
        parts = line.strip().split()
        if len(parts) < 5:
            continue
        try:
            s = float(parts[0])
            t = float(parts[1])
            # parts[2] = HB (unused, we use HB-OH and HB-OT directly)
            oh = float(parts[3])
            ot = float(parts[4])
        except ValueError:
            continue
        sigma_values.append(s)
        total.append(t)
        hb_oh.append(oh)
        hb_ot.append(ot)

    if len(sigma_values) != NUM_SIGMA_POINTS:
        raise ValueError(
            f"Expected {NUM_SIGMA_POINTS} data rows, got {len(sigma_values)} in {path}"
        )

    return sigma_values, total, hb_oh, hb_ot


def compute_profiles(total, hb_oh, hb_ot):
    """Compute Pnhb, POH, POT from raw columns.

    Pnhb = total - HB-OH - HB-OT
    POH  = HB-OH
    POT  = HB-OT
    """
    pnhb = [t - oh - ot for t, oh, ot in zip(total, hb_oh, hb_ot)]
    poh = list(hb_oh)
    pot = list(hb_ot)
    return pnhb, poh, pot


def import_profile(name, out_path, A, V):
    """Parse .out file and save to user database."""
    sigma, total, hb_oh, hb_ot = parse_out_file(out_path)
    pnhb, poh, pot = compute_profiles(total, hb_oh, hb_ot)
    add_cosmo_profile(name, A=A, V=V, Pnhb=pnhb, POH=poh, POT=pot)
    print(f"  Imported '{name}' (A={A}, V={V}, {len(pnhb)} points)")


def parse_out_name(out_path):
    """Derive species name from .out filename (stem, underscores to spaces)."""
    return Path(out_path).stem.replace('_', ' ')


def main():
    parser = argparse.ArgumentParser(
        description="Import COSMO sigma profiles from .out files into user database"
    )
    parser.add_argument('name', nargs='?', help='Species name (e.g. "ethylene glycol")')
    parser.add_argument('out_file', nargs='?', help='Path to .out file')
    parser.add_argument('--A', type=float, help='COSMO surface area [A^2]')
    parser.add_argument('--V', type=float, help='COSMO volume [A^3]')
    parser.add_argument('--batch', type=str, help='Directory of .out files (name from filename)')
    args = parser.parse_args()

    if args.batch:
        # Batch mode: import all .out files in directory
        batch_dir = Path(args.batch)
        out_files = sorted(batch_dir.glob('*.out'))
        if not out_files:
            print(f"No .out files found in {batch_dir}")
            sys.exit(1)
        for out_path in out_files:
            name = parse_out_name(out_path)
            A = args.A if args.A else float(input(f"  A for '{name}': "))
            V = args.V if args.V else float(input(f"  V for '{name}': "))
            import_profile(name, out_path, A, V)
        print(f"\nImported {len(out_files)} profiles.")
        return

    if not args.name or not args.out_file:
        parser.print_help()
        sys.exit(1)

    A = args.A if args.A else float(input(f"  COSMO Area A [A^2] for '{args.name}': "))
    V = args.V if args.V else float(input(f"  COSMO Volume V [A^3] for '{args.name}': "))
    import_profile(args.name, args.out_file, A, V)


if __name__ == '__main__':
    main()
