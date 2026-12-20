"""Prepared original v11 native-child comparison for finite nonlinear v1.

Importing this file launches nothing. This entry retains the original compiler
build admission, protected source custody, native child ABI and SIGILL checks.
It is not a scheduler, owner, authorization, whole-model gate or libm oracle.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
if __package__ in {None,""}:
    sys.path.insert(0,str(ROOT))

from hepta.hia_agent_assembly import assemble_program
from tools import qualify_hia_finite_f64_divsqrt as original
from tools.hia_hcsn_finite_nonlinear_reference import (
    SIGN, ONE, TWO, TINY, FORTY, CUTOFF_BELOW, CUTOFF_ABOVE, MAX_FINITE,
    frame, log_refusals, check_observed, verify_literal_certificate,
)

native=original.native
SOURCE=ROOT/"examples/hia_f64/hcsn_finite_nonlinear_v1.hepta"
CERTIFICATE=ROOT/"docs/hcsn_finite_nonlinear_v1_literals.json"
OWN_SOURCE_PATHS=(
    "examples/hia_f64/hcsn_finite_nonlinear_v1.hepta",
    "tools/construct_hcsn_finite_nonlinear.mjs",
    "tools/hia_hcsn_finite_nonlinear_reference.py",
    "tools/qualify_hia_hcsn_finite_nonlinear.py",
    "docs/hcsn_finite_nonlinear_v1_literals.json",
    "examples/hia_f64/expm1_negative2_v1.hepta",
    "tools/hia_expm1_negative2_reference.py",
)
SCHEMA="hepta.hia.finite-nonlinear-native-component-observation.v1"
PLANNED={"compile":1,"accepted":30,"log-domain-refusal":5,
         "nonfinite-trap":8,"extent-refusal":6,"header-refusal":5}


def digest(raw):
    return sha256(raw).hexdigest()


def source_snapshot():
    return {p:{"bytes":len(raw),"sha256":digest(raw)}
            for p in OWN_SOURCE_PATHS for raw in (original.read_regular(ROOT/p),)}


def cases():
    accepted={
        1:(0,SIGN,1,SIGN|MAX_FINITE,TWO-1,TWO+1,CUTOFF_BELOW,CUTOFF_ABOVE),
        2:(SIGN,1,TINY,TINY+1,ONE-1,ONE),
        3:(0,SIGN,SIGN|CUTOFF_BELOW,SIGN|CUTOFF_ABOVE,FORTY-1,FORTY,MAX_FINITE,SIGN|MAX_FINITE),
        4:(0,SIGN,SIGN|CUTOFF_BELOW,SIGN|CUTOFF_ABOVE,SIGN|FORTY,FORTY-1,FORTY,MAX_FINITE),
    }
    for operation,words in accepted.items():
        for index,word in enumerate(words):
            yield {"kind":"accepted","name":"accepted-%d-%d"%(operation,index),
                   "operation":operation,"word":word,"payload":frame(operation,word),
                   "capacity":8,"scratch":8,"status":0}
    for index,word in enumerate(log_refusals()):
        yield {"kind":"log-domain-refusal","name":"log-domain-%d"%index,
               "payload":frame(2,word),"capacity":8,"scratch":8,"status":3}
    for operation in (1,2,3,4):
        for index,word in enumerate((0x7ff0000000000000,0xfff8000000000001)):
            yield {"kind":"nonfinite-trap","name":"nonfinite-%d-%d"%(operation,index),
                   "payload":frame(operation,word),"capacity":8,"scratch":8,"status":"sigill"}
    base=frame(1,0)
    variants=(("input-short",base[:-1],8,8),("input-long",base+b"\0",8,8),
              ("output-short",base,7,8),("output-long",base,9,8),
              ("scratch-short",base,8,7),("scratch-long",base,8,9))
    for name,raw,capacity,scratch in variants:
        yield {"kind":"extent-refusal","name":name,"payload":raw,
               "capacity":capacity,"scratch":scratch,"status":1}
    for index,(offset,value) in enumerate(((0,0),(8,0),(8,5),(16,2),(24,1))):
        raw=bytearray(base)
        raw[offset:offset+8]=value.to_bytes(8,"little")
        yield {"kind":"header-refusal","name":"header-%d"%index,"payload":bytes(raw),
               "capacity":8,"scratch":8,"status":2}


def qualify(build_path,output):
    if platform.system()!="Linux" or platform.machine().lower() not in {"x86_64","amd64"}:
        raise ValueError("unchanged original native-child Linux x86-64 profile required")
    if native.NATIVE_OBSERVER is not None:
        raise ValueError("unchanged stdlib native observer required")
    build_path,output=Path(build_path).resolve(),Path(output).resolve()
    if output.is_relative_to(build_path.parent):
        raise ValueError("new evidence must be outside immutable compiler build")
    build_record,compiler,build_raw=original.require_build(build_path)
    protected_before=original.snapshot()
    build_before=original.build_snapshot(build_path.parent)
    compiler_before=original.read_regular(compiler)
    own_before=source_snapshot()
    source=original.read_regular(SOURCE)
    output.mkdir(mode=0o700,parents=False,exist_ok=False)
    observations,custody_errors=[],[]
    failure,stage=None,"host-admission"
    cpu_start,wall_start=time.process_time_ns(),time.monotonic_ns()
    try:
        constants=verify_literal_certificate(json.loads(original.read_regular(CERTIFICATE)))
        checked=assemble_program(source)
        if checked.as_dict().get("schema")!="hepta.hia.program.v11":
            raise AssertionError("explicit v11 source required")
        stage="one-original-native-compile"
        image,receipt=native.compile_stage(output,"compile-finite-nonlinear",compiler,source)
        observations.append({"kind":"compile","native":receipt,"core_sha256":checked.sha256,
                             "literal_certificate":constants})
        for case in cases():
            stage=case["name"]
            initial=b"\xa5"*case["capacity"]
            record,actual=native.invoke(output,case["name"],image,case["payload"],
                capacity=case["capacity"],workspace_size=case["scratch"],
                output_initial=initial,observe_trap_writes=case["status"]=="sigill")
            proof=None
            if case["status"]=="sigill":
                original.require_sigill(record,actual,initial)
            else:
                original.require_returned(record,case["status"])
                if case["status"]!=0:
                    if actual!=initial or record.get("output_unchanged") is not True:
                        raise AssertionError("refusal published output")
                else:
                    if len(actual)!=8:
                        raise AssertionError("complete scalar output")
                    proof=check_observed(case["operation"],case["word"],int.from_bytes(actual,"little"))
            if original.read_regular(output/(case["name"]+".input.bin"))!=case["payload"]:
                raise AssertionError("retained original native input changed")
            observations.append({"kind":case["kind"],"name":case["name"],"native":record,
                                 "proof":proof,"input_sha256":digest(case["payload"]),
                                 "output_sha256":digest(actual),"output_bytes":len(actual)})
        counts={kind:sum(row["kind"]==kind for row in observations) for kind in PLANNED}
        if counts!=PLANNED or len(observations)!=55:
            raise AssertionError("all55 fixed compile/call observations required")
        stage="complete-comparisons"
    except BaseException as error:
        failure={"stage":stage,"type":type(error).__name__,"message":str(error)[:2048]}
    finally:
        for name,callback,expected in (
            ("original-v11-sources",original.snapshot,protected_before),
            ("original-compiler-artifacts",lambda:original.build_snapshot(build_path.parent),build_before),
            ("compiler-record",lambda:original.read_regular(build_path),build_raw),
            ("compiler-image",lambda:original.read_regular(compiler),compiler_before),
            ("new-component-source-closure",source_snapshot,own_before),
        ):
            try:
                if callback()!=expected:
                    custody_errors.append({"item":name,"reason":"changed"})
            except BaseException as error:
                custody_errors.append({"item":name,"reason":type(error).__name__,"message":str(error)[:1024]})
        result={
            "schema":SCHEMA,
            "status":("FINITE_NONLINEAR_COMPONENT_NATIVE_WORD_AND_BOUND_OBSERVED"
                      if failure is None and not custody_errors else "FAILED"),
            "source_sha256":digest(source),"source_manifest":own_before,
            "original_source_manifest":protected_before,
            "build_sha256":digest(build_raw),"compiler_sha256":digest(compiler_before),
            "build_profile":build_record.get("profile"),"observations":observations,
            "failure":failure,"custody_errors":custody_errors,"planned_counts":PLANNED,
            "compile_calls_if_complete":1,"scalar_native_calls_if_complete":54,
            "self_cpu_ns_observed":time.process_time_ns()-cpu_start,
            "wall_ns_observed":time.monotonic_ns()-wall_start,
            "cpu_scope":"self only; actual child costs remain original receipts and outer owner",
            "new_owner_or_resource_reservation":False,
            "Rust_libm_bit_equivalence":False,"full166_model_native":False,
            "original_whole_model_golden_pass":False,"paired_producer":False,
            "NonpositiveGain_guard_weakened":False,"original_model_gain_decisions_observed":False,"default_schema_or_authority_changed":False,
            "retained_input_file_custody_not_new_shared_memory_proof":True,
        }
        with (output/"RESULT.json").open("x",encoding="utf-8") as stream:
            stream.write(json.dumps(result,sort_keys=True,indent=2)+"\n")
    if failure is not None or custody_errors:
        raise RuntimeError("finite nonlinear comparison failed; original evidence retained")
    return output/"RESULT.json"


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler-build",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    print(qualify(args.compiler_build,args.output))


if __name__=="__main__":
    main()
