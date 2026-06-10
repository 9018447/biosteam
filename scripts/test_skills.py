#!/usr/bin/env python3
"""Run BioSTEAM skill self-tests.

Usage:
    python scripts/test_skills.py          # full verbose run
    python scripts/test_skills.py --quick  # stop on first failure
    python scripts/test_skills.py --quiet  # less output
    python scripts/test_skills.py -k structure  # filter tests
"""
import argparse
import subprocess
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(
        description="Run BioSTEAM skill self-tests"
    )
    parser.add_argument(
        '--quick', '-x',
        action='store_true',
        help='Stop on first failure',
    )
    parser.add_argument(
        '--quiet', '-q',
        action='store_true',
        help='Omit verbose output',
    )
    parser.add_argument(
        '--pattern', '-k',
        default=None,
        help='Filter tests by expression (passed to pytest -k)',
    )
    args = parser.parse_args()

    # Resolve paths relative to this script
    script_dir = Path(__file__).resolve().parent
    repo_root = script_dir.parent
    tests_dir = repo_root / '.agents' / 'skills' / 'tests'

    # Build pytest command
    cmd = [
        'pytest',
        str(tests_dir),
        '-o', 'addopts=',
        '-p', 'no:nbval',
        '-p', 'no:papis',
    ]

    if not args.quiet:
        cmd.append('-v')

    if args.quick:
        cmd.append('-x')

    if args.pattern:
        cmd.extend(['-k', args.pattern])

    print("Running BioSTEAM skill self-tests...")
    print(f"  Command: {' '.join(cmd)}")
    print()

    try:
        result = subprocess.run(cmd, cwd=str(repo_root))
    except FileNotFoundError:
        print("pytest is required. Install with: pip install pytest", file=sys.stderr)
        sys.exit(1)

    sys.exit(result.returncode)


if __name__ == '__main__':
    main()
