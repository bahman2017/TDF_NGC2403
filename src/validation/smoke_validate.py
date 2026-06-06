"""Structural smoke validation for TDF_NGC2403 bootstrap (Stage 0).

Checks that required directories, config files, and documentation exist.
Does not run scientific computations or require external data.
"""

from __future__ import annotations

import sys
from pathlib import Path

# Repository root: src/validation/smoke_validate.py -> parents[2]
REPO_ROOT = Path(__file__).resolve().parents[2]

REQUIRED_DIRS = [
    "docs",
    "data/raw",
    "data/processed",
    "src/data_ingestion",
    "src/models",
    "src/fitting",
    "src/tau_reconstruction",
    "src/tau_map_2d",
    "src/lensing_prediction",
    "src/plotting",
    "src/validation",
    "configs",
    "outputs/figures",
    "outputs/tables",
    "outputs/reports",
    "tests",
]

REQUIRED_FILES = [
    "README.md",
    "pyproject.toml",
    ".gitignore",
    "docs/project_plan.md",
    "docs/theory_summary.md",
    "docs/data_sources.md",
    "docs/assumptions.md",
    "docs/limitations.md",
    "docs/paper_notes.md",
    "docs/ngc2403_target_profile.md",
    "configs/ngc2403_radial.yaml",
    "configs/ngc2403_tau_map_2d.yaml",
    "configs/ngc2403_lensing_prediction.yaml",
    "src/__init__.py",
    "src/validation/smoke_validate.py",
    "tests/test_smoke.py",
]

REQUIRED_GITKEEP = [
    "data/raw/.gitkeep",
    "data/processed/.gitkeep",
    "outputs/figures/.gitkeep",
    "outputs/tables/.gitkeep",
    "outputs/reports/.gitkeep",
]


def check_structure(repo_root: Path | None = None) -> list[str]:
    """Return a list of error messages; empty list means all checks passed."""
    root = repo_root or REPO_ROOT
    errors: list[str] = []

    for rel in REQUIRED_DIRS:
        path = root / rel
        if not path.is_dir():
            errors.append(f"Missing directory: {rel}")

    for rel in REQUIRED_FILES:
        path = root / rel
        if not path.is_file():
            errors.append(f"Missing file: {rel}")

    for rel in REQUIRED_GITKEEP:
        path = root / rel
        if not path.is_file():
            errors.append(f"Missing .gitkeep: {rel}")

    return errors


def main() -> int:
    errors = check_structure()
    if errors:
        print("Smoke validation FAILED:", file=sys.stderr)
        for msg in errors:
            print(f"  - {msg}", file=sys.stderr)
        return 1

    print("Smoke validation PASSED: repository structure OK.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
