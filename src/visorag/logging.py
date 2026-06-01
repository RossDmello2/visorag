"""Minimal runtime logging helpers."""

from __future__ import annotations

import os


def log(message: str, level: str = "info") -> None:
    """Print notebook-style status messages unless quiet mode is enabled."""

    if os.environ.get("VISORAG_QUIET") == "1":
        return
    prefixes = {
        "info": "INFO",
        "success": "OK",
        "warn": "WARN",
        "error": "ERROR",
    }
    print(f"[{prefixes.get(level, level.upper())}] {message}")
