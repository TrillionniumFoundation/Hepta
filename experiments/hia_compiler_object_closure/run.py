"""Execute a complete Worker-emitted compiler object in a private owned fixture.

The public object-only profile is unchanged. No caller pointer, entry offset or
arbitrary executable is accepted. A fixed source-bound complete compiler and
its actual original Worker evidence are required. Seven original-budget child
owners retain every backing and admit only their reconciled output prefixes.
This is bounded execution evidence, not all-input refinement or host closure.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import json
import os
from pathlib import Path
import resource
import signal
import struct
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from experiments.hia_compiler_modules_v9_generations import run as generation
from experiments.hia_compiler_object_closure.generate_packer import CLASSIC_PREFIX

SCHEMA = "hepta.audit.complete-compiler-object-closure.v1"
PROFILE = "hia.experimental-complete-compiler-object-owned.v1"
LIMIT = 1 << 20
EXPORTS = ("f32", "f66", "f67", "f92", "f96", "f97", "f98", "f99")
BODY_BYTES, WRAPPER_BYTES = 628030, 49
OBJECT_SHA = "f84ed62f275337a0aad8d69a4216116efb6791147b468d9f04f69d2f11f344f6"

WORKER_HARNESS_SHA = "4b8a3cb59270baf7079746ece2a021b65a802cfd25e63c2ae139272204197cc8"
WORKER_CHECKS = ["actual worker admits whole Core","actual worker encoding re-emission is proved","all current source pins unchanged","complete original compiler passes ordinary object import and native re-emission","fresh worker returns original request receipt","hia_adopt remains unavailable to object-only module profile","hia_evaluate remains unavailable to object-only module profile","hia_rollback remains unavailable to object-only module profile","hia_slot_status remains unavailable to object-only module profile","issued profiles bind new module installation","native compiler receipt binds sealed module executable","new worker exposes current catalog","shared output still denied","tool cannot select administrator profile","unissued backend profile denied"]
WORKER_SEQUENCE = ["installation-manifest","hia_describe","hia_read","hia_read","hia_read","hia_artifact","hia_artifact","hia_artifact","hia_context","hia_artifact","hia_candidate","hia_verify","hia_emit","hia_verify","hia_emit","hia_read","hia_read","hia_emit","hia_emit","hia_emit","hia_slot_status","hia_rollback","hia_evaluate","hia_adopt","hia_describe","hia_read","hia_artifact","hia_artifact","hia_artifact","hia_context","hia_artifact","hia_candidate","hia_verify","hia_emit","hia_verify","hia_emit","hia_read","hia_read","hia_read","hia_read","hia_read","hia_read","hia_read","hia_read","hia_read","hia_read","hia_read","hia_artifact","hia_candidate"]
UNLOGGED_WORKER_INDICES = (0, 18)

PACKER_SOURCE = "experiments/hia_compiler_object_closure/object_packer.hepta"
PLAN = (
    ("packer", 1, ("packer.image.bin",)),
    ("pack-initial", 5, ("object.image.bin",)),
    ("interruption", 1, ()),
    ("object-1", 12, ("compiler.o", "compiler.image.bin")),
    ("pack-successor", 1, ("object.image.bin",)),
    ("object-2", 8, ("compiler.o", "compiler.image.bin")),
    ("flat-successor", 6, ("compiler.image.bin",)),
)
SPEC = {name: (count, files) for name, count, files in PLAN}
require, digest, wire, save = generation.require, generation.digest, generation.wire, generation.save
CLEAN_ENV = generation.CLEAN_ENV


def bind_object(raw, reference):
    """Independent finite ABI/body binding; an operator digest is not a proof."""
    from hepta.hia_safe_core_elf import _ELF
    require(type(raw) is bytes and type(reference) is bytes and
            len(raw) <= LIMIT and len(reference) <= LIMIT, "bounded immutable compiler products required")
    require(len(CLASSIC_PREFIX) == 78 and reference[:78] == CLASSIC_PREFIX and
            len(reference) == 78 + BODY_BYTES, "original complete compiler classic ABI differs")
    elf = _ELF(raw, 1)
    require(tuple(section["name"] for section in elf.sections) ==
            ("", ".text", ".symtab", ".strtab", ".shstrtab", ".note.GNU-stack", ".rela.text"),
            "complete object section roster differs")
    text = elf.section(".text", 1)
    require(text["offset"] == 64 and text["flags"] == 6 and text["align"] == 16 and
            text["addr"] == text["link"] == text["info"] == text["entsize"] == 0 and
            text["size"] == BODY_BYTES + len(EXPORTS) * WRAPPER_BYTES,
            "complete object text extent or authority differs")
    require(elf.section(".rela.text", 4)["size"] == 0 and
            elf.section(".note.GNU-stack", 1)["size"] == 0 and
            elf.section(".note.GNU-stack")["flags"] == 0,
            "relocations or executable stack are outside this fixed fixture")
    symbols = elf.symbols(".symtab")
    require(len(symbols) == 10 and symbols[0] ==
            {"name": "", "info": 0, "other": 0, "shndx": 0, "value": 0, "size": 0}
            and symbols[1] ==
            {"name": "", "info": 3, "other": 0, "shndx": 1, "value": 0, "size": 0},
            "unexpected local symbol or undefined import")
    for index, (name, symbol) in enumerate(zip(EXPORTS, symbols[2:], strict=True)):
        require(symbol == {"name": name, "info": 18, "other": 0, "shndx": 1,
                "value": BODY_BYTES + index * WRAPPER_BYTES, "size": WRAPPER_BYTES},
                "eight original public scalar wrappers must remain intact")
    require(text["data"][:BODY_BYTES] == reference[78:],
            "complete object bodies differ from the fresh qualified compiler")
    require(digest(raw) == OBJECT_SHA, "fixed complete compiler object bytes differ")
    image = CLASSIC_PREFIX + text["data"]
    require(len(image) <= LIMIT and image[:len(reference)] == reference,
            "fixed ABI prefix did not preserve the entire complete compiler body")
    return image, {"object_bytes": len(raw), "object_sha256": digest(raw),
        "text_offset": text["offset"], "text_bytes": len(text["data"]),
        "text_sha256": digest(text["data"]), "body_bytes": BODY_BYTES,
        "body_sha256": digest(text["data"][:BODY_BYTES]),
        "classic_prefix_bytes": len(CLASSIC_PREFIX), "classic_prefix_sha256": digest(CLASSIC_PREFIX),
        "public_exports": list(EXPORTS), "all_public_wrappers_retained": True,
        "resource_entry_publicly_exported": False, "external_relocations": 0,
        "image_bytes": len(image), "image_sha256": digest(image)}


def validate_request(value, inputs_sha256):
    require(type(value) is dict and set(value) ==
            {"schema", "profile", "stage", "inputs_sha256", "prior"} and
            value["schema"] == SCHEMA and value["profile"] == PROFILE and
            type(value["stage"]) is str and value["stage"] in SPEC and
            value["inputs_sha256"] == inputs_sha256, "closed fixture request required")
    names = [name for name, *_ in PLAN]
    earlier = names[:names.index(value["stage"])]
    require(type(value["prior"]) is dict and set(value["prior"]) == set(earlier) and
            all(generation.valid_digest(pin, 64) for pin in value["prior"].values()),
            "all preceding actual admissions and interruption receipt are required")
    return SPEC[value["stage"]]


def validate_source(root, expected):
    require(root == ROOT and root.is_absolute() and root.resolve(strict=True) == root,
            "fixture must use its own ordinary exact source checkout")
    generation.ordinary_git(root)
    return generation.git_identity(root, clean=True, expected_head=expected)


def load_prior(output, name, pin, captures, inputs_sha256):
    raw = captures.take(output / name / "admission.json", pin, 1 << 20)
    value = json.loads(raw)
    interrupted = name == "interruption"
    require(type(value) is dict and set(value) == {"schema", "profile", "stage", "status",
            "inputs_sha256", "request_sha256", "owner", "native_sha256", "artifacts", "native_calls"}
            and value["schema"] == SCHEMA and value["profile"] == PROFILE and value["stage"] == name
            and value["inputs_sha256"] == inputs_sha256 and
            type(value["native_calls"]) is int and value["native_calls"] == SPEC[name][0] and
            value["status"] == ("INTERRUPTED_NOT_ADMITTED" if interrupted else "ADMITTED"),
            "closed completed predecessor admission differs")
    generation.validate_owner(value["owner"], interrupted=interrupted)
    owner_raw = captures.take(output / name / "owner.json", value["owner"]["receipt_sha256"], 1 << 20)
    require(wire({key: item for key, item in value["owner"].items()
            if key not in ("receipt_sha256", "supervisor_returncode")}) == wire(json.loads(owner_raw)),
            "original predecessor owner receipt differs")
    request_raw = captures.take(output / name / "request.json", value["request_sha256"], 65536)
    validate_request(json.loads(request_raw), inputs_sha256)
    captures.take(output / name /
        ("interrupted-call.json" if interrupted else "native-result.json"), value["native_sha256"], 1 << 20)
    require(type(value["artifacts"]) is dict and set(value["artifacts"]) == set(SPEC[name][1]),
            "partial or unexpected predecessor product inventory")
    return {label: captures.take(output / name / label, identity)
            for label, identity in value["artifacts"].items()}


def compiler_cases(stage, seeds):
    if stage in ("object-1", "object-2"):
        cases = [("complete-object", seeds["complete-object.hepta"], LIMIT, LIMIT, "positive"),
                 ("complete-flat", seeds["complete-flat.hepta"], LIMIT, LIMIT, "positive")]
        cases.append(("malformed", b"hia-asm.v1 hepta.hia.program.v9\n", LIMIT, LIMIT, 0xffffffff))
        if stage == "object-1":
            cases.extend([("short-output", seeds["sample.hepta"], 0, LIMIT, 0xfffffffe),
                          ("short-workspace", seeds["sample.hepta"], LIMIT, 0, 0xfffffffe)])
        cases.append(("recovery", seeds["sample.hepta"], LIMIT, LIMIT, "positive"))
        return cases
    if stage == "flat-successor":
        return [("complete-flat", seeds["complete-flat.hepta"], LIMIT, LIMIT, "positive"),
                ("malformed", b"hia-asm.v1 hepta.hia.program.v9\n", LIMIT, LIMIT, 0xffffffff),
                ("recovery", seeds["sample.hepta"], LIMIT, LIMIT, "positive")]
    raise ValueError("unknown compiler stage")


def packer_cases(raw, image, controls):
    rows = [("pack", raw, LIMIT, len(image))]
    if controls:
        changed = bytearray(raw); changed[0] ^= 1
        rows.append(("bad-magic", bytes(changed), LIMIT, 0xffffffff))
        table = struct.unpack_from("<Q", raw, 40)[0]
        changed = bytearray(raw); struct.pack_into("<Q", changed, table + 64 + 32, LIMIT)
        rows.append(("bad-text-extent", bytes(changed), LIMIT, 0xffffffff))
        changed = bytearray(raw); struct.pack_into("<Q", changed, table + 384 + 32, 24)
        rows.append(("nonempty-relocations", bytes(changed), LIMIT, 0xffffffff))
        rows.append(("short-output", raw, len(image) - 1, 0xfffffffe))
    return rows


def stage_child(args):
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    folder = args.output.resolve(strict=True)
    require(Path.cwd() == folder, "fresh owned stage directory required")
    output = folder.parent
    build, policy, selection, _observer, _transport, Image, Compiler = generation.bootstrap(ROOT, folder)
    captures = generation.Captures(selection)
    request_raw = captures.take(folder / "request.json", args.request_sha256, 65536)
    request = json.loads(request_raw)
    inputs_raw = captures.take(output / "inputs.json", request["inputs_sha256"], 1 << 20)
    inputs = json.loads(inputs_raw)
    count, _files = validate_request(request, digest(inputs_raw))
    stage = request["stage"]
    require(folder.name == stage and inputs["source"]["root"] == str(ROOT) and
            inputs["schema"] == SCHEMA and inputs["profile"] == PROFILE, "fixture source or stage differs")
    selected = policy.ModuleV9Selection(inputs["module_manifest"], inputs["module_manifest_sha256"])
    require(selected.proof["head"] == inputs["source"]["head"], "installed compiler belongs to another HEAD")
    source_raw, source_captures = policy.capture_sources()
    require(digest(source_raw) == inputs["source_map_sha256"], "fixture implementation or source closure changed")
    seeds = {name: captures.take(output / "inputs" / name, pin) for name, pin in inputs["files"].items()}
    prior = {name: load_prior(output, name, pin, captures, digest(inputs_raw))
             for name, pin in request["prior"].items()}
    reference = seeds["reference.image.bin"]
    require(digest(reference) == policy.COLD_IMAGE_SHA and
            digest(seeds["complete-flat.hepta"]) == policy.SOURCE_SHA, "fresh reference or complete source differs")
    initial_image, binding = bind_object(seeds["complete-compiler.o"], reference)
    require(binding == inputs["object_binding"], "admitted complete object ABI changed")
    rows, pairs, products = [], [], {}

    def compiler(image):
        return Compiler(folder, Image(image, digest(image)), image)

    def invoke(name, owner, source, output_size=LIMIT, workspace_size=LIMIT):
        request_value = {"name": name, "source_sha256": digest(source), "source_bytes": len(source),
            "image_sha256": digest(owner.image), "output_bytes": output_size,
            "workspace_bytes": workspace_size, "output_initial_sha256": digest(b"\xa5" * output_size),
            "workspace_initial_sha256": digest(bytes(workspace_size)), "slot_abi": False}
        save(folder / ("case-" + name + ".source.bin"), source)
        save(folder / ("invoke-" + name + ".request.json"), wire(request_value))
        started = time.monotonic_ns()
        row, out, work = owner.invoke(name, source, b"\xa5" * output_size, bytes(workspace_size))
        row.update(native_started_ns=started, native_finished_ns=time.monotonic_ns())
        rows.append(row)
        save(folder / ("invoke-" + name + ".observation.json"), wire(row))
        return row, out, work

    if stage == "packer":
        row, out, _work = invoke("compile-packer", compiler(reference), seeds["packer.hepta"])
        require(0 < row["core_u32"] <= LIMIT and
                out[row["core_u32"]:] == b"\xa5" * (LIMIT - row["core_u32"]),
                "actual HIA packer compilation failed")
        products["packer.image.bin"] = "compile-packer"
    elif stage in ("pack-initial", "pack-successor"):
        obj = seeds["complete-compiler.o"] if stage == "pack-initial" else prior["object-1"]["compiler.o"]
        expected_image, _binding = bind_object(obj, reference)
        owner = compiler(prior["packer"]["packer.image.bin"])
        for name, frame, capacity, expected in packer_cases(obj, expected_image, stage == "pack-initial"):
            row, out, work = invoke(name, owner, frame, capacity)
            require(row["core_u32"] == expected and work == bytes(LIMIT), "HIA packer return/workspace differs")
            if name == "pack":
                require(out == expected_image + b"\xa5" * (capacity - len(expected_image)),
                        "HIA packer did not preserve the entire original object text and tail")
                products["object.image.bin"] = name
            else:
                require(out == b"\xa5" * capacity, "HIA packer refusal wrote into its output")
    elif stage == "interruption":
        owner = compiler(prior["pack-initial"]["object.image.bin"])
        row, out, _work = invoke("complete-object", owner, seeds["complete-object.hepta"])
        require(row["core_u32"] == len(seeds["complete-compiler.o"]) and
                out == seeds["complete-compiler.o"] + b"\xa5" * (LIMIT - row["core_u32"]),
                "controlled interruption requires an actual complete object compilation first")
        captures.recheck(); selected.check()
        save(folder / "interrupted-call.json", wire({"schema": SCHEMA, "profile": PROFILE,
            "stage": stage, "request_sha256": args.request_sha256, "observations": rows,
            "native_calls": 1, "products": {}, "product_admitted": False,
            "signal_after_native_return": "SIGTERM"}))
        os.kill(os.getpid(), signal.SIGTERM)
        raise AssertionError("controlled SIGTERM did not terminate its owner")
    else:
        image = (prior["pack-initial"]["object.image.bin"] if stage == "object-1" else
                 prior["pack-successor"]["object.image.bin"] if stage == "object-2" else
                 prior["object-2"]["compiler.image.bin"])
        candidate, oracle = compiler(image), compiler(reference)
        for label, source, output_size, workspace_size, expected in compiler_cases(stage, seeds):
            left = invoke(label + "-candidate", candidate, source, output_size, workspace_size)
            right = invoke(label + "-reference", oracle, source, output_size, workspace_size)
            paired = generation.compare_pair(left[0], right[0], left[1], right[1], left[2], right[2], expected)
            paired.update(case=label, expected=expected)
            pairs.append(paired)
            if label in ("complete-object", "complete-flat"):
                expected_raw = seeds["complete-compiler.o"] if label == "complete-object" else reference
                require(left[0]["core_u32"] == len(expected_raw) and left[1][:len(expected_raw)] == expected_raw,
                        "actual complete compiler regeneration differs")
                products["compiler.o" if label == "complete-object" else "compiler.image.bin"] = label + "-candidate"
    require(len(rows) == count and set(products) == set(SPEC[stage][1]), "fixed actual call or product count differs")
    captures.recheck(); selected.check()
    for item in source_captures:
        require(policy._read(item.path, policy.SOURCE_FILE_LIMIT) == item, "source custody changed in child")
    require(policy.capture_sources()[0] == source_raw, "source roster changed in child")
    save(folder / "native-result.json", wire({"schema": SCHEMA, "profile": PROFILE, "stage": stage,
        "request_sha256": args.request_sha256, "observations": rows, "pairs": pairs,
        "native_calls": len(rows), "products": products, "reference_products_used_as_candidates": False}))



def validate_worker_structure(value):
    require(type(value) is dict and type(value.get("checks")) is dict and
            set(value["checks"]) == set(WORKER_CHECKS) and
            all(item is True for item in value["checks"].values()),
            "all original ordinary Worker checks are required")
    calls, tools = value.get("worker_calls"), value.get("tool_calls")
    require(type(calls) is list and len(calls) == len(WORKER_SEQUENCE) and
            all(type(item) is dict for item in calls) and
            [item.get("name") for item in calls] == WORKER_SEQUENCE,
            "complete original Worker owner order is required")
    expected_tools = [name for index, name in enumerate(WORKER_SEQUENCE)
                      if index not in UNLOGGED_WORKER_INDICES]
    require(type(tools) is list and len(tools) == len(expected_tools) and
            all(type(item) is dict for item in tools) and
            [item.get("tool") for item in tools] == expected_tools,
            "complete original tool request/result order is required")


def worker_truncation_controls(value):
    """Reject reduced views of the actual report without running another Worker."""
    validate_worker_structure(value)
    variants = []
    changed = deepcopy(value); changed["checks"] = {WORKER_CHECKS[0]: True}
    variants.append(("single-true-check", changed))
    changed = deepcopy(value); changed["worker_calls"] = changed["worker_calls"][:1]
    variants.append(("one-valid-owner", changed))
    changed = deepcopy(value); changed["tool_calls"] = changed["tool_calls"][:-1]
    variants.append(("missing-final-resource-export-refusal", changed))
    controls = []
    for name, changed in variants:
        try:
            validate_worker_structure(changed)
        except ValueError:
            controls.append({"case": name, "rejected": True})
        else:
            raise ValueError("truncated original Worker evidence was admitted: " + name)
    return controls


def validate_worker_envelope(request, reply, installation, name):
    from hepta.hia_agent_store import wire as worker_wire
    require(type(request) is dict and request.get("schema") == "hia-agent-worker-request-v1" and
            request.get("tool") == name and
            request.get("request_sha256") == digest(worker_wire(
                {key: item for key, item in request.items() if key != "request_sha256"})),
            "original Worker request binding differs")
    require(type(reply) is dict and reply.get("schema") == "hia-agent-worker-report-v1" and
            reply.get("complete") is True and
            all(reply.get(key) == request.get(key) for key in
                ("tool", "request_sha256", "profile_sha256", "catalog_sha256")) and
            all(reply.get(key) == installation.get(key) for key in
                ("worker_sha256", "backend_sha256", "catalog_sha256")),
            "original Worker response envelope differs")
    return reply["response"]

def admit_worker(report_path, report_pin, selected, producer, program, captures, policy):
    """Bind the original full Worker report, exact owners, requests and artifact."""
    raw = captures.take(report_path, report_pin, 32 << 20)
    value = json.loads(raw)
    validate_worker_structure(value)
    truncation_controls = worker_truncation_controls(value)
    require(value.get("schema") == "hepta.audit.current-v9-module-installed-worker-local.v1" and
            value.get("status") == "ACTUAL_INSTALLED_CURRENT_V9_MODULE_WORKER_TOOL_PATH_PASS" and
            value.get("manifest_sha256") == selected.sha256 and
            value.get("source_map_sha256") == selected.value["source_map_sha256"] and
            type(value.get("checks")) is dict and len(value["checks"]) > 0 and
            all(item is True for item in value["checks"].values()),
            "original ordinary M0 Worker qualification did not pass for this installation")
    harness_raw = captures.take(ROOT / "experiments/hia_compiler_modules_v9_worker/run_worker_qualification.py")
    require(value.get("harness_sha256") == digest(harness_raw) == WORKER_HARNESS_SHA,
            "original fixed Worker observer changed")
    require(value.get("scope", {}).get("generated_object_invocations") == 0 and
            value["scope"].get("object_only") is True,
            "the original Worker scope must remain object-only")
    calls = value.get("worker_calls")
    require(type(calls) is list and len(calls) > 0, "actual Worker owners are absent")
    responses = {}
    logged = iter(value["tool_calls"])
    for index, call in enumerate(calls):
        require(call["directory"] == "worker-%03d" % index, "original Worker owner order differs")
        directory = report_path.parent / call["directory"]
        generation.validate_owner(call["owner"], seconds=45)
        owner = captures.take(directory / "owner.json", call["owner"]["receipt_sha256"], 1 << 20)
        require(wire(json.loads(owner)) == wire({key: item for key, item in call["owner"].items()
                if key not in ("receipt_sha256", "supervisor_returncode")}), "Worker owner receipt changed")
        stdout = captures.take(directory / "stdout.raw", call["stdout_sha256"], 16 << 20)
        captures.take(directory / "stderr.raw", call["stderr_sha256"], 1 << 20)
        stdin = captures.take(directory / "stdin.bin", call["stdin_sha256"], 16 << 20)
        if index == 0:
            require(stdin == b"" and json.loads(stdout) == value["installation"],
                    "original installation-manifest response differs")
        else:
            request, reply = json.loads(stdin), json.loads(stdout)
            response = validate_worker_envelope(request, reply, value["installation"], call["name"])
            responses[index] = response
            if index == 18:
                require(response == value["public_admin_field_refusal"],
                        "original public administrator-field refusal differs")
            else:
                record = next(logged)
                require(record["tool"] == call["name"] and record["arguments"] == request["arguments"] and
                        record["response"] == response, "tool transcript differs from original Worker streams")
        config = json.loads(captures.take(directory / "config.json", maximum=1 << 20))
        require(config == {"harness_sha256": digest(harness_raw), "working_directory": str(ROOT),
                           "argv": call["argv"]}, "Worker invocation configuration differs")
    complete = value.get("complete_compiler")
    require(type(complete) is dict and complete.get("source_sha256") == policy.SOURCE_SHA and
            complete.get("canonical_core_sha256") == program.sha256 and
            (complete.get("functions"), complete.get("blocks"), complete.get("operations")) == (126, 1520, 8057) and
            complete.get("all_original_function_bodies_retained") is True and
            complete.get("implicit_scalar_exports") == list(EXPORTS) and
            complete.get("complete_compiler_object_emitted") is True and
            complete.get("fresh_worker_request_replay_equal") is True and
            complete.get("native_target_executions") == 0 and
            complete.get("compiler_entry_f0_exported") is False,
            "Worker did not preserve the complete compiler object-only subject")
    require(responses[30]["result"]["artifact"] == complete["source_artifact"] and
            responses[31]["result"]["candidate"] == complete["candidate"] and
            responses[32]["result"]["checks"][0]["status"] == "proved" and
            responses[33]["result"] == complete["emission"] and
            responses[34]["result"] == complete["encoding"] and responses[35] == responses[33] and
            responses[47]["result"]["artifact"] == complete["borrowed_control_source_artifact"] and
            responses[48] == complete["borrowed_export_refusal"],
            "complete compiler import/admission/emission/replay/refusal is absent from actual Worker calls")
    require(responses[17] == value["shared_refusal"] and responses[19] == value["unissued_profile_refusal"] and
            all(responses[index] == value["execution_refusals"][name] for index, name in
                ((20, "hia_slot_status"), (21, "hia_rollback"), (22, "hia_evaluate"), (23, "hia_adopt"))),
            "ordinary object-only refusal responses differ from original Worker streams")
    refusal = complete["borrowed_export_refusal"]
    require(refusal.get("status") == "rejected" and refusal["error"]["code"] == "E_HIA_TYPE" and
            refusal["error"]["phase"] == "core_verification" and
            refusal["error"]["message"] == "E_HIA_TYPE: public exports cannot carry resource descriptors",
            "the original public resource-export refusal is absent")
    obj = captures.take(report_path.parent / "complete-compiler.o", complete["object_sha256"], LIMIT)
    require(len(obj) == complete["object_bytes"], "original complete object length differs")
    build = json.loads(captures.take(report_path.parent / "complete-compiler-build.json", maximum=1 << 20))
    encoded = json.loads(captures.take(report_path.parent / "complete-compiler-encoding.json", maximum=1 << 20))
    require(encoded == complete["encoding"] and len(encoded["checks"]) == 1 and
            encoded["checks"][0]["status"] == "proved", "actual complete encoding evidence differs")
    receipt = build["native_build"]["producer_receipt"]
    producer.check_receipt(receipt, program, obj)
    require(receipt["artifact_sha256"] == complete["object_sha256"] and
            receipt["exports"] == list(EXPORTS), "actual complete producer receipt differs")
    return obj, {"report_sha256": digest(raw), "report_bytes": len(raw),
        "worker_processes": len(calls), "tool_calls": len(value["tool_calls"]),
        "original_checks": len(value["checks"]), "real_report_truncation_controls": truncation_controls,
        "source_map_sha256": value["source_map_sha256"],
        "object_sha256": digest(obj), "build_sha256": digest(wire(build)),
        "encoding_sha256": digest(wire(encoded)), "original_generated_object_invocations": 0,
        "original_public_resource_export_refusal_preserved": True}


def expected_invocations(stage, seeds, prior):
    reference = seeds["reference.image.bin"]
    if stage == "packer":
        return [("compile-packer", reference, seeds["packer.hepta"], LIMIT, LIMIT, "positive")], {
            "packer.image.bin": "compile-packer"}
    if stage in ("pack-initial", "pack-successor"):
        obj = seeds["complete-compiler.o"] if stage == "pack-initial" else prior["object-1"]["compiler.o"]
        image, _binding = bind_object(obj, reference)
        return [(name, prior["packer"]["packer.image.bin"], raw, capacity, LIMIT, result)
                for name, raw, capacity, result in packer_cases(obj, image, stage == "pack-initial")], {
                    "object.image.bin": "pack"}
    if stage == "interruption":
        return [("complete-object", prior["pack-initial"]["object.image.bin"],
            seeds["complete-object.hepta"], LIMIT, LIMIT, "positive")], {}
    image = (prior["pack-initial"]["object.image.bin"] if stage == "object-1" else
             prior["pack-successor"]["object.image.bin"] if stage == "object-2" else
             prior["object-2"]["compiler.image.bin"])
    rows, products = [], {}
    for label, raw, output_size, workspace_size, expected in compiler_cases(stage, seeds):
        rows.extend([(label + "-candidate", image, raw, output_size, workspace_size, expected),
                     (label + "-reference", reference, raw, output_size, workspace_size, expected)])
        if label in ("complete-object", "complete-flat"):
            products["compiler.o" if label == "complete-object" else "compiler.image.bin"] = label + "-candidate"
    return rows, products


def reconcile_stage(folder, native, stage, seeds, prior, build, policy, selection, captures, *, publish_products=True):
    require(type(publish_products) is bool, "explicit publication boolean required")
    expected, products = expected_invocations(stage, seeds, prior)
    rows = native["observations"]
    require(native.get("schema") == SCHEMA and native.get("profile") == PROFILE and
            native.get("stage") == stage and type(native.get("native_calls")) is int and
            native["native_calls"] == SPEC[stage][0] and
            native["products"] == products and
            [row["name"] for row in rows] == [item[0] for item in expected],
            "closed actual invocation order or product roster differs")
    require(sorted(path.name for path in folder.glob("invoke-*.request.json")) ==
            sorted("invoke-" + item[0] + ".request.json" for item in expected),
            "unaccounted native entry request remains")
    build.reconcile_calls(folder, rows, selection)
    buffers = {}
    for row, (name, image, source, output_size, workspace_size, expected_result) in zip(rows, expected, strict=True):
        policy.check_classic_call(row, name, digest(image), digest(source))
        require(type(row.get("native_started_ns")) is int and type(row.get("native_finished_ns")) is int and
                row["native_finished_ns"] >= row["native_started_ns"], "actual native interval is absent")
        source_raw = captures.take(folder / ("case-" + name + ".source.bin"), maximum=LIMIT)
        require(source_raw == source, "actual owned call source changed")
        before = json.loads(captures.take(folder / ("invoke-" + name + ".request.json"), maximum=65536))
        require(before == {"name": name, "source_sha256": digest(source), "source_bytes": len(source),
                "image_sha256": digest(image), "output_bytes": output_size, "workspace_bytes": workspace_size,
                "output_initial_sha256": digest(b"\xa5" * output_size),
                "workspace_initial_sha256": digest(bytes(workspace_size)), "slot_abi": False},
                "original pre-entry request differs")
        observed = json.loads(captures.take(folder / ("invoke-" + name + ".observation.json"), maximum=65536))
        require(observed == row, "actual completed observation changed")
        out = captures.take(folder / row["output_storage"], maximum=LIMIT + 32)[16:-16]
        work = captures.take(folder / row["workspace_storage"], maximum=LIMIT + 32)[16:-16]
        require(len(out) == output_size and len(work) == workspace_size, "original complete backing length differs")
        if expected_result == "positive":
            require(0 < row["core_u32"] <= len(out) and
                    out[row["core_u32"]:] == b"\xa5" * (len(out) - row["core_u32"]),
                    "positive output extent or untouched tail differs")
        else:
            require(type(expected_result) is int and row["core_u32"] == expected_result,
                    "exact packer or negative return differs")
        buffers[name] = (row, out, work)
    if stage in ("pack-initial", "pack-successor"):
        obj = seeds["complete-compiler.o"] if stage == "pack-initial" else prior["object-1"]["compiler.o"]
        image, _binding = bind_object(obj, seeds["reference.image.bin"])
        for name, _raw, capacity, expected_result in packer_cases(obj, image, stage == "pack-initial"):
            row, out, work = buffers[name]
            require(work == bytes(LIMIT), "HIA packer touched workspace")
            require(out == (image + b"\xa5" * (capacity - len(image)) if name == "pack" else b"\xa5" * capacity),
                    "HIA packer full output or refusal preimage differs")
    elif stage == "interruption":
        row, out, _work = buffers["complete-object"]
        require(native.get("product_admitted") is False and native.get("signal_after_native_return") == "SIGTERM" and
                out == seeds["complete-compiler.o"] + b"\xa5" * (LIMIT - row["core_u32"]) and
                row["core_u32"] == len(seeds["complete-compiler.o"]) and
                not (folder / "compiler.o").exists() and not (folder / "object.image.bin").exists() and
                not (folder / "native-result.json").exists(),
                "interruption may retain evidence but cannot publish a compiler")
    elif stage != "packer":
        pairs = []
        for label, _source, _outsize, _worksize, expected_result in compiler_cases(stage, seeds):
            left, out, work = buffers[label + "-candidate"]
            right, right_out, right_work = buffers[label + "-reference"]
            row = generation.compare_pair(left, right, out, right_out, work, right_work, expected_result)
            row.update(case=label, expected=expected_result)
            pairs.append(row)
            if label in ("complete-object", "complete-flat"):
                expected_raw = seeds["complete-compiler.o"] if label == "complete-object" else seeds["reference.image.bin"]
                require(left["core_u32"] == len(expected_raw) and out[:left["core_u32"]] == expected_raw,
                        "actual complete compiler product differs")
        require(native["pairs"] == pairs and native.get("reference_products_used_as_candidates") is False,
                "paired result differs from original complete backing bytes")
    for name, call in products.items():
        row, out, _work = buffers[call]
        require(name in SPEC[stage][1] and 0 < row["core_u32"] <= len(out), "invalid product extent")
        product = out[:row["core_u32"]]
        if publish_products:
            save(folder / name, product)
        else:
            require(captures.take(folder / name, maximum=LIMIT) == product,
                    "retained product differs from its original completed backing")
    return buffers


def controller(args):
    output = args.output
    started = time.monotonic()
    report = {"schema": SCHEMA, "profile": PROFILE, "status": "HOLD", "stages": [],
        "completed_native_calls": 0, "object_derived_compiler_calls": 0,
        "actual_candidate_flat_compiler_calls": 0, "reference_compiler_calls": 0,
        "native_hia_packer_calls": 0, "original_worker_generated_object_invocations": 0,
        "scope": {"public_worker_changed": False, "public_resource_exports_enabled": False,
            "scalar_exports": list(EXPORTS), "host_services_self_hosted": False,
            "all_input_refinement_proved": False, "production_activated": False,
            "operator_pin_is_correctness_proof": False, "new_public_execution_authority": False,
            "wall_seconds_per_stage": 20, "cpu_seconds_per_stage": 10,
            "address_space_bytes": 256 << 20, "stack_bytes": 8 << 20, "cleanup_seconds": 3}}
    try:
        source = validate_source(ROOT, args.expected_head)
        build, policy, selection, _observer, _transport, _Image, _Compiler = generation.bootstrap(ROOT, output)
        from hepta.hia_agent_assembly import assemble_program, render_assembly
        from hepta.hia_program import verify_program, HIAProgramRejected
        from tools.hia_selfhost_process_owner import run_owned
        captures = generation.Captures(selection)
        selected = policy.ModuleV9Selection(args.module_manifest, args.module_manifest_sha256)
        require(selected.proof["head"] == args.expected_head, "fresh M0 installation belongs to another source")
        source_raw, original_sources = policy.capture_sources()
        save(output / "source-before.json", source_raw)
        complete = captures.take(ROOT / "examples/hia_bootstrap/selfhost.hepta", policy.SOURCE_SHA, LIMIT)
        program = assemble_program(complete)
        document = program.as_dict()
        require("exports" not in document and len(document["functions"]) == 126 and
                sum(len(fn["blocks"]) for fn in document["functions"]) == 1520 and
                sum(len(block["ops"]) for fn in document["functions"] for block in fn["blocks"]) == 8057 and
                sorted(program.scalar_entrypoints) == list(EXPORTS), "complete compiler Core bodies or exports differ")
        rejected = deepcopy(document); rejected["exports"] = ["f0"]
        try:
            verify_program(rejected)
        except HIAProgramRejected as error:
            require(str(error) == "E_HIA_TYPE: public exports cannot carry resource descriptors",
                    "public resource-export control changed")
        else:
            raise ValueError("public compiler resource entry must remain rejected")
        producer = policy.ModuleV9Producer(args.module_manifest, args.module_manifest_sha256)
        obj, worker = admit_worker(args.worker_report, args.worker_report_sha256, selected,
                                  producer, program, captures, policy)
        reference = captures.take(args.module_manifest.parent / "cold-compiler.image.bin", policy.COLD_IMAGE_SHA, LIMIT)
        image, binding = bind_object(obj, reference)
        object_source = render_assembly({**document, "exports": list(EXPORTS)}).encode()
        seeds = {"reference.image.bin": reference, "complete-compiler.o": obj,
            "complete-flat.hepta": complete, "complete-object.hepta": object_source,
            "sample.hepta": captures.take(ROOT / "examples/hia_bootstrap/bytesum.hepta", maximum=LIMIT),
            "packer.hepta": captures.take(ROOT / PACKER_SOURCE, maximum=LIMIT)}
        input_directory = output / "inputs"; input_directory.mkdir(mode=0o700)
        for name, raw in seeds.items():
            save(input_directory / name, raw)
        inputs = {"schema": SCHEMA, "profile": PROFILE, "source": source,
            "source_map_sha256": digest(source_raw), "module_manifest": str(args.module_manifest),
            "module_manifest_sha256": args.module_manifest_sha256, "worker": worker,
            "object_binding": binding,
            "files": {name: generation.file_pin(selection.capture_file(input_directory / name, LIMIT))
                      for name in seeds}}
        inputs_raw = wire(inputs); save(output / "inputs.json", inputs_raw)
        report.update(source=source, source_map_sha256=digest(source_raw), worker=worker,
                      inputs_sha256=digest(inputs_raw), object_binding=binding)
        admitted, prior_products, prior_buffers = {}, {}, {}
        for stage, count, files in PLAN:
            folder = output / stage; folder.mkdir(mode=0o700)
            request = {"schema": SCHEMA, "profile": PROFILE, "stage": stage,
                       "inputs_sha256": digest(inputs_raw), "prior": dict(admitted)}
            validate_request(request, digest(inputs_raw))
            request_raw = wire(request); save(folder / "request.json", request_raw)
            began = time.monotonic()
            owner = run_owned([sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve()),
                "--output", str(folder), "--child", "--request-sha256", digest(request_raw)],
                cwd=folder, env=CLEAN_ENV, stdout_path=folder / "child.stdout.raw",
                stderr_path=folder / "child.stderr.raw", receipt_path=folder / "owner.json",
                qualification_seconds=20, cleanup_seconds=3)
            row = {"stage": stage, "status": "HOLD", "owner": owner, "elapsed_seconds": time.monotonic() - began}
            report["stages"].append(row)
            interrupted = stage == "interruption"
            generation.validate_owner(owner, interrupted=interrupted)
            require(captures.take(folder / "child.stderr.raw", maximum=1 << 20) == b"",
                    "native owner stderr is not empty")
            native_raw = captures.take(folder /
                ("interrupted-call.json" if interrupted else "native-result.json"), maximum=1 << 20)
            native = json.loads(native_raw)
            require(native["request_sha256"] == digest(request_raw), "actual child request identity changed")
            buffers = reconcile_stage(folder, native, stage, seeds, prior_products, build, policy, selection, captures)
            if stage == "object-1":
                left = prior_buffers["interruption"]["complete-object"]
                right = buffers["complete-object-candidate"]
                require(left[1:] == right[1:] and left[0]["core_u32"] == right[0]["core_u32"],
                        "fresh recovery differs from the complete interrupted call backings")
            prior_buffers[stage] = buffers
            prior_products[stage] = {name: captures.take(folder / name, maximum=LIMIT) for name in files}
            artifacts = {name: generation.file_pin(selection.capture_file(folder / name, LIMIT)) for name in files}
            admission = {"schema": SCHEMA, "profile": PROFILE, "stage": stage,
                "status": "INTERRUPTED_NOT_ADMITTED" if interrupted else "ADMITTED",
                "inputs_sha256": digest(inputs_raw), "request_sha256": digest(request_raw),
                "owner": owner, "native_sha256": digest(native_raw), "artifacts": artifacts, "native_calls": count}
            admission_raw = wire(admission); save(folder / "admission.json", admission_raw)
            admitted[stage] = digest(admission_raw)
            row.update(status=admission["status"], native_calls=count, native_calls_reconciled=True,
                       admission_sha256=digest(admission_raw), artifacts=artifacts)
            report["completed_native_calls"] += count
            if stage == "packer":
                report["reference_compiler_calls"] += count
            elif stage.startswith("pack-"):
                report["native_hia_packer_calls"] += count
            elif interrupted:
                report["object_derived_compiler_calls"] += 1
            else:
                report["reference_compiler_calls"] += count // 2
                report["actual_candidate_flat_compiler_calls" if stage == "flat-successor"
                       else "object_derived_compiler_calls"] += count // 2
            selected.check(); captures.recheck()
            require(policy.capture_sources()[0] == source_raw, "source closure changed between stages")
            print(json.dumps({"stage": stage, "status": row["status"], "native_calls": count,
                              "elapsed_seconds": row["elapsed_seconds"]}), flush=True)
        require(report["completed_native_calls"] == 34 and report["object_derived_compiler_calls"] == 11 and
                report["actual_candidate_flat_compiler_calls"] == 3 and report["reference_compiler_calls"] == 14 and
                report["native_hia_packer_calls"] == 6, "closed actual execution counts differ")
        for item in original_sources:
            require(policy._read(item.path, policy.SOURCE_FILE_LIMIT) == item, "source physical custody changed")
        selected.check(); captures.recheck()
        require(validate_source(ROOT, args.expected_head) == source, "exact source checkout changed")
        source_after = policy.capture_sources()[0]; save(output / "source-after.json", source_after)
        require(source_after == source_raw, "source bytes changed")
        report.update(status="PASS", admitted_object_regenerations=2, admitted_flat_regenerations=3,
            interrupted_object_regenerations_not_admitted=1, all_products_reconciled_after_ECHILD=True,
            reference_products_used_as_candidates=False, elapsed_seconds=time.monotonic() - started)
        return 0
    except Exception as error:
        report.update(error=type(error).__name__ + ": " + str(error), elapsed_seconds=time.monotonic() - started)
        raise
    finally:
        save(output / "report.json", wire(report))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-head")
    parser.add_argument("--module-manifest", type=Path)
    parser.add_argument("--module-manifest-sha256")
    parser.add_argument("--worker-report", type=Path)
    parser.add_argument("--worker-report-sha256")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--controller", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--request-sha256", help=argparse.SUPPRESS)
    args = parser.parse_args()
    require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,
            "isolated no-site no-bytecode Python required")
    require(not any(name.startswith(("HEPTA_", "HIA_")) for name in os.environ),
            "ambient compiler or runtime selectors refused")
    root, args.output = generation.validate_external_paths(ROOT, args.output)
    if args.child:
        require(not args.controller and generation.valid_digest(args.request_sha256, 64),
                "fixed child request pin required")
        return stage_child(args) or 0
    require(generation.valid_digest(args.expected_head, 40) and
            generation.valid_digest(args.module_manifest_sha256, 64) and
            generation.valid_digest(args.worker_report_sha256, 64) and
            args.module_manifest is not None and args.module_manifest.is_absolute() and
            args.worker_report is not None and args.worker_report.is_absolute(),
            "explicit exact source, installation and original Worker report pins required")
    if args.controller:
        return controller(args)
    validate_source(root, args.expected_head)
    args.output.mkdir(mode=0o700, parents=True, exist_ok=False)
    from tools.hia_selfhost_process_owner import run_owned
    command = [sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve()),
        "--expected-head", args.expected_head, "--module-manifest", str(args.module_manifest),
        "--module-manifest-sha256", args.module_manifest_sha256, "--worker-report", str(args.worker_report),
        "--worker-report-sha256", args.worker_report_sha256, "--output", str(args.output), "--controller"]
    owner = run_owned(command, cwd=args.output, env=CLEAN_ENV,
        stdout_path=args.output / "controller.stdout.raw", stderr_path=args.output / "controller.stderr.raw",
        receipt_path=args.output / "controller-owner.json", qualification_seconds=180, cleanup_seconds=3)
    result = {"schema": SCHEMA, "profile": PROFILE, "status": "HOLD", "owner": owner}
    try:
        generation.validate_owner(owner, seconds=180)
        raw = (args.output / "report.json").read_bytes()
        report = json.loads(raw)
        require(report["status"] == "PASS" and report["completed_native_calls"] == 34 and
                report["all_products_reconciled_after_ECHILD"] is True, "full bounded object closure did not pass")
        result.update(status="COMPLETE_COMPILER_OBJECT_CLOSURE_PASS",
            report_sha256=digest(raw), completed_native_calls=34, object_derived_compiler_calls=11,
            public_resource_exports_enabled=False, production_activated=False)
        return 0
    except Exception as error:
        result["error"] = type(error).__name__ + ": " + str(error)
        return 1
    finally:
        save(args.output / "result.json", wire(result))
        print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    raise SystemExit(main())
