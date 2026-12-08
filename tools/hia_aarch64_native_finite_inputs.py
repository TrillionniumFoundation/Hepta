"""Closed finite inputs shared by native-HIA A64 production and consumption.

This is a new development profile. The original reference qualifier, its 34
scenarios and its abort(134) profile remain unchanged. The native HIA encoder
uses BRK #0, so a direct Linux wait must observe SIGTRAP for those same traps.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
import signal

from hepta.hia_core_upgrade import upgrade_core_to_v6
from hepta.hia_program import verify_program
from tools.hia_aarch64_direct_linux_fixtures import driver, LINKER_SCRIPT, scenarios
from tools.qualify_hia_aarch64_direct_linux import expect, read_file, source_inventory

ROOT = Path(__file__).resolve().parents[1]
PROFILE = "hepta.hia.aarch64-native-selfhost-finite.v2"
COMPILER_PROFILE = "hepta.hia.program.selfhost-elf-linux-aarch64.v1"
SOURCE_FILES = (
    "examples/hia_bootstrap/selfhost_aarch64.hepta",
    "examples/hia_bootstrap/core_json_frontend.hepta",
    "examples/hia_bootstrap/core_json_cli_packer.hepta",
    "docs/HIA_SELFHOST_CORE_SUPPORT.json",
)
EXTRA_SOURCES = (*SOURCE_FILES, "examples/hia_bootstrap/selfhost.hepta")
PER_SCENARIO = (
    "original-core.json", "SCENARIO.json", "projected-core.json", "projection.json",
    "runtime.c", "link.ld", "core.o", "native-build.json",
)
DENOMINATORS = {"scenarios": 34, "positive_calls": 354, "trap_processes": 25,
                "negative_controls": 2}
TRAP = {"instruction": "BRK #0", "word_hex_little_endian": "000020d4",
        "linux_direct_returncode": -int(signal.SIGTRAP),
        "original_reference_returncode": 134,
        "android_shell_status_is_not_a_linux_wait_receipt": True}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def strict_json(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            expect(key not in result, "duplicate JSON key: " + key)
            result[key] = value
        return result
    def constant(value):
        raise ValueError("nonfinite JSON constant: " + value)
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=constant)


def safe_relative(name):
    expect(type(name) is str and bool(name), "non-string payload path")
    p = PurePosixPath(name)
    expect(not p.is_absolute() and ".." not in p.parts and "." not in p.parts
           and p.as_posix() == name and "\\" not in name, "unsafe payload path")
    return name


def absolute_producer_path(value):
    expect(type(value) is str and value.startswith("/") and "\x00" not in value,
           "producer path is not an absolute string")
    path = PurePosixPath(value)
    expect(path.is_absolute() and ".." not in path.parts and path.as_posix() == value,
           "producer path is not a normalized absolute path")
    return path


def payload_pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def verify_pin(raw, pin):
    expect(type(pin) is dict and set(pin) == {"bytes", "sha256"}
           and type(pin["bytes"]) is int and 0 <= pin["bytes"] <= 64 << 20
           and type(pin["sha256"]) is str
           and re.fullmatch("[0-9a-f]{64}", pin["sha256"]) is not None,
           "malformed closed payload pin")
    expect(canonical(payload_pin(raw)) == canonical(pin), "payload bytes differ from pin")


def current_sources():
    rows = {row["path"]: {key: row[key] for key in ("bytes", "sha256")}
            for row in source_inventory()}
    for name in EXTRA_SOURCES:
        raw, _ = read_file(ROOT / name, 8 << 20)
        rows[name] = payload_pin(raw)
    return rows


def original_scenarios():
    values = scenarios()
    actual = {"scenarios": len(values),
              "positive_calls": sum(len(s["rows"]) for s in values
                                    if s["expected_returncode"] == 0),
              "trap_processes": sum(s["expected_returncode"] == 134 for s in values),
              "negative_controls": sum(s["expected_returncode"] in (11, 38) for s in values)}
    expect(canonical(actual) == canonical(DENOMINATORS), "original scenario denominator changed")
    expect(len({s["name"] for s in values}) == len(values), "duplicate original scenario")
    for spec in values:
        expect(re.fullmatch("[a-z0-9-]+", spec["name"]) is not None, "invalid scenario name")
        if spec["expected_returncode"] == 134:
            expect(len(spec["rows"]) == 1 and spec["rows"][0].get("trap") is True,
                   "original trap classification changed")
    return values


def projected_input(spec):
    original = verify_program(spec["document"])
    checked, upgrade = original, None
    if checked.as_dict()["schema"] not in {
            "hepta.hia.program.v6", "hepta.hia.program.v7",
            "hepta.hia.program.v8", "hepta.hia.program.v9"}:
        checked, upgrade = upgrade_core_to_v6(checked)
    doc = checked.as_dict()
    exports = sorted({row["name"] for row in spec["rows"]})
    functions = {f["name"]: f for f in doc["functions"]}
    pending, required = list(exports), set()
    while pending:
        name = pending.pop()
        if name in required:
            continue
        expect(name in functions, "callee missing from the original verified parent")
        required.add(name)
        for block in functions[name]["blocks"]:
            for op in block["ops"]:
                if op["op"] == "call":
                    pending.append(op["attrs"]["function"])
    projected = deepcopy(doc)
    projected["exports"] = exports
    projected["functions"] = [f for f in doc["functions"] if f["name"] in required]
    expect(1 <= len(projected["functions"]) <= 128,
           "closed declared input exceeds the original native compiler function bound")
    verified = verify_program(projected)
    relation = {"original_parent_sha256": original.sha256,
                "parent_canonical_sha256": checked.sha256,
                "explicit_upgrade": upgrade,
                "parent_functions": len(functions), "selected_exports": exports,
                "closed_functions": [f["name"] for f in projected["functions"]],
                "removed_unused_functions": sorted(set(functions) - required),
                "projected_core_sha256": verified.sha256,
                "native_resource_bounds_unchanged": True}
    return canonical(verified.as_dict()), relation, exports


def scenario_payloads(spec):
    projected, relation, exports = projected_input(spec)
    caller, required = driver(spec["document"], spec["rows"], spec["counters"],
                              kind=spec["runtime"], leak=spec["leak_control"])
    expect(required == exports, "caller export denominator differs from native input")
    return {"original-core.json": canonical(spec["document"]),
            "SCENARIO.json": canonical(spec), "projected-core.json": projected,
            "projection.json": canonical(relation),
            "runtime.c": caller.encode("ascii"), "link.ld": LINKER_SCRIPT.encode("ascii")}


def expected_payload_names(specs):
    names = {"SCENARIOS.json", "source-inputs.json", "compiler-manifest.json",
             "compiler-host-x86.elf"}
    for index, spec in enumerate(specs):
        names.update(spec["name"] + "/" + p for p in PER_SCENARIO)
        folder = "commands/" + str(index).zfill(4) + "-native-" + spec["name"]
        names.update(folder + "/" + p for p in ("INTENT.json", "RESULT.json", "stdout", "stderr"))
    return names


def validate_prepared(root, manifest_raw, manifest_sha256, sources, specs):
    """Validate exact inputs before any native target process can be submitted."""
    expect(type(manifest_sha256) is str and re.fullmatch("[0-9a-f]{64}", manifest_sha256)
           and sha256(manifest_raw).hexdigest() == manifest_sha256,
           "explicit prepared-manifest pin differs")
    value = strict_json(manifest_raw)
    expect(type(value) is dict and set(value) == {
        "schema", "denominators", "trap_profile", "source_inputs_sha256",
        "original_scenarios_sha256", "compiler_manifest_sha256",
        "compiler_manifest_input_path", "payloads"},
        "prepared manifest has a different closed field set")
    expect(value["schema"] == PROFILE
           and canonical(value["denominators"]) == canonical(DENOMINATORS)
           and canonical(value["trap_profile"]) == canonical(TRAP),
           "prepared manifest changed the declared profile")
    absolute_producer_path(value["compiler_manifest_input_path"])
    expect(type(value["payloads"]) is dict
           and set(value["payloads"]) == expected_payload_names(specs),
           "prepared payload inventory differs from all original scenarios")
    payloads, physical, total = {}, {}, 0
    for name, pin in sorted(value["payloads"].items()):
        raw, observed = read_file(Path(root) / safe_relative(name), 64 << 20)
        verify_pin(raw, pin)
        total += len(raw)
        expect(total <= 256 << 20, "prepared aggregate exceeds its declared bound")
        payloads[name], physical[name] = raw, observed
    expect(payloads["source-inputs.json"] == canonical(sources)
           and value["source_inputs_sha256"] == sha256(canonical(sources)).hexdigest(),
           "producer and consumer source bytes differ")
    expect(payloads["SCENARIOS.json"] == canonical(specs)
           and value["original_scenarios_sha256"] == sha256(canonical(specs)).hexdigest(),
           "prepared original scenarios differ from independent reconstruction")
    cm_raw = payloads["compiler-manifest.json"]
    expect(sha256(cm_raw).hexdigest() == value["compiler_manifest_sha256"],
           "compiler manifest is not bound by the prepared input")
    cm = strict_json(cm_raw)
    cm_fields = {"schema", "profile", "target", "output_profile", "executable_path",
                 "executable_sha256", "executable_bytes", "compiler_sha256", "frontend_sha256",
                 "packer_sha256", "source_sha256", "cold_report_sha256", "compiler_host_target",
                 "bootstrap_compiler_sha256", "bootstrap_cold_report_sha256"}
    expect(type(cm) is dict and set(cm) == cm_fields
           and cm.get("schema") == "hepta.hia.program-selfhost-cross-compiler.v1"
           and cm.get("profile") == COMPILER_PROFILE
           and cm.get("target") == "aarch64-unknown-linux-gnu"
           and cm.get("compiler_host_target") == "x86_64-unknown-linux-gnu"
           and cm.get("output_profile") == "elf"
           and type(cm.get("executable_path")) is str
           and re.fullmatch("[A-Za-z0-9_.-]+", cm["executable_path"]) is not None
           and cm["executable_path"] not in {".", ".."}
           and all(type(cm.get(key)) is str and re.fullmatch("[0-9a-f]{64}", cm[key])
                   for key in ("executable_sha256", "compiler_sha256", "frontend_sha256",
                               "packer_sha256", "bootstrap_compiler_sha256"))
           and (cm.get("bootstrap_cold_report_sha256") is None
                or type(cm.get("bootstrap_cold_report_sha256")) is str
                   and re.fullmatch("[0-9a-f]{64}", cm["bootstrap_cold_report_sha256"]))
           and cm.get("cold_report_sha256", "missing") is None,
           "compiler source, host and target profiles differ")
    expect(canonical(cm.get("source_sha256")) == canonical({name: sources[name]["sha256"]
                                                            for name in SOURCE_FILES}),
           "selected native compiler sources differ")
    host_image = payloads["compiler-host-x86.elf"]
    expect(type(cm["executable_bytes"]) is int and 176 < cm["executable_bytes"] <= 1 << 20
           and len(host_image) == cm["executable_bytes"]
           and host_image[:6] == b"\x7fELF\x02\x01" and host_image[18:20] == b">\x00"
           and sha256(host_image).hexdigest() == cm.get("executable_sha256"),
           "prepared host compiler identity differs")
    from hepta.hia_program_selfhost import _inspect_executable
    _inspect_executable(host_image)
    for index, spec in enumerate(specs):
        prefix = spec["name"] + "/"
        expected = scenario_payloads(spec)
        for name, raw in expected.items():
            expect(payloads[prefix + name] == raw, "prepared caller or original input changed: " + prefix + name)
        receipt = strict_json(payloads[prefix + "native-build.json"])
        capture = receipt.get("capture", {})
        claims = receipt.get("claims", {})
        artifact = payloads[prefix + "core.o"]
        expect(receipt.get("schema") == "hepta.hia.program.selfhost-native.v1"
               and receipt.get("ok") is True and receipt.get("profile") == COMPILER_PROFILE
               and receipt.get("target") == "aarch64-unknown-linux-gnu"
               and receipt.get("compiler_host_target") == "x86_64-unknown-linux-gnu"
               and receipt.get("compiler_manifest_sha256") == value["compiler_manifest_sha256"]
               and receipt.get("compiler_executable_sha256") == cm["executable_sha256"]
               and canonical(receipt.get("compiler_source_sha256")) == canonical(cm["source_sha256"])
               and canonical(receipt.get("compiler_provenance")) == canonical({key: cm[key] for key in
                   ("compiler_sha256", "frontend_sha256", "packer_sha256")})
               and receipt.get("compiler_wire_sha256") == sha256(expected["projected-core.json"]).hexdigest()
               and receipt.get("object_sha256") == sha256(artifact).hexdigest()
               and receipt.get("artifact_sha256") == sha256(artifact).hexdigest()
               and type(receipt.get("artifact_bytes")) is int
               and receipt["artifact_bytes"] == len(artifact)
               and receipt.get("core_sha256") == verify_program(strict_json(expected["projected-core.json"])).sha256,
               "native object receipt does not bind this original input")
        expect(capture.get("execution") == "sealed-memfd-exec"
               and type(capture.get("returncode")) is int and capture["returncode"] == 0
               and capture.get("leader_reaped") is True
               and capture.get("stdout_complete") is True and capture.get("stderr_complete") is True
               and capture.get("stdin_sha256") == sha256(expected["projected-core.json"]).hexdigest()
               and type(capture.get("stdin_bytes")) is int
               and capture["stdin_bytes"] == len(expected["projected-core.json"])
               and type(capture.get("stdin_written_bytes")) is int
               and capture["stdin_written_bytes"] == len(expected["projected-core.json"])
               and capture.get("stderr_bytes") == 0
               and type(receipt.get("kernel_executable_seals")) is int
               and receipt["kernel_executable_seals"] & 15 == 15
               and claims.get("native_representation_and_codegen") is True
               and claims.get("compiler_executed") is True
               and claims.get("python_emitter_used") is False
               and claims.get("external_linker_used") is False
               and claims.get("fallback_used") is False,
               "native compiler completion or no-fallback receipt is absent")
        command = "commands/" + str(index).zfill(4) + "-native-" + spec["name"] + "/"
        from tools.prepare_hia_aarch64_native_finite import NATIVE_CHILD
        intent = strict_json(payloads[command + "INTENT.json"])
        result = strict_json(payloads[command + "RESULT.json"])
        argv = intent.get("argv")
        expect(set(intent) == {"argv", "cwd", "timeout_seconds", "stdout_limit", "stderr_limit"}
               and canonical({key: result.get(key) for key in intent}) == canonical(intent)
               and type(argv) is list and len(argv) == 11
               and argv[1:6] == ["-I", "-S", "-B", "-c", NATIVE_CHILD]
               and argv[6] == intent["cwd"]
               and argv[8] == value["compiler_manifest_input_path"]
               and argv[9] == value["compiler_manifest_sha256"]
               and argv[10] == receipt.get("output")
               and type(intent["timeout_seconds"]) is int and intent["timeout_seconds"] == 30
               and type(intent["stdout_limit"]) is int and intent["stdout_limit"] == 65536
               and type(intent["stderr_limit"]) is int and intent["stderr_limit"] == 1048576,
               "actual native compiler command differs from the frozen isolated entry")
        absolute_producer_path(argv[0])
        absolute_producer_path(argv[6])
        output = absolute_producer_path(argv[10])
        expect(output.name == "core.o" and output.parent.name == spec["name"]
               and absolute_producer_path(argv[7]) == output.parent / "projected-core.json",
               "actual native input/output paths differ from this scenario")
        expect(result.get("complete") is True and type(result.get("returncode")) is int
               and result["returncode"] == 0 and result.get("terminal_echild") is True
               and payloads[command + "stderr"] == b""
               and canonical(strict_json(payloads[command + "stdout"])) == canonical(receipt)
               and result.get("stdout_sha256") == sha256(payloads[command + "stdout"]).hexdigest()
               and result.get("stderr_sha256") == sha256(b"").hexdigest(),
               "compiler command terminal or raw receipt differs")
    return value, payloads, physical
