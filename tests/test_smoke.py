"""Smoke tests for repository structure (Stage 0 bootstrap)."""

from pathlib import Path

from src.validation.smoke_validate import (
    REPO_ROOT,
    REQUIRED_DIRS,
    REQUIRED_FILES,
    REQUIRED_GITKEEP,
    check_structure,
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
    # Old ambiguous notation should not appear as primary symbol
    assert "K_τ" not in text


def test_readme_conservative_wording():
    text = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "does not" in text.lower() or "do not" in text.lower()
    assert "bootstrap" in text.lower()
