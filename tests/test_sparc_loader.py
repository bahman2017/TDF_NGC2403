"""Tests for SPARC mass-model loader (no network)."""

from pathlib import Path

import pytest

from src.data_ingestion.schemas import normalize_galaxy_id
from src.data_ingestion.sparc_loader import (
    filter_galaxy_rows,
    load_mrt_file,
    parse_mrt_line,
    parse_mrt_text,
)

# Embedded sample rows from SPARC MassModels_Lelli2016c.mrt (NGC2403)
SAMPLE_MRT = """\
Title: SPARC sample excerpt for tests
NGC2403       3.16   0.16  24.50  2.83   0.00  23.21   0.00 1105.79     0.00
NGC2403       3.16   0.26  35.30  2.46   0.00  35.33   0.00 1006.36     0.00
NGC2403       3.16   0.36  43.20  1.12   1.92  46.97   0.00  938.26     0.00
NGC3198      13.80   0.50 100.00  5.00  50.00  80.00  10.00  100.00     0.00
"""


def test_normalize_galaxy_id():
    assert normalize_galaxy_id("NGC 2403") == "NGC2403"
    assert normalize_galaxy_id("ngc2403") == "NGC2403"


def test_parse_mrt_line_ngc2403():
    line = "NGC2403       3.16   0.16  24.50  2.83   0.00  23.21   0.00 1105.79     0.00 "
    row = parse_mrt_line(line)
    assert row is not None
    assert row.galaxy_id == "NGC2403"
    assert row.distance_mpc == pytest.approx(3.16)
    assert row.radius_kpc == pytest.approx(0.16)
    assert row.v_obs_kms == pytest.approx(24.50)
    assert row.v_obs_err_kms == pytest.approx(2.83)
    assert row.v_gas_kms == pytest.approx(0.00)
    assert row.v_disk_ml1_kms == pytest.approx(23.21)


def test_parse_mrt_text_filters_header():
    rows = parse_mrt_text(SAMPLE_MRT)
    assert len(rows) == 4
    ngc = filter_galaxy_rows(rows, "NGC2403")
    assert len(ngc) == 3
    assert all(r.galaxy_id == "NGC2403" for r in ngc)


def test_load_mrt_file(tmp_path: Path):
    mrt = tmp_path / "sample.mrt"
    mrt.write_text(SAMPLE_MRT, encoding="utf-8")
    rows = load_mrt_file(mrt)
    assert len(rows) == 4


def test_filter_galaxy_rows_sorted_by_radius():
    rows = parse_mrt_text(SAMPLE_MRT)
    ngc = filter_galaxy_rows(rows, "NGC2403")
    radii = [r.radius_kpc for r in ngc]
    assert radii == sorted(radii)
