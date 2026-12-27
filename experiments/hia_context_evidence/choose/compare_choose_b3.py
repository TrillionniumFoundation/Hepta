"""Static object comparison. The only generated code executed is the preexisting v97 compiler."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from struct import unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory

V97 = "13e44015971731d0e0e2efe6ef74fc8e868eb507"
MOBILE = "3f622aba742181d329ff87e59e1868bad097c658"
B3 = "fef3bd6a2f5496375ef0db88975276d9a9b8ac384fe8959d69e6f8576190ee3c"
OBS = "d1066aa358e6a8ef504be60519d7014360b8b649341698dd0d451a50df580b73"
RUNNER = "72295da22f31172217e043a5f4b0efa9bec61396578dc72ca4a02718bd4aec63"
ELF = "ab1dd7efc6f268707d661f4842360fa39a224bdec5cdb6aa19b5195c9233ed05"
WIRE = "a610c17bb197df7f227eac2db6fdd766280ef771394a727286279ba25992fabd"


def need(ok, label):
    if not ok:
        raise ValueError(label)


def digest(data):
    return sha256(data).hexdigest()


def checkout(root, head):
    def git(*args):
        return subprocess.check_output(["git", "--no-replace-objects", "-c", "core.preloadIndex=false",
                                        "-C", str(root), *args], text=True).strip()
    need(root.is_absolute() and root.resolve(strict=True) == root and
         git("rev-parse", "--show-toplevel") == str(root) and git("rev-parse", "HEAD") == head
         and not git("status", "--porcelain", "--untracked-files=all"), "clean exact checkout required")


def inspect(obj, folder, label):
    """Read ET_REL sections and symbol boundaries. Never link or load the object."""
    from hepta.object_symbols import inspect_object_symbols
    symbols = inspect_object_symbols(obj, "ELF64", 62)
    need(symbols["defined"] == {"choose"}, "unexpected export")
    header = unpack_from("<16sHHIQQQIHHHHHH", obj)
    need(header[1:3] == (1, 62) and header[11:13] == (64, 7), "expected x86-64 ET_REL")
    sections = [unpack_from("<IIQQQQIIQQ", obj, header[6] + 64*i) for i in range(header[12])]
    def payload(section):
        return obj[section[4]:section[4]+section[5]]
    names = payload(sections[header[13]])
    data = {names[s[0]:].split(b"\0")[0].decode(): payload(s) for s in sections}
    text = data[".text"]
    entries = [unpack_from("<IBBHQQ", data[".symtab"], i) for i in range(0, len(data[".symtab"]), 24)]
    public, = [s for s in entries if data[".strtab"][s[0]:].split(b"\0")[0] == b"choose"]
    offset, size = public[4:]
    need(public[1:4] == (18, 0, 1) and 0 < offset and offset + size == len(text), "entry extent")
    body, wrapper = text[:offset], text[offset:]
    def stack(code):
        need(code.startswith(bytes.fromhex("554889e54881ec")), "unexpected frame prologue")
        return unpack_from("<I", code, 7)[0]
    path = folder / (label + ".o")
    path.write_bytes(obj)
    dis = subprocess.check_output(["objdump", "-d", "-w", "--no-show-raw-insn", "-Mintel", str(path)],
                                   text=True)
    offsets = [int(x, 16) for x in re.findall(r"^\s*([0-9a-f]+):\s+cmovne\s+", dis, re.M)]
    reads = [int(x, 16) for x in re.findall(r"mov\s+rax,QWORD PTR \[rdi\+0x([a-f0-9]+)\]", dis)]
    need(len(reads) == 6 and all(x < offset for x in offsets), "slot observations")
    parts = dict(body=body, wrapper=wrapper, text=text, object=obj,
                 outside_text=obj[:64] + obj[64+len(text):])
    need(obj[64:64+len(text)] == text, "fixed text placement")
    summary = {name: {"bytes": len(raw), "sha256": digest(raw)} for name, raw in parts.items()}
    summary.update(body_frame_bytes=stack(body), wrapper_frame_bytes=stack(wrapper),
                   input_offsets=reads, cmovne_offsets=offsets, exports=["choose"],
                   imports=sorted(symbols["undefined"]), text_relocations=len(data[".rela.text"])//24)
    return summary, parts


def run(args):
    root, mobile = args.v97_root, args.mobile_root
    need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and not sys.flags.optimize
         and not any(k.startswith(("HEPTA_", "HIA_")) for k in os.environ), "isolated Python required")
    os.environ.update(GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0", GIT_NO_REPLACE_OBJECTS="1", LC_ALL="C")
    checkout(root, V97)
    checkout(mobile, MOBILE)
    compiler = args.compiler.read_bytes()
    need(len(compiler) == 628108 and digest(compiler) == B3, "exact original v97 B3 required")
    source_dir = mobile / "experiments/hia_plan_selection"
    observed = (source_dir / "OBSERVATION.json").read_bytes()
    need(digest(observed) == OBS, "observation pin")
    record = json.loads(observed)
    selector = record["selector"]
    source = (source_dir / "choose.hepta").read_bytes()
    need(digest(source) == record["selector_source_sha256"], "source pin")
    for path in ("hepta/hia_agent_assembly.py", "hepta/hia_program.py",
                 "hepta/hia_program_native.py", "tools/qualify_hia_machine_registers.py"):
        need((root/path).read_bytes() == (mobile/path).read_bytes(), "host tool difference")
    sys.path.insert(0, str(root))
    from tools import qualify_hia_selfhost as q
    from tools.qualify_hia_capability_trace import checkout_identity
    from tools.qualify_hia_machine_registers import explicit_plan
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    from hepta.hia_program_native import emit_program_machine
    q._require_native_loader_host()
    inventory = checkout_identity(V97, required_sources=("tools/hia_selfhost_child.py",))
    need(inventory["file_inventory_sha256"] == "b3becd22b66807a022ec57eee47d626423dbe26b4cac32655c7e32e5889fbe25"
         and digest(q.CHILD.read_bytes()) == RUNNER and q.NATIVE_OBSERVER is None, "v97 source inventory")

    program = assemble_program(source)
    need(program.sha256 == selector["subject"]["core_sha256"] and
         sorted(program.scalar_entrypoints) == ["choose"] and "exports" not in program.as_dict(), "original Core")
    explicit = source.replace(b"\nfn choose", b"\nexports(choose)\nfn choose")
    exported = assemble_program(explicit)
    need(exported.as_dict() == dict(program.as_dict(), exports=["choose"]), "explicit export changed program")
    plain = render_assembly(program).encode()
    wire = render_assembly(exported).encode()
    need(digest(wire) == WIRE and assemble_program(plain).canonical_bytes == program.canonical_bytes
         and assemble_program(wire).canonical_bytes == exported.canonical_bytes, "v1 serialization")
    plan = explicit_plan(program, select="cmov_scalar")
    need(plan == selector["plan"], "original decision plan")
    reference = emit_program_machine(program, machine_plan=plan)
    control = emit_program_machine(exported, machine_plan=explicit_plan(exported, select="cmov_scalar"))
    need(digest(reference.object_bytes) == selector["subject"]["object_sha256"] and
         reference.object_bytes == control.object_bytes, "recorded object reproduction")
    calls = {}
    with TemporaryDirectory() as work:
        folder = Path(work).resolve()
        image = folder / "B3.image.bin"
        image.write_bytes(compiler)
        cases = {"v2": source, "v2_exports": explicit, "v1": plain, "v1_exports": wire}
        for label, data in cases.items():
            row, out = q.invoke(folder, label, image, data)
            success = label == "v1_exports"
            n = row["core_u32"]
            need(row["status"] == "returned" and row["abi_status"] == 0 and
                 row["artifact_sha256"] == row["image_sha256"] == B3 and row["runner_sha256"] == RUNNER
                 and row["input_sha256"] == row["source_sha256"] == digest(data)
                 and row["source_unchanged"] is True and row["forbidden_compiler_modules_loaded"] == []
                 and row["output_sha256"] == digest(out) and len(out) == q.CAPACITY == 1 << 20
                 and row["output_unchanged"] is (not success)
                 and n == (1624 if success else q.INVALID), "native observation " + label)
            tail = out[n:] if success else out
            need(tail == b"\xa5" * len(tail), "output tail")
            if success:
                produced = out[:n]
                need(digest(produced) == ELF, "B3 object identity")
            calls[label] = dict(input_bytes=len(data), input_sha256=digest(data), core_u32=n,
                                output_unchanged=row["output_unchanged"], full_output_sha256=digest(out))
        certificate = (Path(__file__).resolve().parent.parent / "selector/selector.json").read_bytes()
        need(digest(certificate) == "5372acd71aafbdba13adeb5122e31288ec3e2ebd5da63ef4509f8d1cd3ca7a81",
             "v95 B3 receipt")
        prior = json.loads(certificate)
        need(prior["object"] == ELF and prior["core"] == program.sha256
             and prior["hepta_commit"] == MOBILE and prior["compiler"] ==
             "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
             and bytes.fromhex(prior["object_hex"]) == produced, "v95 and v97 B3 object bytes")
        native, left = inspect(produced, folder, "b3",)
        original, right = inspect(reference.object_bytes, folder, "cmov")
        need(reference.text_bytes == right["text"] and len(right["text"]) == selector["machine_text_bytes"],
             "reference text")
    need(args.compiler.read_bytes() == compiler and (source_dir / "choose.hepta").read_bytes() == source and
         (source_dir / "OBSERVATION.json").read_bytes() == observed, "source or compiler changed")
    checkout(root, V97)
    checkout(mobile, MOBILE)
    return dict(schema="hia.external-v97-choose-object-comparison.v1", status="STATIC_COMPARISON_COMPLETED",
                v97=V97, selector_commit=MOBILE, preexisting_b3_sha256=B3, loader_sha256=RUNNER,
                selector_observation_sha256=OBS, original_core_sha256=program.sha256,
                export_core_sha256=exported.sha256, reference_identical_after_explicit_export=True,
                host_assembly_v2_to_v1=True, host_declared_scalar_export=True,
                compiler_calls=calls, calls_only_to_existing_compiler=True, compiled_objects_executed=0,
                v95_b3_object_bytes_equal=True, v95_b3_selector_sha256=digest(certificate),
                linked_images=0, artifact_proof_transferred=False, qualification_granted=False,
                b3_object=native, recorded_direct_cmov_object=original,
                equal_bytes={k: left[k] == right[k] for k in left})


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for key in ("v97-root", "mobile-root", "compiler"):
        parser.add_argument("--" + key, required=True, type=Path)
    print(json.dumps(run(parser.parse_args()), indent=2, sort_keys=True))
