"""Deterministic workloads outside the historical .hepta tuning population."""
import hashlib
import json
from pathlib import Path


def assembly(index, revision):
    """One typed SSA graph with random previous operands, constants, names and operators."""
    ops = ("int.add.wrap", "int.sub.wrap", "int.mul.wrap", "bit.and", "bit.or", "bit.xor")
    alphabet = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_"
    lines = [f"hia-asm.v1 hepta.hia.program.v8 unseen_{index}",
             "fn compute(x:u64,y:u64) -> (u64) effects() entry(start)", "block start(x:u64,y:u64)"]
    names = ["x", "y"]
    for k in range(512):
        bits = hashlib.shake_256(f"{revision}/untuned/{index}/{k}".encode()).digest(64)
        suffix = "".join(alphabet[b % len(alphabet)] for b in bits[16:16+bits[0] % 32])
        name = "aB_z"[bits[1] % 4] + str(k) + "_" + suffix
        if bits[2] % 4 == 0:
            val = int.from_bytes(bits[3:11], "little")
            expression = 'const() {"value":' + str(val) + '}'
        else:
            left = names[int.from_bytes(bits[4:6], "little") % len(names)]
            right = names[int.from_bytes(bits[6:8], "little") % len(names)]
            expression = f"{ops[bits[3] % len(ops)]}({left},{right})"
        lines.append(f"  {name}:u64 = {expression}")
        names.append(name)
    lines.extend((f"  ret({names[-1]})", "end"))
    return ("\n".join(lines) + "\n").encode()


def workloads(tree, run):
    from hepta.hia_agent_assembly import assemble_program
    historical = {json.loads(line)["sha256"] for line in (run.HERE / "results/files.jsonl").read_bytes().splitlines()}
    cases = []
    for index in range(160):
        raw = assembly(index, run.REV)
        run.require(run.digest(raw) not in historical, "overlap in generated corpus")
        program = assemble_program(raw.decode("ascii"))
        cases.append((f"generated-{index}", raw, program.sha256))
    run.require(len({raw for _, raw, _ in cases}) == len(cases), "duplicate generated input")
    yield "generated", cases
    # All actual .json files, independent of schema. Retain the original
    # bytes and do not divide an oversized document into smaller pieces.
    cases = []
    for path in sorted(Path(tree).rglob("*.json")):
        if path.is_file():
            raw = path.read_bytes()
            run.require(run.digest(raw) not in historical, "historical source appears as JSON")
            cases.append((path.relative_to(tree).as_posix(), raw, None))
    yield "json", cases
