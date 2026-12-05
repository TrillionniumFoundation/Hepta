"""Preserve actual preparation products without granting qualification.

Only the fixed 1910 native paths, two development metadata outputs and one
reviewed admission-policy alias may be read as products. The alias remains
outside the original 1912-entry pin maps. The original preparation and zero-
difference gate are not rerun or relaxed. Flat payload members plus their exact
repository paths and modes permit independent reconstruction of actual bytes.
"""
from pathlib import Path
from hashlib import sha1, sha256
import argparse
import json
import os
import re
import stat
import struct
import subprocess
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.capture_hia_native_source_manifest import (
    MAXIMUM_SOURCE_BYTES, SourceTree, file_identity, pin, publish_new, relative_parts, require, unique,
)

SCHEMA = "hepta.hia.native-preparation-products.v1"
AUTHORITY = "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"
AUTHORITY_PIN = {"bytes": 115086, "sha256": "6c78183b76f8e322552a43a31c5be2a3fa9cafd94ec64a939c06411d5e377e45"}
PROFILE = "inline-read-guarded-word-c2-1910"
DEVELOPMENT = (
    "examples/hia_bootstrap/cold_build_plans/build-plan.json",
    "examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json",
)
DEVELOPMENT_ALIAS = "examples/hia_bootstrap/cold_report_admit.hepta"
ALIAS_NATIVE_SOURCE = "examples/hia_bootstrap/source_release_cold_admit.hepta"
RECEIPTS = ("report.json", "before-source-pins.json", "after-source-pins.json")
MAXIMUM_RECEIPT_BYTES = 4 * 1024 * 1024


def _json(raw):
    return json.loads(raw, object_pairs_hook=unique)


def _encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def _optional(reader, name, maximum=MAXIMUM_RECEIPT_BYTES):
    require(len(relative_parts(name)) == 1, "optional observation requires a fixed local filename")
    reader.verify()
    try:
        before = os.stat(name, dir_fd=reader.descriptor, follow_symlinks=False)
    except FileNotFoundError:
        reader.verify()
        return None
    raw, info = reader.read(name, maximum)
    require(file_identity(before) == file_identity(info), "optional input changed during capture")
    return raw, info


def _receipts(directory, names):
    try:
        directory.lstat()
    except FileNotFoundError:
        return {name: None for name in names}
    with SourceTree(directory) as reader:
        return {name: _optional(reader, name) for name in names}


def _product(reader, name):
    if name not in DEVELOPMENT and name != DEVELOPMENT_ALIAS:
        return reader.read(name)
    reader.verify()
    with SourceTree(reader.source / Path(name).parent) as parent:
        result = _optional(parent, Path(name).name, MAXIMUM_SOURCE_BYTES)
    reader.verify()
    return result


def _same_capture(left, right):
    return (left is None and right is None) or (
        left is not None and right is not None and left[0] == right[0]
        and file_identity(left[1]) == file_identity(right[1]))


def _pin_value(value):
    require(type(value) is dict and set(value) == {"bytes", "sha256"}
            and type(value["bytes"]) is int and 0 <= value["bytes"] <= MAXIMUM_SOURCE_BYTES
            and type(value["sha256"]) is str
            and re.fullmatch("[0-9a-f]{64}", value["sha256"]) is not None,
            "invalid preparation source pin")
    return value


def _pin_map(raw, names, *, allow_missing):
    value = _json(raw)
    require(type(value) is dict and set(value) == set(names),
            "preparation pin map differs from the fixed author output domain")
    for name, entry in value.items():
        if entry is None:
            require(name in allow_missing, "required native source has no before pin")
        else:
            _pin_value(entry)
    return value


def _git(source, *arguments):
    return subprocess.check_output(
        ["/usr/bin/git", "--no-replace-objects", *arguments], cwd=source, timeout=30)


def _identity(source, expected):
    identity = {
        "head": _git(source, "rev-parse", "HEAD").decode().strip(),
        "tree": _git(source, "rev-parse", "HEAD^{tree}").decode().strip(),
        "tracked_status": _git(source, "status", "--porcelain=v1", "--untracked-files=no").decode(),
    }
    require(identity["head"] == expected, "preparation products belong to a different Git head")
    return identity


def _tracked_changes(source):
    raw = _git(source, "diff", "--no-ext-diff", "--no-textconv", "--no-renames",
               "--name-only", "-z", "HEAD", "--")
    names = [name.decode("utf-8") for name in raw.split(b"\0") if name]
    require(len(names) == len(set(names)), "duplicate tracked source change")
    return sorted(names)


def _alias_git_before(source, tracked):
    row = tracked.get(DEVELOPMENT_ALIAS)
    require(row is not None and row[0] in ("100644", "100755") and row[1] == "blob",
            "reviewed development alias must be a committed regular file")
    size = int(_git(source, "cat-file", "-s", row[2]))
    require(0 <= size <= MAXIMUM_SOURCE_BYTES, "original development alias exceeds source bounds")
    raw = _git(source, "cat-file", "blob", row[2])
    require(len(raw) == size and sha1(b"blob " + str(size).encode() + b"\0" + raw).hexdigest() == row[2],
            "original development alias Git bytes differ")
    return {"path": DEVELOPMENT_ALIAS, "git_mode": row[0], "git_blob": row[2], **pin(raw)}


def _committed_inputs(source, source_input, identity, paths, before, authority_raw):
    captured = _receipts(source_input, ("report.json", "source-manifest.hiasxm"))
    require(all(captured.values()), "complete original committed input capture is required")
    report_raw = captured["report.json"][0]
    manifest = captured["source-manifest.hiasxm"][0]
    report = _json(report_raw)
    clean = dict(identity, tracked_status="")
    require(report["schema"] == "hepta.hia.committed-native-input-manifest.v1"
            and report["source_before"] == report["source_after"] == clean
            and report["all_git_blob_and_descriptor_bytes_verified"] is True
            and report["authority"] == pin(authority_raw)
            and report["authority_profile"] == {
                "name": PROFILE, "paths": 1910, "complete_authority": AUTHORITY_PIN},
            "original input capture does not bind the selected source")
    tracked = {}
    for record in _git(source, "ls-tree", "-r", "-z", identity["head"]).split(b"\0"):
        if record:
            metadata, name = record.split(b"\t", 1)
            mode, kind, blob = metadata.decode().split()
            tracked[name.decode()] = (mode, kind, blob)
    rows = report["files"]
    require(type(rows) is list and len(rows) == len(paths),
            "original complete native file inventory differs")
    framed = []
    for name, row in zip(paths, rows):
        require(type(row) is dict and set(row) == {
            "path", "git_mode", "git_blob", "bytes", "sha256"}
            and row["path"] == name
            and tracked.get(name) == (row["git_mode"], "blob", row["git_blob"])
            and row["git_mode"] in ("100644", "100755"),
            "original captured path or Git blob differs")
        expected = _pin_value({key: row[key] for key in ("bytes", "sha256")})
        require(before[name] == expected, "preparation before pin differs from committed input")
        encoded = name.encode("ascii")
        framed.append(struct.pack("<2Q", len(encoded), expected["bytes"])
                      + bytes.fromhex(expected["sha256"]) + encoded)
    expected_manifest = b"HIASXM01" + struct.pack("<3Q", len(paths), 1, 0) + b"".join(framed)
    require(manifest == expected_manifest and report["manifest"] == pin(manifest),
            "original complete input manifest differs")
    return captured, {row["path"]: (row["git_mode"], row["git_blob"]) for row in rows}, tracked


def capture(source, preparation, source_input, expected_head, output):
    source, preparation, source_input, output = map(Path, (source, preparation, source_input, output))
    for directory in (source, preparation, source_input, output):
        require(directory.is_absolute() and ".." not in directory.parts, "absolute directory required")
    require(not output.is_relative_to(source), "diagnostic output must remain outside source")
    require(re.fullmatch("[0-9a-f]{40}", expected_head) is not None, "exact Git head required")
    identity = _identity(source, expected_head)
    tracked_changes = _tracked_changes(source)
    receipts = _receipts(preparation, RECEIPTS)
    result = {
        "schema": SCHEMA, "status": "not_started",
        "source": str(source), "base_commit": expected_head,
        "source_identity_before": identity,
        "tracked_changed_paths": tracked_changes,
        "complete_preparation_snapshot": False,
        "whole_cold_qualified": False, "whole_native_delivery_qualified": False,
        "production_authority_granted": False, "producer_rerun": False,
        "scope": "diagnostic actual author products; final frozen source must be qualified afresh",
        "files": [], "missing_paths": [],
        "receipts": {name: pin(value[0]) if value is not None else None
                     for name, value in receipts.items()},
    }
    publications = [("preparation-" + name, value[0])
                    for name, value in receipts.items() if value is not None]
    if receipts["before-source-pins.json"] is None:
        result["reason"] = "preparation before-source snapshot is absent"
        result["source_identity_after"] = _identity(source, expected_head)
        require(result["source_identity_after"] == identity, "source identity changed during capture")
        require(_tracked_changes(source) == tracked_changes, "tracked source changes changed during capture")
        current_receipts = _receipts(preparation, RECEIPTS)
        require(all(_same_capture(value, current_receipts[name])
                    for name, value in receipts.items()), "preparation receipts changed during capture")
        publish_new(output, [*publications, ("report.json", _encoded(result))])
        return result

    with SourceTree(source) as reader:
        authority_raw, authority_info = reader.read(AUTHORITY, 1048576)
        require(pin(authority_raw) == AUTHORITY_PIN, "unreviewed complete native authority")
        authority = _json(authority_raw)
        require(type(authority) is dict and set(authority) == {"schema", "paths"}
                and authority["schema"] == "hepta.hia.native-source-authority.v1",
                "native authority schema differs")
        paths = authority["paths"]
        require(type(paths) is list and len(paths) == 1910
                and all(type(name) is str for name in paths)
                and paths == sorted(set(paths)) and not set(paths).intersection(DEVELOPMENT),
                "complete fixed native author domain differs")
        for name in paths:
            relative_parts(name)
        names = sorted([*paths, *DEVELOPMENT])
        require(ALIAS_NATIVE_SOURCE in paths and DEVELOPMENT_ALIAS not in names,
                "reviewed alias/native relation differs from the fixed domain")
        require(set(tracked_changes) <= set(names) | {DEVELOPMENT_ALIAS},
                "unreviewed tracked source change outside author output domain: "
                + repr(sorted(set(tracked_changes) - set(names) - {DEVELOPMENT_ALIAS})))
        before = _pin_map(receipts["before-source-pins.json"][0], names, allow_missing=DEVELOPMENT)
        after_capture = receipts["after-source-pins.json"]
        after = _pin_map(after_capture[0], names, allow_missing=()) if after_capture else None
        inputs, git_sources, tracked = _committed_inputs(source, source_input, identity, paths, before, authority_raw)
        alias_before = _alias_git_before(source, tracked)
        publications.extend(("input-" + name, value[0]) for name, value in inputs.items())
        preparation_report = _json(receipts["report.json"][0]) if receipts["report.json"] else {}
        require(type(preparation_report) is dict
                and preparation_report.get("base_commit") == expected_head
                and preparation_report.get("source") == str(source),
                "preparation report belongs to a different source")
        complete = preparation_report.get("passed") is True and after is not None
        if complete:
            require(preparation_report.get("schema") == "hepta.hia.current-native-source-preparation.v1"
                    and preparation_report.get("source_count") == 1910
                    and preparation_report.get("frontend_vm_profile") == "inline-read-guarded-word-c2-v1",
                    "complete preparation profile differs")
            for key, domain in (("changed_sources", paths), ("changed_development_artifacts", DEVELOPMENT)):
                declared = preparation_report.get(key)
                require(type(declared) is list and all(type(name) is str for name in declared)
                        and len(declared) == len(set(declared))
                        and set(declared) == {name for name in domain if before[name] != after[name]},
                        "declared changed paths differ from complete source pins")

        observed, states, payloads, mode_changes = {}, {}, {}, []
        native_alias_bytes = None
        for name in names:
            product = _product(reader, name)
            if product is None:
                observed[name], states[name] = None, None
                continue
            raw, info = product
            if name == ALIAS_NATIVE_SOURCE:
                native_alias_bytes = raw
            observed[name] = pin(raw)
            states[name] = file_identity(info)
            git_mode = "100755" if info.st_mode & 0o100 else "100644"
            git_blob = sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
            mode_changed = name in git_sources and git_mode != git_sources[name][0]
            if name in git_sources:
                require((before[name] != observed[name]) == (git_blob != git_sources[name][1]),
                        "native before pin contradicts immutable Git content change")
            if mode_changed:
                mode_changes.append(name)
            if before[name] != observed[name] or mode_changed or name in DEVELOPMENT:
                member = f"product-{len(payloads):06d}.bin"
                payloads[name] = (member, raw)
                result["files"].append({
                    "path": name, "member": member, "kind": "development" if name in DEVELOPMENT else "native",
                    "changed": before[name] != observed[name], "mode_changed": mode_changed,
                    "before": before[name],
                    **observed[name], "mode": stat.S_IMODE(info.st_mode),
                    "git_mode": git_mode,
                    "git_blob": git_blob,
                })
        require(after is None or observed == after, "actual preparation bytes differ from after-source pins")
        alias_capture = _product(reader, DEVELOPMENT_ALIAS)
        require(alias_capture is not None or not complete, "complete preparation development alias is absent")
        alias_record = {"path": DEVELOPMENT_ALIAS, "native_source": ALIAS_NATIVE_SOURCE,
                        "git_before": alias_before, "present": alias_capture is not None,
                        "matches_native_bytes": False, "changed": None, "mode_changed": None}
        if alias_capture is not None:
            raw, info = alias_capture
            require(native_alias_bytes is not None and raw == native_alias_bytes,
                    "development alias differs from native admission-policy source")
            alias_pin = pin(raw)
            alias_mode = "100755" if info.st_mode & 0o100 else "100644"
            member = f"product-{len(payloads):06d}.bin"
            payloads[DEVELOPMENT_ALIAS] = (member, raw)
            alias_record.update(matches_native_bytes=True,
                                changed=alias_pin != {key: alias_before[key] for key in ("bytes", "sha256")},
                                mode_changed=alias_mode != alias_before["git_mode"])
            result["files"].append({
                "path": DEVELOPMENT_ALIAS, "member": member, "kind": "development_alias",
                "native_source": ALIAS_NATIVE_SOURCE, "matches_native_bytes": True,
                "changed": alias_record["changed"], "mode_changed": alias_record["mode_changed"],
                "before": {key: alias_before[key] for key in ("bytes", "sha256")},
                "git_before": alias_before, **alias_pin, "mode": stat.S_IMODE(info.st_mode),
                "git_mode": alias_mode,
                "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest(),
            })
        # Re-read the fixed complete domain, not paths supplied by a receipt.
        # This also detects replacement or mutation of an earlier captured file.
        for name in names:
            product = _product(reader, name)
            if product is None:
                require(observed[name] is None, "source disappeared during preparation-product capture")
            else:
                raw, info = product
                require(observed[name] == pin(raw) and states[name] == file_identity(info),
                        "source changed during preparation-product capture")
        require(_same_capture(alias_capture, _product(reader, DEVELOPMENT_ALIAS)),
                "development alias changed during preparation-product capture")
        require(_same_capture((authority_raw, authority_info), reader.read(AUTHORITY, 1048576)),
                "native authority changed during product capture")
        reader.verify()

    for directory, original in ((preparation, receipts), (source_input, inputs)):
        current = _receipts(directory, tuple(original))
        require(all(_same_capture(value, current[name]) for name, value in original.items()),
                "capture input receipt changed during product capture")
    final_identity = _identity(source, expected_head)
    require(final_identity == identity, "source Git identity changed during product capture")
    require(_tracked_changes(source) == tracked_changes, "tracked source changes changed during capture")
    missing = [name for name in names if observed[name] is None]
    if alias_capture is None:
        missing.append(DEVELOPMENT_ALIAS)
    require(set(tracked_changes) <= set(payloads) | set(missing),
            "tracked source change lacks an actual captured product or explicit absence")
    result.update(
        status="captured" if complete else "partial",
        complete_preparation_snapshot=complete,
        source_identity_after=final_identity,
        authority=pin(authority_raw), native_paths=len(paths), development_paths=list(DEVELOPMENT),
        development_aliases=[alias_record],
        actual_changed_development_aliases=[DEVELOPMENT_ALIAS]
            if alias_record["changed"] or alias_record["mode_changed"] else [],
        actual_changed_sources=[name for name in paths if before[name] != observed[name]],
        actual_changed_development_artifacts=[name for name in DEVELOPMENT if before[name] != observed[name]],
        mode_changed_sources=mode_changes,
        missing_paths=missing,
        observed_source_pins=pin(_encoded(observed)),
    )
    publications.extend(payloads[name] for name in payloads)
    publications.extend((("observed-source-pins.json", _encoded(observed)),
                         ("report.json", _encoded(result))))
    publish_new(output, publications)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--preparation", type=Path, required=True)
    parser.add_argument("--source-input", type=Path, required=True)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()
    result = capture(arguments.source, arguments.preparation, arguments.source_input,
                     arguments.expected_head, arguments.output)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()

