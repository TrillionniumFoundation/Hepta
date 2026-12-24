"""Exact selected macOS ARM64 NDU direct Mach-O from original Core.

The existing fresh primitive machine instruction lowerer emits only the original
two eight-register C foreign signatures. It never accepts or converts an ELF
object; the actual Mach-O container and Darwin linker are distinct. No generic
Mac stack arguments, arm64e, Objective-C, application or production ABI claim.
"""
from __future__ import annotations
from dataclasses import dataclass
from hashlib import sha256
import json,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
if __package__ in {None,""}:sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import verify_program
from hepta.hia_program_aarch64_direct import _Emitter,_declared_source_identity,IMPORTS,MAX_FRAME_BYTES,MAX_TEXT_BYTES,MAX_ARTIFACT_BYTES
from hepta.hia_native_aarch64_byte_abi import normalize_exports
from hepta.hia_machine_aarch64_macho import write_macho_object
from tools.qualify_hia_aarch64_ndu_word_object import SOURCE_SHA,CORE_SHA,MANIFEST_SHA,EXPORTS
from tests.test_hia_aarch64_word_memory import inspect_word_rows

TARGET="arm64-apple-macos13"
PROFILE="hepta.hia.experimental.macos-arm64-13-ndu-v9-object.v1"
PARAMS=["readbuf","mutbuf","readbuf","u64","u64"]


def need(value,msg):
    if not value:raise ValueError(msg)


def sha(b):return sha256(b).hexdigest()


if __package__ in {None,""}:
    from macho_rows import object_rows
else:
    from .macho_rows import object_rows


@dataclass(frozen=True)
class MacOwnerObject:
    source_sha256:str
    core_sha256:str
    profile:str
    target:str
    object_bytes:bytes
    text_bytes:bytes
    implementation_sha256:str
    exports:tuple
    function_count:int
    call_count:int
    word_count:int


def emit(source,manifest,*,target=TARGET):
    need(target==TARGET and type(source) is bytes and type(manifest) is bytes and
         sha(source)==SOURCE_SHA and sha(manifest)==MANIFEST_SHA,"exact selected Mac source/manifest/target")
    need(__debug__,"independent checks must be enabled")
    # Refuse selected native owners before assembly can dispatch to their admission.
    before=_declared_source_identity()
    m=json.loads(manifest);need(m["core_sha256"]==CORE_SHA and tuple(tuple(x) for x in m["public"])==EXPORTS,"exact original selected ABI")
    p=assemble_program(source);q=verify_program(p)
    need(p.sha256==CORE_SHA and p.canonical_bytes==q.canonical_bytes,"whole exact source")
    selected={f["name"]:f for f in q.as_dict()["functions"] if f["name"] in dict(EXPORTS)}
    need(set(selected)==set(dict(EXPORTS)) and all(
         [v["type"] for v in f["params"]]==PARAMS and f["returns"]==["u32"] and
         sorted(f["effects"])==["alloc","read","trap","write"] for f in selected.values()),
         "only explicit Mac eight-register C ABI")
    own=Path(__file__).read_bytes()
    validators={n:sha((ROOT/n).read_bytes()) for n in ("tests/test_hia_aarch64_word_memory.py",
        "tools/qualify_hia_aarch64_ndu_word_object.py","hepta/hia_machine_aarch64_macho.py",
        "experiments/hia_macos_ndu_word_object_20261224/macho_rows.py")}
    builder=_Emitter(q.as_dict(),frozenset(),normalize_exports(EXPORTS,q))
    text,rels=builder.render_text()
    # Translating the common machine instruction relocation record, not an ELF
    # file or already linked image. Direct Mach-O writer supplies Darwin names.
    need(all(r["type"]==283 and r["addend"]==0 for r in rels),"closed A64 call sites")
    artifact=write_macho_object(text,builder.symbols,[{"offset":r["offset"],"symbol":r["symbol"],
           "kind":"branch26","addend":0} for r in rels],platform="macos")
    fresh,defs,calls=object_rows(artifact)
    public=tuple(sorted(n for n,(_,_,g) in defs.items() if g))
    need(fresh==text and public==tuple(sorted(dict(EXPORTS))) and len(defs)==203 and
         len(calls)==1207 and {t for t in calls.values() if t not in defs}<=IMPORTS and
         len(text)<=MAX_TEXT_BYTES and len(artifact)<=MAX_ARTIFACT_BYTES and
         max(n for _,n in builder.frames)<=MAX_FRAME_BYTES,"actual Mac artifact")
    observed=inspect_word_rows(fresh,defs,calls,q)
    need(dict(observed)=={"buffer.load.u64.le":319,"buffer.store.u64.le":250,"buffer.store.u64.be":69},"exact word windows")
    need(before==_declared_source_identity() and own==Path(__file__).read_bytes() and
         all(sha((ROOT/name).read_bytes())==digest for name,digest in validators.items()),"declared source changed")
    impl=sha(json.dumps({"shared":dict(before),"experiment":sha(own),"validators":validators},sort_keys=True,separators=(",",":")).encode())
    return MacOwnerObject(SOURCE_SHA,CORE_SHA,PROFILE,TARGET,artifact,text,impl,public,len(defs),len(calls),sum(observed.values()))


def main():
    import argparse
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ("source","manifest","output"):ap.add_argument("--"+k,type=Path,required=True)
    a=ap.parse_args();source=a.source.read_bytes();manifest=a.manifest.read_bytes()
    m=emit(source,manifest)
    from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
    from experiments.hia_android_ndu_word_object_20261224.emit import emit as android
    linux=emit_program_aarch64_direct(assemble_program(source),foreign_buffer_exports=EXPORTS)
    previous_android=android(source,manifest)
    need(linux.sha256=="ffdaa55d4fc724f40dc1a3e2e92b4e1f8d5bda463110fcad0ac47d1e470164ba"
         and sha(previous_android.object_bytes)=="1e623547b6dc64ddca68bb32684e63da076887114a8b4ee99190cdc6401c33b5",
         "previous independent targets retain exact objects")
    refused=[]
    for label,raw,wire,target in (
        ("linux-target",source,manifest,"aarch64-unknown-linux-gnu"),
        ("android-target",source,manifest,"aarch64-linux-android"),
        ("different-mac-deployment",source,manifest,"arm64-apple-macos14"),
        ("arm64e",source,manifest,"arm64e-apple-macos13"),
        ("changed-source",source+b"\n",manifest,TARGET),
        ("changed-original-manifest",source,manifest+b"\n",TARGET)):
        try:emit(raw,wire,target=target)
        except ValueError:refused.append(label)
        else:raise ValueError("accepted unsupported selection "+label)
    out=a.output.resolve();out.mkdir(exist_ok=False)
    (out/"mac-selected.o").write_bytes(m.object_bytes)
    row={"target":m.target,"profile":m.profile,"source_sha256":m.source_sha256,"core_sha256":m.core_sha256,
        "object_sha256":sha(m.object_bytes),"object_bytes":len(m.object_bytes),"text_sha256":sha(m.text_bytes),
        "text_bytes":len(m.text_bytes),"implementation_sha256":m.implementation_sha256,
        "exports":m.exports,"function_spans":m.function_count,"branch26":m.call_count,"word_windows":m.word_count,
        "previous_linux_object_sha256_unchanged":linux.sha256,
        "previous_android_object_sha256_unchanged":sha(previous_android.object_bytes),
        "refused_selection_controls":refused,"device_execution_qualified":False,"production_activated":False}
    (out/"report.json").write_text(json.dumps(row,indent=2,sort_keys=True)+"\n")
    print(json.dumps(row,sort_keys=True))


if __name__=="__main__":main()
