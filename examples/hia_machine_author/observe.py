"""Compare the ordinary x86-64 machine encoder with cold B3 and public cases."""
import argparse
from collections import Counter
from contextlib import ExitStack
from hashlib import sha256
import inspect
import json
import os
from pathlib import Path
from struct import pack, unpack_from
import subprocess
import sys
from unittest.mock import patch

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parent
BASE = ROOT / "examples/hia_bootstrap"
sys.path.insert(0, str(ROOT))
from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.qualify_hia_selfhost import compile_stage
from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta import hia_machine_x64 as reference
from hepta.hia_machine_encoding_native import (
    COMMANDS, COMMAND_IDS, NativeMachineEncoding, selected_code_class)
from tests.test_hia_machine_encoding_native import cases, observe as observe_case


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def identity(raw):
    return {"bytes": len(raw), "sha256": digest(raw)}


def call(command, data=b"", status=0, timeout=30):
    result = subprocess.run(command, input=data, capture_output=True, timeout=timeout, env={"PATH": ""})
    require(result.returncode == status and not result.stderr and bool(result.stdout) == (status == 0),
            "unexpected result for " + Path(command[0]).name)
    return result.stdout


class Packet:
    """Transport the same admitted arguments through an independent executable."""
    def __init__(self, command):
        self.command = command
        self.calls = Counter()
        self.wire = sha256()

    def encode(self, command, *, r=0, m=0, value=0, auxiliary=0, mode=0, offset=0):
        packet = pack("<8s7Q", b"HIAX6402", COMMAND_IDS[command], r, m,
                      value & ((1 << 64) - 1), auxiliary, mode, offset)
        raw = call([self.command], packet)
        require(8 <= len(raw) <= 71 and unpack_from("<Q", raw)[0] == len(raw) - 8,
                "packet result length differs")
        self.calls[command] += 1
        self.wire.update(packet + raw)
        return raw[8:]


def matrix(build, flat):
    selected = NativeMachineEncoding(flat, digest(flat))
    packets = Packet(build / "encode")
    rows = cases()
    with patch.dict(os.environ, {}, clear=True):
        expected = [observe_case(reference.Code, row) for row in rows]
        with ExitStack() as stack:
            for name, member in reference.Code.__dict__.items():
                if inspect.isfunction(member) and name not in {"__new__", "__init__", "_reg", "emit", "label"}:
                    stack.enter_context(patch.object(reference.Code, name,
                        side_effect=AssertionError("reference instruction encoder entered: " + name)))
            for owner in (selected, packets):
                factory = selected_code_class(owner)
                for row, result in zip(rows, expected, strict=True):
                    require(observe_case(factory, row) == result, "instruction case differs: " + row["id"])
                require(set(owner.calls) == set(COMMANDS) and len(owner.calls) == 37,
                        "not all commands entered the native encoder")
    require(selected.calls == packets.calls, "command coverage differs")
    valid = sum(row["exception"] is None for row in expected)
    return {"cases": len(rows), "valid": valid, "refused": len(rows) - valid,
            "all_reference_observations_matched": True, "reference_encoding_methods_disabled": True,
            "packet_transcript_sha256": packets.wire.hexdigest(),
            "calls_per_route": sum(selected.calls.values()), "calls_by_name": dict(selected.calls)}


def controls(build):
    def wire(cmd, *, r=0, m=0, value=0, aux=0, mode=0, offset=0):
        return pack("<8s7Q", b"HIAX6402", cmd, r, m, value, aux, mode, offset)

    valid = wire(30)
    bad_packet = {"short": valid[:-1], "long": valid + b"\x00", "wrong_version": b"HIAX6401" + valid[8:],
                  "zero_command": wire(0), "unknown_command": wire(38), "register": wire(2, r=16),
                  "base_register": wire(4, m=16), "mode": wire(3, mode=2),
                  "alignment": wire(1, aux=3), "shift": wire(17, value=64),
                  "condition": wire(34, aux=16), "rel32": wire(37, value=1 << 31)}
    for data in bad_packet.values():
        call([build / "encode"], data, 2)
    donor = (build / "scalar_leaf_native.hepta").read_bytes()
    bad_source = {"empty": b"", "tag": b"Z" + donor, "no_renderer": b"Rtext",
                  "no_f14": b"X" + donor.replace(b"fn f14(", b"fn f13(", 1),
                  "no_f20": b"Y" + donor.split(b"\nfn f20(")[0],
                  "unknown_helper": b"Y" + donor.replace(b'"function":"f19"', b'"function":"f30"')}
    for data in bad_source.values():
        call([build / "author"], data, 2)
    return {"packet": sorted(bad_packet), "composition": sorted(bad_source)}


def observe(cold, pin, assembler, kit, out, standalone):
    require(not any(out.is_relative_to(p) for p in (ROOT, HERE, assembler, kit)), "external output required")
    raw = cold.read_bytes()
    require(digest(raw) == pin, "cold report differs")
    outer = json.loads(raw)
    nested_path = Path(outer["nested_report"])
    nested = nested_path.read_bytes()
    require(digest(nested) == outer["nested_report_sha256"], "nested report differs")
    last = json.loads(nested)["generations"][-1]
    b3 = Path(last["produced_image"])
    image = b3.read_bytes()
    require(last["case"] == "B3" and last["produced_sha256"] == digest(image), "B3 differs")
    admitted = admit_cold_build(image, raw)

    def source(name):
        path = BASE / (name + ".hepta")
        body = path.read_bytes()
        require(admitted.get(path.relative_to(ROOT).as_posix()) == digest(body), "source differs: " + name)
        return body

    local = {p.name: p.read_bytes() for p in HERE.iterdir()
             if p.is_file() and p.name not in ("README.md", "evidence.json")}
    out.mkdir(mode=0o700)
    build = out / "native"
    call(["/bin/sh", HERE / "rebuild.sh", assembler, kit, build], timeout=600)
    for name in ("core_json_frontend", "scalar_leaf_native"):
        require((build / (name + ".hepta")).read_bytes() == source(name), "donor differs")
    original = source("machine_encoding")
    require((build / "machine_encoding.hepta").read_bytes() == original, "canonical source differs")
    numbered = (build / "numbered.hepta").read_bytes()
    require(render_assembly(assemble_program(numbered)).encode() == original, "v2 canonicalization differs")
    require(assemble_program(original).as_dict() == json.loads((build / "core.json").read_bytes()),
            "native Core parse differs")
    readable = (build / "readable.hepta").read_bytes()
    friendly = render_assembly(assemble_program(readable)).encode()
    direct, _ = compile_stage(out, "reference", b3, original)
    named, _ = compile_stage(out, "named", b3, friendly)
    product = (build / "machine_encoding.flat").read_bytes()
    require(named.read_bytes() == direct.read_bytes() == product, "B3 spelling equivalence failed")
    for name, output in (("compose", "author"), ("render", "render"), ("command", "encode")):
        compiled, _ = compile_stage(out, "b3_" + name, b3, (build / (name + ".hepta")).read_bytes())
        require(compiled.read_bytes() == (build / output).read_bytes(), "B3 differs: " + name)
    single = None
    if standalone is not None:
        captured = standalone.read_bytes()
        require(digest(captured) == "6fad199ad6e0f7b7c0e1bc3cc893d4c6b04146bf83995b8cea0f0fa2feec9cd4",
                "standalone assembler differs")
        extra = out / "hia-as-native"
        extra.write_bytes(captured)
        extra.chmod(0o500)
        require(call([extra], readable) == product
                and call([extra], (build / "command.hepta").read_bytes()) == (build / "encode").read_bytes(),
                "single-executable assembly differs")
        single = identity(captured)
    results = matrix(build, product)
    rejections = controls(build)
    require(current_sources() == admitted and b3.read_bytes() == image and cold.read_bytes() == raw
            and nested_path.read_bytes() == nested, "cold inputs changed")
    require(all((HERE / k).read_bytes() == v for k, v in local.items()), "local inputs changed")
    require(not any(k.startswith("tools.generate_hia_") for k in sys.modules),
            "Python generator module present")
    products = ("readable.hepta", "numbered.hepta", "core.json", "machine_encoding.hepta",
                "machine_encoding.flat", "command.hepta", "encode", "author", "render")
    return {"schema": "hepta.hia.machine-author-observation.v1",
            "head": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
            "cold_report_sha256": pin, "nested_report_sha256": digest(nested), "B3": identity(image),
            "admitted_files": len(admitted), "standalone_assembler": single,
            "inputs": {k: identity(v) for k, v in local.items()},
            "products": {k: identity((build / k).read_bytes()) for k in products},
            "matrix": results, "refused_exit_2_empty_stdout": rejections,
            "generated_instruction_bytes_executed": False, "default_release_changed": False,
            "native_author_part_of_cold_contract": False, "python_generator_modules_loaded_at_end": []}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cold", type=Path, required=True)
    p.add_argument("--cold-pin", required=True)
    p.add_argument("--assembler-bin", type=Path, required=True)
    p.add_argument("--kit", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--standalone", type=Path)
    args = p.parse_args()
    result = observe(args.cold.resolve(strict=True), args.cold_pin, args.assembler_bin.resolve(strict=True),
                     args.kit.resolve(strict=True), args.output.resolve(), args.standalone)
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
