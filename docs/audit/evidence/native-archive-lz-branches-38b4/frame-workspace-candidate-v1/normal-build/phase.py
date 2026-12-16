"""Build only two normal qualification-driver images from fixed current sources."""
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
    if (config["native_calls"],config["per_call_seconds"],config["qualification_seconds"],config["cleanup_seconds"])!=(8,30,180,3):
        raise ValueError("normal component limits differ")
    output.mkdir(mode=0o700)
    (output/"calls").mkdir(mode=0o700)
    (output/"work").mkdir(mode=0o700)
    result={"schema":"hepta.private-frame-workspace.normal-build-phase.v1","status":"STARTED","calls":[],"source_head":config["source_head"],"driver_executed":False,"whole_cold_qualified":False,"performance_claimed":False,"executed_python_code_attested":False}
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
        controls=json.loads(raw["source_controls"])
        model=json.loads(raw["workspace_model"])
        review=json.loads(raw["source_review"])
        wire=json.loads(raw["portable_wire"])
        if (not controls["passed"] or not controls["default_policy_full_bytes_unchanged"]
                or not controls["original_hia_full_bytes_reproduced"]
                or not controls["whole_portable_core_and_roundtrip_passed"]
                or not controls["all_explicit_source_physical_and_bytes_unchanged"]
                or controls["source_before"]!=controls["source_after"]
                or any(controls[k]!=0 for k in ("native_calls","vm_calls","external_assembler_calls"))
                or controls["forbidden_process_events"] or controls["budget_equivalence_claimed"]
                or controls["changed_core_functions"]!=["copying","frame","view"]
                or controls["unchanged_core_functions"]!=70):
            raise ValueError("complete frame source/normal Core controls differ")
        for variant in ("original","candidate"):
            metrics=controls["shapes"][variant]
            required=(73,1286,6280,7566) if variant=="original" else (73,1293,6360,7653)
            if tuple(metrics[k] for k in ("functions","blocks","ops","ops_and_terms"))!=required:
                raise ValueError("complete normal Core capacity differs: "+variant)
            for suffix,key in (("hepta","hia"),("author.core.json","author_core"),("canonical.core.json","core")):
                if controls["products"][variant+"."+suffix]!=pin(raw[variant+"_"+key]):
                    raise ValueError("normal source product bytes differ: "+variant+"."+suffix)
        for field,key in (("original_policy","original_policy"),("candidate_policy","candidate_policy"),
                          ("helper","candidate_helper"),("candidate_author","candidate_author")):
            if review[field]!=pin(raw[key]):raise ValueError("source inverse inputs differ: "+field)
        if (not review["full_policy_inverse_exact"] or not review["full_author_inverse_exact"]
                or review["default_flag"] is not False or review["original_function_count"]!=73
                or review["unchanged_full_functions"]!=70 or review["changed_functions"]!=["copying","frame","view"]):
            raise ValueError("complete source inverse review differs")
        for relative,key in (("source/original-policy.py.txt","original_policy"),
                             ("candidate/candidate-policy.py.txt","candidate_policy"),
                             ("render-source/tools/hia_cold_frame_workspace.py","candidate_helper"),
                             ("candidate/tools/generate_hia_cold_qualification_driver.py","candidate_author")):
            if controls["source_before"][relative]["pin"]!=pin(raw[key]):
                raise ValueError("actual source-author source identity differs: "+key)
        if (not model["passed"] or not model["source_bytes_unchanged"]
                or not model["full_modified_backings_and_ordered_primitive_writes_compared"]
                or not model["arbitrary_u64_wrapping_view_indices_included"]
                or not model["no_native_codegen_or_full_cold_qualification"]
                or tuple(model["totals"][k] for k in ("frame","copying","view","bounds_errors"))!=(5148,3432,624,5525)):
            raise ValueError("complete workspace source model report differs")
        for relative,key in (("source/original-policy.py.txt","original_policy"),
                             ("candidate/candidate-policy.py.txt","candidate_policy"),
                             ("candidate/tools/hia_cold_frame_workspace.py","candidate_helper"),
                             ("check_workspace_models.py","workspace_model_reader")):
            if model["source_pins"][relative]!=pin(raw[key]):
                raise ValueError("workspace source model identity differs: "+key)
        require_pin(raw["workspace_cases"],model["complete_cases_gzip"])
        case_raw=gzip.decompress(raw["workspace_cases"])
        require_pin(case_raw,model["complete_cases_expanded"])
        cases=json.loads(case_raw)
        if (len(cases)!=9204 or any(row["ordinal"]!=i or not row["complete_equal"] for i,row in enumerate(cases))
                or any(sum(row["function"]==name for row in cases)!=model["totals"][name] for name in ("frame","copying","view"))):
            raise ValueError("complete prior workspace model rows differ")
        originals=json.loads(raw["original_core"])["functions"]
        candidates=json.loads(raw["candidate_core"])["functions"]
        if (len(originals)!=73 or len(candidates)!=73
                or [a["name"] for a,b in zip(originals,candidates,strict=True) if a!=b]!=["f50","f55","f57"]):
            raise ValueError("actual whole Core function change domain differs")
        if (wire["status"]!="COMPLETE_PORTABLE_PROJECTION_DATA_PASS"
                or wire["native_calls"]!=0 or wire["vm_calls"]!=0
                or not wire["selected_native_projector_not_called"]
                or not wire["old_native_projection_full_bytes_reproduced"]
                or not wire["complete_explicit_input_bytes_and_physical_identity_unchanged"]
                or wire["source_before"]!=wire["source_after"]
                or wire["forbidden_process_events"] or wire["budget_equivalence_claimed"]
                or wire["normal_reference_function"]!="hepta.hia_scalar_reference_wire.program_wire"):
            raise ValueError("portable full projection reference differs")
        if (controls["original_source_head"]!=config["source_head"] or wire["source_head"]!=config["source_head"]
                or review["original_product_source"]!=config["source_head"]):
            raise ValueError("candidate normal source base differs")
        for variant in ("original","candidate"):
            row=wire["rows"][variant]
            if (row["canonical"]!=pin(raw[variant+"_core"]) or row["author"]!=pin(raw[variant+"_author_core"])
                    or row["projection"]!=pin(raw[variant+"_projected"])
                    or row["header_words"]!=config["projection_header_words"][variant]
                    or row["header_words_exact_decimal"]!=[str(x) for x in config["projection_header_words"][variant]]
                    or raw[variant+"_author_core"]!=raw[variant+"_core"]+b"\n"):
                raise ValueError("complete portable projection or author serialization differs: "+variant)
        result["complete_source_and_portable_projection_data_relations_matched"]=True
        result["author_json_is_native_canonical_plus_one_lf"]=True
        result["budget_equivalence_claimed"]=False
        result["workspace_model_limitations"]={"ast_data_model_not_vm_or_native_execution":True,
            "finite_call_budget_and_vm_tick_equivalence_proven":False,
            "arbitrary_budget_failure_prefix_equivalence_claimed":False}
        for variant in ("original","candidate"):
            prefix="01" if variant=="original" else "05"
            core=native_call(prefix+"-"+variant+"-core",inputs["assembly"],["--agent-compact"],raw[variant+"_hia"],output,result)
            if core!=raw[variant+"_core"]:
                raise ValueError("complete normal native Core differs from source author: "+variant)
            projected=native_call(("02" if variant=="original" else "06")+"-"+variant+"-project",inputs["projector"],[],b"["+core+b',"f0",1]',output,result)
            if len(projected)<64 or projected[:8]!=b"HIAERW02" or list(struct.unpack_from("<8Q",projected))!=config["projection_header_words"][variant]:
                raise ValueError("complete projected current profile header differs")
            if projected!=raw[variant+"_projected"]:
                raise ValueError("complete normal projector output differs: "+variant)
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
