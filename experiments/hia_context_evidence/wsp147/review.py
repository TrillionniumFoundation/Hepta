"""Build the same public Core on two HIA revisions. Native synthetic test is opt-in."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from_root = Path(__file__).resolve().parent
old = "321daf28ef230a532f0f382469a9f6fc4f4fa249"
new = "0785eef9cebb818efdf88cfb31617acaeb839466"
main = "c863d1f96d8e12b28a7f650946dffb65c4ae6bdb"
integrated = "d4c9c74533e8840648ea3178148823e082662ea6"
origin = "92c904ad19a899a29a84b2d2b1113ebe1b9437bf"
prefix = "tools/wsp-quality/hia_parameter_transaction_v1"
name = "PARAMETER_TRANSACTION"
py = [sys.executable,"-I","-S","-B"]


def run(*args):
    return subprocess.check_output(args,timeout=120)


def git(folder, *args):
    return run("git","--no-replace-objects","-C",folder,*args).strip().decode()


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def identify(source, expected):
    assert git(source,"rev-parse","HEAD")==expected
    assert not git(source,"status","--porcelain")
    return git(source,"rev-parse","HEAD^{tree}")


def main_review(args, root):
    folders = [(args.historical,old),(args.current,new),(args.runtime,integrated)]
    state = {head:identify(src,head) for src,head in folders}
    revision = args.runtime/prefix
    assert pin(revision/"NATIVE_MANIFEST.json")=="e798d4fd5c2a3894484a670408dd78f789a38dadda045783686888ac7796fc55"
    assert pin(revision/"build.py")=="d2c16c77b72a6140dbe44ba1e25cc8244514bc946b568774318972c629d9e338"
    manifest = json.loads((revision/"NATIVE_MANIFEST.json").read_bytes())["artifacts"]
    inputs = json.loads((revision/"COMPILER_SOURCE_PINS.json").read_bytes())
    assert len(inputs)==21
    for key, entry in inputs.items():
        assert pin(args.historical/"hepta"/key)==entry["sha256"]
    changes = sorted(key for key,v in inputs.items() if pin(args.current/"hepta"/key)!=v["sha256"])
    assert len(changes)==16
    assert git(args.runtime,"rev-parse",main+":"+prefix)==git(args.runtime,"rev-parse",integrated+":"+prefix)
    paths = git(args.runtime,"diff","--name-only",origin,main).splitlines()
    assert len(paths)==80 and all(p.startswith("tools/wsp-quality/") for p in paths)
    overlay = git(args.runtime,"diff","--name-only",main,integrated).splitlines()
    assert len(overlay)==72 and not set(paths).intersection(overlay)
    before = root/"early"
    data = json.loads(run(*py,revision/"build.py","--compiler-root",args.historical,"--output-dir",before))
    files = ["CANONICAL.core.json",name+".text.bin",name+".o",name+".so"]
    for key in files:
        assert pin(before/key)==manifest[key]["sha256"] and (before/key).stat().st_size==manifest[key]["bytes"]
    src = revision/(name+".core.json")
    assert pin(src)==manifest[src.name]["sha256"]
    sys.path.insert(0, str(args.current))
    from hepta.hia_program import verify_program
    from hepta.hia_program_native import emit_program_machine,compile_program_machine,_implementation_hash
    checked = verify_program(src.read_bytes())
    image = emit_program_machine(checked,foreign_buffer_exports=(("wsp_f64_147_transaction",1656),))
    for key, val in zip(files[:3],(checked.canonical_bytes,image.text_bytes,image.object_bytes),strict=True):
        assert val == (before/key).read_bytes()
    fresh = root/"latest.so"
    compile_program_machine(image,program=checked,output=fresh,kind="shared",linker="ld",
                            command_log=[],timeout_seconds=30)
    entry = root/"program.o"
    entry.write_bytes(image.object_bytes)
    sys.path.insert(0,str(from_root))
    from vectors import PINS
    linked = {}
    test = {}
    for style, want in [("gnu",before/(name+".so")),("both",fresh)]:
        lib = root/"program.so"
        run("ld","-m","elf_x86_64","-shared","-z","defs","-z","noexecstack","-z","relro",
            "-z","now","--build-id=none","--hash-style="+style,entry,"-lc","-o",lib)
        assert pin(lib)==PINS[style] and lib.read_bytes()==want.read_bytes()
        section = root/(style+".bin")
        run("objcopy","-O","binary","-j",".text",lib,section)
        assert section.stat().st_size==len(image.text_bytes)
        linked[style]=dict(bytes=lib.stat().st_size,sha256=pin(lib),text=pin(section))
        if args.native:
            test[style]=json.loads(run(*py,from_root/"vectors.py",revision,lib,style))
    assert linked['gnu']['text']==linked['both']['text']
    if args.native:
        assert test['gnu']==test['both'] and test["gnu"]["calls"]==2806
    assert all(identify(src,head)==state[head] for src,head in folders)
    return dict(trees=state,upstream=main,upstream_changes=paths,development_changes=overlay,
                compiler_inputs=len(inputs),changed_compiler_members=changes,
                historical_implementation=data["implementation_sha256"],
                modern_implementation=_implementation_hash(),source=pin(revision/(name+".core.json")),
                canonical=checked.sha256,object=image.sha256,text=sha256(image.text_bytes).hexdigest(),
                text_bytes=len(image.text_bytes),shared_objects=linked,synthetic=test,
                private_evidence_replayed=False,service_activated=False)


if __name__=="__main__":
    if not (__debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
        raise SystemExit("use python3 -I -S -B")
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("historical","current","runtime"):
        p.add_argument(key,type=lambda s:Path(s).resolve(strict=True))
    p.add_argument("--native",action="store_true")
    args=p.parse_args()
    with TemporaryDirectory() as tmp:
        print(json.dumps(main_review(args,Path(tmp)),sort_keys=True,indent=2))
