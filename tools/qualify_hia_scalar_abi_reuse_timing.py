#!/usr/bin/env python3
"""Independently registered four-arm timing of explicit scalar leaf v3 reuse.

The original eight-arm protocol and runner stay byte-for-byte unchanged. This
experiment reuses their sealed-owner, supplied-byte proof and sample transaction
helpers, and binds both runner files in every registration and child execution.
"""
from __future__ import annotations

import argparse
from contextlib import ExitStack
import ctypes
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

SCHEMA = "hepta.hia.scalar-abi-reuse-timing.v1"
ASSETS = ROOT / "benchmarks/hia_scalar_abi_reuse"
ARM_KINDS = {"hia_leaf_v2": "leaf2", "hia_leaf_v3": "leaf3",
             "rust_o3_lto": "rust", "cpp_gcc_o3_lto": "cpp"}


def protocol():
    result = json.loads(common.read_bytes(ASSETS / "PROTOCOL.json"))
    common.require(result["schema"] == "hepta.hia.scalar-abi-reuse-timing-protocol.v1"
                   and result["arms"] == list(ARM_KINDS), "registered reuse arm inventory differs")
    common.require(result["rounds"] == 31 and result["iterations"] == 2000000
                   and result["warmup_iterations"] == 200000 and result["warmup_initial"] == 17,
                   "registered reuse schedule differs")
    return result


def implementation_identity():
    common.require(Path(common.__file__).resolve() == ROOT / "tools/qualify_hia_scalar_abi_timing.py",
                   "mixed common timing runner source")
    return {"runner_sha256": common.file_hash(__file__),
            "common_runner_sha256": common.file_hash(common.__file__),
            "assets": {name: common.file_hash(ASSETS / name) for name in ("PROTOCOL.json", "driver.c")}}


def leaf_plan(kind, checked, api):
    if kind == "leaf2":
        return common.plan_for("leaf2", checked, api)
    common.require(kind == "leaf3", "unknown reuse leaf arm")
    return {"schema": api.leaf.PLAN_SCHEMA_V3, "profile": api.leaf.PROFILE_V3,
            "core_sha256": checked.sha256,
            "abi_registers": {"parameter": "rdi", "result": "rax"},
            "value_registers": {"x": "rdi", "factor": "r9", "product": "rax",
                                "one": "r8", "answer": "rax"},
            "constant_forms": {"factor": "materialize64", "one": "embedded_only"},
            "operation_forms": {"product": "register", "answer": "rhs_simm8"},
            "operand_reuse": {"product": "copy_lhs", "answer": "reuse_dying_lhs"}}


def build_leaf(name, api, output, configuration, tools, deadline):
    folder = output / "arms" / name
    folder.mkdir()
    kind, commands, started = ARM_KINDS[name], [], time.monotonic_ns()
    record = {"arm": name, "kind": kind, "status": "failed"}
    try:
        checked = api.program.verify_program(common.core_document("leaf2"))
        plan = leaf_plan(kind, checked, api)
        image = api.leaf.emit_scalar_leaf(checked, machine_plan=plan)
        common.save(folder / "core.json", checked.as_dict())
        common.save(folder / "plan.json", plan)
        (folder / "object.o").write_bytes(image.object_bytes)
        remaining = min(configuration["build_timeout_seconds"], deadline - time.monotonic())
        common.require(remaining > 0, "total preparation deadline exhausted")
        build = api.leaf.build_verified_scalar_leaf(checked, folder / "final.so", machine_plan=plan,
            linker=tools["linker"]["path"], command_log=commands,
            timeout_ms=configuration["proof_timeout_ms"], timeout_seconds=remaining,
            query_directory=folder / "build-queries")
        common.save(folder / "build-receipt.json", build)
        record.update(status="built", core_sha256=checked.sha256,
                      object_sha256=common.file_hash(folder / "object.o"),
                      artifact_sha256=common.file_hash(folder / "final.so"),
                      machine_text_bytes=len(image.text_bytes),
                      proof_options={"artifact_layout": api.leaf_elf.LEAF_LAYOUT,
                                     "scalar_instruction_profile": image.scalar_instruction_profile})
        return record
    except Exception as error:
        record["error"] = common.failure(error)
        raise
    finally:
        record["wall_ns"] = time.monotonic_ns() - started
        record["commands"] = commands
        common.save(folder / "BUILD.json", record)


def summarize(rows, configuration):
    result = common.summarize(rows, configuration)
    result["reuse_vs_baseline"] = None
    if result["complete"]:
        elapsed = {(row["round"], row["arm"]): row["measurement"]["elapsed_ns"] for row in rows}
        paired = [elapsed[(trial, "hia_leaf_v3")] / elapsed[(trial, "hia_leaf_v2")]
                  for trial in range(configuration["rounds"])]
        result["reuse_vs_baseline"] = {
            "numerator": "hia_leaf_v3", "denominator": "hia_leaf_v2",
            "paired_round_ratios": paired, "median": statistics.median(paired),
            "observed_minimum": min(paired), "observed_maximum": max(paired),
            "range_is_confidence_interval": False,
        }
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
                common.require(row["status"] == "observed", "a reuse sample failed; subsequent rows remain not_run")
            report["final_loop_binding"] = api.mapping.verify_loaded_symbols(loop_fd, {"hia_time_u8": loop})
            common.require(report["final_loop_binding"] == loop_binding, "common timing loop final mapping differs")
            handles.clear()
            owner = None
        report["source_inputs_unchanged"] = common.source_identity(source_root) == registration["source_identity"]
        common.require(report["source_inputs_unchanged"] and
                       registration["implementation"] == implementation_identity(),
                       "source changed during reuse measurement")
        report["status"] = "completed"
    except Exception as error:
        report["error"] = common.failure(error)
    finally:
        handles.clear()
        report["wall_ns"] = time.monotonic_ns() - started
        common.save(checkpoint / "CHILD.json", report)
    print(json.dumps({"status": report["status"], "child_report": str(checkpoint / "CHILD.json")}))
    return 0 if report["status"] == "completed" else 2


def run(source_root, output, *, cc="cc", cxx="g++", rustc="rustc", linker="ld", cpu=None):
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
        shutil.copyfile(ASSETS / "driver.c", output / "driver.c")
        common.command(api, [tools["cc"]["path"], *configuration["loop_flags"], str(output / "driver.c"),
                            "-o", str(output / "loop.so")], output / "commands", "common-loop", 60, deadline)
        for name, kind in ARM_KINDS.items():
            common.require(time.monotonic() < deadline, "total preparation deadline exhausted")
            if kind.startswith("leaf"):
                report["builds"].append(build_leaf(name, api, output, configuration, tools, deadline))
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
        allowed = sorted(os.sched_getaffinity(0))
        selected = allowed[-1] if cpu is None else cpu
        common.require(type(selected) is int and selected in allowed, "selected CPU is outside current affinity")
        registration = {"schema": SCHEMA + ".registration", "protocol": configuration, "schedule": planned,
            "source_root": str(source_root), "source_identity": sources, "implementation": implementation,
            "driver_source_sha256": common.file_hash(output / "driver.c"),
            "loop_sha256": common.file_hash(output / "loop.so"), "builds": report["builds"], "tools": tools,
            "selected_cpu": selected, "host": {"platform": platform.platform(), "python": sys.version,
                "allowed_cpus": allowed, "frequency_controlled": False, "exclusive_cpu": False}}
        common.require(common.source_identity(source_root) == sources and implementation_identity() == implementation,
                       "source changed during reuse preparation")
        common.require(registration["driver_source_sha256"] == implementation["assets"]["driver.c"],
                       "common C loop source differs")
        common.save(output / "REGISTRATION.json", registration)
        report["registration_sha256"] = common.file_hash(output / "REGISTRATION.json")
        report["measurement_child_requested"] = True
        common.command(api, [sys.executable, "-B", str(Path(__file__).resolve()), "measure-child", "--source-root",
                            str(source_root), "--registration", str(output / "REGISTRATION.json")],
                       output / "commands", "measurement-child", configuration["child_timeout_seconds"], deadline)
        child = json.loads(common.read_bytes(output / "child/CHILD.json"))
        common.require(child["status"] == "completed" and child["source_inputs_unchanged"] is True
                       and child["registration_sha256"] == report["registration_sha256"], "reuse child is incomplete")
        common.require(common.source_identity(source_root) == sources and implementation_identity() == implementation
                       and common.file_hash(output / "REGISTRATION.json") == report["registration_sha256"]
                       and all(api.tools.digest_executable(row["path"]) == row["sha256"] for row in tools.values()),
                       "source, tools or registration changed during reuse experiment")
        expected_builds = {arm["arm"]: arm for arm in report["builds"]}
        preparations = {name: json.loads(common.read_bytes(output / "child" / (name + ".preparation.json")))
                        for name in expected_builds}
        for row in common.collect_samples(planned, output / "child"):
            common.require(row["status"] == "observed" and row.get("process_id") == child["process_id"]
                           and row.get("registration_sha256") == report["registration_sha256"],
                           "sample is not from the registered reuse child")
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
                               "reuse sample is missing its fresh child proof identity")
        report.update(child=child, status="completed")
    except Exception as error:
        report["errors"].append(common.failure(error))
    finally:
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
        result = run(args.source_root, args.output, cc=args.cc, cxx=args.cxx, rustc=args.rustc,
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
