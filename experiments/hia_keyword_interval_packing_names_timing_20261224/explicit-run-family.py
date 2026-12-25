"""Exact original names phase wrapper with one explicit diagnostic source pin.
Never original full keyword qualification; original phase tool and validators unchanged.
"""
from tools import qualify_hia_selfhost_keyword_bundle as kw,qualify_hia_selfhost as legacy
from tools.qualify_hia_selfhost_keyword_bundle import ROOT,SOURCE_PATHS,pin,validate_pin,digest,_seal_family_activity
from pathlib import Path
import secrets,json,sys,time,subprocess
def explicit_run_family(directory,family,label,compiler,manifest,component_pins,archives,activity,explicit_source):
    """Run one fresh family; names/ELF/CLI bind separate source and image pins."""
    phase=directory/"phase-runs"/(family+"-"+label)
    phase.mkdir(parents=True,mode=0o700)
    from tools.hia_evidence_archive import OWNER
    token=secrets.token_hex(32)
    (phase/OWNER).write_text(token)
    inputs=legacy._phase_inputs(directory,family,compiler,label)
    # The family runner pins its source input. The semantic component source,
    # not an imagined monolithic bundle source, is recorded here explicitly.
    inputs["source"]=pin(explicit_source)
    if family=="names":
        inputs["ordinary_reference"]=pin(directory/legacy.PHASE_REFERENCE_FILES["names"])
        inputs["reference"]=pin(directory/"independent-keyword-names-reference.json")
    elif family in ("elf","cli"):
        paths={"native_observer":directory/"native-observer.elf","compiler":compiler,
               "source_initializer":ROOT/SOURCE_PATHS["initializer"],
               "source_semantic":ROOT/SOURCE_PATHS["semantic"] if label=="original" else directory/"modified-selfhost.hepta",
               "source_packer":ROOT/SOURCE_PATHS["packer"],
               "modified_semantic_source":directory/"modified-selfhost.hepta",
               "sample":legacy.SAMPLE,"sample_image":directory/(label+"-bytesum.image.bin")}
        if family=="cli":
            paths["reference"]=directory/legacy.PHASE_REFERENCE_FILES["cli"]
            if label=="original":
                for generation in (1,2,3):
                    for component in SOURCE_PATHS:
                        paths[f"upgrade_M{generation}_{component}"]=directory/f"M{generation}-{component}.image.bin"
        inputs={key:pin(path) for key,path in paths.items()}
    identity=legacy._phase_manifest_digest(manifest)
    request={"schema":"hepta.hia.selfhost-phase-request.v1","family":family,
             "compiler_label":label,"directory":str(phase),"inputs":inputs,
             "source_manifest_sha256":identity}
    if family=="names":
        request["schema"]="hepta.hia.keyword-names-phase-request.v1"
        request["component_images"]=component_pins
    elif family in ("elf","cli"):
        request["schema"]="hepta.hia.keyword-delivery-phase-request.v1"
        request["component_images"]=component_pins
    stem=directory/("phase-"+family+"-"+label)
    request_path=stem.with_suffix(".request.json")
    report_path=stem.with_suffix(".json")
    request_path.write_text(json.dumps(request,sort_keys=True,indent=2)+"\n")
    phase_tool=("tools/hia_selfhost_keyword_names.py" if family=="names" else
                "tools/hia_selfhost_keyword_delivery_cases.py" if family in ("elf","cli") else
                "tools/qualify_hia_selfhost.py")
    command=[sys.executable,"-I","-S","-B",str(ROOT/phase_tool),
             "--phase-request",str(request_path),"--output",str(report_path)]
    started=time.monotonic_ns()
    with stem.with_suffix(".stdout.log").open("wb") as out,stem.with_suffix(".stderr.log").open("wb") as err:
        with subprocess.Popen(command,cwd=phase,stdin=subprocess.DEVNULL,stdout=out,stderr=err) as process:
            activity.record("child_started",child_pid=process.pid,
                            request_sha256=digest(request_path.read_bytes()))
            rc=process.wait(); pid=process.pid
            activity.record("native_finished",child_pid=pid,returncode=rc)
    completed=time.monotonic_ns()
    receipt={"schema":"hepta.hia.keyword-module-family-process.v1","family":family,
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
    if family in ("names","elf","cli") and report.get("component_image_sha256")!={k:v["sha256"] for k,v in component_pins.items()}:
        raise ValueError("component-aware phase image identity differs")
    # Only this newly owned stage is archived; no existing evidence is removed.
    arguments=(phase,token,receipt_path,report,receipt)
    activity.record("archive_wait",process_receipt_sha256=digest(receipt_path.read_bytes()))
    if archives is not None:
        return archives.submit(_seal_family_activity,activity,*arguments)
    return _seal_family_activity(activity,*arguments)
