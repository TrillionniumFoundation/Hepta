"""Author complete consumer source relations from the actual R9 observation."""
from __future__ import annotations

import argparse
from difflib import SequenceMatcher
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools import hia_current_constructor_consumers as current

BASE = "82626afc11285db89630e832fda057d47e4b6c16"
BASE_TREE = "4c666151898aefae87ca96a918312734a19e0056"
SELF = "tools/author_hia_current_constructor_consumers.py"
pin, require, canonical = current.pin, current.require, current.canonical


def relation(before, after, *, graph=False):
    if graph:
        old_count, old = current.parse_graph(before)
        new_count, new = current.parse_graph(after)
        require(old_count == new_count and len(old) == len(new),
                "consumer changed a complete graph operation domain")
        edits, old_at, new_at = [], 24, 24
        for one, two in zip(old, new, strict=True):
            require(one[:3] == two[:3], "consumer changed an operation or operand")
            old_payload, new_payload = old_at + 32 + 8 * len(one[2]), new_at + 32 + 8 * len(two[2])
            if one[3] != two[3]:
                if len(one[3]) != len(two[3]):
                    edits.append({"old_offset": old_at + 24, "new_offset": new_at + 24,
                                  "old_hex": struct.pack("<Q", len(one[3])).hex(),
                                  "new_hex": struct.pack("<Q", len(two[3])).hex()})
                edits.append({"old_offset": old_payload, "new_offset": new_payload,
                              "old_hex": one[3].hex(), "new_hex": two[3].hex()})
            old_at, new_at = old_payload + len(one[3]), new_payload + len(two[3])
        require(old_at == len(before) and new_at == len(after), "complete graph extents differ")
    else:
        old, new = before.splitlines(keepends=True), after.splitlines(keepends=True)
        old_at, new_at = [0], [0]
        for line in old:
            old_at.append(old_at[-1] + len(line))
        for line in new:
            new_at.append(new_at[-1] + len(line))
        edits = [{"old_offset": old_at[i], "new_offset": new_at[a],
                  "old_hex": b"".join(old[i:j]).hex(), "new_hex": b"".join(new[a:b]).hex()}
                 for kind, i, j, a, b in SequenceMatcher(a=old, b=new, autojunk=False).get_opcodes()
                 if kind != "equal"]
    result = {"before": pin(before), "after": pin(after), "edits": edits}
    require(edits and current.project(before, result, reverse=False) == after
            and current.project(after, result, reverse=True) == before,
            "complete source relation does not invert and replay")
    return result


def build(root=ROOT):
    root = Path(root).resolve(strict=True)
    require(root == ROOT == current.ROOT, "author belongs to another physical source root")
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0")

    def git(*args):
        return subprocess.check_output(["git", "--no-replace-objects", "-C", str(root), *args],
                                       env=env, timeout=60)

    require(git("rev-parse", BASE + "^{tree}").decode().strip() == BASE_TREE,
            "complete public source predecessor tree differs")
    previous = {name: git("show", BASE + ":" + name) for name in current.PATHS}
    generated = current.generate(previous)
    rows = {name: relation(previous[name], generated[name], graph=name.endswith(".hiastd"))
            for name in current.PATHS}
    graphs = {}
    for name in (current.proof.RECIPE, current.consumer.GRAPH, current.ndu.GRAPH):
        publication_count, nodes = current.parse_graph(previous[name])
        _, after = current.parse_graph(generated[name])
        graphs[name] = {"publications": publication_count, "nodes": len(nodes),
            "comparisons": sum(row[0] in (8, 9) for row in nodes),
            "changed_payload_nodes": [index for index, (one, two) in enumerate(zip(nodes, after, strict=True))
                                      if one != two],
            "operation_and_operand_inventory_unchanged": True}
    profile = {"schema": "hepta.hia.current-constructor-consumer-sources.v1", "profile": current.PROFILE,
        "public_predecessor": BASE, "public_predecessor_tree": BASE_TREE,
        "author": {"path": SELF, **pin((root / SELF).read_bytes())},
        "relations": rows, "additions": {current.METADATA: pin(generated[current.METADATA])},
        "graphs": graphs, "package_inputs": 99, "package_publications": 8,
        "rank_source_files": 89, "rank_roles": 21,
        "q2_changed_record_ids": [1], "q2_changed_constants_per_catalog": 5,
        "native_operations_removed": False, "native_comparisons_removed": False,
        "native_limits_changed": False, **{name: False for name in current.FALSE_CLAIMS}}
    return generated, canonical(profile)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    generated, raw = build()
    own = ROOT / current.SELF
    text = own.read_text()
    lines = re.findall(r"^SOURCE_PROFILE_PIN = .*$", text, re.MULTILINE)
    require(len(lines) == 1, "one complete source-profile pin required")
    selected = text.replace(lines[0], "SOURCE_PROFILE_PIN = " + repr(pin(raw)))
    if args.write:
        for name, value in generated.items():
            path = ROOT / name
            if path.exists():
                prior = path.read_bytes()
                require(prior == value or name in current.PATHS
                        and pin(prior) == json.loads(raw)["relations"][name]["before"],
                        "occupied consumer is neither exact declared endpoint: " + name)
            path.write_bytes(value)
            require(path.read_bytes() == value, "complete author readback differs: " + name)
        (ROOT / current.SOURCE_PROFILE).write_bytes(raw)
        own.write_text(selected)
    else:
        require((ROOT / current.SOURCE_PROFILE).read_bytes() == raw and selected == text
                and all((ROOT / name).read_bytes() == value for name, value in generated.items()),
                "complete declared consumer source does not regenerate")
        current.predecessors()
    print(json.dumps({"profile": current.PROFILE, "relations": len(current.PATHS),
                      "generated_files": len(generated), "source_profile": pin(raw),
                      "complete_current_release_qualified": False}, sort_keys=True))


if __name__ == "__main__":
    main()
