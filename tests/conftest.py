"""Pytest configuration.

ERIN ships as a PEP 420 namespace package split across multiple `src/`
roots (`packages/<pkg>/src`, `apps/*/src`). The individual distributions are
not all installed in the base venv, and tests must not hardcode an absolute
developer path. We make every `src` root importable here so tests run on any
machine and in CI without per-test `sys.path` hacks.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

_SRC_ROOTS = [
    REPO_ROOT,
    REPO_ROOT / "apps" / "api" / "src",
    *sorted((REPO_ROOT / "packages").glob("*/src")),
    *sorted((REPO_ROOT / "apps").glob("*/src")),
]

for _root in _SRC_ROOTS:
    _p = str(_root)
    if _root.exists() and _p not in sys.path:
        sys.path.insert(0, _p)
