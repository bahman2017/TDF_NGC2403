"""Structural smoke validation for TDF_NGC2403.

Checks repository structure and, when present, Stage 1 ingestion artifacts.
Does not require network access.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

REQUIRED_DIRS = [
    "docs",
    "data/raw",
    "data/raw/sparc",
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
    "src/data_ingestion/sparc_loader.py",
    "src/data_ingestion/ngc2403_ingest.py",
    "src/data_ingestion/schemas.py",
    "src/data_ingestion/provenance.py",
    "src/data_ingestion/__main__.py",
    "src/validation/smoke_validate.py",
    "tests/test_smoke.py",
    "tests/test_sparc_loader.py",
    "tests/test_ngc2403_ingestion.py",
    "data/raw/sparc/README.md",
]

REQUIRED_GITKEEP = [
    "data/raw/.gitkeep",
    "data/raw/sparc/.gitkeep",
    "data/processed/.gitkeep",
    "outputs/figures/.gitkeep",
    "outputs/tables/.gitkeep",
    "outputs/reports/.gitkeep",
]

STAGE1_OUTPUTS = [
    "data/processed/ngc2403_radial.csv",
    "data/processed/ngc2403_metadata.json",
    "data/processed/ngc2403_ingestion_manifest.json",
    "outputs/reports/ngc2403_data_ingestion_report.md",
    "outputs/tables/ngc2403_data_preview.csv",
]

INGESTION_COMMAND = "python -m src.data_ingestion --config configs/ngc2403_radial.yaml"


def check_structure(repo_root: Path | None = None) -> list[str]:
    """Return error messages for missing bootstrap structure."""
    root = repo_root or REPO_ROOT
    errors: list[str] = []

    for rel in REQUIRED_DIRS:
        if not (root / rel).is_dir():
            errors.append(f"Missing directory: {rel}")

    for rel in REQUIRED_FILES:
        if not (root / rel).is_file():
            errors.append(f"Missing file: {rel}")

    for rel in REQUIRED_GITKEEP:
        if not (root / rel).is_file():
            errors.append(f"Missing .gitkeep: {rel}")

    return errors


def check_stage1_outputs(repo_root: Path | None = None) -> tuple[list[str], list[str]]:
    """Return (errors, warnings) for Stage 1 ingestion artifacts."""
    root = repo_root or REPO_ROOT
    errors: list[str] = []
    warnings: list[str] = []

    missing = [rel for rel in STAGE1_OUTPUTS if not (root / rel).is_file()]
    if missing:
        warnings.append(
            "Stage 1 ingestion outputs not found. Run:\n"
            f"    {INGESTION_COMMAND}\n"
            "  Missing:"
        )
        for rel in missing:
            warnings.append(f"    - {rel}")
        return errors, warnings

    csv_path = root / STAGE1_OUTPUTS[0]
    with csv_path.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        errors.append(f"{STAGE1_OUTPUTS[0]} has no data rows")

    meta_path = root / STAGE1_OUTPUTS[1]
    with meta_path.open(encoding="utf-8") as fh:
        meta = json.load(fh)
    if meta.get("galaxy_id") != "NGC2403":
        errors.append("metadata galaxy_id is not NGC2403")

    return errors, warnings


def run_validation(
    repo_root: Path | None = None,
    *,
    require_stage1: bool = True,
) -> tuple[bool, list[str], list[str]]:
    """Run all checks. Returns (ok, errors, warnings)."""
    root = repo_root or REPO_ROOT
    errors = check_structure(root)
    warnings: list[str] = []

    if not errors:
        stage_errors, stage_warnings = check_stage1_outputs(root)
        warnings.extend(stage_warnings)
        if require_stage1 and stage_warnings:
            errors.append(
                "Stage 1 outputs missing. "
                f"Run: {INGESTION_COMMAND}"
            )
        errors.extend(stage_errors)

    return (len(errors) == 0, errors, warnings)


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="TDF_NGC2403 smoke validation")
    parser.add_argument(
        "--structure-only",
        action="store_true",
        help="Check repository structure only (skip Stage 1 output checks)",
    )
    args = parser.parse_args(argv)

    ok, errors, warnings = run_validation(require_stage1=not args.structure_only)

    for msg in warnings:
        print(f"NOTE: {msg}")

    if errors:
        print("Smoke validation FAILED:", file=sys.stderr)
        for msg in errors:
            print(f"  - {msg}", file=sys.stderr)
        return 1

    if warnings and args.structure_only:
        print("Smoke validation PASSED: repository structure OK (Stage 1 outputs not checked).")
    elif warnings:
        print("Smoke validation PASSED: repository structure OK.")
    else:
        print("Smoke validation PASSED: repository structure and Stage 1 outputs OK.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
