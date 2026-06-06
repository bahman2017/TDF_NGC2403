"""Load SPARC Newtonian mass-model tables (Lelli+2016c)."""

from __future__ import annotations

import re
import ssl
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

from src.data_ingestion.schemas import (
    SPARC_MRT_SLICES,
    SparcRow,
    normalize_galaxy_id,
)

SPARC_MASS_MODEL_URLS: tuple[str, ...] = (
    "https://astroweb.case.edu/SPARC/MassModels_Lelli2016c.mrt",
    "http://astroweb.cwru.edu/SPARC/MassModels_Lelli2016c.mrt",
)

SPARC_ROTMOD_ZIP_URLS: tuple[str, ...] = (
    "https://astroweb.case.edu/SPARC/Rotmod_LTG.zip",
    "http://astroweb.cwru.edu/SPARC/Rotmod_LTG.zip",
)

DEFAULT_MRT_FILENAME = "MassModels_Lelli2016c.mrt"

# Galaxy IDs that map to NGC 2403 in SPARC tables.
NGC2403_ALIASES = frozenset({"NGC2403", "NGC 2403"})


def _parse_float(text: str) -> float:
    return float(text.strip())


def parse_mrt_line(line: str) -> SparcRow | None:
    """Parse one fixed-width SPARC mass-model row."""
    if len(line) < 76:
        return None
    if line.startswith("Title:") or line.startswith("Byte-by-byte"):
        return None
    if line.startswith("---") or line.startswith("==="):
        return None
    if line.strip().startswith("Note"):
        return None

    raw_id = line[SPARC_MRT_SLICES["id"]].strip()
    if not raw_id or not re.match(r"^[A-Za-z0-9]", raw_id):
        return None

    try:
        return SparcRow(
            galaxy_id=normalize_galaxy_id(raw_id),
            distance_mpc=_parse_float(line[SPARC_MRT_SLICES["distance_mpc"]]),
            radius_kpc=_parse_float(line[SPARC_MRT_SLICES["radius_kpc"]]),
            v_obs_kms=_parse_float(line[SPARC_MRT_SLICES["v_obs_kms"]]),
            v_obs_err_kms=_parse_float(line[SPARC_MRT_SLICES["v_obs_err_kms"]]),
            v_gas_kms=_parse_float(line[SPARC_MRT_SLICES["v_gas_kms"]]),
            v_disk_ml1_kms=_parse_float(line[SPARC_MRT_SLICES["v_disk_ml1_kms"]]),
            v_bulge_ml1_kms=_parse_float(line[SPARC_MRT_SLICES["v_bulge_ml1_kms"]]),
            sb_disk_lsun_pc2=_parse_float(line[SPARC_MRT_SLICES["sb_disk_lsun_pc2"]]),
            sb_bulge_lsun_pc2=_parse_float(line[SPARC_MRT_SLICES["sb_bulge_lsun_pc2"]]),
        )
    except ValueError:
        return None


def parse_mrt_text(text: str) -> list[SparcRow]:
    rows: list[SparcRow] = []
    for line in text.splitlines():
        parsed = parse_mrt_line(line)
        if parsed is not None:
            rows.append(parsed)
    return rows


def load_mrt_file(path: Path) -> list[SparcRow]:
    text = path.read_text(encoding="utf-8", errors="replace")
    return parse_mrt_text(text)


def _download_url(url: str, dest: Path, *, timeout: int = 60) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    contexts = [ssl.create_default_context(), ssl._create_unverified_context()]
    last_error: Exception | None = None
    for ctx in contexts:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "tdf-ngc2403/0.1"})
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                dest.write_bytes(resp.read())
            return
        except (urllib.error.URLError, TimeoutError, ssl.SSLError) as exc:
            last_error = exc
    raise RuntimeError(f"Failed to download {url}: {last_error}") from last_error


def download_sparc_mass_model(dest_dir: Path) -> Path:
    """Download combined SPARC mass-model table to dest_dir."""
    dest = dest_dir / DEFAULT_MRT_FILENAME
    errors: list[str] = []
    for url in SPARC_MASS_MODEL_URLS:
        try:
            _download_url(url, dest)
            return dest
        except RuntimeError as exc:
            errors.append(str(exc))
    raise RuntimeError(
        "Could not download SPARC mass-model table. Tried:\n  "
        + "\n  ".join(SPARC_MASS_MODEL_URLS)
        + "\nErrors:\n  "
        + "\n  ".join(errors)
    )


def _extract_galaxy_from_rotmod_zip(zip_path: Path, galaxy_id: str) -> list[SparcRow]:
    """Fallback: read per-galaxy rotmod file inside Rotmod_LTG.zip."""
    target = normalize_galaxy_id(galaxy_id)
    with zipfile.ZipFile(zip_path) as zf:
        candidates = [
            n
            for n in zf.namelist()
            if normalize_galaxy_id(Path(n).stem) == target
        ]
        if not candidates:
            raise FileNotFoundError(
                f"No rotmod entry for {galaxy_id} in {zip_path.name}"
            )
        text = zf.read(candidates[0]).decode("utf-8", errors="replace")
    return parse_mrt_text(text)


def ensure_sparc_mass_model(raw_dir: Path, *, allow_download: bool = True) -> Path:
    """Return path to local SPARC MRT file, downloading if needed."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    mrt_path = raw_dir / DEFAULT_MRT_FILENAME
    if mrt_path.is_file() and mrt_path.stat().st_size > 0:
        return mrt_path

    if not allow_download:
        raise FileNotFoundError(
            f"SPARC mass-model file not found at {mrt_path}. "
            "Place MassModels_Lelli2016c.mrt there or enable download."
        )

    return download_sparc_mass_model(raw_dir)


def filter_galaxy_rows(rows: list[SparcRow], galaxy_id: str) -> list[SparcRow]:
    target = normalize_galaxy_id(galaxy_id)
    matched = [r for r in rows if r.galaxy_id == target]
    return sorted(matched, key=lambda r: r.radius_kpc)


def load_galaxy_from_sparc(
    raw_dir: Path,
    galaxy_id: str,
    *,
    allow_download: bool = True,
) -> tuple[list[SparcRow], Path]:
    """Load all SPARC rows for one galaxy from local or downloaded MRT."""
    mrt_path = ensure_sparc_mass_model(raw_dir, allow_download=allow_download)
    all_rows = load_mrt_file(mrt_path)
    matched = filter_galaxy_rows(all_rows, galaxy_id)
    if matched:
        return matched, mrt_path

    # Fallback: try rotmod zip if present or downloadable
    zip_path = raw_dir / "Rotmod_LTG.zip"
    if not zip_path.is_file() and allow_download:
        for url in SPARC_ROTMOD_ZIP_URLS:
            try:
                _download_url(url, zip_path)
                break
            except RuntimeError:
                continue

    if zip_path.is_file():
        matched = _extract_galaxy_from_rotmod_zip(zip_path, galaxy_id)
        if matched:
            return matched, mrt_path

    raise ValueError(
        f"No SPARC rows found for galaxy {galaxy_id!r} in {mrt_path}"
    )
