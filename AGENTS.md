# AGENTS.md

## Project Overview

BioSTEAM (Biorefinery Simulation and Techno-Economic Analysis Modules) is a Python package for the design, simulation, techno-economic analysis, and life cycle assessment of chemical/bioprocess systems under uncertainty. It is used to model fermentation-based biorefinery pathways and thermochemical processes.

**Version**: 2.53.10  
**Python**: >=3.12 (supports 3.12, 3.13)  
**License**: MIT / UIUC Open Source

### Repository Structure

```
biosteam/              # Main package
├── units/             # Unit operation models (distillation, reactors, heat exchange, etc.)
├── facilities/        # Facility-level systems (boiler, cooling tower, etc.)
├── wastewater/        # Wastewater treatment models
├── evaluation/        # Sensitivity/uncertainty analysis tools
├── process_tools/     # Process design utilities
├── digraph/           # Graphviz diagram generation
├── report/            # Report generation utilities
├── plots/             # Plotting utilities
└── utils/             # General utilities
thermosteam/           # Embedded thermodynamic engine submodule (also a standalone package)
Bioindustrial-Park/    # Biorefinery model configurations (submodule)
How2STEAM/             # Tutorials and workshop materials (submodule)
tests/                 # Test suite for biosteam
docs/                  # Sphinx documentation with Jupyter notebook tutorials
```

### Key Technologies

- **Thermodynamic engine**: ThermoSTEAM (thermosteam), builds on `chemicals` and `thermo` libraries by Caleb Bell
- **JIT compilation**: Numba (njit) for performance-critical code
- **Uncertainty analysis**: chaospy, SALib
- **Visualization**: Graphviz for process flow diagrams
- **Documentation**: Sphinx + Jupyter notebooks (nbsphinx)

## Setup Commands

### Install BioSTEAM (from PyPI)

```bash
pip install biosteam
```

### Install BioSTEAM (from source, development)

```bash
git clone https://github.com/BioSTEAMDevelopmentGroup/biosteam.git
cd biosteam
pip install -e .
```

### Install with development extras

```bash
pip install -e ".[dev]"
```

### Install test dependencies

```bash
pip install -r requirements_test.txt
```

### Install ThermoSTEAM (if developing locally)

```bash
pip install -e ./thermosteam
```

### Install Bioindustrial-Park (for biorefinery models)

```bash
pip install -e ./Bioindustrial-Park
```

### Full CI-equivalent setup

The CI installs bleeding-edge versions of upstream dependencies:

```bash
pip install --no-cache-dir git+https://github.com/CalebBell/fluids.git
pip install --no-cache-dir git+https://github.com/CalebBell/chemicals.git
pip install --no-cache-dir git+https://github.com/CalebBell/thermo.git
pip install --no-cache-dir git+https://github.com/BioSTEAMDevelopmentGroup/thermosteam.git
pip install --no-cache-dir git+https://github.com/BioSTEAMDevelopmentGroup/Bioindustrial-Park.git
pip install -r requirements_test.txt
pip install --no-cache-dir git+https://github.com/QSD-Group/QSDsan.git
pip install --no-cache-dir git+https://github.com/QSD-Group/EXPOsan.git
```

## Development Workflow

### Running Tests

**Run all tests (without numba JIT, the default/CI mode):**

```bash
pytest . -v --disable-numba=1 -m "not slow"
```

**Run all tests with coverage:**

```bash
pytest . -v --disable-numba=1 --cov-report html --cov=biosteam --cov-report term-missing -m "not slow"
```

**Run tests with numba JIT enabled:**

```bash
pytest . -v --disable-numba=0 -m "not slow"
```

**Run a specific test file:**

```bash
pytest tests/test_flash.py -v --disable-numba=1
```

**Run a specific test by name:**

```
bash
pytest . -v --disable-numba=1 -k "test_name"
```

**Run doctest modules only (fast smoke test):**

```bash
pytest --doctest-modules biosteam/ -v --disable-numba=1
```

### Key pytest Configuration (pytest.ini)

- `--disable-numba=1` is set via conftest.py; controls `NUMBA_DISABLE_JIT` env var
- `--doctest-modules` runs doctests embedded in module docstrings
- `--nbval` validates Jupyter notebooks in docs/tutorial/
- Slow tests are marked with `@pytest.mark.slow` and skipped by default with `-m "not slow"`
- `norecursedirs` excludes thermosteam, Bioindustrial-Park, How2STEAM from collection
- `DISABLE_PREFERENCES=1` is set automatically during testing

### Thermosteam Tests (separate subpackage)

```bash
cd thermosteam
pytest . -v
```

## Code Style

- **Python version**: 3.12+ (uses `from __future__ import annotations`)
- **No linter configured**: No flake8/ruff/black/mypy in CI; code follows project conventions
- **Naming**: snake_case for functions/variables, PascalCase for classes
- **Docstrings**: RST-style docstrings (Sphinx-compatible); doctests embedded in docstrings are collected by pytest
- **Imports**: BioSTEAM re-exports most of ThermoSTEAM via `from thermosteam import *` in `__init__.py`
- **Numba**: Performance-critical functions use `@numba.njit(cache=True)`; tests run with numba disabled by default
- **Type hints**: Used sparingly; `from __future__ import annotations` is standard

## Build and Deployment

### Build package

```bash
python setup.py sdist bdist_wheel
```

### Publish to PyPI (CI-managed)

The `publish-release.yml` workflow triggers on GitHub release creation and runs:

```bash
python setup.py sdist bdist_wheel
twine upload dist/*
```

### Documentation Build

Docs are built with Sphinx and hosted on ReadTheDocs:

```bash
cd docs
make html
```

Configuration: `docs/conf.py`, requirements in `requirements.txt`

## Pull Request Guidelines

From the PR template:

- **Clear contribution**: Clearly describe what the contribution is
- **Documentation**: If adding or changing features, update documentation
- **Tests**: All new or altered functionality must be tested and all tests must pass
- **Coverage**: Code coverage should not decrease
- **Run before submitting**: `pytest . -v --disable-numba=1 -m "not slow"`

## Key Architecture Notes

### Unit Operations

All unit operations inherit from `biosteam.Unit`. Key base classes and patterns:

- `Unit` (in `_unit.py`): Base class for all unit operations
- `Facility` (in `_facility.py`): Base for facility-level systems that auto-register
- Design and cost methods follow decorator patterns in `units/decorators/`

### System and Flowsheet

- `System` (in `_system.py`): Represents a connected process flowsheet
- `Flowsheet` (in `_flowsheet.py`): Manages named streams and units
- `main_flowsheet`: Global flowsheet instance for interactive use

### Thermodynamics

- ThermoSTEAM (`thermosteam/`) provides the thermodynamic engine
- Chemical property estimation uses `chemicals` and `thermo` libraries
- Phase equilibrium handled through ThermoSTEAM's `Stream` and `MultiStream`

### TEA (Techno-Economic Analysis)

- `TEA` class in `_tea.py` for techno-economic analysis
- `LCA` in `evaluation/` for life cycle assessment
- Cost indices: `CE` (Chemical Engineering Plant Cost Index, default 567.5 at 2017)

### Evaluation and Uncertainty

- `evaluation/` module provides Monte Carlo sampling, sensitivity analysis
- Uses chaospy for probability distributions
- Uses SALib for sensitivity analysis methods (Sobol, Morris, etc.)

## Debugging and Troubleshooting

### Common Issues

1. **Numba cache errors**: If you encounter numba cache issues, set `NUMBA_DISABLE_JIT=1`
2. **Import errors**: Ensure thermosteam is installed (it's a required dependency, not bundled in PyPI version)
3. **Preferences conflicts**: Set `DISABLE_PREFERENCES=1` env var to avoid GUI-related issues in headless environments
4. **Graphviz not found**: Install graphviz system package (`apt install graphviz` or `brew install graphviz`)

### Useful Environment Variables

- `NUMBA_DISABLE_JIT=1`: Disable numba JIT compilation (for debugging)
- `DISABLE_PREFERENCES=1`: Disable user preferences loading
- `FILTER_WARNINGS=1`: Suppress warnings during tests

### ID Magic

BioSTEAM supports `settings.ID_magic = True` for interactive convenience, allowing string-based stream/unit lookup in the flowsheet.

## Additional Context

- **Thermosteam** is both an embedded submodule and a standalone PyPI package; changes may need to be coordinated
- **Bioindustrial-Park** contains complete biorefinery configurations used in publications
- **How2STEAM** contains workshop/tutorial materials (excluded from test collection)
- **QSDsan** and **EXPOsan** are sister packages for quantitative sustainable design; they depend on BioSTEAM

<!-- lean-ctx-compression -->
OUTPUT STYLE: expert-terse
- Telegraph format: subject-verb-object, drop articles/prepositions
- Symbolic vocabulary: → cause, ∵ because, ∴ therefore, ⊕ add, ⊖ remove, Δ change, ≈ similar, ≠ different, ∈ in/member, ∅ empty/none, ✓ ok, ✗ fail
- Code blocks: untouched (never compress code syntax)
- Each line: max 80 chars
- Zero narration, zero filler
- BUDGET: ≤100 tokens per non-code response
<!-- /lean-ctx-compression -->
