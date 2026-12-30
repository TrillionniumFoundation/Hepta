# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compile fixed sources only, never execute resulting application images."""
import hashlib
import re
import platform
import subprocess


def digest(data):
    return hashlib.sha256(data).hexdigest()


def files(root,dual):
    for label,folder in (("tree",root),("dual/src",dual/"src"),("dual/targets",dual/"targets")):
        for f in sorted(folder.rglob("*.hepta")):
            if f.is_symlink():
                raise ValueError("source symlink")
            yield label,str(f.relative_to(folder)),f.read_bytes()


def argv(command):
    if platform.system()=="Linux":
        if platform.machine() in ("aarch64","arm64"):
            return [command]
        if platform.machine()=="x86_64":
            return ["qemu-aarch64",command]
    raise ValueError("unsupported host")


def run(command,raw):
    result=subprocess.run(argv(command),input=raw,capture_output=True,timeout=45,
                          env={'PATH':'/usr/bin:/bin','LC_ALL':'C'})
    if result.returncode not in (0,75) or result.stderr or (result.returncode==0)!=bool(result.stdout):
        raise ValueError((result.returncode,result.stderr[:120],len(result.stdout)))
    return result.stdout


def category(raw):
    if raw.startswith(b"{"):
        return "core_json"
    if raw.startswith(b"hia-asm.v2"):
        return "v2"
    if not raw.startswith(b"hia-asm.v1 hepta.hia.program.v"):
        return "other"
    prefix=raw.splitlines()
    if not re.match(rb"hia-asm\.v1 hepta\.hia\.program\.v[89] [a-zA-Z_][a-zA-Z0-9_]{0,127}$",prefix[0]):
        return "schema_or_module"
    if len(prefix)<2 or not re.match(rb"fn [a-zA-Z]",prefix[1]):
        return "exports" if prefix[1].startswith(b"exports(") else "declaration"
    if b"readbuf" not in prefix[1] or prefix[1].count(b"mutbuf")!=2 or b" -> (u32)" not in prefix[1]:
        return "entry"
    if not prefix[1].startswith(b"fn f0(") and (len(raw)>65536 or raw.count(b"\nfn ")!=1):
        return "named_size_or_count"
    if raw.count(b" effects(read,write,trap) entry(")!=raw.count(b"\nfn "):
        return "effects"
    if max(map(int,re.findall(rb"\bv([0-9]+)\b",raw)),default=0)>=3520:
        return "ssa_limit"
    if b"buffer.copy_range(" in raw:
        return "copy_range"
    if b".u64.be(" in raw:
        return "big_endian_word"
    if re.search(rb"^  (?!v[0-9]+:|_|ret|branch|jump)",raw,re.MULTILINE):
        return "mixed_identifier"
    return "other_profile_condition"


def compare(group,name,raw,old,new,product):
    first=run(old,raw)
    latest=run(new,raw)
    if first and first!=latest:
        raise ValueError("baseline mismatch "+name)
    row={"path":name,"group":group,"source":digest(raw),"bytes":len(raw),"old":0 if first else 75,
         "new":0 if latest else 75}
    if latest:
        expected,text=product(raw)
        if expected!=latest:
            raise ValueError("reference mismatch "+name)
        row.update(image=digest(latest),image_bytes=len(latest),text=digest(text),text_bytes=len(text))
    else:
        row["observation"]=category(raw)
    return row
