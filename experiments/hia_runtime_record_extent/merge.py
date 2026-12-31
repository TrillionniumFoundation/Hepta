"""Verify two native receipts and recompute the cumulative ledger."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from replay import fixture

if __name__ == '__main__':
    with fixture() as suite:
        suite.merge()
