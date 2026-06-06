"""Column schemas and derived-quantity helpers for SPARC ingestion."""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

PROCESSED_COLUMNS: tuple[str, ...] = (
    "galaxy_id",
    "distance_mpc",
    "radius_kpc",
    "v_obs_kms",
    "v_obs_err_kms",
    "v_gas_kms",
    "v_disk_ml1_kms",
    "v_bulge_ml1_kms",
    "sb_disk_lsun_pc2",
    "sb_bulge_lsun_pc2",
    "v_bar_ml05_kms",
    "a_obs_kms2_per_kpc",
    "a_bar_ml05_kms2_per_kpc",
    "a_miss_ml05_kms2_per_kpc",
    "source",
)

SPARC_MRT_SLICES: dict[str, slice] = {
    "id": slice(0, 11),
    "distance_mpc": slice(12, 18),
    "radius_kpc": slice(19, 25),
    "v_obs_kms": slice(26, 32),
    "v_obs_err_kms": slice(33, 38),
    "v_gas_kms": slice(39, 45),
    "v_disk_ml1_kms": slice(46, 52),
    "v_bulge_ml1_kms": slice(53, 59),
    "sb_disk_lsun_pc2": slice(60, 67),
    "sb_bulge_lsun_pc2": slice(68, 76),
}

SOURCE_CATALOG = "SPARC_Lelli2016c"
SOURCE_TAG = "SPARC/Lelli+2016c Newtonian mass models (MassModels_Lelli2016c.mrt)"


@dataclass(frozen=True)
class SparcRow:
    """One SPARC mass-model row before derived columns."""

    galaxy_id: str
    distance_mpc: float
    radius_kpc: float
    v_obs_kms: float
    v_obs_err_kms: float
    v_gas_kms: float
    v_disk_ml1_kms: float
    v_bulge_ml1_kms: float
    sb_disk_lsun_pc2: float
    sb_bulge_lsun_pc2: float


def normalize_galaxy_id(raw_id: str) -> str:
    """Normalize SPARC identifiers to compact form, e.g. NGC2403."""
    return raw_id.strip().upper().replace(" ", "")


def compute_v_bar_ml05(
    v_gas_kms: float,
    v_disk_ml1_kms: float,
    v_bulge_ml1_kms: float,
    ml_disk: float = 0.5,
    ml_bulge: float = 0.5,
) -> float:
    """Baryonic speed from SPARC velocity contributions at chosen M/L.

    SPARC tabulates Vdisk and Vbul for M/L = 1 at 3.6 microns. For target
    M/L values, squared stellar contributions scale linearly with M/L:

        v_disk_ml^2 = ml_disk * v_disk_ml1^2
        v_bulge_ml^2 = ml_bulge * v_bulge_ml1^2

    Raw velocity columns preserve SPARC sign; only squared terms enter the sum.
    """
    v2 = (
        v_gas_kms**2
        + ml_disk * v_disk_ml1_kms**2
        + ml_bulge * v_bulge_ml1_kms**2
    )
    return math.sqrt(max(0.0, v2))


def compute_accelerations(
    radius_kpc: float,
    v_obs_kms: float,
    v_bar_kms: float,
) -> tuple[float, float, float]:
    """Return (a_obs, a_bar, a_miss) in km^2/s^2/kpc."""
    if radius_kpc <= 0:
        raise ValueError(f"radius_kpc must be positive, got {radius_kpc}")
    a_obs = v_obs_kms**2 / radius_kpc
    a_bar = v_bar_kms**2 / radius_kpc
    a_miss = a_obs - a_bar
    return a_obs, a_bar, a_miss


def sparc_row_to_processed(
    row: SparcRow,
    *,
    ml_disk: float = 0.5,
    ml_bulge: float = 0.5,
    source: str = SOURCE_TAG,
) -> dict[str, float | str]:
    v_bar = compute_v_bar_ml05(
        row.v_gas_kms,
        row.v_disk_ml1_kms,
        row.v_bulge_ml1_kms,
        ml_disk=ml_disk,
        ml_bulge=ml_bulge,
    )
    a_obs, a_bar, a_miss = compute_accelerations(
        row.radius_kpc, row.v_obs_kms, v_bar
    )
    return {
        "galaxy_id": row.galaxy_id,
        "distance_mpc": row.distance_mpc,
        "radius_kpc": row.radius_kpc,
        "v_obs_kms": row.v_obs_kms,
        "v_obs_err_kms": row.v_obs_err_kms,
        "v_gas_kms": row.v_gas_kms,
        "v_disk_ml1_kms": row.v_disk_ml1_kms,
        "v_bulge_ml1_kms": row.v_bulge_ml1_kms,
        "sb_disk_lsun_pc2": row.sb_disk_lsun_pc2,
        "sb_bulge_lsun_pc2": row.sb_bulge_lsun_pc2,
        "v_bar_ml05_kms": v_bar,
        "a_obs_kms2_per_kpc": a_obs,
        "a_bar_ml05_kms2_per_kpc": a_bar,
        "a_miss_ml05_kms2_per_kpc": a_miss,
        "source": source,
    }


def write_processed_csv(path: str | Path, rows: Iterable[dict[str, float | str]]) -> None:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    row_list = list(rows)
    with out.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(PROCESSED_COLUMNS))
        writer.writeheader()
        writer.writerows(row_list)


def validate_processed_row(row: dict[str, float | str]) -> list[str]:
    errors: list[str] = []
    for col in PROCESSED_COLUMNS:
        if col not in row:
            errors.append(f"Missing column: {col}")
    if errors:
        return errors

    r = float(row["radius_kpc"])
    v_obs = float(row["v_obs_kms"])
    v_err = float(row["v_obs_err_kms"])
    if r <= 0:
        errors.append(f"radius_kpc must be positive, got {r}")
    if v_obs <= 0:
        errors.append(f"v_obs_kms must be positive, got {v_obs}")
    if v_err < 0:
        errors.append(f"v_obs_err_kms must be non-negative, got {v_err}")
    return errors
