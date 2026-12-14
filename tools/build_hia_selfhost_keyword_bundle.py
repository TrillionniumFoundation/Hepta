"""Build a separately pinned initializer/semantic HIA compiler bundle.

Requires a completed matching-source cold replay. Python handles file custody;
the prior native compiler builds every component and the HIA packer produces
the final adapter and its two fixed native call relocations.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
ROOT=Path(__file__).resolve().parents[1]
if __package__ in {None,""}:
    sys.path.insert(0,str(ROOT))
from tools.generate_hia_selfhost_keyword_modules import (
    SOURCE_PATHS,LIMIT,FRAME_MAGIC,LAYOUT_VERSION,adapter_template,
    TABLE_START,TABLE_END,TABLE_BYTES,table_bytes)
from tools.hia_selfhost_contract import CONTRACT_PATH,PROFILE,validate_contract
from tools.qualify_hia_selfhost import compile_stage
from tools.hia_selfhost_keyword_profiles import (
    V1, PROFILES, select, V1_BASELINE_PATH)
from tools.hia_selfhost_keyword_author import source_identity,retained_baseline_bytes

SCHEMA="hepta.hia.selfhost-keyword-bundle-build.v1"
COLD_CHECKS={
    "export_manifest_matches_qualification","isolated_python_without_site",
    "nested_full_qualification_pass","nested_process_exit_zero","no_ancestor_git_identity",
    "no_bytecode_cache_created","no_inherited_home_or_python_cache",
    "no_inherited_seed_or_successor_images","origin_hashes_preserved",
    "owned_process_tree_cleanup_confirmed","source_export_hashes_preserved",
}


def digest(raw):
    return sha256(raw).hexdigest()


def current_sources():
    contract=validate_contract()
    return {**contract["source_identity"]["files"],
            CONTRACT_PATH:digest((ROOT/CONTRACT_PATH).read_bytes())}


def require_cold(compiler,cold_report,*,profile=V1):
    selected=select(profile)
    before=current_sources()
    compiler_bytes=compiler.read_bytes()
    cold_bytes=cold_report.read_bytes()
    cold=json.loads(cold_bytes)
    if (type(cold) is not dict or cold.get("schema")!="hepta.hia.selfhost-cold-replay.v1"
            or cold.get("status")!="COLD_SELFHOST_REPLAY_PASS"
            or type(cold.get("returncode")) is not int or cold["returncode"]!=0
            or cold.get("profile")!=PROFILE or cold.get("source_manifest")!=before
            or cold.get("qualification_wall_limit_seconds")!=180
            or cold.get("cleanup_wall_limit_seconds")!=3
            or type(cold.get("checks")) is not dict or set(cold["checks"])!=COLD_CHECKS
            or any(v is not True for v in cold["checks"].values())
            or cold.get("generation_sha256")!=[digest(compiler_bytes)]*3
            or any(before.get(path)!=digest((ROOT/path).read_bytes()) for path in selected.source_paths.values())):
        raise ValueError("completed matching-source cold replay required for keyword bundle")
    if profile == V1:
        baseline=retained_baseline_bytes()
        if before.get(V1_BASELINE_PATH)!=digest(baseline):
            raise ValueError("retained v1 baseline source absent from matching cold source domain")
    return before,compiler_bytes,cold_bytes


def build_profile_baseline(directory,compiler,*,profile=V1):
    """Build v1's complete retained compiler; current v9 uses its matching B3."""
    select(profile)
    if profile==V1:
        return compile_stage(directory,"retained-v1-baseline",compiler,retained_baseline_bytes())
    return compiler,None


def compile_components(directory,label,compiler,sources,*,profile=V1):
    selected=select(profile)
    if set(sources)!=set(selected.source_paths):
        raise ValueError("keyword component source inventory differs from selected profile")
    images,receipts={},{}
    for component in selected.source_paths:
        image,receipt=compile_stage(directory,label+"-"+component,compiler,sources[component])
        raw=image.read_bytes()
        if not 0<len(raw)<=LIMIT:
            raise ValueError("keyword component exceeds unchanged image limit")
        images[component]=image
        receipts[component]=receipt
    return images,receipts


def frame(initializer,semantic,*,output_format="flat",profile=V1):
    selected=select(profile)
    formats={"flat":0,"elf-object":1,"elf-executable":2}
    if output_format not in formats:
        raise ValueError("unknown explicit keyword bundle delivery format")
    control=selected.version+(formats[output_format]<<32)
    if any(not 0<len(raw)<=LIMIT for raw in (initializer,semantic)):
        raise ValueError("keyword component image length is outside the fixed profile")
    raw=struct.pack("<4Q",selected.frame_magic,len(initializer),len(semantic),control)+initializer+semantic
    prefix,_=adapter_template(profile)
    if len(raw)>LIMIT or len(prefix)+len(initializer)+len(semantic)>LIMIT:
        raise ValueError("keyword bundle exceeds unchanged 1-MiB limit")
    return raw


def inspect_bundle(raw,initializer,semantic,*,profile=V1):
    selected=select(profile)
    prefix,holes=adapter_template(profile)
    expected=bytearray(prefix)
    for key,offset in holes.items():
        target=len(prefix)+(len(initializer) if key=="semantic" else 0)
        struct.pack_into("<i",expected,offset,target-offset-4)
    if raw!=bytes(expected)+initializer+semantic:
        raise ValueError("native HIA packer output differs from exact fixed composition")
    return {"format":"flat-x86-64-three-buffer","keyword_profile":profile,"adapter_bytes":len(prefix),
            "fixed_component_call_count":2,
            "initializer_offset":len(prefix),
            "semantic_offset":len(prefix)+len(initializer),
            "scratch_clear_precedes_initializer":True,
            "no_scratch_clear_between_calls":True,
            "buffer_ranges_checked_disjoint_before_writes":True,
            "component_limits_unchanged":True}


def pack_components(directory,label,images,*,profile=V1):
    selected=select(profile)
    pinned={key:path.read_bytes() for key,path in images.items()}
    wire=frame(pinned["initializer"],pinned["semantic"],profile=profile)
    image,receipt=compile_stage(directory,label+"-bundle",images["packer"],wire)
    inspection=inspect_bundle(image.read_bytes(),pinned["initializer"],pinned["semantic"],profile=profile)
    if any(path.read_bytes()!=pinned[key] for key,path in images.items()):
        raise ValueError("keyword component changed while packing")
    return image,receipt,inspection,digest(wire)


def build(output,compiler,cold_report,*,output_format="flat",profile=V1):
    selected=select(profile)
    sources,compiler_bytes,cold_bytes=require_cold(compiler,cold_report,profile=profile)
    component_sources={key:(ROOT/path).read_bytes() for key,path in selected.source_paths.items()}
    output.mkdir(mode=0o700)
    predecessor,retained_receipt=build_profile_baseline(output,compiler,profile=profile)
    predecessor_bytes=predecessor.read_bytes()
    images,receipts=compile_components(output,"B1",predecessor,component_sources,profile=profile)
    bundle,bundle_receipt,inspection,frame_sha=pack_components(output,"B1",images,profile=profile)
    delivery=None
    if output_format!="flat":
        if output_format not in ("elf-object","elf-executable"):
            raise ValueError("unknown explicit keyword delivery profile")
        wire=frame(images["initializer"].read_bytes(),images["semantic"].read_bytes(),
                   output_format=output_format,profile=profile)
        suffix=".o" if output_format=="elf-object" else ".elf"
        delivered,delivered_receipt=compile_stage(output,"hia-keyword-compile",images["packer"],wire,
                                                output_extension=suffix)
        if output_format=="elf-object":
            from tools.qualify_hia_selfhost import inspect_selfhost_object
            info=inspect_selfhost_object(delivered.read_bytes())
            text=delivered.read_bytes()[info["text_offset"]:info["text_offset"]+info["text_bytes"]]
            if text!=bundle.read_bytes():
                raise ValueError("keyword object text differs from admitted bundle")
        else:
            from tools.qualify_hia_selfhost_cli import inspect_executable
            from tools.hia_selfhost_keyword_delivery import executable_template
            info=inspect_executable(delivered.read_bytes())
            prefix,holes=executable_template()
            expected=bytearray(prefix)
            total=len(prefix)+bundle.stat().st_size
            struct.pack_into("<Q",expected,96,total)
            struct.pack_into("<Q",expected,104,total)
            struct.pack_into("<i",expected,holes["bundle"],len(prefix)-holes["bundle"]-4)
            if delivered.read_bytes()!=bytes(expected)+bundle.read_bytes():
                raise ValueError("keyword executable differs from exact pinned composition")
            delivered.chmod(0o700)
        delivery={"output_format":output_format,"path":delivered.name,
                  "sha256":digest(delivered.read_bytes()),"inspection":info,
                  "native_packing_receipt":delivered_receipt,"frame_sha256":digest(wire)}
    if (current_sources()!=sources or compiler.read_bytes()!=compiler_bytes
            or cold_report.read_bytes()!=cold_bytes
            or predecessor.read_bytes()!=predecessor_bytes
            or any((ROOT/selected.source_paths[k]).read_bytes()!=v for k,v in component_sources.items())):
        raise ValueError("keyword bundle source custody changed")
    record={
        "schema":SCHEMA,"status":"NATIVE_KEYWORD_BUNDLE_BUILT","profile":selected.build_profile,"keyword_profile":profile,"semantic_author":source_identity(profile),"predecessor_profile":PROFILE,
        "source_manifest":sources,"cold_report_sha256":digest(cold_bytes),
        "bootstrap_compiler_sha256":digest(compiler_bytes),
        "component_predecessor":{"kind":"freshly-compiled-retained-v1" if profile==V1 else "matching-current-cold-B3",
                                 "image_sha256":digest(predecessor_bytes),
                                 "native_compilation":retained_receipt,
                                 "qualification_transferred":False},
        "components":{key:{"source_path":selected.source_paths[key],"source_sha256":digest(component_sources[key]),
                           "image_path":images[key].name,"image_sha256":digest(images[key].read_bytes()),
                           "image_bytes":images[key].stat().st_size,
                           "native_compile_receipt":receipts[key]} for key in images},
        "bundle_path":bundle.name,"bundle_sha256":digest(bundle.read_bytes()),
        "bundle_bytes":bundle.stat().st_size,"bundle_inspection":inspection,"delivery":delivery,
        "native_packer_receipt":bundle_receipt,"frame_sha256":frame_sha,
        "table":{"start":selected.table_start,"end":selected.table_end,"bytes":selected.table_bytes,
                 "expected_sha256":digest(table_bytes(profile))},
        "initialization_precondition":{"table_content_authority":"exact source/image-pinned initializer on private workspace","semantic_entry_validates":"header, bounds, length and token ranges; not complete record contents","caller_supplied_tables_admitted":False,"bare_semantic_is_complete_compiler":False,"no_external_or_interstage_table_writes":True},
        "whole_product_selfhost":False,"production_activated":False,
        "successor_qualification_complete":False,
    }
    manifest=output/"build.json"
    manifest.write_text(json.dumps(record,sort_keys=True,indent=2)+"\n")
    return manifest


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("output","compiler","cold-report"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--output-format",choices=("flat","elf-object","elf-executable"),default="flat")
    p.add_argument("--profile",choices=PROFILES,default=V1)
    a=p.parse_args()
    print(build(a.output.resolve(),a.compiler.resolve(),a.cold_report.resolve(),output_format=a.output_format,profile=a.profile))


if __name__=="__main__":
    main()
