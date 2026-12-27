"""Optional migration of the archived u64 plans, preserving all register, ordering and form choices."""

from pathlib import Path
import gzip
import hashlib
import json
import sys

ARCHIVE = "03e60ac1a8361910850557dbbcacb89f98438e2769e1b5fb7e9d2dac91b901be"
ABI = ("rdi", "rsi", "rdx", "rcx", "r8", "r9")


def convert(case):
    record = case["plan"]
    fn = json.loads(case["canonical_core"])["functions"][0]
    block = fn["blocks"][0]
    bindings = {p["name"]: reg for p, reg in zip(fn["params"], ABI)}
    lines = [
        "hia-leaf-plan.v1",
        "target x86_64-unknown-linux-gnu sysv-amd64",
        "core " + record["core_sha256"],
        "entry " + fn["name"],
    ]
    lines.extend(f"bind {name} {reg}" for name, reg in bindings.items())
    lines.append("align 16")
    ops = {r["out"][0]["name"]: r for r in block["ops"]}
    keys = {"int.add.wrap": "add", "int.sub.wrap": "sub", "int.mul.wrap": "imul"}
    suffix = {"reg": "", "imm8": ".i8", "imm32": ".i32"}
    for step in record["steps"]:
        name, dst, form = step["value"], step["target"], step["form"]
        op = ops.pop(name)
        if form == "literal":
            bindings[name] = "@" + name
            continue
        if op["op"] == "const":
            lines.append(f"{form} {dst} @{name} => {name}")
        else:
            a, b = op["args"][::-1] if step["swap"] else op["args"]
            if dst != bindings[a]:
                lines.append(f"mov {dst} {bindings[a]} => {a}")
            code = keys[op["op"]] + suffix[form]
            lines.append(f"{code} {dst} {bindings[b]} => {name}")
        bindings[name] = dst
    (ret,) = block["term"]["values"]
    if ops or bindings[ret] != record["return_from"]:
        raise ValueError("incomplete imported plan")
    if bindings[ret] != "rax":
        lines.append(f"mov rax {bindings[ret]} => {ret}")
    lines.append("ret")
    return {
        "name": case["case"],
        "source": case["source"],
        "plan": "\n".join(lines) + "\n",
        "object_sha256": hashlib.sha256(bytes.fromhex(case["object_hex"])).hexdigest(),
        "core_sha256": record["core_sha256"],
    }


def main():
    raw = Path(sys.argv[1]).read_bytes()
    if hashlib.sha256(raw).hexdigest() != ARCHIVE:
        raise ValueError("different archived plans")
    result = [convert(case) for case in json.loads(raw)["cases"]]
    data = json.dumps(result, sort_keys=True, separators=(",", ":")).encode()
    sys.stdout.buffer.write(gzip.compress(data, mtime=0))


if __name__ == "__main__":
    main()
