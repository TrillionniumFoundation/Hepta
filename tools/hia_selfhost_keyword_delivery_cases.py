"""Component-aware ELF and syscall CLI observations for the keyword bundle."""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
if __package__ in {None,""}:
    sys.path.insert(0,str(ROOT))
from tools import qualify_hia_selfhost as native
from tools.qualify_hia_selfhost_cli import execute,inspect_executable,padded_source
from tools.build_hia_selfhost_keyword_bundle import frame,pack_components,inspect_bundle,current_sources
from tools.hia_selfhost_keyword_profiles import V1,GENERAL,select
from tools.hia_selfhost_cases import call_graph_invalid_sources,recursion_refusals

def digest(raw):
    return sha256(raw).hexdigest()

def profile_source(source,profile,*,keyword_profile=V1):
    selected=select(keyword_profile)
    first,rest=source.split(b"\n",1)
    fields=first.split(b" ")
    if (len(fields)!=3 or fields[0]!=b"hia-asm.v1"
            or fields[1] not in {b"hepta.hia.program.v8",selected.core_schema.encode()}):
        raise ValueError("unexpected source header for explicit output profile")
    return b" ".join((*fields[:2],profile.encode("ascii")))+b"\n"+rest

def pack_delivery(directory,label,images,output_format,*,profile=V1):
    select(profile)
    parts={k:v.read_bytes() for k,v in images.items()}
    wire=frame(parts["initializer"],parts["semantic"],output_format=output_format,profile=profile)
    extension=".o" if output_format=="elf-object" else ".elf"
    result,receipt=native.compile_stage(directory,label,images["packer"],wire,output_extension=extension)
    raw=result.read_bytes()
    if output_format=="elf-object":
        inspected=native.inspect_selfhost_object(raw)
        offset,size=inspected["text_offset"],inspected["text_bytes"]
        body=raw[offset:offset+size]
    else:
        from tools.hia_selfhost_keyword_delivery import executable_template
        inspected=inspect_executable(raw)
        prefix,holes=executable_template()
        expected=bytearray(prefix)
        struct.pack_into("<Q",expected,96,len(raw))
        struct.pack_into("<Q",expected,104,len(raw))
        struct.pack_into("<i",expected,holes["bundle"],len(prefix)-holes["bundle"]-4)
        if raw[:len(prefix)]!=bytes(expected):
            raise ValueError("executable prefix differs from fixed syscall delivery")
        body=raw[len(prefix):]
        inspected["fixed_prefix_bytes"]=len(prefix)
        inspected["fixed_prefix_sha256"]=digest(bytes(expected))
        result.chmod(0o700)
    inspected["bundle_binding"]={
        **inspect_bundle(body,parts["initializer"],parts["semantic"],profile=profile),
        "bundle_sha256":digest(body),
        "initializer_sha256":digest(parts["initializer"]),
        "semantic_sha256":digest(parts["semantic"]),
    }
    if any(p.read_bytes()!=parts[k] for k,p in images.items()):
        raise ValueError("delivery component changed during native packing")
    return result,{"keyword_profile":profile,"native_packing":receipt,"inspection":inspected,"frame_sha256":digest(wire)}

def qualify_elf(directory,label,bundle,images,sources,checks,*,profile=V1):
    select(profile)
    observations=[]
    own_object,own_build=native.compile_stage(directory,label+"-semantic-object",bundle,
        profile_source(sources["semantic"],"selfhost_elf",keyword_profile=profile),output_extension=".o")
    own=native.inspect_selfhost_object(own_object.read_bytes())
    checks[label+"_elf_semantic_component_text_identity"]=own["text_sha256"]==digest(images["semantic"].read_bytes())
    observations.append({"kind":"semantic-component-not-standalone-compiler","build":own_build,"inspection":own})
    obj,build=pack_delivery(directory,label+"-bundle-object",images,"elf-object",profile=profile)
    linked=directory/(label+"-bundle.so")
    tools=[native.observe_native_tool(directory,label+"-bundle-readelf","readelf",["-W","-h","-S","-s","-r",obj]),
           native.observe_native_tool(directory,label+"-bundle-objdump","objdump",["-d","--disassemble=f0",obj]),
           native.observe_native_tool(directory,label+"-bundle-link","ld",["-m","elf_x86_64","-shared","-z","defs",
                "-z","noexecstack","-z","relro","-z","now","--build-id=none",obj,"-o",linked])]
    rebuilt={}
    receipts=[]
    for component,source in sources.items():
        path,receipt=native.compile_stage(directory,label+"-linked-rebuild-"+component,linked,source,image_format="linked-selfhost")
        rebuilt[component]=path; receipts.append(receipt)
        checks[label+"_elf_linked_rebuild_"+component]=path.read_bytes()==images[component].read_bytes()
    rebuilt_bundle,receipt,inspection,wire_sha=pack_components(directory,label+"-linked-rebuild",rebuilt,profile=profile)
    checks[label+"_elf_linked_rebuild_repacked_bundle"]=rebuilt_bundle.read_bytes()==bundle.read_bytes()
    observations.append({"kind":"actual-linked-bundle-compiles-all-components","object_build":build,"tools":tools,
                         "linked_sha256":digest(linked.read_bytes()),"component_rebuilds":receipts,
                         "native_repacking":receipt,"inspection":inspection,"frame_sha256":wire_sha})
    sample=native.SAMPLE.read_bytes()
    sample_obj,sample_build=native.compile_stage(directory,label+"-sample-object",bundle,
        profile_source(sample,"selfhost_elf",keyword_profile=profile),output_extension=".o")
    sample_info=native.inspect_selfhost_object(sample_obj.read_bytes())
    checks[label+"_elf_sample_text_matches_flat"]=sample_info["text_sha256"]==digest((directory/(label+"-bytesum.image.bin")).read_bytes())
    sample_linked=directory/(label+"-sample.so")
    tool=native.observe_native_tool(directory,label+"-sample-link","ld",["-m","elf_x86_64","-shared","-z","defs",
        "-z","noexecstack","-z","relro","-z","now","--build-id=none",sample_obj,"-o",sample_linked])
    observations.append({"sample_build":sample_build,"inspection":sample_info,"link":tool})
    for index,data in enumerate((b"",bytes(range(256))*4)):
        result,output=native.invoke(directory,label+"-linked-sample-"+str(index),sample_linked,data,
                                   image_format="linked-selfhost",capacity=1,workspace_size=1)
        checks[label+"_elf_linked_sample_"+str(index)]=bool(result.get("status")=="returned"
            and result.get("core_u32")==native.hash_reference(data) and result.get("source_unchanged")
            and output==bytes([native.hash_reference(data)&255]))
        observations.append(result)
    for subject,source,size in (("semantic",sources["semantic"],own_build["produced_bytes"]),
                               ("sample",sample,sample_build["produced_bytes"])):
        result,_=native.invoke(directory,label+"-elf-short-"+subject,bundle,
            profile_source(source,"selfhost_elf",keyword_profile=profile),capacity=size-1)
        checks[label+"_elf_short_"+subject]=bool(result.get("status")=="returned"
            and result.get("core_u32")==native.NO_SPACE and result.get("output_unchanged"))
        observations.append(result)
    rejected={"bad-call":call_graph_invalid_sources(sample)["backward-signature"]}
    if profile==V1:
        rejected["recursive"]=recursion_refusals()["mutual-recursion"]
    else:
        # Preserve the current complete ordinary ELF recursive witness:
        # actual object/link/loaded execution and explicit native budget trap.
        recursive=profile_source(recursion_refusals()["mutual-recursion"],"selfhost_elf",keyword_profile=profile)
        recursive_object,compilation=native.compile_stage(directory,label+"-elf-recursive",bundle,
            recursive,output_extension=".o")
        recursive_linked=directory/(label+"-elf-recursive.so")
        tool=native.observe_native_tool(directory,label+"-elf-recursive-link","ld",[
            "-m","elf_x86_64","-shared","-z","defs","-z","noexecstack",recursive_object,"-o",recursive_linked])
        if tool["returncode"]:
            raise AssertionError(tool)
        result,_=native.invoke(directory,label+"-elf-recursive-run",recursive_linked,b"",
            image_format="linked-selfhost",capacity=0,workspace_size=0,observe_trap_writes=True)
        checks[label+"_elf_recursive_budget_trap"]=result.get("status")=="child_failed" and result.get("returncode")==-4
        observations.extend([compilation,tool,result])
    for name,bad in rejected.items():
        result,_=native.invoke(directory,label+"-elf-reject-"+name,bundle,profile_source(bad,"selfhost_elf",keyword_profile=profile))
        checks[label+"_elf_reject_"+name]=bool(result.get("status")=="returned"
            and result.get("core_u32")==native.INVALID and result.get("output_unchanged") and result.get("source_unchanged"))
        observations.append(result)
    return observations


def qualify_cli(directory,label,bundle,images,sources,modified_sources,reference,checks,*,profile=V1):
    select(profile)
    additions={"pre_compaction_output_capacity_source","pre_compaction_output_capacity_sha256",
               "pre_compaction_output_capacity_core_sha256","pre_compaction_output_capacity_reference"}
    if ((profile==V1 and additions.intersection(reference))
            or (profile==GENERAL and not additions.issubset(reference))):
        raise ValueError("CLI reference belongs to another semantic source profile")
    observations=[]
    def observe(name,executable,data,status=0,expected=None,**options):
        receipt,output=execute(directory,label+"-keyword-"+name,executable,data,**options)
        ok=bool(receipt["status"]==("OWNED_PROCESS_COMPLETED" if status==0 else "QUALIFICATION_FAILED")
            and receipt["cleanup"]["complete"] and receipt["returncode"]==status
            and receipt["stderr_hex"]=="" and (expected is None or output==expected))
        checks[label+"_cli_"+name]=ok
        observations.append({"case":name,"native":receipt})
        return output
    executable,build=pack_delivery(directory,label+"-cli-E1",images,"elf-executable",profile=profile)
    observations.append(build)
    previous=executable
    for generation in (2,3):
        rebuilt={}
        for component,source in sources.items():
            output=observe(f"E{generation}-{component}",previous,source,
                           expected=images[component].read_bytes())
            if output!=images[component].read_bytes():
                raise ValueError("actual syscall CLI component rebuild differs")
            target=directory/f"{label}-cli-E{generation}-{component}.image.bin"
            target.write_bytes(output); rebuilt[component]=target
        following,packed=pack_delivery(directory,f"{label}-cli-E{generation}",rebuilt,"elf-executable",profile=profile)
        checks[f"{label}_cli_E{generation}_repacked_bytes"]=following.read_bytes()==executable.read_bytes()
        observations.append(packed); previous=following
    if label=="original":
        predecessor=executable
        upgraded=[]
        for generation in (1,2,3):
            rebuilt={}
            for component,source in modified_sources.items():
                expected=(directory/f"M{generation}-{component}.image.bin").read_bytes()
                output=observe(f"upgrade-M{generation}-{component}",predecessor,source,expected=expected)
                if output!=expected:
                    raise ValueError("actual syscall CLI modified component rebuild differs")
                target=directory/f"cli-upgrade-M{generation}-{component}.image.bin"
                target.write_bytes(output); rebuilt[component]=target
            predecessor,packed=pack_delivery(directory,f"cli-upgrade-M{generation}",rebuilt,"elf-executable",profile=profile)
            observations.append(packed); upgraded.append(predecessor.read_bytes())
        checks["original_cli_modified_codegen_causality"]=bool(
            upgraded[0]!=upgraded[1] and upgraded[1]==upgraded[2] and upgraded[2]!=executable.read_bytes())
    echo=reference["echo_source"].encode()
    echo_exec_source=profile_source(echo,"selfhost_exec",keyword_profile=profile)
    echo_exec,build=native.compile_stage(directory,label+"-cli-echo-build",bundle,echo_exec_source,output_extension=".elf")
    inspect_executable(echo_exec.read_bytes()); echo_exec.chmod(0o700)
    observations.append(build)
    for generation,cli in ((1,executable),(3,previous)):
        observe("echo-compile-E"+str(generation),cli,echo_exec_source,expected=echo_exec.read_bytes())
    for row in reference["echo"]:
        observe("echo-"+row["input_hex"],echo_exec,bytes.fromhex(row["input_hex"]),
                expected=bytes.fromhex(row["output_hex"]))
    for name,data in (("empty",b""),("bad-header",b"bad"),("bad-utf8",b"\xff")):
        observe(name,executable,data,status=2,expected=b"")
    observe("argument",executable,b"",status=64,expected=b"",arguments=["unexpected"])
    observe("input-overflow",executable,b" "*((1<<20)+1),status=3,expected=b"")
    limit=reference["limit_source"].encode()
    flat,build=native.compile_stage(directory,label+"-cli-limit-flat-build",bundle,limit)
    observations.append(build)
    observe("input-exact-limit",executable,padded_source(limit),expected=flat.read_bytes())
    observe("closed-stdin",executable,echo,status=4,expected=b"",mode="closed-stdin")
    observe("full-stdout",executable,echo,status=4,expected=b"",mode="full-stdout")
    observe("mmap-failure",executable,echo,status=4,expected=b"",mode="mmap-failure")
    if profile==GENERAL:
        previous_source=reference["pre_compaction_output_capacity_source"].encode()
        if digest(previous_source)!=reference["pre_compaction_output_capacity_sha256"]:
            raise ValueError("general CLI original capacity witness changed")
        retained,built=native.compile_stage(directory,label+"-cli-compacted-original",bundle,previous_source)
        result,_=native.invoke(directory,label+"-cli-compacted-original-run",retained,b"",capacity=0,workspace_size=0)
        checks[label+"_cli_compacted_original_execution"]=bool(result.get("status")=="returned"
            and result.get("core_u32")==reference["pre_compaction_output_capacity_reference"]["values"][0])
        observations.extend([built,result])
        observe("compacted-original",executable,previous_source,expected=retained.read_bytes())
    large=reference["output_capacity_source"].encode()
    returned,output=native.invoke(directory,label+"-cli-output-capacity-flat",bundle,large,capacity=1<<20)
    checks[label+"_cli_output_capacity_reference"]=bool(returned.get("status")=="returned"
        and returned.get("core_u32")==native.NO_SPACE and returned.get("source_unchanged")
        and returned.get("output_unchanged") and output==b"\xa5"*(1<<20))
    observations.append({"case":"output-capacity-flat","native":returned})
    observe("output-overflow",executable,large,status=3,expected=b"")
    return observations


def qualify_delivery(directory,compilers,sources,modified_sources,reference,checks,*,profile=V1):
    select(profile)
    result=[]
    for label,bundle,images in compilers:
        component_sources=sources if label=="original" else modified_sources
        elf=qualify_elf(directory,label,bundle,images,component_sources,checks,profile=profile)
        cli=qualify_cli(directory,label,bundle,images,component_sources,modified_sources,reference,checks,profile=profile)
        result.append({"keyword_profile":profile,"compiler_label":label,"bundle_sha256":digest(bundle.read_bytes()),
                       "component_sha256":{k:digest(v.read_bytes()) for k,v in images.items()},
                       "elf":elf,"cli":cli})
    checks["component_aware_elf_and_cli_family_inventory"]=len(result)==2
    return result


REQUEST_SCHEMA="hepta.hia.keyword-delivery-phase-request.v1"
REPORT_SCHEMA="hepta.hia.keyword-delivery-phase.v1"


def _validate_phase_pins(pins):
    if type(pins) is not dict:
        raise ValueError("delivery phase pins must be an object")
    for name,identity in pins.items():
        if (type(name) is not str or type(identity) is not dict
                or set(identity)!={"path","sha256"}
                or type(identity["path"]) is not str
                or not Path(identity["path"]).is_absolute()
                or type(identity["sha256"]) is not str
                or len(identity["sha256"])!=64
                or any(c not in "0123456789abcdef" for c in identity["sha256"])):
            raise ValueError("delivery phase input pin is not canonical")


def qualification_phase(request_path):
    """Run all existing ELF or CLI observations in one fresh oracle process."""
    request=json.loads(Path(request_path).read_text())
    if type(request) is not dict:
        raise ValueError("unknown component delivery phase request")
    profile=request.get("keyword_profile",V1)
    layout=select(profile)
    fields={"schema","family","compiler_label","directory","inputs",
            "source_manifest_sha256","component_images"}
    if (set(request) not in (fields,fields|{"keyword_profile"})
            or request["schema"]!=REQUEST_SCHEMA or request["family"] not in {"elf","cli"}
            or request["compiler_label"] not in {"original","modified"}
            or type(request["directory"]) is not str
            or not Path(request["directory"]).is_absolute()
            or not Path(request["directory"]).is_dir()):
        raise ValueError("unknown component delivery phase request")
    family,label=request["family"],request["compiler_label"]
    required={"native_observer","linked_observer","compiler","source_initializer","source_semantic",
              "source_packer","modified_semantic_source","sample","sample_image"}
    if family=="cli":
        required.update(("reference","reference_envelope"))
        if label=="original":
            required.update(f"upgrade_M{generation}_{component}"
                            for generation in (1,2,3) for component in layout.source_paths)
    _validate_phase_pins(request["inputs"])
    _validate_phase_pins(request["component_images"])
    if set(request["inputs"])!=required or set(request["component_images"])!=set(layout.source_paths):
        raise ValueError("component delivery phase input inventory differs")
    native.validate_contract()
    before=current_sources()
    if native._phase_manifest_digest(before)!=request["source_manifest_sha256"]:
        raise ValueError("component delivery source identity differs")
    data=native._read_phase_inputs(request["inputs"])
    component_data=native._read_phase_inputs(request["component_images"])
    current={key:(ROOT/path).read_bytes() for key,path in layout.source_paths.items()}
    modified=native.mutate_compiler(current["semantic"])
    selected=current["semantic"] if label=="original" else modified
    if (data["source_initializer"]!=current["initializer"]
            or data["source_packer"]!=current["packer"]
            or data["source_semantic"]!=selected
            or data["modified_semantic_source"]!=modified
            or data["sample"]!=native.SAMPLE.read_bytes()):
        raise ValueError("component delivery sources differ from the selected source generation")
    inspect_bundle(data["compiler"],component_data["initializer"],component_data["semantic"],profile=profile)
    if family=="cli":
        from tools.hia_selfhost_references import validate_envelope
        envelope=json.loads(data["reference_envelope"])
        selected_reference=validate_envelope(envelope,"cli",request["source_manifest_sha256"],profile)
        if selected_reference!=json.loads(data["reference"]):
            raise ValueError("component CLI reference profile or payload differs")
    directory=Path(request["directory"])
    (directory/(label+"-bytesum.image.bin")).write_bytes(data["sample_image"])
    if family=="cli" and label=="original":
        for generation in (1,2,3):
            for component in layout.source_paths:
                (directory/f"M{generation}-{component}.image.bin").write_bytes(
                    data[f"upgrade_M{generation}_{component}"])
    native.NATIVE_OBSERVER=Path(request["inputs"]["native_observer"]["path"])
    native.NATIVE_LINKED_OBSERVER=Path(request["inputs"]["linked_observer"]["path"])
    compiler=Path(request["inputs"]["compiler"]["path"])
    images={key:Path(identity["path"]) for key,identity in request["component_images"].items()}
    sources={key:data["source_"+key] for key in layout.source_paths}
    modified_sources={**sources,"semantic":data["modified_semantic_source"]}
    checks={}
    started=time.monotonic_ns()
    if family=="elf":
        observations=qualify_elf(directory,label,compiler,images,sources,checks,profile=profile)
    else:
        reference=json.loads(data["reference"])
        observations=qualify_cli(directory,label,compiler,images,sources,modified_sources,reference,checks,profile=profile)
    after_inputs=native._read_phase_inputs(request["inputs"])
    after_components=native._read_phase_inputs(request["component_images"])
    if current_sources()!=before or after_inputs!=data or after_components!=component_data:
        raise ValueError("component delivery phase source or image custody changed")
    if not checks or any(type(value) is not bool for value in checks.values()):
        raise ValueError("component delivery checks must be nonempty booleans")
    return {"schema":REPORT_SCHEMA,"keyword_profile":profile,"family":family,"compiler_label":label,
        "source_manifest_sha256":request["source_manifest_sha256"],
        "input_sha256":{key:value["sha256"] for key,value in request["inputs"].items()},
        "component_image_sha256":{key:value["sha256"] for key,value in request["component_images"].items()},
        "checks":checks,"observations":observations,"status":"PASS" if all(checks.values()) else "FAIL",
        "elapsed_ns":time.monotonic_ns()-started,"worker_pid":os.getpid(),
        "python":{"isolated":bool(sys.flags.isolated),"no_site":bool(sys.flags.no_site),
                  "dont_write_bytecode":bool(sys.flags.dont_write_bytecode)},
        "fresh_host_oracle_process":True,"successor_process_reuse":False}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase-request",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    result=qualification_phase(args.phase_request)
    args.output.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(json.dumps({"status":result["status"],"checks":len(result["checks"])}))
    raise SystemExit(0 if result["status"]=="PASS" else 1)


if __name__=="__main__":
    main()
