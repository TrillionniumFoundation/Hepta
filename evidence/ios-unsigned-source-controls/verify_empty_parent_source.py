"""Read the original complete 7a6 source corpus; execute no compiler or HIA.

Reproduce the retained one-byte lower-bound refusal, then exercise the exact
zero-byte repair against all 3,926 original Git blobs and filesystem modes.
The complete physical readback remains private at the caller's new output.
Only RESULT.json is intended for public evidence.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import time
import types

OLD_SHA256 = "504555e06376b30a55cba6bc67d140f2b55c1d29a55ec6c5fc010e62911d56d5"
OLD = b'sum(integer(r["bytes"], 1, 8 << 20) for r in rows) == 53264775'
NEW = b'sum(integer(r["bytes"], 0, 8 << 20) for r in rows) == 53264775'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def module(raw, path, name):
    value = types.ModuleType(name)
    value.__file__ = str(path)
    exec(compile(raw, str(path), "exec"), value.__dict__)
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=False, exist_ok=False)
    started = time.monotonic_ns()
    builder = args.source / "tools/build_hia_ios_unsigned_app.py"
    raw = builder.read_bytes()
    require(raw.count(NEW) == 1 and OLD not in raw, "repair extent differs")
    retained = raw.replace(NEW, OLD)
    require(sha256(retained).hexdigest() == OLD_SHA256,
            "whole retained builder cannot be reconstructed exactly")
    fixed = module(raw, builder, "empty_source_fixed")
    old = module(retained, builder, "empty_source_retained")
    app_pins_path = args.source / "examples/hia_apple/IOS_APP_SOURCE_PINS.json"
    app_pins = app_pins_path.read_bytes()
    app_before, captured = fixed.admit_app_sources(
        args.source, app_pins_path, sha256(app_pins).hexdigest())
    manifest = captured["examples/hia_apple/IOS_PARENT_SOURCE_PINS.json"]["raw"]
    document = fixed.closed_json(manifest)
    empty = [row for row in document["files"] if row["bytes"] == 0]
    require(empty == [{"path": "tests/__init__.py", "bytes": 0,
                       "git_blob": "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
                       "mode": "100644"}], "retained empty-source inventory differs")
    try:
        old.admit_parent_sources(args.bundle, manifest)
    except ValueError as error:
        require(str(error) == "invalid exact integer", "retained refusal changed")
        retained_error = str(error)
    else:
        raise AssertionError("retained lower bound unexpectedly accepted original sources")
    bounds = []
    for value in (-1, False, True, 0.0, (8 << 20) + 1):
        try:
            fixed.integer(value, 0, 8 << 20)
        except ValueError:
            bounds.append({"type": type(value).__name__, "value": value, "refused": True})
        else:
            raise AssertionError("invalid size type or bound accepted")
    require(fixed.integer(0, 0, 8 << 20) == 0, "zero-byte source refused")
    first = fixed.admit_parent_sources(args.bundle, manifest)
    second = fixed.admit_parent_sources(args.bundle, manifest)
    require(first == second, "original complete source or physical inventory changed")
    app_after, _ = fixed.admit_app_sources(
        args.source, app_pins_path, sha256(app_pins).hexdigest())
    require(app_before == app_after and builder.read_bytes() == raw,
            "app source or manifest changed during admission")
    rows = first["files"]
    require(len(rows) == 3926 and sum(row["bytes"] for row in rows) == 53264775,
            "complete original source scope changed")
    logical = [{"path": row["path"], "bytes": row["bytes"],
                "sha256": row["sha256"], "git_blob": row["git_blob"],
                "mode": next(item["mode"] for item in document["files"]
                             if item["path"] == row["path"])} for row in rows]
    private_raw = json.dumps({"parent_source": first, "app_source": app_before},
                             sort_keys=True, indent=2).encode() + b"\n"
    (args.output / "PRIVATE-PHYSICAL-READBACK.json").write_bytes(private_raw)
    result = {
        "schema": "hepta.hia.ios-empty-parent-source-regression.v1",
        "scope": "source-only-original-corpus-admission", "passed": True,
        "retained_builder_sha256": OLD_SHA256,
        "fixed_builder_sha256": sha256(raw).hexdigest(),
        "app_source_manifest_sha256": sha256(app_pins).hexdigest(),
        "parent_commit": fixed.PARENT, "parent_tree": fixed.PARENT_TREE,
        "parent_manifest_sha256": sha256(manifest).hexdigest(),
        "retained_failure": {"raised": "ValueError", "message": retained_error,
                             "remote_job_id": "1a2418193f3-e37d-a015",
                             "remote_request_git_blob": "b5dbd2b84aa447fce9d66904b680e02a7a1ad1e1",
                             "remote_stderr_git_blob": "d32c0ad9fe80a43647f5b4f81cd93d659c7bfe15"},
        "source_files": len(rows), "source_bytes": sum(row["bytes"] for row in rows),
        "complete_source_reads": 2, "empty_source_rows": empty,
        "complete_bytes_git_modes_and_physical_before_after_equal": True,
        "logical_source_inventory_sha256": sha256(fixed.canonical(logical)).hexdigest(),
        "private_physical_readback_sha256": sha256(private_raw).hexdigest(),
        "invalid_size_controls": bounds, "zero_size_accepted": True,
        "four_app_sources_unchanged": True,
        "whole_builder_forward_inverse_equal": True,
        "elapsed_ns": time.monotonic_ns() - started,
        "compiler_calls": 0, "native_target_calls": 0, "tcp_calls": 0,
        "ios_app_built": False, "ios_installed": False, "ios_execution": False,
    }
    encoded = json.dumps(result, sort_keys=True, indent=2).encode() + b"\n"
    (args.output / "RESULT.json").write_bytes(encoded)
    print(encoded.decode(), end="")


if __name__ == "__main__":
    main()
