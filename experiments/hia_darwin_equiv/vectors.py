# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Prepare fixed text inputs on Linux. No objects or proof results sent to the emitter."""
import json
import lzma
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from capture import need, digest, compact, verify, TARGETS, unpack


def models(h, folder):
    verify(h/"hepta/hia_program.py", "be01d89f00518a23ebd229a6fa906fec9fac00607f4b451b501a37c8b61ede11")
    verify(h/"hepta/hia_agent_assembly.py", "2c7c2a62ec3a118f7118bc586adc6dd53ce38c9a51f7997548a0f887c9b6f2a7")
    verify(folder/"graph.py", "d9fce718c1f750bd3161ef631349a60161786a6d4b788c7aa1a31c1ba5cca213")
    sys.path[:0] = [str(folder), str(h)]
    import graph
    need(graph.z.get_version_string() == "4.15.4", "solver")
    return graph


def main(h, runtime, folder, six, trace, out):
    graph = models(h, folder)
    verify(folder/"cases.py", "651b51e50e87148a04a8c5a280b010526b6997636675abb001c3e3ec5bed10b4")
    verify(runtime/"experiments/hia_agent_edits/calls.hepta",
           "1a503575ae6b6ec0e12d0e3e4c867e674b0b23b1e7a6bbbf18a1d7f7f8fcd0e2")
    import cases
    pair = json.loads(verify(folder/"pair.json",
                      "ceed5105e83b9eaafe42adc35d3fabb806265f97b8152973596097e6e0e54885"))
    choices = json.loads(verify(six/"choices.json",
                         "c91a0ff9782f8827c1597dfc993947913b31ef41160bdb87e1b69c8b20d93b89"))
    prior = unpack(trace, "270c841f122358da3cf495eda93e547358658b0ed82a22ee8360c0a3650ef4c8")
    records = []
    for role, req, _ in prior["trace"]:
        if (role == "hia_pair" and req.get("target") == TARGETS[0] and
                req["source"] != choices["source"]):
            src = req["source"]
            records.append(dict(case="arity%02d"%len(records), original=src, flow=src,
                                plans=[req["plan"]]))
    need(len(records) == 12, "v1/v2 typed arithmetic")
    records.append(dict(case="scale", original=choices["source"], flow=choices["source"],
                        plans=choices["plans"]))
    for name, original, flow, plans in cases.cases(h, runtime):
        records.append(dict(case=name, original=original.decode(), flow=flow, plans=plans))
    records.append(dict(case="pair", original=pair["original"], flow=pair["flow"], plans=pair["plans"]))
    need(len(records) == 24 and sum(len(r["plans"]) for r in records) == 26, "cases")
    for row in records:
        status, _ = graph.equivalent(row["original"].encode(), row["flow"].encode())
        need(status["action"] == "ProvedReturn", row["case"])
    raw = compact(records)
    print(len(raw), digest(raw))
    with out.open("xb") as f:
        f.write(lzma.compress(raw))


if __name__ == "__main__":
    main(*(Path(s).resolve() for s in sys.argv[1:]))
