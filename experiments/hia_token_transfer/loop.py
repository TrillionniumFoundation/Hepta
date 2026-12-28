"""Count static instructions along the successful mixed-word back edge."""
from collections import Counter
import json
from pathlib import Path
import re
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from transfer import attribute, measure, old, require, run, V


def classify(path):
    text = run.command("objdump", "-d", "-M", "intel", "--no-show-raw-insn", str(path)).decode()
    parsed = re.findall(r"^[ \t]*([a-f0-9]+):[ \t]+(\w+)[ \t]*([^\n]*)$", text, flags=re.MULTILINE)
    insns = [(int(p, 16), op, args) for p, op, args in parsed]
    # Spanning both masks excludes the other bounded loops in the object.
    loops = []
    for i, (end, op, args) in enumerate(insns):
        if op != "jmp" or not re.match(r"^[0-9a-f]+ ", args):
            continue
        target = int(args.split()[0], 16)
        if target >= end:
            continue
        body = [row for row in insns[:i+1] if row[0] >= target]
        literals = {a.split(",")[-1] for _, code, a in body if code == "movabs"}
        if {"0x8080808080808080", "0x5151515151515151"} <= literals:
            loops.append(body)
    body = min(loops, key=len)
    require(body[0][0] == int(body[-1][2].split()[0], 16), "missing loop target")
    require(all(op not in ("jmp", "ret", "call") for _, op, _ in body[:-1]), "nonlinear body")
    require(all(int(args.split()[0], 16) > body[-1][0] for _, op, args in body[:-1] if op.startswith("j")),
            "unexpected branch inside body")
    return {"start": hex(body[0][0]), "back_edge": hex(body[-1][0]), "instructions": len(body),
            "opcodes": dict(Counter(op if op != "rex" else args.split()[0] for _, op, args in body)),
            "frame_operands": sum("[rbp" in a for _, _, a in body),
            "register_copies": sum(op == "mov" and bool(re.fullmatch(r"r\w+,r\w+", args))
                                   for _, op, args in body)}


def main():
    data = json.loads((HERE/"results/measurements.json").read_bytes())["identity"]
    result = {"objdump": run.command("objdump", "--version").decode().splitlines()[0],
              "scope": "one full 8-byte word, no stop, at least 8 more bytes remain",
              "dynamic_profile": False}
    with tempfile.TemporaryDirectory(dir=HERE) as scratch:
        tmp = Path(scratch)
        tree, _ = V.snapshot(tmp, core_only=True)
        sys.path.insert(0, str(tree))
        from hepta.hia_agent_assembly import assemble_program
        from hepta.hia_program_native import emit_program_machine
        for key in ("direct", "context"):
            program = assemble_program(attribute.source(key == "context"))
            image = emit_program_machine(program, machine_plan=old.placement.tuned(program, measure.plan),
                                         foreign_buffer_exports=((key+"_tokens", run.LIMIT),))
            digest = run.digest(image.object_bytes)
            require(digest == data["build"]["objects"][key], "wrong measured image")
            path = tmp/(key+".o")
            path.write_bytes(image.object_bytes)
            result[key] = {"object_sha256": digest, **classify(path)}
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
