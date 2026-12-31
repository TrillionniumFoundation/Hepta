"""Capture one ordinary published Core for the public installation inputs.

The current native authority chooses the native path domain. Its complete
bytes, the ordinary Git tree, the original cold report and explicit tools are
reread before return. This entry publishes input references only; it executes
no producer and grants no source, cold, installation or Runtime qualification.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools import hia_current_installation_inputs as preparation
from tools import hia_current_release_source_view as sv

SCHEMA = "hepta.hia.public-current-input-capture.v1"
SCHEMA_V2 = "hepta.hia.public-current-input-capture.v2"
AUTHORITY_PATH = "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"
AUTHORITY_SCHEMA = "hepta.hia.native-source-authority.v1"
SCOPE = {**preparation.SCOPE, "producer_executions": 0,
         "source_context_captured": False, "qualification_inherited": False}
require = preparation.require
exact = preparation.exact


def common_schema(schema):
    if schema == SCHEMA:
        return preparation.COMMON_SCHEMA
    require(schema == SCHEMA_V2, "current input capture schema differs")
    return preparation.COMMON_SCHEMA_V2

def shape(value):
    exact(value, {"schema", "expected_core", "raw_commit", "source_rows",
                  "compiler", "cold_report", "tools", "environment"},
          "closed current input capture request required")
    selected_common_schema = common_schema(value["schema"])
    expected = value["expected_core"]
    if value["schema"] == SCHEMA:
        exact(expected, {"head", "tree", "parent"}, "explicit published Core identity required")
        require(all(sv.hexadecimal(expected[k], 40) for k in expected)
                and expected["head"] != expected["parent"], "invalid published Core identity")
    else:
        preparation.checked_parent_identity(expected)
    for name in ("raw_commit", "source_rows", "compiler", "cold_report"):
        sv.checked_pin(value[name], empty=False)
    # Reuse the public common validator before creating any output. The source
    # rows reference is only a shape placeholder, never admitted as a context.
    preparation.checked_common_shape({
        "schema": selected_common_schema, "context": value["source_rows"],
        **{k: value[k] for k in ("expected_core", "compiler", "cold_report",
                                "tools", "environment")},
    })
    return value


def published_rows(capture, spec):
    raw = capture.pinned(spec["raw_commit"])
    expected = spec["expected_core"]
    require(hashlib.sha1(b"commit " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
            == expected["head"], "complete raw commit differs from selected head")
    header = raw.split(b"\n\n", 1)[0].splitlines()
    if spec["schema"] == SCHEMA:
        require(header and header[0] == ("tree " + expected["tree"]).encode()
                and [line[7:].decode("ascii") for line in header if line.startswith(b"parent ")]
                == [expected["parent"]], "raw commit tree or sole parent differs")
    else:
        require(spec["schema"] == SCHEMA_V2, "current input capture schema differs")
        require(header and header[0] == ("tree " + expected["tree"]).encode(),
                "raw commit tree differs")
        preparation.admit_ordered_parents(header, expected)
    rows = sv.document(capture.pinned(spec["source_rows"]))
    require(type(rows) is dict and 1 <= len(rows) <= 16384, "complete bounded Git row map required")
    for name, row in rows.items():
        sv.relative(name)
        exact(row, {"mode", "bytes", "sha256", "blob"}, "closed current Git row required")
        require(row["mode"] in ("100644", "100755")
                and type(row["bytes"]) is int and 0 <= row["bytes"] <= 64 << 20
                and sv.hexadecimal(row["sha256"]) and sv.hexadecimal(row["blob"], 40),
                "invalid current Git row")
    require(sv.tree_hash(rows) == expected["tree"], "complete selected Git tree differs")
    return rows


def original_source(capture, rows, name):
    sv.relative(name)
    require(name in rows, "current source is absent from complete Git rows: " + name)
    path = ROOT / name
    raw = capture.read(path, limit=64 << 20)
    row = rows[name]
    observed = path.lstat()
    require(len(raw) == row["bytes"] and sv.digest(raw) == row["sha256"]
            and sv.blob(raw) == row["blob"] and observed.st_uid == os.geteuid()
            and stat.S_IMODE(observed.st_mode) == (int(row["mode"], 8) & 0o777),
            "current source bytes or ordinary Git mode differ: " + name)
    return raw


def native_map(capture, rows):
    raw = original_source(capture, rows, AUTHORITY_PATH)
    authority = sv.document(raw)
    exact(authority, {"schema", "paths"}, "closed original native authority required")
    require(authority["schema"] == AUTHORITY_SCHEMA, "original native authority schema differs")
    names = authority["paths"]
    require(type(names) is list and 1 <= len(names) <= 4096
            and all(type(name) is str for name in names)
            and names == sorted(set(names)), "complete ordered native source domain required")
    result = {}
    for name in names:
        source = original_source(capture, rows, name)
        result[name] = sv.pin(source, ROOT / name)
    return raw, {"schema": sv.NATIVE_SCHEMA, "source_inputs": result}

def capture_current(spec, output, *, deadline_ns):
    shape(spec)
    require(type(deadline_ns) is int and time.monotonic_ns() < deadline_ns,
            "actual live metadata observation deadline required")
    cap = sv.Capture()
    binding = None
    common = None
    result = {"schema": spec["schema"], "status": "FAIL", "input": spec,
              "error": None, "closure": [], **SCOPE}
    created = False
    try:
        output = preparation.independent_output(output)
        rows = published_rows(cap, spec)
        authority_raw, native = native_map(cap, rows)
        output.mkdir(mode=0o700)
        created = True
        native_ref = sv.new_file(output / "NATIVE_SOURCES.json", sv.wire(native), mode=0o600)
        identity = spec["expected_core"]
        context = {"schema": sv.CONTEXT_SCHEMA, "core": {
            "root": str(ROOT), "head": identity["head"], "tree": identity["tree"],
            "raw_commit": spec["raw_commit"], "source_rows": spec["source_rows"]},
            "native_sources": native_ref}
        context_ref = sv.new_file(output / "CONTEXT.json", sv.wire(context), mode=0o600)
        common = {"schema": common_schema(spec["schema"]), "context": context_ref,
                  **{k: spec[k] for k in ("expected_core", "compiler", "cold_report",
                                         "tools", "environment")}}
        binding = preparation.Binding(common)
        binding.admit()
        require(sv.same(binding.core.rows, rows), "complete current Core row admission differs")
        author = binding.module("tools.generate_hia_current_native_source_authority")
        require(author.ROOT == ROOT and author.SOURCE_PATH == AUTHORITY_PATH,
                "native source authority author belongs to another Core")
        paths = author.admit(authority_raw, tuple(sorted(binding.cold)),
                             tuple(native["source_inputs"]))
        require(tuple(native["source_inputs"]) == paths,
                "native source context differs from the actual cold authority")
        manifest = binding.module("tools.hia_current_worker_manifest")
        model = manifest.current_model(binding.capture, context)
        require(model["core"] == identity["head"] and model["core_tree"] == identity["tree"],
                "current manifest model belongs to another Core")
        result["model"] = sv.new_file(output / "NATIVE_MODEL.json", sv.wire(model), mode=0o600)
        result["source_capture"] = sv.new_file(output / "SOURCE_CAPTURE.json", sv.wire({
            "context": context, "source_before": binding.core.snapshot,
            "git_before": binding.core.git, "cold_selected_source_relation": binding.cold_relation}),
            mode=0o600)
        result.update(status="CAPTURED_CURRENT_INPUTS", source_context_captured=True,
                      source_count=len(rows), cold_source_count=len(binding.cold),
                      native_source_count=len(paths),
                      current_authority=sv.pin(authority_raw, ROOT / AUTHORITY_PATH))
        require(time.monotonic_ns() < deadline_ns, "metadata observation deadline expired")
    except BaseException as error:
        result["error"] = repr(error)
        result["status"] = "FAIL"
    finally:
        if binding is not None:
            result["closure"].extend(binding.close())
        try:
            cap.close()
        except BaseException as error:
            result["closure"].append({"domain": "complete input capture", "error": repr(error)})
        if result["closure"]:
            result["status"] = "FAIL"
    result["captured_inputs"] = {
        "input": cap.records, "common": binding.capture.records if binding is not None else {}}
    if time.monotonic_ns() >= deadline_ns:
        result["status"] = "FAIL"
        result["closure"].append({"domain": "metadata observation", "error": "deadline expired"})
    if created:
        result["captured_inputs"] = sv.new_file(output / "CAPTURED_INPUTS.json",
                                                sv.wire(result["captured_inputs"]), mode=0o600)
        if result["status"] == "CAPTURED_CURRENT_INPUTS":
            require(common is not None and time.monotonic_ns() < deadline_ns,
                    "complete input publication exceeds metadata observation")
            result["common"] = sv.new_file(output / "COMMON.json", sv.wire(common), mode=0o600)
        reference = sv.new_file(output / "REPORT.json", sv.wire(result), mode=0o600)
    else:
        reference = None
    require(time.monotonic_ns() < deadline_ns, "metadata observation expired after publication")
    return result, reference


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    started = time.monotonic_ns()
    deadline = started + 180_000_000_000
    cap = sv.Capture()
    result = None
    reference = None
    error = None
    closure = []
    try:
        raw = cap.read(sv.canonical(args.input), limit=64 << 20)
        result, reference = capture_current(sv.document(raw), args.output, deadline_ns=deadline)
    except BaseException as failure:
        error = repr(failure)
    finally:
        try:
            cap.close()
        except BaseException as failure:
            closure.append({"domain": "original capture request", "error": repr(failure)})
    completed = (result is not None and result["status"] == "CAPTURED_CURRENT_INPUTS"
                 and error is None and not closure and time.monotonic_ns() < deadline)
    print(json.dumps({"schema": result["schema"] if result is not None else SCHEMA, "report": reference,
        "status": "CAPTURED_CURRENT_INPUTS" if completed else "FAIL",
        "error": error, "closure": closure, "metadata_observation_seconds": 180,
        "elapsed_seconds": (time.monotonic_ns() - started) / 1e9,
        **SCOPE, "source_context_captured": completed}, sort_keys=True))
    return 0 if completed and time.monotonic_ns() < deadline else 1


if __name__ == "__main__":
    raise SystemExit(main())
