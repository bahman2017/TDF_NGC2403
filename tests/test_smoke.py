"""Smoke tests for repository structure and Stage 1 artifacts."""

from pathlib import Path

from src.validation.smoke_validate import (
    REPO_ROOT,
    REQUIRED_DIRS,
    REQUIRED_FILES,
    REQUIRED_GITKEEP,
    STAGE1_OUTPUTS,
    check_structure,
    check_stage1_outputs,
    run_validation,
)


def test_repo_root_exists():
    assert REPO_ROOT.is_dir()


def test_check_structure_passes():
    errors = check_structure(REPO_ROOT)
    assert errors == [], f"Structure errors:\n" + "\n".join(f"  - {e}" for e in errors)


def test_required_dirs_exist():
    for rel in REQUIRED_DIRS:
        assert (REPO_ROOT / rel).is_dir(), f"Missing directory: {rel}"


def test_required_files_exist():
    for rel in REQUIRED_FILES:
        assert (REPO_ROOT / rel).is_file(), f"Missing file: {rel}"


def test_gitkeep_placeholders_exist():
    for rel in REQUIRED_GITKEEP:
        assert (REPO_ROOT / rel).is_file(), f"Missing .gitkeep: {rel}"


def test_theory_summary_uses_k_g_not_k_tau():
    text = (REPO_ROOT / "docs/theory_summary.md").read_text(encoding="utf-8")
    assert "K_g" in text
    assert "κ_τ" in text or "kappa_tau" in text.lower()
    assert "K_τ" not in text


def test_readme_conservative_wording():
    text = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "does not" in text.lower() or "do not" in text.lower()
    assert "stage 1" in text.lower() or "ingestion" in text.lower()


def test_configs_avoid_ambiguous_k_tau_notation():
    for name in ("ngc2403_radial.yaml", "ngc2403_tau_map_2d.yaml", "ngc2403_lensing_prediction.yaml"):
        text = (REPO_ROOT / "configs" / name).read_text(encoding="utf-8")
        assert "K_tau" not in text
        assert "K_τ" not in text


def test_stage1_outputs_when_present():
    """If ingestion has been run, Stage 1 artifacts must validate."""
    missing = [rel for rel in STAGE1_OUTPUTS if not (REPO_ROOT / rel).is_file()]
    if missing:
        return  # ingestion not run in this environment; other tests cover pipeline
    errors, _ = check_stage1_outputs(REPO_ROOT)
    assert errors == []


def test_run_validation_after_ingestion():
    missing = [rel for rel in STAGE1_OUTPUTS if not (REPO_ROOT / rel).is_file()]
    if missing:
        ok, errors, _ = run_validation(REPO_ROOT, require_stage1=False)
        assert ok, errors
        return
    ok, errors, _ = run_validation(REPO_ROOT, require_stage1=True)
    assert ok, errors
