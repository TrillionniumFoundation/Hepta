"""Verify the retained test data without contacting an MCP server or executing objects."""
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine

RECORD = "a699ce483354d7fea56411c695cfb5572104076a51fd5cf6e385adcc0389b02b"
NAMES = ("source", "alternative", "same")


def digest(data):
    return sha256(data).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def section(raw, name, elf_type):
    require(raw[:7] == b"\x7fELF\x02\x01\x01" and struct.unpack_from("<HH", raw, 16) == (elf_type, 62),
            "not an x86-64 ELF of the expected kind")
    base, = struct.unpack_from("<Q", raw, 40)
    stride, count, strings = struct.unpack_from("<HHH", raw, 58)
    require(stride == 64 and base + count * stride <= len(raw) and strings < count, "bad section table")
    sections = list(struct.iter_unpack("<IIQQQQIIQQ", raw[base:base + count * stride]))
    entry = sections[strings]
    names = raw[entry[4]:entry[4] + entry[5]]
    text, = [s for s in sections if names[s[0]:].split(b"\0", 1)[0] == name]
    require(text[1] == 1 and text[2] == 6 and text[4] + text[5] <= len(raw), "code shape")
    return raw[text[4]:text[4] + text[5]]


def read():
    raw = (HERE / "observation.json").read_bytes()
    require(digest(raw) == RECORD, "observation changed")
    doc = json.loads(raw)
    objects, values = {}, {}
    cases = doc["workload"]["cases"]
    require(len(cases) == 8, "workload extent")
    for name in NAMES:
        row = doc["programs"][name]
        src = row["assembly"].encode()
        core = assemble_program(src)
        require(digest(src) == row["source_sha256"] and core.sha256 == row["core"], "source to Core")
        obj = b64decode(row["object_base64"], validate=True)
        body = section(obj, b".text", 1)
        identity = row["object"]
        require(len(obj) == identity["file_bytes"] and digest(obj) == identity["file_sha256"]
                and digest(body) == identity["sections"][".text"]["sha256"]
                and len(body) == identity["sections"][".text"]["size"], "object observation")
        objects[name] = obj
        values[name] = []
        for case in cases:
            vm = _Machine(core, 32, 0, None, 8)
            result = vm.invoke(vm.functions[case["function"]], case["arguments"])
            require(result == case["expected"]["values"] == [case["arguments"][0]], "return value")
            values[name].append((result[0], vm.steps))
    for name in ("alternative", "same"):
        comparison = doc["measurements"][name]
        require(not comparison["adopted"] and comparison["outcome"] == "unchanged"
                and comparison["baseline_bytes"] == comparison["candidate_bytes"] == 13720,
                "unexpected frozen decision")
        for i, (case, row) in enumerate(zip(cases, comparison["observations"], strict=True)):
            require(case["arguments"] == row["args"] and all(
                values[which][i] == (row[label + "_vm"], row["vm_steps"][pos])
                and row[label + "_native"] == row[label + "_vm"]
                for pos, (which, label) in enumerate((("source", "baseline"), (name, "candidate")))),
                "reported or replayed observation differs")
    direct, control = (doc["comparisons"][name] for name in ("alternative", "same"))
    query, = control["queries"]
    require(direct["worker_status"] == "unknown" and not direct["queries"]
            and control["worker_status"] == "proved" and query["result"] == "unsat"
            and digest(query["smt2"].encode()) == query["smt2_sha256"], "proof subject mismatch")
    return objects


if __name__ == "__main__":
    print(json.dumps({name: digest(obj) for name, obj in read().items()}, sort_keys=True))
