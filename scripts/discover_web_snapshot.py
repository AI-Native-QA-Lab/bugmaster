#!/usr/bin/env python3
"""Discover web features from a supplied local HTML snapshot; no network access."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from bugmaster_core.web_snapshot_cli import main


if __name__ == "__main__":
    raise SystemExit(main())
