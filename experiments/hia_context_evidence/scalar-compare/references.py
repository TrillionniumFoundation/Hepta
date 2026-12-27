"""Emit fixed, independently compilable C++ and Rust sources for the 47 arithmetic DAGs."""
import base64
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import zlib

CAPTURE = "03e60ac1a8361910850557dbbcacb89f98438e2769e1b5fb7e9d2dac91b901be"
ROOT = Path(__file__).resolve().parent
ENV = {"PATH":"/usr/bin:/bin","LC_ALL":"C","LANG":"C","SOURCE_DATE_EPOCH":"1"}
CPP = ("-std=c++20","-O3","-m64","-march=x86-64","-mtune=generic","-fPIC","-fno-lto",
       "-ffunction-sections","-g0","-Wall","-Wextra","-Werror","-c","reference.cpp","-o","cpp.o")
RUST = ("--edition=2024","--crate-name=reference","--crate-type=lib","--target=x86_64-unknown-linux-gnu",
        "--emit=obj","-Copt-level=3","-Ctarget-cpu=x86-64","-Crelocation-model=pic",
        "-Cpanic=abort","-Ccodegen-units=1","-Cdebuginfo=0","-Dwarnings","reference.rs","-o","rust.o")


def check(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def original(path):
    raw = path.read_bytes()
    check(digest(raw)==CAPTURE,"wrong scalar-general campaign")
    cases = [r for r in json.loads(raw)["cases"] if r["mode"]=="automatic"]
    check(len(cases)==47==len({r["source_sha256"] for r in cases}),"unique automatic cases required")
    for row in cases:
        name = row["case"]
        proof = row["assessment"]["proof"]
        item = proof["image_binding"]
        check(digest(row["canonical_core"].encode())==proof["core_sha256"]
              and digest(row["source"].encode())==row["source_sha256"]
              and name==proof["entry"] and re.fullmatch("[a-z][a-z0-9]*",name)
              and [r["result"] for r in proof["checks"]]==["sat"]+["unsat"]*4,"Core identity")
        body = bytes.fromhex(row["assessment"]["text_hex"])
        final = zlib.decompress(base64.b64decode(row["image_zlib_base64"],validate=True))
        start = item["linked_text_file_offset"]
        check(item["entry_offset"]==0 and item["entry_symbol"]==name
              and digest(final)==item["final_image_sha256"] and digest(body)==item["linked_text_sha256"]
              and len(body)==proof["text_bytes"] and final[start:start+len(body)]==body,"HIA mapping")
    return cases


def generate(cases):
    rust = ["#![no_std]",""]
    cpp = ["#include <cstdint>","#include <type_traits>","using U = std::uint64_t;",
           "static_assert(sizeof(U) == 8 && std::is_unsigned_v<U>);",""]
    for row in cases:
        function, = json.loads(row["canonical_core"])["functions"]
        block, = function["blocks"]
        name = row["case"]
        check(name==function["name"] and function["effects"]==[] and function["returns"]==["u64"]
              and 1<=len(function["params"])<=6,"bad signature")
        args = {p["name"]:f"_a{i}" for i,p in enumerate(function["params"])}
        rust_args = ", ".join(f"{arg}: u64" for arg in args.values())
        cpp_args = ", ".join(f"[[maybe_unused]] U {arg}" for arg in args.values())
        rust += ["#[unsafe(no_mangle)]","#[inline(never)]",
                 f'pub extern "C" fn {name}({rust_args}) -> u64 {{']
        cpp += [f'extern "C" [[gnu::noinline]] U {name}({cpp_args}) noexcept {{']
        for index,op in enumerate(block["ops"]):
            spec, = op["out"]
            variable = f"v{index}"
            if op["op"]=="const":
                k = op["attrs"]["value"]
                check(type(k) is int and 0<=k<2**64,"out-of-range constant")
                r,c = f"{k}u64", f"U{{{k}ULL}}"
            else:
                method,sign = {"int.add.wrap":("wrapping_add","+"),"int.sub.wrap":("wrapping_sub","-"),
                               "int.mul.wrap":("wrapping_mul","*")}[op["op"]]
                left,right = (args[value] for value in op["args"])
                r,c = f"{left}.{method}({right})",f"{left} {sign} {right}"
            check(spec["type"]=="u64" and spec["name"] not in args,"bad SSA")
            args[spec["name"]] = variable
            rust.append(f"    let {variable}: u64 = {r};")
            cpp.append(f"    const U {variable} = {c};")
        result, = block["term"]["values"]
        cpp.extend([f"    return {args[result]};","}",""])
        rust.extend([f"    {args[result]}","}",""])
    return {"reference.cpp":"\n".join(cpp).encode(),"reference.rs":"\n".join(rust).encode()}


def command(exe, flags, cwd):
    proc = subprocess.run([str(exe),*flags],cwd=cwd,env=ENV,capture_output=True,text=True,timeout=40)
    check(proc.returncode==0 and not proc.stderr,"compiler/tool output: "+proc.stderr[:600])
    return proc.stdout.strip()


def compile_both(cases, rustc, gxx):
    files = generate(cases)
    with TemporaryDirectory(prefix="compare-u64-") as tmp:
        folder = Path(tmp)
        for name,data in files.items():
            check((ROOT/name).read_bytes()==data,"source file differs from canonical generator")
            (folder/name).write_bytes(data)
        command(gxx, CPP, folder)
        command(rustc, RUST, folder)
        return {key:(folder/f"{key}.o").read_bytes() for key in ("cpp","rust")}
