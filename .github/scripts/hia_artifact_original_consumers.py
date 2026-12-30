from __future__ import annotations
import ast, base64, hashlib, importlib.metadata, json, os
from pathlib import Path
import io, shutil, stat, subprocess, sys, time, traceback, zipfile

START = time.monotonic_ns()
CHECKOUT = Path(sys.argv[1]).resolve(strict=True)
OUT = Path(sys.argv[2]).resolve()
OUT.mkdir(mode=0o700, parents=False, exist_ok=False)
ROOT = OUT / "source"
E = OUT / "evidence"
E.mkdir(mode=0o700)
TEMP = OUT / "tmp"
TEMP.mkdir(mode=0o700)
def require(value, message):
    if not value:
        raise ValueError(message)
def wire(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
def create(path, data):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        require(stream.write(data) == len(data), "incomplete evidence write")
        stream.flush(); os.fsync(stream.fileno())
def digest(data):
    return hashlib.sha256(data).hexdigest()
def pin(path, raw=None):
    raw = path.read_bytes() if raw is None else raw
    return {"path": str(path), "bytes": len(raw), "sha256": digest(raw)}
def budget():
    remaining = 1200 - (time.monotonic_ns() - START) / 1e9
    require(remaining > 0, "new finite observation1200 elapsed")
    return remaining
def git(root, *arguments, seconds=30, environment=None, data=None):
    result = subprocess.run(["git", *arguments], cwd=root, input=data,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=min(seconds, budget()),
        env=environment, check=False)
    require(result.returncode == 0, "Git command failed: " + repr(arguments) + " " + result.stderr.decode(errors="replace"))
    return result.stdout
def snapshot(label):
    tree = git(ROOT, "ls-tree", "-r", "-z", "HEAD")
    rows = []
    for entry in tree.split(b"\0"):
        if not entry:
            continue
        budget()
        meta, path_raw = entry.split(b"\t", 1)
        mode, kind, oid = meta.decode().split()
        name = path_raw.decode("utf-8")
        require(kind == "blob" and not Path(name).is_absolute() and ".." not in Path(name).parts,
                "unexpected tracked source domain")
        path = ROOT / name
        a = path.lstat()
        if mode == "120000":
            require(stat.S_ISLNK(a.st_mode), "tracked symlink kind differs")
            raw = os.fsencode(os.readlink(path))
        else:
            require(mode in ("100644", "100755") and stat.S_ISREG(a.st_mode), "tracked regular file kind differs")
            require(bool(a.st_mode & 0o111) == (mode == "100755"), "tracked source mode differs")
            raw = path.read_bytes()
        b = path.lstat()
        require((a.st_dev,a.st_ino,a.st_mode,a.st_uid,a.st_gid,a.st_nlink,a.st_size,a.st_mtime_ns,a.st_ctime_ns) ==
                (b.st_dev,b.st_ino,b.st_mode,b.st_uid,b.st_gid,b.st_nlink,b.st_size,b.st_mtime_ns,b.st_ctime_ns),
                "source changed during complete read")
        blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        rows.append({"path":name,"mode":mode,"bytes":len(raw),"sha256":digest(raw),"git_blob":blob,"head_git_blob":oid})
    create(E / (label+".json"), wire(rows))
    create(E / (label+".tree.z"), tree)
    return rows
def semantic_rows(rows):
    return [{key:value for key,value in row.items() if key != "head_git_blob"} for row in rows]
def tool_snapshot():
    tools = {}
    for name in ("git","as","ld","readelf","nm","objcopy","gcc","clang-20","strace"):
        selected = shutil.which(name)
        require(selected is not None, "hosted prerequisite absent: "+name)
        tools[name] = pin(Path(selected).resolve(strict=True))
    tools["python"] = pin(Path(sys.executable).resolve(strict=True))
    return {"executables":tools,"python_version":sys.version,
            "packages":{name:importlib.metadata.version(name) for name in ("jsonschema","z3-solver","setuptools","wheel")},
            "private_H_tool_fence_claimed":False}

def admit_owner(folder, returned, command=None, environment=None, qualification=None, parent=None, receipt_name="owner.json"):
    receipt_path = folder / receipt_name
    request_path = folder / (receipt_name + ".request.json")
    receipt_raw = receipt_path.read_bytes()
    request_raw = request_path.read_bytes()
    receipt = json.loads(receipt_raw)
    request = json.loads(request_raw)
    require(set(returned) == set(receipt) | {"supervisor_returncode","receipt_sha256"}
            and all(returned[key] == value for key,value in receipt.items()),
            "full owner receipt and exact two returned fields required")
    require(returned["receipt_sha256"] == digest(receipt_raw)
            and receipt["request_sha256"] == digest(request_raw), "owner complete byte pins differ")
    if command is not None:
        require(request["command"] == command and request["cwd"] == str(ROOT)
                and request["env"] == environment and request["parent_pid"] == parent,
                "actual owner command, HOME, cwd or parent differs")
    if qualification is not None:
        require(request["qualification_seconds"] == qualification and request["cleanup_seconds"] == 3
                and request["deadline_ns"]-request["started_ns"] == qualification*1_000_000_000,
                "original owner deadline or cleanup budget differs")
    require(receipt["implementation_sha256"] == digest((ROOT/"tools/hia_selfhost_process_owner.py").read_bytes()),
            "original owner implementation differs")
    require(receipt["status"] == "OWNED_PROCESS_COMPLETED"
            and type(receipt["returncode"]) is int and receipt["returncode"] == 0
            and type(returned["supervisor_returncode"]) is int and returned["supervisor_returncode"] == 0
            and receipt["timed_out"] is False and receipt["exit_observed_before_deadline"] is True
            and receipt["interrupted_signals"] == [] and receipt["event_overflow"] is False,
            "original owner did not complete inside its fixed deadline")
    cleanup = receipt["cleanup"]
    require(cleanup["complete"] is True and cleanup["observed_echild"] is True
            and cleanup["leader_reaped"] is True and cleanup["deadline_exceeded"] is False
            and cleanup["errors"] == [] and cleanup["remaining_direct_children"] == []
            and cleanup["elapsed_ns"] <= 3_000_000_000, "original cleanup/ECHILD incomplete")
    return {"receipt":pin(receipt_path),"request":pin(request_path),
            "qualification_seconds":request["qualification_seconds"],
            "cleanup_seconds":request["cleanup_seconds"],"status":receipt["status"],
            "returncode":receipt["returncode"],"timed_out":receipt["timed_out"],
            "cleanup":cleanup}

INPUT=json.loads("{\"schema\":\"hepta.audit.hosted-artifact-bounded-component-consumer-input.v2\",\"ready\":true,\"base_commit\":\"57f980c0b889d24fc6235350b6d7b0fdf7f6a99c\",\"base_tree\":\"1c305c2af06c0e9c057631790dc94132f3fe6643\",\"branch\":\"codex/hia-artifact-cli-pin-observation-a79e-r1\",\"validation_parent\":\"694c01d155d32c91e9554b7f1130ff528ba020f8\",\"source_run_id\":52857142503,\"source_evidence\":{\"REPORT.json\":{\"bytes\":13812,\"sha256\":\"ee0552d0a3ce9316dd321c0f50189abe1212cce490a20241e2eadc0f919f5f1d\"},\"INPUT.json\":{\"bytes\":3932,\"sha256\":\"dabc2358570e89e54f874b89ce43fbd81eea5bb7d7b789d61a0210cb541c0da2\"},\"generation/REPORT.json\":{\"bytes\":23126,\"sha256\":\"ff4a44722fe98717a47ad3a5dc87bb24f74ea4c26cb1b744bb7f2e024b83c564\"},\"generation/published-golden/REPORT.json\":{\"bytes\":17072,\"sha256\":\"8971ae64b2ba283ac188dbda162342086a05ba1fb658d10ed3360226b67054b9\"},\"generation/published-golden/stdout.bin\":{\"bytes\":11752,\"sha256\":\"3c7c70e43acaa86b5460196fb0e200a8c5266552e0f49dded3bfbc3e77bc2a8b\"},\"generation/published-golden/stderr.bin\":{\"bytes\":0,\"sha256\":\"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855\"},\"generation/candidate-generation/REPORT.json\":{\"bytes\":17079,\"sha256\":\"6936ed520627dab410ed163f362df4154b0fee04226f18635d8b77fffca743ac\"},\"generation/candidate-generation/stdout.bin\":{\"bytes\":11759,\"sha256\":\"a5858574161cc27d0929c08ae812c2c6ea2509b65f31c5017fa1bc8d0643baba\"},\"generation/candidate-generation/stderr.bin\":{\"bytes\":0,\"sha256\":\"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855\"},\"generation-owner/owner.json\":{\"bytes\":1437,\"sha256\":\"8a85cf5e9eee281669cc61648804630950a49feedf43e4e7e7ed1b24b7363560\"},\"generation-owner/owner.json.request.json\":{\"bytes\":1661,\"sha256\":\"0f2ec3a68018c777c4286af789d295e918a7e4e2ee9eeac591b714df42beedbb\"},\"generation-owner/owner.json.stdout.log\":{\"bytes\":0,\"sha256\":\"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855\"},\"generation-owner/owner.json.stderr.log\":{\"bytes\":0,\"sha256\":\"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855\"},\"generation-owner/stdout.bin\":{\"bytes\":15544,\"sha256\":\"ff6e603753d35ffa4f968b33429107313cbdf4e6aed5edae2f682580bc3686d3\"},\"generation-owner/stderr.bin\":{\"bytes\":0,\"sha256\":\"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855\"},\"generation-owner/RETURNED.json\":{\"bytes\":1957,\"sha256\":\"4e317699002e6754a20e299e3c9fc34a273c4707ab8dcdd131f9f05ac97c46a7\"},\"authors-owner/owner.json\":{\"bytes\":1815,\"sha256\":\"577259cb731b4f08a4a68a8f9e669e492ac57f6190390cc8756a2f86b5d0e817\"},\"authors-owner/owner.json.request.json\":{\"bytes\":1471,\"sha256\":\"3e40e095bfc672836cf272a73e0df5641300198ce730d2d182d305108bc1056e\"},\"authors-owner/owner.json.stdout.log\":{\"bytes\":0,\"sha256\":\"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855\"},\"authors-owner/owner.json.stderr.log\":{\"bytes\":0,\"sha256\":\"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855\"},\"authors-owner/stdout.bin\":{\"bytes\":0,\"sha256\":\"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855\"},\"authors-owner/stderr.bin\":{\"bytes\":3157,\"sha256\":\"1c0e6105dbd6518f1b90a87246495214d9d181bb79250c3f578e34528316deea\"},\"authors-owner/RETURNED.json\":{\"bytes\":2535,\"sha256\":\"84eab86915d23f3e08a15114cebd1a2b47e927d4ecb8b91d477d8dbdb79912e2\"},\"SOURCE_FAILED_AFTER.json\":{\"bytes\":2335114,\"sha256\":\"b0f4f3c6d5f217a06f22e8225e0d74e544bb9833e6feb8859a691088b20dd1ed\"},\"generation/published-golden/OUTPUT_0.bin\":{\"bytes\":149599,\"sha256\":\"47d50607eec9b83f6414f05345825323a970f338c2398d4b0677556f74b136e5\"},\"generation/published-golden/OUTPUT_1.bin\":{\"bytes\":275375,\"sha256\":\"a63530e84dbdb115a54ce0a17c3dcd3c3e8cf3eea7675dfadab2b823c93918d4\"},\"generation/published-golden/OUTPUT_2.bin\":{\"bytes\":57084,\"sha256\":\"99a921b7149bdb3669a9b5a66116c4348d50ad9bcd6d19df0357633fc0548cfa\"},\"generation/published-golden/METADATA.json\":{\"bytes\":98660,\"sha256\":\"b21425f5933c14a7523ffb11d67a0ca0c62034dfaeae3460103915750a5ff01c\"},\"generation/published-golden/PATH_TABLE.bin\":{\"bytes\":141737,\"sha256\":\"16389a2292240199789abbe2f713e256cdd2437dca9fe94bc9370ea7ff3b9da5\"},\"generation/candidate-generation/OUTPUT_0.bin\":{\"bytes\":149599,\"sha256\":\"47d50607eec9b83f6414f05345825323a970f338c2398d4b0677556f74b136e5\"},\"generation/candidate-generation/OUTPUT_1.bin\":{\"bytes\":275375,\"sha256\":\"a63530e84dbdb115a54ce0a17c3dcd3c3e8cf3eea7675dfadab2b823c93918d4\"},\"generation/candidate-generation/OUTPUT_2.bin\":{\"bytes\":57084,\"sha256\":\"99a921b7149bdb3669a9b5a66116c4348d50ad9bcd6d19df0357633fc0548cfa\"},\"generation/candidate-generation/METADATA.json\":{\"bytes\":98660,\"sha256\":\"b21425f5933c14a7523ffb11d67a0ca0c62034dfaeae3460103915750a5ff01c\"},\"generation/candidate-generation/PATH_TABLE.bin\":{\"bytes\":141737,\"sha256\":\"16389a2292240199789abbe2f713e256cdd2437dca9fe94bc9370ea7ff3b9da5\"}},\"budgets\":{\"new_observation_whole_seconds\":1200,\"new_consumer_observation_seconds\":900,\"new_cold_transport_seconds\":300,\"original_consumer_aggregate_wall_budget_seconds\":null,\"original_cold_owner_seconds\":180,\"original_native_limits_unchanged\":true,\"cleanup_seconds\":3,\"original_metadata_owner_seconds\":180},\"required_versions\":{\"jsonschema\":\"4.26.0\",\"z3-solver\":\"4.15.4.0\",\"setuptools\":\"78.1.1\",\"wheel\":\"0.46.3\"},\"cold_source_count\":2803,\"b3_bytes\":628108,\"b3_sha256\":\"b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96\",\"consumer_groups\":[[\"original_consumers\",[\"tests.test_hia_agent_stdio\",\"tests.test_hia_agent_snapshot_native\",\"tests.test_hia_agent_snapshot_json_native\",\"tests.test_hia_core_json_cli\",\"tests.test_hia_program_selfhost.SelfhostBuildNativeTests\",\"tests.test_hia_core_json_frontend_native.CoreJsonFrontendHiaNativeTests\",\"tests.test_hia_agent_selfhost_producer\",\"tests.test_hia_agent_selfhost_shared\",\"tests.test_hia_elf_linker\",\"tests.test_hia_agent_identity_native\",\"tests.test_hia_agent_slice_native\",\"tests.test_hia_agent_installed_resources\",\"tests.test_hia_native_child_limits\",\"tests.test_hia_native_seccomp\",\"tests.test_hia_native_side_effects\",\"tests.test_hia_native_cleanup\",\"tests.test_hia_native_mapping_identity\",\"tests.test_hia_agent_runner_sealed\",\"tests.test_hia_native_startup_isolation\",\"tests.test_hia_json_preflight_native\",\"tests.test_hia_selfhost_emitter_words\",\"tests.test_hia_selfhost_literal_codegen\",\"tests.test_hia_host_region\",\"tests.test_hia_host_region_admission_transaction\",\"tests.test_hia_host_region_borrow_admission\",\"tests.test_hia_host_region_borrow_rollback_receipt\",\"tests.test_hia_host_region_completed_pin_retirement\",\"tests.test_hia_host_region_finalization_receipt\",\"tests.test_hia_host_region_job_identity\",\"tests.test_hia_host_region_lease_authority\",\"tests.test_hia_host_region_lease_identity_collision\",\"tests.test_hia_host_region_lease_mprotect_receipt\",\"tests.test_hia_host_region_lease_token_revocation\",\"tests.test_hia_host_region_owner_registry_identity\",\"tests.test_hia_host_region_owner_retirement\",\"tests.test_hia_host_region_prestart_admission\",\"tests.test_hia_host_region_prestart_pin_release_receipt\",\"tests.test_hia_host_region_prestart_retirement_receipt\",\"tests.test_hia_host_region_public_release_receipt\",\"tests.test_hia_host_region_quarantine_receipt\",\"tests.test_hia_host_region_race\",\"tests.test_hia_host_region_recovery_mprotect_receipt\",\"tests.test_hia_host_region_recovery_receipt\",\"tests.test_hia_host_region_recovery_snapshot\",\"tests.test_hia_host_region_recovery_zero_fault\",\"tests.test_hia_host_region_write_receipt\",\"tests.test_hia_agent_data_json_native\",\"tests.test_hia_agent_binary64_native\",\"tests.test_hia_agent_binary64_format_native\"]],[\"publication_complete_module\",[\"tests.test_hia_artifact_publication_native\"]],[\"descriptor_complete_module\",[\"tests.test_hia_artifact_delivery_descriptor\"]]],\"source_author_complete_gate_qualified\":false,\"retained_original110_status\":\"QUALIFICATION_TIMEOUT\",\"patches\":[{\"path\":\"tools/qualify_hia_selfhost_cli.py\",\"blob\":\"b593ab82aab4a061b0229143a42ddebfb1249585\",\"bytes\":13677,\"sha256\":\"f3d66feed518948d3cb81251c5bfbfc46ce050527804657a278f497af63667d0\",\"before\":{\"bytes\":12234,\"git_blob\":\"31a937cd9ac3956fbc8d198491af76438baa1c64\",\"head_git_blob\":\"31a937cd9ac3956fbc8d198491af76438baa1c64\",\"mode\":\"100644\",\"path\":\"tools/qualify_hia_selfhost_cli.py\",\"sha256\":\"251f730a360092e4e141c5cbafd1a0d6ecbed8cef8cc73e06ddf6929b1e64c4b\"}},{\"path\":\"tests/test_hia_artifact_delivery_descriptor.py\",\"blob\":\"7ca90919433d95ad42fe76b120355f772bf87f8c\",\"bytes\":9128,\"sha256\":\"5b8ef89fd082080e19133597dc11acf2575072d2b5ff32b78e49d701de28f03e\",\"before\":{\"bytes\":5956,\"git_blob\":\"01419a8453f4d4637c2d7ea034248587a22f3787\",\"head_git_blob\":\"01419a8453f4d4637c2d7ea034248587a22f3787\",\"mode\":\"100644\",\"path\":\"tests/test_hia_artifact_delivery_descriptor.py\",\"sha256\":\"ad690869a3b35e29f3c6aa96521d2649c2d812a737ea584faebe67766e9e08a7\"}},{\"path\":\"tools/hia_publication_native_build.py\",\"blob\":\"673aad2abbf1534c283cf25af948c0fd422f8ffb\",\"bytes\":5738,\"sha256\":\"166f9c1b0422ded45bf30ca16f487531bcbb8b43daeb05f3774237c773eed561\",\"before\":{\"bytes\":5738,\"git_blob\":\"1930cf2a1b8dbff18a19ebf8af04a89261a4983c\",\"head_git_blob\":\"1930cf2a1b8dbff18a19ebf8af04a89261a4983c\",\"mode\":\"100644\",\"path\":\"tools/hia_publication_native_build.py\",\"sha256\":\"51fd338361c099ca5f30049db1f846ee9014d6533690a4b6ed82476b4e2e4333\"}},{\"path\":\"tests/test_hia_artifact_publication_native.py\",\"blob\":\"64b138b9518412ce81bf4dc6e27beeae346c7eb2\",\"bytes\":23554,\"sha256\":\"f1e931250730f334c2f4f4f073baebf41c358ffdb14f0b21cfff1f62ff5b65a7\",\"before\":{\"bytes\":19670,\"git_blob\":\"adca8538a4b574e38e6fe8480b031fdc41e7964b\",\"head_git_blob\":\"adca8538a4b574e38e6fe8480b031fdc41e7964b\",\"mode\":\"100644\",\"path\":\"tests/test_hia_artifact_publication_native.py\",\"sha256\":\"0e0b139387f69152c54b7d5f4f4533a87bfcd539552badb613c1bef60dc3ed2a\"}}],\"metadata_original_labels\":[\"catalog\",\"mcp:source-manifest\",\"language:registry\",\"language:inventory\",\"selfhost:source-contract\"],\"source_artifact\":{\"run_id\":52857142503,\"job_id\":163629192782,\"id\":18285575625,\"bytes\":12822630,\"sha256\":\"241d4c070cbd29be27fef3a5d2dde0d127e55b2d187d26941dcdc294dac06073\",\"status\":\"failure\"},\"original_maintenance_commands\":[[\"catalog\",[\"tools/generate_hia_agent_native_contract.py\"]],[\"core:agent_schema\",[\"-m\",\"tools.generate_hia_agent_schema\"]],[\"core:core_workspace_pipeline\",[\"-m\",\"tools.generate_hia_core_workspace_pipeline\"]],[\"core:core_workspace_facts\",[\"-m\",\"tools.generate_hia_core_workspace_facts\"]],[\"core:core_workspace_facts_cli\",[\"-m\",\"tools.generate_hia_core_workspace_facts_cli\"]],[\"core:core_workspace_materialize\",[\"-m\",\"tools.generate_hia_core_workspace_materialize\"]],[\"core:core_workspace_cli\",[\"-m\",\"tools.generate_hia_core_workspace_cli\"]],[\"core:capability_renaming\",[\"-m\",\"tools.generate_hia_capability_renaming\"]],[\"core:core_module_graph\",[\"-m\",\"tools.generate_hia_core_module_graph\"]],[\"core:scalar_module_object\",[\"-m\",\"tools.generate_hia_scalar_module_object\"]],[\"core:scalar_helper_module_object\",[\"-m\",\"tools.generate_hia_scalar_helper_module_object\"]],[\"core:scalar_helper_module_frontend\",[\"-m\",\"tools.generate_hia_scalar_helper_module_frontend\"]],[\"core:borrowed_module_object\",[\"-m\",\"tools.generate_hia_borrowed_module_object\"]],[\"core:borrowed_module_frontend\",[\"-m\",\"tools.generate_hia_borrowed_module_frontend\"]],[\"core:borrowed_module_linker\",[\"-m\",\"tools.generate_hia_borrowed_module_linker\"]],[\"core:borrowed_write_module_object\",[\"-m\",\"tools.generate_hia_borrowed_write_module_object\"]],[\"core:borrowed_write_module_frontend\",[\"-m\",\"tools.generate_hia_borrowed_write_module_frontend\"]],[\"core:borrowed_write_module_linker\",[\"-m\",\"tools.generate_hia_borrowed_write_module_linker\"]],[\"core:borrowed_cfg_module_object\",[\"-m\",\"tools.generate_hia_borrowed_cfg_module_object\"]],[\"core:borrowed_cfg_module_frontend\",[\"-m\",\"tools.generate_hia_borrowed_cfg_module_frontend\"]],[\"core:borrowed_cfg_module_linker\",[\"-m\",\"tools.generate_hia_borrowed_cfg_module_linker\"]],[\"core:core_loan_module_object\",[\"-m\",\"tools.generate_hia_core_loan_module_object\"]],[\"core:core_loan_module_linker\",[\"-m\",\"tools.generate_hia_core_loan_module_linker\"]],[\"core:core_workspace_json\",[\"-m\",\"tools.generate_hia_core_workspace_json\"]],[\"core:core_workspace_json_cli\",[\"-m\",\"tools.generate_hia_core_workspace_json_cli\"]],[\"core:agent_identity\",[\"-m\",\"tools.generate_hia_agent_identity\"]],[\"core:agent_slice\",[\"-m\",\"tools.generate_hia_agent_slice\"]],[\"core:elf_linker\",[\"-m\",\"tools.generate_hia_elf_linker\"]],[\"core:native_filter\",[\"-m\",\"tools.generate_hia_native_filter\"]],[\"core:core_json_cli\",[\"-m\",\"tools.generate_hia_core_json_cli\"]],[\"core:agent_stdio\",[\"-m\",\"tools.generate_hia_agent_stdio\"]],[\"core:agent_snapshot\",[\"-m\",\"tools.generate_hia_agent_snapshot\"]],[\"core:agent_snapshot_json\",[\"-m\",\"tools.generate_hia_agent_snapshot_json\"]],[\"core:agent_snapshot_json_cli\",[\"-m\",\"tools.generate_hia_agent_snapshot_json_cli\"]],[\"core:sha256_stream\",[\"-m\",\"tools.generate_hia_sha256_stream\"]],[\"core:native_observer\",[\"-m\",\"tools.generate_hia_native_observer\"]],[\"core:sha256\",[\"-m\",\"tools.generate_hia_sha256\"]],[\"core:json_preflight\",[\"-m\",\"tools.generate_hia_json_preflight\"]],[\"core:json_decode\",[\"-m\",\"tools.generate_hia_json_decode\"]],[\"core:json_source_positions\",[\"-m\",\"tools.generate_hia_json_source_positions\"]],[\"core:json_canonical\",[\"-m\",\"tools.generate_hia_json_canonical\"]],[\"core:core_json_frontend\",[\"-m\",\"tools.generate_hia_core_json_frontend\"]],[\"core:assembly_v2_frontend\",[\"-m\",\"tools.generate_hia_assembly_v2_frontend\"]],[\"core:assembly_core_frontend\",[\"-m\",\"tools.generate_hia_assembly_core_frontend\"]],[\"core:assembly_renderer\",[\"-m\",\"tools.generate_hia_assembly_renderer\"]],[\"core:selfhost\",[\"-m\",\"tools.generate_hia_selfhost\"]],[\"core:selfhost_keyword_modules\",[\"-m\",\"tools.generate_hia_selfhost_keyword_modules\"]],[\"core:agent_binary64\",[\"-m\",\"tools.generate_hia_agent_binary64\"]],[\"core:agent_data_json\",[\"-m\",\"tools.generate_hia_agent_data_json\"]],[\"core:instruction_policy\",[\"-m\",\"tools.generate_hia_instruction_policy\"]],[\"core:program_shape\",[\"-m\",\"tools.generate_hia_program_shape\"]],[\"core:function_shape\",[\"-m\",\"tools.generate_hia_function_shape\"]],[\"core:artifact_publication\",[\"-m\",\"tools.generate_hia_artifact_publication\"]],[\"core:core_admission_cli\",[\"-m\",\"tools.generate_hia_core_admission_cli\"]],[\"core:core_admission\",[\"-m\",\"tools.generate_hia_core_admission\"]],[\"core:agent_binary64_format\",[\"-m\",\"tools.generate_hia_agent_binary64_format\"]],[\"core:core_patch\",[\"-m\",\"tools.generate_hia_core_patch\"]],[\"core:core_patch_cli\",[\"-m\",\"tools.generate_hia_core_patch_cli\"]],[\"core:core_patch_result_cli\",[\"-m\",\"tools.generate_hia_core_patch_result_cli\"]],[\"core:composite_types\",[\"-m\",\"tools.generate_hia_composite_types\"]],[\"core:task_helpers\",[\"-m\",\"tools.generate_hia_task_helpers\"]],[\"core:composite_functions\",[\"-m\",\"tools.generate_hia_composite_functions\"]],[\"core:composite_constructor\",[\"-m\",\"tools.generate_hia_composite_constructor\"]],[\"core:composite_outer\",[\"-m\",\"tools.generate_hia_composite_outer\"]],[\"core:worker_request\",[\"-m\",\"tools.generate_hia_worker_request\"]],[\"core:subprocess\",[\"-m\",\"tools.generate_hia_subprocess\"]],[\"core:release_install\",[\"-m\",\"tools.generate_hia_release_install\"]],[\"core:release_selection\",[\"-m\",\"tools.generate_hia_release_selection\"]],[\"core:retirement_state\",[\"-m\",\"tools.generate_hia_retirement_state\"]],[\"core:installed_release_ledger\",[\"-m\",\"tools.generate_hia_installed_release_ledger\"]],[\"core:agent_journal\",[\"-m\",\"tools.generate_hia_agent_journal\"]],[\"core:execution_budget\",[\"-m\",\"tools.generate_hia_execution_budget\"]],[\"core:candidate_budget\",[\"-m\",\"tools.generate_hia_candidate_budget\"]],[\"core:source_build\",[\"-m\",\"tools.generate_hia_source_build\"]],[\"core:nominal_json\",[\"-m\",\"tools.generate_hia_nominal_json\"]],[\"core:slot_ledger\",[\"-m\",\"tools.generate_hia_slot_ledger\"]],[\"core:slot_result\",[\"-m\",\"tools.generate_hia_slot_result\"]],[\"core:cli_control\",[\"-m\",\"tools.generate_hia_cli_control\"]],[\"core:cli_format\",[\"-m\",\"tools.generate_hia_cli_format\"]],[\"core:json_wire\",[\"-m\",\"tools.generate_hia_json_wire\"]],[\"core:worker_report\",[\"-m\",\"tools.generate_hia_worker_report\"]],[\"core:machine_encoding\",[\"-m\",\"tools.generate_hia_machine_encoding\"]],[\"core:arm64_encoding\",[\"-m\",\"tools.generate_hia_arm64_encoding\"]],[\"core:arm64_object_container\",[\"-m\",\"tools.generate_hia_arm64_object_container\"]],[\"core:arm64_scalar_packet\",[\"-m\",\"tools.generate_hia_arm64_scalar_packet\"]],[\"core:machine_state\",[\"-m\",\"tools.generate_hia_machine_state\"]],[\"core:machine_instructions\",[\"-m\",\"tools.generate_hia_machine_instructions\"]],[\"core:machine_plan\",[\"-m\",\"tools.generate_hia_machine_plan\"]],[\"core:core_lowering\",[\"-m\",\"tools.generate_hia_core_lowering\"]],[\"core:core_emitter\",[\"-m\",\"tools.generate_hia_core_emitter\"]],[\"core:byte_wrapper\",[\"-m\",\"tools.generate_hia_byte_wrapper\"]],[\"core:machine_object\",[\"-m\",\"tools.generate_hia_machine_object\"]],[\"core:execution_observation\",[\"-m\",\"tools.generate_hia_execution_observation\"]],[\"core:continuation\",[\"-m\",\"tools.generate_hia_continuation\"]],[\"core:fd_transfer\",[\"-m\",\"tools.generate_hia_fd_transfer\"]],[\"mcp:64-roles-and-http\",[\"-c\",\"from pathlib import Path\\nfrom tools.hia_mcp_author_closure import current_component_sources, current_supplemental_sources\\nfrom tools.qualify_hia_mcp_author_closure import shape\\nfrom tools import generate_hia_mcp_request_audit as audit\\nsources, roles = current_component_sources()\\nsupplement = current_supplemental_sources()\\nassert len(roles) == 64 and len(sources) == 62 and set(sources) == set(roles.values())\\nassert set(supplement) == {'examples/hia_bootstrap/mcp_service_http_session.hepta'}\\nassert not set(sources).intersection(supplement)\\nfor name, raw in sorted({**sources, **supplement}.items()):\\n    assert type(raw) is bytes\\n    shape(raw)\\n    Path(name).write_bytes(raw)\\nPath('tools/hia_mcp_request_audit_syscalls.S').write_bytes(audit.adapter_source().encode())\\nprint('MCP authors replayed: 64 roles, 62 unique sources, 1 HTTP supplement, 1 syscall adapter')\\n\"]],[\"mcp:source-manifest\",[\"tools/qualify_hia_mcp_author_closure.py\",\"--update-contract\"]],[\"language:registry\",[\"tools/generate_hia_language_registry.py\"]],[\"language:inventory\",[\"tests/test_hia_selfhost_language_coverage.py\",\"--generate-inventory\"]],[\"construction:direct_load_plan\",[\"-m\",\"tools.generate_hia_direct_load_plan\"]],[\"construction:direct_load_plan:check\",[\"-m\",\"tools.generate_hia_direct_load_plan\",\"--check\"]],[\"construction:release_build_entry\",[\"-m\",\"tools.generate_hia_release_build_entry\"]],[\"construction:release_build_entry:check\",[\"-m\",\"tools.generate_hia_release_build_entry\",\"--check\"]],[\"construction:worker_install_entry\",[\"-m\",\"tools.generate_hia_worker_install_entry\"]],[\"construction:worker_install_entry:check\",[\"-m\",\"tools.generate_hia_worker_install_entry\",\"--check\"]],[\"construction:worker_config_bind\",[\"-m\",\"tools.generate_hia_worker_config_bind\"]],[\"construction:worker_config_bind:check\",[\"-m\",\"tools.generate_hia_worker_config_bind\",\"--check\"]],[\"installation:worker_install_sources\",[\"-m\",\"tools.generate_hia_worker_install_sources\"]],[\"installation:worker_install_sources:check\",[\"-m\",\"tools.generate_hia_worker_install_sources\",\"--check\"]],[\"selfhost:source-contract\",[\"tools/generate_hia_selfhost_contract.py\"]]],\"generation_slots\":{\"docs/HIA_NATIVE_SOURCE_AUTHORITY.json\":{\"bytes\":57084,\"sha256\":\"99a921b7149bdb3669a9b5a66116c4348d50ad9bcd6d19df0357633fc0548cfa\"},\"examples/hia_bootstrap/source_current_release_inventory.hepta\":{\"bytes\":149599,\"sha256\":\"47d50607eec9b83f6414f05345825323a970f338c2398d4b0677556f74b136e5\"},\"examples/hia_bootstrap/source_release_cold_admit.hepta\":{\"bytes\":275375,\"sha256\":\"a63530e84dbdb115a54ce0a17c3dcd3c3e8cf3eea7675dfadab2b823c93918d4\"}},\"generation_metadata\":{\"bytes\":98660,\"sha256\":\"b21425f5933c14a7523ffb11d67a0ca0c62034dfaeae3460103915750a5ff01c\"},\"generation_path_table\":{\"bytes\":141737,\"sha256\":\"16389a2292240199789abbe2f713e256cdd2437dca9fe94bc9370ea7ff3b9da5\"}}")
CHILD="from __future__ import annotations\nimport hashlib, json, os, shutil, stat, sys, time, traceback, unittest\nfrom pathlib import Path\nROOT, OUT, COLD = map(lambda x: Path(x).resolve(), sys.argv[1:4])\nsys.path.insert(0,str(ROOT))\nOUT.mkdir(mode=0o700,exist_ok=False)\ndef require(ok,message):\n    if not ok: raise ValueError(message)\ndef wire(x):\n    return (json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+\"\\n\").encode()\ndef atomic(path,value):\n    temp=path.with_name(path.name+\".next\")\n    with temp.open(\"xb\") as f:\n        f.write(wire(value));f.flush();os.fsync(f.fileno())\n    os.replace(temp,path)\ndef event(value):\n    with (OUT/\"EVENTS.jsonl\").open(\"ab\") as f:\n        f.write((json.dumps(value,sort_keys=True,allow_nan=False)+\"\\n\").encode())\n        f.flush();os.fsync(f.fileno())\ndef ids(suite):\n    result=[]\n    for item in suite:\n        if isinstance(item,unittest.TestSuite): result.extend(ids(item))\n        else: result.append(item.id())\n    return result\nCAPTURE_SERIAL=0\ndef capture_kernel(folder):\n    global CAPTURE_SERIAL\n    CAPTURE_SERIAL+=1\n    label='kernel-fixture-%03d-before-original-cleanup'%CAPTURE_SERIAL\n    folder=Path(folder)\n    destination=OUT/label\n    destination.mkdir(mode=0o700,exist_ok=False)\n    rows=[]\n    def walk(current):\n        for entry in sorted(os.scandir(current),key=lambda x:x.name):\n            source=Path(entry.path);name=source.relative_to(folder).as_posix()\n            a=source.lstat()\n            row={\"path\":name,\"mode\":a.st_mode,\"size\":a.st_size,\"nlink\":a.st_nlink,\n                 \"dev\":a.st_dev,\"ino\":a.st_ino,\"uid\":a.st_uid,\"gid\":a.st_gid,\n                 \"mtime_ns\":a.st_mtime_ns,\"ctime_ns\":a.st_ctime_ns}\n            if stat.S_ISDIR(a.st_mode):\n                (destination/name).mkdir(mode=0o700);row[\"kind\"]=\"directory\"\n                rows.append(row);walk(source);continue\n            if stat.S_ISREG(a.st_mode):\n                fd=os.open(source,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\n                with os.fdopen(fd,\"rb\") as f: raw=f.read()\n                b=source.lstat()\n                require((a.st_dev,a.st_ino,a.st_mode,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==\n                        (b.st_dev,b.st_ino,b.st_mode,b.st_size,b.st_mtime_ns,b.st_ctime_ns),\n                        \"fixture regular file changed during archive\")\n                (destination/name).write_bytes(raw)\n                row.update(kind=\"regular\",bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())\n            elif stat.S_ISLNK(a.st_mode):\n                row.update(kind=\"symlink\",target=os.readlink(source))\n            elif stat.S_ISFIFO(a.st_mode):\n                row[\"kind\"]=\"fifo-metadata-only\"\n            else:\n                row[\"kind\"]=\"other-special-node-metadata-only\"\n            rows.append(row)\n    walk(folder)\n    atomic(OUT/(label+\".MEMBERS.json\"),rows)\n    return {\"original_folder\":str(folder),\"archive\":label,\"regular_files_full_bytes\":True,\n            \"symlink_targets_retained_as_metadata\":True,\"special_nodes_retained_as_metadata\":True,\n            \"members\":len(rows)}\n\nGROUPS = [\n    (\"original_consumers\", [\"tests.test_hia_agent_stdio\",\"tests.test_hia_agent_snapshot_native\",\"tests.test_hia_agent_snapshot_json_native\",\"tests.test_hia_core_json_cli\",\"tests.test_hia_program_selfhost.SelfhostBuildNativeTests\",\"tests.test_hia_core_json_frontend_native.CoreJsonFrontendHiaNativeTests\",\"tests.test_hia_agent_selfhost_producer\",\"tests.test_hia_agent_selfhost_shared\",\"tests.test_hia_elf_linker\",\"tests.test_hia_agent_identity_native\",\"tests.test_hia_agent_slice_native\",\"tests.test_hia_agent_installed_resources\",\"tests.test_hia_native_child_limits\",\"tests.test_hia_native_seccomp\",\"tests.test_hia_native_side_effects\",\"tests.test_hia_native_cleanup\",\"tests.test_hia_native_mapping_identity\",\"tests.test_hia_agent_runner_sealed\",\"tests.test_hia_native_startup_isolation\",\"tests.test_hia_json_preflight_native\",\"tests.test_hia_selfhost_emitter_words\",\"tests.test_hia_selfhost_literal_codegen\",\"tests.test_hia_host_region\",\"tests.test_hia_host_region_admission_transaction\",\"tests.test_hia_host_region_borrow_admission\",\"tests.test_hia_host_region_borrow_rollback_receipt\",\"tests.test_hia_host_region_completed_pin_retirement\",\"tests.test_hia_host_region_finalization_receipt\",\"tests.test_hia_host_region_job_identity\",\"tests.test_hia_host_region_lease_authority\",\"tests.test_hia_host_region_lease_identity_collision\",\"tests.test_hia_host_region_lease_mprotect_receipt\",\"tests.test_hia_host_region_lease_token_revocation\",\"tests.test_hia_host_region_owner_registry_identity\",\"tests.test_hia_host_region_owner_retirement\",\"tests.test_hia_host_region_prestart_admission\",\"tests.test_hia_host_region_prestart_pin_release_receipt\",\"tests.test_hia_host_region_prestart_retirement_receipt\",\"tests.test_hia_host_region_public_release_receipt\",\"tests.test_hia_host_region_quarantine_receipt\",\"tests.test_hia_host_region_race\",\"tests.test_hia_host_region_recovery_mprotect_receipt\",\"tests.test_hia_host_region_recovery_receipt\",\"tests.test_hia_host_region_recovery_snapshot\",\"tests.test_hia_host_region_recovery_zero_fault\",\"tests.test_hia_host_region_write_receipt\",\"tests.test_hia_agent_data_json_native\",\"tests.test_hia_agent_binary64_native\",\"tests.test_hia_agent_binary64_format_native\"]),\n    (\"publication_complete_module\", [\"tests.test_hia_artifact_publication_native\"]),\n    (\"descriptor_complete_module\", [\"tests.test_hia_artifact_delivery_descriptor\"]),\n]\nresult={\"schema\":\"hepta.audit.artifact-original-consumers.v1\",\"status\":\"FAIL\",\n        \"original_names\":GROUPS[0][1],\"groups\":[],\"started\":[],\"completed\":[],\n        \"errors\":[],\"failures\":[],\"skipped\":[],\"expected_failures\":[],\"unexpected_successes\":[],\n        \"ordinary_source_qualified\":False,\"release_qualified\":False,\n        \"original_consumer_aggregate_wall_budget_seconds\":None}\nclass Observe(unittest.TextTestResult):\n    def startTest(self,test):\n        result[\"started\"].append(test.id())\n        event({\"event\":\"start\",\"id\":test.id(),\"monotonic_ns\":time.monotonic_ns()})\n        super().startTest(test)\n    def stopTest(self,test):\n        super().stopTest(test)\n        result[\"completed\"].append(test.id())\n        event({\"event\":\"stop\",\"id\":test.id(),\"monotonic_ns\":time.monotonic_ns()})\n        if len(result[\"completed\"])%10==0: atomic(OUT/\"LIVE.json\",result)\n    def addError(self,test,err):\n        super().addError(test,err)\n        value={\"id\":test.id(),\"traceback\":self._exc_info_to_string(err,test)}\n        result[\"errors\"].append(value);event({\"event\":\"error\",**value})\n        atomic(OUT/\"LIVE.json\",result)\n    def addFailure(self,test,err):\n        super().addFailure(test,err)\n        value={\"id\":test.id(),\"traceback\":self._exc_info_to_string(err,test)}\n        result[\"failures\"].append(value);event({\"event\":\"failure\",**value})\n        atomic(OUT/\"LIVE.json\",result)\n    def addSkip(self,test,reason):\n        super().addSkip(test,reason);result[\"skipped\"].append({\"id\":test.id(),\"reason\":reason})\n    def addExpectedFailure(self,test,err):\n        super().addExpectedFailure(test,err)\n        result[\"expected_failures\"].append({\"id\":test.id(),\"traceback\":self._exc_info_to_string(err,test)})\n    def addUnexpectedSuccess(self,test):\n        super().addUnexpectedSuccess(test);result[\"unexpected_successes\"].append(test.id())\noriginal_setup=original_teardown=kernel=None\ntry:\n    cold=json.loads(COLD.read_bytes())\n    require(cold[\"status\"]==\"COLD_SELFHOST_REPLAY_PASS\" and all(cold[\"checks\"].values()),\"actual same-source cold required\")\n    for key in (\"HEPTA_HIA_AGENT_STDIO_COLD_REPORT\",\"HEPTA_HIA_SOURCE_BUILD_COLD_REPORT\",\n                \"HEPTA_HIA_NOMINAL_JSON_COLD_REPORT\"):\n        os.environ[key]=str(COLD)\n    require(\"HEPTA_HIA_ARTIFACT_PUBLICATION_COLD_REPORT\" not in os.environ,\n            \"original consumer environment must retain its original three cold selections\")\n    os.environ[\"HEPTA_HIA_LITERAL_CODEGEN_EVIDENCE\"]=str(OUT/\"literal-codegen\")\n    import tests.test_hia_artifact_publication_native as publication\n    kernel=publication.ArtifactPublicationKernelTests\n    original_setup=kernel.setUpClass.__func__\n    original_teardown=kernel.tearDownClass.__func__\n    @classmethod\n    def observed_setup(cls):\n        try:\n            original_setup(cls)\n        except BaseException:\n            try:\n                if hasattr(cls,\"folder\") and Path(cls.folder).is_dir():\n                    result[\"failed_kernel_setup_fixture\"]=capture_kernel(cls.folder)\n            finally:\n                if hasattr(cls,\"temporary\"):\n                    cls.temporary.cleanup()\n                    result[\"failed_kernel_setup_cleanup_called\"]=True\n                atomic(OUT/\"LIVE.json\",result)\n            raise\n    @classmethod\n    def observed_teardown(cls):\n        try:\n            result[\"kernel_fixture\"]=capture_kernel(cls.folder)\n        finally:\n            try:\n                original_teardown(cls)\n            finally:\n                result[\"original_kernel_teardown_called\"]=True\n                atomic(OUT/\"LIVE.json\",result)\n    kernel.setUpClass=observed_setup\n    kernel.tearDownClass=observed_teardown\n    discoveries=[]\n    suites=[]\n    for label,names in GROUPS:\n        loader=unittest.TestLoader()\n        suite=loader.loadTestsFromNames(names)\n        discovery={\"label\":label,\"names\":names,\"count\":suite.countTestCases(),\n                   \"ids\":ids(suite),\"loader_errors\":list(loader.errors)}\n        discoveries.append(discovery);suites.append(suite)\n    atomic(OUT/\"DISCOVERY.json\",discoveries)\n    for discovery,suite in zip(discoveries,suites,strict=True):\n        if discovery[\"label\"]==\"publication_complete_module\":\n            os.environ[\"HEPTA_HIA_ARTIFACT_PUBLICATION_COLD_REPORT\"]=str(COLD)\n        started=time.monotonic_ns()\n        observed=unittest.TextTestRunner(verbosity=2,resultclass=Observe).run(suite)\n        complete=discovery[\"count\"]>0 and observed.testsRun==discovery[\"count\"]\n        clean=not(observed.errors or observed.failures or observed.skipped or\n                  observed.expectedFailures or observed.unexpectedSuccesses)\n        row={**discovery,\"tests_run\":observed.testsRun,\"elapsed_ns\":time.monotonic_ns()-started,\n             \"complete\":complete,\"clean\":clean,\"was_successful\":observed.wasSuccessful()}\n        result[\"groups\"].append(row);atomic(OUT/\"LIVE.json\",result)\n    discovered=[name for group in discoveries for name in group[\"ids\"]]\n    result[\"discovered\"]=discovered\n    result[\"tests_run\"]=sum(row[\"tests_run\"] for row in result[\"groups\"])\n    good=all(row[\"complete\"] and row[\"clean\"] and row[\"was_successful\"] and not row[\"loader_errors\"]\n             for row in result[\"groups\"])\n    require(good and result[\"started\"]==result[\"completed\"]==discovered,\n            \"full natural discovery/start/completion or original consumer controls failed\")\n    result[\"status\"]=\"PASS_COMPLETE_ORIGINAL_CONSUMERS_AND_PIN_CONTROLS\"\nexcept BaseException as error:\n    result.update(error=repr(error),traceback=traceback.format_exc())\n    traceback.print_exc()\nfinally:\n    if kernel is not None and original_setup is not None:\n        kernel.setUpClass=classmethod(original_setup)\n        kernel.tearDownClass=classmethod(original_teardown)\n    atomic(OUT/\"TEST_RESULT.json\",result)\nprint(json.dumps(result,sort_keys=True),flush=True)\nraise SystemExit(0 if result[\"status\"]==\"PASS_COMPLETE_ORIGINAL_CONSUMERS_AND_PIN_CONTROLS\" else 1)\n"
METADATA="from __future__ import annotations\nimport copy, hashlib, json, os, stat, subprocess, sys, time, traceback\nfrom pathlib import Path\nROOT, OUT, INPUT_PATH = (Path(x).resolve(strict=True) for x in sys.argv[1:4])\nSTART=time.monotonic_ns()\nINPUT=json.loads(INPUT_PATH.read_bytes())\ndef require(value,message):\n    if not value: raise ValueError(message)\ndef digest(raw): return hashlib.sha256(raw).hexdigest()\ndef wire(value): return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+\"\\n\").encode()\ndef create(path,raw):\n    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)\n    with os.fdopen(fd,\"wb\") as stream:\n        require(stream.write(raw)==len(raw),\"short metadata evidence write\")\n        stream.flush();os.fsync(stream.fileno())\ndef pin(raw): return {\"bytes\":len(raw),\"sha256\":digest(raw)}\ndef native9(st):\n    return [st.st_dev,st.st_ino,st.st_mode,st.st_uid,st.st_gid,st.st_nlink,st.st_size,st.st_mtime_ns,st.st_ctime_ns]\ndef snapshot():\n    rows={}\n    def walk(folder):\n        for item in sorted(os.scandir(folder),key=lambda x:x.name):\n            if folder==ROOT and item.name==\".git\": continue\n            path=Path(item.path);a=path.lstat()\n            if stat.S_ISDIR(a.st_mode): walk(path);continue\n            require(stat.S_ISREG(a.st_mode) and a.st_nlink==1,\"ordinary single-link source required\")\n            fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\n            try:\n                require(native9(os.fstat(fd))==native9(a),\"source open identity differs\")\n                with os.fdopen(fd,\"rb\",closefd=False) as stream: raw=stream.read()\n                require(native9(os.fstat(fd))==native9(a)==native9(path.lstat()),\"source changed during read\")\n            finally: os.close(fd)\n            rows[path.relative_to(ROOT).as_posix()]={\"pin\":pin(raw),\"native9\":native9(a)}\n    walk(ROOT);return rows\ndef normalize(v):\n    if type(v) is bool: return int(v)\n    if type(v) is dict: return {k:normalize(x) for k,x in v.items()}\n    if type(v) is list: return [normalize(x) for x in v]\n    return v\nreport={\"schema\":\"hepta.audit.artifact-component-metadata-replay.v1\",\"status\":\"FAIL\",\n        \"original110_status\":\"QUALIFICATION_TIMEOUT\",\"source_author_complete_gate_qualified\":False,\n        \"ordinary_source_qualified\":False,\"native_calls\":0,\"release_qualified\":False,\n        \"records\":[],\"closure_errors\":[]}\nbefore=after=None\ntry:\n    require(not any(n==\"tools\" or n.startswith(\"tools.\") or n==\"hepta\" or n.startswith(\"hepta.\") for n in sys.modules),\n            \"candidate packages must not be preloaded\")\n    before=snapshot();create(OUT/\"SOURCE_BEFORE.json\",wire(before))\n    require(len(before)==7197,\"complete fixed57 component source domain required\")\n    sys.path.insert(0,str(ROOT))\n    from tools import refresh_hia_derived as maintenance\n    from tools import hia_selfhost_contract as contract\n    from tools import qualify_hia_mcp_author_closure as mcp\n    from tools import generate_hia_language_registry as registry\n    from tools import generate_hia_current_release_inventory as inventory\n    from tools import generate_hia_current_native_source_authority as authority\n    all_commands=[[label,list(args)] for label,args in maintenance.maintenance_commands()]\n    require(all_commands==INPUT[\"original_maintenance_commands\"] and len(all_commands)==110,\n            \"all original110 commands and ordered full argv differ\")\n    labels=INPUT[\"metadata_original_labels\"]\n    selected=[row for row in all_commands if row[0] in labels]\n    require([row[0] for row in selected]==labels and len(selected)==5,\"explicit original metadata subset differs\")\n    allowed=set(maintenance.DERIVED_DOCUMENTS)\n    require(not allowed.intersection(p[\"path\"] for p in INPUT[\"patches\"]),\"metadata cannot rewrite primary repairs\")\n    report[\"original_commands\"]=all_commands\n    report[\"selected_commands\"]=selected\n    report[\"allowed_metadata_outputs\"]=sorted(allowed)\n    environment=maintenance.author_environment(ROOT)\n    for index,(label,args) in enumerate(selected):\n        folder=OUT/(\"command-\"+str(index));folder.mkdir(mode=0o700)\n        command=[sys.executable,\"-B\",*args]\n        request={\"label\":label,\"command\":command,\"cwd\":str(ROOT),\"environment\":environment,\n                 \"started_ns\":time.monotonic_ns()}\n        create(folder/\"REQUEST.json\",wire(request))\n        completed=subprocess.run(command,cwd=ROOT,env=environment,stdout=subprocess.PIPE,\n                                 stderr=subprocess.PIPE,check=False)\n        create(folder/\"stdout.bin\",completed.stdout);create(folder/\"stderr.bin\",completed.stderr)\n        row={**request,\"finished_ns\":time.monotonic_ns(),\"returncode\":completed.returncode,\n             \"stdout\":pin(completed.stdout),\"stderr\":pin(completed.stderr)}\n        create(folder/\"RESULT.json\",wire(row));report[\"records\"].append(row)\n        require(type(completed.returncode) is int and completed.returncode==0,\n                \"original metadata author failed: \"+label)\n    after=snapshot()\n    require(set(after)==set(before),\"metadata changed complete source membership\")\n    changed=[]\n    for name,row in before.items():\n        if name in allowed:\n            if after[name][\"pin\"]!=row[\"pin\"]: changed.append(name)\n        else: require(after[name]==row,\"metadata changed a non-declared source: \"+name)\n    support=contract.support_contract(ROOT)\n    require((ROOT/contract.CONTRACT_PATH).read_bytes()==\n            (json.dumps(support,indent=2,sort_keys=True)+\"\\n\").encode(),\n            \"complete support contract was not regenerated from actual source\")\n    paths=inventory.checked_paths(tuple(sorted((*contract._source_paths(ROOT),contract.CONTRACT_PATH))))\n    require(set(support[\"source_identity\"][\"files\"])==set(paths)-{contract.CONTRACT_PATH},\n            \"support complete source domain differs\")\n    for name,expected in support[\"source_identity\"][\"files\"].items():\n        require(after[name][\"pin\"][\"sha256\"]==expected,\"actual metadata source hash differs: \"+name)\n    require((ROOT/mcp.MANIFEST).read_bytes()==mcp.encoded(mcp.build_manifest(ROOT)),\n            \"complete current MCP source manifest differs after metadata replay\")\n    for name,text in registry.outputs().items():\n        require((ROOT/name).read_bytes()==text.encode(),\"current registry projection differs: \"+name)\n    metadata=copy.deepcopy(support);del metadata[\"source_identity\"][\"files\"]\n    metadata_raw=json.dumps(normalize(metadata),sort_keys=True,separators=(\",\",\":\"),\n                            ensure_ascii=False,allow_nan=False).encode()\n    table=inventory.path_table(paths)\n    require(pin(metadata_raw)==INPUT[\"generation_metadata\"]\n            and pin(table)==INPUT[\"generation_path_table\"],\n            \"semantic metadata or full path table changed from actual R4 generation\")\n    require((ROOT/\"docs/HIA_NATIVE_SOURCE_AUTHORITY.json\").read_bytes()==authority.document(paths),\n            \"complete current native authority differs\")\n    for name,expected in INPUT[\"generation_slots\"].items():\n        require(after[name][\"pin\"]==expected,\"actual R4 generated construction slot changed\")\n    require(len(paths)==INPUT[\"cold_source_count\"],\"actual cold source domain changed\")\n    create(OUT/\"SOURCE_AFTER.json\",wire(after))\n    create(OUT/\"METADATA.json\",metadata_raw);create(OUT/\"PATH_TABLE.bin\",table)\n    report.update(status=\"PASS_EXPLICIT_METADATA_SUBSET_ONLY\",changed=sorted(changed),\n                  source_count=len(paths),metadata=pin(metadata_raw),path_table=pin(table),\n                  original110_rerun=False,metadata_author_count=5)\nexcept BaseException as error:\n    report.update(error=repr(error),traceback=traceback.format_exc());traceback.print_exc()\nfinally:\n    if before is not None:\n        try:\n            current=snapshot()\n            if after is not None: require(current==after,\"metadata source changed after final verification\")\n            else: create(OUT/\"SOURCE_FAILED_AFTER.json\",wire(current))\n        except BaseException as error: report[\"closure_errors\"].append(repr(error))\n    report[\"elapsed_ns\"]=time.monotonic_ns()-START\n    if report[\"elapsed_ns\"]>180_000_000_000: report[\"closure_errors\"].append(\"original metadata owner180 elapsed\")\n    if report[\"closure_errors\"]: report[\"status\"]=\"FAIL\"\n    create(OUT/\"REPORT.json\",wire(report))\nprint(json.dumps(report,sort_keys=True),flush=True)\nraise SystemExit(0 if report[\"status\"]==\"PASS_EXPLICIT_METADATA_SUBSET_ONLY\" else 1)\n"

def source_physical(rows):
    result={}
    for row in rows:
        path=ROOT/row["path"];s=path.lstat()
        require(stat.S_ISREG(s.st_mode) and s.st_nlink==1,"ordinary single-link source required")
        result[row["path"]]=(s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
    return result

def reconstruct_bounded_component_source(prior_folder):
    held={}
    for name,spec in INPUT["source_evidence"].items():
        require(Path(name).as_posix()==name and not Path(name).is_absolute() and ".." not in Path(name).parts,
                "safe explicit retained evidence member required")
        path=prior_folder/name;a=path.lstat()
        require(stat.S_ISREG(a.st_mode) and a.st_nlink==1,"ordinary retained artifact member required")
        raw=path.read_bytes();b=path.lstat()
        require((a.st_dev,a.st_ino,a.st_mode,a.st_uid,a.st_gid,a.st_nlink,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==
                (b.st_dev,b.st_ino,b.st_mode,b.st_uid,b.st_gid,b.st_nlink,b.st_size,b.st_mtime_ns,b.st_ctime_ns)
                and len(raw)==spec["bytes"] and digest(raw)==spec["sha256"],
                "complete original R4 evidence differs: "+name)
        held[name]=raw
    prior=json.loads(held["REPORT.json"]);prior_input=json.loads(held["INPUT.json"])
    require(prior["schema"]=="hepta.audit.hosted-artifact-four-fix-source-generation.v1"
            and prior["status"]=="FAIL" and prior["closure_errors"]==[]
            and prior["original_91009_wrapper_replayed"] is False
            and prior["native_v2_profile_selected"] is False
            and prior["budgets"]=={"authors_owner_seconds":180,"generation_owner_seconds":180,
                                  "cleanup_seconds":3,"whole_seconds":570}
            and prior["whole_elapsed_ns"]<=570_000_000_000
            and prior_input["patches"]==INPUT["patches"]
            and prior["validation_checkout"]["commit"]=="4cdd3123447132ee3d8dcd7cc656deea630495c3",
            "exact R4 failure must remain an explicit failed prerequisite")
    for label in ("generation-owner","authors-owner"):
        receipt=json.loads(held[label+"/owner.json"]);request=json.loads(held[label+"/owner.json.request.json"])
        returned=json.loads(held[label+"/RETURNED.json"])
        require(set(returned)==set(receipt)|{"receipt_sha256","supervisor_returncode"}
                and all(returned[k]==v for k,v in receipt.items())
                and returned==prior["phases"][label]["returned"]
                and returned["receipt_sha256"]==digest(held[label+"/owner.json"])
                and receipt["request_sha256"]==digest(held[label+"/owner.json.request.json"]),
                "full retained R4 raw receipt/request/returned relationship differs")
        require(request["qualification_seconds"]==180 and request["cleanup_seconds"]==3
                and request["deadline_ns"]-request["started_ns"]==180_000_000_000
                and request["command"]==prior["phases"][label]["command"]
                and request["parent_pid"]==receipt["parent_pid"]
                and receipt["implementation_sha256"]=="415fc329ce3feae64dc6d3dc10aa1863a992d7b6ac1e83bc0df6a4fbaf72ceea"
                and receipt["cleanup"]["complete"] is True
                and receipt["cleanup"]["observed_echild"] is True
                and receipt["cleanup"]["leader_reaped"] is True
                and receipt["cleanup"]["deadline_exceeded"] is False
                and receipt["cleanup"]["elapsed_ns"]<=3_000_000_000
                and receipt["cleanup"]["remaining_direct_children"]==[]
                and receipt["cleanup"]["errors"]==[],"retained original R4 custody/cleanup differs")
        if label=="generation-owner":
            require(receipt["status"]=="OWNED_PROCESS_COMPLETED" and receipt["timed_out"] is False
                    and type(receipt["returncode"]) is int and receipt["returncode"]==0
                    and returned["supervisor_returncode"]==0 and receipt["exit_observed_before_deadline"] is True,
                    "actual R4 generation must have completed")
        else:
            require(receipt["status"]=="QUALIFICATION_TIMEOUT" and receipt["timed_out"] is True
                    and type(receipt["returncode"]) is int and receipt["returncode"]==-9
                    and returned["supervisor_returncode"]==1 and receipt["exit_observed_before_deadline"] is False,
                    "original110 failure cannot be promoted to success")
    gen=json.loads(held["generation/REPORT.json"])
    golden=json.loads(held["generation/published-golden/REPORT.json"])
    candidate=json.loads(held["generation/candidate-generation/REPORT.json"])
    require(gen["status"]=="PASS_EXPLICIT_CURRENT_CONSTRUCTION_GENERATION"
            and golden["status"]=="PASS_EXACT_PUBLISHED_GENERATION"
            and candidate["status"]=="PASS_EXPLICIT_CURRENT_CONSTRUCTION_GENERATION"
            and golden["closure_errors"]==candidate["closure_errors"]==[]
            and golden["generated"]==candidate["generated"]==INPUT["generation_slots"]
            and golden["maintenance_commands"]==candidate["maintenance_commands"]==INPUT["original_maintenance_commands"]
            and golden["metadata"]==candidate["metadata"]==INPUT["generation_metadata"]
            and golden["path_table"]==candidate["path_table"]==INPUT["generation_path_table"],
            "complete published/candidate R4 generation relation differs")
    clone=subprocess.run(["git","clone","--no-hardlinks","--no-checkout",str(CHECKOUT),str(ROOT)],
        cwd=OUT,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
        timeout=min(120,budget()),check=False)
    create(E/"CLONE.stdout",clone.stdout);create(E/"CLONE.stderr",clone.stderr)
    require(clone.returncode==0,"independent full component source clone failed")
    git(ROOT,"-c","core.autocrlf=false","checkout","--detach",INPUT["base_commit"])
    require(git(ROOT,"rev-parse","HEAD^{tree}").decode().strip()==INPUT["base_tree"]
            and not (ROOT/".git/objects/info/alternates").exists()
            and git(ROOT,"status","--porcelain=v1","--untracked-files=all")==b"",
            "complete published base identity differs")
    base_rows=snapshot("SOURCE_BASE");base={r["path"]:r for r in base_rows}
    require(len(base_rows)==7197 and sum(r["bytes"] for r in base_rows)==293360988
            and all(r["git_blob"]==r["head_git_blob"] for r in base_rows),"full published57 rows differ")
    for patch in INPUT["patches"]:
        require(base[patch["path"]]==patch["before"],"complete primary preimage differs")
        raw=(CHECKOUT/patch["path"]).read_bytes()
        require(len(raw)==patch["bytes"] and digest(raw)==patch["sha256"]
                and hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==patch["blob"],
                "reviewed complete primary repair differs")
        with (ROOT/patch["path"]).open("wb") as stream:
            require(stream.write(raw)==len(raw),"short primary write");stream.flush();os.fsync(stream.fileno())
    for index,name in enumerate(golden["slots"]):
        raw=held["generation/published-golden/OUTPUT_"+str(index)+".bin"]
        require(raw==held["generation/candidate-generation/OUTPUT_"+str(index)+".bin"]==(ROOT/name).read_bytes(),
                "actual R4 complete generated slot must equal published source")
    rows=snapshot("SOURCE_COMPONENT_RECONSTRUCTED")
    require(rows==json.loads(held["SOURCE_FAILED_AFTER.json"]),
            "all7197 actual R4 source rows must be reproduced exactly")
    for name,raw in held.items():
        target=E/"source-prerequisite"/name;target.parent.mkdir(mode=0o700,parents=True,exist_ok=True);create(target,raw)
    report["retained_original110"]={"status":"QUALIFICATION_TIMEOUT","source_gate_complete":False,
        "run_id":INPUT["source_run_id"],"report":INPUT["source_evidence"]["REPORT.json"],
        "generation_completed":True,"ordinary_source_qualification_inherited":False,
        "historical_parent_pid_used_only_for_internal_record_consistency":True}
    return base_rows,rows

def run_original_metadata_subset():
    from tools.hia_selfhost_process_owner import run_owned
    folder=E/"metadata-owner";folder.mkdir(mode=0o700)
    output=E/"metadata";output.mkdir(mode=0o700)
    command=[sys.executable,"-I","-B",str(E/"METADATA.py"),str(ROOT),str(output),str(E/"INPUT.json")]
    environment={k:os.environ[k] for k in ("HOME","PATH","LANG","LC_ALL","TZ","CLANG","HEPTA_CLANG","HEPTA_TEST_CLANG") if k in os.environ}
    require(environment.get("HOME")==os.environ["HOME"] and Path(environment["HOME"]).is_absolute(),
            "actual inherited HOME required")
    environment.update(PYTHONDONTWRITEBYTECODE="1",PYTHONHASHSEED="0",TMPDIR=str(TEMP))
    require(budget()>183,"remaining observation envelope must contain original metadata180+3")
    returned=run_owned(command,cwd=ROOT,env=environment,qualification_seconds=180,cleanup_seconds=3,
        receipt_path=folder/"owner.json",stdout_path=folder/"stdout.bin",stderr_path=folder/"stderr.bin")
    create(folder/"RETURNED.json",wire(returned))
    report["phases"]["metadata-owner"]={"command":command,"returned":returned}
    report["phases"]["metadata-owner"]["admission"]=admit_owner(folder,returned,command,environment,180,os.getpid())
    value=json.loads((output/"REPORT.json").read_bytes())
    require(value["status"]=="PASS_EXPLICIT_METADATA_SUBSET_ONLY" and value["closure_errors"]==[]
            and value["metadata_author_count"]==5 and value["original110_rerun"] is False
            and value["source_author_complete_gate_qualified"] is False
            and value["selected_commands"]==[x for x in INPUT["original_maintenance_commands"]
                                            if x[0] in INPUT["metadata_original_labels"]]
            and all(type(r["returncode"]) is int and r["returncode"]==0 for r in value["records"]),
            "original explicit metadata subset did not close")
    report["metadata_subset"]={"report":pin(output/"REPORT.json"),"changed":value["changed"],
        "source_author_complete_gate_qualified":False,"author_count":5}
    return value

def freeze_component_source(base_rows,component_rows,metadata):
    before={r["path"]:r for r in component_rows}
    final_pre=snapshot("SOURCE_AFTER_METADATA")
    changed={r["path"] for r in final_pre if r!=before[r["path"]]}
    require(changed==set(metadata["changed"]) and changed<=set(metadata["allowed_metadata_outputs"]),
            "actual metadata-only publication delta differs")
    for patch in INPUT["patches"]:
        row=next(r for r in final_pre if r["path"]==patch["path"])
        require(row["bytes"]==patch["bytes"] and row["sha256"]==patch["sha256"]
                and row["git_blob"]==patch["blob"],"metadata changed a reviewed primary repair")
    git(ROOT,"add","--all");tree=git(ROOT,"write-tree").decode().strip()
    environment=dict(os.environ);environment.update(
        GIT_AUTHOR_NAME="Hepta bounded component observation",GIT_AUTHOR_EMAIL="components@hepta.invalid",
        GIT_COMMITTER_NAME="Hepta bounded component observation",GIT_COMMITTER_EMAIL="components@hepta.invalid")
    commit=git(ROOT,"commit-tree",tree,"-p",INPUT["base_commit"],environment=environment,
        data=b"Unpublished artifact component source; original110 remains failed\n").decode().strip()
    git(ROOT,"checkout","--detach",commit)
    frozen=snapshot("SOURCE_FROZEN")
    require(semantic_rows(frozen)==semantic_rows(final_pre)
            and all(r["git_blob"]==r["head_git_blob"] for r in frozen)
            and git(ROOT,"status","--porcelain=v1","--untracked-files=all")==b"",
            "actual component commit and full source identity differ")
    create(E/"COMPONENT_COMMIT.raw",git(ROOT,"cat-file","commit",commit))
    final_map={r["path"]:{k:r[k] for k in ("mode","bytes","sha256","git_blob")} for r in frozen}
    base_map={r["path"]:{k:r[k] for k in ("mode","bytes","sha256","git_blob")} for r in base_rows}
    delta={n:{"before":base_map[n],"after":r} for n,r in final_map.items() if r!=base_map[n]}
    require(set(delta)==set(metadata["changed"])|{p["path"] for p in INPUT["patches"]},
            "exact four primary plus observed metadata source delta required")
    create(E/"COMPONENT_SOURCE_ROWS.json",wire(final_map));create(E/"COMPONENT_DELTA.json",wire(delta))
    with zipfile.ZipFile(E/"COMPONENT_PAYLOAD.zip","x",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name in sorted(delta):
            z.writestr("payload/"+name,(ROOT/name).read_bytes())
            z.writestr("before/"+name,git(ROOT,"show",INPUT["base_commit"]+":"+name))
        z.writestr("COMPONENT_SOURCE_ROWS.json",wire(final_map));z.writestr("COMPONENT_DELTA.json",wire(delta))
    report["frozen_source"]={"commit":commit,"tree":tree,"parents":[INPUT["base_commit"]],"root":str(ROOT),
        "files":len(frozen),"bytes":sum(r["bytes"] for r in frozen),"rows":pin(E/"COMPONENT_SOURCE_ROWS.json"),
        "payload":pin(E/"COMPONENT_PAYLOAD.zip"),"original110_status":"QUALIFICATION_TIMEOUT",
        "ordinary_source_qualified":False,"source_author_complete_gate_qualified":False}
    return frozen
def observation_transport(label, command, seconds, *, inner_owner_seconds=None):
    """A new finite observation envelope; all original nested owner limits remain unchanged."""
    import ctypes
    import signal
    folder=E/label
    folder.mkdir(mode=0o700)
    environment={"PATH":os.environ["PATH"],"HOME":os.environ["HOME"],"LANG":"C","LC_ALL":"C",
                 "TZ":"UTC","GIT_OPTIONAL_LOCKS":"0","PYTHONDONTWRITEBYTECODE":"1",
                 "TMPDIR":str(TEMP),"TEMP":str(TEMP),"TMP":str(TEMP)}
    for key in ("CLANG","HEPTA_CLANG","HEPTA_TEST_CLANG"):
        if key in os.environ: environment[key]=os.environ[key]
    require(type(seconds) is int and seconds in (300,900) and budget() >= seconds+3,
            "complete declared observation and cleanup window required")
    request={"schema":"hepta.audit.hosted-artifact-consumer-observation-request.v1","command":command,
             "cwd":str(ROOT),"environment":environment,"observation_seconds":seconds,
             "cleanup_seconds":3,"parent_pid":os.getpid(),
             "production_owner_api_modified":False,"project_inner_owner_seconds":inner_owner_seconds,
             "original_consumer_aggregate_wall_budget_seconds":None}
    raw=wire(request);create(folder/"request.json",raw)
    receipt={"schema":"hepta.audit.hosted-artifact-consumer-observation.v1","status":"FAIL",
             "request_sha256":digest(raw),"observation_seconds":seconds,"cleanup_seconds":3,
             "qualification_granted":False,"production_owner_api_modified":False,
             "parent_pid":os.getpid(),"child_pid":None,"returncode":None,"timed_out":False,
             "interrupted_signals":[],"cleanup":{}}
    libc=ctypes.CDLL(None,use_errno=True)
    previous_subreaper=ctypes.c_int()
    require(libc.prctl(37,ctypes.byref(previous_subreaper),0,0,0)==0,
            "read current isolated supervisor subreaper state")
    process=None;old_handlers={};subreaper_changed=False
    def interrupted(number,frame):
        receipt["interrupted_signals"].append(number)
        raise RuntimeError("component observation interrupted")
    def child_rows():
        children=Path("/proc/self/task")/str(os.getpid())/"children"
        pids=[int(value) for value in children.read_text().split()]
        rows=[]
        for pid in pids:
            try:
                raw_stat=Path("/proc")/str(pid)/"stat"
                value=raw_stat.read_text()
                fields=value[value.rfind(")")+2:].split()
                require(int(fields[1])==os.getpid(),"only direct/adopted task children may be observed")
                rows.append({"pid":pid,"ppid":int(fields[1]),"start_ticks":int(fields[19])})
            except FileNotFoundError: pass
        return rows
    def cleanup():
        began=time.monotonic_ns();end=began+3_000_000_000
        record={"started_ns":began,"complete":False,"observed_echild":False,
                "events":[],"errors":[],"remaining_direct_children":[]}
        while time.monotonic_ns()<end:
            try:
                current=child_rows()
                for row in current:
                    descriptor=None
                    try:
                        descriptor=os.pidfd_open(row["pid"],0)
                        again={item["pid"]:item for item in child_rows()}
                        if row["pid"] not in again: continue
                        require(again[row["pid"]]==row,"task child identity changed before pidfd signal")
                        signal.pidfd_send_signal(descriptor,signal.SIGKILL,None,0)
                        record["events"].append({"kind":"pidfd_sigkill",**row})
                    except ProcessLookupError: pass
                    finally:
                        if descriptor is not None: os.close(descriptor)
                while True:
                    try: pid,status=os.waitpid(-1,os.WNOHANG)
                    except ChildProcessError:
                        record["observed_echild"]=True
                        break
                    if pid==0: break
                    code=os.waitstatus_to_exitcode(status)
                    record["events"].append({"kind":"reaped","pid":pid,"returncode":code})
                    if process is not None and pid==process.pid: process.returncode=code
                if record["observed_echild"]:
                    record["remaining_direct_children"]=child_rows()
                    if not record["remaining_direct_children"]:
                        record["complete"]=True
                        break
                time.sleep(0.002)
            except BaseException as error:
                record["errors"].append(repr(error))
                break
        record["remaining_direct_children"]=child_rows()
        record["elapsed_ns"]=time.monotonic_ns()-began
        record["deadline_exceeded"]=record["elapsed_ns"]>3_000_000_000
        record["complete"]=bool(record["complete"] and not record["errors"]
                                and not record["remaining_direct_children"]
                                and not record["deadline_exceeded"])
        return record
    streams=[]
    try:
        try: os.waitpid(-1,os.WNOHANG)
        except ChildProcessError: pass
        else: raise ValueError("isolated component observation must start with ECHILD")
        require(libc.prctl(36,1,0,0,0)==0,"enable isolated transport subreaper")
        subreaper_changed=True
        for number in (signal.SIGTERM,signal.SIGINT):
            old_handlers[number]=signal.signal(number,interrupted)
        for name in ("stdout.bin","stderr.bin"):
            descriptor=os.open(folder/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
            streams.append(os.fdopen(descriptor,"wb"))
        receipt["started_ns"]=time.monotonic_ns()
        process=subprocess.Popen(command,cwd=ROOT,env=environment,stdin=subprocess.DEVNULL,
                                 stdout=streams[0],stderr=streams[1],start_new_session=True)
        receipt["child_pid"]=process.pid
        receipt["child_identity"]=[row for row in child_rows() if row["pid"]==process.pid]
        try:
            receipt["returncode"]=process.wait(timeout=seconds)
            receipt["finished_ns"]=time.monotonic_ns()
            require(receipt["finished_ns"]-receipt["started_ns"]<=seconds*1_000_000_000,
                    "component observation finished beyond its declared limit")
        except subprocess.TimeoutExpired:
            receipt["timed_out"]=True
            raise
        require(receipt["returncode"]==0,"observed original component command returned nonzero")
        receipt["status"]="TRANSPORT_COMPLETED"
    except BaseException as error:
        receipt.update(status="FAIL",error=repr(error),traceback=traceback.format_exc())
    finally:
        for number,handler in old_handlers.items(): signal.signal(number,handler)
        try:
            receipt["cleanup"]=cleanup()
        except BaseException as error:
            receipt["cleanup"]={"complete":False,"error":repr(error)}
        for stream in streams:
            try: stream.flush();os.fsync(stream.fileno())
            finally: stream.close()
        if subreaper_changed:
            restored=libc.prctl(36,previous_subreaper.value,0,0,0)==0
            receipt["original_subreaper_restored"]=restored
            if not restored: receipt["status"]="FAIL"
        if not receipt["cleanup"].get("complete") or receipt["interrupted_signals"]:
            receipt["status"]="FAIL"
        create(folder/"receipt.json",wire(receipt))
        report["phases"][label]={"request":pin(folder/"request.json"),
                                            "receipt":pin(folder/"receipt.json"),
                                            "stdout":pin(folder/"stdout.bin") if (folder/"stdout.bin").exists() else None,
                                            "stderr":pin(folder/"stderr.bin") if (folder/"stderr.bin").exists() else None,
                                            "value":receipt}
    require(receipt["status"]=="TRANSPORT_COMPLETED","bounded observation failed; inspect its complete original receipt")
    return receipt


report={"schema":"hepta.audit.hosted-artifact-original-consumers.v2","status":"FAIL",
        "budgets":INPUT["budgets"],"phases":{},"closure_errors":[],
        "original_consumer_aggregate_wall_budget_seconds":None,
        "new_observation_envelope_not_an_original_gate":True,
        "original110_status":"QUALIFICATION_TIMEOUT","source_author_complete_gate_qualified":False,
        "ordinary_source_qualified":False,"installation_qualified":False,"release_qualified":False}
final_rows=physical_before=tools_before=source_evidence_before=component_rows=None
create(E/"INPUT.json",wire(INPUT));create(E/"RUN.py",Path(__file__).read_bytes())
child_path=E/"CONSUMERS.py"
create(child_path,CHILD.encode())
create(E/"METADATA.py",METADATA.encode())
try:
    require(INPUT["ready"] is True and INPUT["source_author_complete_gate_qualified"] is False,
            "explicit failed110 component observation input required")
    require(os.environ.get("GITHUB_REF_NAME")==INPUT["branch"],"exact isolated validation branch required")
    head=git(CHECKOUT,"rev-parse","HEAD").decode().strip()
    require(head==os.environ["GITHUB_SHA"],"actual validation checkout differs")
    parents=git(CHECKOUT,"rev-list","--parents","-n","1","HEAD").decode().split()[1:]
    require(parents==[INPUT["validation_parent"]],"exact sole validation parent differs")
    report["validation_checkout"]={"commit":head,"parents":parents,
        "tree":git(CHECKOUT,"rev-parse","HEAD^{tree}").decode().strip()}
    prior_folder=Path(sys.argv[3]).resolve(strict=True)
    source_evidence_before={name:pin(prior_folder/name) for name in INPUT["source_evidence"]}
    base_rows,component_rows=reconstruct_bounded_component_source(prior_folder)
    sys.path.insert(0,str(ROOT))
    require(sys.version_info[:3]==(3,14,10),"original hosted Python version differs")
    tools_before=tool_snapshot()
    require(tools_before["packages"]==INPUT["required_versions"],"hosted package versions differ")
    report["hosted_tools"]=tools_before
    metadata=run_original_metadata_subset()
    final_rows=freeze_component_source(base_rows,component_rows,metadata)
    physical_before=source_physical(final_rows)
    final_table={r["path"]:r for r in final_rows}
    cold_path=E/"hia-cold.json"
    cold_transport=observation_transport("cold-transport",
        [sys.executable,"-I","-B",str(ROOT/"tools/replay_hia_selfhost_cold.py"),"--output",str(cold_path)],
        300,inner_owner_seconds=180)
    cold_raw=cold_path.read_bytes();cold=json.loads(cold_raw)
    require(cold["schema"]=="hepta.hia.selfhost-cold-replay.v1"
            and cold["status"]=="COLD_SELFHOST_REPLAY_PASS" and len(cold["checks"])==11
            and all(value is True for value in cold["checks"].values())
            and cold["qualification_wall_limit_seconds"]==180 and cold["cleanup_wall_limit_seconds"]==3,
            "same-source original cold schema/checks/limits differ")
    cold_folder=cold_path.with_suffix(".cold")
    report["cold"]={"report":pin(cold_path),"owner":admit_owner(cold_folder,cold["process_owner"],
        qualification=180,receipt_name="process-owner.json")}
    request=json.loads((cold_folder/"process-owner.json.request.json").read_bytes())
    inner_request=json.loads((cold_folder/"request.json").read_bytes())
    require(request["parent_pid"]==cold_transport["child_pid"]
            and request["command"]==inner_request["command"]
            and request["cwd"]==inner_request["new_home"]
            and request["env"]["HOME"]==inner_request["new_home"],
            "actual transport/inner cold owner parent, command or isolation differs")
    support=json.loads((ROOT/"docs/HIA_SELFHOST_CORE_SUPPORT.json").read_bytes())
    names=set(support["source_identity"]["files"])|{"docs/HIA_SELFHOST_CORE_SUPPORT.json"}
    require(set(cold["source_manifest"])==names and len(names)==INPUT["cold_source_count"]
            and all(final_table[name]["sha256"]==value for name,value in cold["source_manifest"].items()),
            "complete same-source cold domain differs from actual generated source")
    nested_path=Path(cold["nested_report"]);nested_raw=nested_path.read_bytes()
    require(digest(nested_raw)==cold["nested_report_sha256"],"complete nested cold report differs")
    nested=json.loads(nested_raw)
    require(nested["status"]=="SELF_HOSTED_FIXED_CORE_PASS" and len(nested["checks"])==5157
            and all(value is True for value in nested["checks"].values()),
            "complete original nested qualification did not pass")
    produced=nested["generations"][-1];compiler=Path(produced["produced_image"])
    b3=compiler.read_bytes()
    require(digest(b3)==produced["produced_sha256"]==INPUT["b3_sha256"]
            and len(b3)==INPUT["b3_bytes"],"complete actual B3 bytes differ")
    create(E/"B3.image.bin",b3)
    report["cold"].update(nested_report=pin(nested_path),checks=11,nested_checks=5157,
                         source_manifest_entries=len(names),compiler=pin(compiler),
                         compiler_readback=pin(E/"B3.image.bin"))
    require(snapshot("SOURCE_AFTER_COLD")==final_rows and source_physical(final_rows)==physical_before,
            "same source changed during cold qualification")
    observation_transport("consumer-observation",[sys.executable,"-I","-B",str(child_path),
        str(ROOT),str(E/"consumers"),str(cold_path)],900,inner_owner_seconds=None)
    result=json.loads((E/"consumers/TEST_RESULT.json").read_bytes())
    require(result["status"]=="PASS_COMPLETE_ORIGINAL_CONSUMERS_AND_PIN_CONTROLS"
            and result["started"]==result["completed"]==result["discovered"]
            and result.get("original_kernel_teardown_called") is True
            and all(row["complete"] and row["clean"] and row["was_successful"]
                    and not row["loader_errors"] for row in result["groups"]),
            "all natural original consumer methods did not close")
    require([[r["label"],r["names"]] for r in result["groups"]]==INPUT["consumer_groups"],
            "complete original names and additional control groups differ")
    require(result["groups"][1]["count"]==19 and result["groups"][2]["count"]==6,
            "complete actual publication19 and descriptor6 controls required")
    require(cold_path.read_bytes()==cold_raw and nested_path.read_bytes()==nested_raw
            and compiler.read_bytes()==b3,"same-source cold or B3 changed during consumers")
    report.update(status="PASS_COMPLETE_ORIGINAL_CONSUMER_OBSERVATION",
        tests_run=result["tests_run"],groups=[{k:r[k] for k in ("label","count","tests_run","elapsed_ns","complete","clean")}
                                           for r in result["groups"]])

except BaseException as error:
    report.update(status="FAIL",error=repr(error),traceback=traceback.format_exc())
    traceback.print_exc()
finally:
    if (E/"consumers/TEST_RESULT.json").is_file():
        report["test_result"]=pin(E/"consumers/TEST_RESULT.json")
    if final_rows is not None:
        try:
            require(snapshot("SOURCE_AFTER")==final_rows
                    and source_physical(final_rows)==physical_before
                    and git(ROOT,"status","--porcelain=v1","--untracked-files=all")==b"",
                    "full frozen source bytes, native9, Git or directory domain changed")
        except BaseException as error: report["closure_errors"].append("source: "+repr(error))
    elif component_rows is not None:
        try: snapshot("SOURCE_COMPONENT_FAILED_AFTER")
        except BaseException as error: report["closure_errors"].append("failed component readback: "+repr(error))
    if source_evidence_before is not None:
        try:
            require({name:pin(prior_folder/name) for name in INPUT["source_evidence"]}==source_evidence_before,
                    "complete original source observation inputs changed")
        except BaseException as error: report["closure_errors"].append("prerequisites: "+repr(error))
    if tools_before is not None:
        try: require(tool_snapshot()==tools_before,"hosted tool bytes or versions changed")
        except BaseException as error: report["closure_errors"].append("tools: "+repr(error))
    report["whole_elapsed_ns"]=time.monotonic_ns()-START
    if report["whole_elapsed_ns"]>1200_000_000_000:
        report["closure_errors"].append("new finite observation1200 elapsed")
    if report["closure_errors"]: report["status"]="FAIL"
    create(E/"REPORT.json",wire(report))
files=sorted(path for path in E.rglob("*") if path.is_file() and not path.is_symlink())
members=[{**pin(path),"relative_path":path.relative_to(E).as_posix()} for path in files]
create(E/"FULL_MEMBERS.json",wire(members))
compact=[]
for path in files:
    rel=path.relative_to(E).as_posix()
    if rel.startswith("SOURCE_") and rel!="SOURCE_FROZEN.json": continue
    if rel.startswith("hia-cold.cold/") and path.name not in {
        "request.json","process-owner.json","process-owner.json.request.json",
        "process-owner.json.stdout.log","process-owner.json.stderr.log",
        "stdout.log","stderr.log","qualification.json"}: continue
    if rel.startswith("source-prerequisite/") and path.name in {"PUBLICATION_PAYLOAD.zip","FINAL_SOURCE_ROWS.json"}: continue
    compact.append(path)
archive=E/"CONSUMER_OBSERVATION_READBACK.zip"
with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for path in compact+[E/"FULL_MEMBERS.json"]:
        z.writestr(path.relative_to(E).as_posix(),path.read_bytes())
print("HIA_ARTIFACT_CONSUMER_REPORT "+json.dumps(report,sort_keys=True),flush=True)
selected=["REPORT.json","INPUT.json","metadata/REPORT.json","COMPONENT_DELTA.json",
          "consumers/TEST_RESULT.json","consumers/DISCOVERY.json","consumers/EVENTS.jsonl"]
selected.extend("metadata-owner/"+name for name in ("owner.json","owner.json.request.json",
    "owner.json.stdout.log","owner.json.stderr.log","stdout.bin","stderr.bin","RETURNED.json"))
for phase in ("cold-transport","consumer-observation"):
    selected.extend(phase+"/"+name for name in ("request.json","receipt.json","stdout.bin","stderr.bin"))
for rel in selected:
    path=E/rel
    if not path.is_file(): continue
    raw=path.read_bytes();data=base64.b64encode(raw).decode()
    parts=[data[i:i+4096] for i in range(0,len(data),4096)] or [""]
    print("HIA_ARTIFACT_CONSUMER_FILE "+json.dumps({"relative_path":rel,"pin":pin(path,raw),"count":len(parts)},sort_keys=True),flush=True)
    for index,part in enumerate(parts):
        print("HIA_ARTIFACT_CONSUMER_FILE_CHUNK "+json.dumps({"relative_path":rel,"index":index,"count":len(parts),"base64":part},sort_keys=True),flush=True)
print("HIA_ARTIFACT_CONSUMER_ARCHIVE "+json.dumps(pin(archive),sort_keys=True),flush=True)
raise SystemExit(0 if report["status"]=="PASS_COMPLETE_ORIGINAL_CONSUMER_OBSERVATION" else 1)
