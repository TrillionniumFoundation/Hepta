# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compare each indexed interval with actual native previews for every result pair."""
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hoist as h
from moves import IMAGE, SOURCE, Index
from moves_corpus import expanded
from qualify_hoist import CASES, CROSS, DAG, EXAMPLE, TEMPLATE, WIDTHS
from rename import digest, pinned, require, wire
from rename_corpus import native

EMPTY = """hia-asm.v2 hepta.hia.program.v9 empty
fn run() -> () effects() entry(entry)
block entry(*)
  ret()
end
"""


def controls(root, tool, mover):
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program_with_map, canonicalize_assembly
    pinned(tool, IMAGE)
    pinned(mover, h.IMAGE)
    self_source = pinned(tool.with_name("moves.hepta"), SOURCE)
    self_index = Index(self_source, *assemble_program_with_map(self_source))
    report = self_index.verify(tool)
    require(self_index.expected == tool.with_name("self.moves").read_bytes(), "self table")
    decorated = EXAMPLE.replace("  # ", "\t# 雪 ").replace("\n", "\r\n").rstrip("\r\n")
    repeated = EXAMPLE + EXAMPLE[EXAMPLE.index("fn mix"):].replace("fn mix", "fn other")
    cases = dict(empty=EMPTY, dag=DAG, widths=WIDTHS, block=CROSS, repeated=repeated, crlf=decorated)
    for label, (effects, middle, rest) in CASES.items():
        cases[label] = TEMPLATE.format(effects=effects, between=middle, rest=rest)
    counts = Counter()
    logs = []
    for key, text in cases.items():
        reference = None
        for source in (text, canonicalize_assembly(text)["source"]):
            raw = source.encode()
            program, locations = assemble_program_with_map(raw)
            table = Index(raw, program, locations)
            summary = table.verify(tool)
            pairs = expanded(table)
            state = [program.sha256, pairs, summary["results"], summary["movable_results"]]
            if reference is None:
                reference = state
            require(reference == state, "canonical pair set")
            current = []
            for row in table.results.values():
                fn, name = row["function"], row["name"]
                destinations = set(table.destinations(row))
                for other in table.results.values():
                    if other["function"] != fn or other["start"] >= row["start"]:
                        continue
                    before = other["name"]
                    if before in destinations:
                        candidate, preview = h.checked(mover, raw, program, locations, fn, name, before)
                        require(preview["evidence"]["crossed"] == row["op"] - other["op"],
                                "distance")
                        counts["accepted"] += 1
                        current.append([fn, name, before, digest(candidate)])
                    else:
                        require(native(mover, h.command(fn, name, before, raw)) == (2, digest(b"")),
                                "unlisted target")
                        counts["refused"] += 1
                        current.append([fn, name, before, None])
            require(sum(bool(i[-1]) for i in current) == table.count, "pair coverage")
            logs.append([key, summary, pairs, digest(wire(current))])
    for text in (EXAMPLE, canonicalize_assembly(EXAMPLE)["source"]):
        raw = text.replace("  independent:", "\n  independent:").encode()
        table = Index(raw, *assemble_program_with_map(raw))
        summary = table.verify(tool)
        require(table.count == 0 and table.results["mix", "independent"]["prior"] == 0, "layout fence")
        logs.append(["blank", summary])
    return dict(schema="hepta.experimental.hia.moves-controls.v1", cases=len(logs),
                native_previews=counts, self_report=report, image=IMAGE, source=SOURCE, mover=h.IMAGE,
                drivers={n: digest((HERE/n).read_bytes()) for n in
                         ("moves.hia.inc", "moves.sh", "moves.py", "moves_corpus.py",
                          "qualify_moves.py", "qualify_hoist.py", "hoist.py", "hoist-example.hia.inc")},
                ordered_checks=digest(wire(logs)), executes_inputs=False, applied_moves=0)


if __name__ == "__main__":
    print(json.dumps(controls(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),
                     sort_keys=True, indent=2))
