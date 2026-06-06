#!/usr/bin/env python3
"""Wrapper script for NGC 2403 2D FITS staging (Stage 6A)."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.data_ingestion.ngc2403_2d_acquire import main

if __name__ == "__main__":
    raise SystemExit(main())
