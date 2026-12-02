"""Capture the current proof's forty Git-bound source inputs without qualification.

This author writes a separate source profile. It never constructs native
products, changes the retained declaration, or grants recipe-publication credit.
"""
from __future__ import annotations

import argparse
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import re
import subprocess

from tools.generate_hia_proof_native_release import (
    ORIGINAL_GROUPS, RECEIPT, declaration, relative_data_path, source_snapshot,
)

RETAINED_DECLARATION = {
    "bytes": 97135,
    "sha256": "1125c22648288ff05e0a6e29af788c525f74a98fc1949c69cc996b6a79015e05",
}


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def git_read(root, *arguments, stdin=None):
    environment = {
        **os.environ, "GIT_OPTIONAL_LOCKS": "0", "GIT_NO_LAZY_FETCH": "1",
        "GIT_TERMINAL_PROMPT": "0", "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": "/dev/null",
    }
    result = subprocess.run(
        ["git", "-C", str(root), *arguments], input=stdin, capture_output=True,
        env=environment, check=True, timeout=30,
    )
    if result.stderr:
        raise ValueError("current proof Git read emitted a diagnostic")
    return result.stdout


def current_source_profile(root, *, expected_head, expected_tree):
    root = Path(root).resolve(strict=True)
    if any(re.fullmatch("[0-9a-f]{40}", value) is None
           for value in (expected_head, expected_tree)):
        raise ValueError("full current Git commit and tree identities are required")

    def check_head():
        actual = git_read(root, "rev-parse", "--verify", "HEAD").decode().strip()
        tree = git_read(root, "rev-parse", "--verify", "HEAD^{tree}").decode().strip()
        if (actual, tree) != (expected_head, expected_tree):
            raise ValueError("current proof source HEAD or tree differs")

    check_head()
    retained_raw, retained = declaration(root=root, receipt=RECEIPT)
    if pin(retained_raw) != RETAINED_DECLARATION:
        raise ValueError("retained proof declaration identity differs")
    if tuple(row["script"] for row in retained["original_groups"]) != ORIGINAL_GROUPS:
        raise ValueError("original twenty qualification scripts or order differ")
    names = sorted(retained["source_files"])
    for name in names:
        relative_data_path(name)
    listing = git_read(root, "ls-tree", "-r", "-z", expected_head, "--", *names)
    objects = {}
    for entry in listing.split(b"\0"):
        if not entry:
            continue
        metadata, name = entry.split(b"\t", 1)
        mode, kind, oid = metadata.decode("ascii").split()
        name = name.decode("utf-8")
        if (kind != "blob" or mode not in ("100644", "100755")
                or name in objects or re.fullmatch("[0-9a-f]{40}", oid) is None):
            raise ValueError("proof source Git entry differs")
        objects[name] = {"mode": mode, "blob": oid}
    if set(objects) != set(names) or len(names) != 40:
        raise ValueError("current Git tree does not contain the complete forty-source domain")
    request = "".join(objects[name]["blob"] + "\n" for name in names).encode("ascii")
    data = git_read(root, "cat-file", "--batch", stdin=request)
    cursor, sources = 0, {}
    for name in names:
        end = data.index(b"\n", cursor)
        oid, kind, size = data[cursor:end].decode("ascii").split()
        size = int(size)
        cursor = end + 1
        if (oid != objects[name]["blob"] or kind != "blob" or not 0 <= size <= 67108864
                or cursor + size >= len(data) or data[cursor + size] != 10):
            raise ValueError("bounded complete Git source object differs")
        raw = data[cursor:cursor + size]
        cursor += size + 1
        if sha1(b"blob " + str(size).encode() + b"\0" + raw).hexdigest() != oid:
            raise ValueError("complete proof source bytes differ from their Git object")
        sources[name] = pin(raw)
    if cursor != len(data):
        raise ValueError("unexpected trailing Git object bytes")
    modules = [{"path": row["path"], "source": sources[row["path"]]}
               for row in retained["modules"]]
    record = {"source_files": sources, "modules": modules}
    before = source_snapshot(record, root)
    for name, row in before.items():
        mode = row["identity"][2]
        if bool(mode & 0o111) != (objects[name]["mode"] == "100755"):
            raise ValueError("proof source executable mode differs from Git: " + name)
    check_head()
    if source_snapshot(record, root) != before:
        raise ValueError("current proof source identities changed during profile authoring")
    retained_after, _ = declaration(root=root, receipt=RECEIPT)
    if retained_after != retained_raw:
        raise ValueError("retained declaration changed during source-profile authoring")
    check_head()
    return {
        "schema": "hepta.hia.current-proof-source-input-profile.v1",
        "scope": "SOURCE_INPUT_IDENTITY_ONLY",
        "source": {"path": str(root), "head": expected_head, "tree": expected_tree},
        "source_file_count": 40, "module_count": 37,
        "source_files": sources, "modules": modules,
        "git_source_entries": objects, "physical_source_custody": before,
        "source_bytes_git_objects_modes_and_identities_checked": True,
        "retained_declaration": {"path": RECEIPT, **RETAINED_DECLARATION},
        "changed_sources": [name for name in names
                            if sources[name] != retained["source_files"][name]],
        "original_script_authority": [
            {"index": row["index"], "script": row["script"],
             "original_script": row["original_script"]}
            for row in retained["original_groups"]
        ],
        "native_compiler_producer_binding_still_required": True,
        "native_executed": False,
        "current_proof_native_construction_passed": False,
        "original_twenty_groups_qualified": False,
        "recipe_generation_allowed_by_this_profile": False,
        "whole_native_delivery_qualified": False,
        "historical_declaration_modified": False,
        "historical_recipe_modified": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--expected-tree", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = current_source_profile(
        args.source, expected_head=args.expected_head, expected_tree=args.expected_tree,
    )
    raw = (json.dumps(result, indent=2, sort_keys=True) + "\n").encode("utf-8")
    with args.output.open("xb") as stream:
        stream.write(raw)
    print(json.dumps({
        "profile": {"path": str(args.output), **pin(raw)},
        "source_file_count": 40, "module_count": 37,
        "changed_sources": result["changed_sources"],
        "native_executed": False, "whole_native_delivery_qualified": False,
    }, indent=2))


if __name__ == "__main__":
    main()
