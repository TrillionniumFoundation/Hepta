#!/usr/bin/env python3
"""Verify all published raw records without extracting or executing any member."""
from pathlib import Path
from hashlib import sha256
import io
import json
import re
import sys
import tarfile

BASE = Path(__file__).resolve().parent
SOURCE = "f015e336b20b7a9f3c007fae892e4a7c4984fdaf"
TREE = "3ffc4a38369ccdccdea647bf379f61abe13488e2"

def require(value, message):
    if not value:
        raise ValueError(message)

def checked(row):
    path = row["path"]
    require(not Path(path).is_absolute() and ".." not in Path(path).parts, "unsafe evidence path")
    data = (BASE / path).read_bytes()
    require(len(data) == row["bytes"], "size: " + path)
    require(sha256(data).hexdigest() == row["sha256"], "digest: " + path)
    return data

def outcomes(data):
    found = {}
    for line in data.decode("utf-8").splitlines():
        match = re.match(r"^(test_.* \(.*\)) \.\.\. (ok|skipped(?: .*)?)$", line)
        if match:
            name, status = match.groups()
            require(name not in found, "duplicate method observation")
            found[name] = "skip" if status.startswith("skipped") else "pass"
    return found

def main():
    manifest = json.loads((BASE / "manifest.json").read_bytes())
    require((manifest["source"], manifest["tree"]) == (SOURCE, TREE), "source pair")
    require(manifest["scope"]["same_native_install_qualified"] is False, "component scope")
    for row in manifest["metadata"]:
        checked(row)
    records = {}
    totals = []
    for archive in manifest["archives"]:
        inventory = json.loads((BASE / archive["inventory"]).read_bytes())
        if archive["inventory_field"] is not None:
            inventory = inventory[archive["inventory_field"]]
        packed = b"".join(checked(row) for row in archive["parts"])
        require(len(packed) == archive["archive"]["bytes"], "archive size")
        require(sha256(packed).hexdigest() == archive["archive"]["sha256"], "archive digest")
        byte_count = 0
        with tarfile.open(fileobj=io.BytesIO(packed), mode="r:xz") as tar:
            members = tar.getmembers()
            require([item.name for item in members] == sorted(inventory), "complete archive membership")
            for member in members:
                require(member.isfile(), "archive contains non-regular member")
                raw = tar.extractfile(member).read()
                row = inventory[member.name]
                require(len(raw) == row["bytes"] and sha256(raw).hexdigest() == row["sha256"],
                        "member identity: " + member.name)
                require(member.mode == (row["physical"][2] & 0o7777), "member mode")
                byte_count += len(raw)
                if member.name.endswith(("controls.stderr", "report.json", "combined-comparison.json")):
                    records[(archive["name"], member.name)] = raw
        require(len(inventory) == archive["original_files"], "original file count")
        require(byte_count == archive["original_bytes"], "original byte count")
        totals.append({"name": archive["name"], "files": len(inventory), "bytes": byte_count})
    primary = records[("original", "common-A2-current-source-controls-v1/controls.stderr")]
    require(primary == records[("supplement", "primary-context/controls.stderr")], "retained primary log")
    primary_report = records[("original", "common-A2-current-source-controls-v1/report.json")]
    require(primary_report == records[("supplement", "primary-context/report.json")], "retained primary report")
    first = outcomes(primary)
    second = outcomes(records[("supplement", "remaining-eight-v1/controls.stderr")])
    require(len(first) == 168 and list(first.values()).count("pass") == 160
            and list(first.values()).count("skip") == 8, "original 160-pass/8-skip observation")
    missing = {name for name, result in first.items() if result == "skip"}
    require(set(second) == missing and set(second.values()) == {"pass"}, "exact eight supplemental methods")
    composition_raw = (BASE / manifest["composition"]).read_bytes()
    require(composition_raw == records[("supplement", "combined-comparison.json")], "archived composition bytes")
    composition = json.loads(composition_raw)
    require((composition["source"], composition["tree"]) == (SOURCE, TREE), "composition source")
    require(set(composition["actual_original_method_ids"]) == set(first), "complete original method IDs")
    require(set(composition["supplement_exact_missing_ids"]) == missing, "supplement IDs")
    require(composition["primary"]["owner_exit"] == 1 and composition["supplement"]["owner_exit"] == 0,
            "original outcomes retained")
    require(composition["single_168_method_run_claimed"] is False
            and composition["same_interpreter_claimed"] is False
            and composition["same_native_install_qualified"] is False, "qualification boundary")
    print(json.dumps({"verified": True, "source": SOURCE, "tree": TREE, "archives": totals,
                      "successful_same_source_method_observations": 168,
                      "original_failed_primary_exit_retained": 1,
                      "single_168_method_run_claimed": False, "same_native_install_qualified": False},
                     sort_keys=True))

if __name__ == "__main__":
    main()
