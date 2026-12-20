"""Prepared original native-child comparison for one-call HCSN166 sequence.

This is not a scheduler, compiler builder or whole golden/trained acceptance.
It requires the unchanged successful v11 build record and retains every
original native compile/invoke receipt. No HIA call occurs on import.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None,""}:
    sys.path.insert(0,str(ROOT))

from hepta.hia_agent_assembly import assemble_program
from tools import qualify_hia_finite_f64_divsqrt as original
from tools.qualify_hia_selfhost_owned_elf import inspect_owned_object
from tools.hia_hcsn_sequence_reference import (
    OUTPUT_FIXED,SCRATCH_FIXED,frame,sizes,reference_sequence,integration_fixture,
)
from tools.hia_hcsn_finite_nonlinear_reference import (
    SIGN,CUTOFF_BELOW,CUTOFF_ABOVE,MAX_FINITE,
)
from tests.test_hia_hcsn_law_step import word

native = original.native
SOURCE = ROOT/"examples/hia_f64/hcsn_full166_sequence_v1.hepta"
SCHEMA = "hepta.hcsn.full166-single-call-native-integration-observation.v1"
OWN_SOURCE_PATHS = (
    "examples/hia_f64/hcsn_full166_sequence_v1.hepta",
    "tools/construct_hcsn_full166_sequence.mjs",
    "tools/hia_hcsn_sequence_reference.py",
    "tools/qualify_hia_hcsn_full166_sequence.py",
    "tests/test_hia_hcsn_full166_sequence.py",
    "examples/hia_f64/hcsn_projection_boundary_readout_v1.hepta",
    "examples/hia_f64/hcsn_law_step_v1.hepta",
    "examples/hia_f64/hcsn_readout_v1.hepta",
    "examples/hia_f64/hcsn_phase_cache_boundary_v1.hepta",
    "examples/hia_f64/hcsn_finite_nonlinear_v1.hepta",
    "tools/hia_hcsn_finite_nonlinear_reference.py",
    "tools/hia_hcsn_phase_reference.py",
    "tools/hia_expm1_negative2_reference.py",
    "tests/test_hia_hcsn_projection_subset.py",
    "tests/test_hia_hcsn_law_step.py",
    "tests/test_hia_finite_f64.py",
)
PLANNED = {"compile":1,"accepted":4,"codec-refusal":10,
           "parameter-refusal":3,"gain-refusal":2,"input-refusal":2,
           "extent-refusal":6,"header-refusal":5,"arithmetic-trap":1}


def digest(raw):
    return sha256(raw).hexdigest()


def source_snapshot():
    return {path:{"bytes":len(raw),"sha256":digest(raw)}
            for path in OWN_SOURCE_PATHS
            for raw in (original.read_regular(ROOT/path),)}


def case(kind,name,payload,capacity=OUTPUT_FIXED,scratch=SCRATCH_FIXED,status=0):
    return {"kind":kind,"name":name,"payload":payload,
            "capacity":capacity,"scratch":scratch,"status":status}


def cases():
    model,rows = integration_fixture(3)
    for name,length,retain in (("one-omit",1,False),("two-omit",2,False),
                               ("three-retain",3,True)):
        raw=frame(model,rows[:length],retain)
        _,capacity,scratch=sizes(length,retain)
        yield case("accepted",name,raw,capacity,scratch)
    below=bytearray(model)
    below[198+28*8:198+29*8]=(SIGN|CUTOFF_BELOW).to_bytes(8,"little")
    yield case("accepted","gain-minsub-class",frame(bytes(below),rows[:1]))
    for index,(offset,status) in enumerate(((0,3),(11,4),(15,5),(19,6),(23,6),
                                           (27,7),(29,8),(40,9),(129,8),(137,8))):
        bad=bytearray(model);bad[offset]^=1
        yield case("codec-refusal","codec-%02d"%index,
                   frame(bytes(bad),rows[:1]),status=status)
    for index,value in enumerate((0x7ff0000000000000,0xfff0000000000000,
                                  0x7ff8000000000001)):
        bad=bytearray(model)
        offset=198+8*(0,68,165)[index]
        bad[offset:offset+8]=value.to_bytes(8,"little")
        yield case("parameter-refusal","parameter-%d"%index,
                   frame(bytes(bad),rows[:1]),status=10)
    for index,value in enumerate((word(-1000.),SIGN|CUTOFF_ABOVE)):
        bad=bytearray(model)
        bad[198+28*8:198+29*8]=value.to_bytes(8,"little")
        yield case("gain-refusal","gain-%d"%index,
                   frame(bytes(bad),rows[:1]),status=11)
    for index in (0,1):
        badrows=[list(row) for row in rows[:2]]
        badrows[index][4]=0x7ff8000000000001
        yield case("input-refusal","input-row-%d"%index,
                   frame(model,badrows),status=12)
    base=frame(model,rows[:1])
    for name,raw,out,work in (
        ("input-short",base[:-1],3456,16384),
        ("input-long",base+b"\0",3456,16384),
        ("output-short",base,3455,16384),
        ("output-long",base,3457,16384),
        ("scratch-short",base,3456,16383),
        ("scratch-long",base,3456,16385),
    ):
        yield case("extent-refusal",name,raw,out,work,1)
    for index,(offset,value) in enumerate(((0,0),(8,2),(16,0),(16,16385),(24,2))):
        raw=bytearray(base);raw[offset:offset+8]=value.to_bytes(8,"little")
        yield case("header-refusal","header-%d"%index,bytes(raw),status=2)
    bad=bytearray(model);bad[198:206]=MAX_FINITE.to_bytes(8,"little")
    badrows=[list(rows[0])];badrows[0][0]=MAX_FINITE
    yield case("arithmetic-trap","checked-finite-overflow",
               frame(bytes(bad),badrows),status="sigill")


def qualify(build_path,output):
    if platform.system()!="Linux" or platform.machine().lower() not in {"x86_64","amd64"}:
        raise ValueError("original native-child Linux x86-64 profile")
    if native.NATIVE_OBSERVER is not None:
        raise ValueError("original stdlib native observer required")
    build_path,output=Path(build_path).resolve(),Path(output).resolve()
    if output.is_relative_to(build_path.parent):
        raise ValueError("evidence must be outside the immutable compiler build")
    build_record,compiler,build_raw=original.require_build(build_path)
    protected_before=original.snapshot()
    build_before=original.build_snapshot(build_path.parent)
    compiler_before=original.read_regular(compiler)
    own_before=source_snapshot()
    source=original.read_regular(SOURCE)
    output.mkdir(mode=0o700,parents=False,exist_ok=False)
    observations,custody_errors=[],[]
    obj=image=None
    object_before=image_before=None
    owned_elf={"object":None,"inspection":None,"link":None,"linked_image":None}
    failure,stage=None,"host-admission"
    cpu_start,wall_start=time.process_time_ns(),time.monotonic_ns()
    try:
        checked=assemble_program(source)
        if (checked.as_dict().get("schema")!="hepta.hia.program.v11"
                or checked.as_dict().get("module")!="selfhost_elf"):
            raise AssertionError("explicit v11 owned ELF combined source")
        stage="one-original-native-compile"
        obj,receipt=native.compile_stage(
            output,"compile-full166-sequence",compiler,source,output_extension=".o")
        observations.append({"kind":"compile","native":receipt,
                             "core_sha256":checked.sha256})
        stage="inspect-original-owned-ELF"
        object_before=original.read_regular(obj)
        owned_elf["object"]={"path":str(obj),"bytes":len(object_before),
                             "sha256":digest(object_before)}
        owned_elf["inspection"]=inspect_owned_object(object_before)
        stage="link-original-owned-ELF"
        image=output/"full166-sequence.so"
        owned_elf["link"]=native.observe_native_tool(
            output,"link-full166-sequence","ld",
            ["-m","elf_x86_64","-shared","-z","defs","-z","noexecstack",
             "-z","relro","-z","now","--build-id=none",obj,"-lc","-o",image])
        image_before=original.read_regular(image)
        owned_elf["linked_image"]={"path":str(image),"bytes":len(image_before),
                                   "sha256":digest(image_before),
                                   "format":"linked-selfhost"}
        for item in cases():
            stage=item["name"]
            initial=b"\xa5"*item["capacity"]
            record,actual=native.invoke(
                output,item["name"],image,item["payload"],
                image_format="linked-selfhost",
                capacity=item["capacity"],workspace_size=item["scratch"],
                output_initial=initial,observe_trap_writes=item["status"]=="sigill")
            comparison=None
            if item["status"]=="sigill":
                original.require_sigill(record,actual,initial)
            else:
                original.require_returned(record,item["status"])
                if item["status"]!=0:
                    if actual!=initial or record.get("output_unchanged") is not True:
                        raise AssertionError("refusal published public output")
                else:
                    expected=reference_sequence(item["payload"])
                    if actual!=expected["output"]:
                        raise AssertionError("full output differs from declared word profile")
                    comparison={key:value for key,value in expected.items()
                                if key!="output"}
                    comparison["expected_output_sha256"]=digest(expected["output"])
                    comparison["all_output_bytes_equal"]=True
            if original.read_regular(output/(item["name"]+".input.bin"))!=item["payload"]:
                raise AssertionError("retained original native input changed")
            observations.append({
                "kind":item["kind"],"name":item["name"],"native":record,
                "comparison":comparison,
                "input_bytes":len(item["payload"]),"input_sha256":digest(item["payload"]),
                "output_bytes":len(actual),"output_sha256":digest(actual),
            })
        counts={kind:sum(row["kind"]==kind for row in observations)
                for kind in PLANNED}
        if counts!=PLANNED or len(observations)!=34:
            raise AssertionError("all34 original compile/call observations required")
        stage="complete-integration-comparisons"
    except BaseException as error:
        failure={"stage":stage,"type":type(error).__name__,"message":str(error)[:2048]}
    finally:
        for name,callback,expected in (
            ("original-v11-sources",original.snapshot,protected_before),
            ("compiler-build",lambda:original.build_snapshot(build_path.parent),build_before),
            ("compiler-record",lambda:original.read_regular(build_path),build_raw),
            ("compiler-image",lambda:original.read_regular(compiler),compiler_before),
            ("combined-and-reference-sources",source_snapshot,own_before),
        ):
            try:
                if callback()!=expected:
                    custody_errors.append({"item":name,"reason":"changed"})
            except BaseException as error:
                custody_errors.append({"item":name,"reason":type(error).__name__,
                                       "message":str(error)[:1024]})
        for name,path,expected in (
            ("owned-ELF-object",obj,object_before),
            ("linked-sequence-image",image,image_before),
        ):
            if expected is None:
                continue
            try:
                if original.read_regular(path)!=expected:
                    custody_errors.append({"item":name,"reason":"changed"})
            except BaseException as error:
                custody_errors.append({"item":name,"reason":type(error).__name__,
                                       "message":str(error)[:1024]})
        accepted=failure is None and not custody_errors
        result={
            "schema":SCHEMA,
            "status":"FULL166_SINGLE_CALL_FIXED_INTEGRATION_OBSERVED" if accepted else "FAILED",
            "source_sha256":digest(source),"source_manifest":own_before,
            "original_source_manifest":protected_before,
            "build_sha256":digest(build_raw),"compiler_sha256":digest(compiler_before),
            "build_profile":build_record.get("profile"),"observations":observations,
            "failure":failure,"custody_errors":custody_errors,"planned_counts":PLANNED,
            "compile_calls_if_complete":1,"sequence_calls_if_complete":33,
            "linker_calls_if_complete":1,
            "explicit_module_profile":"selfhost_elf",
            "compiled_output_format":"ELF64-ET_REL",
            "execution_image_format":"linked-selfhost",
            "allocator_contract":"original closed calloc/free ELF profile",
            "owned_elf":owned_elf,
            "self_cpu_ns_observed":time.process_time_ns()-cpu_start,
            "wall_ns_observed":time.monotonic_ns()-wall_start,
            "cpu_scope":"self only; child costs remain original receipts and outer owner",
            "single_native_call_per_sequence":True,
            "native_whole_sequence_on_declared_fixtures_observed":accepted,
            "host_precomputed_nonlinear_inputs":False,
            "Rust_libm_bit_equivalence":False,"original_golden_parity":False,
            "original_trained_parity":False,"paired_producer_or_NDU_acceptance":False,
            "new_owner_or_budget_reservation":False,
            "original_native_1MiB_extent_raised":False,
            "default_schema_or_owned_authority_changed":False,
        }
        with (output/"RESULT.json").open("x",encoding="utf-8") as stream:
            stream.write(json.dumps(result,sort_keys=True,indent=2)+"\n")
    if failure is not None or custody_errors:
        raise RuntimeError("full166 native integration failed; evidence retained")
    return output/"RESULT.json"


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler-build",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    print(qualify(args.compiler_build,args.output))


if __name__=="__main__":
    main()
