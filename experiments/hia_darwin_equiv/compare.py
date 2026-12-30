# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compare Linux and Apple evidence, including canonical Core and distinct witnesses."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from capture import need, verify, compact, digest, SOURCE, TARGETS
from recheck import evidence


def compare(h):
    verify(h/"hepta/hia_program.py", "be01d89f00518a23ebd229a6fa906fec9fac00607f4b451b501a37c8b61ede11")
    verify(h/"hepta/hia_agent_assembly.py", "2c7c2a62ec3a118f7118bc586adc6dd53ce38c9a51f7997548a0f887c9b6f2a7")
    sys.path.insert(0, str(h))
    from hepta.hia_program import verify_program
    from hepta.hia_agent_assembly import assemble_program
    summary, baselines, answers = evidence()
    local = json.loads((HERE/"local.json").read_bytes())
    check = json.loads((HERE/"readback.json").read_bytes())
    cases = json.loads((HERE/"programs.json").read_bytes())
    need(digest(compact(cases)) == SOURCE == local["source"], "source")
    need(summary["mac_bundle"] == local["objects_sha256"] == check["mac_bundle"], "objects")
    need(local["forms_sha256"] == check["forms_sha256"] and
         local["counterexamples"] == check["counterexamples"], "local comparison")
    need(summary["counts"] == local["actual_candidates"] == check["bound_linux_results"] ==
         check["local_candidates"], "verdict counts")
    by_case = {}
    for i, row in enumerate(cases):
        original = row["original"].encode()
        program = (verify_program(original) if original.lstrip().startswith(b"{") else
                   assemble_program(original))
        need(local["programs"][i] == [row["case"], digest(program.canonical_bytes)],
             "canonical source Core")
        leaf = assemble_program(row["flow"].encode())
        for j, target in enumerate(TARGETS):
            base = baselines[len(TARGETS)*i+j]
            need(base[:2] == [row["case"], target] and base[5] == digest(leaf.canonical_bytes),
                 "canonical flow Core")
            for k in range(len(row["plans"])):
                by_case[(row["case"], target, k)] = True

    def witness(name, x, expected, proposal):
        need(expected != proposal and len(x) == 2, "witness")
        a, b = x
        if name == "pair":
            value, other = 3*(a+b)+10, 3*(a+b)+5
        else:
            need(name == "scale", "unexpected difference")
            value, other = 3*a+b, 3*a-b
        need((value & 0xffffffff, other & 0xffffffff) == (expected, proposal), "arithmetic")

    wrong = set()
    for name, target, index, note in local["counterexamples"]:
        witness(name, note["inputs"], note["original"], note["candidate"])
        wrong.add((name, target, index))
    for name, target, index, _, status, _, *counter in answers:
        key = name, target, index
        need(by_case.pop(key), "case")
        if status == "different":
            note, = counter
            witness(name, note["u32_arguments"], note["observed"], note["expected"])
            wrong.remove(key)
        else:
            need(status == "proved" and key not in wrong and not counter, "proof")
    need(not wrong and not by_case, "coverage")
    print("Same source Core, flow Core, object packet and per-candidate classifications.")
    print(len(cases), "sources,", len(baselines), "baselines,", len(answers), "candidates.")


if __name__ == "__main__":
    compare(Path(sys.argv[1]).resolve())
