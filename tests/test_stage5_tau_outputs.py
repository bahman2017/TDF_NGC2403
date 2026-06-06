"""Tests for Stage 5 output artifacts when present."""

from __future__ import annotations

import csv
from pathlib import Path

from src.tau_reconstruction.tau_gradient import METRICS_COLUMNS, PROFILE_COLUMNS

REPO_ROOT = Path(__file__).resolve().parents[1]

STAGE5_PROFILE = REPO_ROOT / "outputs/tables/ngc2403_tau_gradient_profile.csv"
STAGE5_METRICS = REPO_ROOT / "outputs/tables/ngc2403_tau_reconstruction_metrics.csv"
STAGE5_REPORT = REPO_ROOT / "outputs/reports/ngc2403_tau_gradient_report.md"


def test_stage5_profile_schema_when_present():
    if not STAGE5_PROFILE.is_file():
        return
    with STAGE5_PROFILE.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert rows
    for col in PROFILE_COLUMNS:
        assert col in rows[0]


def test_stage5_metrics_schema_when_present():
    if not STAGE5_METRICS.is_file():
        return
    with STAGE5_METRICS.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 1
    for col in METRICS_COLUMNS:
        assert col in rows[0]
    assert int(float(rows[0]["stage"])) == 5


def test_stage5_report_disclaimers_when_present():
    if not STAGE5_REPORT.is_file():
        return
    text = STAGE5_REPORT.read_text(encoding="utf-8").lower()
    assert "no smoothing" in text
    assert "no regularization" in text
    assert "no 2d" in text or "2d τ-map" in text
    assert "no lensing" in text
    assert "not a final tdf claim" in text or "not support a final tdf claim" in text
