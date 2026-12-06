"""Read and bind one completed Agent's original Core/object/final artifacts.

This module does not emit, link, load or execute candidate code. Its only tool
operation is hia_read. Issued references identify inputs; they do not replace
the independent semantic and loaded-memory checks performed by the child.
"""
from __future__ import annotations

import base64
from hashlib import sha256
import json
from pathlib import Path
import re

MAX_ARTIFACT = 8 << 20
EXPECTED_SIGNATURE = {"transform": {"params": ["u8"], "returns": ["u8"]}}


def require(value, message):
    if not value:
        raise ValueError(message)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def strict(raw):
    def pairs(items):
        out = {}
        for key, value in items:
            require(key not in out, "duplicate JSON field")
            out[key] = value
        return out
    def nonfinite(_value):
        raise ValueError("nonfinite JSON value")
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=nonfinite)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def same(left, right):
    return canonical(left) == canonical(right)


def reference(value):
    require(type(value) is dict and set(value) == {"id", "sha256", "uri"},
            "issued artifact reference must retain its complete closed identity")
    require(type(value["id"]) is str and 0 < len(value["id"]) <= 192
            and type(value["sha256"]) is str
            and re.fullmatch("[0-9a-f]{64}", value["sha256"])
            and type(value["uri"]) is str
            and re.fullmatch(r"hia://artifacts/[A-Za-z0-9][A-Za-z0-9._~-]{0,191}", value["uri"]),
            "invalid issued artifact identity")
    return value


def read_artifact(call, artifact, catalog_sha256):
    """Use every original immutable page once, without guessing IDs or cursors."""
    reference(artifact)
    require(type(catalog_sha256) is str and re.fullmatch("[0-9a-f]{64}", catalog_sha256),
            "catalog digest is required")
    data, cursor, seen = bytearray(), None, set()
    while True:
        args = {"catalog_sha256": catalog_sha256, "artifact": artifact, "max_bytes": 65536}
        if cursor is not None:
            args["cursor"] = cursor
        response = call("hia_read", args)
        require(type(response) is dict and response.get("status") == "completed",
                "original artifact read has no completed result")
        page = response["result"]
        require(same(page["artifact"], artifact), "artifact page selected another issued input")
        require(type(page["content"]) is str and page["encoding"] in ("utf8", "base64"),
                "unsupported artifact page encoding")
        chunk = (page["content"].encode("utf-8") if page["encoding"] == "utf8"
                 else base64.b64decode(page["content"], validate=True))
        require(len(chunk) <= 65536, "artifact page exceeded its requested bound")
        data.extend(chunk)
        require(len(data) <= MAX_ARTIFACT, "artifact exceeded the original complete-byte bound")
        following = page["next_cursor"]
        if following is None:
            break
        require(type(following) is str and following and chunk and following not in seen,
                "artifact cursor stalled or repeated")
        seen.add(following)
        cursor = following
    raw = bytes(data)
    require(raw and pin(raw)["sha256"] == artifact["sha256"],
            "complete artifact bytes differ from the original issued digest")
    return raw


def workload_cases(task):
    require(type(task) is dict and task.get("schema") == "hepta.runtime.fresh-agent-functional-task.v1",
            "not the original fresh Agent task")
    workload = task["workload"]
    require(type(workload) is dict and workload.get("schema") == "hepta.hia.agent.workload.v1"
            and type(workload.get("warmup_iterations")) is int and workload["warmup_iterations"] == 0
            and type(workload.get("repetitions")) is int and workload["repetitions"] == 1,
            "original one-pass workload changed")
    rows = workload.get("cases")
    require(type(rows) is list and len(rows) == 256, "all 256 original u8 inputs are required")
    for x, row in enumerate(rows):
        expected = {"function": "transform", "arguments": [x],
                    "expected": {"status": "returned", "values": [(x + 17) & 255]}}
        require(same(row, expected), "registered u8 case or expected value changed")
    return rows


def validate_build_links(scenario, task_binding, receipt, core_raw, object_raw, final_raw, checked, *, installation):
    """Mirror the original build identity relationships, without rebuilding."""
    candidate = reference(scenario["candidate"])
    result = scenario["build"]
    final_ref = reference(result["native_artifact"])
    object_ref = reference(receipt["object_artifact"])
    identity_keys = {"worker_sha256", "backend_sha256", "catalog_sha256", "native_helpers_sha256"}
    require(type(installation) is dict and set(installation) == identity_keys
            and all(type(value) is str and re.fullmatch("[0-9a-f]{64}", value)
                    for value in installation.values())
            and same(receipt.get("installation"), installation),
            "candidate receipt differs from the independently admitted actual Worker installation")
    require(result.get("llvm_codegen_used") is False
            and result.get("external_assembler_used") is False
            and result.get("codegen_backend") == "hia-direct",
            "Agent emit selected another producer backend")
    require(receipt.get("schema") == "hepta.hia.agent.build.v1"
            and same(receipt["context"], task_binding["context"])
            and same(receipt["candidate"], candidate)
            and same(result["candidate"], candidate)
            and same(receipt["native_artifact"], final_ref)
            and same(receipt["backend_profile"], result["backend_profile"])
            and same(receipt["target_profile"], result["target_profile"])
            and receipt.get("output_kind") == "shared"
            and same(receipt.get("foreign_buffer_exports"), [])
            and same(receipt.get("signatures"), EXPECTED_SIGNATURE),
            "original build receipt changed candidate, context, target or scalar ABI")
    built = receipt.get("native_build")
    require(type(built) is dict and type(receipt.get("installation")) is dict,
            "original native build and installation binding required")
    require(same(built.get("object_artifact"), object_ref)
            and built.get("object_sha256") == receipt.get("object_sha256") == object_ref["sha256"]
            and built.get("core_sha256") == receipt.get("core_sha256") == checked.sha256
            and built.get("input_sha256") == checked.input_sha256
            and built.get("implementation_sha256") == receipt["installation"]["backend_sha256"]
            and built.get("kind") == "shared"
            and same(built.get("foreign_buffer_exports"), [])
            and built.get("artifact_sha256") == final_ref["sha256"],
            "native build identities do not describe these original supplied bytes")
    require(core_raw == checked.canonical_bytes and pin(core_raw)["sha256"] == candidate["sha256"]
            and pin(object_raw)["sha256"] == object_ref["sha256"]
            and pin(final_raw)["sha256"] == final_ref["sha256"],
            "Core/object/final input bytes differ from their original issued references")
    functions = checked.as_dict()["functions"]
    require(len(functions) == 1 and functions[0]["name"] == "transform"
            and [p["type"] for p in functions[0]["params"]] == ["u8"]
            and functions[0]["returns"] == ["u8"] and not functions[0]["effects"],
            "candidate does not have the original one-input u8 transform signature")
    return {"candidate": candidate, "object_artifact": object_ref, "native_artifact": final_ref,
            "build_receipt": reference(result["build_receipt"]),
            "core": pin(core_raw), "object": pin(object_raw), "final": pin(final_raw),
            "core_sha256": checked.sha256, "input_sha256": checked.input_sha256,
            "producer_reemission_used": False}


def extract(call, scenario, catalog_sha256, directory):
    directory = Path(directory)
    directory.mkdir(mode=0o700)
    receipt_ref = reference(scenario["build"]["build_receipt"])
    receipt_raw = read_artifact(call, receipt_ref, catalog_sha256)
    receipt = strict(receipt_raw)
    require(receipt.get("schema") == "hepta.hia.agent.build.v1"
            and same(receipt.get("candidate"), scenario["candidate"])
            and same(receipt.get("native_artifact"), scenario["build"]["native_artifact"]),
            "issued build receipt belongs to a different Agent candidate")
    refs = {"candidate.core.json": reference(scenario["candidate"]),
            "candidate.o": reference(receipt["object_artifact"]),
            "candidate.so": reference(scenario["build"]["native_artifact"])}
    payloads = {"build-receipt.json": receipt_raw}
    for name, ref in refs.items():
        payloads[name] = read_artifact(call, ref, catalog_sha256)
    for name, raw in payloads.items():
        with (directory / name).open("xb") as stream:
            stream.write(raw)
            stream.flush()
            __import__("os").fsync(stream.fileno())
    return {"refs": {"build-receipt.json": receipt_ref, **refs},
            "files": {name: pin(raw) for name, raw in payloads.items()},
            "only_hia_read_used": True, "candidate_recompiled": False}
