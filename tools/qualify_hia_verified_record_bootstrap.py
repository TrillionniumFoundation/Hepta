"""Rebuild pinned B3 for record components and publish recoverable CI evidence.

B0 is the existing Python assembler/verifier/direct-backend trust boundary.
B1, B2, and B3 execute their preceding native generation. This component
bootstrap does not stand in for the separate full cold or retirement gates.
"""
from __future__ import annotations

import argparse
import base64
import gzip
from hashlib import sha1, sha256
import json
from pathlib import Path
import platform
import shutil
import sys
import time
import traceback

from tools.qualify_hia_selfhost import SOURCE, build_seed, compile_stage, source_manifest

EXPECTED_BYTES = 641344
EXPECTED_SHA256 = "acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9"
ROOT = Path(__file__).resolve().parents[1]
CURRENT_SOURCE = {"bytes": 475486,
                  "sha256": "d128e3db025798e802847184a95f798b6d9923c5ca5deb601bb35e009e374a6b"}
CURRENT_COMPILER = {"bytes": 646696,
                    "sha256": "cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03"}
CONSTRUCTION = "docs/HIA_NATIVE_BORROWED_U64_CONSTRUCTION_V1.json"
CONSTRUCTION_PIN = {"bytes": 117219,
                    "sha256": "84d4f4d0a182100b79dcf6e34db231f705247cf1b4f427542fca06b483613720"}


def pin(path):
    raw = Path(path).read_bytes()
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def manifest():
    value = source_manifest()
    value[Path(__file__).relative_to(ROOT).as_posix()] = pin(__file__)["sha256"]
    value[CONSTRUCTION] = pin(ROOT / CONSTRUCTION)["sha256"]
    return value


def current_compiler_binding(source):
    """Select the current source/image pair without borrowing a prior pass.

    The immutable, independently produced u64 component record fixes the
    expected image for this exact source. The bootstrap below must still build
    B0 and execute all three fresh native generations and their original checks.
    The former record compiler identity remains explicit historical data.
    """
    if type(source) is not bytes:
        raise ValueError("record bootstrap requires complete immutable compiler source")
    actual = {"bytes": len(source), "sha256": sha256(source).hexdigest()}
    if actual != CURRENT_SOURCE:
        raise ValueError("unreviewed complete record bootstrap compiler source")
    raw = (ROOT / CONSTRUCTION).read_bytes()
    if {"bytes": len(raw), "sha256": sha256(raw).hexdigest()} != CONSTRUCTION_PIN:
        raise ValueError("complete record bootstrap construction evidence differs")
    evidence = json.loads(raw)
    native = evidence["native_abi"]
    if (evidence["schema"] != "hepta.hia.borrowed-u64-native-construction.v1"
            or evidence["whole_cold_qualified"] is not False
            or evidence["whole_release_qualified"] is not False
            or native["schema"] != "hepta.hia.borrowed-u64-native-experiment.v1"
            or native["passed"] is not True or native["whole_cold_qualified"] is not False
            or native["source_root_modified_by_experiment"] is not False
            or native["experiment_source_pins"]["compiler"] != actual
            or any(native["generations"][label] != CURRENT_COMPILER
                   for label in ("experimental-B1", "experimental-B2"))):
        raise ValueError("record bootstrap source/image construction binding differs")
    return {
        "schema": "hepta.verified-record-current-source-binding.v1",
        "source": {"path": SOURCE.relative_to(ROOT).as_posix(), **actual},
        "construction": {"path": CONSTRUCTION, **CONSTRUCTION_PIN},
        "historical_expected_compiler": {"bytes": EXPECTED_BYTES, "sha256": EXPECTED_SHA256},
        "expected_compiler": dict(CURRENT_COMPILER),
        "historical_qualification_reused": False,
        "full_cold_qualification": False, "whole_program_retirement": False,
    }


def save(path, value):
    temporary = path.with_suffix(path.suffix + ".pending")
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")
    temporary.replace(path)


def bootstrap(output):
    if not __debug__:
        raise ValueError("component bootstrap requires enabled assertions")
    if sys.version_info[:2] not in ((3, 11), (3, 12), (3, 13), (3, 14)):
        raise RuntimeError("component bootstrap requires CPython 3.11 through 3.14")
    if (platform.python_implementation() != "CPython" or platform.system() != "Linux"
            or platform.machine().lower() not in ("x86_64", "amd64") or shutil.which("ld") is None):
        raise RuntimeError("the existing B0 profile requires CPython, Linux x86-64, and GNU ld")
    output = output.absolute()
    if output == ROOT or output.is_relative_to(ROOT):
        raise ValueError("bootstrap evidence must be outside the source tree")
    before = manifest()
    source = SOURCE.read_bytes()
    binding = current_compiler_binding(source)
    expected = binding["expected_compiler"]
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    save(output / "source-manifest.json", before)
    report = {
        "schema": "hepta.verified-record-component-bootstrap.v1",
        "passed": False, "scope": "PINNED_B3_COMPONENT_BOOTSTRAP",
        "full_cold_qualification": False, "whole_program_retirement": False,
        "source": {"path": str(SOURCE), "bytes": len(source), "sha256": sha256(source).hexdigest()},
        "source_manifest": before, "python": sys.version,
        "python_binary": pin(Path(sys.executable).resolve()),
        "expected_compiler": expected, "source_binding": binding,
        "generations": [], "seed": None,
    }
    started = time.monotonic_ns()
    report_path = output / "report.json"

    def unchanged():
        if SOURCE.read_bytes() != source or manifest() != before:
            raise AssertionError("component bootstrap source inputs changed")

    save(report_path, report)
    try:
        previous, seed = build_seed(output, source)
        report["seed"] = seed
        save(report_path, report)
        unchanged()
        for label in ("B1", "B2", "B3"):
            previous, receipt = compile_stage(
                output, label, previous, source,
                image_format="seed-shared" if label == "B1" else "flat-x86-64",
                workspace_fill=0x5a if label == "B3" else 0,
            )
            actual = pin(previous)
            report["generations"].append({"label": label, "path": str(previous),
                                          "artifact": actual, "native_compile_receipt": receipt})
            save(report_path, report)
            unchanged()
            if actual != report["expected_compiler"]:
                raise AssertionError({"generation": label, "expected": report["expected_compiler"], "actual": actual})
            if (receipt.get("produced_bytes") != expected["bytes"]
                    or receipt.get("produced_sha256") != expected["sha256"]
                    or receipt.get("forbidden_compiler_modules_loaded") != []
                    or receipt.get("source_unchanged") is not True):
                raise AssertionError("native generation receipt differs: " + label)
            print(json.dumps({"generation": label, "passed": True, **actual}), flush=True)
        report.update(passed=True, compiler={"path": str(previous), **pin(previous)},
                      source_inputs_unchanged=True, three_generations_byte_identical=True,
                      elapsed_ns=time.monotonic_ns() - started)
        save(report_path, report)
        print(json.dumps({"passed": True, "scope": report["scope"], "compiler": report["compiler"]}), flush=True)
        return previous
    except BaseException as error:
        report.update(error=repr(error), traceback=traceback.format_exc(),
                      elapsed_ns=time.monotonic_ns() - started)
        save(report_path, report)
        raise


def publish_file(path, prefix, extra=None):
    """Publish exact raw bytes as bounded ASCII base64; never recompress input."""
    if prefix not in ("HIA_RECORD_SOURCE_V1", "HIA_RECORD_EVIDENCE_V1", "HIA_RECORD_BOOTSTRAP_V1",
                      "HIA_RECORD_HOST_BINDING_V1"):
        raise ValueError("unknown record CI byte-stream prefix")
    path = Path(path)
    raw = path.read_bytes()
    encoded = base64.b64encode(raw).decode("ascii")
    width = 16384
    chunks = [encoded[offset:offset+width] for offset in range(0, len(encoded), width)]
    metadata = {
        "path": str(path), "bytes": len(raw), "sha256": sha256(raw).hexdigest(),
        "git_blob_sha1": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest(),
        "encoding": "base64", "chunk_characters": width, "chunks": len(chunks),
    }
    if extra:
        if set(extra) & set(metadata):
            raise ValueError("extra CI metadata cannot replace byte identity")
        metadata.update(extra)
    print(prefix + " META " + json.dumps(metadata, sort_keys=True), flush=True)
    for index, chunk in enumerate(chunks):
        print(f"{prefix} CHUNK {index:06d}/{len(chunks):06d} {chunk}", flush=True)
    print(prefix + " END " + metadata["sha256"], flush=True)
    return metadata


def _archive(directory, report):
    existing = directory / "evidence.json.gz"
    if existing.is_file():
        return existing
    documents = {p.relative_to(directory).as_posix(): json.loads(p.read_text())
                 for p in sorted(directory.rglob("*.json"))}
    logs = {p.relative_to(directory).as_posix(): p.read_text(errors="backslashreplace")
            for p in sorted(directory.rglob("*")) if p.is_file()
            and (p.suffix in (".log", ".txt") or p.name.endswith((".stdout", ".stderr")))}
    path = directory / "ci-evidence.json.gz"
    bundle = {"schema": "hepta.record-ci-retained-evidence.v1",
              "passed": report.get("passed") is True, "documents": documents, "logs": logs}
    with path.open("wb") as destination:
        with gzip.GzipFile(filename="", mode="wb", fileobj=destination, mtime=0) as stream:
            stream.write(json.dumps(bundle, sort_keys=True).encode())
    return path


def publish_evidence(directory):
    directory = Path(directory)
    for label, prefix in (("bootstrap", "HIA_RECORD_BOOTSTRAP_V1"),
                          ("components", "HIA_RECORD_EVIDENCE_V1"),
                          ("host-binding", "HIA_RECORD_HOST_BINDING_V1")):
        root = directory / label
        path = root / "report.json"
        if not path.is_file():
            print(prefix + " MISSING report.json", flush=True)
            continue
        report = json.loads(path.read_text())
        metrics = {}
        for name, gate in report.get("gate_reports", {}).items():
            values = {key: value for key, value in gate.items()
                      if type(value) in (bool, int, float) or key == "schema"}
            for key in ("cases", "paths", "throw_paths", "fault_position_controls", "literals",
                        "old_body_calls", "old_property_body_calls", "coupled_methods", "interrupt_controls"):
                if type(gate.get(key)) is list:
                    values[key + "_count"] = len(gate[key])
            metrics[name] = values
        summary = {
            "role": label, "passed": report.get("passed") is True,
            "python": report.get("python"), "scope": report.get("scope"),
            "source_inputs": report.get("source_inputs"),
            "source_inputs_unchanged": report.get("source_inputs_unchanged"),
            "source_and_compiler_unchanged": report.get("source_and_compiler_unchanged"),
            "image": report.get("image"), "extension": report.get("extension"),
            "commands": [{"label": row["label"], "returncode": row["returncode"]}
                         for row in report.get("commands", [])],
            "gate_metrics": metrics,
        }
        if label == "host-binding":
            summary.update({
                "development_candidate": report.get("development_candidate"),
                "wheel": report.get("build", {}).get("wheel"),
                "installed_record_rows": report.get("installed_record", {}).get("rows"),
                "installed_public_observation_pairs": report.get("installed_public_observation_pairs"),
                "original_public_tests_per_lane": report.get("original_public_tests_per_lane"),
                "native_old_record_body_calls": report.get("native_old_record_body_calls"),
                "refusal_controls": len(report.get("controls", [])),
                "strict_matching_cold_construction_qualified": report.get("strict_matching_cold_construction_qualified"),
                "default_command_distribution_qualified": report.get("default_command_distribution_qualified"),
                "whole_native_delivery_qualified": report.get("whole_native_delivery_qualified"),
            })
        artifact = _archive(root, report)
        metadata = publish_file(artifact, prefix, summary)
        save(directory / (label + "-published.json"), metadata)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--output", type=Path)
    group.add_argument("--publish-evidence", type=Path)
    args = parser.parse_args()
    if args.publish_evidence is not None:
        publish_evidence(args.publish_evidence)
    else:
        bootstrap(args.output)
