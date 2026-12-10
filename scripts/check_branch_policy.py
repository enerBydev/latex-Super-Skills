#!/usr/bin/env python3
"""Valida la topología del PR (BASE_REF <- HEAD_REF)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from kbstack.policy import validate_branch_policy  # noqa: E402


def main() -> int:
    base = os.environ.get("BASE_REF", "")
    head = os.environ.get("HEAD_REF", "")
    errors = validate_branch_policy(base, head)
    if errors:
        print(f"Branch policy rechazó {head} -> {base}:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1
    print(f"Branch policy aceptó: {head} -> {base}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
