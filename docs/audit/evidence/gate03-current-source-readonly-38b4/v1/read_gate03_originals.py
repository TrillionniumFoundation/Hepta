"""Read only original Gate03 evidence and fixed current source. No project imports."""
from pathlib import Path
import ast
import base64
import hashlib
import json
import stat
import struct
import tarfile
import time

ROOT = Path("/workspace/scratch/38b49c2e4241/platform-38b4/gate03-source-review-001")
SOURCE = Path("/tmp/hia-current-core-package-domain-001/checkout")
FIELDS = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
          "st_size", "st_mtime_ns", "st_ctime_ns")

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}

def stamp(path):
    value = path.stat(follow_symlinks=False)
    assert stat.S_ISREG(value.st_mode)
    return {name: getattr(value, name) for name in FIELDS}

def read(path):
    before = stamp(path)
    raw = path.read_bytes()
    assert before == stamp(path)
    return raw, before

def literal_policy(raw):
    tree = ast.parse(raw)
    found = [node.value for node in tree.body if isinstance(node, ast.Assign)
             and any(isinstance(target, ast.Name) and target.id == "POLICY_SOURCE"
                     for target in node.targets)]
    assert len(found) == 1
    value = ast.literal_eval(found[0])
    assert type(value) is str
    return value

def named_function(raw, name):
    text = raw.decode()
    tree = ast.parse(text)
    found = [node for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
             and node.name == name]
    assert len(found) == 1
    return ast.get_source_segment(text, found[0])

def main():
    started = time.monotonic_ns()
    expected = json.loads((ROOT / "CURRENT_SOURCE_EXPECTED.json").read_bytes())
    before, current = {}, {}
    for row in expected["files"]:
        path = SOURCE / row["path"]
        raw, physical = read(path)
        identity = pin(raw)
        assert identity["git_blob"] == row["git_blob"] and identity["bytes"] == row["bytes"]
        assert stat.S_IMODE(physical["st_mode"]) == int(row["git_mode"][-3:], 8)
        before[row["path"]] = {"pin": identity, "physical": physical}
        current[row["path"]] = raw
    for name in expected["absent_paths"]:
        assert not (SOURCE / name).exists()
    public_names = [
        "old-entry-author.py.txt", "old-entry.hepta.txt", "old-installed-profile.py.txt",
        "parent-facts.stdout", "native-rebuild.result.json",
        "source-review-after-facts.json", "pid-facts-summary.json",
        "source-v1-summary.json", "FAILURE_ANALYSIS.original.json",
        "OFFICIAL_JOB.original.log", "ORIGINAL_READBACK.tar.gz",
    ]
    public = {}
    public_before = {}
    for name in public_names:
        raw, physical = read(ROOT / "public" / name)
        public[name] = raw
        public_before[name] = {"pin": pin(raw), "physical": physical}
    archive = public["ORIGINAL_READBACK.tar.gz"]
    assert pin(archive)["git_blob"] == "cdf5d7298f05ae9eaa88997bf3b7a0917e8303a7"
    all_members = {}
    with tarfile.open(ROOT / "public/ORIGINAL_READBACK.tar.gz", "r:gz") as handle:
        for member in handle.getmembers():
            assert member.isfile() and not member.name.startswith("/") and ".." not in member.name.split("/")
            assert member.name not in all_members
            raw = handle.extractfile(member).read()
            assert len(raw) == member.size
            all_members[member.name] = raw
    assert len(all_members) == 63
    custody = json.loads(all_members["CUSTODY_MANIFEST.json"])
    assert custody["member_count"] == len(custody["files"]) == 62
    assert set(all_members) == {row["path"] for row in custody["files"]} | {"CUSTODY_MANIFEST.json"}
    for row in custody["files"]:
        assert pin(all_members[row["path"]]) == {key: row[key] for key in ("bytes", "sha256", "git_blob")}
    original_reader = json.loads(all_members["reader/RESULT.json"])
    assert original_reader["status"] == "DATA_READBACK_PASS_ORIGINAL_PRODUCT_FAIL"
    assert original_reader["product_pass_observed"] is False
    assert not original_reader["after_errors"]
    original_rows = {row["path"]: row for row in original_reader["members"]}
    raw_members = {name: raw for name, raw in all_members.items() if name.startswith("raw/")}
    assert len(raw_members) == 57
    for name, raw in raw_members.items():
        row = original_rows[name.removeprefix("raw/")]
        assert row["read_complete"] is True
        assert pin(raw) == {key: row[key] for key in ("bytes", "sha256", "git_blob")}

    raw_prefix = "raw/core03-installed-inputs-full/"
    native = json.loads(all_members[raw_prefix + "work/rebuild/native-rebuild.result.json"])
    assert all_members[raw_prefix + "work/rebuild/native-rebuild.result.json"] == public["native-rebuild.result.json"]
    assert native["returncode"] == 65
    assert native["stdout"]["bytes"] == native["stderr"]["bytes"] == 0
    assert native["isolation"]["passed"] is True
    assert native["isolation"]["root_entries"] == ["dev", "installed", "output", "proc", "tmp"]
    verify = json.loads(all_members[raw_prefix + "work/rebuild/native-source-verify.result.json"])
    assert verify["returncode"] == 0 and verify["stdout"]["bytes"] == 128 and verify["stderr"]["bytes"] == 0
    assert all_members[raw_prefix + "work/rebuild/native-source-verify.stdout"][:8] == b"HIASXR01"
    install = json.loads(all_members[raw_prefix + "work/installed/installation.json"])
    assert install["basis"]["source_head"] == "81635e24f56c18120f7430bece161452324a6718"
    assert install["source_count"] == 1889 and install["package"]["members"] == 373
    assert install["ordinary_collection_member_limit"] == 384
    assert install["worker_package_byte_limit"] == 536870912
    inner = json.loads(all_members[raw_prefix + "work/rebuild/RESULT.json"])
    assert inner["passed"] is False and inner["child"] is None
    assert inner["before"] == inner["after"]
    owner = inner["owner"]
    assert owner["returncode"] == 1 and owner["timed_out"] is False
    assert owner["qualification_seconds"] == 1830 and owner["cleanup_seconds"] == 3
    assert owner["cleanup"]["complete"] is True and owner["cleanup"]["observed_echild"] is True
    reaped_entry = [row for row in owner["events"]
                   if row["kind"] == "owned_child_reaped"
                   and row["pid"] == native["isolation"]["child_pid"]]
    assert len(reaped_entry) == 1 and reaped_entry[0]["returncode"] == 65
    stages = {}
    for label in ("install", "verify", "rebuild"):
        row = json.loads(all_members[raw_prefix + "logs/" + label + ".OWNER.json"])
        stages[label] = {"returncode": row["returncode"], "timed_out": row["timed_out"],
                         "qualification_seconds": row["qualification_seconds"],
                         "cleanup_seconds": row["cleanup_seconds"],
                         "cleanup_complete": row["cleanup"]["complete"],
                         "observed_echild": row["cleanup"]["observed_echild"]}
        assert row["timed_out"] is False and row["cleanup"]["complete"] is True
    assert stages["install"]["returncode"] == stages["verify"]["returncode"] == 0
    assert stages["rebuild"]["returncode"] == 1

    facts = public["parent-facts.stdout"]
    assert pin(facts)["git_blob"] == "c504b2d0008c125937642e2ebbbc82800014c681"
    assert facts[:8] == b"HIAPID01" and struct.unpack_from("<2Q", facts, 8) == (2, 1)
    before_facts = json.loads(public["source-review-after-facts.json"])
    assert before_facts["existing_pid_probe"]["actual_facts"]["raw_hex"] == facts.hex()

    changes = {}
    for old_name, current_name, offset, old_sha in (
        ("old-entry-author.py.txt", "tools/generate_hia_release_build_entry.py", 8117,
         "8c4e7c746ba1f7c77ae28b7bdda98c0f6d509d1e"),
        ("old-entry.hepta.txt", "examples/hia_bootstrap/release_build_entry.hepta", 42989,
         "98bbf476b0b2a4ef27b792ff643ddd6c9ecec67d"),
    ):
        old, new = public[old_name], current[current_name]
        assert pin(old)["git_blob"] == old_sha and len(old) == len(new)
        offsets = [i for i, (left, right) in enumerate(zip(old, new)) if left != right]
        assert offsets == [offset] and old[offset:offset + 1] == b"2" and new[offset:offset + 1] == b"1"
        assert new[:offset] + b"2" + new[offset + 1:] == old
        changes[current_name] = {"retained": pin(old), "current": pin(new),
                                 "only_changed_offset": offset, "before": "2", "after": "1",
                                 "complete_inverse": True}
    original_hia_rows = [row for row in original_rows.values()
                         if row["path"].endswith("/project/source/examples/hia_bootstrap/release_build_entry.hepta")]
    original_image_rows = [row for row in original_rows.values()
                           if row["path"].endswith("/depot/" + install["package"]["sha256"] + "/hia-release-build")]
    assert len(original_hia_rows) == len(original_image_rows) == 1
    assert pin(public["old-entry.hepta.txt"]) == {
        key: original_hia_rows[0][key] for key in ("bytes", "sha256", "git_blob")}
    assert {key: install["members"]["hia-release-build"][key] for key in ("bytes", "sha256")} == {
        key: original_image_rows[0][key] for key in ("bytes", "sha256")}

    policy = literal_policy(current["tools/generate_hia_release_build_entry.py"])
    policy_tree = ast.parse(policy)
    entry = named_function(policy.encode(), "entry_start")
    assert "if r < 1 or r > 2147483647:" in entry
    assert "return call(o, w, 3, 157, 1, 15, 0, 0, 0, 0, 0)" in entry
    assert "if r != get(w, 2097152 + 8):" in entry
    assert "if r < 2 or r > 2147483647:" in entry
    saved_parent_lines = [line for line in policy.splitlines() if "2097152 + 8" in line]
    exact_saved_parent_lines = [line for line in policy.splitlines()
                               if "put(w, 2097152 + 8," in line or "get(w, 2097152 + 8)" in line]
    assert len(exact_saved_parent_lines) == 2
    adapter = current["tools/hia_release_build_entry_syscalls.S"]
    old_adapter_rows = [row for row in original_rows.values()
                        if row["path"].endswith("/project/source/tools/hia_release_build_entry_syscalls.S")]
    assert len(old_adapter_rows) == 1
    assert pin(adapter) == {key: old_adapter_rows[0][key] for key in ("bytes", "sha256", "git_blob")}
    argv = native["argv"]
    program_index = next(i for i, value in enumerate(argv) if value.endswith("/hia-release-build"))
    entry_argv = argv[program_index:]
    assert len(entry_argv) == 11
    assert entry_argv[1::2] == ["--output", "--compiler", "--cold-report", "--source", "--timeout-seconds"]
    assert entry_argv[-1] == "1800"
    assert b"movabs rax,0x3130475241414948" in adapter

    source_name = "examples/hia_bootstrap/release_build_entry.hepta"
    support = json.loads(current["docs/HIA_SELFHOST_CORE_SUPPORT.json"])
    authority = json.loads(current["docs/HIA_NATIVE_SOURCE_AUTHORITY.json"])
    post_plan = json.loads(current["examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json"])
    assert support["source_identity"]["files"][source_name] == pin(current[source_name])["sha256"]
    assert source_name in authority["paths"] and source_name in post_plan["source_paths"]
    post_author = current["tools/generate_hia_cold_source_bootstrap.py"]
    target_flat = named_function(post_author, "flat")
    bootstrap = named_function(post_author, "construct_release_bootstrap")
    assert 'source = self.s.source(BOOT + role + ".hepta")' in target_flat
    assert 'target.flat("release_build_entry")' in bootstrap
    assert 's.publish(bound, "hia-release-build", "hia-release-build")' in bootstrap

    chain_text = current["tools/hia_native_cold_chain.py"].decode()
    chain_ast = ast.parse(chain_text)
    rebuild_calls = [node for node in ast.walk(chain_ast) if isinstance(node, ast.Call)
                     and isinstance(node.func, ast.Name) and node.func.id == "run"
                     and node.args and isinstance(node.args[0], ast.Constant)
                     and node.args[0].value == "installed-source-rebuild"]
    assert len(rebuild_calls) == 1
    call = rebuild_calls[0]
    assert isinstance(call.args[1], ast.List)
    values = call.args[1].elts
    assert [ast.literal_eval(values[i]) for i in (1, 3, 5, 7, 9)] == [
        "--output", "--compiler", "--cold-report", "--source", "--timeout-seconds"]
    assert ast.dump(values[4]) == ast.dump(ast.Name(id="compiler", ctx=ast.Load()))
    assert ast.dump(values[8]) == ast.dump(ast.Name(id="native_source", ctx=ast.Load()))
    assignments = {}
    for node in ast.walk(chain_ast):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in ("compiler", "native_source", "cold", "installed_root"):
                    assignments.setdefault(target.id, []).append(ast.get_source_segment(chain_text, node))
    normal_rebuild = {"source": ast.get_source_segment(chain_text, call),
                      "bindings": assignments,
                      "owned_inputs_only_proved": False,
                      "legacy_existing_field": "installed_whole_source_rebuild_passed",
                      "external_source_compiler_cold_still_supplied": True}
    old_profile = public["old-installed-profile.py.txt"]
    assert b"production_activated" in old_profile
    assert b'"compiler": "inputs/B3.flat"' in old_profile
    assert b'"source_root": "project/source"' in old_profile
    assert b'MAX_PACKAGE = 536870912' in old_profile
    assert b'"ordinary_collection_member_limit": 384' in old_profile

    after = {}
    for name, row in before.items():
        raw, physical = read(SOURCE / name)
        after[name] = {"pin": pin(raw), "physical": physical}
    public_after = {}
    for name in public_names:
        raw, physical = read(ROOT / "public" / name)
        public_after[name] = {"pin": pin(raw), "physical": physical}
    assert before == after and public_before == public_after
    result = {
        "schema": "hepta.audit.gate03.failure-current-source-readonly.v1",
        "scope": "Pure data and AST inspection; no project import, policy evaluation, native execution, workflow or fixture.",
        "source": {key: expected[key] for key in ("source_commit", "source_tree", "source_file_count")},
        "archive": pin(archive), "custody_all_members": len(all_members),
        "custody_payload_rows": len(custody["files"]), "original_raw_members": len(raw_members),
        "original_product_archive_reexecuted_or_redownloaded": False,
        "old_run": {"id": 49507872047, "job_id": 152414640760, "subject": install["basis"]["source_head"],
                    "states": stages, "native_release_entry": original_image_rows[0],
                    "native_release_source": original_hia_rows[0],
                    "native_rc": native["returncode"], "inner_owner": {
                        "qualification_seconds": owner["qualification_seconds"],
                        "cleanup_seconds": owner["cleanup_seconds"], "timed_out": owner["timed_out"],
                        "cleanup_complete": owner["cleanup"]["complete"],
                        "observed_echild": owner["cleanup"]["observed_echild"],
                        "historical_descendant_inventory_complete": owner["historical_descendant_inventory_complete"],
                        "reaped_entry": reaped_entry[0]},
                    "owned_installation_before_after_equal": inner["before"] == inner["after"],
                    "rebuild_child_success_report": inner["child"],
                    "installed_input_controls": install["controls"],
                    "source_count": install["source_count"], "package": install["package"]},
        "argument_binding": {"argc": len(entry_argv), "argv": entry_argv,
                             "initial_protocol": "mechanical HIAARG01 argv frame; not stdin",
                             "adapter_unchanged_from_actual_installed_source": True},
        "existing_pid_facts": {"run": 49515441001, "pid": 2, "ppid": 1, "raw": pin(facts),
                              "raw_hex": facts.hex(), "reexecuted": False},
        "diagnosis": {
            "deterministic_old_policy_refusal_if_parent_is_one": True,
            "same_prefix_existing_facts_observed_parent_one": True,
            "original_failure_contains_direct_in_namespace_ppid_or_branch_trace": False,
            "original_rc65_not_unique_branch_identifier": True,
            "parent_one_fix_present_in_current_full_source": True,
            "current_fix_native_or_installed_gate_pass_inferred": False},
        "exact_old_to_current_changes": changes,
        "saved_parent_exact_uses": exact_saved_parent_lines,
        "retained_guards": ["parent <= signed Linux PID max", "parent > 0", "PDEATHSIG(SIGTERM)",
                            "same parent after prctl", "separate self PID >= 2",
                            "separate child exact-parent", "original deadline and owner cleanup"],
        "normal_post_source_connection": {"author": pin(post_author),
                                         "flat": target_flat,
                                         "source_authority_count": len(authority["paths"]),
                                         "stored_contract_file_count": len(support["source_identity"]["files"]),
                                         "entry_pin_in_contract": support["source_identity"]["files"][source_name],
                                         "post_plan_entry_recorded": True,
                                         "new_whole_contract_generation_not_inferred": True},
        "remaining_normal_rebuild_connection": normal_rebuild,
        "legacy_isolated_profile": {"pin": pin(old_profile), "present_in_current_tree": False,
                                   "historical_scope": "explicit development transport, production_activated false",
                                   "full_owned_sources_compiler_cold_exporter_manifest": True,
                                   "member_limit": 384, "package_byte_limit": 536870912},
        "minimum_remaining_work": [
            "Carry the existing fixed HIA entry through a same-source cold/post/release producer; do not patch an old installed ELF or rewrite its source pin.",
            "Keep ordinary installed-tool rebuild with external compiler/cold/source as its existing separate qualification.",
            "A self-contained installed-input result needs an explicitly integrated owned-input preparation/verification path using the actual new source manifest, B3, cold report, exporter and package plus an independently retained manifest pin.",
            "Current ordinary chain must not be described as proving its source/compiler/cold remain available without the original workspace.",
            "Any future current owned-input profile must preserve current authority and contract generation, original bounds and source checks; no old 1889 receipt may authorize the new 1917 source domain."
        ],
        "source_before": before, "source_after": after,
        "public_before": public_before, "public_after": public_after,
        "source_and_originals_unchanged": True,
        "product_executions": 0, "project_imports": 0, "policy_tests_run": 0,
        "native_fixtures_created": 0, "workflow_triggers": 0,
        "original_failures_preserved": True, "gate03_closed": False,
        "elapsed_ns": time.monotonic_ns() - started,
    }
    output = ROOT / "READONLY_RESULT.json"
    raw = (json.dumps(result, indent=2, sort_keys=True) + "\n").encode()
    assert not output.exists()
    output.write_bytes(raw)
    print(json.dumps({"passed": True, "result": pin(raw), "custody": 63, "original_raw": 57,
                      "current_sources": len(before), "policy_change_already_present": True,
                      "owned_inputs_normal_connection": False, "gate03_closed": False,
                      "project_imports": 0, "product_executions": 0}, sort_keys=True))

if __name__ == "__main__":
    main()

