# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Observe one exact frozen Pair8 fixture in a private Linux x86-64 test process."""
import argparse
from contextlib import ExitStack
import ctypes as ct
import os
from pathlib import Path
import platform
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import check as c
import check_baseline as baseline
import check_native as native
import check_operator as operator
import check_scalar_v9 as scalar
import observe
from check import decode, fields, fingerprint, need, same, sha, wire
from hepta.hia_pair8_package import recheck_pair8_package
from hepta.hia_program import verify_program
from hepta.hia_safe_core import validate_safe_core_artifact
from hepta.hia_safe_core_leaf_elf import PAIR8_LAYOUT
from hepta.hia_safe_core_loaded import (bind_loaded_safe_core_artifact, _loaded_checker_source_identity,
                                         SafeCoreLoadedRejected)

LOADED = "a1048daadf2614726ea174f2d5348b34e95285fdf44527384331b86a62534376"
WORKLOAD = dict(schema="hepta.hia.agent.workload.v1",cases=[dict(function="calculate",arguments=[0,0])],
                repetitions=1,warmup_iterations=0)
# Layout, Core digest, ET_REL digest, ET_DYN digest, symbol offset, symbol size, RX segment size.
PINNED = {
    "baseline": (None, baseline.BASE, baseline.OBJECT, baseline.IMAGE, 4304, 91, 299),
    "specialist": (PAIR8_LAYOUT, native.CANDIDATE, c.HASHES["object"], c.HASHES["image"], 4096, 8, 8),
}
SCOPE = dict(observed_in_isolated_test_process=True,service_evaluation_performed=False,slot_adopted=False,
             checked_release_available=False,release_qualified=False,worker_execution_observed=False,
             worker_loaded_bytes_obligation_closed=False,execution_authority=False,deployment_authority=False,
             continuous_integrity_proved=False,future_calls_proved=False,performance_qualified=False)


def options(argv):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--observe-frozen-test-builds", action="store_true", required=True,
                        help="Only the pinned ordinary baseline and eight-byte specialist from the frozen SSH fixture")
    parser.add_argument("--directory", required=True, type=Path)
    parser.add_argument("--report-sha256", required=True)
    parser.add_argument("--runtime-sha256", required=True)
    return parser.parse_args(argv)


def custody(args):
    need(args.runtime_sha256 == c.BINARY_SHA)
    summary = operator.summarize(args.directory,args.report_sha256,args.runtime_sha256,frozen=True)
    fields(summary,status="PASS",schema="hepta.hia.pair8-frozen-baseline-offline-receipt.v1",
           sources=baseline.SOURCES,installation=baseline.PINS,runtime_binary_sha256=c.BINARY_SHA)
    fields(summary["transport"],original_jobs=52,matching_terminals=52,matching_replayed_responses=52)
    fields(summary["operator"]["transport"],original_jobs=8,matching_terminals=8,matching_replayed_responses=6)
    fields(summary["frozen_baseline"],bound=True,evaluation_performed=False,execution_authority=False,
           remaining=["adoption","future_calls","loaded_bytes"])
    need(summary["evidence"]["report.json"]["sha256"] == args.report_sha256)
    return summary


def fresh(e, role, program, obj, image, expected):
    layout, core, object_pin, image_pin, *_ = PINNED[role]
    need((sha(program),sha(obj),sha(image)) == (core,object_pin,image_pin))
    checked = verify_program(program)
    need(checked.canonical_bytes == program and checked.sha256 == core)
    prefix = "local" if layout else "frozen-baseline"
    hashes = [q[2] for q in c.QUERIES] if layout else baseline.QUERIES
    prior = e.json("local/recheck.json")["machine_validation"] if layout else e.json(prefix+"/independent-v3.json")
    with TemporaryDirectory(prefix="pair8-frozen-proof-") as tmp:
        queries = Path(tmp)/"queries"
        proof = validate_safe_core_artifact(checked,obj,image,profile_version=3,artifact_layout=layout,
                                            query_directory=queries)
        fields(proof,ok=True,complete=True,status="smt_validated",validation_mode="independent_supplied_bytes")
        fields(proof["checker"],producer_reemission_used=False)
        fields(proof["subject"],entry_symbol="calculate",core_sha256=core,input_sha256=core,
               final_image_sha256=image_pin,object_sha256=object_pin,foreign_buffer_exports=[])
        same(scalar.identity(proof),scalar.identity(prior))
        same(hashes,expected)
        for i,(row,pin,(name,answer,_)) in enumerate(zip(proof["obligations"],hashes,c.QUERIES,strict=True)):
            file = f"{i:02}-{name}.smt2"
            fields(row,query_file=file,name=name,query_sha256=pin,expected=answer,result=answer,reason_unknown=None)
            raw = (queries/file).read_bytes()
            need(sha(raw) == pin and raw == e.read(prefix+"/queries/"+file))
    return (obj,image,proof["image_binding"])


def prepare(e, report):
    """Check originals and regenerate both proofs before any dlopen. No compiler is run."""
    need(fingerprint(_loaded_checker_source_identity()) == LOADED)
    review = report["worker_package"]["expected_review"]
    gate = report["static_publication"]["worker_release_evidence"]
    fields(gate,installation=baseline.PINS,package_sha256=operator.PACKAGE,checked_release_available=False,
           execution_authority=False)
    payload = e.read("static-publication/checked.json",65536)
    need(sha(payload) == operator.PACKAGE and payload == e.read("local/supplied.json",65536))
    same(recheck_pair8_package(payload,expected_sha256=operator.PACKAGE),review)
    entries = {k:e.read("local/"+v,65536) for k,v in c.FILES.items()}
    same({k:sha(data) for k,data in entries.items()},c.HASHES)
    same({k:data.hex() for k,data in entries.items()},decode(payload)["subjects"])
    need(all(e.read("frozen-baseline/"+k+".hepta") == entries[k] for k in ("base","candidate")))
    proof = report["frozen_baseline"]["proof"]
    binding = proof["frozen_baseline"]
    prior = report["native_refinement"]["proof"]
    fields(prior,schema="hepta.hia.pair8-native-refinement.v1",subject_sha256=c.HASHES,
           evaluation_baseline_bound=False,execution_authority=False,release_qualified=False,
           loaded_bytes_bound=False,native_execution_observed=False,checked_release_available=False,
           slot_adopted=False,deployment_authority=False)
    same(proof,dict(prior,schema="hepta.hia.pair8-native-refinement.v2",frozen_baseline=binding,
         evaluation_baseline_bound=True,evaluation_performed=False,outstanding=["adoption","future_calls","loaded_bytes"]))
    fields(binding,eligibility_only=True,execution_authority=False,matched_frozen_inputs=True,matched_public_abi=True,
           workload_sha256=fingerprint(WORKLOAD),baseline_core_sha256=baseline.BASE,
           specialist_candidate_core_sha256=native.CANDIDATE,specialist_image_sha256=c.HASHES["image"],
           baseline_object_sha256=baseline.OBJECT,baseline_image_sha256=baseline.IMAGE,
           specialist_build_receipt_sha256=prior["build_receipt_sha256"],
           specialist_refinement_receipt_sha256=prior["refinement_receipt_sha256"])
    raw = e.read("frozen-baseline/rechecked.json",32768)
    need(sha(raw) == report["frozen_baseline"]["cli_report_sha256"]["rechecked"]
         and raw == e.read("frozen-baseline/bound.json",32768))
    same(decode(raw),dict(review,worker_release_evidence=gate,native_build_refinement=proof))
    images = dict(baseline=fresh(e,"baseline",entries["base"],e.read("frozen-baseline/worker.o"),
                                 e.read("frozen-baseline/worker.so"),binding["baseline_machine_query_sha256"]),
                  specialist=fresh(e,"specialist",entries["candidate"],entries["object"],entries["image"],
                                   prior["machine_query_sha256"]))
    return images,dict(static_recheck_sha256=sha(raw),package_sha256=operator.PACKAGE,
        worker_review_sha256=gate["review_sha256"],frozen_context_sha256=binding["ordinary_context_sha256"],
        ordinary_equivalence_receipt_sha256=binding["ordinary_core_proof"]["receipt_sha256"],
        workload_sha256=binding["workload_sha256"],baseline_build_receipt_sha256=binding["baseline_build_receipt_sha256"],
        baseline_refinement_receipt_sha256=binding["baseline_refinement_receipt_sha256"],
        specialist_build_receipt_sha256=prior["build_receipt_sha256"],
        specialist_refinement_receipt_sha256=prior["refinement_receipt_sha256"])


def inspect_mapping(role, material, handle, function, *, memory_fd=None):
    obj,image,binding = material
    layout, _, object_pin, image_pin, offset, size, rx_bytes = PINNED[role]
    need(sha(image) == image_pin and sha(obj) == object_pin and handle[2] == image)
    loaded = bind_loaded_safe_core_artifact(obj,image,"calculate",handle[1],function,artifact_layout=layout,
                                            memory_fd=memory_fd)
    fields(loaded,image_binding=binding,exact_sealed_file_bytes_observed=True,exact_live_executable_bytes_observed=True,
           executable_ranges=[dict(start_offset=0,bytes=rx_bytes,file_offset=4096,permissions="r-xp")],
           loaded_executable_sha256=sha(image[4096:4096+rx_bytes]),loaded_executable_bytes=rx_bytes,
           entry_file_offset=offset,serialized_evidence_is_authority=False)
    same(observe.mapped(function,"calculate",handle),
         dict(entry=offset,symbol_bytes=size,text_sha256=binding["linked_text_sha256"]))
    # The direct baseline includes a PLT. The eight-byte leaf has no PLT.
    # Check the entire mapped RX page in addition to the exact ELF segment.
    identity = loaded["loaded_mapping"]
    start = ct.cast(function,ct.c_void_p).value-(offset-4096)
    with open("/proc/self/maps","rb") as stream:
        rows = stream.read(16*1024*1024+1)
    need(len(rows) <= 16*1024*1024)
    spans = []
    for line in rows.splitlines():
        extent,mode,pos,device,inode = line.split()[:5]
        if (int(inode) == identity["inode"] and b"x" in mode and
            tuple(int(v,16) for v in device.split(b":")) == (identity["device_major"],identity["device_minor"])):
            spans.append((tuple(int(v,16) for v in extent.split(b"-")),mode,int(pos,16)))
    need(spans == [((start,start+4096),b"r-xp",4096)])
    if memory_fd is None:
        with open("/proc/self/mem","rb",buffering=0) as stream:
            page = os.pread(stream.fileno(),4096,start)
    else:
        # The loaded checker above requires this to be the child's own read-only
        # procfs descriptor. A nondumpable runner cannot open a second one.
        page = os.pread(memory_fd,4096,start)
    need(len(page) == 4096 and page == image[4096:8192])
    if layout:
        shape = observe.verify_span(handle,function,image[4096:4104])
        need(shape[0] == start and shape[-1] == sha(page))
    # Only the private comparison retains addresses and file identities.
    public = dict(core_sha256=PINNED[role][1],object_sha256=object_pin,image_sha256=image_pin,
                  linked_text_sha256=binding["linked_text_sha256"],entry_file_offset=offset,symbol_bytes=size,
                  executable_bytes=rx_bytes,executable_sha256=loaded["loaded_executable_sha256"],
                  rx_page_sha256=sha(page),permissions="r-xp")
    return start,identity,public


def exercise(images, *, memory_fd=None):
    need(tuple(images) == tuple(PINNED))
    for role,(obj,image,_) in images.items():
        need((sha(obj),sha(image)) == PINNED[role][2:4])
    with ExitStack() as stack:
        handles,functions,before = {},{},{}
        for role,(obj,image,_) in images.items():
            handle = handles[role] = observe.sealed(image,stack)
            fn = functions[role] = handle[0].calculate
            fn.argtypes,fn.restype = [ct.c_uint32,ct.c_uint32],ct.c_uint32
            before[role] = inspect_mapping(role,images[role],handle,fn,memory_fd=memory_fd)
            # Even a second sealed instance containing exactly the right bytes
            # must fail when paired with the original function pointer.
            duplicate = observe.sealed(image,stack)
            need(os.fstat(duplicate[1]).st_ino != os.fstat(handle[1]).st_ino)
            try:
                bind_loaded_safe_core_artifact(obj,image,"calculate",duplicate[1],fn,artifact_layout=PINNED[role][0],
                                               memory_fd=memory_fd)
            except SafeCoreLoadedRejected:
                pass
            else:
                raise ValueError("crossed handles accepted")
        need(before["baseline"][0] != before["specialist"][0])
        stream = bytearray()
        # Run the one frozen workload case separately from any broader testing.
        for role,fn in functions.items():
            need(fn(*WORKLOAD["cases"][0]["arguments"]) == 0)
        for x,y in observe.inputs():
            expected = x if y > x else y
            need(expected == observe.relation("0200",x,y) == functions["baseline"](x,y)
                 == functions["specialist"](x,y))
            stream.extend(struct.pack("<I",expected))
        need(len(stream) == 66660*4)
        for role in reversed(handles):
            need(before[role] == inspect_mapping(role,images[role],handles[role],functions[role],memory_fd=memory_fd))
        need(fingerprint(_loaded_checker_source_identity()) == LOADED)
    return dict(images={role:value[2] for role,value in before.items()},frozen_cases_per_image=1,
                frozen_result_u32=0,additional_cases_per_image=len(stream)//4,additional_output_sha256=sha(stream),
                calls=2*(1+len(stream)//4),same_bytes_crossed_handles_rejected=2,rx_pages_checked_before_and_after=2,
                rx_page_bytes=4096,loaded_checker_sources_sha256=LOADED)


def run(args):
    need(sys.flags.isolated and sys.dont_write_bytecode and platform.system() == "Linux"
         and platform.machine() == "x86_64" and os.sysconf("SC_PAGE_SIZE") == 4096)
    before = custody(args)
    with c.Evidence(args.directory) as e:
        raw = e.read("report.json",32 << 20)
        need(sha(raw) == args.report_sha256)
        images,pins = prepare(e,decode(raw))
        del raw
    need(pins["static_recheck_sha256"] == before["frozen_baseline"]["static_recheck_sha256"])
    observation = exercise(images)
    same(custody(args),before)
    return dict(schema="hia.experiment.pair8-frozen-mapped.v1",status="PASS",report_sha256=args.report_sha256,
                sources=baseline.SOURCES,worker_installation=baseline.PINS,runtime_binary_sha256=c.BINARY_SHA,
                verified_inventory_sha256=before["verified_inventory_sha256"],static=pins,
                prior_outstanding=before["frozen_baseline"]["remaining"],scope=SCOPE,**observation)


def child(argv):
    import resource
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    resource.setrlimit(resource.RLIMIT_CPU,(75,80))
    print(wire(run(options(argv))).decode())


def main(argv):
    args = options(argv)
    try:
        need(sys.flags.isolated and sys.dont_write_bytecode and args.directory.is_absolute())
        code = 'import runpy,sys; runpy.run_path(sys.argv[1])["child"](sys.argv[2:])'
        with TemporaryDirectory(prefix="pair8-frozen-observe-") as work:
            proc = subprocess.run([sys.executable,"-IB","-c",code,str(HERE/"observe_frozen.py"),*argv],
                cwd=work,env=dict(PATH="",HOME=work,TMPDIR=work,LC_ALL="C.UTF-8"),stdin=subprocess.DEVNULL,
                capture_output=True,close_fds=True,timeout=100)
        need(proc.returncode == 0 and not proc.stderr and len(proc.stdout) <= 8192)
        result = decode(proc.stdout)
        fields(result,status="PASS",scope=SCOPE,report_sha256=args.report_sha256,
               runtime_binary_sha256=c.BINARY_SHA,sources=baseline.SOURCES)
        print(wire(result).decode())
        return 0
    except Exception:
        print('{"status":"HOLD"}')
        return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
