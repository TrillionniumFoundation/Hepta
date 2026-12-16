"""Build only two normal qualification-driver images from fixed current sources."""
from pathlib import Path
import hashlib,json,os,platform,signal,struct,subprocess,sys,time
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
    if (config["native_calls"],config["per_call_seconds"],config["qualification_seconds"],config["cleanup_seconds"])!=(8,30,180,3):
        raise ValueError("normal component limits differ")
    output.mkdir(mode=0o700)
    (output/"calls").mkdir(mode=0o700)
    (output/"work").mkdir(mode=0o700)
    result={"schema":"hepta.private-wide-chunks.normal-build-phase.v1","status":"STARTED","calls":[],"source_head":config["source_head"],"driver_executed":False,"whole_cold_qualified":False,"performance_claimed":False,"executed_python_code_attested":False}
    frozen=[HERE/"INPUTS.json",HERE/"phase.py",HERE/"observation_io.py"]
    inputs={k:Path(r["path"]) for k,r in config["inputs"].items()}
    frozen.extend(inputs.values())
    before=snapshot_paths(frozen);result["inputs_before"]=before;save_json(output/"INPUTS_BEFORE.json",before)
    started=time.monotonic_ns();error=None
    try:
        if before["errors"]:raise ValueError("complete input snapshot failed")
        raw={}
        for k,p in inputs.items():
            raw[k],_=capture(p);require_pin(raw[k],config["inputs"][k])
        producer=json.loads(raw["producer_report"])
        if not producer["passed"] or len(producer["invocations"])!=61:
            raise ValueError("original normal producer did not pass")
        inv={x["label"]:x for x in producer["invocations"]}
        for image,label in (("assembly","cold_qualification_driver-core"),("projector","cold_qualification_driver-project"),("backend","cold_qualification_driver-flat-cold-bulk-word"),("packer","current-qualification-driver")):
            if {k:pin(raw[image])[k] for k in ("bytes","sha256")}!=inv[label]["executable_pin"]:
                raise ValueError("actual normal compiler/packer origin differs: "+image)
        for image,label,field in (("original_hia","cold_qualification_driver-core","input"),("original_core","cold_qualification_driver-core","stdout"),("original_projected","cold_qualification_driver-project","stdout"),("original_flat","cold_qualification_driver-flat-cold-bulk-word","stdout"),("original_pack_input","current-qualification-driver","input"),("original_driver","current-qualification-driver","stdout")):
            if {k:pin(raw[image])[k] for k in ("bytes","sha256")}!=inv[label][field]:
                raise ValueError("complete actual normal product differs: "+image)
        derivation=producer["current_root_derivations"]["hia-cold-qualification-driver"]
        if {k:pin(raw["sha256"])[k] for k in ("bytes","sha256")}!=derivation["sha256_flat"]:
            raise ValueError("actual normal SHA dependency differs")
        result["complete_actual_normal_producer_bindings_matched"]=True
        for variant in ("original","candidate"):
            prefix="01" if variant=="original" else "05"
            core=native_call(prefix+"-"+variant+"-core",inputs["assembly"],["--agent-compact"],raw[variant+"_hia"],output,result)
            if core!=raw[variant+"_core"]:
                raise ValueError("complete normal native Core differs from source author: "+variant)
            projected=native_call(("02" if variant=="original" else "06")+"-"+variant+"-project",inputs["projector"],[],b"["+core+b',"f0",1]',output,result)
            if len(projected)<64 or projected[:8]!=b"HIAERW02" or list(struct.unpack_from("<8Q",projected))!=config["projection_header_words"]:
                raise ValueError("complete projected current profile header differs")
            if variant=="original" and projected!=raw["original_projected"]:
                raise ValueError("complete original projector output differs")
            flat=native_call(("03" if variant=="original" else "07")+"-"+variant+"-flat",inputs["backend"],[],projected,output,result)
            if not flat or len(flat)>=1048576:raise ValueError("normal flat size differs")
            if variant=="original" and flat!=raw["original_flat"]:raise ValueError("complete original flat differs")
            packet=b"HIAQDP01"+struct.pack("<QQ",len(flat),len(raw["sha256"]))+flat+raw["sha256"]
            if variant=="original" and packet!=raw["original_pack_input"]:raise ValueError("complete original pack input differs")
            image=native_call(("04" if variant=="original" else "08")+"-"+variant+"-pack",inputs["packer"],[],packet,output,result)
            if image[:4]!=b"\x7fELF" or len(image)!=827+len(flat)+len(raw["sha256"]):
                raise ValueError("normal driver layout differs")
            if variant=="original" and image!=raw["original_driver"]:raise ValueError("complete original driver differs")
            save_raw(output/(variant+"-policy.flat"),flat)
            save_raw(output/(variant+"-driver.elf"),image)
            result[variant]={"core":pin(core),"projection":pin(projected),"flat":pin(flat),"driver":pin(image)}
        if len(result["calls"])!=8:raise ValueError("complete native call count differs")
        result["original_core_project_flat_packet_driver_full_bytes_equal"]=True
        result["status"]="NORMAL_DRIVER_COMPONENT_BUILD_PASS"
    except BaseException as exc:
        error=exc;result["error"]=error_record(exc);result["status"]="FAIL"
    finally:
        after=snapshot_paths(frozen);result["inputs_after"]=after;save_json(output/"INPUTS_AFTER.json",after)
        result["complete_input_bytes_and_physical_identity_unchanged"]=before==after
        if before!=after:result["status"]="FAIL"
        result["wall_ns"]=time.monotonic_ns()-started;save_json(output/"RESULT.json",result)
    print(json.dumps({"status":result["status"],"calls":len(result["calls"]),"wall_ns":result["wall_ns"],"error":result.get("error")}))
    if error is not None:raise error
    if result["status"]!="NORMAL_DRIVER_COMPONENT_BUILD_PASS":raise RuntimeError("normal driver component observation failed")
if __name__=="__main__":main()
