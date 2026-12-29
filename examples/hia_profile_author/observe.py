"""Cold-reference comparison and execution controls for the HIA profile author."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, unpack_from
import subprocess
import sys

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parent
BASE = ROOT / "examples/hia_bootstrap"
sys.path.insert(0, str(ROOT))
from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.qualify_hia_selfhost import compile_stage, invoke
from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta import hia_borrowed_write_native as write
from hepta import hia_borrowed_cfg_native as cfg


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def identity(raw):
    return {"bytes": len(raw), "sha256": digest(raw)}


def call(command, data=b"", *, status=0, timeout=20):
    child = subprocess.run(command, input=data, timeout=timeout, capture_output=True, env={"PATH": ""})
    require(child.returncode == status and not child.stderr and bool(child.stdout) == (status == 0),
            "unexpected status or output for " + Path(command[0]).name)
    return child.stdout


def refused(fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except ValueError:
        return
    raise ValueError("wrong ABI accepted")


def assemblies(build):
    body = (build / "stage/F2").read_bytes()
    mapping = {name: (build / "stage" / name).read_bytes() for name in ("L2", "P1")}
    cases = {
        "short": b"F2", "unknown_profile": b"Q2" + body, "unknown_version": b"F4" + body,
        "unknown_filter": b"P5" + mapping["P1"], "wrong_family": b"L2" + body,
        "wrong_old_literal": b"F2" + body.replace(b"3564087206961441325", b"3564087206961441326", 1),
        "wrong_function": b"F2" + body.replace(b"fn f7(", b"fn f8(", 1),
        "missing_linker_override": b"L3" + mapping["L2"].split(b"\nfn f20(")[0],
        "wrong_filter_register": b"P1" + mapping["P1"].replace(b"  v148:u64", b"  v149:u64", 1),
    }
    for wire in cases.values():
        call([build / "specialize"], wire, status=2)
    return sorted(cases)


def verify_envelope(path, expected):
    raw = path.read_bytes()
    require(unpack_from("<8sQQ", raw) == (b"HIAREL01", len(expected), 0), "envelope header differs")
    at = 24
    for name, payload in expected:
        tag = name.encode("ascii")
        require(unpack_from("<3Q", raw, at) == (len(tag), 0o400, len(payload)), "member header differs")
        at += 24
        require(raw.startswith(tag + payload, at), "member source or image differs")
        at += len(tag) + len(payload)
    require(at == len(raw), "envelope has trailing data")
    return identity(raw)


def borrowed(images, slot):
    cases, objects, linkers, checks = {}, {}, {}, {}
    for mod, name, role, kind, other in (
        (write, "write", "Write", b"HIABORW2", cfg), (cfg, "cfg", "Cfg", b"HIABORC3", write)
    ):
        def load(stage):
            head = "borrowed_" + name + "_module_" + stage.lower()
            image = images[head]
            cls = getattr(mod, "NativeBorrowed" + role + "Module" + stage)
            return cls(image, digest(image))

        front, producer, linker = load("Frontend"), load("Object"), load("Linker")
        core = assemble_program(slot).as_dict()
        core["exports"] = ["entry"]
        module = {"core": core, "exports": [{"local": "entry", "symbol": "entry"}],
                  "imports": [], "schema": mod.INPUT_SCHEMA}
        wire = json.dumps(module, sort_keys=True, separators=(",", ":")).encode()
        options = {"max_nodes": 4096, "max_depth": 64, "output_profile": "elf"}
        packet = front.pack_module(wire, **options)
        expected = slot.replace(b"\nfn ", b"\nexports(entry)\nfn ", 1)
        require(packet[:8] == kind and mod.packet_assembly(packet) == expected, "module assembly differs")
        obj = producer.emit_module(packet)
        entry = mod.public_entry_symbol("entry", 1)
        linked = linker.link((obj,), entry, argument_count=1)
        elf, descriptor, binding = mod.unpack_linked(linked, (obj,), entry, 1)
        require(len(descriptor) == 256 and binding["pointer_ownership_established"] is False,
                "unexpected borrowed descriptor")
        require(elf.startswith(b"\x7fELF") and len(linked) == len(elf) + 256, "link result differs")
        module["schema"] = other.INPUT_SCHEMA
        refused(front.pack_module, json.dumps(module).encode(), **options)
        cases[name], objects[name], linkers[name] = (producer, entry, packet), obj, linker
        checks[name] = {"packet": identity(packet), "object": identity(obj), "linked": identity(linked),
                        "elf": identity(elf), "wrong_schema_refused": True}
    for name, other in (("write", "cfg"), ("cfg", "write")):
        producer, entry, _ = cases[name]
        refused(producer.emit_module, cases[other][2])
        refused(linkers[name].link, (objects[other],), entry, argument_count=1)
        checks[name].update(wrong_packet_refused=True, wrong_object_refused=True)
    return checks


def filters(out, b3, build, source):
    image, _ = compile_stage(out, "echo", b3, source)
    payload = image.read_bytes()
    data = bytes(range(256)) * 257 + b"\x00\xff"
    results = {}
    for name, magic, output, scratch in (
        ("core_admission_cli", b"HIACV001", 64 << 20, 32 << 20),
        ("core_workspace_json", b"HIAWJS01", 16 << 20, 75874440),
        ("core_workspace_facts", b"HIAWJS01", (64 << 20) + 4096, (16 << 20) + 8192),
        ("agent_snapshot_json", b"HIAJSN01", (64 << 20) + 4096, 16 << 20)
    ):
        packed = build / "image" / (name + "_packer.flat")
        wire = pack("<8sQ", magic, len(payload)) + payload
        exe, _ = compile_stage(out, name, packed, wire)
        raw = exe.read_bytes()
        position = (8 << 20) + 4096 + output
        require(raw.startswith(b"\x7fELF") and raw.endswith(payload), "packed echo differs")
        for offset, value in ((190, position + scratch), (319, output), (327, position),
                              (333, scratch), (352, output)):
            require(unpack_from("<I", raw, offset)[0] == value, "filter adapter immediate differs")
        exe.chmod(0o500)
        require(call([exe], data) == data, "echo changed input")
        bad, _ = invoke(out, name + "_wrong_magic", packed, b"BADMAGIC" + wire[8:])
        require(bad.get("status") == "returned" and bad.get("core_u32") == 0xffffffff,
                "wrong filter tag accepted")
        results[name] = {"executable": identity(raw), "output_bytes": output,
                         "scratch_bytes": scratch, "echo_matches": len(data), "wrong_tag_refused": True}
    return results


def observe(cold, pin, kit, out):
    require(not any(out.is_relative_to(p) for p in (ROOT, HERE, kit)), "external output required")
    raw = cold.read_bytes()
    require(digest(raw) == pin, "cold report differs")
    nested_path = Path(json.loads(raw)["nested_report"])
    nested = nested_path.read_bytes()
    require(digest(nested) == json.loads(raw)["nested_report_sha256"], "nested report differs")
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
    for name in ("specialize.hepta", "slot.hepta", "echo.hepta"):
        require(render_assembly(assemble_program(local[name])).encode() == local[name], "assembly differs")
    out.mkdir(mode=0o700)
    build = out / "native"
    call(["/bin/sh", HERE / "rebuild.sh", kit, BASE, build], timeout=600)
    direct, _ = compile_stage(out, "author", b3, local["specialize.hepta"])
    require(direct.read_bytes() == (build / "specialize").read_bytes(), "native author differs")
    tests = assemblies(build)
    checks, images, inputs, pairs = {}, {}, [], []
    for line in local["profiles.txt"].decode("ascii").splitlines():
        tag, name, donor = line.split()
        require((build / (donor + ".hepta")).read_bytes() == source(donor), "different donor")
        original = source(name)
        require(original == (build / "source" / (name + ".hepta")).read_bytes(), "different source")
        flat, _ = compile_stage(out, tag, b3, original)
        product = (build / "image" / (name + ".flat")).read_bytes()
        require(product == flat.read_bytes(), "native compiler and B3 differ")
        inputs.append((name + ".hepta", original))
        pairs.extend([inputs[-1], (name + ".hepta.bin", product)])
        checks[name] = {"source": identity(original), "flat": identity(product), "donor": donor}
        images[name] = product
    require(len(checks) == 8, "expected eight targets")
    bundles = {"sources": verify_envelope(build / "sources.hiarel", inputs),
               "paired": verify_envelope(build / "paired.hiarel", pairs)}
    for kind in ("cfg", "write"):
        name = "borrowed_" + kind + "_module_object"
        obj, _ = compile_stage(out, name, b3, source(name))
        images[name] = obj.read_bytes()
    modules = borrowed(images, local["slot.hepta"])
    echoes = filters(out, b3, build, local["echo.hepta"])
    require(current_sources() == admitted and b3.read_bytes() == image and cold.read_bytes() == raw
            and nested_path.read_bytes() == nested, "cold inputs changed")
    require(all((HERE / k).read_bytes() == v for k, v in local.items()), "local inputs changed")
    require(not any(k.startswith("tools.generate_hia_") for k in sys.modules),
            "Python generator module present")
    return {"schema": "hepta.hia.profile-author-observation.v1",
            "head": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
            "cold_report_sha256": pin, "nested_report_sha256": digest(nested), "B3": identity(image),
            "admitted_files": len(admitted), "author": identity(direct.read_bytes()),
            "inputs": {k: identity(v) for k, v in local.items()}, "profiles": checks, "bundles": bundles,
            "refused_exit_2_empty_stdout": tests, "borrowed": modules, "filters": echoes,
            "borrowed_elf_executed": False, "default_release_changed": False,
            "native_author_part_of_cold_contract": False, "python_generator_modules_loaded_at_end": []}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cold", type=Path, required=True)
    p.add_argument("--cold-pin", required=True)
    p.add_argument("--kit", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    print(json.dumps(observe(args.cold.resolve(strict=True), args.cold_pin,
                             args.kit.resolve(strict=True), args.output.resolve()), sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
