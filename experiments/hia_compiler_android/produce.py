"""Produce full AArch64 objects for six unmodified HIA tools."""
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "hia_v9_arm64"
sys.path.insert(0, str(PRIOR))
from build import COPIES, CFLAGS, FLAGS, PART, relocated, need, pin
from qualify import inputs, COMMIT, TREE
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_v9_aarch64 import ANDROID, emit_v9_object, publish_v9_object
from hepta import hia_program_aarch64_direct as arm

LIMIT = 1 << 20
EXPORTS = (("f0", LIMIT),)
SRC = "examples/hia_bootstrap/"
AGENT = "experiments/hia_agent_rebuild/"
PARTS = ("agent_stdio_dispatch", "core_json_frontend", "assembly_v2_frontend", "selfhost")
PROGRAMS = {"compiler": SRC+"selfhost.hepta", "frame": AGENT+"agent_rebuild.hepta",
            "packer": SRC+"agent_stdio_packer.hepta", "dispatch": SRC+PARTS[0]+".hepta",
            "json": SRC+PARTS[1]+".hepta", "assembly": SRC+PARTS[2]+".hepta"}
BASELINE = "2ba4b4d6367cf09e9c3a6cf77413849089ffed7ff81553e031221339c51cf6cb"


def source_check(root):
    raw = (PRIOR / "results.json").read_bytes()
    need(pin(raw) == BASELINE and inputs(root) == json.loads(raw)["sources"], "prior compiler support")
    files = {*(SRC+n+".hepta" for n in PARTS), *PROGRAMS.values(), AGENT+"rebuild.sh",
             SRC+"bytesum.hepta", "tools/qualify_hia_selfhost.py", "tools/hia_selfhost_names.py",
             "tools/hia_selfhost_child.py", "tools/hia_selfhost_contract.py",
             "tools/hia_selfhost_cases.py", "docs/HIA_SELFHOST_CORE_SUPPORT.json",
             "tools/qualify_hia_selfhost_cli.py"}
    result = {}
    for name in sorted(files):
        actual = (root / name).read_bytes()
        need(actual == subprocess.check_output(["git", "-C", root, "show", COMMIT+":"+name], timeout=20),
             "held source "+name)
        result[name] = pin(actual)
    for file in ("observer.c", "produce.py", "mobile.py", "run.py", "pins.py", "routes.py"):
        result[file] = pin((HERE / file).read_bytes())
    return result


def direct(source, output):
    program = assemble_program(source)
    doc = program.as_dict()
    cfg = dict(foreign_buffer_exports=EXPORTS)
    if doc["schema"] == "hepta.hia.program.v9":
        try:
            arm.emit_program_aarch64_direct(program, **cfg)
        except arm.HIAProgramAArch64DirectRejected as error:
            need("E_HIA_PROGRAM_PROFILE" in str(error), "unexpected general rejection")
        else:
            raise ValueError("existing profile unexpectedly admitted v9")
        image = emit_v9_object(program, target=ANDROID, **cfg)
        record = publish_v9_object(image, program=program, output=output, target=ANDROID, **cfg)
    else:
        need(doc["schema"] == "hepta.hia.program.v8", "reviewed v8 helpers")
        image = arm.emit_program_aarch64_direct(program, **cfg)
        publication = arm.compile_program_aarch64_direct(image, program=program, output=output)
        need(image.exports == ("f0", *sorted(program.scalar_entrypoints)) and
             image.sha256 == publication["artifact_sha256"], "A64 tool publication")
        emitter = arm._Emitter(doc, program.scalar_entrypoints, image.foreign_buffer_exports)
        need(emitter.render() == (image.text_bytes, image.object_bytes), "ordinary ELF object replay")
        record = dict(profile=image.profile, target=image.target, core_sha256=program.sha256,
                      object_sha256=image.sha256, implementation_sha256=image.implementation_sha256,
                      text_sha256=pin(image.text_bytes), text_bytes=len(image.text_bytes),
                      symbols=emitter.symbols, calls=emitter.c.finalize()[1],
                      imports=publication["binary_inventory"]["undefined"])
    need(output.read_bytes() == image.object_bytes and set(record["imports"]) <= {"memset", "abort"},
         "direct object inventory")
    blocks = [b for fn in doc["functions"] for b in fn["blocks"]]
    summary = {k: record[k] for k in ("profile", "target", "core_sha256", "object_sha256",
                                      "text_bytes", "text_sha256", "imports", "implementation_sha256")}
    summary.update(functions=len(doc["functions"]), blocks=len(blocks), operations=sum(len(b["ops"]) for b in blocks),
                   source_sha256=pin(source), object_bytes=len(image.object_bytes), calls=len(record["calls"]),
                   call_table_sha256=pin(json.dumps(record["calls"], sort_keys=True).encode()),
                   symbol_table_sha256=pin(json.dumps(record["symbols"], sort_keys=True).encode()))
    return image, record, summary


def make(root, folder, tools, extract):
    folder.mkdir(mode=0o700)
    for dest, name in COPIES.items():
        (folder / dest).write_bytes((root / "tools" / name).read_bytes())
    (folder / "observer.c").write_bytes((HERE / "observer.c").read_bytes())
    commands = []

    def call(command, *args):
        subprocess.run([tools[command]["invocation_path"], *args], cwd=folder, timeout=45, check=True)
        commands.append([command, *args])

    call("clang", "--target=aarch64-linux-gnu", "-c", "observer.S", "-o", "start.o")
    codes, report = {}, {}
    for key, path in PROGRAMS.items():
        image, record, row = direct((root / path).read_bytes(), folder / (key+".o"))
        wrappers = [s for s in record["symbols"] if s["global"]]
        row["exports"] = [s["name"] for s in wrappers]
        expected = ["f0", "f20", "f26"] if key == "json" else ["f0"]
        need(row["exports"] == expected and
             wrappers[-1]["offset"]+wrappers[-1]["size"] == len(image.text_bytes), "public wrappers")
        public = wrappers[0]
        defines = [f"-DOFFSET={public['offset']}", f"-DBYTES={len(image.text_bytes)}"]
        defines.extend([f"-DJSON_TOOL={int(key == 'json')}", f"-DDISPATCH_TOOL={int(key == 'dispatch')}"])
        call("clang", *CFLAGS, *defines, "-c", "observer.c", "-o", key+"-caller.o")
        call("linker", *FLAGS, key+"-caller.o", "start.o", key+".o", "-o", key+".elf")
        elf = (folder / (key+".elf")).read_bytes()
        # The previous independent checker uses a single public symbol as an
        # address anchor. Check the same complete text from every public anchor.
        linked = []
        for wrapper in wrappers:
            symbols = [dict(s, **{"global": s is wrapper}) for s in record["symbols"]]
            linked.append(relocated(elf, image, dict(record, symbols=symbols), extract))
        code = linked[0]
        need(all(v == code for v in linked), "identical linked text at all anchors")
        row.update(linked_sha256=pin(code), elf_sha256=pin(elf))
        codes[key], report[key] = code, row
    return codes, dict(programs=report, commands=commands,
                       files={p.name: pin(p.read_bytes()) for p in folder.iterdir()})
