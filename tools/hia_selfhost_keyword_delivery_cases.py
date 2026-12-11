"""Component-aware ELF and syscall CLI observations for the keyword bundle."""
from __future__ import annotations
from hashlib import sha256
import json
from pathlib import Path
import struct
from tools import qualify_hia_selfhost as native
from tools.qualify_hia_selfhost_cli import execute,inspect_executable,padded_source
from tools.build_hia_selfhost_keyword_bundle import frame,pack_components,inspect_bundle
from tools.generate_hia_selfhost_keyword_modules import SOURCE_PATHS
from tools.hia_selfhost_cases import call_graph_invalid_sources,recursion_refusals

def digest(raw):
    return sha256(raw).hexdigest()

def profile_source(source,profile):
    first,rest=source.split(b"\n",1)
    fields=first.split(b" ")
    if len(fields)!=3 or fields[:2]!=[b"hia-asm.v1",b"hepta.hia.program.v8"]:
        raise ValueError("unexpected source header for explicit output profile")
    return b" ".join((*fields[:2],profile.encode("ascii")))+b"\n"+rest

def pack_delivery(directory,label,images,output_format):
    parts={k:v.read_bytes() for k,v in images.items()}
    wire=frame(parts["initializer"],parts["semantic"],output_format=output_format)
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
        **inspect_bundle(body,parts["initializer"],parts["semantic"]),
        "bundle_sha256":digest(body),
        "initializer_sha256":digest(parts["initializer"]),
        "semantic_sha256":digest(parts["semantic"]),
    }
    if any(p.read_bytes()!=parts[k] for k,p in images.items()):
        raise ValueError("delivery component changed during native packing")
    return result,{"native_packing":receipt,"inspection":inspected,"frame_sha256":digest(wire)}

def qualify_elf(directory,label,bundle,images,sources,checks):
    observations=[]
    own_object,own_build=native.compile_stage(directory,label+"-semantic-object",bundle,
        profile_source(sources["semantic"],"selfhost_elf"),output_extension=".o")
    own=native.inspect_selfhost_object(own_object.read_bytes())
    checks[label+"_elf_semantic_component_text_identity"]=own["text_sha256"]==digest(images["semantic"].read_bytes())
    observations.append({"kind":"semantic-component-not-standalone-compiler","build":own_build,"inspection":own})
    obj,build=pack_delivery(directory,label+"-bundle-object",images,"elf-object")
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
    rebuilt_bundle,receipt,inspection,wire_sha=pack_components(directory,label+"-linked-rebuild",rebuilt)
    checks[label+"_elf_linked_rebuild_repacked_bundle"]=rebuilt_bundle.read_bytes()==bundle.read_bytes()
    observations.append({"kind":"actual-linked-bundle-compiles-all-components","object_build":build,"tools":tools,
                         "linked_sha256":digest(linked.read_bytes()),"component_rebuilds":receipts,
                         "native_repacking":receipt,"inspection":inspection,"frame_sha256":wire_sha})
    sample=native.SAMPLE.read_bytes()
    sample_obj,sample_build=native.compile_stage(directory,label+"-sample-object",bundle,
        profile_source(sample,"selfhost_elf"),output_extension=".o")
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
            profile_source(source,"selfhost_elf"),capacity=size-1)
        checks[label+"_elf_short_"+subject]=bool(result.get("status")=="returned"
            and result.get("core_u32")==native.NO_SPACE and result.get("output_unchanged"))
        observations.append(result)
    for name,bad in {"bad-call":call_graph_invalid_sources(sample)["backward-signature"],
                     "recursive":recursion_refusals()["mutual-recursion"]}.items():
        result,_=native.invoke(directory,label+"-elf-reject-"+name,bundle,profile_source(bad,"selfhost_elf"))
        checks[label+"_elf_reject_"+name]=bool(result.get("status")=="returned"
            and result.get("core_u32")==native.INVALID and result.get("output_unchanged") and result.get("source_unchanged"))
        observations.append(result)
    return observations


def qualify_cli(directory,label,bundle,images,sources,modified_sources,reference,checks):
    observations=[]
    def observe(name,executable,data,status=0,expected=None,**options):
        receipt,output=execute(directory,label+"-keyword-"+name,executable,data,**options)
        ok=bool(receipt["status"]==("OWNED_PROCESS_COMPLETED" if status==0 else "QUALIFICATION_FAILED")
            and receipt["cleanup"]["complete"] and receipt["returncode"]==status
            and receipt["stderr_hex"]=="" and (expected is None or output==expected))
        checks[label+"_cli_"+name]=ok
        observations.append({"case":name,"native":receipt})
        return output
    executable,build=pack_delivery(directory,label+"-cli-E1",images,"elf-executable")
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
        following,packed=pack_delivery(directory,f"{label}-cli-E{generation}",rebuilt,"elf-executable")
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
            predecessor,packed=pack_delivery(directory,f"cli-upgrade-M{generation}",rebuilt,"elf-executable")
            observations.append(packed); upgraded.append(predecessor.read_bytes())
        checks["original_cli_modified_codegen_causality"]=bool(
            upgraded[0]!=upgraded[1] and upgraded[1]==upgraded[2] and upgraded[2]!=executable.read_bytes())
    echo=reference["echo_source"].encode()
    echo_exec_source=profile_source(echo,"selfhost_exec")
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
    large=reference["output_capacity_source"].encode()
    returned,output=native.invoke(directory,label+"-cli-output-capacity-flat",bundle,large,capacity=1<<20)
    checks[label+"_cli_output_capacity_reference"]=bool(returned.get("status")=="returned"
        and returned.get("core_u32")==native.NO_SPACE and returned.get("source_unchanged")
        and returned.get("output_unchanged") and output==b"\xa5"*(1<<20))
    observations.append({"case":"output-capacity-flat","native":returned})
    observe("output-overflow",executable,large,status=3,expected=b"")
    return observations


def qualify_delivery(directory,compilers,sources,modified_sources,reference,checks):
    result=[]
    for label,bundle,images in compilers:
        component_sources=sources if label=="original" else modified_sources
        elf=qualify_elf(directory,label,bundle,images,component_sources,checks)
        cli=qualify_cli(directory,label,bundle,images,component_sources,modified_sources,reference,checks)
        result.append({"compiler_label":label,"bundle_sha256":digest(bundle.read_bytes()),
                       "component_sha256":{k:digest(v.read_bytes()) for k,v in images.items()},
                       "elf":elf,"cli":cli})
    checks["component_aware_elf_and_cli_family_inventory"]=len(result)==2
    return result
