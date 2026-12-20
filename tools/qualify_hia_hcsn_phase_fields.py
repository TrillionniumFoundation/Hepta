"""Original v11 native-child comparison for the additive HCSN phase module.

No process is launched by importing this module. This is a comparison entry,
not an allocation, owner, service, producer receipt or dispatch authorization.
It does not replace the original v10/v11, State, full golden or paired gates.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import struct
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import assemble_program
from tools import qualify_hia_finite_f64_divsqrt as original
from tools.hia_hcsn_phase_reference import (
    SIGN, ZERO, kappa_word, cache_reference, boundary_reference,
    phase_frame, boundary_frame, unpacked, certify_cache, certify_boundary, sub,
)
from hepta.hia_f64_reference import add_bits

native = original.native
SOURCE = ROOT / "examples/hia_f64/hcsn_phase_cache_boundary_v1.hepta"
OWN_SOURCE_PATHS = (
    "examples/hia_f64/hcsn_phase_cache_boundary_v1.hepta",
    "examples/hia_f64/expm1_negative2_v1.hepta",
    "tools/hia_hcsn_phase_reference.py",
    "tools/hia_expm1_negative2_reference.py",
    "tools/qualify_hia_hcsn_phase_fields.py",
)
SCHEMA = "hepta.hia.hcsn-native-phase-component-observation.v1"
PLANNED = {"compile":1, "cache":1, "boundary":3, "cache-k-refusal":5,
           "state-refusal":3, "nonfinite-trap":3, "extent-refusal":8,
           "header-refusal":4}


def digest(raw):
    return sha256(raw).hexdigest()


def source_snapshot():
    return {p: {"bytes":len(raw), "sha256":digest(raw)}
            for p in OWN_SOURCE_PATHS for raw in (original.read_regular(ROOT/p),)}


def word(value):
    return int.from_bytes(struct.pack("<d", value), "little")


def state(boundaries=None, age=0):
    b = [word(-0.25)]*8 if boundaries is None else list(boundaries)
    if len(b) != 8 or type(age) is not int or not 0 <= age < 8:
        raise ValueError("fixed complete boundary/age fixture")
    out = b + [ZERO]*392
    for c in range(8):
        out[328+8*c+age] = word(1.0)
    return out


def cases():
    yield {"kind":"cache", "name":"cache", "payload":phase_frame(),
           "capacity":736, "scratch":736, "status":0}
    lo, hi = sub(word(-0.45),word(2e-14)), add_bits(word(-0.05),word(2e-14))
    states = (
        state(),
        state(map(word, (-0.45,-0.425,-0.35,-0.3,-0.25,-0.15,-0.075,-0.05)), 7),
        state((lo,hi,lo,hi,word(-0.45),word(-0.05),word(-0.25),word(-0.3)), 3),
    )
    for j, current in enumerate(states):
        yield {"kind":"boundary", "name":"boundary-"+str(j),
               "payload":boundary_frame(current), "state":current,
               "capacity":192, "scratch":192, "status":0}
    for j,k in enumerate((kappa_word()-1,kappa_word()+1,word(0.5),ZERO,SIGN)):
        yield {"kind":"cache-k-refusal", "name":"cache-k-"+str(j),
               "payload":boundary_frame(states[0],k),
               "capacity":192, "scratch":192, "status":10}
    bad_boundary, bad_mass, bad_active = [state() for _ in range(3)]
    bad_boundary[7] = word(-0.46)
    bad_mass[328+7*8] = word(0.9)
    bad_active[8+7*40+39] = word(-1e-8)
    for j,(current,status) in enumerate(((bad_boundary,3),(bad_mass,4),(bad_active,4))):
        yield {"kind":"state-refusal", "name":"state-"+str(j),
               "payload":boundary_frame(current), "capacity":192,
               "scratch":192, "status":status}
    base = boundary_frame(states[0])
    for j,offset in enumerate((32+8*(8+7*40+39),32+8*(392+7),3232)):
        raw = bytearray(base)
        raw[offset:offset+8] = (0x7ff8000000000001).to_bytes(8,"little")
        yield {"kind":"nonfinite-trap", "name":"nonfinite-"+str(j),
               "payload":bytes(raw), "capacity":192, "scratch":192, "status":"sigill"}
    for operation,raw,size in ((1,phase_frame(),736),(2,base,192)):
        variants = (("short-input",raw[:-1],size,size),
                    ("long-input",raw+b"\0",size,size),
                    ("short-output",raw,size-1,size),
                    ("short-scratch",raw,size,size-1))
        for name,payload,capacity,scratch in variants:
            yield {"kind":"extent-refusal", "name":str(operation)+"-"+name,
                   "payload":payload, "capacity":capacity, "scratch":scratch,"status":1}
    for j,(offset,value) in enumerate(((0,0),(8,3),(16,2),(24,1))):
        raw = bytearray(phase_frame())
        raw[offset:offset+8] = value.to_bytes(8,"little")
        yield {"kind":"header-refusal","name":"header-"+str(j),"payload":bytes(raw),
               "capacity":736,"scratch":736,"status":2}


def qualify(build_path, output):
    if platform.system() != "Linux" or platform.machine().lower() not in {"x86_64","amd64"}:
        raise ValueError("unchanged original native-child Linux x86-64 profile required")
    if native.NATIVE_OBSERVER is not None:
        raise ValueError("unchanged stdlib native observer required")
    build_path, output = Path(build_path).resolve(), Path(output).resolve()
    if output.is_relative_to(build_path.parent):
        raise ValueError("new evidence must be outside immutable compiler build")
    build_record, compiler, build_raw = original.require_build(build_path)
    protected_before = original.snapshot()
    build_before = original.build_snapshot(build_path.parent)
    compiler_before = original.read_regular(compiler)
    own_before = source_snapshot()
    source = original.read_regular(SOURCE)
    output.mkdir(mode=0o700, parents=False, exist_ok=False)
    observations, custody_errors = [], []
    failure, stage = None, "host-admission"
    cpu_start, wall_start = time.process_time_ns(), time.monotonic_ns()
    try:
        checked = assemble_program(source)
        if checked.as_dict().get("schema") != "hepta.hia.program.v11":
            raise AssertionError("explicit v11 source required")
        stage = "one-original-native-compile"
        image, receipt = native.compile_stage(output,"compile-phase-fields",compiler,source)
        observations.append({"kind":"compile","native":receipt,"core_sha256":checked.sha256})
        for case in cases():
            stage = case["name"]
            initial = b"\xa5"*case["capacity"]
            native_record, actual = native.invoke(
                output,case["name"],image,case["payload"],
                capacity=case["capacity"],workspace_size=case["scratch"],
                output_initial=initial,observe_trap_writes=case["status"]=="sigill")
            proof = None
            if case["status"] == "sigill":
                original.require_sigill(native_record,actual,initial)
            else:
                original.require_returned(native_record,case["status"])
                if case["status"] != 0:
                    if actual != initial or native_record.get("output_unchanged") is not True:
                        raise AssertionError("refusal published output")
                elif case["kind"] == "cache":
                    proof = certify_cache(unpacked(actual))
                else:
                    proof = certify_boundary(case["state"],unpacked(actual))
            if original.read_regular(output/(case["name"]+".input.bin")) != case["payload"]:
                raise AssertionError("original native input changed")
            observations.append({"kind":case["kind"],"name":case["name"],
                                 "native":native_record,"proof":proof,
                                 "input_sha256":digest(case["payload"]),
                                 "output_sha256":digest(actual),"output_bytes":len(actual)})
        counts = {kind:sum(row["kind"]==kind for row in observations) for kind in PLANNED}
        if counts != PLANNED or len(observations) != 28:
            raise AssertionError("all 28 predeclared original compile/invoke observations required")
        stage = "complete-comparisons"
    except BaseException as error:
        failure = {"stage":stage,"type":type(error).__name__,"message":str(error)[:2048]}
    finally:
        for name,callback,expected in (
            ("original-v11-sources",original.snapshot,protected_before),
            ("original-compiler-artifacts",lambda:original.build_snapshot(build_path.parent),build_before),
            ("compiler-record",lambda:original.read_regular(build_path),build_raw),
            ("compiler-image",lambda:original.read_regular(compiler),compiler_before),
            ("new-component-source-closure",source_snapshot,own_before),
        ):
            try:
                if callback() != expected:
                    custody_errors.append({"item":name,"reason":"changed"})
            except BaseException as error:
                custody_errors.append({"item":name,"reason":type(error).__name__,
                                       "message":str(error)[:1024]})
        result = {
            "schema":SCHEMA,
            "status":("PHASE_COMPONENT_NATIVE_WORD_AND_BOUND_OBSERVED"
                      if failure is None and not custody_errors else "FAILED"),
            "source_sha256":digest(source),"source_manifest":own_before,
            "original_source_manifest":protected_before,
            "build_sha256":digest(build_raw),"compiler_sha256":digest(compiler_before),
            "build_profile":build_record.get("profile"),"observations":observations,
            "failure":failure,"custody_errors":custody_errors,"planned_counts":PLANNED,
            "original_native_invocations_if_complete":28,
            "self_cpu_ns_observed":time.process_time_ns()-cpu_start,
            "wall_ns_observed":time.monotonic_ns()-wall_start,
            "cpu_scope":"self only; child costs remain original receipts and outer owner accounting",
            "native_libm_bit_equality":False,"full_166_word_model_native":False,
            "whole_original_golden_pass":False,"paired_producer":False,
            "hosted_gains_or_sigmoids_implemented":False,"NDU_or_quality_acceptance":False,
            "default_schema_or_owned_slot_authority_changed":False,
        }
        with (output/"RESULT.json").open("x",encoding="utf-8") as stream:
            stream.write(json.dumps(result,sort_keys=True,indent=2)+"\n")
    if failure is not None or custody_errors:
        raise RuntimeError("native phase comparison failed; original evidence retained")
    return output/"RESULT.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler-build",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args = parser.parse_args()
    print(qualify(args.compiler_build,args.output))


if __name__ == "__main__":
    main()
