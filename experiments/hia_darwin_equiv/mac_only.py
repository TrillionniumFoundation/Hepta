# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Mac-only proof by normalization for a fixed arithmetic set. No Linux report used."""
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from capture import need, digest, compact, build, raw, SOURCE, TARGETS
from calls import expression
from normal import check, core


def solve(kit):
    cases = json.loads((HERE/"programs.json").read_bytes())
    need(digest(compact(cases)) == SOURCE and len(cases) == 24, "input identity")
    packet = build(kit, cases)
    import agent
    session = agent.Syntax(kit)
    checked = Counter()
    forms = []
    failed = []
    documents = []
    for i, case in enumerate(cases):
        source = case["original"].encode()
        if not source.lstrip().startswith(b"{"):
            source = session.invoke("frontend", source)
        doc = json.loads(source)
        docs = digest(compact(doc))
        documents.append([case["case"], docs])
        expected = expression(doc)
        for j, target in enumerate(TARGETS):
            row = packet["rows"][len(TARGETS)*i+j]
            need(row["target"] == target and row["case"] == case["case"], "target")
            need(core(json.loads(raw(row["core"]))) == expected, "original vs flow Core")
            record = check(agent, case, row)
            forms.append(record)
            for index, (_, witness) in enumerate(record[3]):
                if witness:
                    checked["different"] += 1
                    failed.append([case["case"], target, index, witness])
                else:
                    checked["proved"] += 1
    return dict(source=SOURCE, objects_sha256=digest(compact(packet)), programs=documents,
                actual_flows=len(forms), actual_candidates=checked, counterexamples=failed,
                forms_sha256=digest(compact(forms)), executed=False)


if __name__ == "__main__":
    print(json.dumps(solve(Path(sys.argv[1]).resolve()), sort_keys=True, indent=2))
