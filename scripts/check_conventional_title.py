#!/usr/bin/env python3
"""Valida el título del PR como Conventional Commit (PR_TITLE)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from kbstack.policy import validate_conventional_title  # noqa: E402


def main() -> int:
    title = os.environ.get("PR_TITLE", "")
    errors = validate_conventional_title(title)
    if errors:
        print(f"Título de PR rechazado: {title!r}", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1
    print(f"Título de PR aceptado: {title}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
