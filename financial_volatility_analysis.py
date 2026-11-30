"""Backward-compatible entry point. Same as `bist-risk` / `python -m bist_risk`."""

from bist_risk.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
