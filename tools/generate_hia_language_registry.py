#!/usr/bin/env python3
"""Generate/check the common language, target, proof and MCP projections."""
from pathlib import Path
import argparse
import json
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from hepta.hia_language_registry import language_registry, mcp_schema_projection, render_language_reference


def outputs():
    return {
        "docs/HIA_LANGUAGE_REGISTRY.json": json.dumps(language_registry(), indent=2, sort_keys=True) + "\n",
        "docs/HIA_MCP_SCHEMA_PROJECTION.json": json.dumps(mcp_schema_projection(), indent=2, sort_keys=True) + "\n",
        "docs/HIA_LANGUAGE_REGISTRY.md": render_language_reference()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    stale = []
    for name, text in outputs().items():
        path = ROOT / name
        if args.check:
            if not path.is_file() or path.read_text(encoding="utf-8") != text:
                stale.append(name)
        else:
            path.write_text(text, encoding="utf-8")
    if stale:
        print("Language registry drift: " + ", ".join(stale), file=sys.stderr)
        return 1
    print("Language registry checked" if args.check else "Language registry generated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
