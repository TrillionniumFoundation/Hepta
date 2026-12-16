"""Compile two complete valid HIA texts through the actual retained assembly CLI."""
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
    if (config["native_calls"],config["per_call_seconds"],config["qualification_seconds"],config["cleanup_seconds"])!=(2,30,180,3):
        raise ValueError("normal component limits differ")
    output.mkdir(mode=0o700)
    (output/"calls").mkdir(mode=0o700)
    (output/"work").mkdir(mode=0o700)
    result={"schema":"hepta.whole-hia.native-syntax-phase.v1","status":"STARTED","calls":[],
            "source_head":config["source_head"],"emitted_core_executed":False,"seed_cli_profile_assumed_from_host":False,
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
        if config["case_order"] != ["inline8724", "capacity8262"]:
            raise ValueError("the closed complete-source scope differs")
        result["products"] = {}
        for index, name in enumerate(config["case_order"]):
            case = config["cases"][name]
            hia = raw["source:" + case["source_path"]]
            expected = raw["source:" + case["core_path"]]
            document = json.loads(expected)
            operations = sum(len(block["ops"]) for function in document["functions"] for block in function["blocks"])
            if (document["schema"] != "hepta.hia.program.v9"
                    or len(document["functions"]) != case["functions"]
                    or operations != case["ordinary_operations"]):
                raise ValueError("the complete fixed Core reference differs")
            core = native_call("%02d-%s-core" % (index + 1, name), inputs["assembly"],
                               ["--agent-compact"], hia, output, result)
            save_raw(output / (name + ".core.json"), core)
            if core != expected:
                raise ValueError("complete native syntax output differs from the actual full reference: " + name)
            result["products"][name] = {"hia": pin(hia), "core": pin(core),
                "functions": len(document["functions"]), "ordinary_operations": operations,
                "full_core_bytes_equal_reference": True}
        if len(result["calls"]) != 2:
            raise ValueError("closed syntax call count differs")
        result["actual_complete_hia_text_to_core"] = True
        result["whole_hia_closure_claimed"] = False
        result["hosted_whole_core_admission_retained"] = True
        result["status"] = "WHOLE_HIA_NATIVE_SYNTAX_PASS"
    except BaseException as exc:
        error=exc;result["error"]=error_record(exc);result["status"]="FAIL"
    finally:
        after=snapshot_paths(frozen);result["inputs_after"]=after;save_json(output/"INPUTS_AFTER.json",after)
        result["complete_input_bytes_and_physical_identity_unchanged"]=before==after
        if before!=after:result["status"]="FAIL"
        result["wall_ns"]=time.monotonic_ns()-started;save_json(output/"RESULT.json",result)
    print(json.dumps({"status":result["status"],"calls":len(result["calls"]),"wall_ns":result["wall_ns"],"error":result.get("error")}))
    if error is not None:raise error
    if result["status"]!="WHOLE_HIA_NATIVE_SYNTAX_PASS":raise RuntimeError("normal projector component observation failed")
if __name__=="__main__":main()
