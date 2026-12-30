"""Check fixed inputs and trusted HIA tools. No produced object is loaded or run."""
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT, BIN = (Path(p).resolve(strict=True) for p in sys.argv[1:])
sys.path.insert(0, str(ROOT))
from hepta.hia_agent_assembly import _BLOCK, _FUNCTION, assemble_program
from hepta.hia_program import verify_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_opcodes import opcode_spec, opcode_catalog
from hepta.hia_schema import PRIMITIVE_FEATURES, SCHEMA_V6, SCHEMA_V8
from hepta.object_symbols import inspect_object_symbols

OPS = {"const", "int.cast", "int.neg.checked", "int.add.checked", "int.sub.checked",
       "int.div.checked", "int.rem.checked", "compare.ge", "compare.gt", "compare.ne",
       "compare.lt", "bool.and", "bool.or", "select"}
TYPES = {"i32", "i64", "bool"}


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def pinned(manifest, directory):
    result = {}
    for line in (HERE / manifest).read_text().splitlines():
        expected, name = line.split("  ")
        path = directory / name
        require(not path.is_symlink() and digest(path.read_bytes()) == expected, name)
        result[name] = expected
    return result


def invoke(name, data, *args, reject=False):
    child = subprocess.run([BIN / name, *args], input=data, capture_output=True, timeout=65,
                           env={"LC_ALL": "C", "PATH": "", "TMPDIR": str(BIN.parent)})
    if reject:
        require(child.returncode in (2, 3) and not child.stdout, (name, child.returncode, "refusal"))
        return child.returncode
    require(child.returncode == 0 and not child.stderr, (name, child.returncode, child.stderr[:100]))
    return child.stdout


def shorten(raw):
    # These four sources use only const and repeated entry signatures.
    result = []
    entry = None
    for raw_line in raw.decode().splitlines(keepends=True):
        line = raw_line.strip()
        out = line
        fn, block = _FUNCTION.fullmatch(line), _BLOCK.fullmatch(line)
        if line.startswith("hia-asm.v1 "):
            out = line.replace("hia-asm.v1 ", "hia-asm.v2 ", 1)
        elif fn:
            entry = fn.group(5), fn.group(2)
        elif block and block.groups() == entry and len(block.group(2)) > 1:
            out = f"block {entry[0]}(*)"
        elif match := re.fullmatch(r'([^=]+) = const\(\) \{"value":(-?[0-9]+|true|false|null)\}', line):
            out = f"{match[1]} = const {match[2]}"
        if line == "end":
            entry = None
        result.append(raw_line if line == out else raw_line.replace(line, out, 1))
    short = "".join(result).encode()
    require(b"(*)" in short and b" = call(" not in short and b" = const()" not in short, "fixture syntax")
    return short


def scope(document):
    fn, = document["functions"]
    require(document["exports"] == ["target"] and fn["name"] == "target"
            and [x["type"] for x in fn["params"]] == ["i32", "i32"]
            and fn["returns"] == ["i32"] and fn["effects"] == ["trap"]
            and "return_loans" not in fn, "scalar interface")
    seen = set()
    for block in fn["blocks"]:
        require(block["term"]["op"] in {"jump", "branch", "ret"}, "terminator")
        require(all(x["type"] in TYPES for x in block["params"]), "block parameters")
        for ins in block["ops"]:
            require(ins["op"] in OPS and all(x["type"] in TYPES for x in ins["out"]), "instruction")
            seen.add(ins["op"])
    return seen


def contract():
    require(PRIMITIVE_FEATURES[SCHEMA_V8] - PRIMITIVE_FEATURES[SCHEMA_V6]
            == {"recursive_chain", "parameter_loan_returns"}, "feature delta")
    left, right = (opcode_catalog(s) for s in (SCHEMA_V6, SCHEMA_V8))
    for key in ("terminators", "conditional_effects", "signature_rules", "word_bits"):
        require(left[key] == right[key], key)
    for group in ("scalar", "integer", "equality"):
        require(left["type_groups"][group] == right["type_groups"][group], group)
    shared = {}
    for op in sorted(OPS):
        spec = opcode_spec(op, SCHEMA_V6)
        require(spec == opcode_spec(op, SCHEMA_V8) and spec.resource_transition == "none"
                and spec.since <= 6 and not spec.guards, op)
        shared[op] = asdict(spec)
    return digest(json.dumps(shared, sort_keys=True, separators=(",", ":")).encode())


def positive(name, raw):
    v2 = shorten(raw)
    six = invoke("frontend", raw)
    require(six == invoke("frontend", v2), "different native frontend graphs")
    require(invoke("admit", six) == b"", "standalone v6 verdict")
    require(invoke("elf", six, "compile", reject=True) == 2, "old JSON gate")
    eight = invoke("gate", six)
    require(six.startswith(b'{"schema":"hepta.hia.program.v6",') and
            eight == six[:30] + b"8" + six[31:], "schema substitution")
    require(invoke("admit", eight) == b"", "standalone v8 verdict")
    checked = assemble_program(raw)
    require(checked.canonical_bytes == assemble_program(v2).canonical_bytes
            == verify_program(json.loads(six)).canonical_bytes, "source disagreement")
    lifted = verify_program(json.loads(eight))
    doc = checked.as_dict()
    require(doc["schema"] == SCHEMA_V6 and dict(doc, schema=SCHEMA_V8) == lifted.as_dict(), "graph drift")
    seen = scope(doc)
    require(scope(lifted.as_dict()) == seen, "scope drift")

    # An independent hosted backend must see no change from the schema substitution.
    host = emit_program_machine(checked)
    require(host.object_bytes == emit_program_machine(lifted).object_bytes, "hosted v6/v8 drift")
    native = invoke("assemble.sh", raw)
    require(native == invoke("assemble.sh", v2) == invoke("elf", eight, "compile"), "native drift")
    for spelling in (raw, v2):
        require(invoke("elf", spelling, "assemble", reject=True) == 2, "old v6 gate")
        lifted_text = spelling.replace(SCHEMA_V6.encode(), SCHEMA_V8.encode(), 1)
        require(native == invoke("elf", lifted_text, "assemble"), "native v8 control")
    symbols = inspect_object_symbols(native, "ELF64", 62)
    require(native[16:18] == b"\x01\x00" and symbols["defined"] == {"target"} and
            symbols["undefined"] == set(), "relocatable ELF export")
    blocks = doc["functions"][0]["blocks"]
    return {"name": name, "v1_sha256": digest(raw), "v2_sha256": digest(v2),
            "v6_core_sha256": checked.sha256, "v8_core_sha256": lifted.sha256,
            "blocks": len(blocks), "operations": sum(len(b["ops"]) for b in blocks),
            "host_v6_v8_same_sha256": digest(host.object_bytes), "native_bytes": len(native),
            "native_v1_v2_same_sha256": digest(native)}, seen


def controls(source):
    records = {}

    def test(label, data, stage):
        payload = data
        for tool in ("frontend", "gate"):
            if tool == stage:
                if tool == "gate":
                    if label.startswith("invalid-"):
                        invoke("admit", payload, reject=True)
                    elif label == "oversized":
                        require(len(payload) > 65536, "oversized control")
                    else:
                        require(invoke("admit", payload) == b"", "valid out-of-profile Core")
                invoke(tool, payload, reject=True)
                break
            payload = invoke(tool, payload)
        records[label] = [stage, invoke("assemble.sh", data, reject=True)]

    test("empty", b"", "frontend")
    test("garbled", source.replace(b"hia-asm.v1", b"hia-asm.v0"), "frontend")
    for version in (7, 8):
        test(f"wrong-v{version}", source.replace(b"program.v6", f"program.v{version}".encode()), "gate")
    for label, old, new in (
        ("invalid-ssa", b"ret(result)", b"ret(unbound)"),
        ("invalid-types", b"ret(result)", b"ret(floor)"),
        ("invalid-cfg", b"ret(result)", b"jump absent(result)"),
        ("invalid-effects", b"effects(trap)", b"effects()"),
        ("invalid-literal", b'{"value":0}', b'{"value":9223372036854775808}'),
        ("different-export", b"target", b"other"),
        ("no-export", b"exports(target)\n", b""),
        ("different-signature", b"arg230:i32", b"arg230:i64"),
        ("unsupported-operation", b"int.sub.checked", b"int.mul.checked"),
        ("unsupported-comparison", b"compare.gt", b"compare.eq"),
        ("unsupported-local", b"  ret(result)", b'  unused:u32 = const() {"value":1}\n  ret(result)'),
        ("self-call", b"  ret(result)", b'  rec:i32 = call(arg230,arg231) {"function":"target"}\n  ret(rec)'),
    ):
        test(label, source.replace(old, new), "gate")
    test("two-functions", source + b"fn extra() -> (i32) effects() entry(b0)\nblock b0()\n"
         b'  x:i32 = const() {"value":0}\n  ret(x)\nend\n', "gate")
    test("oversized", source.replace(b"  ret(result)", b"".join(
        f'  extra{i}:i32 = const() {{"value":0}}\n'.encode() for i in range(900)) +
        b"  ret(result)"), "gate")
    return records


def main():
    pins = pinned("commands.sha256", BIN)
    require((HERE / "commands.sha256").read_bytes() == (BIN / "commands.sha256").read_bytes()
            and (HERE / "assemble.sh").read_bytes() == (BIN / "assemble.sh").read_bytes(), "launcher")
    folder = ROOT / "benchmarks/hia_upstream_factorial"
    examples = pinned("examples.sha256", folder)
    records, coverage = [], set()
    for file in examples:
        row, seen = positive(file, (folder / file).read_bytes())
        records.append(row)
        coverage.update(seen)
    require(coverage == OPS and len(records) == 4, "operation coverage")
    independent = b"""hia-asm.v1 hepta.hia.program.v6 portable_offset
exports(target)
fn target(x:i32,y:i32) -> (i32) effects(trap) entry(b0)
block b0(x:i32,y:i32)
  difference:i32 = int.sub.checked(x,y)
  offset:i32 = const() {"value":13}
  result:i32 = int.add.checked(difference,offset)
  ret(result)
end
"""
    held_out, _ = positive("portable_offset", independent)
    controls_report = controls((folder / "floor_reference.hepta").read_bytes())
    print(json.dumps({"schema": "hepta.hia.experiment.v6-bridge.v1", "programs": records,
                      "commands": pins, "shared_opcode_contract_sha256": contract(),
                      "controls": controls_report, "native_hia_input_spellings": 8,
                      "independent_example": held_out, "object_executed": False,
                      "hosted_comparisons_separate_from_native_path": True,
                      "machine_refinement_proved": False, "production_admission": False},
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
