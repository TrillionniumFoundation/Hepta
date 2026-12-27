"""Rebuild the finite static corpus with HIA Core VM calls only."""
from dataclasses import dataclass
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View

EXECUTABLES_SHA = "002f2cad3bd62a061be70a8c1d29c4b42a97886032b67ec82bc8f2d3db4a18bf"
PIN = {
    HERE / "entry_calculate8.hepta": "0b241fc657983b336145fd163f9e3f8be63066b2530cfdff7dccf060f909f228",
    HERE / "elf_calculate8.hepta": "d0477c382149604b40984d7603ffae7fa0320b2885bc39c0172197afeda0f4f1",
    ROOT / "examples/hia_bootstrap/pair_select8.hepta": "17ac0ee70d478d609fd97901cd5a5d133b543978d5881dc201a112c652dcfc11",
    ROOT / "examples/hia_bootstrap/elf_static_linker.hepta": "39ce26a2f3e0e1c00f7cd1ffb99bb86c874ea58ea56ae58c8a779258b9ce905f",
    ROOT / "benchmarks/hia_checked_plan/minimum.hepta": "755a2602898569c2a483a1e1832434520118285b6afe16e99a9faeb9a8ee903b",
}
RELATIONS = ("eq", "ne", "lt", "le", "gt", "ge")
VALUES = (45, 0x8000002d)
ORDERS = ((0, 1), (1, 0), (0, 0), (1, 1))


def require(ok, what):
    if not ok:
        raise ValueError(what)


def digest(raw):
    return sha256(raw).hexdigest()


def sources():
    data = {p: p.read_bytes() for p in PIN}
    require({p: digest(raw) for p, raw in data.items()} == PIN, "unreviewed static fixture")
    data[HERE / "cold-static.json"] = (HERE / "cold-static.json").read_bytes()
    return {p.name: raw for p, raw in data.items()}


def _vm(program, data, capacity, scratch=0):
    vm = _Machine(program, 5_000_000, 0, None, 32)
    src = _Owner(-1, bytearray(data))
    dst = _Owner(-2, bytearray(b"\xa5" * (capacity + 8)))
    tmp = _Owner(-3, bytearray(scratch))
    result = vm.invoke(vm.functions["f0"], [_View(src, False), _View(dst, True), _View(tmp, True)])
    require(result == [capacity] and dst.data[capacity:] == b"\xa5" * 8 and src.data == data
            and not vm.allocation_attempts and vm.loans_started == vm.loans_ended, "VM input, extent or resources")
    return bytes(dst.data[:capacity])


def _subject(base, relation, reverse, expected):
    source = base.replace(b"compare.lt", b"compare." + relation.encode())
    if reverse:
        source = source.replace(b"select(lt,x,y)", b"select(lt,y,x)")
    checked = assemble_program(source)
    require(checked.sha256 == expected, "Core identity")
    doc = checked.as_dict()
    fn, = doc["functions"]
    block, = fn["blocks"]
    cmp, sel = block["ops"]
    require(doc["schema"] == "hepta.hia.program.v9" and fn["name"] == "calculate" and fn["effects"] == []
            and fn["params"] == block["params"] == [{"name": k, "type": "u32"} for k in ("x", "y")]
            and fn["returns"] == ["u32"] and cmp["op"] == "compare." + relation and cmp["args"] == ["x", "y"]
            and sel["op"] == "select" and sel["args"] == [cmp["out"][0]["name"], *(("y", "x") if reverse else ("x", "y"))]
            and block["term"] == {"op": "ret", "values": [sel["out"][0]["name"]]}, "Core shape")


@dataclass(frozen=True)
class Case:
    key: str
    relation: str
    reverse: bool
    leaf_first: bool
    x: int
    y: int
    expected: int
    status: int
    raw: bytes


def corpus(data):
    labels = json.loads(data["cold-static.json"])
    inventory = {k: row["executables"] for k, row in labels["valid"].items()}
    require(digest(json.dumps(inventory, sort_keys=True, separators=(",", ":")).encode()) == EXECUTABLES_SHA,
            "native executable inventory changed")
    require(labels["status"] == "PASS" and labels["executions"] == 192 and len(labels["valid"]) == 12
            and labels["values"] == list(VALUES) and labels["input_order_flags"] == list(map(list, ORDERS)),
            "prior native inventory")
    entry, encoder, writer, linker = (assemble_program(data[x + ".hepta"]) for x in
                                     ("entry_calculate8", "pair_select8", "elf_calculate8", "elf_static_linker"))
    callers = {bytes(f): _vm(entry, bytes(f), 752) for f in product((0, 1), repeat=3)}
    require({k.hex(): digest(v) for k, v in callers.items()} == labels["caller_objects"], "entry objects")
    seen = set()
    for i, relation in enumerate(RELATIONS):
        for reverse in (False, True):
            request = bytes([i, reverse])
            key = request.hex()
            row = labels["valid"][key]
            _subject(data["minimum.hepta"], relation, reverse, row["core_sha256"])
            text = _vm(encoder, request, 8)
            obj = _vm(writer, text, 664)
            require(text.hex() == row["text"] and digest(obj) == row["object_sha256"]
                    and len(row["executables"]) == 16, "calculation object or inventory")
            for pair, (left, right) in enumerate(ORDERS):
                answer = VALUES.index(row["expected_u32"][pair])
                for wrong, first in product((False, True), repeat=2):
                    z = answer ^ wrong
                    caller = callers[bytes([left, right, z])]
                    objects = (obj, caller) if first else (caller, obj)
                    wire = struct.pack("<8sQQQ", b"HIALNK01", 2, 5, 0) + b"entry"
                    wire += b"".join(struct.pack("<Q", len(v)) + v for v in objects)
                    raw = _vm(linker, wire, 4096, 16 << 20)
                    identity = digest(raw)
                    require(identity == row["executables"][pair * 4 + wrong * 2 + first]
                            and identity not in seen, "native and VM image differ or repeat")
                    seen.add(identity)
                    yield Case(key, relation, reverse, first, VALUES[left], VALUES[right], VALUES[z],
                               64 if wrong else 65, raw)
    require(len(seen) == 192, "incomplete static replay")
