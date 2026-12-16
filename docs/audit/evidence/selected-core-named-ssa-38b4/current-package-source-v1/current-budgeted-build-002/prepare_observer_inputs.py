"""Freeze recovered public bytes and a new physical snapshot; no project import."""
from pathlib import Path
import hashlib
import json
import os
import sys
import traceback

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from observation_io import capture, error_record, json_bytes, parse_json, pin, require_pin, save_json, save_raw

PLAN_PIN = {"bytes": 77481, "sha256": "900f586c7d95fa1f85e4ead8d5acb511b29aca43ad0557cc1902d157484818d2",
            "git_blob": "b34854951a02ccd97c9a4e67082d6063a12c8caf"}
SOURCE_COMMIT = "0b9bce834abb6f66bbce241966d77ead6ae12d10"
SOURCE_TREE = "11e74c2e27f651d7b3fab2c2b72fa84f4b643378"
RETAINED_TREE = "f2b5327ad63bdaebffe10d36e74cde1dc200467f"
NATIVE_PATH = "hepta/hia_current_budgeted_word_native.py"
ROLE_IMAGES = {
    "frontend": (128666, "1e54cdfcbea2e532502745cd0d974e240432c5b567d3902562a5124996bc9b55", "238552bdb667b36be8f76eab444961d705e94915"),
    "object": (178344, "ea55f2f198e2c64b2b766157fca879a26976700525cdcda796674245ef659cfa", "f356d24e1fe36deb74c9258718035115bb963168"),
    "linker": (167174, "97888d693db5824886611a634d6bcf37fc4aa6bc5055955a15367b6be46665e5", "656d63cce405dc607d3ebbef9537f26980e69621"),
}


def tree_hash(rows):
    root = {}
    for row in rows:
        node = root
        parts = row["path"].split("/")
        for name in parts[:-1]:
            node = node.setdefault(name, {})
        node[parts[-1]] = (row["mode"], row["sha"])
    def encode(node):
        entries = []
        for name, child in node.items():
            if isinstance(child, dict):
                entries.append(((name + "/").encode(), "40000", name, encode(child)))
            else:
                entries.append((name.encode(), child[0], name, child[1]))
        raw = b"".join(mode.encode() + b" " + name.encode() + b"\0" + bytes.fromhex(sha)
                       for _, mode, name, sha in sorted(entries))
        return hashlib.sha1(b"tree " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    return encode(root)


def successful(row):
    return (row["returncode"] == 0 and row["timed_out"] is False
            and row["root_reaped"] is True and row["group_present_after_cleanup"] is False)


def main():
    result = {"schema": "hepta.current-budgeted-input-recovery-result.v1",
              "status": "FAIL", "project_imported": False, "native_calls_started": 0,
              "old_physical_stamps_inherited": False}
    observations, contents, errors = {}, {}, {}
    try:
        plan_raw, _ = capture(HERE / "recovery" / "RECOVERY_PLAN.json")
        require_pin(plan_raw, PLAN_PIN)
        plan = parse_json(plan_raw)
        if plan["source_commit"] != SOURCE_COMMIT or plan["source_tree"] != SOURCE_TREE:
            raise ValueError("fixed public source candidate differs")
        for row in plan["entries"]:
            path = Path(row["path"])
            if not path.is_relative_to(HERE):
                raise ValueError("recovery plan path leaves this new observation directory")
            try:
                raw, observed = capture(path)
                if pin(raw)["bytes"] != row["bytes"] or pin(raw)["git_blob"] != row["git_blob"]:
                    raise ValueError("recovered complete Git bytes differ")
                if row.get("sha256") and pin(raw)["sha256"] != row["sha256"]:
                    raise ValueError("retained source SHA256 differs")
                if observed["mode"] != row["mode"]:
                    raise ValueError("new declared recovery file mode differs")
                contents[str(path)] = raw
                observations[str(path)] = observed
            except BaseException as error:
                errors[str(path)] = error_record(error)
        recovery_snapshot = {
            "schema": "hepta.current-budgeted-recovered-physical-inputs.v1",
            "recovery": True, "original_configuration_available": False,
            "old_config_pin": plan["old_input_pin"], "old_physical_stamps_inherited": False,
            "native_calls_started": 0, "files": observations, "errors": errors,
        }
        snapshot_raw = json_bytes(recovery_snapshot)
        save_raw(HERE / "recovery" / "RECOVERY_SNAPSHOT.json", snapshot_raw)
        if errors or len(observations) != 168:
            raise ValueError("one or more recovered full input reads failed")
        tree_raw, _ = capture(HERE / "recovery" / "source-tree.json")
        tree = parse_json(tree_raw)
        files = [row for row in tree["tree"] if row["type"] == "blob"]
        if tree["truncated"] or tree["sha"] != SOURCE_TREE or tree_hash(files) != SOURCE_TREE:
            raise ValueError("complete public source Git tree differs")
        if len(files) != 11360 or sum(row["size"] for row in files) != 722754510:
            raise ValueError("complete public source metadata count differs")
        previous = [row for row in files if row["path"] != NATIVE_PATH]
        if len(previous) != 11359 or tree_hash(previous) != RETAINED_TREE:
            raise ValueError("candidate is not exactly one addition to the retained source")
        by_path = {row["path"]: row for row in files}
        source_rows = [row for row in plan["entries"] if row["kind"] == "source"]
        producer_rows = [row for row in plan["entries"] if row["kind"] == "producer"]
        if len(source_rows) != 111 or len(producer_rows) != 57:
            raise ValueError("source/producer closure counts differ")
        source_files = {}
        for row in source_rows:
            actual = by_path[row["source_path"]]
            if (actual["sha"] != row["git_blob"] or actual["size"] != row["bytes"]
                    or int(actual["mode"], 8) & 0o777 != row["mode"]):
                raise ValueError("local source is not the fixed public candidate member")
            observed = observations[row["path"]]
            source_files[row["source_path"]] = {key: observed[key] for key in ("bytes", "sha256", "git_blob", "mode")}
        reports, roots, calls = {}, {}, {}
        for row in producer_rows:
            if Path(row["path"]).name == "RESULT.json":
                group = row["group"]
                reports[group] = parse_json(contents[row["path"]])
                roots[group] = Path(row["path"]).parent
                calls[group] = {item["label"]: item for item in reports[group]["calls"]}
        if set(reports) != {"initial", "div_assembly", "div_continuation"}:
            raise ValueError("the three distinct original production observations are required")
        if [len(calls[group]) for group in ("initial", "div_assembly", "div_continuation")] != [9, 1, 4]:
            raise ValueError("original producer call counts differ")
        for group, report in reports.items():
            for call in report["calls"]:
                for suffix, field in (("stdin", "input"), ("stdout", "stdout"), ("stderr", "stderr")):
                    raw = contents[str(roots[group] / "calls" / (call["label"] + "." + suffix + ".bin"))]
                    require_pin(raw, call[field])
            for name, image in report["images"].items():
                require_pin(contents[str(roots[group] / "images" / name)], image["pin"])
        roles = {}
        for role, expected in ROLE_IMAGES.items():
            group = "div_continuation" if role == "linker" else "initial"
            label = "linker-flat-div" if role == "linker" else role + "-flat"
            compiler_key = "div" if role == "linker" else "backend"
            report, root = reports[group], roots[group]
            call = calls[group][label]
            image = root / "calls" / (label + ".stdout.bin")
            image_pin = pin(contents[str(image)])
            if image_pin != dict(zip(("bytes", "sha256", "git_blob"), expected)) or not successful(call):
                raise ValueError("actual component image/producer terminal differs")
            if call["image"] != compiler_key or call["stdout"] != image_pin:
                raise ValueError("component producer selected a different compiler image")
            compiler = root / "images" / compiler_key
            compiler_pin = pin(contents[str(compiler)])
            if role != "linker":
                if report["images"][compiler_key]["pin"] != compiler_pin:
                    raise ValueError("declared producer image is not the retained compiler bytes")
                origin = {"kind": "declared_report_image", "image_key": compiler_key}
            else:
                transport = calls[group]["seed-div-transport"]
                if (report["constructed_div_image"] != compiler_pin
                        or transport["stdout"] != compiler_pin or not successful(transport)
                        or contents[str(root / "calls" / "seed-div-transport.stdout.bin")] != contents[str(compiler)]):
                    raise ValueError("div compiler is not the actual normally constructed image")
                origin = {"kind": "constructed_div_image", "image_key": compiler_key,
                          "construction_label": "seed-div-transport"}
            source_path = "examples/hia_bootstrap/current_budgeted_word_" + role + ".hepta"
            source_pin = {key: source_files[source_path][key] for key in ("bytes", "sha256", "git_blob")}
            source_input = roots["initial"] / "calls" / (role + "-core.stdin.bin")
            require_pin(contents[str(source_input)], source_pin)
            manifest = {
                "schema": "hepta.hia.current-budgeted-word-" + role + "-native.v1",
                "source_sha256": source_pin["sha256"], "image_path": role + ".flat",
                "image_sha256": image_pin["sha256"], "compiler_sha256": compiler_pin["sha256"],
            }
            roles[role] = {
                "role": "current-budgeted-word-" + role,
                "source_path": source_path, "source_pin": source_pin,
                "image_original": str(image), "image_pin": image_pin,
                "compiler_original": str(compiler), "compiler_pin": compiler_pin,
                "compiler_origin": origin, "producer_label": label,
                "producer_report": str(root / "RESULT.json"),
                "producer_report_pin": pin(contents[str(root / "RESULT.json")]),
                "manifest": manifest, "manifest_pin": pin(json_bytes(manifest)),
            }
        producer_files = []
        for row in producer_rows:
            observed = observations[row["path"]]
            producer_files.append({"group": row["group"], "path": row["path"],
                **{key: observed[key] for key in ("bytes", "sha256", "git_blob", "mode")},
                "public_commit": row["public_commit"], "public_path": row["public_path"],
                "public_git_mode": row["public_git_mode"]})
        recovery = {
            "kind": "public-byte-restoration-after-execution-environment-replacement",
            "original_configuration_available": False, "old_config_pin": plan["old_input_pin"],
            "old_config_lookup": "recovery/old-config.json",
            "old_physical_stamps_inherited": False, "prior_native_calls_started": 0,
            "plan": PLAN_PIN, "new_snapshot": pin(snapshot_raw),
            "new_snapshot_path": "recovery/RECOVERY_SNAPSHOT.json",
            "content_restored_from_fixed_git_objects": True,
        }
        config = {
            "schema": "hepta.current-budgeted-module-positive-inputs.v1",
            "source_candidate": SOURCE_COMMIT, "source_tree": SOURCE_TREE,
            "retained_source_parent": "3dafdf1b1fbe8839121d961bf23e2c81563598a1",
            "new_source_paths": [NATIVE_PATH], "source_root": str(HERE / "source"),
            "source_files": source_files, "actual_compiler_source": "examples/hia_bootstrap/selfhost.hepta",
            "actual_compiler_source_pin": {key: source_files["examples/hia_bootstrap/selfhost.hepta"][key]
                                           for key in ("bytes", "sha256", "git_blob")},
            "roles": roles, "producer_files": producer_files, "recovery": recovery,
            "original_report_status": {key: reports[key]["status"] for key in reports},
            "limits": {"prepare_seconds": 60, "native_call_seconds": 30,
                       "inspect_seconds": 60, "term_seconds": 3, "kill_seconds": 3,
                       "native_calls": 5, "module_count": 2,
                       "json_bytes": 8 << 20, "json_nodes": 1 << 20, "json_depth": 128,
                       "object_bytes": 1 << 20, "link_bytes": 8 << 20,
                       "link_workspace_bytes": 16 << 20},
            "scope": {"original_emission_repeated": False, "target_execution_requested": False,
                      "installed_entry_requested": False, "whole_cold_qualification_inherited": False,
                      "component_manifest_proves_compiler_correctness": False,
                      "executed_python_code_attested": False,
                      "physical_source_is_complete_repository": False},
        }
        raw = json_bytes(config)
        save_raw(HERE / "INPUTS.json", raw)
        result.update({"status": "RECOVERY_INPUTS_FROZEN", "input_pin": pin(raw),
                       "source_files": 111, "producer_files": 57, "new_snapshot": pin(snapshot_raw),
                       "full_source_merkle": SOURCE_TREE, "one_addition_inverse_merkle": RETAINED_TREE,
                       "compiler_origin_relationships_checked": True})
    except BaseException as error:
        result["first_exception"] = {**error_record(error), "traceback": traceback.format_exc()}
        traceback.print_exc()
    finally:
        result["individual_capture_errors"] = errors
        save_json(HERE / "recovery" / "RECOVERY_RESULT.json", result)
    print(json.dumps(result, sort_keys=True))
    return 0 if result["status"] == "RECOVERY_INPUTS_FROZEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
