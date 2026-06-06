"""CLI for NGC 2403 2D FITS acquisition, check, and verification (Stage 6A)."""

from __future__ import annotations

import argparse
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

import yaml

from src.data_ingestion.ngc2403_2d_manifest import (
    INVENTORY_COLUMNS,
    build_inventory,
    load_registry,
    resolve_path,
    save_registry,
    sha256_file,
    sources_ready_for_build,
    update_registry_source,
    utc_now_iso,
    write_csv,
    write_data_status_report,
)
from src.data_ingestion.ngc2403_2d_verify import verify_fits_for_component

REPO_ROOT = Path(__file__).resolve().parents[2]


def load_config(config_path: Path) -> dict[str, Any]:
    with config_path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def _registry_path(cfg: dict[str, Any], repo_root: Path) -> Path:
    return resolve_path(
        cfg.get("inputs", {}).get(
            "source_registry",
            "data/raw/ngc2403_2d/manifest/ngc2403_2d_source_registry.yaml",
        ),
        repo_root,
    )


def _output_paths(cfg: dict[str, Any], repo_root: Path) -> tuple[Path, Path]:
    out = cfg.get("outputs", {})
    inv = resolve_path(out["source_inventory_csv"], repo_root)
    status = resolve_path(out["data_status_report_md"], repo_root)
    return inv, status


def run_check(config_path: Path, *, repo_root: Path | None = None, map_built: bool = False) -> dict[str, Any]:
    """Check local paths, checksums, write inventory and status (no network)."""
    root = repo_root or REPO_ROOT
    cfg = load_config(config_path)
    reg_path = _registry_path(cfg, root)
    registry = load_registry(reg_path)

    verify_results: dict[str, dict[str, Any]] = {}
    for src in registry["sources"]:
        comp = src["component"]
        local = resolve_path(src["expected_local_path"], root)
        if local.is_file():
            vr = verify_fits_for_component(local, comp, src, strict_identity=False)
            verify_results[comp] = vr.as_inventory_dict()
            if local.is_file():
                verify_results[comp]["file_size_bytes"] = local.stat().st_size
                verify_results[comp]["checksum_sha256"] = sha256_file(local)
                verify_results[comp]["exists"] = True
        else:
            verify_results[comp] = {
                "status": src.get("status", "missing"),
                "exists": False,
                "fits_readable": False,
                "notes": "File not present locally",
            }

    inventory = build_inventory(reg_path, root, verify_results=verify_results)
    ready, missing = sources_ready_for_build(inventory, registry)
    inv_csv, status_md = _output_paths(cfg, root)
    write_csv(inv_csv, inventory, INVENTORY_COLUMNS)
    write_data_status_report(
        status_md,
        inventory=inventory,
        ready=ready,
        missing=missing,
        map_built=map_built,
    )
    return {
        "ready": ready,
        "missing": missing,
        "inventory_csv": inv_csv,
        "data_status_md": status_md,
        "inventory": inventory,
    }


def _download_url(url: str, dest: Path, timeout: float = 120.0) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        import requests

        resp = requests.get(url, timeout=timeout, stream=True)
        resp.raise_for_status()
        with dest.open("wb") as fh:
            for chunk in resp.iter_content(chunk_size=65536):
                if chunk:
                    fh.write(chunk)
        return
    except ImportError:
        pass

    req = urllib.request.Request(url, headers={"User-Agent": "TDF_NGC2403/Stage6A"})
    with urllib.request.urlopen(req, timeout=timeout) as resp, dest.open("wb") as fh:
        fh.write(resp.read())


def run_download(
    config_path: Path,
    *,
    repo_root: Path | None = None,
    strict: bool = False,
) -> dict[str, Any]:
    root = repo_root or REPO_ROOT
    cfg = load_config(config_path)
    reg_path = _registry_path(cfg, root)
    registry = load_registry(reg_path)

    attempted = 0
    downloaded = 0
    manual: list[str] = []

    for src in registry["sources"]:
        comp = src["component"]
        url = src.get("candidate_download_url")
        local = resolve_path(src["expected_local_path"], root)

        if not url:
            manual.append(comp)
            if src.get("status") in (None, "missing"):
                update_registry_source(registry, comp, status="manual_required")
            print(f"  {comp}: no candidate_download_url — manual staging required")
            if src.get("manual_download_instructions"):
                print(src["manual_download_instructions"].strip())
            continue

        attempted += 1
        print(f"  {comp}: downloading from {url}")
        try:
            _download_url(url, local)
            vr = verify_fits_for_component(local, comp, src, strict_identity=True)
            checksum = sha256_file(local)
            size = local.stat().st_size
            status = "verified" if vr.ok else ("downloaded" if vr.fits_readable else "rejected")
            update_registry_source(
                registry,
                comp,
                status=status,
                checksum_sha256=checksum,
                file_size_bytes=size,
                verified_at_utc=utc_now_iso() if vr.ok else None,
                notes=vr.notes,
            )
            if vr.ok:
                downloaded += 1
            else:
                print(f"  {comp}: download read but verification failed: {vr.notes}", file=sys.stderr)
        except (urllib.error.URLError, OSError, ValueError) as exc:
            update_registry_source(
                registry,
                comp,
                status="manual_required",
                notes=f"Download failed: {exc}",
            )
            print(f"  {comp}: download failed: {exc}", file=sys.stderr)

    save_registry(reg_path, registry)
    result = run_check(config_path, repo_root=root)
    result["download_attempted"] = attempted
    result["download_verified"] = downloaded
    result["manual_required"] = manual

    if strict and manual and attempted == 0:
        result["strict_failure"] = True
    else:
        result["strict_failure"] = False

    return result


def run_verify(config_path: Path, *, repo_root: Path | None = None) -> dict[str, Any]:
    root = repo_root or REPO_ROOT
    cfg = load_config(config_path)
    reg_path = _registry_path(cfg, root)
    registry = load_registry(reg_path)

    verify_results: dict[str, dict[str, Any]] = {}
    for src in registry["sources"]:
        comp = src["component"]
        local = resolve_path(src["expected_local_path"], root)
        vr = verify_fits_for_component(local, comp, src, strict_identity=True)
        row = vr.as_inventory_dict()
        row["exists"] = local.is_file()
        if local.is_file():
            row["file_size_bytes"] = local.stat().st_size
            row["checksum_sha256"] = sha256_file(local)
        verify_results[comp] = row

        if local.is_file():
            update_registry_source(
                registry,
                comp,
                status=vr.status,
                checksum_sha256=row.get("checksum_sha256") or None,
                file_size_bytes=row.get("file_size_bytes") or None,
                verified_at_utc=utc_now_iso() if vr.ok else None,
                notes=vr.notes,
            )
        elif src.get("status") not in ("manual_required",):
            update_registry_source(registry, comp, status="missing", notes=vr.notes)

    save_registry(reg_path, registry)
    result = run_check(config_path, repo_root=root)
    result["verify_results"] = verify_results
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="NGC 2403 2D FITS acquisition (Stage 6A)")
    parser.add_argument("--config", type=Path, default=REPO_ROOT / "configs/ngc2403_tau_map_2d.yaml")
    parser.add_argument("--check", action="store_true", help="Check local FITS staging (no network)")
    parser.add_argument("--download", action="store_true", help="Attempt configured downloads")
    parser.add_argument("--verify", action="store_true", help="Verify staged FITS identity and readability")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit nonzero if download cannot proceed (no URLs or all manual)",
    )
    args = parser.parse_args(argv)

    if not (args.check or args.download or args.verify):
        args.check = True

    try:
        if args.download:
            print("NGC 2403 2D data download (Stage 6A)...")
            result = run_download(args.config, strict=args.strict)
            print(f"Download complete. Verified={result.get('download_verified', 0)}")
        elif args.verify:
            print("NGC 2403 2D data verify (Stage 6A)...")
            result = run_verify(args.config)
        else:
            print("NGC 2403 2D data check (Stage 6A)...")
            result = run_check(args.config)

        print(f"Ready for build: {result['ready']}")
        print(f"  inventory: {result['inventory_csv']}")
        print(f"  status: {result['data_status_md']}")
        for msg in result.get("missing", []):
            print(f"  PENDING: {msg}", file=sys.stderr)

        if result.get("strict_failure"):
            return 1
        if args.verify and not result["ready"]:
            return 1 if any(
                r.get("status") == "rejected" for r in result.get("inventory", [])
            ) else 0
        return 0

    except (ValueError, FileNotFoundError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
