"""Static GNU cross-check of every successful object. No target image is loaded."""
from argparse import ArgumentParser
from io import BytesIO
import json
from pathlib import Path
import re
from struct import unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cases import PINS,bundle,capture,digest,read,require,tests,unique
C = HERE.parent/"native-call-object"
HELPERS = {
    "binding.py":"7969ab4ef158336ac9c9e79e639efaed75480925c9d0a555f221235748503cf1",
    "fixtures.py":"cc9d8c7060cdf876607a17389312d9133e77c125644fa377ab20d6a332b68e8c",
    "elf_check.py":"401561ae9e1501b7f3c569ff763bf81a4b871552cd177cb43f3509bcac5239de",
    "run.py":"e9e94194bb2ee8bea2eebe032294194b06f6466574b5bbd3c10f372927c6ee57",
    "verify_link.py":"ead7ba918429861ffa495e344c52ddffd7ec3ec0cdf39ce5741d2e34170b66f8"}
for filename,pin in HELPERS.items():
    read(C/filename,pin)
# Import the earlier symbolic decoder workflow unchanged. Link GNU objects only in this new directory.
sys.path.insert(0,str(C))
from verify_link import symbolic
from binding import bind
from fixtures import capture as old_capture,fixed
from run import setup,checkout,CHECKOUT


def static_compare(case,row):
    from elftools.elf.elffile import ELFFile
    require(case["status"]==row["core_status"]==0,"only positive objects may enter the static reader")
    original = case["inputs"][0]
    previous = case["prior"]
    require(digest(original)==row["object_sha256"]==previous["object_sha256"],"raw object")
    resolved = bytes.fromhex(row["text_hex"])
    require(digest(resolved)==row["text_sha256"] and resolved==case["expected"],"controller result")
    with TemporaryDirectory(dir=HERE) as tmp:
        (Path(tmp)/"unit.o").write_bytes(original)
        def run(*args):
            p = subprocess.run(args,cwd=tmp,env={"PATH":"/usr/bin:/bin","LC_ALL":"C"},
                               timeout=8,text=True,check=True,capture_output=True)
            require(not p.stderr,"static tool diagnostic")
            return p.stdout
        before = run("/usr/bin/readelf","-Wr","unit.o")
        run("/usr/bin/ld","-shared","--build-id=none","-z","defs","-z","noexecstack",
            "-o","image.so","unit.o")
        after = run("/usr/bin/readelf","-Wr","image.so")
        assembly = run("/usr/bin/objdump","-d","-z","-w","-M","intel","image.so")
        raw = (Path(tmp)/"image.so").read_bytes()
    elf = ELFFile(BytesIO(raw))
    section = elf.get_section_by_name(".text")
    rx, = [p for p in elf.iter_segments() if p["p_type"]=="PT_LOAD" and p["p_flags"]&1]
    require(elf.header.e_machine=="EM_X86_64" and elf.header.e_type=="ET_DYN"
            and section["sh_flags"]==6 and rx["p_flags"]==5 and
            rx["p_vaddr"]==section["sh_addr"] and rx["p_offset"]==section["sh_offset"] and
            rx["p_memsz"]==len(resolved) and rx.data()==section.data()==resolved,"GNU RX text")
    require("There are no relocations in this file." in after
            and not any(s["sh_type"] in ("SHT_REL","SHT_RELA","SHT_RELR")
                        or s.name.startswith((".got",".plt")) for s in elf.iter_sections()),"unresolved ELF")
    base = section["sh_addr"]
    records = previous["functions"]
    for table in (".dynsym",".symtab"):
        actual = sorted((x.name,x["st_value"]-base,x["st_size"],x["st_info"]["bind"]=="STB_GLOBAL")
                        for x in elf.get_section_by_name(table).iter_symbols() if x["st_info"]["type"]=="STT_FUNC")
        expected = sorted((x["name"],x["offset"],x["size"],x["global"]) for x in records
                          if x["global"] or table==".symtab")
        require(actual==expected,"GNU symbol map")
    rows = [s.split() for s in before.splitlines() if "R_X86_64" in s]
    links = previous.get("relocations",[])
    patched = bytearray(original[64:64+len(resolved)])
    for parts,r in zip(rows,links,strict=True):
        slot = r["offset"]
        require(int(parts[0],16)==slot and int(parts[1],16)==(r["symbol_index"]<<32)|4
                and parts[2]=="R_X86_64_PLT32" and int(parts[3],16)==r["target_offset"]
                and parts[4:]==[r["target"],"-","4"],"GNU relocation")
        require(patched[slot-1:slot+4]==b"\xe8\0\0\0\0" and
                unpack_from("<i",resolved,slot)[0]==r["target_offset"]-slot-4==r["displacement"],
                "relative call destination")
        patched[slot:slot+4] = resolved[slot:slot+4]
    require(patched==resolved,"non-operand bytes changed")
    pc,calls,listing = 0,{},[]
    for line in assembly.splitlines():
        if not re.match(r"^\s*[0-9a-f]+:",line):
            continue
        loc,data,ins = line.split("\t",2)
        chunk = bytes.fromhex(data)
        require(int(loc[:-1],16)==base+pc and chunk and chunk==resolved[pc:pc+len(chunk)],"disassembly")
        canonical = " ".join(ins.split())
        if canonical.startswith("call "):
            calls[pc] = int(canonical.split()[1],16)-base
        listing.append([pc,len(chunk),canonical])
        pc += len(chunk)
    require(pc==len(resolved) and calls=={r["offset"]-1:r["target_offset"] for r in links},
            "GNU disassembly call inventory")
    return resolved,listing,dict(name=case["name"],object_sha256=digest(original),image_sha256=digest(raw),
        text_sha256=digest(resolved),text_bytes=len(resolved),instruction_count=len(listing),relocations=links,
        gnu_symbols=len(records),gnu_relocations_sha256=digest(before.encode()),objdump_sha256=digest(assembly.encode()))


def audit(report):
    import z3 as z
    from hepta.hia_safe_core import _solver_identity
    require(z.get_version_string()=="4.15.4","solver build")
    data = capture()
    prior = json.loads(data["../native-call-object/linked.json"],object_pairs_hook=unique)
    old = {r["name"]:r for r in prior["cases"]}
    modules = {v["name"]:v for v in fixed(old_capture()) if v["expected"]==0}
    for name in ("minimum","maximum_span"):
        modules[name] = bind(name,data["edge/"+name+".hepta"],data["edge/"+name+".plan.json"],0)
    results = []
    for case,row in zip(tests(data),report["records"],strict=True):
        name = case["name"]
        require(row["name"]==name and row["core_status"]==case["status"],"case")
        if case["status"]:
            require("text_hex" not in row and row["output_unchanged"],"failed output")
            continue
        text,listing,record = static_compare(case,row)
        if name in modules:
            unit = modules[name]
            funcs = case["prior"]["functions"]
            require(unit["module"].sha256==case["prior"]["core_sha256"],"original Core")
            # Use the HIA controller's exact output as the symbolically evaluated bytes.
            checks = [symbolic(unit["module"],text,funcs,record["relocations"],listing,f)
                      for f in funcs if f["global"]]
            record["entry_models"] = checks
            if name in old:
                require(checks==old[name]["proofs"] and
                        record["image_sha256"]==old[name]["linked"]["image_sha256"],"previous GNU model")
        results.append(record)
    models = [p for r in results for p in r.get("entry_models",[])]
    summary = dict(gnu_matches=len(results),modeled_entries=len(models),
                   functions=sum(r["gnu_symbols"] for r in results),
                   relocation_sites=sum(len(r["relocations"]) for r in results),
                   maximum_rel32=max(p["displacement"] for r in results for p in r["relocations"]),
                   entry_vm_cases=sum(p["vm_cases"] for p in models))
    require(summary==dict(gnu_matches=37,modeled_entries=11,functions=130,
                          relocation_sites=9,maximum_rel32=1300,entry_vm_cases=704),"audit scope")
    return dict(schema="hia.external.link-loop.audit.v1",checkout=CHECKOUT,records=results,summary=summary,
                solver=_solver_identity(z),helpers=HELPERS,checker_sha256=digest(read(Path(__file__))),
                toolchain={x:digest(Path("/usr/bin",x).read_bytes()) for x in ("ld","objdump","readelf")},
                generated_target_invoked=False,production_artifact_profile=False)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--checkout",type=Path,required=True)
    cli.add_argument("--emulator-dir",type=Path)
    cli.add_argument("--solver-dir",type=Path)
    root = setup(cli.parse_args())
    raw = read(HERE/"controlled.json")
    result = audit(json.loads(raw,object_pairs_hook=unique))
    result["controlled_sha256"] = digest(raw)
    checkout(root)
    sys.stdout.buffer.write(bundle(result))
