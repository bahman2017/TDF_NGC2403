"""CLI: python -m src.tau_map_2d"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from src.tau_map_2d.tau_map_pipeline import REPO_ROOT, run_build_map, run_check_data

DEFAULT_CONFIG = REPO_ROOT / "configs/ngc2403_tau_map_2d.yaml"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="NGC 2403 real 2D τ-map construction (Stage 6)")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--check-data", action="store_true", help="Inspect FITS inventory only")
    parser.add_argument("--build-map", action="store_true", help="Build τ-map (requires real FITS)")
    args = parser.parse_args(argv)

    try:
        if args.build_map:
            outputs = run_build_map(args.config)
            print("NGC 2403 2D τ-map build complete (Stage 6).")
            for k, v in outputs.items():
                print(f"  {k}: {v}")
            return 0

        result = run_check_data(args.config)
        print(f"Data check complete. Ready={result['ready']}")
        print(f"  inventory: {result['inventory_csv']}")
        print(f"  status: {result['data_status_md']}")
        if result["missing"]:
            for msg in result["missing"]:
                print(f"  MISSING: {msg}", file=sys.stderr)

        if args.check_data or not result["ready"]:
            return 0 if args.check_data else 1

        outputs = run_build_map(args.config)
        print("NGC 2403 2D τ-map build complete (Stage 6).")
        for k, v in outputs.items():
            print(f"  {k}: {v}")
        return 0

    except FileNotFoundError as exc:
        print(exc, file=sys.stderr)
        return 1
    except (ValueError, ImportError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
