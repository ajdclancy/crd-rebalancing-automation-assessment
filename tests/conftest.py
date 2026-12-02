"""Pytest path bootstrap so `import rebalancing` works without install."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Pin Decimal working precision used by the AUT before any test arithmetic.
import rebalancing.calculation  # noqa: E402,F401
