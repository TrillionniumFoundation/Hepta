#!/usr/bin/env python3
"""Deterministically generate/check the public catalog from the checker table."""
from pathlib import Path
import argparse
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from hepta.hia_language_registry import opcode_document_projections


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    outputs = {ROOT / name: text for name, text in opcode_document_projections().items()}
    stale = []
    for path, text in outputs.items():
        if args.check:
            if not path.is_file() or path.read_text() != text:
                stale.append(str(path.relative_to(ROOT)))
        else:
            path.write_text(text)
    if stale:
        print("Generated catalog drift: " + ", ".join(stale), file=sys.stderr)
        return 1
    print("Catalog/docs checked" if args.check else "Catalog/docs generated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
