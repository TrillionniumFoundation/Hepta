"""Closed native three-module input for the finite direct Android reference.

The native CLI is a separately named development component. Its complete
executable, exact stdin/stdout, owner result and metadata accompany the Core;
none of these receipts confer common-installation or cold qualification.
"""
from hashlib import sha256
import io
import json
from pathlib import PurePosixPath
import re
import zipfile

PROFILE = "hepta.hia.android-native-workspace-input.v1"
WORKSPACE_PATH = "examples/hia_android_aarch64/current/sha256-workspace.json"
WORKSPACE_SHA256 = "ae406303d60aafe7c559952f6707f878c656d9aa56eda53f66ee754c638d21bf"
CORE_SHA256 = "ec0355e66929dda6da31f574423fa444866e324dd906369fd3873aba1e60ddd9"
COMPILER_SHA256 = "7007c0deb74eb05f609059dc4df4bf4e81d19c5e1c7f46bc38f3861e20c5d40b"
COMPONENT_BUILD_SHA256 = "067fde7c58bc73b1d532ec4f096caf52054332d74a7469be1b337a117e5f994d"
COMPONENT_COMMIT = "819ade7b868c7d1053d0ce6facb96d275ef4273e"
COMPONENT_TREE = "3ef2adaf05a040118ddaeee8982ee0299a8549f4"
MEMBERS = frozenset(("SOURCE.json", "workspace.json", "native-core.stdout", "native-core.stderr",
    "native-compiler", "component-build.json", "INTENT.json", "RESULT.json", "WORKSPACE.json"))


def need(ok, why):
    if not ok:
        raise ValueError("native Android workspace input: " + why)


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def document(raw):
    def pairs(rows):
        result = {}
        for key, value in rows:
            need(key not in result, "duplicate JSON key")
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=pairs)


def workspace(raw):
    need(pin(raw)["sha256"] == WORKSPACE_SHA256, "exact separately authored three-module business source")
    value = document(raw)
    need(value["schema"] == "hepta.hia.core-workspace.v1" and value["entry"] == "app"
         and [row["core"]["module"] for row in value["modules"]] == ["app", "sha_core", "sha_helpers"]
         and [len(row["core"]["functions"]) for row in value["modules"]] == [1, 1, 4],
         "real three-module input denominator")
    return value


def admit(raw, *, archive_sha256, manifest_sha256, manifest):
    need(type(raw) is bytes and 0 < len(raw) <= 4 << 20 and pin(raw)["sha256"] == archive_sha256,
         "whole original native workspace input archive")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        infos = archive.infolist(); names = archive.namelist()
        need(len(names) == len(set(names)) and set(names) == MEMBERS
             and all(not item.is_dir() and item.file_size <= 2 << 20 and not (item.flag_bits & 1) for item in infos)
             and sum(item.file_size for item in infos) <= 4 << 20
             and all(not PurePosixPath(name).is_absolute() and ".." not in PurePosixPath(name).parts for name in names),
             "closed complete native workspace archive members")
        files = {name: archive.read(name) for name in names}
    need(pin(files["SOURCE.json"])["sha256"] == manifest_sha256
         and document(files["SOURCE.json"]) == manifest, "same Android/source producer candidate")
    workspace(files["workspace.json"])
    need(pin(files["workspace.json"]) == {key: manifest["files"][WORKSPACE_PATH][key] for key in ("bytes", "sha256")},
         "workspace source is in the same frozen candidate")
    need(pin(files["native-compiler"])["sha256"] == COMPILER_SHA256
         and pin(files["component-build.json"])["sha256"] == COMPONENT_BUILD_SHA256,
         "exact complete native compiler component and development metadata")
    component = document(files["component-build.json"])
    need(component["executable_sha256"] == COMPILER_SHA256
         and component["status"] == "DEVELOPMENT_NOT_COLD_QUALIFICATION"
         and component["whole_native_delivery_qualified"] is False, "retain component qualification boundary")
    intent = document(files["INTENT.json"]); result = document(files["RESULT.json"])
    need(set(intent) == {"argv", "environment", "stdin", "native_compiler", "work_ns", "cleanup_ns",
         "cpu_limit_seconds", "address_space_limit_bytes", "started_ns", "deadline_ns"}
         and len(intent["argv"]) == 2 and re.fullmatch(r"/proc/self/fd/[0-9]+", intent["argv"][0])
         and intent["argv"][1] == "--core-json" and intent["environment"] == {"PATH": ""}
         and intent["stdin"] == pin(files["workspace.json"])
         and intent["native_compiler"] == pin(files["native-compiler"])
         and all(type(intent[key]) is int and intent[key] >= 0 for key in
                 ("started_ns", "deadline_ns", "work_ns", "cleanup_ns"))
         and all(type(value) is int for key in ("cpu_limit_seconds", "address_space_limit_bytes")
                 for value in intent[key])
         and intent["work_ns"] == 10000000000 and intent["cleanup_ns"] == 3000000000
         and intent["cpu_limit_seconds"] == [10, 10]
         and intent["address_space_limit_bytes"] == [268435456, 268435456]
         and intent["deadline_ns"] - intent["started_ns"] == intent["work_ns"],
         "actual descriptor-bound native CLI invocation and fixed original budget")
    need(all(result[key] == value for key, value in intent.items())
         and type(result["returncode"]) is int and result["returncode"] == 0
         and result["timed_out"] is False and result["terminal_echild"] is True
         and result["process_group_empty"] is True and result["cleanup_error"] is None
         and type(result["ended_ns"]) is int and intent["started_ns"] <= result["ended_ns"] <= intent["deadline_ns"]
         and type(result["elapsed_ns"]) is int
         and result["elapsed_ns"] == result["ended_ns"] - intent["started_ns"]
         and result["stdout"] == pin(files["native-core.stdout"])
         and result["stderr"] == pin(files["native-core.stderr"]) and files["native-core.stderr"] == b""
         and pin(files["native-core.stdout"])["sha256"] == CORE_SHA256,
         "complete successful original native link/admission result")
    record = document(files["WORKSPACE.json"])
    need(record == {"schema": PROFILE, "status": "PASS_NATIVE_WORKSPACE_CORE_INPUT",
         "source_commit": manifest["source_commit"], "source_tree": manifest["source_tree"],
         "source_manifest_sha256": manifest_sha256,
         "native_component_commit": COMPONENT_COMMIT, "native_component_tree": COMPONENT_TREE,
         "native_component_qualification": "DEVELOPMENT_NOT_COLD_QUALIFICATION",
         "modules": ["app", "sha_core", "sha_helpers"], "module_functions": [1, 1, 4],
         "files": {name: pin(data) for name, data in files.items() if name != "WORKSPACE.json"},
         "whole_common_installation_qualified": False}, "complete producer record and explicit scope")
    return {"core": files["native-core.stdout"], "workspace": files["workspace.json"],
        "binding": {"archive": pin(raw), "producer_record": pin(files["WORKSPACE.json"]),
            "workspace": pin(files["workspace.json"]), "core": pin(files["native-core.stdout"]),
            "native_compiler": pin(files["native-compiler"]), "native_component_commit": COMPONENT_COMMIT,
            "native_component_tree": COMPONENT_TREE, "component_build": pin(files["component-build.json"]),
            "owner_result": pin(files["RESULT.json"]), "modules": record["modules"],
            "module_functions": record["module_functions"],
            "native_component_qualification": "DEVELOPMENT_NOT_COLD_QUALIFICATION",
            "whole_common_installation_qualified": False}}
