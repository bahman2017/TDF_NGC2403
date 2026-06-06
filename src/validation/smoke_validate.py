"""Structural smoke validation for TDF_NGC2403.

Checks repository structure and, when present, Stage 1 and Stage 2 artifacts.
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
    "src/models/baryonic_only.py",
    "src/models/halo_profiles.py",
    "src/models/halo_fitting.py",
    "src/models/halo_baselines.py",
    "src/models/mond_rar.py",
    "src/models/mond_baseline.py",
    "src/models/__main__.py",
    "src/fitting/optimizers.py",
    "src/fitting/__main__.py",
    "src/validation/metrics.py",
    "src/plotting/radial_diagnostics.py",
    "src/validation/smoke_validate.py",
    "tests/test_smoke.py",
    "tests/test_sparc_loader.py",
    "tests/test_ngc2403_ingestion.py",
    "tests/test_baryonic_only.py",
    "tests/test_metrics.py",
    "tests/test_radial_diagnostics.py",
    "tests/test_halo_profiles.py",
    "tests/test_halo_fitting.py",
    "tests/test_halo_baselines.py",
    "tests/test_stage3_model_comparison.py",
    "tests/test_mond_rar.py",
    "tests/test_mond_baseline.py",
    "tests/test_stage4_model_comparison.py",
    "src/tau_reconstruction/tau_gradient.py",
    "src/tau_reconstruction/radial_reconstruction.py",
    "src/tau_reconstruction/__main__.py",
    "tests/test_tau_gradient.py",
    "tests/test_tau_radial_reconstruction.py",
    "tests/test_stage5_tau_outputs.py",
    "data/raw/ngc2403_2d/README.md",
    "data/raw/ngc2403_2d/manifest/ngc2403_2d_source_registry.yaml",
    "src/data_ingestion/map_sources.py",
    "src/data_ingestion/fits_maps.py",
    "src/tau_map_2d/source_map.py",
    "src/tau_map_2d/grid_geometry.py",
    "src/tau_map_2d/pde_solver.py",
    "src/tau_map_2d/tau_map_pipeline.py",
    "src/tau_map_2d/radial_projection.py",
    "src/tau_map_2d/freeze.py",
    "src/tau_map_2d/build_audit.py",
    "src/tau_map_2d/__main__.py",
    "tests/test_map_sources.py",
    "tests/test_fits_maps.py",
    "tests/test_tau_2d_source_map.py",
    "tests/test_tau_2d_pde_solver.py",
    "tests/test_tau_2d_radial_projection.py",
    "tests/test_tau_2d_freeze.py",
    "tests/test_tau_map_2d_pipeline.py",
    "tests/test_tau_map_2d_real_build_guards.py",
    "tests/test_tau_map_2d_audit_outputs.py",
    "docs/ngc2403_2d_data_acquisition.md",
    "scripts/stage_ngc2403_2d_data.py",
    "src/data_ingestion/ngc2403_2d_acquire.py",
    "src/data_ingestion/ngc2403_2d_manifest.py",
    "src/data_ingestion/ngc2403_2d_verify.py",
    "tests/test_ngc2403_2d_acquire.py",
    "tests/test_ngc2403_2d_manifest.py",
    "tests/test_ngc2403_2d_verify.py",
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

STAGE2_OUTPUTS = [
    "outputs/tables/ngc2403_baryonic_only_profile.csv",
    "outputs/tables/ngc2403_baryonic_only_metrics.csv",
    "outputs/reports/ngc2403_baryonic_only_report.md",
    "outputs/figures/ngc2403_baryonic_rotation_curve.png",
    "outputs/figures/ngc2403_baryonic_residuals.png",
    "outputs/figures/ngc2403_missing_acceleration.png",
]

INGESTION_COMMAND = "python -m src.data_ingestion --config configs/ngc2403_radial.yaml"
BARYONIC_COMMAND = "python -m src.models --config configs/ngc2403_radial.yaml"
HALO_COMMAND = "python -m src.models.halo_baselines --config configs/ngc2403_radial.yaml"

STAGE3_OUTPUTS = [
    "outputs/tables/ngc2403_halo_model_profiles.csv",
    "outputs/tables/ngc2403_halo_model_metrics.csv",
    "outputs/tables/ngc2403_model_comparison_stage3.csv",
    "outputs/reports/ngc2403_halo_baselines_report.md",
    "outputs/figures/ngc2403_halo_rotation_curve.png",
    "outputs/figures/ngc2403_halo_residuals.png",
    "outputs/figures/ngc2403_halo_model_comparison.png",
]

MOND_COMMAND = "python -m src.models.mond_baseline --config configs/ngc2403_radial.yaml"

STAGE4_OUTPUTS = [
    "outputs/tables/ngc2403_mond_rar_profiles.csv",
    "outputs/tables/ngc2403_mond_rar_metrics.csv",
    "outputs/tables/ngc2403_model_comparison_stage4.csv",
    "outputs/reports/ngc2403_mond_rar_report.md",
    "outputs/figures/ngc2403_mond_rar_rotation_curve.png",
    "outputs/figures/ngc2403_mond_rar_residuals.png",
    "outputs/figures/ngc2403_model_comparison_stage4.png",
]

TAU_COMMAND = "python -m src.tau_reconstruction --config configs/ngc2403_radial.yaml"

STAGE5_OUTPUTS = [
    "outputs/tables/ngc2403_tau_gradient_profile.csv",
    "outputs/tables/ngc2403_tau_reconstruction_metrics.csv",
    "outputs/reports/ngc2403_tau_gradient_report.md",
    "outputs/figures/ngc2403_tau_gradient.png",
    "outputs/figures/ngc2403_tau_profile_raw.png",
    "outputs/figures/ngc2403_tau_reconstructed_rotation_check.png",
    "outputs/figures/ngc2403_tau_missing_acceleration_check.png",
]

TAU_MAP_2D_COMMAND = (
    "python -m src.tau_map_2d --config configs/ngc2403_tau_map_2d.yaml --check-data"
)
STAGE6A_COMMAND = (
    "python -m src.data_ingestion.ngc2403_2d_acquire --config configs/ngc2403_tau_map_2d.yaml --check"
)

STAGE6_OUTPUTS = [
    "outputs/tables/ngc2403_tau_map_2d_source_inventory.csv",
    "outputs/reports/ngc2403_tau_map_2d_data_status.md",
    "outputs/tables/ngc2403_tau_map_2d_radial_profile.csv",
    "outputs/tables/ngc2403_tau_map_2d_metrics.csv",
    "outputs/reports/ngc2403_tau_map_2d_report.md",
    "outputs/reports/ngc2403_tau_map_2d_audit_report.md",
    "outputs/tables/ngc2403_tau_map_2d_build_audit.csv",
    "outputs/maps/ngc2403_tau_map_2d.fits",
    "outputs/maps/ngc2403_frozen_tau_map_manifest.json",
    "outputs/figures/ngc2403_tau_map_2d.png",
]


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
        warnings.extend(
            [
                "Stage 1 ingestion outputs not found. Run:",
                f"    {INGESTION_COMMAND}",
                "  Missing:",
                *[f"    - {rel}" for rel in missing],
            ]
        )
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


def check_stage2_outputs(repo_root: Path | None = None) -> tuple[list[str], list[str]]:
    """Return (errors, warnings) for Stage 2 baryonic-only artifacts."""
    root = repo_root or REPO_ROOT
    errors: list[str] = []
    warnings: list[str] = []

    missing = [rel for rel in STAGE2_OUTPUTS if not (root / rel).is_file()]
    if missing:
        warnings.extend(
            [
                "Stage 2 baryonic-only outputs not found. Run:",
                f"    {BARYONIC_COMMAND}",
                "  Missing:",
                *[f"    - {rel}" for rel in missing],
            ]
        )
        return errors, warnings

    profile_path = root / STAGE2_OUTPUTS[0]
    with profile_path.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        errors.append(f"{STAGE2_OUTPUTS[0]} has no data rows")

    report_path = root / STAGE2_OUTPUTS[2]
    report_text = report_path.read_text(encoding="utf-8").lower()
    if "no halo" not in report_text and "no halo, mond/rar" not in report_text:
        errors.append("baryonic-only report missing 'no halo' disclaimer")
    if "fixed" not in report_text and "not fitted" not in report_text:
        errors.append("baryonic-only report missing fixed M/L disclaimer")

    for fig_rel in STAGE2_OUTPUTS[3:]:
        fig_path = root / fig_rel
        if fig_path.stat().st_size < 100:
            errors.append(f"{fig_rel} appears empty or corrupt")

    return errors, warnings


def check_stage3_outputs(repo_root: Path | None = None) -> tuple[list[str], list[str]]:
    """Return (errors, warnings) for Stage 3 halo baseline artifacts."""
    root = repo_root or REPO_ROOT
    errors: list[str] = []
    warnings: list[str] = []

    missing = [rel for rel in STAGE3_OUTPUTS if not (root / rel).is_file()]
    if missing:
        warnings.extend(
            [
                "Stage 3 halo baseline outputs not found. Run:",
                f"    {HALO_COMMAND}",
                "  Missing:",
                *[f"    - {rel}" for rel in missing],
            ]
        )
        return errors, warnings

    comp_path = root / STAGE3_OUTPUTS[2]
    with comp_path.open(newline="", encoding="utf-8") as fh:
        comp_rows = list(csv.DictReader(fh))
    model_names = {r.get("model_name") for r in comp_rows}
    expected = {"baryonic_only", "nfw", "burkert"}
    if not expected.issubset(model_names):
        errors.append(
            f"comparison table missing models; expected {expected}, got {model_names}"
        )

    report_path = root / STAGE3_OUTPUTS[3]
    report_text = report_path.read_text(encoding="utf-8").lower()
    if "τ" not in report_text and "tau" not in report_text:
        errors.append("halo baselines report missing τ-stage disclaimer")
    if "mond" not in report_text:
        errors.append("halo baselines report missing MOND/RAR disclaimer")

    for fig_rel in STAGE3_OUTPUTS[4:]:
        if (root / fig_rel).stat().st_size < 100:
            errors.append(f"{fig_rel} appears empty or corrupt")

    return errors, warnings


def check_stage4_outputs(repo_root: Path | None = None) -> tuple[list[str], list[str]]:
    """Return (errors, warnings) for Stage 4 MOND/RAR artifacts."""
    root = repo_root or REPO_ROOT
    errors: list[str] = []
    warnings: list[str] = []

    missing = [rel for rel in STAGE4_OUTPUTS if not (root / rel).is_file()]
    if missing:
        warnings.extend(
            [
                "Stage 4 MOND/RAR outputs not found. Run:",
                f"    {MOND_COMMAND}",
                "  Missing:",
                *[f"    - {rel}" for rel in missing],
            ]
        )
        return errors, warnings

    comp_path = root / STAGE4_OUTPUTS[2]
    with comp_path.open(newline="", encoding="utf-8") as fh:
        comp_rows = list(csv.DictReader(fh))
    model_names = {r.get("model_name") for r in comp_rows}
    expected = {
        "baryonic_only", "nfw", "burkert",
        "rar_canonical", "mond_simple_canonical", "mond_standard_canonical",
    }
    if not expected.issubset(model_names):
        errors.append(
            f"Stage 4 comparison missing models; expected {expected}, got {model_names}"
        )

    for row in comp_rows:
        if row.get("model_name", "").endswith("_canonical"):
            if int(float(row.get("parameter_count", -1))) != 0:
                errors.append(f"{row['model_name']} should have parameter_count=0")

    report_path = root / STAGE4_OUTPUTS[3]
    report_text = report_path.read_text(encoding="utf-8").lower()
    if "τ" not in report_text and "tau" not in report_text:
        errors.append("MOND/RAR report missing τ-stage disclaimer")
    if "no fitting" not in report_text and "not fitted" not in report_text:
        errors.append("MOND/RAR report missing no-fitting disclaimer")

    for fig_rel in STAGE4_OUTPUTS[4:]:
        if (root / fig_rel).stat().st_size < 100:
            errors.append(f"{fig_rel} appears empty or corrupt")

    return errors, warnings


def check_stage5_outputs(repo_root: Path | None = None) -> tuple[list[str], list[str]]:
    """Return (errors, warnings) for Stage 5 τ-gradient artifacts."""
    root = repo_root or REPO_ROOT
    errors: list[str] = []
    warnings: list[str] = []

    missing = [rel for rel in STAGE5_OUTPUTS if not (root / rel).is_file()]
    if missing:
        warnings.extend(
            [
                "Stage 5 τ-gradient outputs not found. Run:",
                f"    {TAU_COMMAND}",
                "  Missing:",
                *[f"    - {rel}" for rel in missing],
            ]
        )
        return errors, warnings

    profile_path = root / STAGE5_OUTPUTS[0]
    with profile_path.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        errors.append(f"{STAGE5_OUTPUTS[0]} has no data rows")

    report_path = root / STAGE5_OUTPUTS[2]
    report_text = report_path.read_text(encoding="utf-8").lower()
    if "no smoothing" not in report_text:
        errors.append("τ-gradient report missing no-smoothing disclaimer")
    if "no 2d" not in report_text and "2d τ-map" not in report_text:
        errors.append("τ-gradient report missing no-2D-map disclaimer")
    if "no lensing" not in report_text:
        errors.append("τ-gradient report missing no-lensing disclaimer")
    if "not a final tdf claim" not in report_text and "not support a final tdf claim" not in report_text:
        errors.append("τ-gradient report missing TDF-claim disclaimer")

    for fig_rel in STAGE5_OUTPUTS[3:]:
        if (root / fig_rel).stat().st_size < 100:
            errors.append(f"{fig_rel} appears empty or corrupt")

    return errors, warnings


def check_stage6_outputs(repo_root: Path | None = None) -> tuple[list[str], list[str]]:
    """Return (errors, warnings) for Stage 6 real 2D τ-map artifacts."""
    root = repo_root or REPO_ROOT
    errors: list[str] = []
    warnings: list[str] = []

    map_fits = root / STAGE6_OUTPUTS[7]
    if not map_fits.is_file():
        inv = root / STAGE6_OUTPUTS[0]
        status = root / STAGE6_OUTPUTS[1]
        if not inv.is_file() or not status.is_file():
            warnings.extend(
                [
                    "Stage 6 real 2D τ-map: data pending. Run:",
                    f"    {STAGE6A_COMMAND}",
                    f"    or {TAU_MAP_2D_COMMAND}",
                ]
            )
        else:
            warnings.append(
                "Stage 6 real 2D τ-map not built (FITS inputs likely missing). "
                f"See {STAGE6_OUTPUTS[1]}. Run --build-map when FITS are staged."
            )
        return errors, warnings

    missing = [rel for rel in STAGE6_OUTPUTS if not (root / rel).is_file()]
    if missing:
        errors.extend([f"Stage 6 incomplete: missing {rel}" for rel in missing])

    report_path = root / STAGE6_OUTPUTS[4]
    if report_path.is_file():
        text = report_path.read_text(encoding="utf-8").lower()
        if "no lensing" not in text:
            errors.append("Stage 6 report missing no-lensing disclaimer")
        if "not a final tdf claim" not in text:
            errors.append("Stage 6 report missing TDF-claim disclaimer")

    audit_path = root / STAGE6_OUTPUTS[5]
    if audit_path.is_file():
        audit_text = audit_path.read_text(encoding="utf-8").lower()
        if "no lensing prediction" not in audit_text:
            errors.append("Stage 6B audit report missing no-lensing disclaimer")
        if "not a final tdf" not in audit_text:
            errors.append("Stage 6B audit report missing TDF-claim disclaimer")

    manifest_path = root / STAGE6_OUTPUTS[8]
    if manifest_path.is_file():
        with manifest_path.open(encoding="utf-8") as fh:
            manifest = json.load(fh)
        if "lensing" not in manifest.get("warning", "").lower():
            errors.append("frozen manifest missing lensing warning")

    fig_path = root / STAGE6_OUTPUTS[9]
    if fig_path.is_file() and fig_path.stat().st_size < 100:
        errors.append(f"{STAGE6_OUTPUTS[9]} appears empty")

    return errors, warnings


def run_validation(
    repo_root: Path | None = None,
    *,
    require_stage1: bool = True,
    require_stage2: bool = True,
    require_stage3: bool = True,
    require_stage4: bool = True,
    require_stage5: bool = True,
) -> tuple[bool, list[str], list[str]]:
    """Run all checks. Returns (ok, errors, warnings)."""
    root = repo_root or REPO_ROOT
    errors = check_structure(root)
    warnings: list[str] = []

    if errors:
        return (False, errors, warnings)

    stage1_errors, stage1_warnings = check_stage1_outputs(root)
    stage2_warnings: list[str] = []
    stage3_warnings: list[str] = []
    stage4_warnings: list[str] = []
    stage5_warnings: list[str] = []
    warnings.extend(stage1_warnings)
    if require_stage1 and stage1_warnings:
        errors.append(f"Stage 1 outputs missing. Run: {INGESTION_COMMAND}")
    errors.extend(stage1_errors)

    if not errors and not stage1_warnings:
        stage2_errors, stage2_warnings = check_stage2_outputs(root)
        warnings.extend(stage2_warnings)
        if require_stage2 and stage2_warnings:
            errors.append(f"Stage 2 outputs missing. Run: {BARYONIC_COMMAND}")
        errors.extend(stage2_errors)

    if not errors and not stage1_warnings and not stage2_warnings:
        stage3_errors, stage3_warnings = check_stage3_outputs(root)
        warnings.extend(stage3_warnings)
        if require_stage3 and stage3_warnings:
            errors.append(f"Stage 3 outputs missing. Run: {HALO_COMMAND}")
        errors.extend(stage3_errors)

    if not errors and not stage1_warnings and not stage2_warnings and not stage3_warnings:
        stage4_errors, stage4_warnings = check_stage4_outputs(root)
        warnings.extend(stage4_warnings)
        if require_stage4 and stage4_warnings:
            errors.append(f"Stage 4 outputs missing. Run: {MOND_COMMAND}")
        errors.extend(stage4_errors)

    if (
        not errors
        and not stage1_warnings
        and not stage2_warnings
        and not stage3_warnings
        and not stage4_warnings
    ):
        stage5_errors, stage5_warnings = check_stage5_outputs(root)
        warnings.extend(stage5_warnings)
        if require_stage5 and stage5_warnings:
            errors.append(f"Stage 5 outputs missing. Run: {TAU_COMMAND}")
        errors.extend(stage5_errors)

    if (
        not errors
        and not stage1_warnings
        and not stage2_warnings
        and not stage3_warnings
        and not stage4_warnings
        and not stage5_warnings
    ):
        stage6_errors, stage6_warnings = check_stage6_outputs(root)
        warnings.extend(stage6_warnings)
        errors.extend(stage6_errors)

    return (len(errors) == 0, errors, warnings)


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="TDF_NGC2403 smoke validation")
    parser.add_argument(
        "--structure-only",
        action="store_true",
        help="Check repository structure only (skip stage output checks)",
    )
    parser.add_argument(
        "--skip-stage2",
        action="store_true",
        help="Do not require Stage 2 baryonic-only outputs",
    )
    parser.add_argument(
        "--skip-stage3",
        action="store_true",
        help="Do not require Stage 3 halo baseline outputs",
    )
    parser.add_argument(
        "--skip-stage4",
        action="store_true",
        help="Do not require Stage 4 MOND/RAR outputs",
    )
    parser.add_argument(
        "--skip-stage5",
        action="store_true",
        help="Do not require Stage 5 τ-gradient outputs",
    )
    args = parser.parse_args(argv)

    if args.structure_only:
        errors = check_structure()
        if errors:
            print("Smoke validation FAILED:", file=sys.stderr)
            for msg in errors:
                print(f"  - {msg}", file=sys.stderr)
            return 1
        print("Smoke validation PASSED: repository structure OK.")
        return 0

    ok, errors, warnings = run_validation(
        require_stage1=True,
        require_stage2=not args.skip_stage2,
        require_stage3=not args.skip_stage3,
        require_stage4=not args.skip_stage4,
        require_stage5=not args.skip_stage5,
    )

    for msg in warnings:
        print(f"NOTE: {msg}")

    if errors:
        print("Smoke validation FAILED:", file=sys.stderr)
        for msg in errors:
            print(f"  - {msg}", file=sys.stderr)
        return 1

    if any("Stage 5" in w for w in warnings):
        if any("Stage 4" in w for w in warnings):
            print("Smoke validation PASSED: repository structure, Stages 1–3 outputs OK.")
        elif any("Stage 3" in w for w in warnings):
            print("Smoke validation PASSED: repository structure, Stages 1–2 outputs OK.")
        elif any("Stage 2" in w for w in warnings):
            print("Smoke validation PASSED: repository structure and Stage 1 outputs OK.")
        else:
            print("Smoke validation PASSED: repository structure, Stages 1–4 outputs OK.")
    else:
        print("Smoke validation PASSED: repository structure, Stages 1–5 outputs OK.")
    if any("Stage 6" in w for w in warnings):
        print("NOTE: Stage 6 real 2D τ-map data pending or not built (see data status report).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
