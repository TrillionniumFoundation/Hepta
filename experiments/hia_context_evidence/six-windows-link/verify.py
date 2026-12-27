"""Verify fixed HIA Win64 delivery through two offline, real links. Never execute either DLL."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import runpy
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import cvc5
import z3 as z

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "six-qual"
QUALIFIER = "a88e72cee1c6e0a32947544a75ea8ff1913f5e101e0dc9415c0101e3c1a2db86"
RECEIPT = "e58c21f868e8eb0c5d6955b649ce45f51bb80fb67cd0cdbc95ff918f96b6c0c8"
TARGET = "x86_64-pc-windows-msvc"
FLAGS = ("/dll","/noentry","/nodefaultlib","/machine:x64","/timestamp:0","/subsystem:windows",
         "/dynamicbase","/nxcompat","/highentropyva","/manifest:no","/opt:ref,noicf",
         "/threads:1","/incremental:no","/WX")
PRODUCE = ("/export:weighted","/out:weighted.dll","/implib:weighted.lib","weighted.obj")
CONSUME = ("/out:consumer.dll","/noimplib","/base:0x190000000","consumer.obj","weighted.lib")
LEAF = [(0,"mov rax,rcx"), (3,"imul rax,rdx"), (7,"mov r10,rax"), (10,"add r10,r8"),
        (13,"mov r11,r10"), (16,"sub r11,r9"), (19,"mov rax,r11"), (22,"ret")]
CLIENT = [(0,"sub rsp,0x28"),(4,"call QWORD PTR [rip+0x1076] # 0x190002080"),
          (10,"nop"),(11,"add rsp,0x28"),(15,"ret")]


def query(term, expected, name, folder):
    """Cross-check the same locally generated QF_BV obligation twice."""
    q = z.SolverFor("QF_BV",ctx=term.ctx)
    q.add(term)
    smt = "(set-logic QF_BV)\n" + q.sexpr() + "\n(check-sat)\n"
    q.set(timeout=30000)
    need(str(q.check()) == expected, "Z3 "+name)
    c = cvc5.Solver()
    c.setOption("tlimit-per","30000")
    parser = cvc5.InputParser(c)
    parser.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6,smt,"pe")
    commands = []
    while True:
        command = parser.nextCommand()
        if command.isNull():
            break
        op = command.getCommandName()
        need(op in ("declare-fun","set-logic","assert","check-sat") and "check-sat" not in commands,
             "unexpected SMT command")
        commands.append(op)
        if op != "check-sat":
            need(not command.invoke(c,parser.getSymbolManager()), "solver parser")
    need(commands[0] == "set-logic" and commands[-2:] == ["assert","check-sat"]
         and commands.count("assert") == 1 and str(c.checkSat()) == expected, "cvc5 "+name)
    if folder:
        (folder / (name+".smt2")).write_bytes(smt.encode())
    return dict(z3=expected,cvc5=expected,smt2_sha256=sha(smt.encode()))


def link_pair(lld, obj, coff_text):
    from consumer import compile_consumer
    from image import IMPLIB, client_object, inspect
    with TemporaryDirectory(dir=HERE) as d:
        work = Path(d)
        def command(*args, failure=None):
            result = subprocess.run(args,cwd=work,timeout=30,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                                    env={"PATH":"/usr/bin:/bin","LC_ALL":"C","TMPDIR":d})
            if failure is None:
                need(result.returncode == 0, "trusted tool failed")
            else:
                need(result.returncode != 0 and failure in result.stderr and not (work/"bad.dll").exists(),
                     "expected linker rejection")
            return result.stdout

        def link(*args, **kw):
            return command(lld,"-flavor","link",*args,**kw)

        def listing(row, expected):
            text = command("objdump","-d","-Mintel","--no-show-raw-insn",row["dll"]).decode("ascii")
            rows = [(int(pc,16)-row["base"]-row["export_rva"]," ".join(asm.split()))
                    for pc,asm in re.findall(r"^\s*([a-f0-9]+):[ \t]*(.+)$",text,re.M)]
            need(rows == expected, "independent GNU disassembly")
            row["disassembly"] = rows

        need(link("--version").split()[:2] == [b"LLD",b"20.1.8"], "LLD version")
        need(command("objdump","--version").splitlines()[0].endswith(b" 2.44"), "binutils version")
        version, consumer_obj = compile_consumer()
        client_section = client_object(consumer_obj)
        (work/"weighted.obj").write_bytes(obj)
        (work/"consumer.obj").write_bytes(consumer_obj)
        link(*FLAGS,*PRODUCE)
        need(sha((work/"weighted.lib").read_bytes()) == IMPLIB, "import library")
        link(*FLAGS,*CONSUME)
        provider_raw, client_raw = [(work/p).read_bytes() for p in ("weighted.dll","consumer.dll")]
        provider, leaf = inspect(provider_raw,False)
        client, caller = inspect(client_raw,True)
        need(leaf == coff_text, "changed provider")
        expected = bytearray(client_section)
        struct.pack_into("<i",expected,6,client["iat_rva"]-client["export_rva"]-10)
        need(bytes(expected) == caller, "incorrect client relocation")
        listing(provider, LEAF)
        listing(client, CLIENT)
        failures = {}
        for key, params, message in (
            ("arm64",("/machine:arm64","/export:weighted","weighted.obj"),b"machine type x64 conflicts with arm64"),
            ("bad_name",("/machine:x64","/export:incorrect","weighted.obj"),b"undefined symbol: incorrect"),
            ("no_import_library",("/machine:x64","consumer.obj"),b"undefined symbol: __declspec(dllimport) weighted")):
            link("/dll","/noentry","/nodefaultlib","/out:bad.dll",*params,failure=message)
            failures[key] = "link refused"
        expected_out = {"weighted.obj","consumer.obj","weighted.lib","weighted.dll","consumer.dll"}
        need({p.name for p in work.iterdir()} == expected_out, "unexpected outputs")
        for p, value in zip(("weighted.obj","consumer.obj","weighted.dll","consumer.dll"),
                            (obj,consumer_obj,provider_raw,client_raw)):
            need((work/p).read_bytes() == value, "link input or output changed")
        report = dict(provider=provider,client=client,llvm_version=version,
                      consumer_obj_sha256=sha(consumer_obj), import_library_sha256=IMPLIB,
                      linker_controls=failures)
        return report, leaf, caller, provider_raw, client_raw


def static_controls(provider, consumer):
    from image import inspect
    failures = {}
    for key, client, at, mutation, reason in (
        ("machine",False,0x7c,b"\x64\xaa","DLL machine"),
        ("entry",False,0xa0,b"\x00\x10\x00\x00","entry or layout"),
        ("unexpected_import",False,0x108,b"\x01","unexpected directory"),
        ("writable_text",False,0x1a7,b"\xe0","section boundaries or permissions"),
        ("nonentry_export",False,0x435,b"\x01","forwarded or wrong export"),
        ("wrong_export",False,0x43f,b"X","export name or ordinal"),
        ("linked_code",False,0x211,b"\x01","file digest"),
        ("coff_relocation",True,0x406,b"\x77","IAT displacement"),
        ("unexpected_library",True,0x69c,b"A","import DLL"),
        ("wrong_thunk",True,0x680,b"\x91","import name or IAT"),
        ("exception_range",True,0x804,b"\x0f","runtime function range"),
        ("bad_unwind",True,0x6b1,b"\x32","unwind allocation")):
        bad = bytearray(consumer if client else provider)
        bad[at:at+len(mutation)] = mutation
        try:
            inspect(bytes(bad),client)
        except ValueError as e:
            need(str(e) == reason, "unexpected PE refusal: " + key)
            failures[key] = reason
        else:
            raise ValueError("missed PE control: " + key)
    return failures


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--checkout",type=Path,required=True)
    ap.add_argument("--lld",type=Path,required=True,help="trusted installed LLD 20.1.8 driver")
    ap.add_argument("--smt-dir",type=Path,help="optional new directory for standalone queries")
    args = ap.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        raise RuntimeError("use -I -B without -O")
    if (sha256((PRIOR/"qualify.py").read_bytes()).hexdigest() != QUALIFIER
            or sha256((PRIOR/"observed.json").read_bytes()).hexdigest() != RECEIPT):
        raise ValueError("six-qual identity")
    q = runpy.run_path(str(PRIOR/"qualify.py"))
    root = args.checkout.resolve()
    files, verify = q["guard"](root)
    sys.path.insert(0,str(HERE))
    global need,sha
    from image import need,sha
    from model import prove
    from consumer import IR
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_windows_x64_scalar_validation import (
        validate_windows_x64_scalar_object, bind_windows_x64_scalar_object)
    if args.smt_dir:
        args.smt_dir.mkdir(exist_ok=False)
    pins = json.loads((PRIOR/"observed.json").read_bytes())["matrix"][TARGET]
    materials = {}
    for count, label in ((6,"six"),(7,"seven")):
        raw = (PRIOR/("weighted-"+label+".zip")).read_bytes()
        need(sha(raw) == q["ARCHIVES"][count], "bundle hash")
        with ZipFile(BytesIO(raw)) as zf:
            need(len(set(zf.namelist())) == len(zf.namelist()) == count+3,"bundle inventory")
            for key in ("source.hepta","program.core.hepta",TARGET+".obj"):
                data = zf.read(key)
                need(materials.setdefault(key,data) == data,"different payloads")
    src, core, obj = (materials[k] for k in ("source.hepta","program.core.hepta",TARGET+".obj"))
    need(sha(src) == q["SOURCE"] and src == (root/"examples/hia_program/portable_weighted.hepta").read_bytes()
         and sha(core) == q["CORE"] and assemble_program(src).canonical_bytes == core, "Core identity")
    need(sha(obj) == pins["sha256"] and len(obj) == pins["bytes"] == 106,"COFF identity")
    leaf, binding = bind_windows_x64_scalar_object(obj,export="weighted",target=TARGET)
    need(sha(leaf) == pins["text_sha256"] and binding["relocations"] == 0, "COFF binding")
    proof = q["result_check"](validate_windows_x64_scalar_object(core,obj,target=TARGET),core,obj)
    need(proof == pins["smt"], "upstream object proof")
    first = link_pair(args.lld.absolute(),obj,leaf)
    need(first == link_pair(args.lld.absolute(),obj,leaf), "reproducible pair")
    pair, linked_text, client_text, dll_raw, client_raw = first
    fn, = json.loads(core)["functions"]
    report = dict(schema="weighted-win64-linked-pair.v1",hepta=q["HEAD"],tree=q["TREE"],
                  checked_files=len(files), target=TARGET, archives=q["ARCHIVES"], prior_sha256=RECEIPT,
                  source_sha256=sha(src),core_sha256=sha(core),object_sha256=sha(obj),object_proof=proof,
                  import_client_ir_sha256=sha(IR),pair=pair, independent_builds=2,
                  commands=[FLAGS+PRODUCE,FLAGS+CONSUME],linker="LLD 20.1.8",disassembler="GNU objdump 2.44",
                  solvers=dict(z3=z.get_version_string(),cvc5=cvc5.__version__),
                  checkers={f:sha((HERE/f).read_bytes()) for f in ("consumer.py","image.py","model.py","verify.py")},
                  structural_controls=static_controls(dll_raw,client_raw),
                  linked_proof=prove(fn,pair["provider"],pair["client"],linked_text,client_text,
                                     query,args.smt_dir), native_execution=False,emulation=False,
                  windows_loader=False)
    need(verify() == files,"checkout changed")
    print(json.dumps(report,sort_keys=True,indent=2))


if __name__ == "__main__":
    main()
