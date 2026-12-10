#!/usr/bin/env python3
"""Entrypoint de latexkb: python3 tools/kb.py <comando>."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from kbstack.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
