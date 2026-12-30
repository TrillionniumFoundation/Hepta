"""Verify three masked scan families offline. No target code is executed."""
from argparse import ArgumentParser
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import z3
from decode import ENV, ORACLE, Reader, assemble_all, digest, need, section
from obligations import Obligations

PRODUCTS = "2bc4dc9e55e332a6947be70486bb8226fa97fe7c09cb2f4cd82a243b63e28b11"
PROPOSAL = "cf3803d6f9d335c947dfae5e50255aec099e06d0b9584e633d7dfa3b017b079b"
TEMPLATE = "00226eacc72933da08b0562669e3b70e6ee5fa152f9d5cb659b9fc8bc801a4b4"
SUPPORT = "823303f2f44547cdae2cfe65fb6e6f03b7b16c08ff786482dc9e5a6d26c8c382"


def pinned(path, pin):
    raw = path.read_bytes()
    need(not path.is_symlink() and digest(raw) == pin, path.name)
    return raw


def requests(mask, scan, objects):
    products = json.loads(pinned(mask/"products.json", PRODUCTS))
    pinned(mask/"mask.hepta", products["source"])
    pinned(objects/"mask",products["emitter"])
    pinned(scan/"propose.py",PROPOSAL)
    base = runpy.run_path(str(scan/"propose.py"))["candidate"](1).encode("ascii")
    need(digest(base) == TEMPLATE, "template")
    expected, rows = {}, []
    # Derive every claimed object as data from the three retained samples.
    # Bind the derivation to the digest of all 768 original request rows.
    for sample in products["samples"]:
        k = sample["words"]
        raw = pinned(objects/f"v{k}.o",sample["sha256"])
        text = section(raw)
        need(digest(text) == sample["text_sha256"] and len(text) == sample["text_bytes"]
             and len(raw) == sample["elf_bytes"] and raw.count(text) == 1,"HIA sample")
        decoder = Reader(text)
        byte = decoder.decode(k,10)["needle_offset"]
        decoder.crosscheck(objects/f"v{k}.o")
        pos = raw.index(text)+byte
        for q in range(256):
            asm = base.replace(b"723401728380766730",str(q*0x0101010101010101).encode())
            asm = asm.replace(b"newline:u8 = const 10",f"newline:u8 = const {q}".encode())
            request = b"HIAVEC01"+bytes([k,q])+asm
            image = raw[:pos]+bytes([q])+raw[pos+1:]
            code = section(image)
            rows.append([k,q,digest(request),digest(image),digest(code)])
            expected[k,q] = code
    need(len(expected) == len(rows) == products["commands"] == 768 and
         digest(json.dumps(rows,separators=(",",":")).encode()) == products["ledger"], "HIA receipt")
    return products, expected


def controls(expected):
    # Negative controls only alter copies passed to the offline decoder.
    tests = {
        "wrong_branch":("760a","760b"),
        "unmasked_load":("62f17fcb6f07","62f17f486f07"),
        "unmasked_equality":("62f17d4b74c9","62f17d4874c9"),
        "wrong_signed_predicate":("62f37d4b3fd205","62f37d4b3fd202"),
        "wrong_destination":("c4c1fb92da","c4c1fb92d9"),
        "wrong_packing":("c1e210","c1e20f"),
        "wrong_disp8":("62f17f486f4703","62f17f486f4702"),
    }
    original = expected[4,10]
    for name,(before,after) in tests.items():
        old = bytes.fromhex(before)
        need(original.count(old) == 1, name)
        try:
            Reader(original.replace(old,bytes.fromhex(after))).decode(4,10)
        except ValueError:
            continue
        raise ValueError(("negative control passed",name))
    return list(tests)


def lean_check(formal, lean, work):
    lock = json.loads(pinned(formal/"toolchain-lock.json",
                             "af6824b79535fcf144ff823444649ef218b8af84a211cb2e9fa3082629003036"))
    pinned(lean,lock["lean_binary_sha256"])
    files = pinned(formal/"proof-dependencies.txt",
                   "77616e1c541092ffc3f6c32b02cf37746bef0466732c381e99e28de1b23310fa")
    paths = ["libInit_shared.so","libleanshared.so","libleanshared_1.so"]
    paths.extend(p for p in files.decode().splitlines() if p and not p.startswith("#"))
    hashes = {"lib/lean/"+p:digest((lean.parent.parent/"lib/lean"/p).read_bytes()) for p in paths}
    need(digest(json.dumps(hashes,sort_keys=True,separators=(",",":")).encode()) == SUPPORT, "Lean files")
    raw = (HERE/"MaskCounts.lean").read_bytes()
    need(not re.search(rb"\b(?:axioms?|admit|sorry|sorryAx|native_decide|unsafe|opaque|extern)\b",raw),
         "forbidden proof shortcut")
    names = re.findall(r"^theorem (\w+) ",raw.decode(),re.M)
    need(len(set(names)) == len(names) == 10 and names[-1] == "result_exact","theorem set")
    query = "".join(f"#print axioms MaskCounts.{n}\n" for n in names)
    (work/"MaskCounts.lean").write_bytes(raw + query.encode())
    env = dict(ENV, LEAN_SYSROOT=str(lean.parent.parent),LEAN_PATH=str(work),HOME=str(work))
    cmd = [str(lean),"--trust=0","-j1","-DElab.async=false","-DwarningAsError=true","MaskCounts.lean"]
    result = subprocess.run(cmd,cwd=work,env=env,capture_output=True,timeout=120,text=True)
    rows = result.stdout.splitlines()
    need(result.returncode == 0 and not result.stderr and len(rows) == len(names),
         (result.stderr,result.stdout[:400]))
    deps = set()
    for row,name in zip(rows,names):
        m = re.fullmatch(r"'MaskCounts\."+name+r"' depends on axioms: \[(.*)\]",row)
        need(m,row)
        deps.update(m[1].split(", "))
    need(deps <= {"propext","Quot.sound","Classical.choice"}, "Lean dependencies")
    return dict(version=lock["version"], support_sha256=SUPPORT, source_sha256=digest(raw),
                theorems=names, dependencies=sorted(deps))


def main(root, lean, objects, mask, scan):
    need(sys.flags.isolated and sys.dont_write_bytecode and z3.get_version_string()=="4.15.4",
         "Python -IB with z3-solver 4.15.4.0")
    products, expected = requests(mask,scan,objects)
    negatives = controls(expected)
    with TemporaryDirectory() as tmp:
        work = Path(tmp).resolve()
        shapes = assemble_all(mask/"oracle.S",work,expected)
        proof = lean_check(root/"formal",lean,work)
    return dict(schema="hepta.hia.mask-model.v1", oracle_sha256=ORACLE, products_sha256=PRODUCTS,
                ledger_sha256=products["ledger"], hia_source_sha256=products["source"],
                emitter_sha256=products["emitter"], template_sha256=TEMPLATE, assemblies=shapes,
                rejected_mutations=negatives, lean=proof, local=Obligations().run(),
                modeled_objects=len(expected), hardware_verified=False, target_executed=False,
                whole_compiler_proof=False)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("root","lean","objects"):
        parser.add_argument(name,type=Path)
    for name,default in (("scan","hia_agent_scan"),("mask","hia_mask_scan")):
        parser.add_argument("--"+name,type=Path,default=HERE.parent/default)
    record = main(**{k:p.resolve(strict=True) for k,p in vars(parser.parse_args()).items()})
    print(json.dumps(record,indent=2,sort_keys=True))
