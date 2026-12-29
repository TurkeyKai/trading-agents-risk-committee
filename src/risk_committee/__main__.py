"""Allow running as `python3 -m risk_committee`."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
