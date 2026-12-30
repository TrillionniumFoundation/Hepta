# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Closed arithmetic replay in trusted Linux processes. No HIA test object is executed."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from capture import verify, digest, need, compact, unpack, SOURCE, generate, raw, TARGETS, AGENT
from vectors import models
from binding import MAC_BUNDLE, binding, short_record

PINS = {
    "arm_model.py": "d3821bd6adf1bf7eb30236e6678a24f69c2ffc4b6053088f7dd970c676aefc75",
    "x86_model.py": "140610b56b3b8688c0e397064b8649d54eda504f8e44c0b70af5b476dce30ad5",
    "coff.py": "6560792406365bd3ba90977306a2659fa7a35a8453a7bd201e5c6e663ddacd1c",
    "register_check.py": "17ffdd6bac96b93e632b3a12e0daa7a3a3fb6cb59d256cc327a11460d6c1b8a8",
    "arm_read.py": "ce91349b5d7f3b46471d2d5b029ed81ad9c01629d1eb13236dc82b8a83fad7f9",
    "fixtures.py": "738cf8e52e314bed1f1d388007bf3779954cafa55dc5e6c9b023b86839c7d516",
    "proofbook.py": "7912ad30c9f85510eaa1dbfd82ea13b03dbd2802e983d20486d9a97b513e91ce",
    "worker.py": "dbee6fc85cc7513e7a4ae1730bef6c043c86a5c7f588e15e4003a85a3b1141c3",
    "mobile_check.py": "addc6977cc9f0679c1ec6b5851922b50c19381ddce781b2d7ccf4276e86cd23a"
}


def worker(kit, request, body):
    p = subprocess.run([sys.executable, "-IB", kit/"worker.py"], input=request, cwd=kit,
                       env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
                       timeout=18, capture_output=True)
    need(p.returncode == 0 and not p.stderr and 0 < len(p.stdout) <= 2048, "proof worker")
    reply = json.loads(p.stdout)
    need(reply["request_id"] == digest(request) and reply.get("code_sha256") == body and
         reply.get("z3") == "4.15.4" and reply["status"] in ("proved", "different"), "verdict")
    return reply


def vm_value(graph, args):
    from hepta.hia_program import execute_program
    actual = [bool(a & 1) if t == "bool" else a & 255 if t == "u8" else a
              for a, t in zip(args, graph.inputs, strict=True)]
    status = execute_program(graph.program, graph.name, actual)
    need(status["status"] == "returned", "VM arithmetic")
    return int(status["result"])


def reject_control(graph, source, flow, case):
    if case == "pair":
        wrong = flow.replace(b"const 10", b"const 5")
    elif flow.startswith(b"hia-asm.v1 "):
        wrong = flow.replace(b'const() {"value":0}', b'const() {"value":1}', 1)
    else:
        lines = flow.decode().splitlines()
        i = next(j for j, line in enumerate(lines) if " = const " in line)
        label, value = lines[i].rsplit(" ", 1)
        lines[i] = label+" "+str(int(value)^1)
        wrong = ("\n".join(lines)+"\n").encode()
    result, valid = graph.equivalent(source, wrong)
    need(valid is None and result["action"] == "Reject", "bad flow accepted")
    args = result["arguments"]
    original = vm_value(graph.Graph(source), args)
    proposed = vm_value(graph.Graph(wrong), args)
    need(original != proposed and (original, proposed) == (result["expected"], result["observed"]),
         "unreproduced graph witness")
    return [case, digest(wrong), args, original, proposed]


def check_witness(graph, case, reply, index):
    import fixtures
    witness = reply["witness"]
    args = witness["u32_arguments"]
    _, n, ops = fixtures.parts(case["plans"][index].encode())
    before = vm_value(graph.Graph(case["original"].encode()), args)
    after = vm_value(graph.Graph(case["flow"].encode()), args)
    alternative = fixtures.interpret(ops, args)
    need(n == len(args) and witness["comparison"] == "core_vs_proposal" and
         before == after == witness["observed"] and alternative == witness["expected"]
         and before != alternative, "VM and plan witness")


def references(folder, six):
    choices = json.loads(verify(six/"choices_report.json",
                         "e1ee4c66a9573089057c3d2e848833010e59bb57611bc57e30aaa696bbc3e87f"))
    pair = json.loads(verify(folder/"pair_report.json",
                      "1afcc133ab2aadfb5ab3fde10808dcf69784ce62c15fe9330315c844b04ededb"))
    prior = json.loads(verify(folder/"results.json",
                       "28994f87087e37b5e5d60037aa025d5e47b395609e511135d79b30de1be86040"))
    return {(r["case"], t["target"]): t for r in prior["cases"] for t in r["targets"]}, {
        **{("scale", r["target"]): r for r in choices},
        **{("pair", r["target"]): r["selection"] for r in pair}}


def verify_all(h, folder, six, syntax, kit, requests, packet, out):
    need(sys.flags.isolated and sys.flags.dont_write_bytecode, "use -IB")
    for name, pin in PINS.items():
        verify(kit/name, pin)
    verify(syntax/"reference.py", "7d069b46694e486418bb34d09235c3076a02df0ce56be32571d3c4aff852546b")
    verify(syntax/"agent.py", AGENT)
    graph = models(h, folder)
    sys.path[:0] = [str(syntax), str(kit)]
    from hepta.hia_program import verify_program
    from hepta.hia_agent_assembly import assemble_program
    from reference import Reference, IMAGES
    import agent
    cases = unpack(requests, SOURCE)
    mac = unpack(packet, MAC_BUNDLE)
    need(mac["source"] == SOURCE and mac["agent"] == AGENT and mac["images"] == agent.PINS,
         "packet")
    linux = generate(Reference(kit), cases)
    need(linux == mac["rows"], "platform bytes differ")
    prior, details = references(folder, six)
    counts = Counter()
    proof_lines = []
    failures = []
    flow_rows = []
    matched = []
    for pos, case in enumerate(cases):
        name = case["case"]
        source, flow = case["original"].encode(), case["flow"].encode()
        report, verified = graph.equivalent(source, flow)
        need(verified is not None and report["action"] == "ProvedReturn", "call graph")
        words, expected = verified
        failures.append(reject_control(graph, source, flow, name))
        for t, target in enumerate(TARGETS):
            row = mac["rows"][6*pos+t]
            need((row["case"], row["target"]) == (name, target), "order")
            core = verify_program(raw(row["core"]))
            need(core.canonical_bytes == assemble_program(flow).canonical_bytes, "Mac Core")
            obj = raw(row["baseline"])
            text, _ = agent.text_of(obj, target)
            paths = graph.verify_text(text, target, words, expected)
            flow_rows.append([name, target, digest(obj), len(text), paths, digest(core.canonical_bytes)])
            key = name, target
            both = details.pop(key, None)
            one = prior.pop(key, None)
            if both:
                need(both["baseline_sha256"] == digest(obj), "flow ledger")
            if one:
                need(one["flow_sha256"] == digest(obj) and one["flow_paths"] == paths,
                     "graph ledger")
            available = [(len(text), -1, digest(obj))]
            for index, plan in enumerate(case["plans"]):
                req, body = binding(agent, mac["images"], case, row, index)
                reply = worker(kit, req, body)
                obj2 = raw(row["plans"][index]["artifact"])
                length = len(agent.text_of(obj2, target)[0])
                if both:
                    note = both["attempts"][index]
                    need(note["candidate_sha256"] == digest(obj2) and
                         note["plan_sha256"] == digest(plan.encode()) and
                         note["candidate_bytes"] == length and
                         ((reply["status"] == "proved") == (note["proof"] == "live_u32_return")),
                         "prior proof and artifact")
                if reply["status"] == "different":
                    check_witness(graph, case, reply, index)
                else:
                    available.append((length, index, digest(obj2)))
                counts[reply["status"]] += 1
                proof_lines.append(short_record(name, target, index, reply))
            if both or one:
                shortest = min(available)
                need(shortest[2] == (both or one)["selected_sha256"], "prior choice")
                matched.append([name, target, *shortest])
    need(not prior and not details and len(matched) == 72, "prior coverage")
    need(counts == {"proved": 144, "different": 12} and len(flow_rows) == 144, "coverage")
    proof = b"".join(compact(line)+b"\n" for line in proof_lines)
    info = dict(solver=graph.z.get_version_string(), mac_bundle=MAC_BUNDLE, requests=SOURCE,
                baseline_count=len(flow_rows), baseline_stream=digest(compact(flow_rows)),
                choices=len(matched), selections=digest(compact(matched)), counts=counts,
                worker=PINS["worker.py"], linux=IMAGES, mac=agent.PINS, controls=failures,
                ledger=digest(proof), execution=False)
    out.mkdir(mode=0o700)
    (out/"returns.jsonl").write_bytes(proof)
    (out/"flows.jsonl").write_bytes(b"".join(compact(line)+b"\n" for line in flow_rows))
    (out/"summary.json").write_text(json.dumps(info, sort_keys=True, indent=2)+"\n")
    print(counts, len(matched), len(failures), digest(proof))


if __name__ == "__main__":
    verify_all(*(Path(s).resolve() for s in sys.argv[1:]))
