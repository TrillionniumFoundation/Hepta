#!/usr/bin/env python3
"""Differential and supplied-object checks for the private iOS scalar experiment."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import sys

import z3

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from hepta import hia_ios_arm64_scalar as ios
from hepta.hia_arm64_object_validation import validate_arm64_scalar_object
from hepta.hia_program import verify_program
from tests.test_hia_arm64_scalar import scalar_document
from tools.qualify_hia_macos_arm64_scalar import canonical, fixtures

ADMIT, PACK, LOWER, WRITE = (
    "core_admission", "arm64_scalar_packet", "arm64_scalar_lowering", "arm64_object_container",
)


def require(condition, label):
    if not condition:
        raise ValueError(label)


def digest(data):
    return sha256(data).hexdigest()


def check_build(work):
    for ledger in ("inputs", "sources", "products", "sample"):
        for line in (HERE / (ledger + ".sha256")).read_text().splitlines():
            expected, name = line.split("  ")
            path = work / name
            require(path.is_file() and not path.is_symlink(), name)
            require(digest(path.read_bytes()) == expected, name)
    for name in ("ios.patch", "portable.json"):
        require((HERE / name).read_bytes() == (work / name).read_bytes(), name)
    for name in (ADMIT, PACK, LOWER, WRITE):
        original = HERE.parents[1] / "examples" / "hia_bootstrap" / (name + ".hepta")
        require(original.read_bytes() == (work / "src" / original.name).read_bytes(), name)
        require((work / "bin" / name).read_bytes() == (work / "compare" / name).read_bytes(), name)


def stage(work, name, data, expected=0):
    result = subprocess.run(
        [work / "bin" / name], input=data, capture_output=True,
        env={"PATH": "", "LC_ALL": "C"}, timeout=10,
    )
    require(result.returncode == expected and not result.stderr,
            (name, digest(data), result.returncode, expected, result.stderr[:80]))
    require(bool(result.stdout) == (expected == 0 and name != ADMIT), (name, "output presence"))
    return result.stdout


def packets(work, source):
    stage(work, ADMIT, source)
    packet = stage(work, PACK, source)
    envelope = stage(work, LOWER, packet)
    require(packet.startswith(b"HIAIOS01"), "scalar packet tag")
    require(envelope.startswith(b"HIAA64O1" + struct.pack("<Q", 3)), "iOS device command")
    return packet, envelope


def positive(work, document):
    source = canonical(document)
    packet, envelope = packets(work, source)
    obj = stage(work, WRITE, envelope)
    # The native pipeline has already returned the complete object.
    program = verify_program(source)
    hosted = ios.emit_ios_arm64_scalar_object(program)
    require(obj == hosted.object_bytes, "native and hosted object equality")
    result = validate_arm64_scalar_object(source, obj, target=ios.TARGET)
    require(result["ok"] and result["status"] == "smt_validated_not_executed", result.get("error"))
    require(result["object_binding"]["object_sha256"] == digest(obj), "supplied object identity")
    require(result["object_binding"]["target"] == ios.TARGET, "target")
    require([row["result"] for row in result["obligations"]] == ["sat"] + ["unsat"] * 4,
            "unexpected solver result")
    return {"name": hosted.exports[0], "source_sha256": digest(source),
            "packet_bytes": len(packet), "envelope_bytes": len(envelope),
            "object_bytes": len(obj), "object_sha256": digest(obj)}


def negative(work, source):
    seen = []

    def refuse(label, name, data, expected=3):
        stage(work, name, data, expected)
        seen.append([label, name, expected])

    refuse("incomplete JSON", ADMIT, b"{", 2)
    refuse("missing Core", ADMIT, b"{}")
    refuse("overlong symbol", ADMIT, canonical(scalar_document(name="n" * 129)))
    doc = scalar_document()
    doc["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"] = 256
    refuse("u8 overflow", ADMIT, canonical(doc))
    for label, document in (("seven parameters", scalar_document(count=7)),
                            ("65 operations", scalar_document(operations=65))):
        raw = canonical(document)
        stage(work, ADMIT, raw)
        refuse(label, PACK, raw)
    for name in ("main", "start", "_start", "_init", "_fini", "__", "__public"):
        _, envelope = packets(work, canonical(scalar_document(name=name)))
        refuse("reserved " + name, WRITE, envelope)
    packet, envelope = packets(work, source)
    for name, data in ((LOWER, packet), (WRITE, envelope)):
        refuse("wrong tag", name, b"X" + data[1:])
        refuse("truncated packet", name, data[:-1])
        refuse("trailing byte", name, data + b"x")
    for size in (0, 129):
        refuse("name length " + str(size), LOWER, packet[:40] + struct.pack("<Q", size) + packet[48:])
    for command in (0, 1, 2, 4):
        refuse("command " + str(command), WRITE, envelope[:8] + struct.pack("<Q", command) + envelope[16:])
    return seen


def audit(work):
    check_build(work)
    documents = [row["document"] for row in fixtures()]
    require(len(documents) == 11, "portable corpus count")
    source = canonical(documents[0])
    require((work / "portable.json").read_bytes() == source, "shell sample source")
    documents.extend((scalar_document(name="_"), scalar_document(name="_start2"),
                      scalar_document(count=6, operations=64, name="n" * 128)))
    objects = [positive(work, document) for document in documents]
    require(objects[0]["object_sha256"] == digest((work / "portable.o").read_bytes()), "shell result")
    refused = negative(work, source)
    check_build(work)
    return {"schema": "hepta.hia.experiment.ios-scalar-native.v1",
            "host": "x86_64-linux", "target": ios.TARGET, "device_execution": False,
            "sdk_link": False, "assumes_trusted_seeds": True, "installed_route": False,
            "z3_version": z3.get_version_string(), "smt_obligations": 5 * len(objects),
            "smt_results_per_object": ["sat"] + ["unsat"] * 4,
            "hosted_object_matches": len(objects), "objects": objects,
            "rejected_without_output": len(refused), "refusals": refused}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: audit.py BUILD_DIRECTORY")
    print(json.dumps(audit(Path(sys.argv[1]).resolve(strict=True)), indent=2, sort_keys=True))
