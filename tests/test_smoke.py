"""Smoke tests for repository structure and stage artifacts."""

from pathlib import Path

from src.validation.smoke_validate import (
    BARYONIC_COMMAND,
    HALO_COMMAND,
    MOND_COMMAND,
    TAU_COMMAND,
    REPO_ROOT,
    REQUIRED_DIRS,
    REQUIRED_FILES,
    REQUIRED_GITKEEP,
    STAGE1_OUTPUTS,
    STAGE2_OUTPUTS,
    STAGE3_OUTPUTS,
    STAGE4_OUTPUTS,
    STAGE5_OUTPUTS,
    check_stage1_outputs,
    check_stage2_outputs,
    check_stage3_outputs,
    check_stage4_outputs,
    check_stage5_outputs,
    check_structure,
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
    assert "baryonic" in text.lower()


def test_configs_avoid_ambiguous_k_tau_notation():
    for name in ("ngc2403_radial.yaml", "ngc2403_tau_map_2d.yaml", "ngc2403_lensing_prediction.yaml"):
        text = (REPO_ROOT / "configs" / name).read_text(encoding="utf-8")
        assert "K_tau" not in text
        assert "K_τ" not in text


def test_python_sources_avoid_ambiguous_k_tau_notation():
    for path in (REPO_ROOT / "src").rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert "K_tau" not in text, f"K_tau found in {path}"
        assert "K_τ" not in text, f"K_τ found in {path}"


def test_stage1_outputs_when_present():
    missing = [rel for rel in STAGE1_OUTPUTS if not (REPO_ROOT / rel).is_file()]
    if missing:
        return
    errors, _ = check_stage1_outputs(REPO_ROOT)
    assert errors == []


def test_stage2_outputs_when_present():
    missing = [rel for rel in STAGE2_OUTPUTS if not (REPO_ROOT / rel).is_file()]
    if missing:
        return
    errors, _ = check_stage2_outputs(REPO_ROOT)
    assert errors == []


def test_stage3_outputs_when_present():
    missing = [rel for rel in STAGE3_OUTPUTS if not (REPO_ROOT / rel).is_file()]
    if missing:
        return
    errors, _ = check_stage3_outputs(REPO_ROOT)
    assert errors == []


def test_stage4_outputs_when_present():
    missing = [rel for rel in STAGE4_OUTPUTS if not (REPO_ROOT / rel).is_file()]
    if missing:
        return
    errors, _ = check_stage4_outputs(REPO_ROOT)
    assert errors == []


def test_stage5_outputs_when_present():
    missing = [rel for rel in STAGE5_OUTPUTS if not (REPO_ROOT / rel).is_file()]
    if missing:
        return
    errors, _ = check_stage5_outputs(REPO_ROOT)
    assert errors == []


def test_run_validation_cascade():
    stage1_missing = [rel for rel in STAGE1_OUTPUTS if not (REPO_ROOT / rel).is_file()]
    if stage1_missing:
        ok, errors, _ = run_validation(
            REPO_ROOT, require_stage1=False, require_stage2=False,
            require_stage3=False, require_stage4=False, require_stage5=False,
        )
        assert ok, errors
        return

    stage2_missing = [rel for rel in STAGE2_OUTPUTS if not (REPO_ROOT / rel).is_file()]
    if stage2_missing:
        ok, errors, _ = run_validation(
            REPO_ROOT, require_stage1=True, require_stage2=True,
            require_stage3=False, require_stage4=False, require_stage5=False,
        )
        assert not ok
        assert any(BARYONIC_COMMAND in e for e in errors)
        return

    stage3_missing = [rel for rel in STAGE3_OUTPUTS if not (REPO_ROOT / rel).is_file()]
    if stage3_missing:
        ok, errors, _ = run_validation(
            REPO_ROOT, require_stage1=True, require_stage2=True,
            require_stage3=True, require_stage4=False, require_stage5=False,
        )
        assert not ok
        assert any(HALO_COMMAND in e for e in errors)
        return

    stage4_missing = [rel for rel in STAGE4_OUTPUTS if not (REPO_ROOT / rel).is_file()]
    if stage4_missing:
        ok, errors, _ = run_validation(
            REPO_ROOT, require_stage1=True, require_stage2=True,
            require_stage3=True, require_stage4=True, require_stage5=False,
        )
        assert not ok
        assert any(MOND_COMMAND in e for e in errors)
        return

    stage5_missing = [rel for rel in STAGE5_OUTPUTS if not (REPO_ROOT / rel).is_file()]
    if stage5_missing:
        ok, errors, _ = run_validation(
            REPO_ROOT, require_stage1=True, require_stage2=True,
            require_stage3=True, require_stage4=True, require_stage5=True,
        )
        assert not ok
        assert any(TAU_COMMAND in e for e in errors)
        return

    ok, errors, _ = run_validation(
        REPO_ROOT, require_stage1=True, require_stage2=True,
        require_stage3=True, require_stage4=True, require_stage5=True,
    )
    assert ok, errors
