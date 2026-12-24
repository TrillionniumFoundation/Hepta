#!/usr/bin/env python3
"""Source-pinned Linux direct COFF producer and actual Windows MSVC/loader gate.

Linux never claims a Windows pass. Windows consumes exactly the seven known
objects, independently rechecks their Core/COFF proof, links only an independent
C/MASM observer, parses final PE file bytes, and reconciles the actual loader
observations before reporting the finite scope as qualified.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from hepta.hia_core_api import build_windows_x64_scalar_object, validate_windows_x64_scalar_object
from hepta.hia_windows_x64_scalar_validation import bind_windows_x64_scalar_object
from tests.test_hia_windows_x64_scalar import fixture_cores

EXPORTS = ["constant_return_long", "identity", "win_add", "sub_leaf", "mul_leaf",
           "quad_leaf_long", "literal_chain"]
OBJECTS = [
    "8c53c5d28ad120b781798159764c559d249b84d459feca11ada948fc565a8d79",
    "7493d209312546f09e3fe1ee4be5551ad28c7e70922dc6dc1525ab2b692c1628",
    "0076e10d5ca0320629f8b6a0a8430d9679978de67abfa5cc8c5068e9494472c4",
    "44deac7f894b1c45064190fd93ef95179ca58000aee8b90de44aa090752b6925",
    "39c63e3c1b8c663eb8f3048aac56b2eb9eef5197dac59365f5467cdfbeba6e40",
    "14c9da46a7e6e149640bc648307bf33cff8b58f87bf4707753ac0eda646b3647",
    "2d110472b82bc257230e16535d6a281836a3b69cf8430145668409bf7fcdef40",
]
FIXTURE = ROOT / "tests/fixtures/hia_windows_x64_coff"
SHA = re.compile(r"[0-9a-f]{40}\Z")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def read_regular(path, limit):
    require(not path.is_symlink() and path.is_file(), "ordinary fixture file required")
    before = path.stat()
    require(0 < before.st_size <= limit, "bounded fixture file required")
    data = path.read_bytes()
    after = path.stat()
    identity = lambda p: (p.st_dev, p.st_ino, p.st_size, p.st_mtime_ns, p.st_ctime_ns)
    require(identity(before) == identity(after) and len(data) == before.st_size,
            "fixture changed during read")
    return data


def save_json(path, data):
    path.write_text(json.dumps(data, sort_keys=True, indent=2) + "\n", encoding="utf-8")


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args], timeout=30).decode().strip()


def pin(expected):
    require(type(expected) is str and SHA.fullmatch(expected) and git("rev-parse", "HEAD") == expected,
            "exact source checkout required")
    require(not git("status", "--porcelain=v1", "--untracked-files=all"), "source checkout must be clean")
    return {"commit": expected, "tree": git("rev-parse", "HEAD^{tree}")}


def outside_new(path):
    path = path.resolve()
    require(ROOT not in path.parents and path != ROOT and not path.exists(),
            "new evidence directory outside source required")
    path.mkdir(parents=True)
    return path


def validate_proof(receipt, raw, obj, canonical):
    require(receipt["ok"] is True and receipt["status"] == "smt_validated_not_executed"
            and receipt["input_sha256"] == digest(raw) and receipt["core_sha256"] == canonical
            and receipt["object_sha256"] == digest(obj), "proof must bind exact Core and supplied object")
    require([row["name"] for row in receipt["obligations"]] ==
            ["full_rax_equals_core_u64_result", "nonvolatile_gprs_and_rsp_unchanged_before_ret"]
            and all(row["expected"] == row["result"] == "unsat"
                    and digest(row["smt2"].encode()) == row["smt2_sha256"] for row in receipt["obligations"])
            and receipt["checker_before"] == receipt["checker_after"]
            and receipt["solver_before"] == receipt["solver_after"], "exact two stable independent proofs required")
    require(receipt["scope"]["supplied_object_only"] and not receipt["scope"]["re_emission_used"]
            and not receipt["scope"]["execution_authorized"], "no producer fallback or execution authority")


def prepare(out, source):
    require(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux x64 producer required")
    rows = []
    for i, (name, expected, raw) in enumerate(zip(EXPORTS, OBJECTS, fixture_cores(), strict=True)):
        stem = "leaf" + str(i)
        core_path, obj_path, proof_path = (out / (stem + suffix)
                                         for suffix in (".core.json", ".obj", ".build.json"))
        core_path.write_bytes(raw)
        receipt = build_windows_x64_scalar_object(raw, obj_path)
        obj = read_regular(obj_path, 512)
        require(digest(obj) == expected == receipt["artifact_sha256"], "known exact COFF object identity differs")
        validate_proof(receipt["validation"], raw, obj, receipt["core_sha256"])
        text, binding = bind_windows_x64_scalar_object(obj, export=name)
        require(binding == receipt["validation"]["object_binding"], "independent binding differs")
        save_json(proof_path, receipt)
        rows.append({"index": i, "export": name, "raw_core_sha256": digest(raw),
                     "canonical_core_sha256": receipt["core_sha256"], "object_sha256": expected,
                     "object_bytes": len(obj), "text_sha256": digest(text), "text_bytes": len(text),
                     "build_receipt_sha256": digest(read_regular(proof_path, 4*1024*1024))})
    manifest = {"schema": "hepta.hia.windows-x64-coff-native-fixtures.v1",
                "source": source, "producer": "Linux x86_64 hosted direct COFF",
                "windows_native_execution_observed": False, "fixtures": rows}
    save_json(out / "manifest.json", manifest)
    return manifest


def verify_inputs(directory, source, *, reprove):
    expected_files = {"manifest.json"} | {"leaf" + str(i) + suffix for i in range(7)
                    for suffix in (".core.json", ".obj", ".build.json")}
    require(directory.is_dir() and not directory.is_symlink() and
            {p.name for p in directory.iterdir()} == expected_files, "exact fixture artifact members required")
    raw_manifest = read_regular(directory / "manifest.json", 65536)
    manifest = json.loads(raw_manifest)
    require(manifest["schema"] == "hepta.hia.windows-x64-coff-native-fixtures.v1"
            and manifest["source"] == source and manifest["producer"] == "Linux x86_64 hosted direct COFF"
            and manifest["windows_native_execution_observed"] is False and len(manifest["fixtures"]) == 7,
            "fixture source/producer identity differs")
    objects, proofs, texts = [], [], []
    for i, (name, expected, raw, row) in enumerate(zip(EXPORTS, OBJECTS, fixture_cores(),
                                                      manifest["fixtures"], strict=True)):
        stem = "leaf" + str(i)
        core, obj, receipt_path = (directory / (stem + suffix)
                                   for suffix in (".core.json", ".obj", ".build.json"))
        object_bytes = read_regular(obj, 512)
        require(read_regular(core, 131072) == raw and digest(object_bytes) == expected
                and row["index"] == i and row["export"] == name and row["raw_core_sha256"] == digest(raw)
                and row["object_sha256"] == expected and row["object_bytes"] == len(object_bytes),
                "artifact exact source/COFF mismatch")
        receipt_raw = read_regular(receipt_path, 4*1024*1024)
        require(digest(receipt_raw) == row["build_receipt_sha256"], "producer receipt mismatch")
        receipt = json.loads(receipt_raw)
        validate_proof(receipt["validation"], raw, object_bytes, row["canonical_core_sha256"])
        text, binding = bind_windows_x64_scalar_object(object_bytes, export=name)
        require(binding == receipt["validation"]["object_binding"] and row["text_sha256"] == digest(text)
                and row["text_bytes"] == len(text), "exact complete text mismatch")
        if reprove:
            proof = validate_windows_x64_scalar_object(raw, object_bytes)
            validate_proof(proof, raw, object_bytes, row["canonical_core_sha256"])
            require(proof["object_binding"] == binding, "independent local proof object extent differs")
            proofs.append(proof)
        objects.append(obj.resolve())
        texts.append(text)
    return objects, texts, proofs, digest(raw_manifest)


def bind_pe(data, texts):
    """Independent PE32+ file binding for exactly seven C-name exports.

    Nothing executes here. Explicitly refuses forwarded/duplicate symbols and
    writable code, requires each full original object text extent in file bytes.
    """
    require(type(data) is bytes and 256 <= len(data) <= 32*1024*1024 and data[:2] == b"MZ",
            "bounded DOS+PE image required")
    def unpack(fmt, at):
        require(0 <= at <= len(data)-struct.calcsize(fmt), "truncated PE table")
        return struct.unpack_from(fmt, data, at)
    pe = unpack("<I", 0x3c)[0]
    require(pe >= 64 and data[pe:pe+4] == b"PE\0\0", "exact PE signature required")
    machine, sections, _, _, _, optional_size, flags = unpack("<HHIIIHH", pe+4)
    opt = pe+24
    require(machine == 0x8664 and 1 <= sections <= 96 and optional_size >= 120
            and flags & 2 and not flags & 0x2000 and unpack("<H", opt)[0] == 0x20b
            and unpack("<I", opt+108)[0] >= 1, "AMD64 PE32+ executable, not DLL, required")
    export_rva, export_size = unpack("<II", opt+112)
    require(export_rva and export_size >= 40, "export directory absent")
    records = []
    for i in range(sections):
        name, virtual_size, addr, raw_size, at, _, _, _, _, attrs = unpack(
            "<8sIIIIIIHHI", opt+optional_size+40*i)
        require(raw_size == 0 or (at > 0 and at+raw_size <= len(data)), "unbounded section raw extent")
        records.append((name.rstrip(b"\0"), virtual_size, addr, raw_size, at, attrs))
    def section_for(rva, size):
        matches = [r for r in records if r[2] <= rva and rva-r[2]+size <= r[1]
                   and rva-r[2]+size <= r[3]]
        require(len(matches) == 1, "unique complete file-backed RVA extent required")
        r = matches[0]
        return r, r[4]+rva-r[2]
    def at_rva(rva,size):
        return section_for(rva,size)[1]
    _, _, _, _, _, ordinal_base, functions, names, func_at, name_at, ord_at = unpack(
        "<IIHHIIIIIII", at_rva(export_rva,40))
    require(ordinal_base >= 1 and functions == names == 7, "exact seven export inventory required")
    table = { }
    indices=set()
    for i in range(7):
        n_rva=unpack("<I",at_rva(name_at+4*i,4))[0]
        # Bound name to its file-backed section, not an unreviewed trailing file region.
        section, n_at=section_for(n_rva,1)
        limit=min(n_at+193,section[4]+min(section[1],section[3]))
        end=data.find(b"\0",n_at,limit)
        require(n_at < end, "missing export name terminator")
        name=data[n_at:end].decode("ascii")
        ordinal=unpack("<H",at_rva(ord_at+2*i,2))[0]
        require(name in EXPORTS and name not in table and ordinal < 7 and ordinal not in indices,
                "unmatched or duplicate export/ordinal")
        indices.add(ordinal)
        rva=unpack("<I",at_rva(func_at+4*ordinal,4))[0]
        require(not export_rva <= rva < export_rva+export_size, "forwarded export forbidden")
        text=texts[EXPORTS.index(name)]
        part, file_at=section_for(rva,len(text))
        require(part[0] == b".text" and part[5] & 0x20000000 and part[5] & 0x40000000
                and not part[5] & 0x80000000 and data[file_at:file_at+len(text)] == text,
                "full original text does not match readonly executable PE section")
        table[name]={"rva":rva,"file_offset":file_at,"size":len(text),"text_sha256":digest(text)}
    require(set(table) == set(EXPORTS) and len({entry["rva"] for entry in table.values()}) == 7,
            "missing/aliased export RVA")
    spans=sorted((r["rva"],r["rva"]+r["size"]) for r in table.values())
    require(all(a[1] <= b[0] for a,b in zip(spans,spans[1:])), "overlapping loaded spans")
    return {"pe_sha256":digest(data),"pe_bytes":len(data),"machine":"AMD64","exports":table}


def expected_value(i):
    edge=(0,1,2,3,(1<<64)-1,(1<<64)-2,0x8000000000000000,0x7fffffffffffffff,
          0xffffffff,0x100000000,0xaaaaaaaaaaaaaaaa,0x5555555555555555)
    mask=(1<<64)-1
    if i < len(edge): return edge[i]
    z=(0x9e3779b97f4a7c15*i+0xd1b54a32d192ed03)&mask
    z^=z>>29;z=(z*0xbf58476d1ce4e5b9)&mask;return z^(z>>32)


def validate_output(stdout, binding):
    """Independently reconcile complete native stdout with PE file RVAs and oracle."""
    lines=stdout.decode("ascii").splitlines()
    require(lines and lines[0]=="HOST native_windows_amd64" and
            lines[-1]=="PASS 2800 native Windows AMD64 linked-and-loaded integer leaf calls",
            "actual terminal success/host evidence required")
    cursor=1; masks=[]
    for i,name in enumerate(EXPORTS):
        entry=binding["exports"][name]
        for phase in ("before","after"):
            cols=lines[cursor].split()
            require(cols[:3]==["MAP",str(i),phase] and len(cols)==8 and int(cols[3],16)==entry["rva"]
                    and int(cols[4])==entry["size"] and cols[5:]==["MEM_IMAGE","PAGE_EXECUTE_READ","exact"],
                    "actual loaded RVA/protection/span differs from exact PE")
            masks.append({"index":i,"phase":phase,**entry,"mapping":"MEM_IMAGE PAGE_EXECUTE_READ"})
            cursor+=1
            if phase=="before":
                for j in range(400):
                    row=lines[cursor].split();cursor+=1
                    require(len(row)==21 and row[:3]==["ROW",str(i),str(j)], "ordered native result row missing")
                    a,b,c,d,answer,*canaries=[int(v,16) for v in row[3:]]
                    require((a,b,c,d)==(expected_value(j%20),expected_value(j//20),
                                         expected_value(j+21),expected_value(431-j)), "native test input differs")
                    oracle=[(1<<64)-1,a,a+b,a-b,a*b,(a+b)*(c-d),17293822569102704640*a+b][i]&((1<<64)-1)
                    require(answer==oracle and canaries == [0x9e3779b900000000+k for k in range(1,9)]
                            + [0] + [0x12345670+k for k in range(4)], "actual result or integer ABI canary differs")
        require(lines[cursor]==f"LEAF {i} {entry['size']} 400","leaf completion mismatch")
        cursor+=1
    require(cursor==len(lines)-1 and len(masks)==14,"unexpected extra/missing native evidence")
    return {"native_calls":2800,"integer_abi_rows":2800,"mapping_rows":masks,
            "raw_stdout_sha256":digest(stdout)}


def run_recorded(out,name,argv,timeout=45):
    try:
        process=subprocess.run([str(a) for a in argv],cwd=out,capture_output=True,timeout=timeout)
    except subprocess.TimeoutExpired as error:
        (out/(name+".stdout")).write_bytes(error.stdout or b"")
        (out/(name+".stderr")).write_bytes(error.stderr or b"")
        save_json(out/(name+".command.json"),{"argv":[str(a) for a in argv],"timeout":timeout})
        raise
    (out/(name+".stdout")).write_bytes(process.stdout)
    (out/(name+".stderr")).write_bytes(process.stderr)
    save_json(out/(name+".command.json"),{"argv":[str(a) for a in argv],"exit_code":process.returncode})
    require(process.returncode==0,"native harness command failed: "+name)
    return process.stdout


def qualify(directory,out,source):
    require(platform.system()=="Windows" and platform.machine().upper()=="AMD64",
            "actual Windows AMD64 host required")
    objects,texts,proofs,input_manifest_sha=verify_inputs(directory,source,reprove=True)
    save_json(out/"pre-link-proofs.json",proofs)
    # Use the runner's already installed VS x64 developer toolchain only.
    root=Path(os.environ["VCToolsInstallDir"]).resolve(strict=True)
    tools={name:(root/"bin/Hostx64/x64"/(name+".exe")).resolve(strict=True)
           for name in ("cl","ml64","link")}
    require(all(root in p.parents and p.is_file() for p in tools.values()),"exact x64 VS tools required")
    save_json(out/"tool-identities.json",{name:{"filename":p.name,"sha256":digest(read_regular(p,64*1024*1024))}
                                        for name,p in tools.items()})
    driver=out/"driver_windows.c"; observer=out/"observe_windows.asm"
    driver.write_bytes(read_regular(FIXTURE/driver.name,65536))
    observer.write_bytes(read_regular(FIXTURE/observer.name,65536))
    cobj=out/"driver.obj"; asmobj=out/"observer.obj"; executable=out/"linked-leaves.exe"
    save_json(out/"harness-identity.json",{
        "driver_sha256":digest(read_regular(driver,65536)),"observer_sha256":digest(read_regular(observer,65536))})
    run_recorded(out,"compile-observer-c",[tools["cl"],"/nologo","/c","/std:c11","/W4","/WX","/O2","/MT",
                                         "/Fo"+str(cobj),driver])
    run_recorded(out,"assemble-observer-only",[tools["ml64"],"/nologo","/Cp","/Fo"+str(asmobj),"/c",observer])
    run_recorded(out,"link-original-coff",[tools["link"],"/nologo","/OUT:"+str(executable),"/MACHINE:X64",
                                         "/SUBSYSTEM:CONSOLE","/INCREMENTAL:NO","/OPT:NOICF","/OPT:NOREF",
                                         "/DYNAMICBASE","/NXCOMPAT",*("/EXPORT:"+name for name in EXPORTS),
                                         cobj,asmobj,*objects])
    data=read_regular(executable,32*1024*1024)
    binding=bind_pe(data,texts)
    save_json(out/"final-pe-binding.json",binding)
    stdout=run_recorded(out,"actual-windows-execution",[executable,*objects],timeout=30)
    observed=validate_output(stdout,binding)
    require(read_regular(executable,32*1024*1024)==data,"linked image changed across execution")
    _,same_texts,_,manifest_after=verify_inputs(directory,source,reprove=False)
    require(same_texts==texts and manifest_after==input_manifest_sha,"source COFF artifact changed across run")
    return {"schema":"hepta.hia.windows-x64-coff-native-execution.v1","ok":True,"source":source,
            "fixture_manifest_sha256":input_manifest_sha,"objects":OBJECTS,"final_pe":binding,
            "observations":observed,"actual_windows_native_amd64":True,"scope":"seven fixed register-only u64 leaves",
            "full_windows_backend":False,"full_abi_proved":False,"whole_native_delivery_qualified":False,
            "production_installation":False}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--mode",choices=("prepare","windows"),required=True)
    parser.add_argument("--expected-commit",required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--fixtures",type=Path)
    args=parser.parse_args()
    require((args.mode=="windows")==bool(args.fixtures),"fixture input applies only to actual Windows gate")
    source=pin(args.expected_commit)
    out=outside_new(args.output)
    try:
        if args.mode=="prepare":
            result=prepare(out,source)
        else:
            result=qualify(args.fixtures.resolve(),out,source)
        require(pin(args.expected_commit)==source,"exact source identity changed")
        if args.mode=="windows": save_json(out/"result.json",result)
        print(json.dumps(result,sort_keys=True))
        return 0
    except Exception as exc:
        save_json(out/"failure.json",{"ok":False,"source":source,"type":type(exc).__name__,"message":str(exc)})
        raise


if __name__=="__main__":
    raise SystemExit(main())
