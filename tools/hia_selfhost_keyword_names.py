"""Complete component-aware names qualification for the keyword bundle.

The classic monolithic names helper remains unchanged. Its ordinary cases,
refusals, VM reference and native observation loops are retained here; compiler
name-only fixed points explicitly compile and recompose all three components.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
if __package__ in {None,""}:
    sys.path.insert(0,str(ROOT))
from tools import qualify_hia_selfhost as native
from tools.build_hia_selfhost_keyword_bundle import pack_components,inspect_bundle,current_sources
from tools.hia_selfhost_keyword_profiles import V1,select
from tools.hia_selfhost_keyword_delivery_cases import pack_delivery,profile_source
from tools.hia_selfhost_names import _verify_compilation_evidence
from tools.qualify_hia_selfhost import compile_stage,invoke,observe_native_tool,INVALID,inspect_selfhost_object
from tools.qualify_hia_selfhost_cli import execute

REQUEST_SCHEMA="hepta.hia.keyword-names-phase-request.v1"
REPORT_SCHEMA="hepta.hia.keyword-names-phase.v1"
REFERENCE_SCHEMA="hepta.hia.keyword-names-reference.v1"
ORACLE_SCHEMA="hepta.hia.keyword-names-independent-oracle.v1"


def digest(raw):
    return sha256(raw).hexdigest()


def ordinary_reference(reference):
    return {key:reference[key] for key in ("cases","refusals","equal_hash_control")}


def _construct_component_alpha(source,function_mapping,*,names):
    """Author syntax only; the caller admits canonical and final Core afresh."""
    def edit(document):
        names._rename_function_document(document,function_mapping)
        names._rename_value_document(document,None)
        names._rename_block_document(document,None)
    return names._construct_fixture(source,edit)


def prepare_reference(original_sources,modified_sources,reference,reference_path,*,profile=V1):
    """Admit every name-only component fixture before any B1 native build."""
    layout=select(profile)
    return _prepare_reference(original_sources,modified_sources,reference,
                              Path(reference_path).read_bytes(),profile=profile)


def _prepare_reference(original_sources,modified_sources,reference,reference_raw,*,profile=V1):
    from tools.hia_selfhost_keyword_fixtures import fixture_scope
    from tools import hia_selfhost_names as current_names
    with fixture_scope(profile) as scope:
        names=scope.module("tools.hia_selfhost_names") if scope is not None else current_names
        return _prepare_reference_with_names(original_sources,modified_sources,reference,
                                             reference_raw,profile=profile,names=names)


def _prepare_reference_with_names(original_sources,modified_sources,reference,reference_raw,*,profile,names):
    layout=select(profile)
    from hepta.hia_agent_assembly import assemble_program
    if json.loads(reference_raw)!=reference:
        raise ValueError("ordinary names reference differs from its pinned bytes")
    started=time.monotonic_ns()
    components={}
    for label,sources in (("original",original_sources),("modified",modified_sources)):
        rows={}
        for component in layout.source_paths:
            canonical=sources[component]
            checked=assemble_program(canonical)
            mapping={fn["name"]:"kw_"+component+"_fn_"+str(index)
                     for index,fn in enumerate(checked.as_dict()["functions"])}
            alpha=_construct_component_alpha(canonical,mapping,names=names)
            module=profile_source(canonical,"Keyword_"+label+"_"+component,keyword_profile=profile)
            fixtures={}
            for kind,raw in (("alpha",alpha),("module",module)):
                admitted=assemble_program(raw)
                fixtures[kind]={"source":raw.decode(),"source_sha256":digest(raw),
                                "core_sha256":admitted.sha256}
            rows[component]={"canonical_source_sha256":digest(canonical),
                             "canonical_core_sha256":checked.sha256,"fixtures":fixtures}
        components[label]=rows
    return {"schema":REFERENCE_SCHEMA,"keyword_profile":profile,"before_B1":True,
            "ordinary":ordinary_reference(reference),
            "ordinary_reference_sha256":digest(reference_raw),
            "components":components,"started_ns":started,"completed_ns":time.monotonic_ns(),
            "all_input_correctness_proved":False,"whole_stack_rewrite_complete":False}


def independent_ordinary_reference(*,profile=V1):
    from tools.hia_selfhost_keyword_fixtures import fixture_scope
    from tools import hia_selfhost_names as current_names
    with fixture_scope(profile) as scope:
        names=scope.module("tools.hia_selfhost_names") if scope is not None else current_names
        result=_independent_ordinary_reference(names)
        result["retained_fixture_sources"]=scope.identity() if scope is not None else None
        return result


def _independent_ordinary_reference(names):
    """Retain every ordinary names VM check; compiler references are components."""
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import HIAProgramRejected
    from hepta.hia_program_runtime import _Machine, _Owner, _View
    rows=[]
    for row in [*names.cases(),*names.value_cases(),*names.block_cases(),*names.entry_order_cases()]:
        checked=assemble_program(row["source"].encode())
        machine=_Machine(checked,1_000_000,16<<20,None,256)
        roots=[_Owner(-1,bytearray.fromhex(row["source_hex"])),
               _Owner(-2,bytearray.fromhex(row["initial_hex"])),_Owner(-3,bytearray())]
        entry=checked.as_dict()["functions"][0]
        values=machine.invoke(entry,[_View(roots[0],False),_View(roots[1],True),_View(roots[2],True)])
        result=machine.report(entry["name"],"returned",values=values)
        if (values!=[row["expected_result"]] or roots[1].data.hex()!=row["expected_hex"]
                or roots[0].data.hex()!=row["source_hex"]
                or result["resources"]["live_owners"] or result["resources"]["live_local_loans"]):
            raise AssertionError({"case":row["id"],"reference":result,"output_hex":roots[1].data.hex()})
        rows.append({**row,"core_sha256":checked.sha256,"reference":result})
    rejected=[]
    for row in [*names.refusals(),*names.value_refusals(),*names.block_refusals(),*names.entry_order_refusals()]:
        try:
            assemble_program(row["source"].encode())
        except HIAProgramRejected as error:
            if row["general_core_expected"]!="rejected":
                raise AssertionError("valid profile exclusion became a Core error: "+row["id"]) from error
            rejected.append({**row,"reference":{"status":"rejected","code":error.code}})
        else:
            if row["general_core_expected"]!="accepted":
                raise AssertionError("invalid name was accepted by Core: "+row["id"])
            rejected.append({**row,"reference":{"status":"accepted_general_core"}})
    return {"before_B0":True,"cases":rows,"refusals":rejected,
            "equal_hash_control":{"names":["aaB","aba"],"hash":names.name_hash("aaB")},
            "all_input_correctness_proved":False,"whole_stack_rewrite_complete":False}


def independent_reference(*,profile=V1):
    """One fresh oracle admits all ordinary cases and all component fixtures."""
    layout=select(profile)
    reference=independent_ordinary_reference(profile=profile)
    raw=(json.dumps(reference,sort_keys=True,indent=2)+"\n").encode()
    sources={key:(ROOT/path).read_bytes() for key,path in layout.source_paths.items()}
    modified={**sources,"semantic":native.mutate_compiler(sources["semantic"])}
    component_reference=_prepare_reference(sources,modified,reference,raw,profile=profile)
    return {"schema":ORACLE_SCHEMA,"keyword_profile":profile,"before_B1":True,
            "ordinary_reference":reference,"component_reference":component_reference}


def materialize_reference(reference,ordinary_path,component_path,*,profile=V1):
    """Bind serialized oracle data; no verification object crosses processes."""
    layout=select(profile)
    fields={"schema","before_B1","ordinary_reference","component_reference"}
    if (type(reference) is not dict
            or set(reference) not in (fields,fields|{"keyword_profile"})
            or reference.get("keyword_profile",V1)!=profile
            or reference["schema"]!=ORACLE_SCHEMA or reference["before_B1"] is not True):
        raise ValueError("unknown component names oracle payload")
    ordinary=reference["ordinary_reference"]
    component=reference["component_reference"]
    ordinary_raw=(json.dumps(ordinary,sort_keys=True,indent=2)+"\n").encode()
    if (component.get("schema")!=REFERENCE_SCHEMA or component.get("before_B1") is not True
            or component.get("keyword_profile",V1)!=profile
            or component.get("ordinary")!=ordinary_reference(ordinary)
            or component.get("ordinary_reference_sha256")!=digest(ordinary_raw)
            or set(component.get("components",{}))!={"original","modified"}):
        raise ValueError("component names oracle payload binding differs")
    for path in (ordinary_path,component_path):
        if Path(path).exists() or Path(path).is_symlink():
            raise ValueError("component names oracle requires new reference paths")
    with Path(ordinary_path).open("xb") as stream:
        stream.write(ordinary_raw)
    with Path(component_path).open("x") as stream:
        stream.write(json.dumps(component,sort_keys=True,indent=2)+"\n")
    return component


def qualify(directory,compiler,components,checks,reference,component_reference,label,*,profile=V1):
    layout=select(profile)
    directory=Path(directory)
    compilation = directory / 'compilation'
    compilation.mkdir()
    observations, images = [], {}
    for row in reference['cases']:
        program = row['program']
        if program not in images:
            source = row['source'].encode()
            flat, build = compile_stage(compilation, label + '-' + program + '-flat', compiler, source)
            observations.append(build)
            obj, build = compile_stage(compilation, label + '-' + program + '-object', compiler,
                source.replace(b'v8 selfhost\n', b'v8 selfhost_elf\n', 1), output_extension='.o')
            observations.append({**build, 'inspection': inspect_selfhost_object(obj.read_bytes())})
            linked = directory / (label + '-' + program + '.so')
            linked_run = observe_native_tool(directory, label + '-' + program + '-link', 'ld',
                ['-m', 'elf_x86_64', '-shared', '-z', 'defs', '-z', 'noexecstack',
                 '-z', 'relro', '-z', 'now', '--build-id=none', obj, '-o', linked])
            if linked_run['returncode']:
                raise AssertionError(linked_run)
            observations.append(linked_run)
            images[program] = [('flat', flat, 'flat-x86-64'), ('elf', linked, 'linked-selfhost')]
        for kind, image, image_format in images[program]:
            receipt, output = invoke(directory, label + '-' + row['id'] + '-' + kind,
                image, bytes.fromhex(row['source_hex']), image_format=image_format,
                capacity=len(bytes.fromhex(row['initial_hex'])), workspace_size=0,
                output_initial=bytes.fromhex(row['initial_hex']))
            checks[label + '-' + row['id'] + '-' + kind] = bool(receipt.get('status') == 'returned'
                and receipt.get('abi_status') == 0 and receipt.get('core_u32') == row['expected_result']
                and receipt.get('source_unchanged') and output.hex() == row['expected_hex'])
            observations.append({'compiler': label, 'case': row['id'], 'format': kind,
                'native': receipt, 'output_hex': output.hex()})
    for row in reference['refusals']:
        receipt, output = invoke(directory, label + '-' + row['id'], compiler,
            row['source'].encode(), capacity=512)
        checks[label + '-' + row['id']] = bool(receipt.get('status') == 'returned'
            and receipt.get('core_u32') == INVALID and receipt.get('source_unchanged')
            and receipt.get('output_unchanged') and output == b'\xa5' * 512)
        observations.append({'compiler': label, 'case': row['id'], 'native': receipt})

    expected={key:path.read_bytes() for key,path in components.items()}
    bundle_raw=compiler.read_bytes()
    inspect_bundle(bundle_raw,expected["initializer"],expected["semantic"],profile=profile)
    alpha_images=None
    for kind in ("alpha","module"):
        sources={key:component_reference[key]["fixtures"][kind]["source"].encode()
                 for key in layout.source_paths}
        if any(digest(raw)!=component_reference[key]["fixtures"][kind]["source_sha256"]
               for key,raw in sources.items()):
            raise ValueError("component name-only fixture bytes changed")
        previous=compiler
        for generation in (1,2):
            stem=f"{label}-{kind}-R{generation}"
            rebuilt={}
            for component,source in sources.items():
                image,build=compile_stage(compilation,stem+"-"+component,previous,source)
                checks[stem+"-"+component]=image.read_bytes()==expected[component]
                observations.append(build); rebuilt[component]=image
            following,packing,inspection,frame_sha=pack_components(compilation,stem,rebuilt,profile=profile)
            checks[stem+"-bundle"]=following.read_bytes()==bundle_raw
            observations.append(packing)
            observations.append({"kind":"actual-component-recomposition","case":stem,
                "inspection":inspection,"frame_sha256":frame_sha,
                "component_image_sha256":{key:digest(path.read_bytes()) for key,path in rebuilt.items()},
                "bundle_sha256":digest(following.read_bytes())})
            previous=following
        if kind=="alpha":
            alpha_images=rebuilt
    # The newly rebuilt alpha packer produces the initialized E1 compiler.
    # E1 actually compiles all three alpha sources before E2 recomposition.
    executable,packed=pack_delivery(compilation,label+"-alpha-E1",alpha_images,"elf-executable",profile=profile)
    observations.append(packed["native_packing"])
    observations.append({"case":label+"-alpha-E1-binding","inspection":packed["inspection"],
                         "frame_sha256":packed["frame_sha256"]})
    rebuilt={}
    for component in layout.source_paths:
        source=component_reference[component]["fixtures"]["alpha"]["source"].encode()
        receipt,output=execute(directory,label+"-alpha-E2-run-"+component,executable,source)
        checks[label+"-alpha-E2-"+component]=bool(
            receipt["status"]=="OWNED_PROCESS_COMPLETED" and receipt["returncode"]==0
            and receipt["cleanup"]["complete"] and not receipt["stderr_hex"]
            and output==expected[component])
        observations.append({"compiler":label,"case":"alpha-E2-"+component,"native":receipt,
                             "source_sha256":digest(source),"component_image_sha256":digest(output)})
        path=compilation/(label+"-alpha-E2-"+component+".image.bin")
        path.write_bytes(output); rebuilt[component]=path
    following,packed=pack_delivery(compilation,label+"-alpha-E2",rebuilt,"elf-executable",profile=profile)
    observations.append(packed["native_packing"])
    observations.append({"case":label+"-alpha-E2-binding","inspection":packed["inspection"],
                         "frame_sha256":packed["frame_sha256"]})
    checks[label+"-alpha-executable-fixed-point"]=following.read_bytes()==executable.read_bytes()
    checks[label+"-component-image-custody"]=(
        compiler.read_bytes()==bundle_raw
        and all(path.read_bytes()==expected[key] for key,path in components.items()))
    _verify_compilation_evidence(compilation,observations,
        2*len({row["program"] for row in reference["cases"]})+18)
    return observations


def qualification_phase(request_path):
    request=json.loads(Path(request_path).read_text())
    if type(request) is not dict:
        raise ValueError("unknown component names phase request")
    profile=request.get("keyword_profile",V1)
    layout=select(profile)
    fields={"schema","family","compiler_label","directory","inputs",
            "source_manifest_sha256","component_images"}
    if (set(request) not in (fields,fields|{"keyword_profile"})
            or request["schema"]!=REQUEST_SCHEMA or request["family"]!="names"
            or request["compiler_label"] not in {"original","modified"}):
        raise ValueError("unknown component names phase request")
    required={"native_observer","linked_observer","compiler","source","sample","modified_source",
              "reference","ordinary_reference"}
    if set(request["inputs"])!=required or set(request["component_images"])!=set(layout.source_paths):
        raise ValueError("component names phase input inventory differs")
    native.validate_contract()
    before=current_sources()
    if native._phase_manifest_digest(before)!=request["source_manifest_sha256"]:
        raise ValueError("component names source identity differs")
    data=native._read_phase_inputs(request["inputs"])
    component_data=native._read_phase_inputs(request["component_images"])
    reference=json.loads(data["reference"])
    ordinary=json.loads(data["ordinary_reference"])
    if (reference.get("schema")!=REFERENCE_SCHEMA or reference.get("before_B1") is not True
            or reference.get("keyword_profile",V1)!=profile
            or reference.get("ordinary_reference_sha256")!=digest(data["ordinary_reference"])
            or reference.get("ordinary")!=ordinary_reference(ordinary)
            or set(reference.get("components",{}))!={"original","modified"}):
        raise ValueError("complete original names fixture reference is required")
    label=request["compiler_label"]
    component_reference=reference["components"][label]
    if set(component_reference)!=set(layout.source_paths):
        raise ValueError("name-only component source inventory differs")
    sources={key:(ROOT/path).read_bytes() for key,path in layout.source_paths.items()}
    sources["semantic"]=data["source"] if label=="original" else data["modified_source"]
    if any(component_reference[key]["canonical_source_sha256"]!=digest(raw)
           for key,raw in sources.items()):
        raise ValueError("name-only fixtures belong to a different component source")
    native.NATIVE_OBSERVER=Path(request["inputs"]["native_observer"]["path"])
    native.NATIVE_LINKED_OBSERVER=Path(request["inputs"]["linked_observer"]["path"])
    compiler=Path(request["inputs"]["compiler"]["path"])
    components={key:Path(identity["path"]) for key,identity in request["component_images"].items()}
    checks={label+"-complete-original-names-fixture-inventory":True}
    started=time.monotonic_ns()
    observations=qualify(Path(request["directory"]),compiler,components,checks,
                         reference["ordinary"],component_reference,label,profile=profile)
    native._read_phase_inputs(request["inputs"])
    after_components=native._read_phase_inputs(request["component_images"])
    if current_sources()!=before or after_components!=component_data:
        raise ValueError("component names phase source or image custody changed")
    return {"schema":REPORT_SCHEMA,"keyword_profile":profile,"family":"names","compiler_label":label,
        "source_manifest_sha256":request["source_manifest_sha256"],
        "input_sha256":{key:value["sha256"] for key,value in request["inputs"].items()},
        "component_image_sha256":{key:value["sha256"] for key,value in request["component_images"].items()},
        "fixture_inventory":{"case_ids":[row["id"] for row in reference["ordinary"]["cases"]],
                             "refusal_ids":[row["id"] for row in reference["ordinary"]["refusals"]]},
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
