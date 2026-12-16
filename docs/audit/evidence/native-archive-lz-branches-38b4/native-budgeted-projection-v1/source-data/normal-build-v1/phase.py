"""Build one explicit complete-Core projector through normal retained components."""
from pathlib import Path
import gzip,hashlib,json,os,platform,signal,struct,subprocess,sys,time
from observation_io import capture,error_record,pin,require_pin,save_json,save_raw,snapshot_paths
HERE=Path(__file__).resolve().parent

def group_present(pid):
    try:
        os.killpg(pid, 0)
    except ProcessLookupError:
        return False
    return True


def send_group(pid, sig):
    try:
        os.killpg(pid, sig)
    except ProcessLookupError:
        pass


def native_call(label, image, arguments, payload, output, result):
    folder = output / "calls" / label
    folder.mkdir(mode=0o700)
    save_raw(folder / "stdin.bin", payload)
    image_raw, image_before = capture(image)
    if not image_raw.startswith(b"\x7fELF"):
        raise ValueError("selected normal compiler image is not ELF")
    row = {
        "label": label, "image_path": str(image), "image_before": image_before,
        "argv": [str(image), *arguments], "stdin": pin(payload),
        "timeout_seconds": 30, "term_seconds": 3, "kill_seconds": 3,
        "timed_out": False, "returncode": None, "root_reaped": False,
        "historical_descendant_inventory_complete": False,
    }
    result["calls"].append(row)
    proc = None
    error = None
    started = time.monotonic_ns()
    try:
        with (folder / "stdin.bin").open("rb") as inp, \
                (folder / "stdout.bin").open("xb") as out, \
                (folder / "stderr.bin").open("xb") as err:
            proc = subprocess.Popen(
                row["argv"], stdin=inp, stdout=out, stderr=err,
                cwd=output / "work", start_new_session=True, close_fds=True,
                env={"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C",
                     "TMPDIR": str(output / "work")})
            row["pid"] = proc.pid
            try:
                proc.wait(timeout=30)
            except subprocess.TimeoutExpired:
                row["timed_out"] = True
                send_group(proc.pid, signal.SIGTERM)
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    send_group(proc.pid, signal.SIGKILL)
                    proc.wait(timeout=3)
            row["returncode"] = proc.returncode
            row["root_reaped"] = proc.returncode is not None
            row["group_present_after_wait"] = group_present(proc.pid)
            if row["group_present_after_wait"]:
                send_group(proc.pid, signal.SIGKILL)
                raise RuntimeError("unexpected remaining compiler process group")
            if row["timed_out"] or proc.returncode != 0:
                raise RuntimeError("normal native component failed: " + label)
    except BaseException as exc:
        error = exc
        row["error"] = error_record(exc)
    finally:
        finish_call(row, proc, folder, image, image_before, started)
    if error is not None:
        raise error
    if row.get("observation_error") or not row.get("image_unchanged"):
        raise RuntimeError("component observation failed: " + label)
    stdout, _ = capture(folder / "stdout.bin")
    stderr, _ = capture(folder / "stderr.bin")
    if stderr:
        raise ValueError("unexpected native component diagnostics: " + label)
    return stdout


def finish_call(row, proc, folder, image, image_before, started):
    errors = {}
    if proc is not None:
        try:
            if proc.poll() is None:
                send_group(proc.pid, signal.SIGKILL)
                proc.wait(timeout=3)
            row["returncode"] = proc.returncode
            row["root_reaped"] = proc.returncode is not None
            row["group_present_after_cleanup"] = group_present(proc.pid)
            if row["group_present_after_cleanup"]:
                raise RuntimeError("compiler group remained after cleanup")
        except BaseException as exc:
            errors["cleanup"] = error_record(exc)
    row["wall_ns"] = time.monotonic_ns() - started
    for stream in ("stdin", "stdout", "stderr"):
        try:
            raw, observed = capture(folder / (stream + ".bin"))
            row[stream] = pin(raw)
            row[stream + "_observed"] = observed
        except BaseException as exc:
            errors[stream] = error_record(exc)
    try:
        _, after = capture(image)
        row["image_after"] = after
        row["image_unchanged"] = after == image_before
        if not row["image_unchanged"]:
            raise ValueError("compiler image changed during call")
    except BaseException as exc:
        errors["image"] = error_record(exc)
    row["observation_error"] = errors
    save_json(folder / "RESULT.json", row)



def main():
    output=Path(sys.argv[1])
    config_raw,_=capture(HERE/"INPUTS.json")
    if len(sys.argv)!=3 or hashlib.sha256(config_raw).hexdigest()!=sys.argv[2]:
        raise ValueError("parent-bound complete config differs")
    config=json.loads(config_raw)
    if (config["native_calls"],config["per_call_seconds"],config["qualification_seconds"],config["cleanup_seconds"])!=(3,30,180,3):
        raise ValueError("normal component limits differ")
    output.mkdir(mode=0o700)
    (output/"calls").mkdir(mode=0o700)
    (output/"work").mkdir(mode=0o700)
    result={"schema":"hepta.native-budgeted-projector.normal-build-phase.v1","status":"STARTED","calls":[],
            "source_head":config["source_head"],"generated_projector_executed":False,
            "whole_cold_qualified":False,"normal_component_production":False,"performance_claimed":False,
            "executed_python_code_attested":False}
    frozen=[HERE/"INPUTS.json",HERE/"phase.py",HERE/"observation_io.py"]
    inputs={k:Path(r["path"]) for k,r in config["inputs"].items()}
    frozen.extend(inputs.values())
    before=snapshot_paths(frozen);result["inputs_before"]=before;save_json(output/"INPUTS_BEFORE.json",before)
    started=time.monotonic_ns();error=None
    try:
        if before["errors"]:raise ValueError("complete input snapshot failed")
        if any(k.startswith("HEPTA_HIA_") for k in os.environ):raise ValueError("ambient native selection")
        raw={}
        for k,p in inputs.items():
            raw[k],_=capture(p);require_pin(raw[k],config["inputs"][k])
        source_index=json.loads(raw["source_index"])
        if source_index["source_commit"]!=config["source_head"] or source_index["source_tree"]!=config["source_tree"]:
            raise ValueError("complete fixed source index differs")
        for row in source_index["files"]:
            if pin(raw["source:"+row["path"]])!={k:row[k] for k in ("bytes","sha256","git_blob")}:
                raise ValueError("current source differs: "+row["path"])
        producer=json.loads(raw["producer_report"])
        if (producer["status"]!="NATIVE_CORE_OWNER_EMISSION_PASS" or len(producer["calls"])!=9
                or not producer["source_unchanged"] or not producer["images_unchanged"]
                or not producer["frozen_unchanged"] or producer["finally_errors"]):
            raise ValueError("retained normal component producer differs")
        inv={x["label"]:x for x in producer["calls"]}
        for label in ("frontend-core","frontend-project","frontend-flat"):
            if inv[label]["returncode"]!=0 or inv[label]["timed_out"] or not inv[label]["root_reaped"]:
                raise ValueError("retained producer did not complete")
        for key,image,label in (("assembly","assembly","frontend-core"),
                                ("projector","projector","frontend-project"),
                                ("backend","v1","frontend-flat")):
            if pin(raw[key])!=producer["images"][image]["pin"] or inv[label]["image"]!=image:
                raise ValueError("actual retained compiler identity differs: "+key)
        result["retained_producer_report"]=pin(raw["producer_report"])
        result["retained_compiler_images"]={k:pin(raw[k]) for k in ("assembly","projector","backend")}
        normal=json.loads(raw["normal_source_result"])
        if (not normal["passed"] or not normal["all_inputs_unchanged"] or normal["before"]!=normal["after"]
                or normal["forbidden_events"] or normal["unexpected_project_files"]
                or normal["native_calls"]!=0 or normal["vm_calls"]!=0
                or [r["label"] for r in normal["calls"]]!=["generate","check"]
                or any(r["returncode"]!=0 for r in normal["calls"])):
            raise ValueError("actual normal source writer/check did not pass")
        if normal["shape"]!={"functions":64,"blocks":1031,"operations":4106,"max_values":1060,"max_edge":15}:
            raise ValueError("actual current projector Core capacity differs")
        for key,name in (("hia","projector.hepta"),("canonical","projector.core.json"),("author_program","AUTHOR_PROGRAM.py")):
            if pin(raw[key])!=normal["products"][name]:raise ValueError("complete normal source product differs: "+key)
        if raw["hia"]!=raw["source:examples/hia_bootstrap/native_budgeted_core_projector.hepta"]:
            raise ValueError("published HIA and original source output differ")
        for path in ("tools/generate_hia_native_budgeted_core_projector.py","tools/hia_native_budgeted_module_json.py"):
            if normal["before"][str(Path(config["source_root"])/path)]["pin"]!=pin(raw["source:"+path]):
                raise ValueError("normal source author is not this source")
        portable=json.loads(raw["portable_result"])
        if (not portable["passed"] or not portable["all_inputs_unchanged"] or portable["before"]!=portable["after"]
                or portable["forbidden_events"] or portable["unexpected_project_files"]
                or portable["native_calls"]!=0 or portable["vm_calls"]!=0
                or not portable["original_complete_native_projection_reproduced"]
                or portable["new_source_commit"]!=config["source_head"]
                or portable["hia"]!=pin(raw["hia"]) or portable["canonical_core"]!=pin(raw["canonical"])
                or portable["expected_projection"]!=pin(raw["expected_projection"])
                or portable["header_words_exact_decimal"]!=config["projection_header_words_exact_decimal"]):
            raise ValueError("complete portable projection relation differs")
        core=native_call("01-projector-core",inputs["assembly"],["--agent-compact"],raw["hia"],output,result)
        if core!=raw["canonical"]:raise ValueError("full normal native Core differs from normal author")
        projected=native_call("02-projector-wire",inputs["projector"],[],b"["+core+b',"f0",1]',output,result)
        if (len(projected)<64 or projected[:8]!=b"HIAERW02"
                or [str(x) for x in struct.unpack_from("<8Q",projected)]!=config["projection_header_words_exact_decimal"]
                or projected!=raw["expected_projection"]):
            raise ValueError("complete native projection differs from portable reference")
        flat=native_call("03-projector-flat",inputs["backend"],[],projected,output,result)
        if not 0<len(flat)<=1048576:raise ValueError("normal flat outside original image extent")
        save_raw(output/"projector.flat",flat)
        result["products"]={"core":pin(core),"projected":pin(projected),"flat":pin(flat)}
        result["actual_source_to_core_to_wire_to_flat"]=True
        result["complete_core_and_wire_equal_reference"]=True
        if len(result["calls"])!=3:raise ValueError("complete native call count differs")
        result["status"]="NATIVE_BUDGETED_PROJECTOR_BUILD_PASS"
    except BaseException as exc:
        error=exc;result["error"]=error_record(exc);result["status"]="FAIL"
    finally:
        after=snapshot_paths(frozen);result["inputs_after"]=after;save_json(output/"INPUTS_AFTER.json",after)
        result["complete_input_bytes_and_physical_identity_unchanged"]=before==after
        if before!=after:result["status"]="FAIL"
        result["wall_ns"]=time.monotonic_ns()-started;save_json(output/"RESULT.json",result)
    print(json.dumps({"status":result["status"],"calls":len(result["calls"]),"wall_ns":result["wall_ns"],"error":result.get("error")}))
    if error is not None:raise error
    if result["status"]!="NATIVE_BUDGETED_PROJECTOR_BUILD_PASS":raise RuntimeError("normal projector component observation failed")
if __name__=="__main__":main()
