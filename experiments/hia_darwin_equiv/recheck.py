# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Regenerate exact products on Apple Silicon, check the fixed Linux verdicts and
perform an independent, local symbolic check on the six targets."""
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from binding import binding, MAC_BUNDLE
from capture import digest, compact, need, capture, unpack, SOURCE, verify, raw
from normal import check

SUMMARY = "798163b8f0133e4a0f940e879a6b197fb0d7a1674dee22cddf4e629e4cd664a6"


def evidence():
    m = json.loads(verify(HERE/"summary.json", SUMMARY))
    need(m["mac_bundle"] == MAC_BUNDLE and m["requests"] == SOURCE, "summary")
    lines = verify(HERE/"returns.jsonl", m["ledger"])
    answers = [json.loads(line) for line in lines.splitlines()]
    flows = [json.loads(line) for line in (HERE/"flows.jsonl").read_bytes().splitlines()]
    need(digest(compact(flows)) == m["baseline_stream"] and len(flows) == m["baseline_count"],
         "flow ledger")
    return m, flows, answers


def main(kit, source):
    m, flows, answers = evidence()
    packet = capture(kit, source)
    need(digest(compact(packet)) == MAC_BUNDLE and packet["images"] == m["mac"], "fresh objects")
    cases = unpack(source, SOURCE)
    import agent
    local = []
    controls = []
    checked = Counter()
    independent = Counter()
    cursor = 0
    for i, (row, flow) in enumerate(zip(packet["rows"], flows)):
        case = cases[i//len(agent.TARGETS)]
        name = case["case"]
        target = agent.TARGETS[i % len(agent.TARGETS)]
        baseline = raw(row["baseline"])
        text, _ = agent.text_of(baseline, target)
        need(flow[:4] == [name, target, digest(baseline), len(text)] and flow[4] > 0,
             "baseline identity")
        info = check(agent, case, row)
        local.append(info)
        for index, entry in enumerate(row["plans"]):
            request, code = binding(agent, packet["images"], case, row, index)
            answer = answers[cursor]
            cursor += 1
            need(answer[:4] == [name, target, index, digest(request)] and answer[5] == code,
                 "proof binding")
            status = answer[4]
            checked[status] += 1
            witness = info[3][index][1]
            verdict = "different" if witness else "proved"
            need(verdict == status, "independent model disagrees")
            independent[verdict] += 1
            if witness:
                controls.append([name, target, index, witness])
    need(cursor == len(answers) and checked == m["counts"] and len(local) == 144, "coverage")
    print(json.dumps(dict(mac_bundle=MAC_BUNDLE, summary=SUMMARY, bound_linux_results=checked,
                          local_flows=len(local), local_candidates=independent,
                          forms_sha256=digest(compact(local)), counterexamples=controls,
                          executed=False), indent=2, sort_keys=True))


if __name__ == "__main__":
    main(*(Path(s).resolve() for s in sys.argv[1:]))
