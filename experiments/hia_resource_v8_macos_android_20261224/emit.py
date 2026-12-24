"""Selected exact original v8 scalar resource: direct Mac and Android targets.

Fresh verified Core -> shared reviewed machine instruction selection -> native
target container. No conversion of any ELF file, no old profile cap change.
"""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

from pathlib import Path
import argparse,hashlib,json,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from experiments.hia_resource_v8_linux_arm64_20261224.source_custody import hosted_owner_guard,admit_resource_source
from hepta.hia_program import verify_program
from hepta.hia_program_aarch64_direct import _Emitter,_declared_source_identity,MAX_FRAME_BYTES,MAX_TEXT_BYTES,MAX_ARTIFACT_BYTES,emit_program_aarch64_direct
from hepta.hia_machine_aarch64_elf import write_elf_object
from hepta.hia_machine_aarch64_macho import write_macho_object
from object_rows import bind,PUBLIC,need,elf_rows
SOURCE="c66b6bb83bdfe6dea50c5e7499e0f7eb437aa56a84b80367ac0e070f6e721143"
CORE="18171a88b3f6bcb8c2855d76a17335f1e94bfdd5d83f842deb26dc3789ec9e02"
DESCRIPTOR="985e18331e9cbf836fdda4872fc88c7f1dca25077be874b1b85d51509b16e4c8"
LINUX="92ebf3276ea1035963d86893e293e2489e986c5e9821a17b857f013bc9c5f0e4"
TARGETS={"arm64-apple-macos13":13,"aarch64-linux-android":24}
sha=lambda b:hashlib.sha256(b).hexdigest()
def emit(source,descriptor,*,target,min_version):
    need(__debug__ and type(target) is str and target in TARGETS and type(min_version) is int and min_version==TARGETS[target] and type(source) is bytes and type(descriptor) is bytes and sha(source)==SOURCE and len(descriptor)==8559 and sha(descriptor)==DESCRIPTOR,"exact selected target/source/descriptor required")
    hosted_owner_guard();before=_declared_source_identity()
    own=Path(__file__).read_bytes();row_src=(HERE/"object_rows.py").read_bytes()
    owner_paths=("experiments/hia_resource_v8_linux_arm64_20261224/source_custody.py","tests/test_hia_aarch64_word_memory.py","experiments/hia_macos_ndu_word_object_20261224/macho_rows.py","hepta/hia_machine_aarch64_macho.py","hepta/hia_machine_aarch64_elf.py")
    owners={n:sha((ROOT/n).read_bytes()) for n in owner_paths}
    p=admit_resource_source(source);q=verify_program(p);d=q.as_dict();fs=d["functions"]
    need(p.sha256==CORE and p.canonical_bytes==q.canonical_bytes and p.structured_bytes is None and d["schema"]=="hepta.hia.program.v8","exact immutable primitive Core v8")
    need(len(fs)==12 and set(q.scalar_entrypoints)==set(PUBLIC) and sum(len(f["blocks"]) for f in fs)==30 and sum(len(b["ops"]) for f in fs for b in f["blocks"])==4319,"exact source inventory")
    for f in fs:
        need(not f["effects"] and all(v["type"]=="u64" for v in f["params"]) and f["returns"]==["u64"] and len(f["params"])==(0 if f["name"] in PUBLIC[:2] else 1),"exact no-effect u64 scalar declaration")
        for b in f["blocks"]:
            need(b["term"]["op"] in {"ret","branch"} and all(v["type"]=="u64" for v in b["params"]) and all(o["op"] in {"const","compare.eq","compare.lt","select","call"} for o in b["ops"]),"exact no-foreign scalar instruction/terminator scope")
    builder=_Emitter(d,q.scalar_entrypoints,())
    text,rels=builder.render_text()
    need(len(text)<=MAX_TEXT_BYTES and max(n for _,n in builder.frames)<=MAX_FRAME_BYTES and all(r["type"]==283 and r["addend"]==0 for r in rels),"existing retained limits and exact CALL26")
    if target=="arm64-apple-macos13":
        artifact=write_macho_object(text,builder.symbols,[{"offset":r["offset"],"symbol":r["symbol"],"kind":"branch26","addend":0} for r in rels],platform="macos")
    else:
        artifact=write_elf_object(text,builder.symbols,rels)
    need(len(artifact)<=MAX_ARTIFACT_BYTES and before==_declared_source_identity() and own==Path(__file__).read_bytes() and row_src==(HERE/"object_rows.py").read_bytes() and all(sha((ROOT/n).read_bytes())==v for n,v in owners.items()),"source closure stable and original cap")
    rows,report=bind(artifact,target);need(rows[0]==text,"actual target container binds exact emitted instructions")
    # Independently regenerate the earlier Linux source route AFTER fresh target
    # emission; compare normalized complete text/range/call inventory, never
    # supply Linux object bytes to target emitter.
    prior=emit_program_aarch64_direct(q);need(prior.sha256==LINUX and rows==elf_rows(prior.object_bytes),"actual same-source cross-container relation")
    hosted_owner_guard()
    need(before==_declared_source_identity() and own==Path(__file__).read_bytes() and row_src==(HERE/"object_rows.py").read_bytes() and all(sha((ROOT/n).read_bytes())==v for n,v in owners.items()),"source closure stable through cross-container readback")
    report.update({"target":target,"minimum_version":min_version,"profile":"hepta.hia.experimental."+("macos-arm64-13" if target.startswith("arm64") else "android-arm64-api24")+"-original-v8-resource-object.v1","format":"Mach-O" if target.startswith("arm64") else "ELF64","source_sha256":SOURCE,"original_descriptor_sha256":DESCRIPTOR,"core_sha256":CORE,"source_functions":12,"source_blocks":30,"source_operations":4319,"object_sha256":sha(artifact),"object_bytes":len(artifact),"text_sha256":sha(text),"original_linux_object_sha256":LINUX,"fresh_target_object_equals_linux_bytes":artifact==prior.object_bytes,"max_source_frame":max(n for _,n in builder.frames),"shared_implementation_sha256":sha(json.dumps(dict(before),sort_keys=True,separators=(",",":")).encode()),"explicit_source_closure_sha256":sha(json.dumps({"shared":dict(before),"emitter_sha256":sha(own),"independent_object_rows_sha256":sha(row_src),"owners":owners},sort_keys=True,separators=(",",":")).encode()),"explicit_owner_source_identities":owners,"elf_conversion":False,"native_device_execution":False,"production":False})
    return artifact,report
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--source",type=Path,required=True);a.add_argument("--descriptor",type=Path,required=True);a.add_argument("--output",type=Path,required=True)
    n=a.parse_args();hosted_owner_guard();s=n.source.read_bytes();d=n.descriptor.read_bytes();out=n.output.resolve();out.mkdir(exist_ok=False)
    for target,version in TARGETS.items():
        raw,report=emit(s,d,target=target,min_version=version);tag="macos" if target.startswith("arm64") else "android"
        controls=[]
        for label,ss,dd,t,v in (("changed-source",s+b"\n",d,target,version),("changed-descriptor",s,d+b"\n",target,version),("wrong-target",s,d,"aarch64-unknown-linux-gnu",version),("wrong-version",s,d,target,version+1),("bool-version",s,d,target,True)):
            try:emit(ss,dd,target=t,min_version=v)
            except ValueError:controls.append(label)
            else:raise ValueError("selection unexpectedly admitted "+label)
        report["refused_selection_controls"]=controls
        (out/(tag+"-resource.o")).write_bytes(raw);(out/(tag+"-object-report.json")).write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main()
