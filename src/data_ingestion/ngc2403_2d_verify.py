"""FITS verification and component identity checks for NGC 2403 2D inputs."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.data_ingestion.fits_maps import inspect_fits_map, read_fits_map


@dataclass
class VerifyResult:
    ok: bool
    status: str
    fits_readable: bool
    shape: str
    wcs_available: bool
    units: str
    finite_fraction: float | str
    min_value: float | str
    max_value: float | str
    notes: str

    def as_inventory_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "fits_readable": self.fits_readable,
            "shape": self.shape,
            "wcs_available": self.wcs_available,
            "units": self.units,
            "finite_fraction": self.finite_fraction,
            "min_value": self.min_value,
            "max_value": self.max_value,
            "notes": self.notes,
        }


def _header_text_blob(header: Any) -> str:
    parts: list[str] = []
    for key in header:
        try:
            val = header[key]
            parts.append(f"{key}={val}")
        except Exception:
            continue
    return " ".join(parts).lower()


def _path_hints(path: Path, source: dict[str, Any]) -> str:
    return " ".join(
        [
            path.name.lower(),
            str(source.get("expected_band_or_product", "")).lower(),
            str(source.get("component", "")).lower(),
        ]
    )


def check_component_identity(
    component: str,
    path: Path,
    header_blob: str,
    path_hints: str,
) -> tuple[bool, str]:
    """Return (identity_ok, reason)."""
    blob = f"{header_blob} {path_hints}"

    if component == "hi_moment0":
        positive = any(k in blob for k in ("hi", "things", "moment", "h i", "21cm", "21 cm"))
        negative = any(k in blob for k in ("irac", "3.6", "3.6um", "3.6 um", "micron", "stellar"))
        if negative and not positive:
            return False, "File appears to be IR/stellar, not HI moment-0"
        if "irac" in path.name.lower() and "hi" not in path.name.lower():
            return False, "Filename suggests IRAC, not HI"
        if not positive:
            return False, "No HI/THINGS/moment-0 hints in filename or header (manual confirmation required)"
        return True, "HI moment-0 identity hints present"

    if component == "stellar_ir_36um":
        positive = any(
            k in blob
            for k in ("irac", "3.6", "3.6um", "3.6 um", "ch1", "channel 1", "s4g", "lvl", "sings")
        )
        negative = any(k in blob for k in ("moment-0", "moment0", "hi moment", "things hi"))
        if negative and not positive:
            return False, "File appears to be HI, not IRAC 3.6 µm"
        if "hi_moment" in path.name.lower() or path.name.lower().startswith("ngc2403_hi"):
            return False, "Filename suggests HI product, not IRAC 3.6 µm"
        if not positive:
            return False, "No IRAC/3.6 µm hints in filename or header (manual confirmation required)"
        return True, "IRAC 3.6 µm identity hints present"

    return True, "Unknown component; skipped identity heuristics"


def verify_fits_for_component(
    path: Path,
    component: str,
    source: dict[str, Any],
    *,
    strict_identity: bool = True,
) -> VerifyResult:
    if not path.is_file():
        return VerifyResult(
            ok=False,
            status="missing",
            fits_readable=False,
            shape="",
            wcs_available=False,
            units="",
            finite_fraction="",
            min_value="",
            max_value="",
            notes="File not found",
        )

    try:
        _, _, header = read_fits_map(path)
        meta = inspect_fits_map(path)
        header_blob = _header_text_blob(header)
        hints = _path_hints(path, source)
        id_ok, id_reason = check_component_identity(component, path, header_blob, hints)

        if meta.get("finite_fraction", 0) <= 0:
            return VerifyResult(
                ok=False,
                status="unusable",
                fits_readable=True,
                shape=str(meta.get("shape", "")),
                wcs_available=bool(meta.get("wcs_available")),
                units=str(meta.get("units", "")),
                finite_fraction=meta.get("finite_fraction", 0),
                min_value=meta.get("min_value", ""),
                max_value=meta.get("max_value", ""),
                notes="No finite data pixels",
            )

        if strict_identity and not id_ok:
            return VerifyResult(
                ok=False,
                status="rejected",
                fits_readable=True,
                shape=str(meta.get("shape", "")),
                wcs_available=bool(meta.get("wcs_available")),
                units=str(meta.get("units", "")),
                finite_fraction=meta.get("finite_fraction", 0),
                min_value=meta.get("min_value", ""),
                max_value=meta.get("max_value", ""),
                notes=id_reason,
            )

        note = id_reason if id_ok else "Verified with weak identity hints; confirm manually"
        return VerifyResult(
            ok=True,
            status="verified",
            fits_readable=True,
            shape=str(meta.get("shape", "")),
            wcs_available=bool(meta.get("wcs_available")),
            units=str(meta.get("units", "")),
            finite_fraction=meta.get("finite_fraction", 0),
            min_value=meta.get("min_value", ""),
            max_value=meta.get("max_value", ""),
            notes=note,
        )
    except Exception as exc:
        return VerifyResult(
            ok=False,
            status="read_error",
            fits_readable=False,
            shape="",
            wcs_available=False,
            units="",
            finite_fraction="",
            min_value="",
            max_value="",
            notes=str(exc),
        )
