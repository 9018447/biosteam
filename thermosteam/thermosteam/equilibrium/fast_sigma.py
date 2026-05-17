# -*- coding: utf-8 -*-
"""
COSMO-SAC sigma-profile database for Clapeyron.jl.

Provides a user-editable JSON database (cosmosac_database.json)
for storing sigma profiles used by Clapeyron's COSMO-SAC models.

Usage::

    from thermosteam.equilibrium.fast_sigma import (
        estimate_sigma_profiles,
        write_cosmosac_csv,
        add_cosmo_profile,
        input_cosmo_profile,
    )

    # Lookup from user database
    profiles = estimate_sigma_profiles(chemicals)
    csv_path = write_cosmosac_csv(profiles)

    # Manual entry
    add_cosmo_profile('ethylene glycol', A=110.0, V=85.0,
        Pnhb=[0.0]*51, POH=[0.0]*51, POT=[0.0]*51)

    # Interactive input
    input_cosmo_profile('ethylene glycol')
"""
import json
import os
import tempfile
from pathlib import Path

USER_DB_PATH = Path(__file__).parent / 'cosmosac_database.json'
NUM_SIGMA_POINTS = 51


def estimate_sigma_profiles(chemicals):
    """Look up COSMO sigma profiles from the user database.

    Parameters
    ----------
    chemicals : list
        Chemical objects with ``.common_name`` or ``.ID`` attributes.

    Returns
    -------
    dict
        ``{'species_name': {'A': float, 'V': float, 'Pnhb': list, 'POH': list, 'POT': list}}``

    Raises
    ------
    KeyError
        If any chemical is not found in the user database.
    """
    user_db = _load_user_database()
    results = {}
    missing = []
    for chem in chemicals:
        name = (chem.common_name or chem.ID).lower()
        if name in user_db:
            results[name] = {k: v for k, v in user_db[name].items()
                            if not k.startswith('_')}
        else:
            missing.append(name)
    if missing:
        raise KeyError(
            f"以下组分在 cosmosac_database.json 中未找到: {missing}\n"
            f"请使用 add_cosmo_profile() 或 input_cosmo_profile() 添加。"
        )
    return results


def _load_user_database():
    """Load the user-editable COSMO-SAC sigma profile database.

    Returns
    -------
    dict
        ``{species_name: {'A': float, 'V': float, 'Pnhb': list, 'POH': list, 'POT': list}}``
        Returns empty dict if file does not exist.
    """
    if not USER_DB_PATH.exists():
        return {}
    with open(USER_DB_PATH, 'r') as f:
        data = json.load(f)
    return {k: v for k, v in data.items() if not k.startswith('_')}


def _save_to_user_database(name, profile):
    """Save a sigma profile entry to the user database.

    Parameters
    ----------
    name : str
        Species name (will be lowercased).
    profile : dict
        Must contain 'A', 'V', 'Pnhb', 'POH', 'POT'.
    """
    db = {}
    if USER_DB_PATH.exists():
        with open(USER_DB_PATH, 'r') as f:
            db = json.load(f)

    db[name.lower()] = {
        'A': float(profile['A']),
        'V': float(profile['V']),
        'Pnhb': [float(x) for x in profile['Pnhb']],
        'POH': [float(x) for x in profile['POH']],
        'POT': [float(x) for x in profile['POT']],
    }

    with open(USER_DB_PATH, 'w') as f:
        json.dump(db, f, indent=2)


def add_cosmo_profile(name, A, V, Pnhb, POH, POT):
    """Add a COSMO-SAC sigma profile to the user database.

    Parameters
    ----------
    name : str
        Species identifier (e.g. 'ethylene glycol').
    A : float
        COSMO surface area [A^2].
    V : float
        COSMO volume [A^3].
    Pnhb : list of float
        Non-hydrogen-bonding sigma profile (51 points).
    POH : list of float
        OH hydrogen-bonding sigma profile (51 points).
    POT : list of float
        OT hydrogen-bonding sigma profile (51 points).

    Examples
    --------
    >>> from thermosteam.equilibrium.fast_sigma import add_cosmo_profile
    >>> add_cosmo_profile('ethylene glycol', A=110.0, V=85.0,
    ...     Pnhb=[0.0]*51, POH=[0.0]*51, POT=[0.0]*51)
    """
    profile = {'A': A, 'V': V, 'Pnhb': Pnhb, 'POH': POH, 'POT': POT}
    _validate_profile(profile, name)
    _save_to_user_database(name, profile)


def input_cosmo_profile(name):
    """Interactively input COSMO-SAC sigma profile parameters.

    Prompts the user for A, V, and the three 51-point sigma profile vectors.
    Saves the result to the user database.

    Parameters
    ----------
    name : str
        Species identifier (e.g. 'ethylene glycol').

    Returns
    -------
    dict
        The saved profile with keys 'A', 'V', 'Pnhb', 'POH', 'POT'.
    """
    print(f"\n{'='*50}")
    print(f"COSMO-SAC sigma profile input: {name}")
    print(f"{'='*50}")
    print(f"Sigma grid: {NUM_SIGMA_POINTS} points from -0.025 to 0.025 e/A^2")
    print()

    A = float(input("  COSMO Area A [A^2]: "))
    V = float(input("  COSMO Volume V [A^3]: "))

    print(f"\n  Enter {NUM_SIGMA_POINTS} Pnhb values (space-separated):")
    Pnhb = [float(x) for x in input("  Pnhb: ").split()]

    print(f"\n  Enter {NUM_SIGMA_POINTS} POH values (space-separated):")
    POH = [float(x) for x in input("  POH: ").split()]

    print(f"\n  Enter {NUM_SIGMA_POINTS} POT values (space-separated):")
    POT = [float(x) for x in input("  POT: ").split()]

    profile = {'A': A, 'V': V, 'Pnhb': Pnhb, 'POH': POH, 'POT': POT}
    _validate_profile(profile, name)
    _save_to_user_database(name, profile)

    print(f"\n  Saved '{name}' to {USER_DB_PATH}")
    return profile


def _validate_profile(profile, name=''):
    """Validate a sigma profile has correct dimensions."""
    for key in ('Pnhb', 'POH', 'POT'):
        vals = profile[key]
        if len(vals) != NUM_SIGMA_POINTS:
            raise ValueError(
                f"{name}: {key} must have {NUM_SIGMA_POINTS} values, got {len(vals)}"
            )
    for key in ('A', 'V'):
        if profile[key] <= 0:
            raise ValueError(f"{name}: {key} must be positive, got {profile[key]}")


def write_cosmosac_csv(profiles, path=None):
    """Write sigma profiles to a Clapeyron-compatible CSV file.

    Output format matches Clapeyron.jl COSMOSAC10_like.csv:
    three separate columns for Pnhb, POH, POT sigma profiles.

    Parameters
    ----------
    profiles : dict
        Output of :func:`estimate_sigma_profiles`.
    path : str or None
        Output path. If None, writes to a temporary file.

    Returns
    -------
    str
        Path to the written CSV file.
    """
    if path is None:
        fd, path = tempfile.mkstemp(suffix='.csv', prefix='cosmosac_profiles_')
        os.close(fd)

    header = 'species,DIPPR Number,A,V,Pnhb,POH,POT,source'

    rows = [
        'Clapeyron Database File,,,,,,',
        'COSMOSAC Like Parameters,,,,,,',
        header,
    ]
    for species, data in profiles.items():
        pnhb_str = ' '.join(f'{v:.4E}' for v in data['Pnhb'])
        poh_str = ' '.join(f'{v:.4E}' for v in data['POH'])
        pot_str = ' '.join(f'{v:.4E}' for v in data['POT'])
        row = (f"{species},0,{data['A']:.4f},{data['V']:.4f},"
               f"{pnhb_str},{poh_str},{pot_str},user")
        rows.append(row)

    with open(path, 'w') as f:
        f.write('\n'.join(rows) + '\n')

    return path
