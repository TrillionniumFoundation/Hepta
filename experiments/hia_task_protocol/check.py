"""Compare native helper graphs with a separate reference implementation."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("tool", type=Path)
    args = cli.parse_args()
    sys.path.insert(0, str(args.root.resolve()))
    from hepta.hia_program_composite import _Elaborator

    exe = args.tool.resolve()
    digest = hashlib.sha256(exe.read_bytes()).hexdigest()
    if digest != "08eb3955f11f7e0c76b72e291b4c16f5fa72643e2848620baddb1d45f1c547b6":
        raise ValueError("unexpected helper executable")

    def invoke(body, accepted=True):
        raw = json.dumps(body, separators=(",", ":")).encode() if isinstance(body, dict) else body
        r = subprocess.run([exe], input=raw, capture_output=True, env={}, timeout=8)
        if r.stderr or r.returncode != (0 if accepted else 3 if len(raw) > 131072 else 2) or not accepted and r.stdout:
            raise RuntimeError((raw[:80], r.returncode, r.stdout[:80], r.stderr[:80]))
        if not accepted:
            return None
        reply = json.loads(r.stdout)
        expected = json.dumps(reply["helper"], sort_keys=True, separators=(",", ":")).encode()
        if r.stdout != b'{"serial":%d,"helper":%s}' % (reply["serial"], expected):
            raise ValueError("helper bytes differ from canonical encoding")
        return reply

    positives = negatives = 0
    graphs = set()
    rows = []
    for folder, name in (("hia_program", "cooperative_task"), ("hia_recursive_chain", "composite_v2")):
        doc = json.loads((args.root / "examples" / folder / (name + ".hepta")).read_bytes())
        task = next(t for t in doc["types"] if t["kind"] == "task")
        poll = next(f for f in doc["functions"] if f["name"] == task["poll"])
        step = next(t for t in doc["types"] if t["name"] == poll["returns"][0]["name"])
        ref = _Elaborator(doc)
        ref._reference_lower()
        actions = [op for (_, op) in ref.helper_names]
        if set(actions) != {"start", "poll", "cancel", "join", "close"}:
            raise ValueError("missing operation")

        def compare(src, op, start):
            oracle = _Elaborator(src)
            oracle.serial = start
            oracle._reference_helper(oracle.types.resolve(task["name"]), op)
            result = invoke(dict(document=src, op=op, serial=str(start)))
            if result != dict(serial=oracle.serial, helper=oracle.helpers[-1]):
                raise AssertionError((name, op, start))
            graphs.add(hashlib.sha256(json.dumps(result, sort_keys=True).encode()).hexdigest())
            return result

        alternate = deepcopy(doc)
        by_type = {t["name"]: t for t in alternate["types"]}
        by_type[step["name"]]["variants"].reverse()
        alternate["functions"].reverse()
        for role in ("poll", "cancel"):
            target = next(f for f in alternate["functions"] if f["name"] == task[role])
            target["name"] = by_type[task["name"]][role] = "custom_" + role
            target["effects"] = ["write"] if role == "cancel" else ["read", "trap"]
        for action, expected in zip(actions, ref.helpers, strict=True):
            serial = int(expected["name"].split("_")[-1])-1
            observed = compare(doc, action, serial)
            if observed["helper"] != expected:
                raise AssertionError("full-program helper mismatch")
            end = observed["serial"]
            rows.append([name, action, serial, end])
            for start in [0, 7, 1055, 8192 - (end-serial)]:
                compare(doc, action, start)
            compare(alternate, action, serial)
            positives += 6
            invoke(dict(document=doc, op=action, serial=str(8193-(end-serial))), False)
            negatives += 1

        def reject(**changes):
            body = dict(document=doc, op="poll", serial="0")
            body.update(changes)
            invoke(body, False)

        for serial in (0, "", "-1", "01", "8193", "00000", "x"):
            reject(serial=serial)
            negatives += 1
        reject(op="create")
        reject(extra=0)
        for key, value in [("poll", "missing"), ("cancel", task["poll"]), ("result", "buffer"),
                           ("params", ["U"]), ("state", "buffer")]:
            bad = deepcopy(doc)
            next(t for t in bad["types"] if t["kind"] == "task")[key] = value
            reject(document=bad)
        negatives += 7
    for raw in [b"null", b"{", b'{"op":1,"op":2}', b" " * 131073]:
        invoke(raw, False)
        negatives += 1
    print(json.dumps(dict(tool=digest, examples=rows, accepted=positives, unique=len(graphs),
                          refused=negatives), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
