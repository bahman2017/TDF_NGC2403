"""Tests for NGC 2403 ingestion pipeline (no network)."""

import json
from pathlib import Path
from unittest.mock import patch

import pytest
import yaml

from src.data_ingestion.ngc2403_ingest import run_ingestion
from src.data_ingestion.schemas import (
    PROCESSED_COLUMNS,
    compute_accelerations,
    compute_v_bar_ml05,
    sparc_row_to_processed,
)
from src.data_ingestion.sparc_loader import parse_mrt_text

SAMPLE_MRT = """\
NGC2403       3.16   0.16  24.50  2.83   0.00  23.21   0.00 1105.79     0.00
NGC2403       3.16   0.26  35.30  2.46   0.00  35.33   0.00 1006.36     0.00
NGC2403       3.16   0.36  43.20  1.12   1.92  46.97   0.00  938.36     0.00
"""


def _sample_rows():
    return parse_mrt_text(SAMPLE_MRT)


def test_v_bar_ml05_formula():
    # v_gas=0, v_disk=10, v_bulge=0 -> v_bar = sqrt(0.5 * 100) = sqrt(50)
    v = compute_v_bar_ml05(0.0, 10.0, 0.0, ml_disk=0.5, ml_bulge=0.5)
    assert v == pytest.approx(7.0710678, rel=1e-5)


def test_v_bar_preserves_sign_in_raw_columns():
    # Negative disk contribution: squared term still positive
    v = compute_v_bar_ml05(0.0, -10.0, 0.0, ml_disk=0.5, ml_bulge=0.5)
    assert v == pytest.approx(7.0710678, rel=1e-5)


def test_acceleration_formula():
    a_obs, a_bar, a_miss = compute_accelerations(2.0, 20.0, 10.0)
    assert a_obs == pytest.approx(200.0)
    assert a_bar == pytest.approx(50.0)
    assert a_miss == pytest.approx(150.0)


def test_processed_schema_columns():
    row = _sample_rows()[0]
    out = sparc_row_to_processed(row)
    assert list(out.keys()) == list(PROCESSED_COLUMNS)


def test_ngc2403_row_extraction():
    rows = _sample_rows()
    assert len(rows) == 3
    assert all(r.galaxy_id == "NGC2403" for r in rows)


def test_ingestion_pipeline_with_local_mrt(tmp_path: Path):
    repo = tmp_path
    raw_dir = repo / "data/raw/sparc"
    raw_dir.mkdir(parents=True)
    (raw_dir / "MassModels_Lelli2016c.mrt").write_text(SAMPLE_MRT, encoding="utf-8")

    cfg = {
        "galaxy": {"name": "NGC2403"},
        "ingestion": {
            "galaxy_id": "NGC2403",
            "raw_sparc_dir": "data/raw/sparc",
            "processed_radial_csv": "data/processed/ngc2403_radial.csv",
            "metadata_json": "data/processed/ngc2403_metadata.json",
            "manifest_json": "data/processed/ngc2403_ingestion_manifest.json",
            "ingestion_report": "outputs/reports/ngc2403_data_ingestion_report.md",
            "preview_csv": "outputs/tables/ngc2403_data_preview.csv",
            "stellar_ml_disk": 0.5,
            "stellar_ml_bulge": 0.5,
        },
        "validation": {"min_rows": 1},
    }
    config_path = repo / "configs/ngc2403_radial.yaml"
    config_path.parent.mkdir(parents=True)
    config_path.write_text(yaml.dump(cfg), encoding="utf-8")

    outputs = run_ingestion(config_path, repo_root=repo, allow_download=False)

    csv_path = outputs["processed_csv"]
    assert csv_path.is_file()
    text = csv_path.read_text(encoding="utf-8")
    assert "galaxy_id" in text
    lines = [ln for ln in text.strip().splitlines() if ln]
    assert len(lines) == 4  # header + 3 rows

    meta = json.loads(outputs["metadata_json"].read_text(encoding="utf-8"))
    assert meta["galaxy_id"] == "NGC2403"
    assert meta["number_of_rows"] == 3


def test_download_mocked(tmp_path: Path):
    """Ensure download path is not called when local file exists."""
    repo = tmp_path
    raw_dir = repo / "data/raw/sparc"
    raw_dir.mkdir(parents=True)
    (raw_dir / "MassModels_Lelli2016c.mrt").write_text(SAMPLE_MRT, encoding="utf-8")

    with patch("src.data_ingestion.sparc_loader.download_sparc_mass_model") as mock_dl:
        from src.data_ingestion.sparc_loader import load_galaxy_from_sparc

        rows, path = load_galaxy_from_sparc(raw_dir, "NGC2403", allow_download=True)
        mock_dl.assert_not_called()
    assert len(rows) == 3


@pytest.mark.skipif(
    not Path("data/processed/ngc2403_radial.csv").is_file(),
    reason="Run ingestion locally to generate processed CSV",
)
def test_processed_csv_nonempty_after_ingestion():
    path = Path("data/processed/ngc2403_radial.csv")
    lines = path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) > 1
