# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Decode a known object without trusting a caller-supplied path or running programs."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from emit import TARGETS, check, need

PINS = {"runtime": "9f6032ea5a4a2f01d22feaae050e218c36cb0d1418fcf1add5b9e622300daa1a",
        "hepta": "e002d4b9803731a735f962b4e4e77e247708eddf9c9c24bb056de64c0319c85e"}


def rows(group):
    need(group in PINS, "corpus")
    raw = check(HERE/(group+".jsonl"), PINS[group])
    return {item["path"]: item for item in map(json.loads, raw.splitlines())}


def describe(group, target, row, data):
    from readback import describe as read
    need(target in TARGETS and row is not None, "target or key")
    info = read(target, row, data)
    need(info["functions"] == row["symbols"] and info["exports"] == row["exports"], "symbols")
    info.update(corpus=group, link_reference_sha256=row["links"][TARGETS.index(target)],
                linked_by="LLD 21.1.8", executed=False)
    return info


def main(args):
    if len(args) != 3:
        raise ValueError("expected corpus, target and key")
    group, target, key = args
    return describe(group, target, rows(group).get(key), sys.stdin.buffer.read(1048577))


if __name__ == "__main__":
    sys.path.insert(0, str(HERE.parent/"hia_arm64_targets"))
    try:
        print(json.dumps(main(sys.argv[1:]), sort_keys=True))
    except ValueError as err:
        print(json.dumps(dict(error=str(err), executed=False)), file=sys.stderr)
        raise SystemExit(2)
