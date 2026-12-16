"""Four ordinary full-snapshot compiler calls; no installed entry or fault case."""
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
        "timeout_seconds": 20, "term_seconds": 3, "kill_seconds": 3,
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
                proc.wait(timeout=20)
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


def compile_observed(label, observer, compiler, source, output, result):
    from ordinary_frame import frame
    image, image_before = capture(compiler)
    packet = frame(image, source, 1048576, 1048576, 0)
    raw = native_call(label, observer, [], packet, output, result)
    row = result["calls"][-1]
    image_after_raw, image_after = capture(compiler)
    if image_after != image_before or image_after_raw != image:
        raise ValueError("embedded compiler bytes or physical identity changed")
    if len(raw) != 24 + len(source) + 2 * 1048576 or raw[:8] != b"HIAOBR02":
        raise ValueError("complete ordinary observer response framing differs")
    returned, elapsed = struct.unpack_from("<2Q", raw, 8)
    if not 0 < returned <= 1048576 or not 0 <= elapsed <= row["wall_ns"]:
        raise ValueError("ordinary compiler return or observed elapsed differs")
    actual_source = raw[24:24+len(source)]
    full_output = raw[24+len(source):24+len(source)+1048576]
    workspace = raw[24+len(source)+1048576:]
    if actual_source != source or len(workspace) != 1048576:
        raise ValueError("complete source/workspace framing differs")
    folder = output/"calls"/label
    save_raw(folder/"output.full.bin", full_output)
    save_raw(folder/"workspace.full.bin", workspace)
    semantic = {"label":label,"compiler":pin(image),"compiler_before":image_before,
        "compiler_after":image_after,"compiler_full_bytes_and_physical_unchanged":True,
        "source":pin(source),"frame":pin(packet),"stdout":pin(raw),
        "response_magic":"HIAOBR02","response_bytes":len(raw),"return_u64":returned,
        "abi_status":returned>>32,"native_elapsed_ns":elapsed,
        "elapsed_exact_byte_range":[16,24],"complete_source_unchanged":True,
        "full_output":pin(full_output),"full_workspace":pin(workspace),
        "produced_image":pin(full_output[:returned]),
        "output_capacity":1048576,"workspace_bytes":1048576,
        "shared_output":False,"workspace_fill":0,"normal_wall_seconds":20}
    save_json(folder/"SEMANTICS.json",semantic)
    row["compiler_semantics"]=semantic
    return {"stdout":raw,"output":full_output,"workspace":workspace,
            "image":full_output[:returned],"semantic":semantic}

def compare_complete_pair(original, candidate):
    a,b=original["stdout"],candidate["stdout"]
    if a[:16]!=b[:16] or a[24:]!=b[24:]:
        raise ValueError("complete compiler response differs outside exact elapsed field")
    if original["output"]!=candidate["output"] or original["workspace"]!=candidate["workspace"]:
        raise ValueError("complete output or workspace differs")
    return {"original":original["semantic"]["label"],"candidate":candidate["semantic"]["label"],
        "original_stdout":pin(a),"candidate_stdout":pin(b),
        "header_return_source_full_output_full_workspace_equal":True,
        "original_elapsed":pin(a[16:24]),"candidate_elapsed":pin(b[16:24]),
        "dynamic_field_only":[16,24],"original_native_elapsed_ns":original["semantic"]["native_elapsed_ns"],
        "candidate_native_elapsed_ns":candidate["semantic"]["native_elapsed_ns"],
        "raw_original_streams_retained":True,"statistical_performance_claimed":False}

def main():
    output=Path(sys.argv[1])
    config_raw,_=capture(HERE/"INPUTS.json")
    if len(sys.argv)!=3 or hashlib.sha256(config_raw).hexdigest()!=sys.argv[2]:
        raise ValueError("parent-bound complete config differs")
    config=json.loads(config_raw)
    if (config["native_calls"],config["per_call_seconds"],config["qualification_seconds"],config["cleanup_seconds"])!=(4,20,180,3):
        raise ValueError("ordinary compiler limits differ")
    output.mkdir(mode=0o700);(output/"calls").mkdir(mode=0o700);(output/"work").mkdir(mode=0o700)
    result={"schema":"hepta.private-header-word.ordinary-compiler-phase.v1","status":"STARTED","calls":[],
        "source_head":config["source_head"],"default_enabled":False,"whole_cold_qualified":False,
        "performance_claimed":False,"executed_python_code_attested":False,"installed_entry_execution":False,
        "module_contract_127_reused":False,"arbitrary_budget_equivalence_claimed":False}
    frozen=[HERE/"INPUTS.json",HERE/"phase.py",HERE/"ordinary_frame.py",HERE/"observation_io.py"]
    inputs={k:Path(r["path"]) for k,r in config["inputs"].items()}
    frozen.extend(inputs.values())
    before=snapshot_paths(frozen);result["inputs_before"]=before;save_json(output/"INPUTS_BEFORE.json",before)
    started=time.monotonic_ns();error=None
    try:
        if before["errors"]:raise ValueError("complete input snapshot failed")
        raw={}
        for key,path in inputs.items():
            raw[key],_=capture(path);require_pin(raw[key],config["inputs"][key])
        controls=json.loads(raw["render_result"])
        readback=json.loads(raw["render_readback"])
        review=json.loads(raw["source_review"])
        if (not controls["passed"] or not controls["core_inverse_full_bytes_equal"]
                or not controls["original_hia_full_bytes_reproduced"] or not controls["complete_portable_core_roundtrip"]
                or not controls["all_explicit_source_physical_and_bytes_unchanged"]
                or controls["source_before"]!=controls["source_after"]
                or controls["native_calls"]!=0 or controls["vm_calls"]!=0 or controls["external_assembler_calls"]!=0
                or controls["forbidden_process_events"] or controls["unexpected_project_python"]
                or controls["budget_equivalence_claimed"] or controls["default_private_header_words"]
                or controls["original_127_function_module_contract_reused"]):
            raise ValueError("actual complete normal Core observation differs")
        if (readback["status"]!="COMPLETE_DATA_READBACK_PASS" or readback["result"]!=pin(raw["render_result"])
                or readback["source_count"]!=85 or readback["redirects"]!=179 or readback["retained_dynamic_names_calls"]!=8
                or not readback["all_source_physical_and_bytes_retained"]):
            raise ValueError("actual complete normal Core readback differs")
        if controls["source_head"]!=config["source_head"] or readback["actual_source_head"]!=config["source_head"]:
            raise ValueError("normal candidate source origin differs")
        for variant,expected in (("original",(127,1526,8183)),("candidate",(128,1527,8187))):
            if tuple(controls["shapes"][variant][k] for k in ("functions","blocks","ops"))!=expected:
                raise ValueError("unchanged native Core capacity differs")
            for suffix,key in (("hepta","hia"),("canonical.core.json","core"),("names.json","names")):
                if controls["products"][variant+"."+suffix]!=pin(raw[variant+"_"+key]):
                    raise ValueError("complete normal author product differs")
        for relative,key in (("private-state/candidate-v2/tools/generate_hia_selfhost.py","candidate_author"),
                ("private-state/candidate-v2/tools/hia_selfhost_private_header_words.py","candidate_helper"),
                ("private-state/ORIGINAL_SOURCE.py.txt","original_program"),
                ("private-state/CANDIDATE_SOURCE.py.txt","candidate_program"),
                ("render-source/tools/generate_hia_selfhost.py","original_author")):
            if controls["source_before"][relative]["pin"]!=pin(raw[key]):
                raise ValueError("normal author exact source binding differs")
        if (not review["full_source_inverse_exact"] or review["default_flag"] or review["private_read_replacements"]!=179
                or review["candidate_source_program"]!=pin(raw["candidate_program"])
                or review["original_source_program"]!=pin(raw["original_program"])):
            raise ValueError("complete source candidate inverse differs")
        original_doc=json.loads(raw["original_core"]);candidate_doc=json.loads(raw["candidate_core"])
        oldnames=json.loads(raw["original_names"]);newnames=json.loads(raw["candidate_names"])
        inverse=json.loads(raw["candidate_core"])
        if inverse["functions"][-1]["name"]!=newnames["private_header_word32"]:
            raise ValueError("new helper function identity differs")
        inverse["functions"].pop();redirects=0;retained=0
        for fn in inverse["functions"]:
            for block in fn["blocks"]:
                for operation in block["ops"]:
                    if operation["op"]=="call" and operation["attrs"].get("function")==newnames["private_header_word32"]:
                        operation["attrs"]["function"]=oldnames["state_get32"];redirects+=1
                    elif operation["op"]=="call" and operation["attrs"].get("function")==oldnames["state_get32"]:retained+=1
        if inverse!=original_doc or (redirects,retained)!=(179,8):
            raise ValueError("complete actual normal Core inverse differs")
        prep=json.loads(raw["original_provenance"]);prior=json.loads(raw["original_input_manifest"])
        if not prep["passed"] or prep["run_id"]!=49752910836 or prep["artifact_id"]!=16978330555:
            raise ValueError("prior actual compiler provenance differs")
        if (pin(raw["compiler"])!={k:prior["inputs"]["compiler"][k] for k in ("bytes","sha256","git_blob")}
                or pin(raw["observer"])!={k:prior["inputs"]["target_observer"][k] for k in ("bytes","sha256","git_blob")}):
            raise ValueError("actual B3 or native observer differs")
        from ordinary_frame import frame
        if [r["original_node_index"] for r in prep["records"]]!=[28,78,299]:
            raise ValueError("original frame controls differ")
        for record in prep["records"]:
            packet=raw["node"+str(record["original_node_index"])+"_request"]
            require_pin(packet,record["request"])
            words=struct.unpack_from("<7Q",packet)
            if [str(x) for x in words]!=record["frame_words"] or packet[56:56+words[1]]!=raw["compiler"]:
                raise ValueError("actual complete original packet framing differs")
            source=packet[56+words[1]:];require_pin(source,record["source"])
            if packet!=frame(raw["compiler"],source,1048576,1048576,0) or record["image"]!=pin(raw["observer"]):
                raise ValueError("complete original ordinary frame function differs")
        result["complete_source_and_original_compiler_provenance_matched"]=True
        reference_original=compile_observed("01-reference-original",inputs["observer"],inputs["compiler"],raw["original_hia"],output,result)
        if reference_original["image"]!=raw["compiler"]:
            raise ValueError("complete original B3 fixed source output differs")
        reference_candidate=compile_observed("02-reference-candidate",inputs["observer"],inputs["compiler"],raw["candidate_hia"],output,result)
        candidate_path=output/"candidate-compiler.flat"
        candidate_record=save_raw(candidate_path,reference_candidate["image"])
        if candidate_record["mode"]!=0o600:raise ValueError("candidate flat publication is not data-only")
        candidate_original=compile_observed("03-candidate-original",inputs["observer"],candidate_path,raw["original_hia"],output,result)
        original_pair=compare_complete_pair(reference_original,candidate_original)
        save_json(output/"ORIGINAL_SOURCE_PAIR.json",original_pair)
        candidate_candidate=compile_observed("04-candidate-candidate",inputs["observer"],candidate_path,raw["candidate_hia"],output,result)
        candidate_pair=compare_complete_pair(reference_candidate,candidate_candidate)
        save_json(output/"CANDIDATE_SOURCE_PAIR.json",candidate_pair)
        if candidate_candidate["image"]!=reference_candidate["image"]:
            raise ValueError("complete finite candidate compiler self-output differs")
        current,candidate_after=capture(candidate_path)
        if current!=reference_candidate["image"] or candidate_after!=candidate_record:
            raise ValueError("derived compiler input changed after its uses")
        if len(result["calls"])!=4:raise ValueError("ordinary compiler invocation count differs")
        result.update({"status":"ORDINARY_COMPILER_SELF_SOURCE_PAIR_PASS","pairs":[original_pair,candidate_pair],
            "original_compiler":pin(raw["compiler"]),"candidate_compiler":pin(current),
            "candidate_compiler_producer_call":"02-reference-candidate",
            "candidate_compiler_consumer_calls":["03-candidate-original","04-candidate-candidate"],
            "original_b3_output_full_bytes_equal":True,"candidate_compiler_self_output_full_bytes_equal":True,
            "both_full_source_output_workspace_pairs_equal":True,
            "finite_inputs_only":True,"full_backend_core_closed":False})
    except BaseException as exc:
        error=exc;result["error"]=error_record(exc);result["status"]="FAIL"
    finally:
        after=snapshot_paths(frozen);result["inputs_after"]=after;save_json(output/"INPUTS_AFTER.json",after)
        result["complete_input_bytes_and_physical_identity_unchanged"]=before==after
        if before!=after:result["status"]="FAIL"
        result["wall_ns"]=time.monotonic_ns()-started;save_json(output/"RESULT.json",result)
    print(json.dumps({"status":result["status"],"calls":len(result["calls"]),"wall_ns":result["wall_ns"],"error":result.get("error")}))
    if error is not None:raise error
    if result["status"]!="ORDINARY_COMPILER_SELF_SOURCE_PAIR_PASS":raise RuntimeError("ordinary compiler source comparison failed")
if __name__=="__main__":main()
