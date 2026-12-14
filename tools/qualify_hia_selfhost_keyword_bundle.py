"""Source-bound qualification of the explicit keyword-module compiler candidate.

This separate profile retains the original cold compiler and the original
per-image limits. Every successor component and bundle is produced by native
HIA images; the host orchestrates bounded observations and file custody.
"""
from __future__ import annotations
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
from threading import Lock
import time

ROOT=Path(__file__).resolve().parents[1]
if __package__ in {None,""}:
    sys.path.insert(0,str(ROOT))

from tools import qualify_hia_selfhost as legacy
from tools.build_hia_selfhost_keyword_bundle import (
    require_cold,current_sources,build_profile_baseline,compile_components,pack_components,digest)
from tools.generate_hia_selfhost_keyword_modules import generate,adapter_template
from tools.hia_selfhost_keyword_profiles import V1,PROFILES,select,V1_BASELINE_PATH
from tools.hia_selfhost_keyword_author import source_identity,retained_baseline_bytes
from tools.hia_selfhost_keyword_cases import qualify_initialization
from tools.hia_selfhost_process_owner import run_owned
from tools.hia_selfhost_references import build_references
from tools.hia_selfhost_native_observer import independent_reference as observer_reference,build as build_observer
from tools.hia_selfhost_linked_observer import independent_reference as linked_observer_reference,build as build_linked_observer

PROFILE="selfhost-keyword-modules-v1-linux-x86_64"
FAMILIES=legacy.QUALIFICATION_FAMILIES


def pin(path):
    return {"path":str(Path(path).resolve()),"sha256":digest(Path(path).read_bytes())}


def validate_pin(identity):
    raw=Path(identity["path"]).read_bytes()
    if digest(raw)!=identity["sha256"]:
        raise ValueError("pinned input changed: "+identity["path"])
    return raw


def generation(directory,label,predecessor,sources,*,profile=V1):
    selected=select(profile)
    images,compilations=compile_components(directory,label,predecessor,sources,profile=profile)
    bundle,packing,inspection,frame_sha=pack_components(directory,label,images,profile=profile)
    record={"label":label,"keyword_profile":profile,"predecessor":pin(predecessor),
            "components":{key:{**pin(path),"source_path":str(directory/(label+"-"+key+".input.bin")),
                               "authored_source_path":selected.source_paths[key],
                               "source_sha256":digest(sources[key]),
                               "native_compilation":compilations[key]} for key,path in images.items()},
            "bundle":pin(bundle),"native_packing":packing,"inspection":inspection,
            "frame_sha256":frame_sha}
    (directory/(label+".generation.json")).write_text(json.dumps(record,sort_keys=True,indent=2)+"\n")
    return images,bundle,record


PHASE_ACTIVITY_SCHEMA="hepta.hia.keyword-phase-activity.v1"
PHASE_ACTIVITY_MAX_BYTES=8192
PHASE_ACTIVITY_STAGES=("scheduled","worker_started","child_started","native_finished",
                       "validating","archive_wait","archive_started","archive_complete")


class _PhaseActivity:
    """Bounded diagnostics only; the unchanged phase index decides completion.

    "scheduled" records a dispatch attempt before pool.submit. Actual callable
    entry and child start are separate observations. A native_finished event is
    the direct phase process exit, not a PASS or a descendant-cleanup claim.
    Each phase has one record; the worker hands writing to its archive wrapper.
    """
    def __init__(self,directory,family,label,manifest_sha256):
        if family not in FAMILIES or label not in ("original","modified"):
            raise ValueError("unknown diagnostic phase")
        if (type(manifest_sha256) is not str or len(manifest_sha256)!=64
                or any(c not in "0123456789abcdef" for c in manifest_sha256)):
            raise ValueError("diagnostic source identity required")
        self.path=Path(directory)/("phase-"+family+"-"+label+".activity.json")
        self.family,self.label,self.manifest_sha256=family,label,manifest_sha256
        self.events=[]
        self._published=False
        self._lock=Lock()
        self.record("scheduled")

    def _publish(self,raw):
        temporary=self.path.with_suffix(".json.tmp")
        created=None
        try:
            if self.path.is_symlink() or (self.path.exists() and not self._published):
                raise ValueError("new ordinary diagnostic path required")
            descriptor=os.open(temporary,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
            with os.fdopen(descriptor,"wb") as stream:
                info=os.fstat(stream.fileno())
                created=(info.st_dev,info.st_ino)
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
            temporary.replace(self.path)
        finally:
            if created is not None:
                try:
                    info=temporary.lstat()
                    if (info.st_dev,info.st_ino)==created:
                        temporary.unlink()
                except FileNotFoundError:
                    pass

    def record(self,stage,**observed):
        with self._lock:
            previous=self.events[-1]["stage"] if self.events else None
            if (type(stage) is not str or stage not in (*PHASE_ACTIVITY_STAGES,"failed")
                    or previous in ("failed","archive_complete")):
                raise ValueError("unknown or terminal diagnostic stage")
            expected=PHASE_ACTIVITY_STAGES[len(self.events)] if len(self.events)<len(PHASE_ACTIVITY_STAGES) else None
            if (stage=="failed" and previous not in (None,"failed","archive_complete")):
                pass
            elif stage!=expected:
                raise ValueError("diagnostic stage order differs")
            allowed={"child_pid","returncode","request_sha256","process_receipt_sha256",
                     "report_sha256","error_type","error_message"}
            if set(observed)-allowed:
                raise ValueError("unknown diagnostic observation")
            for name,value in observed.items():
                if name.endswith("_sha256"):
                    if (type(value) is not str or len(value)!=64
                            or any(c not in "0123456789abcdef" for c in value)):
                        raise ValueError("invalid diagnostic digest")
                elif name in ("child_pid","returncode"):
                    if type(value) is not int or (name=="child_pid" and value<=0):
                        raise ValueError("invalid diagnostic process observation")
                elif type(value) is not str or len(value)>256:
                    raise ValueError("diagnostic exception exceeds its bound")
            now=time.monotonic_ns()
            if self.events and now<self.events[-1]["monotonic_ns"]:
                raise ValueError("diagnostic monotonic clock regressed")
            event={"sequence":len(self.events),"stage":stage,"monotonic_ns":now,
                   "worker_pid":os.getpid(),**observed}
            events=[*self.events,event]
            value={"schema":PHASE_ACTIVITY_SCHEMA,"family":self.family,
                   "compiler_label":self.label,"source_manifest_sha256":self.manifest_sha256,
                   "diagnostic_only":True,"qualification_authority":False,
                   "current_stage":stage,"events":events,
                   "phase_child_exit_observed":any(e["stage"]=="native_finished" for e in events),
                   "raw_archive_completed":stage=="archive_complete"}
            raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode("utf-8")
            if len(raw)>PHASE_ACTIVITY_MAX_BYTES:
                raise ValueError("diagnostic byte bound exceeded")
            self._publish(raw)
            self.events=events
            self._published=True

    def fail(self,error):
        if self.events and self.events[-1]["stage"]=="failed":
            return
        try:
            self.record("failed",error_type=(type(error).__module__+"."+type(error).__qualname__)[:256],
                        error_message=str(error)[:256])
        except BaseException as diagnostic_error:
            # Preserve the original failure; an unavailable diagnostic never
            # becomes a success or a replacement qualification result.
            error.add_note("phase diagnostic publication failed: "+type(diagnostic_error).__name__)


def _submit_family(pool,directory,family,label,compiler,manifest,component_pins,archives,*,profile=V1):
    activity=_PhaseActivity(directory,family,label,legacy._phase_manifest_digest(manifest))
    try:
        return pool.submit(run_family,directory,family,label,compiler,manifest,
                           component_pins,archives,activity,profile=profile)
    except BaseException as error:
        activity.fail(error)
        raise


def _seal_family_activity(activity,*arguments):
    try:
        activity.record("archive_started")
        result=legacy._seal_qualification_phase(*arguments)
        activity.record("archive_complete",
                        process_receipt_sha256=digest(arguments[2].read_bytes()))
        return result
    except BaseException as error:
        activity.fail(error)
        raise


def run_family(directory,family,label,compiler,manifest,component_pins,archives=None,activity=None,*,profile=V1):
    select(profile)
    if activity is None:
        activity=_PhaseActivity(directory,family,label,legacy._phase_manifest_digest(manifest))
    if (type(activity) is not _PhaseActivity
            or activity.path!=Path(directory)/("phase-"+family+"-"+label+".activity.json")
            or (activity.family,activity.label,activity.manifest_sha256)
            !=(family,label,legacy._phase_manifest_digest(manifest))):
        raise ValueError("diagnostic phase binding differs")
    try:
        activity.record("worker_started")
        return _run_family(directory,family,label,compiler,manifest,component_pins,archives,activity,profile=profile)
    except BaseException as error:
        activity.fail(error)
        raise


def _run_family(directory,family,label,compiler,manifest,component_pins,archives,activity,*,profile=V1):
    """Run one fresh family; names/ELF/CLI bind separate source and image pins."""
    selected=select(profile)
    phase=directory/"phase-runs"/(family+"-"+label)
    phase.mkdir(parents=True,mode=0o700)
    from tools.hia_evidence_archive import OWNER
    token=secrets.token_hex(32)
    (phase/OWNER).write_text(token)
    inputs=legacy._phase_inputs(directory,family,compiler,label)
    # The family runner pins its source input. The semantic component source,
    # not an imagined monolithic bundle source, is recorded here explicitly.
    inputs["source"]=pin(ROOT/selected.source_paths["semantic"])
    if family=="names":
        inputs["ordinary_reference"]=pin(directory/legacy.PHASE_REFERENCE_FILES["names"])
        inputs["reference"]=pin(directory/"independent-keyword-names-reference.json")
    elif family in ("elf","cli"):
        paths={"native_observer":directory/"native-observer.elf",
               "linked_observer":directory/"linked-observer.elf","compiler":compiler,
               "source_initializer":ROOT/selected.source_paths["initializer"],
               "source_semantic":ROOT/selected.source_paths["semantic"] if label=="original" else directory/"modified-selfhost.hepta",
               "source_packer":ROOT/selected.source_paths["packer"],
               "modified_semantic_source":directory/"modified-selfhost.hepta",
               "sample":legacy.SAMPLE,"sample_image":directory/(label+"-bytesum.image.bin")}
        if family=="cli":
            paths["reference"]=directory/legacy.PHASE_REFERENCE_FILES["cli"]
            paths["reference_envelope"]=directory/"reference-cli.worker.json"
            if label=="original":
                for generation in (1,2,3):
                    for component in selected.source_paths:
                        paths[f"upgrade_M{generation}_{component}"]=directory/f"M{generation}-{component}.image.bin"
        inputs={key:pin(path) for key,path in paths.items()}
    identity=legacy._phase_manifest_digest(manifest)
    request={"schema":"hepta.hia.selfhost-phase-request.v1","family":family,
             "compiler_label":label,"directory":str(phase),"inputs":inputs,
             "source_manifest_sha256":identity}
    if family=="names":
        request["schema"]="hepta.hia.keyword-names-phase-request.v1"
        request["component_images"]=component_pins
        request["keyword_profile"]=profile
    elif family in ("elf","cli"):
        request["schema"]="hepta.hia.keyword-delivery-phase-request.v1"
        request["component_images"]=component_pins
        request["keyword_profile"]=profile
    else:
        from tools.hia_selfhost_keyword_fixtures import REQUEST_SCHEMA
        request={"schema":REQUEST_SCHEMA,"keyword_profile":profile,
                 "profile_identity":selected.observer_identity,"phase":request,
                 "component_images":component_pins,
                 "reference_envelope":pin(directory/("reference-"+family+".worker.json"))
                    if "reference" in inputs else None}
    stem=directory/("phase-"+family+"-"+label)
    request_path=stem.with_suffix(".request.json")
    report_path=stem.with_suffix(".json")
    request_path.write_text(json.dumps(request,sort_keys=True,indent=2)+"\n")
    phase_tool=("tools/hia_selfhost_keyword_names.py" if family=="names" else
                "tools/hia_selfhost_keyword_delivery_cases.py" if family in ("elf","cli") else
                "tools/hia_selfhost_keyword_fixtures.py")
    command=[sys.executable,"-I","-S","-B",str(ROOT/phase_tool),
             "--phase-request",str(request_path),"--output",str(report_path)]
    if family not in ("names","elf","cli"):
        command.extend(("--profile",profile))
    started=time.monotonic_ns()
    with stem.with_suffix(".stdout.log").open("wb") as out,stem.with_suffix(".stderr.log").open("wb") as err:
        with subprocess.Popen(command,cwd=phase,stdin=subprocess.DEVNULL,stdout=out,stderr=err) as process:
            activity.record("child_started",child_pid=process.pid,
                            request_sha256=digest(request_path.read_bytes()))
            rc=process.wait(); pid=process.pid
            activity.record("native_finished",child_pid=pid,returncode=rc)
    completed=time.monotonic_ns()
    receipt={"schema":"hepta.hia.keyword-module-family-process.v1","keyword_profile":profile,"family":family,
             "compiler_label":label,"command":command,"returncode":rc,"worker_pid":pid,
             "started_monotonic_ns":started,"completed_monotonic_ns":completed,
             "wall_elapsed_ns":completed-started,"bundle":pin(compiler),
             "separately_pinned_components":component_pins,"source_manifest_sha256":identity,
             "report_sha256":digest(report_path.read_bytes()) if report_path.exists() else None}
    receipt_path=stem.with_suffix(".process.json")
    receipt_path.write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")
    if rc or not report_path.exists():
        raise AssertionError({"keyword_family_failed":family,"receipt":receipt})
    activity.record("validating",process_receipt_sha256=digest(receipt_path.read_bytes()),
                    report_sha256=digest(report_path.read_bytes()))
    report=json.loads(report_path.read_text())
    for value in inputs.values():
        validate_pin(value)
    for value in component_pins.values():
        validate_pin(value)
    expected_schema=("hepta.hia.keyword-names-phase.v1" if family=="names" else
                     "hepta.hia.keyword-delivery-phase.v1" if family in ("elf","cli") else
                     "hepta.hia.selfhost-phase.v1")
    if (report.get("schema")!=expected_schema
            or report.get("family")!=family or report.get("compiler_label")!=label
            or report.get("worker_pid")!=pid or report.get("source_manifest_sha256")!=identity
            or report.get("input_sha256")!={k:v["sha256"] for k,v in inputs.items()}
            or report.get("python")!={"isolated":True,"no_site":True,"dont_write_bytecode":True}
            or report.get("fresh_host_oracle_process") is not True
            or report.get("successor_process_reuse") is not False):
        raise ValueError("keyword family result identity differs")
    if report.get("keyword_profile")!=profile:
        raise ValueError("keyword family report belongs to another source profile")
    if family in ("names","elf","cli") and (
            report.get("component_image_sha256")!={k:v["sha256"] for k,v in component_pins.items()}):
        raise ValueError("component-aware phase image identity differs")
    # Only this newly owned stage is archived; no existing evidence is removed.
    arguments=(phase,token,receipt_path,report,receipt)
    activity.record("archive_wait",process_receipt_sha256=digest(receipt_path.read_bytes()))
    if archives is not None:
        return archives.submit(_seal_family_activity,activity,*arguments)
    return _seal_family_activity(activity,*arguments)


def core_controls(directory,compilers,semantic_source,semantic_image,checks,*,profile=V1):
    from tools.hia_selfhost_keyword_fixtures import fixture_scope
    from tools import hia_selfhost_cases as current_cases
    with fixture_scope(profile,native=True) as scope:
        cases=scope.module("tools.hia_selfhost_cases") if scope is not None else current_cases
        fixtures=scope.module("tools.qualify_hia_selfhost") if scope is not None else legacy
        return _core_controls(directory,compilers,semantic_source,semantic_image,checks,
                              profile=profile,cases=cases,fixtures=fixtures)


def _core_controls(directory,compilers,semantic_source,semantic_image,checks,*,profile,cases,fixtures):
    select(profile)
    backward_bytesum_source=cases.backward_bytesum_source
    backward_chain_source=cases.backward_chain_source
    call_graph_invalid_sources=cases.call_graph_invalid_sources
    recursion_refusals=cases.recursion_refusals
    observations=[]
    sample=legacy.SAMPLE.read_bytes()
    for label,compiler in compilers:
        for kind,source,data in (
            ("bytesum",sample,(b"",b"HIA native bootstrap",bytes(range(256))*4)),
            ("backward-bytesum",backward_bytesum_source(sample),(b"",b"HIA backward calls",bytes(range(256))*4))):
            executable,receipt=legacy.compile_stage(directory,label+"-"+kind,compiler,source)
            observations.append(receipt)
            for index,value in enumerate(data):
                result,raw=legacy.invoke(directory,f"{label}-{kind}-run-{index}",executable,value,capacity=1,workspace_size=1)
                checks[f"{label}_{kind}_behavior_{index}"]=bool(
                    result.get("status")=="returned" and result.get("core_u32")==legacy.hash_reference(value)
                    and raw==bytes([legacy.hash_reference(value)&255]) and result.get("source_unchanged"))
                observations.append(result)
        executable,receipt=legacy.compile_stage(directory,label+"-full-call-depth",compiler,backward_chain_source())
        result,_=legacy.invoke(directory,label+"-full-call-depth-run",executable,b"",capacity=0,workspace_size=0)
        checks[label+"_128_function_backward_chain"]=result.get("status")=="returned" and result.get("core_u32")==127
        observations.extend((receipt,result))
        rejected=dict(call_graph_invalid_sources(sample))
        if profile==V1:
            rejected.update(recursion_refusals())
        # General-v9 uses the current full tail/recursion family's unchanged
        # finite and budget-exhaustion observations for these same sources.
        # The retained v1 rejection inventory above remains complete.
        for case,bad in rejected.items():
            result,_=legacy.invoke(directory,label+"-reject-"+case,compiler,bad)
            checks[label+"_reject_"+case]=bool(result.get("status")=="returned"
                and result.get("core_u32")==legacy.INVALID and result.get("output_unchanged")
                and result.get("source_unchanged"))
            observations.append(result)
    original=compilers[0][1]
    for label,bad in fixtures.invalid_sources(sample).items():
        result,_=legacy.invoke(directory,"reject-"+label,original,bad)
        checks["reject_"+label]=bool(result.get("status")=="returned"
            and result.get("core_u32")==legacy.INVALID and result.get("output_unchanged")
            and result.get("source_unchanged"))
        observations.append(result)
    image,receipt=legacy.compile_stage(directory,"readonly-call-code",original,fixtures.readonly_call_source())
    result,_=legacy.invoke(directory,"readonly-call",image,b"readonly alias",capacity=0,workspace_size=0)
    checks["readonly_call_alias_remains_legal"]=bool(result.get("status")=="returned"
        and result.get("core_u32")==2*len(b"readonly alias") and result.get("source_unchanged"))
    observations.extend((receipt,result))
    # Compiling the semantic source yields its component, not the bundle.
    short,_=legacy.invoke(directory,"short-output",original,semantic_source,capacity=semantic_image.stat().st_size-1)
    checks["short_component_output_is_transactional"]=bool(short.get("status")=="returned"
        and short.get("core_u32")==legacy.NO_SPACE and short.get("output_unchanged"))
    short_w,_=legacy.invoke(directory,"short-workspace",original,semantic_source,workspace_size=1024)
    checks["short_workspace_rejected"]=bool(short_w.get("status")=="returned"
        and short_w.get("core_u32")==legacy.NO_SPACE and short_w.get("output_unchanged"))
    observations.extend((short,short_w))
    return observations


def worker(request_path):
    request=json.loads(Path(request_path).read_text())
    fields={"schema","compiler","cold_report","source_manifest","directory","output"}
    if (type(request) is not dict or set(request) not in (fields,fields|{"keyword_profile"})
            or request.get("schema")!="hepta.hia.keyword-qualification-request.v1"):
        raise ValueError("unknown keyword qualification request")
    profile=request.get("keyword_profile",V1)
    selected=select(profile)
    compiler=Path(request["compiler"]["path"])
    cold=Path(request["cold_report"]["path"])
    validate_pin(request["compiler"]); validate_pin(request["cold_report"])
    before,compiler_raw,cold_raw=require_cold(compiler,cold,profile=profile)
    if before!=request["source_manifest"]:
        raise ValueError("qualification source manifest changed")
    directory=Path(request["directory"])
    inventory=generate(check=True,profile=profile)
    sources={key:(ROOT/path).read_bytes() for key,path in selected.source_paths.items()}
    modified_sources={**sources,"semantic":legacy.mutate_compiler(sources["semantic"])}
    (directory/"modified-selfhost.hepta").write_bytes(modified_sources["semantic"])
    started=time.monotonic_ns()
    reference_files={**legacy.PHASE_REFERENCE_FILES,
                     "names":"independent-keyword-names-oracle-reference.json"}
    references,reference_receipts=build_references(
        directory,before,reference_files,2,profile=profile)
    from tools.hia_selfhost_keyword_names import materialize_reference
    names_reference_path=directory/"independent-keyword-names-reference.json"
    names_reference=materialize_reference(
        references["names"],directory/legacy.PHASE_REFERENCE_FILES["names"],
        names_reference_path,profile=profile)
    independent_observer=observer_reference()
    (directory/"independent-native-observer-reference.json").write_text(
        json.dumps(independent_observer,sort_keys=True,indent=2)+"\n")
    independent_linked_observer=linked_observer_reference()
    (directory/"independent-linked-observer-reference.json").write_text(
        json.dumps(independent_linked_observer,sort_keys=True,indent=2)+"\n")
    baseline,baseline_receipt=build_profile_baseline(directory,compiler,profile=profile)
    baseline_raw=baseline.read_bytes()
    original_generations=[]
    previous=baseline
    for label in ("B1","B2","B3"):
        images,bundle,record=generation(directory,label,previous,sources,profile=profile)
        original_generations.append(record); previous=bundle
    original_images,original_bundle=images,bundle
    modified_generations=[]
    for label in ("M1","M2","M3"):
        images,bundle,record=generation(directory,label,previous,modified_sources,profile=profile)
        modified_generations.append(record); previous=bundle
    modified_images,modified_bundle=images,bundle
    checks={"matching_source_cold_required":True,"per_image_limits_unchanged":True,
            "source_generated_components_current":True}
    for component in selected.source_paths:
        check=lambda row:row["components"][component]["sha256"]
        checks[component+"_B1_B2_B3_stable"]=len({check(r) for r in original_generations})==1
        checks[component+"_M2_M3_stable"]=check(modified_generations[1])==check(modified_generations[2])
        checks[component+"_M1_M2_codegen_causality"]=check(modified_generations[0])!=check(modified_generations[1])
    checks["bundle_B1_B2_B3_stable"]=len({r["bundle"]["sha256"] for r in original_generations})==1
    checks["modified_bundle_codegen_causality"]=(
        modified_generations[0]["bundle"]["sha256"]!=modified_generations[1]["bundle"]["sha256"]
        and modified_generations[1]["bundle"]["sha256"]==modified_generations[2]["bundle"]["sha256"]
        and modified_generations[2]["bundle"]["sha256"]!=original_generations[2]["bundle"]["sha256"])
    prefix,_=adapter_template(profile)
    checks["modified_component_wrapper_bytes"]=all(
        original_images[k].read_bytes()[:8]==bytes.fromhex("554889e54883ec40")
        and modified_images[k].read_bytes()[:8]==bytes.fromhex("554889e54883ec50") for k in selected.source_paths)
    checks["modified_bundle_keeps_fixed_adapter_extent"]=all(
        r["inspection"]["adapter_bytes"]==len(prefix) for r in (*original_generations,*modified_generations))
    observer,observer_build=build_observer(directory,original_bundle,independent_observer)
    legacy.NATIVE_OBSERVER=observer
    linked_observer,linked_build=build_linked_observer(directory,original_bundle,independent_linked_observer)
    legacy.NATIVE_LINKED_OBSERVER=linked_observer
    core=core_controls(directory,(("original",original_bundle),("modified",modified_bundle)),
                       sources["semantic"],original_images["semantic"],checks,profile=profile)
    init_checks={}
    initialization=qualify_initialization(directory/"initialization",original_bundle,
                                          original_images,baseline,init_checks,profile=profile)
    checks.update({"initialization_"+k:v for k,v in init_checks.items()})
    compilers=(("original",original_bundle,original_images),("modified",modified_bundle,modified_images))
    priority=("names","exports","chain","signed","scalar-casts","cli","owned","capacity")
    order=(*priority,*(name for name in FAMILIES if name not in priority))
    # Reuse the original bounded archive lane: one archiver, at most two
    # completed unsealed stages, and no native calls in that lane. Every
    # worker and archive future is observed before accepting the full matrix.
    with legacy._PhaseArchivePool() as archives:
        with ThreadPoolExecutor(max_workers=2) as pool:
            scheduled=[(family,label,_submit_family(pool,directory,family,label,image,before,
                       {k:pin(v) for k,v in components.items()},archives,profile=profile))
                       for family in order for label,image,components in compilers]
            phase_results=legacy._collect_qualification_phases(directory,scheduled)
    phase_map=legacy._merge_qualification_phases(phase_results,checks)
    phases=[{"family":family,"compiler_label":label,"report":phase_map[family,label][0],
             "receipt":phase_map[family,label][1]}
            for family in order for label,_,_ in compilers]
    checks["complete_19_family_inventory_including_component_names_elf_cli"]=len(phases)==2*len(FAMILIES)
    for item in phases:
        checks["family_"+item["family"]+"_"+item["compiler_label"]+"_status"]=item["report"]["status"]=="PASS"
    delivery=[{"compiler_label":label,"bundle_sha256":digest(bundle.read_bytes()),
               "component_sha256":{k:digest(v.read_bytes()) for k,v in components.items()},
               "elf":phase_map["elf",label][0]["observations"],
               "cli":phase_map["cli",label][0]["observations"]}
              for label,bundle,components in compilers]
    checks["component_aware_elf_and_cli_family_inventory"]=len(delivery)==2
    checks["source_and_cold_custody_unchanged"]=(
        current_sources()==before and compiler.read_bytes()==compiler_raw and cold.read_bytes()==cold_raw
        and baseline.read_bytes()==baseline_raw
        and all((ROOT/selected.source_paths[k]).read_bytes()==v for k,v in sources.items()))
    record={"schema":"hepta.hia.keyword-bundle-qualification.v1",
        "profile":selected.build_profile,"keyword_profile":profile,"semantic_author":source_identity(profile),"status":"KEYWORD_MODULE_SELFHOST_PASS" if all(checks.values()) else "FAIL",
        "checks":checks,"source_manifest":before,"compiler_predecessor":request["compiler"],
        "cold_report":request["cold_report"],"inventory":inventory,
        "baseline":{"kind":"freshly-compiled-retained-v1" if profile==V1 else "matching-current-cold-B3",
                    "image":pin(baseline),"native_compilation":baseline_receipt,
                    "retained_source_path":V1_BASELINE_PATH if profile==V1 else None,
                    "qualification_transferred":False},
        "original_generations":original_generations,"modified_generations":modified_generations,
        "modified_semantic_source_sha256":digest(modified_sources["semantic"]),
        "independent_references_before_first_component_generation":True,
        "independent_reference_profile":profile,
        "independent_reference_receipts":reference_receipts,"native_observer":observer_build,
        "linked_observer":linked_build,
        "component_names_reference":pin(names_reference_path),
        "family_profiles":{"selected_reference_and_consumer":16,"component_aware_names":1,"component_aware_elf_cli":2},
        "core_controls":core,"initialization":initialization,
        "family_processes":[item["receipt"] for item in phases],"delivery":delivery,
        "wall_elapsed_ns":time.monotonic_ns()-started,
        "initialization_precondition":{"table_content_authority":"exact source/image-pinned initializer on private workspace","semantic_entry_validates":"header, bounds, length and token ranges; not complete record contents","caller_supplied_tables_admitted":False,"bare_semantic_is_complete_compiler":False,"no_external_or_interstage_table_writes":True},
        "whole_product_selfhost":False,"arbitrary_module_linker":False,"production_activated":False}
    Path(request["output"]).write_text(json.dumps(record,sort_keys=True,indent=2)+"\n")
    return record


def qualify(output,compiler,cold_report,*,profile=V1):
    selected=select(profile)
    before,compiler_bytes,cold_bytes=require_cold(compiler,cold_report,profile=profile)
    requested=Path(output)
    if not requested.is_absolute():
        requested=Path.cwd()/requested
    if requested.exists() or any(p.is_symlink() for p in (requested,*requested.parents)):
        raise ValueError("keyword qualification requires a new nonsymlink report path")
    output=requested.resolve()
    directory=output.with_suffix(".evidence")
    directory.mkdir(mode=0o700,parents=True,exist_ok=False)
    home=directory/"home"; temp=directory/"tmp"
    home.mkdir(mode=0o700); temp.mkdir(mode=0o700)
    nested=directory/"qualification.json"
    request={"schema":"hepta.hia.keyword-qualification-request.v1","keyword_profile":profile,
             "compiler":pin(compiler),"cold_report":pin(cold_report),
             "source_manifest":before,"directory":str(directory),"output":str(nested)}
    request_path=directory/"request.json"
    request_path.write_text(json.dumps(request,sort_keys=True,indent=2)+"\n")
    command=[sys.executable,"-I","-S","-B",str(Path(__file__).resolve()),"--worker",str(request_path)]
    owner=run_owned(command,cwd=home,
        env={"PATH":"/usr/bin:/bin","HOME":str(home),"TMPDIR":str(temp),
             "LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC"},
        stdout_path=directory/"stdout.log",stderr_path=directory/"stderr.log",
        receipt_path=directory/"process-owner.json",qualification_seconds=180,cleanup_seconds=3)
    complete=(owner.get("status")=="OWNED_PROCESS_COMPLETED"
        and owner.get("exit_observed_before_deadline") is True
        and owner.get("timed_out") is False and owner.get("cleanup",{}).get("complete") is True)
    report=json.loads(nested.read_text()) if complete and nested.exists() else None
    checks={
        "owned_process_completed_before_original_deadline":complete and owner.get("returncode")==0,
        "owned_descendant_cleanup_confirmed":owner.get("cleanup",{}).get("complete") is True,
        "nested_native_qualification_pass":bool(report and report.get("status")=="KEYWORD_MODULE_SELFHOST_PASS"),
        "nested_source_identity_matches":bool(report and report.get("source_manifest")==before),
        "nested_explicit_profile_matches":bool(report and report.get("keyword_profile")==profile
            and report.get("profile")==selected.build_profile
            and report.get("independent_reference_profile")==profile),
        "source_and_predecessor_custody_unchanged":(
            current_sources()==before and compiler.read_bytes()==compiler_bytes
            and cold_report.read_bytes()==cold_bytes),
    }
    record={"schema":"hepta.hia.keyword-bundle-owned-qualification.v1","profile":selected.build_profile,"keyword_profile":profile,
            "status":"KEYWORD_MODULE_QUALIFICATION_PASS" if all(checks.values()) else "FAIL",
            "checks":checks,"process_owner":owner,"source_manifest":before,
            "compiler_predecessor":request["compiler"],"cold_report":request["cold_report"],
            "qualification_wall_limit_seconds":180,"cleanup_wall_limit_seconds":3,
            "nested_report_path":str(nested),"nested_report_sha256":digest(nested.read_bytes()) if nested.exists() else None,
            "nested_check_count":len(report["checks"]) if report else None,
            "production_activated":False,"whole_product_selfhost":False}
    output.write_text(json.dumps(record,sort_keys=True,indent=2)+"\n")
    return record


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker",type=Path)
    parser.add_argument("--profile",choices=PROFILES)
    for name in ("output","compiler","cold-report"):
        parser.add_argument("--"+name,type=Path)
    args=parser.parse_args()
    if args.worker:
        if args.output or args.compiler or args.cold_report or args.profile:
            parser.error("--worker cannot be combined with driver arguments")
        record=worker(args.worker.resolve())
        print(json.dumps({"status":record["status"],"checks":len(record["checks"])},sort_keys=True))
        raise SystemExit(0 if record["status"]=="KEYWORD_MODULE_SELFHOST_PASS" else 1)
    if not all((args.output,args.compiler,args.cold_report)):
        parser.error("--output, --compiler and --cold-report are required")
    record=qualify(args.output,args.compiler.resolve(),args.cold_report.resolve(),profile=args.profile or V1)
    print(json.dumps({"status":record["status"],"checks":record["checks"],
                      "nested_checks":record["nested_check_count"]},sort_keys=True))
    raise SystemExit(0 if record["status"]=="KEYWORD_MODULE_QUALIFICATION_PASS" else 1)


if __name__=="__main__":
    main()
