"""Read and explicitly select an installed native job-control service profile.

This is an independent development/acceptance reader. It writes no installed
files, launches no Worker and is not an installed runtime dependency. The
returned command invokes the selected native ELF directly, using the unchanged
native config/manifest argument contract. Whole release, Worker execution and
original-profile qualification remain separate gates.
"""
from __future__ import annotations

import argparse
from hashlib import sha1, sha256
import json
from pathlib import Path
import re
import subprocess

from tools.generate_hia_job_control_v1_release import (
    EXTENSION, ORIGINAL_CATALOG, PRODUCTS, PROFILE, public_tool_counts,
    selected_specifications, source_paths,
)
from tools.generate_hia_mcp_job_control_v1 import CONTRACT, NAMES
from tools.generate_hia_worker_config_json import CONTROLLER_FILES
from tools.generate_hia_controller_install import ROLE_LIMITS
from tools.generate_hia_worker_install_mcp_profile import (
    COMPATIBILITY_ENTRY, DEFAULT_ENTRY, INSTALLED_SELECTION, selection_fields,
)
from tools.qualify_hia_mcp_job_control_v1_lifecycle import read_file


SCHEMA = "hepta.hia.job-control-release-profile.v1"
ARGUMENTS = ["runtime_config", "runtime_config_sha256",
             "controller_manifest", "controller_manifest_sha256"]
JOB_ROLES = {"entry": "hia-job-entry", "submit": "hia-job-submit",
             "observation": "hia-job-observation", "cancel": "hia-job-cancel",
             "launcher": "hia-job-launch"}
WORKER_KINDS = ("read", "readonly", "native", "evaluate-replay", "evaluate-intake", "evaluate-full")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def is_pin(value):
    return type(value) is str and re.fullmatch("[0-9a-f]{64}", value) is not None


def bound_file(path, maximum=64 << 20, *, mode=None, expected=None):
    raw, pin = read_file(path, maximum)
    require(mode is None or pin["mode"] == mode, "installed file mode differs: " + str(path))
    require(expected is None or pin["sha256"] == expected, "installed file digest differs: " + str(path))
    return raw, pin


def strict_json(raw):
    def pairs(values):
        result = {}
        for key, value in values:
            require(key not in result, "duplicate profile JSON field: " + key)
            result[key] = value
        return result
    def invalid(value):
        raise ValueError("nonfinite profile JSON: " + value)
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid)


def exact_value(left, right):
    """JSON booleans, integers and floats remain distinct policy values."""
    if type(left) is not type(right):
        return False
    if type(left) is dict:
        return set(left) == set(right) and all(exact_value(left[key], right[key]) for key in left)
    if type(left) is list:
        return len(left) == len(right) and all(exact_value(a, b) for a, b in zip(left, right))
    return left == right


def validate_worker_install_record(value, *, installation, controller_manifest, manifest_sha256,
                                   config_sha256, helper_sha256, package_sha256, worker_entry_sha256):
    """Bind the actual source_worker_install_bind mode-8 result fields.

    This is the native binder's complete result, not a fabricated schema wrapper.
    Its independently supplied whole-file pin remains part of admission.
    """
    installation = Path(installation)
    expected = {
        "schema": "hepta.hia.native-worker-install.v1",
        "installed": True,
        "source_attested": True,
        "native_helpers_manifest": str(installation / "worker.json"),
        "native_helpers_sha256": helper_sha256,
        "package_sha256": package_sha256,
        "production_activated": False,
        "python_executable": str(installation / "hia-agent-worker"),
        "native_worker_executable_sha256": worker_entry_sha256,
        "runtime_config": str(installation / "runtime-config.json"),
        "hia_controller_manifest": str(controller_manifest),
        "hia_controller_sha256": manifest_sha256,
    }
    for kind in WORKER_KINDS:
        label = kind.replace("-", "_")
        expected["native_" + label + "_worker_manifest"] = str(installation / (kind + "-worker.json"))
    pins = {"native_" + kind.replace("-", "_") + "_worker_sha256" for kind in WORKER_KINDS}
    require(type(value) is dict and set(value) == set(expected) | pins
            and all(exact_value(value[key], wanted) for key, wanted in expected.items())
            and all(is_pin(value[key]) for key in pins)
            and all(is_pin(pin) for pin in (manifest_sha256, config_sha256, helper_sha256,
                                           package_sha256, worker_entry_sha256)),
            "the complete native Worker installation result differs")
    return value


def admit_profile(raw):
    require(type(raw) is bytes and 0 < len(raw) <= 1 << 20, "invalid release profile extent")
    value = strict_json(raw)
    original_count, selected_count = public_tool_counts()
    fixed = {
        "schema": SCHEMA, "contract": CONTRACT,
        "selected_executable": PRODUCTS["hia-mcp-service"], "public_tool_count": selected_count,
        "original_selected_executable": "hia-mcp-service", "original_public_tool_count": original_count,
        "controller_schema": "hepta.hia.mcp.controller.v26",
        "controller_role_names": sorted(CONTROLLER_FILES), "catalog_extension": EXTENSION,
        "original_catalog_replaced": False, "runtime_arguments": ARGUMENTS,
    }
    require(type(value) is dict and set(value) == set(fixed) | {
        "files", "original_products", "source_files"}, "release profile fields differ")
    for key, expected in fixed.items():
        require(type(value[key]) is type(expected) and value[key] == expected,
                "release profile selection differs: " + key)
    for key, names in (("files", {*PRODUCTS.values(), EXTENSION}),
                       ("original_products", set(PRODUCTS))):
        rows = value[key]
        require(type(rows) is dict and set(rows) == names
                and all(is_pin(pin) for pin in rows.values()), "profile product identity differs: " + key)
    sources = value["source_files"]
    captured = set(source_paths(selected_specifications())[1])
    require(type(sources) is dict and set(sources) == captured,
            "profile differs from the complete captured source domain")
    for name, pin in sources.items():
        require(type(name) is str and not name.startswith("/") and "\\" not in name
                and all(part not in ("", ".", "..") for part in name.split("/"))
                and len(name.encode("ascii")) <= 4095 and is_pin(pin),
                "invalid profile source identity")
    require(value["files"][EXTENSION] == sources["docs/" + EXTENSION],
            "installed extension differs from its declared source")
    return value


def admit_installed_selection(raw, profile, profile_sha256):
    require(type(raw) is bytes and 0 < len(raw) <= 65536 and is_pin(profile_sha256),
            "invalid installed default selection extent or profile pin")
    value = strict_json(raw)
    expected = {**selection_fields(), "files": {
        DEFAULT_ENTRY: profile["files"][PRODUCTS["hia-mcp-service"]],
        COMPATIBILITY_ENTRY: profile["original_products"]["hia-mcp-service"],
        PROFILE: profile_sha256,
        EXTENSION: profile["files"][EXTENSION],
    }}
    require(exact_value(value, expected), "installed default and compatibility selections differ")
    return value


def source_state(source, head, tree):
    require(re.fullmatch("[0-9a-f]{40}", head) is not None
            and re.fullmatch("[0-9a-f]{40}", tree) is not None, "explicit source commit/tree required")
    def git(*args):
        return subprocess.check_output(
            ["/usr/bin/git", "--no-replace-objects", "-C", str(source), *args],
            env={"PATH": "/usr/bin:/bin", "GIT_NO_LAZY_FETCH": "1", "GIT_OPTIONAL_LOCKS": "0"},
            timeout=20)
    require(git("rev-parse", "HEAD", "HEAD^{tree}").decode("ascii").splitlines() == [head, tree]
            and git("status", "--porcelain", "--untracked-files=no") == b"",
            "profile consumer requires the selected clean source")
    return git


def bind_installed_profile(*, release, source, installation, expected_source_head, expected_source_tree,
                           expected_profile_sha256, runtime_config, expected_config_sha256,
                           expected_installed_config_sha256, controller_manifest, expected_manifest_sha256,
                           worker_install_receipt, expected_worker_install_receipt_sha256,
                           expected_package_sha256, expected_worker_entry_sha256):
    paths = tuple(map(Path, (release, source, installation, runtime_config, controller_manifest,
                            worker_install_receipt)))
    require(all(path.is_absolute() for path in paths), "installed profile paths must be explicit and absolute")
    release, source, installation, runtime_config, controller_manifest, worker_install_receipt = paths
    require(all(is_pin(value) for value in (expected_profile_sha256, expected_config_sha256,
                                            expected_installed_config_sha256, expected_manifest_sha256,
                                            expected_worker_install_receipt_sha256,
                                            expected_package_sha256, expected_worker_entry_sha256)),
            "expected installation pins required")
    git = source_state(source, expected_source_head, expected_source_tree)
    captured = {}
    def take(path, maximum=64 << 20, *, mode=None, expected=None):
        raw, pin = bound_file(path, maximum, mode=mode, expected=expected)
        captured[str(path)] = (raw, pin)
        return raw, pin
    raw, profile_pin = take(release / PROFILE, 1 << 20, mode=0o400, expected=expected_profile_sha256)
    profile = admit_profile(raw)
    products = {}
    for name, expected in {**profile["files"], **profile["original_products"]}.items():
        data, pin = take(release / name, mode=0o400 if name == EXTENSION else 0o500, expected=expected)
        if name != EXTENSION:
            require(data[:7] == b"\x7fELF\x02\x01\x01" and data[16:20] == b"\x02\x00\x3e\x00",
                    "selected product is not a native Linux x86-64 ELF")
        products[name] = pin
    source_pins = {}
    for name, expected in profile["source_files"].items():
        data, pin = take(source / name, 1 << 20, expected=expected)
        record = git("ls-tree", "-z", expected_source_head, "--", name)
        require(record.count(b"\0") == 1 and record.endswith(b"\0"), "missing exact profile source Git object")
        metadata, actual_name = record[:-1].split(b"\t", 1)
        mode, kind, blob = metadata.decode("ascii").split()
        require(actual_name.decode("ascii") == name and kind == "blob" and mode in ("100644", "100755")
                and ("100755" if pin["mode"] & 0o111 else "100644") == mode
                and sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest() == blob,
                "profile source bytes or mode differ from the selected commit")
        source_pins[name] = {**pin, "git_blob": blob}
    extension = strict_json(captured[str(release / EXTENSION)][0])
    require(type(extension) is dict and extension.get("contract") == CONTRACT
            and extension.get("schema") == "hepta.hia.job-control-catalog-extension.v1"
            and extension.get("original_catalog_replaced") is False
            and extension.get("whole_runtime_replaced") is False
            and {row["name"] for row in extension.get("additional_tools", [])} == set(NAMES)
            and len(extension.get("additional_tools", [])) == 2, "selected versioned tool catalog differs")
    manifest_raw, manifest_pin = take(controller_manifest, 16384, mode=0o400, expected=expected_manifest_sha256)
    manifest = strict_json(manifest_raw)
    require(type(manifest) is dict and set(manifest) == {"schema", "files"}
            and manifest["schema"] == profile["controller_schema"]
            and type(manifest["files"]) is dict and set(manifest["files"]) == set(CONTROLLER_FILES)
            and all(is_pin(value) for value in manifest["files"].values()),
            "selected controller is not the original complete v26 installation")
    controller = controller_manifest.parent
    roles = {}
    for name, expected in manifest["files"].items():
        data, pin = take(controller / name, ROLE_LIMITS[name],
                         mode=0o400 if name == "HIA_AGENT_NATIVE_TOOL_CATALOG.json" else 0o500,
                         expected=expected)
        if name == "HIA_AGENT_NATIVE_TOOL_CATALOG.json":
            require(data == captured[str(source / ORIGINAL_CATALOG)][0], "installed original catalog differs")
        else:
            require(data[:7] == b"\x7fELF\x02\x01\x01", "installed controller role is not native")
        roles[name] = pin
    config_raw, config_pin = take(runtime_config, 1 << 20, mode=0o600, expected=expected_config_sha256)
    config = strict_json(config_raw)
    require(type(config) is dict and type(config.get("hia_worker")) is dict
            and type(config.get("hosts")) is dict, "installed Worker configuration is absent")
    installed_config_raw, installed_config_pin = take(installation / "runtime-config.json", 1 << 20,
        mode=0o600, expected=expected_installed_config_sha256)
    installed_config = strict_json(installed_config_raw)
    require(type(installed_config) is dict and "state_dir" in config and "state_dir" in installed_config
            and exact_value({key: value for key, value in config.items() if key != "state_dir"},
                            {key: value for key, value in installed_config.items() if key != "state_dir"}),
            "profile config changed the installed Worker or host authority")
    require(type(config["state_dir"]) is str and Path(config["state_dir"]).is_absolute()
            and ".." not in Path(config["state_dir"]).parts,
            "profile controller state must have an explicit absolute namespace")
    worker = config["hia_worker"]
    require(type(worker.get("host")) is str and worker["host"] in config["hosts"], "configured Worker host absent")
    host = config["hosts"][worker["host"]]
    require(type(host) is dict and host.get("platform") == "linux"
            and host.get("execution_mode") == "operator" and host.get("allow_execute") is True
            and host.get("allow_write") is True and host.get("allow_detached_fallback") is False,
            "installed Worker policy is not the original strict native operator domain")
    jobs = host.get("native_jobs")
    require(type(jobs) is dict and set(jobs) == set(JOB_ROLES), "installed native job roles are incomplete")
    for key, role in JOB_ROLES.items():
        require(jobs[key] == {"executable": str(controller / role), "sha256": manifest["files"][role]},
                "runtime config refers to another installed controller role")
    require(controller.parent == installation / "controller" and is_pin(controller.name)
            and worker.get("python_executable") == str(installation / "hia-agent-worker")
            and worker.get("native_helpers_manifest") == str(installation / "worker.json")
            and all(is_pin(worker.get(key)) for key in
                    ("worker_sha256", "backend_sha256", "catalog_sha256", "native_helpers_sha256")),
            "profile selection requires the real installed Worker, not a replacement workload")
    require(worker["catalog_sha256"] == profile["source_files"][ORIGINAL_CATALOG], "Worker catalog differs")
    _, worker_profile_pin = take(installation / "worker.json", mode=0o400,
                                 expected=worker["native_helpers_sha256"])
    result_raw, install_result_pin = take(worker_install_receipt, 262144,
                                         expected=expected_worker_install_receipt_sha256)
    install_result = validate_worker_install_record(strict_json(result_raw), installation=installation,
        controller_manifest=controller_manifest, manifest_sha256=expected_manifest_sha256,
        config_sha256=expected_installed_config_sha256, helper_sha256=worker["native_helpers_sha256"],
        package_sha256=expected_package_sha256, worker_entry_sha256=expected_worker_entry_sha256)
    worker_profiles = {}
    for kind in WORKER_KINDS:
        key = "native_" + kind.replace("-", "_") + "_worker_sha256"
        _, worker_profiles[kind] = take(installation / (kind + "-worker.json"), 64 << 20, mode=0o400,
                                        expected=install_result[key])
    entry, worker_entry_pin = take(installation / "hia-agent-worker", mode=0o500,
                                  expected=expected_worker_entry_sha256)
    require(entry[:7] == b"\x7fELF\x02\x01\x01", "installed Worker entry is not native")
    selection_raw, selection_pin = take(installation / INSTALLED_SELECTION, 65536, mode=0o400)
    selection = admit_installed_selection(selection_raw, profile, expected_profile_sha256)
    default_products = {}
    for name, expected in selection["files"].items():
        _, default_products[name] = take(installation / name, mode=(
            0o500 if name in (DEFAULT_ENTRY, COMPATIBILITY_ENTRY) else 0o400), expected=expected)
    for path, (data, pin) in captured.items():
        require(read_file(Path(path), max(len(data), 1))[0:2] == (data, pin), "installed profile input changed")
    source_state(source, expected_source_head, expected_source_tree)
    service = installation / DEFAULT_ENTRY
    return {
        "schema": "hepta.hia.job-control-installed-selection.v1", "contract": CONTRACT,
        "source_head": expected_source_head, "source_tree": expected_source_tree,
        "profile": profile_pin, "products": products, "source_files": source_pins,
        "runtime_config": config_pin, "installed_runtime_config": installed_config_pin,
        "private_controller_state_selected": config["state_dir"] != installed_config["state_dir"],
        "controller_manifest": manifest_pin, "controller_roles": roles,
        "worker_profile": worker_profile_pin, "worker_entry": worker_entry_pin,
        "worker_install_receipt": install_result_pin, "worker_profiles": worker_profiles,
        "package_sha256": expected_package_sha256,
        "installed_default_selection": selection_pin, "installed_default_products": default_products,
        "selected_worker_protocol": "03", "selected_installed_entry": DEFAULT_ENTRY,
        "argv": [str(service), str(runtime_config), expected_config_sha256,
                 str(controller_manifest), expected_manifest_sha256],
        "whole_release_qualified": False, "installed_worker_execution_qualified": False,
        "public_lifecycle_qualified": False, "original_fourteen_route_profile_qualified": False,
        "selection_scope": "exact protocol-03 installed default and source bytes only; execute both complete profiles separately",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("release", "source", "installation", "runtime-config", "controller-manifest",
                 "worker-install-receipt", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    for name in ("expected-source-head", "expected-source-tree", "expected-profile-sha256",
                 "expected-config-sha256", "expected-installed-config-sha256", "expected-manifest-sha256",
                 "expected-worker-install-receipt-sha256", "expected-package-sha256",
                 "expected-worker-entry-sha256"):
        parser.add_argument("--" + name, required=True)
    args = vars(parser.parse_args())
    target = args.pop("output")
    result = bind_installed_profile(**args)
    raw = (json.dumps(result, indent=2, sort_keys=True) + "\n").encode("utf-8")
    with target.open("xb") as stream:
        stream.write(raw)
    target.chmod(0o600)
    print(json.dumps({"output": str(target), "bytes": len(raw), "sha256": digest(raw),
                      "argv": result["argv"], "public_lifecycle_qualified": False}, sort_keys=True))


if __name__ == "__main__":
    main()
