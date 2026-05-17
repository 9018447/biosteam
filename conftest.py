# -*- coding: utf-8 -*-
"""
Configuration for pytest to run with and without numba JIT compiled functions.
"""
import pytest
import os

def pytest_ignore_collect(path):
    path = str(path)
    if 'setup' in path:
        return True

def pytest_addoption(parser):
    parser.addoption(
        "--disable-numba", action="store", default="1", help="my option: 0 or 1"
    )

def pytest_configure(config):
    os.environ["NUMBA_DISABLE_JIT"] = config.getoption("--disable-numba")
    os.environ["DISABLE_PREFERENCES"] = "1"
    os.environ["FILTER_WARNINGS"] = "1"
    os.environ["PY_IGNORE_IMPORTMISMATCH"] = "1"

    # chemicals >= 1.3 renamed Hf->Hfg, S0->S0g, removed to_searchable_format
    import chemicals.reaction
    if not hasattr(chemicals.reaction, 'Hf'):
        chemicals.reaction.Hf = chemicals.reaction.Hfg
    if not hasattr(chemicals.reaction, 'S0'):
        chemicals.reaction.S0 = chemicals.reaction.S0g

    # Ensure thermosteam editable finder has priority over PathFinder
    # (worktree's thermosteam/ dir has no __init__.py, creating a namespace package)
    import sys
    try:
        import __editable___thermosteam_0_53_4_finder as _tm_finder
        if _tm_finder._EditableFinder in sys.meta_path:
            sys.meta_path.remove(_tm_finder._EditableFinder)
        sys.meta_path.insert(0, _tm_finder._EditableFinder)
    except ImportError:
        pass

# def pytest_collection_modifyitems(session, config, items):
#     """Modifies test items in place to ensure test modules run in a given order."""
#     for name in ('test_sugarcane', 'test_cornstover'):
#         for i in items:
#             if i.name == name:
#                 items.remove(i)
#                 items.insert(0, i)
#                 break
    