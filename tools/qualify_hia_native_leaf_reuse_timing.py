#!/usr/bin/env python3
"""Registered native HIA producer timing against hosted leaves and Rust/C++.

The earlier eight-arm and four-arm experiments remain unchanged. A matching
cold HIA compiler builds the native v3 producer, which owns its object bytes.
Every HIA arm is freshly proved and bound in the same measurement child.
"""
from __future__ import annotations

import argparse
from contextlib import ExitStack
import ctypes
import importlib
import json
import os
from pathlib import Path
import platform
import shutil
import statistics
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools import qualify_hia_scalar_abi_timing as common
from tools import qualify_hia_scalar_abi_reuse_timing as retained

SCHEMA = "hepta.hia.native-scalar-abi-reuse-timing.v1"
ASSETS = ROOT / "benchmarks/hia_native_leaf_reuse_timing"
LOOP_SOURCE = ROOT / "benchmarks/hia_scalar_abi_timing/driver.c"
ARM_KINDS = {"hia_native_leaf_v3": "leaf3_native", "hia_hosted_leaf_v3": "leaf3",
             "hia_hosted_leaf_v2": "leaf2", "rust_o3_lto": "rust", "cpp_gcc_o3_lto": "cpp"}


def protocol():
    result = json.loads(common.read_bytes(ASSETS / "PROTOCOL.json"))
    common.require(result["schema"] == "hepta.hia.native-scalar-abi-reuse-timing-protocol.v1"
                   and result["arms"] == list(ARM_KINDS), "registered native producer arm inventory differs")
    common.require(result["rounds"] == 31 and result["iterations"] == 2000000
                   and result["warmup_iterations"] == 200000 and result["warmup_initial"] == 17,
                   "registered native producer schedule differs")
    original = retained.protocol()
    for key in ("cpp_flags", "rust_flags", "loop_flags", "build_timeout_seconds",
                "proof_timeout_ms", "child_timeout_seconds", "total_timeout_seconds"):
        common.require(result[key] == original[key], "registered original timing limit or flags differ: " + key)
    common.require(result["producer_build_timeout_seconds"] == 60,
                   "registered native producer build budget differs")
    return result


def implementation_identity():
    expected = {
        "common": (common, "tools/qualify_hia_scalar_abi_timing.py"),
        "retained": (retained, "tools/qualify_hia_scalar_abi_reuse_timing.py"),
    }
    for module, relative in expected.values():
        common.require(Path(module.__file__).resolve() == ROOT / relative,
                       "mixed timing helper source: " + relative)
    paths = ("tools/qualify_hia_native_leaf_reuse_timing.py",
             "tools/qualify_hia_scalar_abi_timing.py",
             "tools/qualify_hia_scalar_abi_reuse_timing.py",
             "tools/build_hia_scalar_leaf_reuse_native.py",
             "tools/build_hia_json_preflight.py",
             "tools/qualify_hia_selfhost.py", "tools/qualify_hia_selfhost_cli.py")
    return {"files": {name: common.file_hash(ROOT / name) for name in paths},
            "protocol_sha256": common.file_hash(ASSETS / "PROTOCOL.json"),
            "driver_sha256": common.file_hash(LOOP_SOURCE)}


def native_modules():
    names = ("tools.build_hia_json_preflight", "hepta.hia_compiler_leaf_reuse_producer",
             "hepta.hia_scalar_leaf_reuse_native_shared")
    modules = tuple(importlib.import_module(name) for name in names)
    for name, module in zip(names, modules):
        common.require(Path(module.__file__).resolve() == ROOT / (name.replace(".", "/") + ".py"),
                       "mixed native producer source: " + name)
    return modules


def check_native_selection(selection):
    common.require(type(selection) is dict and
                   selection.get("schema") == SCHEMA + ".native-producer",
                   "an exact native producer selection is required")
    preflight, producer_module, _ = native_modules()
    for role in ("compiler", "cold_report", "manifest", "build_receipt"):
        row = selection[role]
        common.require(common.file_hash(row["path"]) == row["sha256"],
                       "registered native producer input changed: " + role)
    admitted = preflight.admit_cold_build(common.read_bytes(selection["compiler"]["path"]),
                                         common.read_bytes(selection["cold_report"]["path"]))
    common.require(admitted == selection["source_closure"],
                   "native producer cold evidence differs from current complete source")
    producer = producer_module.SelfhostLeafReuseProducer(
        selection["manifest"]["path"], selection["manifest"]["sha256"],
        delivery_profile=producer_module.DELIVERY)
    common.require(producer.description() == selection["description"],
                   "registered native producer executable or source changed")
    return producer


def prepare_native_producer(api, output, configuration, compiler, cold_report, deadline):
    preflight, producer_module, _ = native_modules()
    compiler, cold_report = Path(compiler).resolve(strict=True), Path(cold_report).resolve(strict=True)
    compiler_bytes, cold_bytes = common.read_bytes(compiler), common.read_bytes(cold_report)
    admitted = preflight.admit_cold_build(compiler_bytes, cold_bytes)
    inputs = {"compiler": {"path": str(compiler), "sha256": common.digest_bytes(compiler_bytes)},
              "cold_report": {"path": str(cold_report), "sha256": common.digest_bytes(cold_bytes)},
              "source_closure": admitted,
              "bootstrap_included_in_parent_wall": False,
              "unobserved_bootstrap_cost_is_zero": False}
    common.save(output / "NATIVE_PRODUCER_INPUTS.json", inputs)
    command = [sys.executable, "-B", str(ROOT / "tools/build_hia_scalar_leaf_reuse_native.py"),
               "--compiler", str(compiler), "--cold-report", str(cold_report),
               "--output", str(output / "producer")]
    common.command(api, command, output / "commands", "native-producer-build",
                   configuration["producer_build_timeout_seconds"], deadline)
    manifest, build_path = output / "producer/producer-manifest.json", output / "producer/build.json"
    build = json.loads(common.read_bytes(build_path))
    common.require(build.get("schema") == "hepta.hia.native-scalar-leaf-producer-build.v3"
                   and build.get("status") == "BUILT_FROM_MATCHING_COLD_COMPILER"
                   and build.get("compiler_sha256") == inputs["compiler"]["sha256"]
                   and build.get("cold_report_sha256") == inputs["cold_report"]["sha256"],
                   "actual native producer build did not consume the registered cold compiler")
    claims = build.get("claims", {})
    common.require(claims.get("native_instruction_and_elf_producer") is True
                   and claims.get("python_emitter_used") is False
                   and claims.get("python_register_allocator_used") is False
                   and claims.get("external_linker_used") is False,
                   "native producer build has unexpected ownership")
    manifest_pin = common.file_hash(manifest)
    common.require(build.get("producer_manifest_sha256") == manifest_pin,
                   "native build manifest pin differs")
    producer = producer_module.SelfhostLeafReuseProducer(
        manifest, manifest_pin, delivery_profile=producer_module.DELIVERY)
    selection = {"schema": SCHEMA + ".native-producer", **inputs,
                 "manifest": {"path": str(manifest), "sha256": manifest_pin},
                 "build_receipt": {"path": str(build_path), "sha256": common.file_hash(build_path)},
                 "description": producer.description()}
    check_native_selection(selection)
    return selection


def core_document():
    document = common.core_document("leaf2")
    document["schema"] = "hepta.hia.program.v8"
    return document


def leaf_plan(kind, checked, api):
    common.require(kind in {"leaf2", "leaf3", "leaf3_native"}, "unknown native timing leaf arm")
    return retained.leaf_plan("leaf3" if kind == "leaf3_native" else kind, checked, api)


def build_leaf(name, api, output, configuration, tools, deadline, *, native_selection):
    folder = output / "arms" / name
    folder.mkdir()
    kind, commands, started = ARM_KINDS[name], [], time.monotonic_ns()
    record = {"arm": name, "kind": kind, "status": "failed"}
    try:
        checked = api.program.verify_program(core_document())
        plan = leaf_plan(kind, checked, api)
        common.save(folder / "core.json", checked.as_dict())
        common.save(folder / "plan.json", plan)
        remaining = min(configuration["build_timeout_seconds"], deadline - time.monotonic())
        common.require(remaining > 0, "total preparation deadline exhausted")
        if kind == "leaf3_native":
            check_native_selection(native_selection)
            _, _, builder = native_modules()
            build = builder.build_verified_native_scalar_leaf_reuse(
                checked.as_dict(), folder / "final.so", machine_plan=plan,
                manifest=native_selection["manifest"]["path"],
                manifest_sha256=native_selection["manifest"]["sha256"],
                linker=tools["linker"]["path"], command_log=commands,
                timeout_ms=configuration["proof_timeout_ms"], timeout_seconds=remaining,
                query_directory=folder / "build-queries")
            claims = build.get("claims", {})
            common.require(claims.get("native_compiler_executed") is True
                           and claims.get("python_emitter_used") is False
                           and claims.get("python_register_allocator_used") is False
                           and claims.get("fallback_used") is False
                           and build.get("producer") == native_selection["description"],
                           "native timing arm did not retain its actual HIA producer")
            object_bytes = bytes.fromhex(build["object_bytes_hex"])
            text_bytes, text_sha = build["machine_text_bytes"], build["machine_text_sha256"]
            instruction_profile = build["scalar_instruction_profile"]
            record["producer_mode"] = "actual_hia_native_v3"
            record["native_producer_manifest_sha256"] = native_selection["manifest"]["sha256"]
            check_native_selection(native_selection)
        else:
            image = api.leaf.emit_scalar_leaf(checked, machine_plan=plan)
            object_bytes, text_bytes = image.object_bytes, len(image.text_bytes)
            text_sha, instruction_profile = common.digest_bytes(image.text_bytes), image.scalar_instruction_profile
            build = api.leaf.build_verified_scalar_leaf(checked, folder / "final.so", machine_plan=plan,
                linker=tools["linker"]["path"], command_log=commands,
                timeout_ms=configuration["proof_timeout_ms"], timeout_seconds=remaining,
                query_directory=folder / "build-queries")
            record["producer_mode"] = "hosted_python_explicit_leaf"
        common.require(build["object_sha256"] == common.digest_bytes(object_bytes)
                       and build["artifact_sha256"] == common.file_hash(folder / "final.so"),
                       "built timing subject differs from the captured original bytes")
        (folder / "object.o").write_bytes(object_bytes)
        common.save(folder / "build-receipt.json", build)
        record.update(status="built", core_sha256=checked.sha256,
                      plan_sha256=common.file_hash(folder / "plan.json"),
                      object_sha256=common.file_hash(folder / "object.o"),
                      artifact_sha256=common.file_hash(folder / "final.so"),
                      machine_text_bytes=text_bytes, machine_text_sha256=text_sha,
                      build_receipt_sha256=common.file_hash(folder / "build-receipt.json"),
                      proof_options={"artifact_layout": api.leaf_elf.LEAF_LAYOUT,
                                     "scalar_instruction_profile": instruction_profile})
        return record
    except Exception as error:
        record["error"] = common.failure(error)
        raise
    finally:
        record["wall_ns"] = time.monotonic_ns() - started
        record["commands"] = commands
        common.save(folder / "BUILD.json", record)


def byte_comparison(builds):
    by_name = {row["arm"]: row for row in builds}
    native, hosted = by_name["hia_native_leaf_v3"], by_name["hia_hosted_leaf_v3"]
    common.require(native["core_sha256"] == hosted["core_sha256"]
                   and native["plan_sha256"] == hosted["plan_sha256"],
                   "native and hosted v3 must use the same explicit Core and machine plan")
    return {"core_and_plan_identical": True,
            "machine_text_bytes_equal": native["machine_text_bytes"] == hosted["machine_text_bytes"],
            "machine_text_sha256_equal": native["machine_text_sha256"] == hosted["machine_text_sha256"],
            "object_sha256_equal": native["object_sha256"] == hosted["object_sha256"],
            "artifact_sha256_equal": native["artifact_sha256"] == hosted["artifact_sha256"],
            "matching_hashes_substitute_for_fresh_child_proof": False}


def summarize(rows, configuration):
    result = common.summarize(rows, configuration)
    result["native_comparisons"] = None
    if result["complete"]:
        elapsed = {(row["round"], row["arm"]): row["measurement"]["elapsed_ns"] for row in rows}
        comparisons = {}
        for denominator in configuration["arms"][1:]:
            paired = [elapsed[(trial, "hia_native_leaf_v3")] / elapsed[(trial, denominator)]
                      for trial in range(configuration["rounds"])]
            comparisons[denominator] = {"numerator": "hia_native_leaf_v3", "denominator": denominator,
                "paired_round_ratios": paired, "median": statistics.median(paired),
                "observed_minimum": min(paired), "observed_maximum": max(paired),
                "range_is_confidence_interval": False}
        result["native_comparisons"] = comparisons
    return result

def measurement_child(source_root, registration_path):
    started = time.monotonic_ns()
    registration_path = Path(registration_path).resolve(strict=True)
    output, checkpoint = registration_path.parent, registration_path.parent / "child"
    checkpoint.mkdir()
    configuration, api = protocol(), common.product_api(source_root)
    registration = json.loads(common.read_bytes(registration_path))
    report = {"schema": SCHEMA + ".child", "status": "failed", "process_id": os.getpid(),
              "registration_sha256": common.file_hash(registration_path), "source_inputs_unchanged": False}
    handles = {}
    try:
        common.require(Path(source_root).resolve() == ROOT, "measurement source root differs")
        check_native_selection(registration["native_producer"])
        common.require_host()
        common.require(registration["protocol"] == configuration
                       and registration["schedule"] == common.schedule(configuration),
                       "child registration differs from frozen reuse protocol")
        common.require(registration["source_identity"] == common.source_identity(source_root),
                       "child source identity differs")
        common.require(registration["implementation"] == implementation_identity(),
                       "reuse or common runner source changed")
        common.require([(arm["arm"], arm["kind"]) for arm in registration["builds"]] == list(ARM_KINDS.items()),
                       "prepared reuse arm inventory differs")
        cpu = registration["selected_cpu"]
        common.require(type(cpu) is int and cpu in os.sched_getaffinity(0), "registered CPU is unavailable")
        os.sched_setaffinity(0, {cpu})
        report["selected_cpu"] = cpu
        with ExitStack() as stack:
            _, loop_fd, loop = stack.enter_context(common.loaded_library(api, output / "loop.so",
                registration["loop_sha256"], "hia_time_u8"))
            loop.argtypes = [ctypes.c_void_p, ctypes.c_uint64, ctypes.c_uint64, ctypes.c_uint32,
                             ctypes.POINTER(common.Timing)]
            loop.restype = ctypes.c_int
            loop_binding = api.mapping.verify_loaded_symbols(loop_fd, {"hia_time_u8": loop})
            report["loop_binding"] = loop_binding
            for arm in registration["builds"]:
                if arm["kind"].startswith("leaf"):
                    common.require(common.file_hash(output / "arms" / arm["arm"] / "build-receipt.json")
                                   == arm["build_receipt_sha256"], "original HIA build receipt changed")
                if arm["kind"] == "leaf3_native":
                    common.require(arm["producer_mode"] == "actual_hia_native_v3"
                                   and arm["native_producer_manifest_sha256"]
                                   == registration["native_producer"]["manifest"]["sha256"],
                                   "native arm producer provenance differs")
                owner = common.prepare_loaded_arm(api, stack, output, arm, configuration, checkpoint)
                owner["subject"] = {
                    "artifact_sha256": arm["artifact_sha256"], "object_sha256": arm.get("object_sha256"),
                    "preparation_sha256": common.file_hash(checkpoint / (arm["arm"] + ".preparation.json")),
                    "fresh_proof_sha256": (common.file_hash(checkpoint / (arm["arm"] + ".proof.json"))
                                           if arm["kind"] not in {"rust", "cpp"} else None),
                }
                handles[arm["arm"]] = owner

            def invoke(address, warmup, calls, initial):
                common.require(api.mapping.verify_loaded_symbols(loop_fd, {"hia_time_u8": loop}) == loop_binding,
                               "common timing loop mapping differs")
                observed = common.Timing()
                code = loop(address, warmup, calls, initial, ctypes.byref(observed))
                common.require(code == 0, "common C timing loop failed with code " + str(code))
                return {key: getattr(observed, key) for key, _ in common.Timing._fields_}

            for planned in registration["schedule"]:
                owner = handles[planned["arm"]]
                row = common.observe_sample(planned, owner["address"], owner["bind"], invoke)
                row.update(process_id=os.getpid(), registration_sha256=report["registration_sha256"],
                           subject=owner["subject"])
                common.save(checkpoint / ("sample-" + str(planned["index"]).zfill(4) + ".json"), row)
                common.require(row["status"] == "observed", "a native producer sample failed; subsequent rows remain not_run")
            report["final_loop_binding"] = api.mapping.verify_loaded_symbols(loop_fd, {"hia_time_u8": loop})
            common.require(report["final_loop_binding"] == loop_binding, "common timing loop final mapping differs")
            handles.clear()
            owner = None
        report["source_inputs_unchanged"] = common.source_identity(source_root) == registration["source_identity"]
        common.require(report["source_inputs_unchanged"] and
                       registration["implementation"] == implementation_identity(),
                       "source changed during native producer measurement")
        check_native_selection(registration["native_producer"])
        report["status"] = "completed"
    except Exception as error:
        report["error"] = common.failure(error)
    finally:
        handles.clear()
        report["wall_ns"] = time.monotonic_ns() - started
        common.save(checkpoint / "CHILD.json", report)
    print(json.dumps({"status": report["status"], "child_report": str(checkpoint / "CHILD.json")}))
    return 0 if report["status"] == "completed" else 2


def run(source_root, output, *, compiler, cold_report, cc="cc", cxx="g++",
        rustc="rustc", linker="ld", cpu=None):
    source_root, output = Path(source_root).resolve(strict=True), Path(output).resolve()
    common.require(not output.is_relative_to(source_root) and not output.is_relative_to(ROOT),
                   "evidence must be outside both source directories")
    output.mkdir(parents=True, exist_ok=False)
    (output / "arms").mkdir()
    (output / "commands").mkdir()
    started, configuration = time.monotonic_ns(), protocol()
    deadline = time.monotonic() + configuration["total_timeout_seconds"]
    planned = common.schedule(configuration)
    report = {"schema": SCHEMA, "status": "failed", "protocol": configuration, "samples": [],
              "planned_samples": len(planned), "builds": [], "errors": [],
              "measurement_child_requested": False, "native_timing_return_observed": False,
              "functional_acceptance": False, "performance_advantage_established": False,
              "production_activation_allowed": False, "cost_scope": configuration["cost_scope"],
              "unmeasured_lifecycle_costs": configuration["unmeasured_lifecycle_costs"]}
    common.save(output / "PLAN.json", {"protocol": configuration, "schedule": planned})
    try:
        common.require_host()
        common.require(source_root == ROOT, "native producer and timing runner need one exact source root")
        api = common.product_api(source_root)
        sources, implementation = common.source_identity(source_root), implementation_identity()
        tools = {}
        for name, selected in (("cc", cc), ("cxx", cxx), ("rustc", rustc), ("linker", linker)):
            found = shutil.which(selected)
            common.require(found is not None, "compiler/linker not found: " + name)
            path = str(Path(found).resolve())
            observed = common.command(api, [path, "--version"], output / "commands", name + "-version", 10, deadline)
            tools[name] = {"path": path, "sha256": api.tools.digest_executable(path), "version": observed["stdout"]}
        common.require("Free Software Foundation" in tools["cxx"]["version"], "the registered C++ arm requires GCC")
        common.require(tools["rustc"]["version"].startswith("rustc "), "the registered Rust arm requires rustc")
        report["tools"] = tools
        native_selection = prepare_native_producer(api, output, configuration, compiler, cold_report, deadline)
        report["native_producer"] = native_selection
        shutil.copyfile(LOOP_SOURCE, output / "driver.c")
        common.command(api, [tools["cc"]["path"], *configuration["loop_flags"], str(output / "driver.c"),
                            "-o", str(output / "loop.so")], output / "commands", "common-loop", 60, deadline)
        for name, kind in ARM_KINDS.items():
            common.require(time.monotonic() < deadline, "total preparation deadline exhausted")
            if kind.startswith("leaf"):
                report["builds"].append(build_leaf(name, api, output, configuration, tools, deadline, native_selection=native_selection))
                continue
            folder = output / "arms" / name
            folder.mkdir()
            source = folder / ("affine.rs" if kind == "rust" else "affine.cpp")
            source.write_text(common.RUST_SOURCE if kind == "rust" else common.CPP_SOURCE)
            begun = time.monotonic_ns()
            common.command(api, [tools["rustc" if kind == "rust" else "cxx"]["path"],
                *configuration["rust_flags" if kind == "rust" else "cpp_flags"],
                str(source), "-o", str(folder / "final.so")], output / "commands", name,
                configuration["build_timeout_seconds"], deadline)
            record = {"arm": name, "kind": kind, "status": "built", "source_sha256": common.file_hash(source),
                      "artifact_sha256": common.file_hash(folder / "final.so"), "wall_ns": time.monotonic_ns() - begun}
            common.save(folder / "BUILD.json", record)
            report["builds"].append(record)
        report["native_hosted_byte_comparison"] = byte_comparison(report["builds"])
        allowed = sorted(os.sched_getaffinity(0))
        selected = allowed[-1] if cpu is None else cpu
        common.require(type(selected) is int and selected in allowed, "selected CPU is outside current affinity")
        registration = {"schema": SCHEMA + ".registration", "protocol": configuration, "schedule": planned,
            "source_root": str(source_root), "source_identity": sources, "implementation": implementation,
            "native_producer": native_selection,
            "driver_source_sha256": common.file_hash(output / "driver.c"),
            "loop_sha256": common.file_hash(output / "loop.so"), "builds": report["builds"], "tools": tools,
            "selected_cpu": selected, "host": {"platform": platform.platform(), "python": sys.version,
                "allowed_cpus": allowed, "frequency_controlled": False, "exclusive_cpu": False}}
        common.require(common.source_identity(source_root) == sources and implementation_identity() == implementation,
                       "source changed during native producer preparation")
        common.require(registration["driver_source_sha256"] == implementation["driver_sha256"],
                       "common C loop source differs")
        check_native_selection(native_selection)
        common.save(output / "REGISTRATION.json", registration)
        report["registration_sha256"] = common.file_hash(output / "REGISTRATION.json")
        report["measurement_child_requested"] = True
        common.command(api, [sys.executable, "-B", str(Path(__file__).resolve()), "measure-child", "--source-root",
                            str(source_root), "--registration", str(output / "REGISTRATION.json")],
                       output / "commands", "measurement-child", configuration["child_timeout_seconds"], deadline)
        child = json.loads(common.read_bytes(output / "child/CHILD.json"))
        common.require(child["status"] == "completed" and child["source_inputs_unchanged"] is True
                       and child["registration_sha256"] == report["registration_sha256"], "native producer child is incomplete")
        common.require(common.source_identity(source_root) == sources and implementation_identity() == implementation
                       and common.file_hash(output / "REGISTRATION.json") == report["registration_sha256"]
                       and all(api.tools.digest_executable(row["path"]) == row["sha256"] for row in tools.values()),
                       "source, tools or registration changed during native producer experiment")
        check_native_selection(native_selection)
        expected_builds = {arm["arm"]: arm for arm in report["builds"]}
        preparations = {name: json.loads(common.read_bytes(output / "child" / (name + ".preparation.json")))
                        for name in expected_builds}
        for row in common.collect_samples(planned, output / "child"):
            common.require(row["status"] == "observed" and row.get("process_id") == child["process_id"]
                           and row.get("registration_sha256") == report["registration_sha256"],
                           "sample is not from the registered native producer child")
            arm, subject = expected_builds[row["arm"]], row.get("subject", {})
            prepared = preparations[row["arm"]]
            common.require(prepared.get("status") == "prepared" and
                           prepared.get("function_address") == row["entry_address"],
                           "timed pointer differs from the same child's prepared entry")
            common.require(subject.get("artifact_sha256") == arm["artifact_sha256"]
                           and subject.get("object_sha256") == arm.get("object_sha256")
                           and subject.get("preparation_sha256") == common.file_hash(
                               output / "child" / (row["arm"] + ".preparation.json")),
                           "sample differs from the prepared original subject")
            if arm["kind"].startswith("leaf"):
                common.require(prepared.get("fresh_proof_validated") is True
                               and subject.get("fresh_proof_sha256") == prepared.get("proof_sha256")
                               == common.file_hash(output / "child" / (row["arm"] + ".proof.json")),
                               "native producer sample is missing its fresh child proof identity")
                common.require(common.file_hash(output / "arms" / arm["arm"] / "build-receipt.json")
                               == arm["build_receipt_sha256"], "HIA build receipt changed during measurement")
        report.update(child=child, status="completed")
    except Exception as error:
        report["errors"].append(common.failure(error))
    finally:
        producer_attempt = output / "commands/native-producer-build.command.json"
        report["native_producer_build_attempt"] = {"status": "not_run"}
        if producer_attempt.exists():
            try:
                report["native_producer_build_attempt"] = json.loads(common.read_bytes(producer_attempt))
            except (OSError, ValueError) as error:
                report["native_producer_build_attempt"] = {"status": "invalid_record", "error": common.failure(error)}
        report["build_attempts"] = []
        for name, kind in ARM_KINDS.items():
            path, command_path = output / "arms" / name / "BUILD.json", output / "commands" / (name + ".command.json")
            try:
                if path.exists():
                    record = json.loads(common.read_bytes(path))
                elif command_path.exists():
                    record = {"arm": name, "kind": kind, "status": "failed",
                              "command_receipt": json.loads(common.read_bytes(command_path))}
                else:
                    record = {"arm": name, "kind": kind, "status": "not_run"}
                report["build_attempts"].append(record)
            except (OSError, ValueError) as error:
                report["build_attempts"].append({"arm": name, "kind": kind, "status": "invalid_record",
                                               "error": common.failure(error)})
        child_path = output / "child/CHILD.json"
        if "child" not in report and child_path.exists():
            try:
                report["child"] = json.loads(common.read_bytes(child_path))
            except (OSError, ValueError) as error:
                report["errors"].append(common.failure(error))
        report["samples"] = common.collect_samples(planned, output / "child")
        report["native_timing_return_observed"] = any(row.get("timing_result_observed") is True for row in report["samples"])
        report["summary"] = summarize(report["samples"], configuration)
        report["functional_acceptance"] = report["status"] == "completed" and report["summary"]["complete"]
        report["total_observed_wall_ns"] = time.monotonic_ns() - started
        common.save(output / "RESULT.json", report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    running = actions.add_parser("run")
    running.add_argument("--source-root", type=Path, required=True)
    running.add_argument("--output", type=Path, required=True)
    running.add_argument("--compiler", type=Path, required=True)
    running.add_argument("--cold-report", type=Path, required=True)
    for name, default in (("cc", "cc"), ("cxx", "g++"), ("rustc", "rustc"), ("linker", "ld")):
        running.add_argument("--" + name, default=default)
    running.add_argument("--cpu", type=int)
    child = actions.add_parser("measure-child")
    child.add_argument("--source-root", type=Path, required=True)
    child.add_argument("--registration", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.action == "measure-child":
            return measurement_child(args.source_root, args.registration)
        result = run(args.source_root, args.output, compiler=args.compiler, cold_report=args.cold_report,
                     cc=args.cc, cxx=args.cxx, rustc=args.rustc,
                     linker=args.linker, cpu=args.cpu)
        print(json.dumps({"status": result["status"], "functional_acceptance": result["functional_acceptance"],
            "observed_samples": result["summary"]["observed_samples"], "planned_samples": result["planned_samples"],
            "report": str(args.output / "RESULT.json"), "performance_advantage_established": False}))
        return 0 if result["functional_acceptance"] else 2
    except (OSError, ValueError) as error:
        print(json.dumps({"status": "failed", "error": common.failure(error), "performance_advantage_established": False}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
