# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Strictly fixed text -> native Core, objects, reference bytes and receipts."""
from base64 import b64encode, b64decode
from hashlib import sha256
import json
import lzma
from pathlib import Path
import sys

X64, ARM, ANDROID, MAC, IOS, WIN = TARGETS = (
    "x86_64-unknown-linux-gnu", "aarch64-unknown-linux-gnu", "aarch64-linux-android",
    "arm64-apple-macos13", "arm64-apple-ios16.0", "x86_64-pc-windows-msvc")
SOURCE = "b7e452b89600ebd25b9ceb9f8702856a516504828aaf1168163f7c0b9db6fdc4"
AGENT = "6cfeba222227ac8995c2b102efc025d71a18c0fecb83180f6f2de61762393c70"


def need(ok, name):
    if not ok:
        raise ValueError(name)


def digest(data):
    return sha256(data).hexdigest()


def verify(file, identity):
    data = file.read_bytes()
    need(digest(data) == identity and not file.is_symlink(), file.name)
    return data


def compact(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def unpack(file, identity):
    d = lzma.LZMADecompressor(memlimit=64 << 20)
    raw = d.decompress(file.read_bytes(), max_length=2 << 20)
    need(d.eof and not d.unused_data and digest(raw) == identity, file.name)
    data = json.loads(raw)
    need(compact(data) == raw, "canonical packet")
    return data


def b64(data):
    return b64encode(data).decode("ascii")


def raw(s):
    return b64decode(s, validate=True)


def generate(session, cases):
    # Capture responses from this single-purpose session. No existing service is changed.
    requests = {}
    native = session.invoke

    def record(name, data):
        result = native(name, data)
        need(requests.setdefault((name, data), result) == result, "inconsistent responses")
        return result

    def emit(mode, target, payload):
        return requests[("hia-cross", (mode+" "+target+"\n").encode()+payload)]

    session.invoke = record
    try:
        rows = []
        for case in cases:
            flow = case["flow"]
            for target in TARGETS:
                flow_req = dict(profile="flow", source=flow, target=target)
                baseline = session.call("hia_emit", flow_req)["artifact"]
                core = session.call("hia_core", dict(source=flow))
                need(not core["unknown_opcodes"], "opcode")
                data = requests["frontend", flow.encode()]
                need(digest(data) == core["raw_sha256"], "captured Core")
                row = dict(case=case["case"], target=target, core=b64(data),
                           baseline=baseline["base64"], plans=[])
                for plan in case["plans"]:
                    plan_data = plan.encode()
                    pair = session.call("hia_pair", dict(source=flow, target=target, plan=plan))
                    need(pair["proof"] == "none" and pair["selection"] == "none" and
                         not pair["execution"] and pair["baseline"] == baseline and
                         pair["core_sha256"] == digest(data), "not a proof decision")
                    obj = pair["candidate"]["base64"]
                    checked_target = pair["checked_target"]
                    checked = raw(obj) if target == WIN else emit("reg", checked_target, plan_data)
                    payload = plan_data.splitlines(keepends=True)[0]+checked
                    if target == WIN:
                        receipt = requests["wcheck", payload]
                    else:
                        receipt = emit("check", checked_target, payload)
                    need(digest(receipt) == pair["receipt_sha256"] and
                         receipt[64:] == checked, "captured receipt")
                    item = dict(artifact=obj, receipt=b64(receipt))
                    if target == WIN:
                        item["sysv"] = b64(session.emit("reg", X64, plan_data))
                    row["plans"].append(item)
                rows.append(row)
        need(len(rows) == 144 and sum(len(r["plans"]) for r in rows) == 156, "counts")
        return rows
    finally:
        session.invoke = native


def capture(kit, input_file):
    return build(kit, unpack(input_file, SOURCE))


def build(kit, cases):
    need(digest(compact(cases)) == SOURCE, "only the fixed arithmetic inputs")
    verify(kit/"agent.py", AGENT)
    sys.path.insert(0, str(kit))
    import agent
    session = agent.Syntax(kit)
    need(tuple(agent.TARGETS) == TARGETS, "targets")
    products = generate(session, cases)
    return dict(source=SOURCE, host=MAC, agent=AGENT, images=agent.PINS, rows=products)


def main(kit, input_file, output):
    data = compact(capture(kit, input_file))
    print(len(data), digest(data))
    with output.open("xb") as f:
        f.write(lzma.compress(data))


if __name__ == "__main__":
    main(*(Path(s).resolve() for s in sys.argv[1:]))
