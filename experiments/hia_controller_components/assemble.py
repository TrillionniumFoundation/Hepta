"""Replay a private v26 installation from the measured f94386a products."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


HEAD = "f94386a753e5812a18f73afab68d749010ac271d"
TREE = "a7768d39cef0dbec630f9234afd56763db4b0ad9"
PACKAGE = "7b34d31bd1bf5a5d769843ec3902bed94d7ac6a77111e8bbf8dc5c3bddcc247b"
MANIFEST = "b0d17b125aa3a97e6439e3ea994d52fc2ceb5a55263ff58353e335726423be7f"
PINS = "ae77ef8ec1e66cf09e787ed2542c86c5d1fcd4920204bcc2ef2bb1da0d6acaff"
TOOLS = {"hia-subprocess", "hia-directory-package-build", "hia-release"}
INSTALLER = "hia-controller-install"
CATALOG = "HIA_AGENT_NATIVE_TOOL_CATALOG.json"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def manifest(pins):
    names = set(pins) - TOOLS - {INSTALLER}
    require(len(names) == 19 and len(pins) == 23, "role count")
    return (json.dumps({"schema": "hepta.hia.mcp.controller.v26",
                        "files": {k: pins[k] for k in names}},
                       sort_keys=True, separators=(",", ":")) + "\n").encode()


def summarize(directory):
    positive = directory / "action/qualification.json"
    negative = directory / "action_refusals/report.json"
    a, b = (json.loads(path.read_bytes()) for path in (positive, negative))
    pins = (directory / "pins.json").read_bytes()
    require(digest(pins) == PINS, "input inventory changed")
    inputs = json.loads(pins)
    expected = manifest(inputs)
    installed = directory / "action/controller" / PACKAGE
    require(a["status"] == b["status"] == "passed" and a["rc"] == 0
            and a["stdout_bytes"] == 96 and a["stderr_bytes"] == 0
            and a["scratch_empty"] is True and a["independent_inventory_matches"] is True
            and a["controller_package_sha256"] == PACKAGE
            and a["controller_manifest_sha256"] == digest(expected) == MANIFEST
            and a["component_sha256"] == b["component_sha256"] == inputs[INSTALLER]
            and len(a["tools"]) == 3 and {Path(t["path"]).name: t["sha256"] for t in a["tools"]}
            == {k: inputs[k] for k in TOOLS}
            and a["roles"] == json.loads(expected)["files"]
            and (installed / "hia-controller.json").read_bytes() == expected
            and set(p.name for p in installed.iterdir()) == set(a["roles"]) | {"hia-controller.json"}
            and all(digest((installed / k).read_bytes()) == v for k, v in a["roles"].items()),
            "manifest, tools or installed bytes")
    require(b["count"] == len(b["cases"]) == 36, "refusal count")
    refusals = {}
    for row in b["cases"]:
        require(row["stdout_bytes"] == row["stderr_bytes"] == row["published_entries"] == 0,
                "unexpected publication or output")
        refusals[row["case"]] = row["rc"]
    record = {"source_commit": HEAD, "source_tree": TREE, "inputs": inputs,
              "package_sha256": PACKAGE, "manifest_sha256": MANIFEST,
              "exec_count": len(a["exec_records"]), "receipt_bytes": a["stdout_bytes"],
              "qualification_sha256": digest(positive.read_bytes()),
              "refusals_sha256": digest(negative.read_bytes()), "refusals": refusals,
              "refusal_output_bytes": 0, "published_on_refusal": 0,
              "private_installation": True, "production_activated": False,
              "full_cold_chain_qualified": False, "controller_roles": 19}
    verify(record)
    return record


def verify(record):
    inputs = record["inputs"]
    names = set(json.loads(manifest(inputs))["files"])
    controls = {"unsealed_request", "unsealed_runner", "wrong_tool_pin", "wrong_role_pin",
                "expired_deadline", "duplicate_capability", "same_directory_inode",
                "nonempty_scratch", "writable_role", "bound_wrong_protocol", "nonzero_reserved",
                "legacy_request", "wrong_count", "truncated_request", "trailing_request"}
    expected = {n: 65 for n in controls | {"oversize_" + n for n in names}}
    expected.update(missing_role=74, symlink_role=74)
    require(record["refusals"] == expected and record["refusal_output_bytes"] == 0
            and record["published_on_refusal"] == 0, "refusal domain")
    require(digest((json.dumps(inputs, indent=2, sort_keys=True) + "\n").encode()) == PINS
            and record["manifest_sha256"] == digest(manifest(inputs)) == MANIFEST
            and record["package_sha256"] == PACKAGE and record["controller_roles"] == 19
            and record["source_commit"] == HEAD and record["source_tree"] == TREE
            and record["exec_count"] == 87 and record["receipt_bytes"] == 96
            and record["private_installation"] is True and record["production_activated"] is False
            and record["full_cold_chain_qualified"] is False, "stage or scope")


def checkout(root):
    def git(*args):
        return subprocess.check_output(["git", "--no-optional-locks", "--no-replace-objects", *args],
                                       cwd=root, text=True).strip()
    require(git("rev-parse", "HEAD") == HEAD and git("rev-parse", "HEAD^{tree}") == TREE
            and not git("status", "--porcelain"), "clean f94386a checkout required")


def replay(root, components, schemas, output):
    checkout(root)
    require(root != output and root not in output.parents, "external output required")
    output.mkdir(mode=0o700)
    stage = output / "release"
    stage.mkdir(mode=0o700)
    pins = {}

    def add(path, declared=None):
        require(path.is_file() and path.resolve() == path and path.name not in pins,
                "noncanonical, missing or duplicate input")
        raw = path.read_bytes()
        pin = digest(raw)
        require(declared is None or pin == declared, "input changed")
        target = stage / path.name
        with target.open("xb") as stream:
            stream.write(raw)
        target.chmod(0o400 if path.name == CATALOG else 0o500)
        pins[path.name] = pin

    for key in ("qualify_hia_controller_stdio", "qualify_hia_controller_stateful",
                "build_hia_controller_install_tools"):
        receipt = json.loads((components / key / "REPORT.json").read_bytes())
        require(receipt["complete"] is True, key)
        for row in receipt["products"].values():
            add(Path(row["path"]), row["sha256"])
    for name in ("input", "response", "proof"):
        add(schemas / ("hia-agent-mcp-" + name + "-schema"))
    add(root / "docs" / CATALOG)
    raw = (json.dumps(pins, indent=2, sort_keys=True) + "\n").encode()
    require(digest(raw) == PINS and digest(manifest(pins)) == MANIFEST, "unexpected product")
    (output / "pins.json").write_bytes(raw)
    for suffix in ("", "_refusals"):
        driver = root / "tools" / ("qualify_hia_controller_install" + suffix + ".py")
        with (output / ("log" + suffix)).open("xb") as log:
            subprocess.run([sys.executable, "-IB", driver, "--source", root, "--release", stage,
                            "--runner", stage / "hia-subprocess", "--component", stage / INSTALLER,
                            "--output", output / ("action" + suffix)], cwd=root, stdout=log,
                           stderr=subprocess.STDOUT, check=True)
    checkout(root)
    return summarize(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("source", "components", "schemas", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    a = parser.parse_args()
    result = replay(*(p.resolve() for p in (a.source, a.components, a.schemas, a.output)))
    (a.output / "controller.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print("Private installation matched all 19 roles and passed all 36 refusal cases.")
