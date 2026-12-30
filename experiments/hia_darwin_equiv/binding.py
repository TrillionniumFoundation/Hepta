# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Bind every proof to original text, exact Mac output and the reviewed input packet."""
from struct import unpack_from
from capture import need, compact, digest, raw, ARM, WIN, MAC, IOS, ANDROID

MAC_BUNDLE = "8aaca4ac967c8413cf588ae4290c72d2395780dbad1b5499ca5073043e20a9a0"


def binding(agent, images, case, row, index):
    target = row["target"]
    base = raw(row["baseline"])
    text, _ = agent.text_of(base, target)
    flow = case["flow"].encode()
    core = raw(row["core"])
    plan = case["plans"][index]
    entry = row["plans"][index]
    obj = raw(entry["artifact"])
    body, _ = agent.text_of(obj, target)
    receipt = raw(entry["receipt"])
    checked = receipt[64:]
    _, arity, name = plan.splitlines()[0].split()
    need(unpack_from("<8s4Q", receipt) ==
         (b"HIAOKR01", int(arity), len(name), len(checked), len(body)), "receipt fields")
    req = dict(core=core.hex(), plan=plan, object=obj.hex(), target=target,
               baseline_text=text.hex(), source_sha256=digest(flow), baseline_sha256=digest(base),
               receipt_sha256=digest(receipt), image=images["hia-cross"],
               packet_sha256=MAC_BUNDLE, original_sha256=digest(case["original"].encode()),
               frontend_sha256=images["frontend"], plan_index=index, case=case["case"])
    if target in (MAC, IOS, ANDROID):
        need(agent.text_of(checked, ARM)[0] == body, "ARM reference")
        req.update(reference_elf=checked.hex(), reference_target=ARM,
                   candidate_emitter_sha256=images["mobile-reg"],
                   checker_sha256=images["mobile_check.py"])
    else:
        need(checked == obj, "native receipt")
    if target == WIN:
        req.update(sysv=raw(entry["sysv"]).hex(), win_checker_sha256=images["wcheck"])
    return compact(req), digest(body)


def short_record(case, target, index, reply):
    item = [case, target, index, reply["request_id"], reply["status"], reply["code_sha256"]]
    if item[-2] == "different":
        item.append(reply["witness"])
    return item
