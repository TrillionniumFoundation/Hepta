"""Canonical authoring v2 with stable line comments and explicit Core checks."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re
import struct
import sys

RELEASE = "e4ff3f3972a052a4e970d83ae7d7e51a434264fa495b41531f80c828bcc5b1c9"
LIMITS = "f44e1ad2bca8dc41041061dc075e94f9d4421b20d329438b5b9df031eb6d0c26"
NAME = r"[A-Za-z_][A-Za-z0-9_]{0,127}"


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(raw):
    return sha256(raw).hexdigest()


def bind(root, native=None):
    sys.path.insert(0,str(root.resolve()))
    if native is None:
        return
    need(sha(native.read_bytes())==RELEASE,"unexpected hia-self identity")
    lib=root/"experiments/hia_x64_allocator"
    need(sha((lib/"limits.py").read_bytes())==LIMITS,"unexpected native resource helper")
    sys.path.insert(0,str(lib.resolve()))


def frame(mode, names=(), cap=None):
    if mode=="exports":
        need(names and len(set(names))==len(names) and all(re.fullmatch(NAME,n) for n in names),
             "explicit, distinct export names required")
        need(type(cap) is int and 1<=cap<=1048576,"provide explicit buffer cap in 1..1048576")
        return b"HBE1"+struct.pack("<I",cap)+b"exports("+",".join(names).encode("ascii")+b")\n"
    need(not names and cap is None,"only exports takes names and cap")
    need(mode in ("plain","bounded","v6"),"unknown native route")
    return {"plain":b"","bounded":b"HBR1","v6":b"HBV1"}[mode]


def native_pair(tool, header, original, formatted):
    from limits import limited
    products=[]
    for label,source in (("original",original),("formatted",formatted)):
        child=limited(tool,header+source,build=True,mib=128)
        if child.returncode or child.stderr or not child.stdout:
            return dict(matched=False,refused=label,exit=child.returncode,
                        output_bytes=len(child.stdout),stderr_bytes=len(child.stderr))
        products.append(child.stdout)
    a,b=products
    return dict(matched=a==b,sha256=sha(a),formatted_sha256=sha(b),output_bytes=len(a),
                container="elf" if a.startswith(b"\x7fELF") else "raw",executed=False)


def format_v2(raw, verified):
    """One syntax statement per non-comment line. Keep each comment with its statement."""
    from hepta import hia_agent_assembly as asm
    canonical=asm._render_assembly_document(verified.as_dict())
    forms=iter(canonical.rstrip("\n").split("\n"))
    comments=asm.declared_assembly_header(raw)==asm.AUTHORING_HEADER
    lines=[]
    stats=Counter()
    entry=None
    for original in raw.decode("utf-8").split("\n"):
        line=original.removesuffix("\r").strip(" \t")
        if not line:
            continue
        code=asm._without_comment(line) if comments else line
        suffix=line[len(code):].lstrip(" \t")
        if suffix:
            need(suffix.startswith("#"),"unexpected comment syntax")
            stats["comments"]+=1
        if not code:
            lines.append(suffix)
            continue
        current=next(forms,None)
        need(current is not None,"more statements than rendered Core")
        if current.startswith("hia-asm.v1 "):
            current="hia-asm.v2 "+current[len("hia-asm.v1 "):]
        elif current.startswith("fn "):
            fn=asm._FUNCTION.fullmatch(current)
            need(fn is not None,"unexpected function rendering")
            entry=(fn[5],fn[2])
        elif current.startswith("block "):
            block=asm._BLOCK.fullmatch(current)
            if block and block.groups()==entry and block[2]:
                current=f"block {block[1]}(*)"
                stats["entry"]+=1
        elif current=="end":
            entry=None
        elif (m:=re.fullmatch(r'(  [^=]+) = const\(\) \{"value":(-?[0-9]+|true|false|null)\}',current)):
            current=f"{m[1]} = const {m[2]}"
            stats["literal"]+=1
        elif (m:=re.fullmatch(r'(  [^=]+) = call\(([^()]*)\) \{"function":"([A-Za-z_0-9]+)"\}',current)):
            current=f"{m[1]} = call {m[3]}({m[2]})"
            stats["call"]+=1
        lines.append(current+("  "+suffix if suffix else ""))
    need(next(forms,None) is None,"fewer statements than rendered Core")
    return ("\n".join(lines)+"\n").encode(),dict(stats)


def migrate(raw, checked):
    from hepta.hia_agent_assembly import assemble_program
    out,stats=format_v2(raw,checked)
    again=assemble_program(out)
    need(again.canonical_bytes==checked.canonical_bytes,"formatter changed Core")
    need(format_v2(out,again)[0]==out,"formatter not idempotent")
    return out,stats
