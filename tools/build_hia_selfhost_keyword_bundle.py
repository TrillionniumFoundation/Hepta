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


def require_cold(compiler,cold_report):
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
            or any(before.get(path)!=digest((ROOT/path).read_bytes()) for path in SOURCE_PATHS.values())):
        raise ValueError("completed matching-source cold replay required for keyword bundle")
    return before,compiler_bytes,cold_bytes


def compile_components(directory,label,compiler,sources):
    images,receipts={},{}
    for component in SOURCE_PATHS:
        image,receipt=compile_stage(directory,label+"-"+component,compiler,sources[component])
        raw=image.read_bytes()
        if not 0<len(raw)<=LIMIT:
            raise ValueError("keyword component exceeds unchanged image limit")
        images[component]=image
        receipts[component]=receipt
    return images,receipts


def frame(initializer,semantic,*,output_format="flat"):
    formats={"flat":0,"elf-object":1,"elf-executable":2}
    if output_format not in formats:
        raise ValueError("unknown explicit keyword bundle delivery format")
    control=LAYOUT_VERSION+(formats[output_format]<<32)
    if any(not 0<len(raw)<=LIMIT for raw in (initializer,semantic)):
        raise ValueError("keyword component image length is outside the fixed profile")
    raw=struct.pack("<4Q",FRAME_MAGIC,len(initializer),len(semantic),control)+initializer+semantic
    prefix,_=adapter_template()
    if len(raw)>LIMIT or len(prefix)+len(initializer)+len(semantic)>LIMIT:
        raise ValueError("keyword bundle exceeds unchanged 1-MiB limit")
    return raw


def inspect_bundle(raw,initializer,semantic):
    prefix,holes=adapter_template()
    expected=bytearray(prefix)
    for key,offset in holes.items():
        target=len(prefix)+(len(initializer) if key=="semantic" else 0)
        struct.pack_into("<i",expected,offset,target-offset-4)
    if raw!=bytes(expected)+initializer+semantic:
        raise ValueError("native HIA packer output differs from exact fixed composition")
    return {"format":"flat-x86-64-three-buffer","adapter_bytes":len(prefix),
            "fixed_component_call_count":2,
            "initializer_offset":len(prefix),
            "semantic_offset":len(prefix)+len(initializer),
            "scratch_clear_precedes_initializer":True,
            "no_scratch_clear_between_calls":True,
            "buffer_ranges_checked_disjoint_before_writes":True,
            "component_limits_unchanged":True}


def pack_components(directory,label,images):
    pinned={key:path.read_bytes() for key,path in images.items()}
    wire=frame(pinned["initializer"],pinned["semantic"])
    image,receipt=compile_stage(directory,label+"-bundle",images["packer"],wire)
    inspection=inspect_bundle(image.read_bytes(),pinned["initializer"],pinned["semantic"])
    if any(path.read_bytes()!=pinned[key] for key,path in images.items()):
        raise ValueError("keyword component changed while packing")
    return image,receipt,inspection,digest(wire)


def inspect_delivery(output_format, delivered, bundle):
    if output_format=="elf-object":
        from tools.qualify_hia_selfhost import inspect_selfhost_object
        info=inspect_selfhost_object(delivered)
        text=delivered[info["text_offset"]:info["text_offset"]+info["text_bytes"]]
        if text!=bundle:
            raise ValueError("keyword object text differs from admitted bundle")
    elif output_format=="elf-executable":
        from tools.qualify_hia_selfhost_cli import inspect_executable
        from tools.hia_selfhost_keyword_delivery import executable_template
        info=inspect_executable(delivered)
        prefix,holes=executable_template()
        expected=bytearray(prefix)
        total=len(prefix)+len(bundle)
        struct.pack_into("<Q",expected,96,total)
        struct.pack_into("<Q",expected,104,total)
        struct.pack_into("<i",expected,holes["bundle"],len(prefix)-holes["bundle"]-4)
        if delivered!=bytes(expected)+bundle:
            raise ValueError("keyword executable differs from exact pinned composition")
    else:
        raise ValueError("unknown explicit keyword delivery profile")
    return info


def build(output,compiler,cold_report,*,output_format="flat",
          source_builder_manifest=None,source_builder_manifest_sha256=None):
    if (source_builder_manifest is None) != (source_builder_manifest_sha256 is None):
        raise ValueError('native source-builder manifest and SHA256 must be selected together')
    sources,compiler_bytes,cold_bytes=require_cold(compiler,cold_report)
    component_sources={key:(ROOT/path).read_bytes() for key,path in SOURCE_PATHS.items()}

    def record(images,receipts,bundle,bundle_receipt,inspection,frame_sha,delivery):
        return {
            "schema":SCHEMA,"status":"NATIVE_KEYWORD_BUNDLE_BUILT","profile":"selfhost-keyword-modules-v1-linux-x86_64","predecessor_profile":PROFILE,
            "source_manifest":sources,"cold_report_sha256":digest(cold_bytes),
            "bootstrap_compiler_sha256":digest(compiler_bytes),
            "components":{key:{"source_path":SOURCE_PATHS[key],"source_sha256":digest(component_sources[key]),
                               "image_path":images[key][0],"image_sha256":digest(images[key][1]),
                               "image_bytes":len(images[key][1]),
                               "native_compile_receipt":receipts[key]} for key in images},
            "bundle_path":bundle[0],"bundle_sha256":digest(bundle[1]),
            "bundle_bytes":len(bundle[1]),"bundle_inspection":inspection,"delivery":delivery,
            "native_packer_receipt":bundle_receipt,"frame_sha256":frame_sha,
            "table":{"start":TABLE_START,"end":TABLE_END,"bytes":TABLE_BYTES,
                     "expected_sha256":digest(table_bytes())},
            "initialization_precondition":{"table_content_authority":"exact source/image-pinned initializer on private workspace","semantic_entry_validates":"header, bounds, length and token ranges; not complete record contents","caller_supplied_tables_admitted":False,"bare_semantic_is_complete_compiler":False,"no_external_or_interstage_table_writes":True},
            "whole_product_selfhost":False,"production_activated":False,
            "successor_qualification_complete":False,
        }

    if source_builder_manifest is not None:
        from tools.hia_keyword_native_build import KeywordBuild
        native = KeywordBuild(output_format, source_builder_manifest, source_builder_manifest_sha256,
                              compiler_bytes, cold_bytes, sources)
        return native.build(output, compiler, cold_report, component_sources, record)
    output.mkdir(mode=0o700)
    images,receipts=compile_components(output,"B1",compiler,component_sources)
    bundle,bundle_receipt,inspection,frame_sha=pack_components(output,"B1",images)
    delivery=None
    if output_format!="flat":
        if output_format not in ("elf-object","elf-executable"):
            raise ValueError("unknown explicit keyword delivery profile")
        wire=frame(images["initializer"].read_bytes(),images["semantic"].read_bytes(),
                   output_format=output_format)
        suffix=".o" if output_format=="elf-object" else ".elf"
        delivered,delivered_receipt=compile_stage(output,"hia-keyword-compile",images["packer"],wire,
                                                output_extension=suffix)
        info=inspect_delivery(output_format,delivered.read_bytes(),bundle.read_bytes())
        if output_format=="elf-executable":
            delivered.chmod(0o700)
        delivery={"output_format":output_format,"path":delivered.name,
                  "sha256":digest(delivered.read_bytes()),"inspection":info,
                  "native_packing_receipt":delivered_receipt,"frame_sha256":digest(wire)}
    if (current_sources()!=sources or compiler.read_bytes()!=compiler_bytes
            or cold_report.read_bytes()!=cold_bytes
            or any((ROOT/SOURCE_PATHS[k]).read_bytes()!=v for k,v in component_sources.items())):
        raise ValueError("keyword bundle source custody changed")
    raw = {key:(path.name,path.read_bytes()) for key,path in images.items()}
    report = record(raw,receipts,(bundle.name,bundle.read_bytes()),bundle_receipt,inspection,frame_sha,delivery)
    manifest=output/"build.json"
    manifest.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    return manifest


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("output","compiler","cold-report"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--output-format",choices=("flat","elf-object","elf-executable"),default="flat")
    p.add_argument('--source-builder-manifest',type=Path)
    p.add_argument('--source-builder-manifest-sha256')
    a=p.parse_args()
    if (a.source_builder_manifest is None) != (a.source_builder_manifest_sha256 is None):
        p.error('native source-builder manifest and SHA256 must be selected together')
    print(build(a.output.resolve(),a.compiler.resolve(),a.cold_report.resolve(),output_format=a.output_format,
                source_builder_manifest=a.source_builder_manifest,
                source_builder_manifest_sha256=a.source_builder_manifest_sha256))


if __name__=="__main__":
    main()
