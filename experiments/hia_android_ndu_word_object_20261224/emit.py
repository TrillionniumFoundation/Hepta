"""Exact experimental Android ARM64 NDU owner object, not Linux retargeting.

Freshly verifies one immutable full source and emits A64 primitive machine
instructions to ELF from the shared explicitly reviewed primitive lowerer. Only
the two published eight-register foreign wrappers are present; no stack C ABI
arguments, platform-register x18, TLS, JNI, Android app or broader target claim.
The Android API24 link and target qualification remain independent owners.
"""
from __future__ import annotations
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
if __package__ in {None,""}:sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import verify_program
from hepta.hia_program_aarch64_direct import (
    _Emitter,_declared_source_identity,IMPORTS,MAX_FRAME_BYTES,MAX_TEXT_BYTES,MAX_ARTIFACT_BYTES)
from hepta.hia_native_aarch64_byte_abi import normalize_exports
from hepta.hia_machine_aarch64_elf import write_elf_object
from tools.qualify_hia_aarch64_ndu_word_object import (
    SOURCE_SHA,CORE_SHA,MANIFEST_SHA,EXPORTS)
from tests.test_hia_aarch64_word_memory import elf_rows,inspect_word_windows

PROFILE="hepta.hia.experimental.android-aarch64-api24-ndu-v9-object.v1"
TARGET="aarch64-linux-android"
MIN_ANDROID_API=24
PARAMS=["readbuf","mutbuf","readbuf","u64","u64"]
EFFECTS=["alloc","read","write","trap"]


@dataclass(frozen=True)
class AndroidOwnerObject:
    target: str
    profile: str
    min_api: int
    source_sha256: str
    core_sha256: str
    object_bytes: bytes
    text_bytes: bytes
    implementation_sha256: str
    exports: tuple
    function_count: int
    call_count: int
    word_count: int


def digest(b): return sha256(b).hexdigest()


def emit(source: bytes, original_manifest: bytes, *, target=TARGET,min_api=MIN_ANDROID_API):
    if (target!=TARGET or type(min_api) is not int or min_api!=MIN_ANDROID_API
        or type(source) is not bytes or type(original_manifest) is not bytes
        or digest(source)!=SOURCE_SHA or digest(original_manifest)!=MANIFEST_SHA):
        raise ValueError("explicit exact Android ARM64 API24 selected source/manifest required")
    if not __debug__:
        raise ValueError("independent source assertions cannot be disabled")
    # Refuse selected native owners before assembly can dispatch to their admission.
    before=_declared_source_identity()
    manifest=json.loads(original_manifest)
    if manifest["core_sha256"]!=CORE_SHA or tuple(tuple(x) for x in manifest["public"])!=EXPORTS:
        raise ValueError("original selected response manifest differs")
    p=assemble_program(source)
    q=verify_program(p)
    if p.sha256!=CORE_SHA or p.canonical_bytes!=q.canonical_bytes:
        raise ValueError("complete immutable v9 Core differs")
    doc=q.as_dict();functions=doc["functions"]
    selected={f["name"]:f for f in functions if f["name"] in dict(EXPORTS)}
    if set(selected)!=set(dict(EXPORTS)) or any(
        [v["type"] for v in f["params"]]!=PARAMS or f["returns"]!=["u32"] or
        sorted(f["effects"])!=sorted(EFFECTS) for f in selected.values()):
        raise ValueError("exact Android synchronous eight-register C ABI required")
    own=Path(__file__).read_bytes()
    validators={name:digest((ROOT/name).read_bytes()) for name in (
        "tests/test_hia_aarch64_word_memory.py",
        "tools/qualify_hia_aarch64_ndu_word_object.py")}
    # Common primitive instruction selection, explicitly no incidental public
    # scalar wrappers: Android C ABI boundary is only the two exact 8-word
    # pointer/length+u64 signatures. This path never constructs a Linux object.
    emitter=_Emitter(doc,frozenset(),normalize_exports(EXPORTS,q))
    text,reloc=emitter.render_text()
    artifact=write_elf_object(text,emitter.symbols,reloc)
    if (before!=_declared_source_identity() or own!=Path(__file__).read_bytes() or
        any(digest((ROOT/name).read_bytes())!=value for name,value in validators.items())):
        raise ValueError("declared source changed")
    text2,defs,calls=elf_rows(artifact)
    public=tuple(sorted(n for n,r in defs.items() if r[2]))
    if (text2!=text or public!=tuple(sorted(dict(EXPORTS))) or len(defs)!=203
        or not {t for t in calls.values() if t not in defs}<=IMPORTS
        or len(text)>MAX_TEXT_BYTES or len(artifact)>MAX_ARTIFACT_BYTES
        or max(n for _,n in emitter.frames)>MAX_FRAME_BYTES):
        raise ValueError("unsupported actual Android object inventory")
    windows=inspect_word_windows(artifact,q)
    if dict(windows)!={"buffer.load.u64.le":319,"buffer.store.u64.le":250,"buffer.store.u64.be":69}:
        raise ValueError("actual original word windows differ")
    identity=digest(json.dumps({"shared":dict(before),"experiment":digest(own),"validators":validators},
                               sort_keys=True,separators=(",",":")).encode())
    return AndroidOwnerObject(TARGET,PROFILE,MIN_ANDROID_API,SOURCE_SHA,CORE_SHA,
                              artifact,text,identity,public,len(defs),len(calls),sum(windows.values()))


def main():
    import argparse
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ("source","manifest","output"):ap.add_argument("--"+k,type=Path,required=True)
    a=ap.parse_args();source=a.source.read_bytes();manifest=a.manifest.read_bytes()
    m=emit(source,manifest)
    # Re-run prior exact Linux object route independently and retain object
    # identity, not the now-changed shared source implementation digest.
    from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
    prior=emit_program_aarch64_direct(assemble_program(source),foreign_buffer_exports=EXPORTS)
    if prior.sha256!="ffdaa55d4fc724f40dc1a3e2e92b4e1f8d5bda463110fcad0ac47d1e470164ba":
        raise ValueError("prior Linux object changed")
    rejected=[]
    for label,raw,wire,opts in (
        ("linux-target",source,manifest,{"target":"aarch64-unknown-linux-gnu"}),
        ("apple-target",source,manifest,{"target":"arm64-apple-macos13"}),
        ("wrong-android-api",source,manifest,{"min_api":25}),
        ("bool-api",source,manifest,{"min_api":True}),
        ("changed-source",source+b"\n",manifest,{}),
        ("changed-original-manifest",source,manifest+b"\n",{})):
        try:emit(raw,wire,**opts)
        except ValueError:rejected.append(label)
        else:raise ValueError("unsupported selection accepted: "+label)
    out=a.output.resolve();out.mkdir(exist_ok=False)
    (out/"android-selected.o").write_bytes(m.object_bytes)
    report={"target":m.target,"profile":m.profile,"min_android_api":m.min_api,
        "source_sha256":m.source_sha256,"core_sha256":m.core_sha256,
        "object_sha256":digest(m.object_bytes),"object_bytes":len(m.object_bytes),
        "text_sha256":digest(m.text_bytes),"text_bytes":len(m.text_bytes),
        "implementation_sha256":m.implementation_sha256,"exports":m.exports,
        "function_spans":m.function_count,"call26":m.call_count,"word_windows":m.word_count,
        "original_linux_object_sha256_unchanged":prior.sha256,"refused_selection_controls":rejected,
        "device_execution_qualified":False,"production_activated":False}
    (out/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(json.dumps(report,sort_keys=True))


if __name__=="__main__":main()
