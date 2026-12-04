"""One fixed, finite original-package validation episode; no timing campaign.

All 2,489 measurement rows remain allocated and unattempted/unsupported. The
separate 77-case public preflight inventory executes no measured batches. Only
an actual PackageReadback and the frozen original process owner can launch it.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import re
import resource
import stat
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))
import benchmark_hia_kernel_package as adapter
import hia_kernel_package_profile as profile

SCHEMA = "hepta.hia.kernel-package-limited-validation.v1"
REQUEST_SCHEMA = "hepta.hia.kernel-package-limited-validation-request.v1"
VALIDATION_LENGTHS = (0, 257, 65536)
VALIDATION_ARMS = ("c", "cpp", "rust", "verified-sse2-64")
NATIVE_BUILDS = (("scalar", "scalar-direct"), ("scalar", "scalar-verified"),
                 ("sum", "verified-sse2-64"), ("zero", "verified-sse2-64"),
                 ("copy", "verified-sse2-64"))
ADAPTER_PIN = {"bytes":72304,"sha256":"0991321668ce024330894c71bfe837e2bd8cc530c6f29e04478a58ccdfd204f1"}
SCALAR_HELPER_PIN = {"bytes":2166,"sha256":"04d9af94cbd8d9828b44aa7c8206ec77e9c131760f3f51d29c55933bc319d4cc"}
FROZEN_INPUTS = dict(adapter.FROZEN_INPUTS, **{
    "tools/benchmark_hia_kernel_package.py": ADAPTER_PIN,
    "benchmarks/hia_verified_kernels/scalar_package_validate.c": SCALAR_HELPER_PIN,
})
OWNER_SHA256 = adapter.OWNER_SHA256
MAX_DIRECTORIES_PER_READER = adapter.MAX_DIRECTORIES_PER_READER
MAX_NONPACKAGE_FILES = adapter.MAX_NONPACKAGE_FILES
DESCRIPTOR_RESERVE = adapter.DESCRIPTOR_RESERVE
require = adapter.require
_path = adapter._path
_hex = adapter._hex
_deadline = adapter._deadline
_source = adapter._source
_create = adapter._create
descriptor_requirement = adapter.descriptor_requirement


def frozen_request(raw):
    """A data request never authorizes a package, process or valid result."""
    request = adapter.strict_json(raw)
    require(type(request) is dict and request.get("schema") == REQUEST_SCHEMA
            and "validator_sha256" in request, "original fixed validation request required")
    _hex(request["validator_sha256"], "validator")
    base = deepcopy(request)
    del base["validator_sha256"]
    base["schema"] = adapter.REQUEST_SCHEMA
    window = base.get("operator_window")
    require(type(window) is dict and window.get("scope") ==
            "operator-coordinated native validation window; no host exclusivity proof",
            "explicit validation window required")
    window["scope"] = "operator-coordinated native timing window; no host exclusivity proof"
    adapter.frozen_request(profile.wire(base))
    require(request["adapter_sha256"] == ADAPTER_PIN["sha256"],
            "validation must use the exact frozen adapter source")
    require(profile.wire(request) == raw, "complete canonical original validation request required")
    return request


def validation_inventory():
    """Fixed public subset; no caller-selected lengths, arms or replacements."""
    cases = []
    for original in profile.inventory():
        scalar = original["mode"] == "scalar"
        if not scalar and not (original["phase"] == "controlled-layout"
                and original["length"] in VALIDATION_LENGTHS
                and original["arm"] in VALIDATION_ARMS):
            continue
        row = deepcopy(original)
        row["original_case_key"] = deepcopy(original["key"])
        row["key"] = ["limited-untimed-preflight", *original["key"]]
        row["timed_samples"] = 0
        row["validation_calls"] = 257 if scalar else None
        row["status"] = "NOT_ATTEMPTED"
        row["attempt"] = None
        row["observation"] = None
        cases.append(row)
    require(len(cases) == len({tuple(r["key"]) for r in cases}) == 77,
            "fixed public validation inventory differs")
    require(sum(r["mode"] == "scalar" for r in cases) == 5, "fixed scalar preflight inventory differs")
    return cases


def scalar_projection(raw, cpu):
    """Strict pure projection; this function does not prove execution."""
    require(type(raw) is bytes and raw.endswith(b"\n") and len(raw.splitlines()) == 1,
            "complete single scalar observation required")
    value = adapter.strict_json(raw)
    require(type(value) is dict and set(value) ==
            {"schema", "cpu", "calls", "timed_samples", "seed", "multiplier", "values"}
            and value["schema"] == "hepta.hia.scalar-untimed-preflight.v1",
            "original scalar helper fields differ")
    fixed = {"cpu": cpu, "calls": 257, "timed_samples": 0,
             "seed": adapter.SEED, "multiplier": 0x9E3779B97F4A7C15}
    require(all(type(value.get(k)) is int and value[k] == v for k, v in fixed.items()),
            "scalar original inputs or timing scope differ")
    require(type(value["values"]) is list and len(value["values"]) == 257,
            "all 257 original scalar values required")
    expected = adapter.SEED
    for index, observed in enumerate(value["values"]):
        expected = (expected * fixed["multiplier"] + index) & adapter.MASK
        require(type(observed) is int and observed == expected,
                "independent original scalar recurrence differs")
    return value


def span_projection(raw, case, cpu):
    """Project the original --validate-only output without timing substitution."""
    require(type(raw) is bytes and raw.endswith(b"\n") and len(raw.splitlines()) == 2,
            "complete original layout plus untimed validation required")
    layout, validation = [adapter.strict_json(line) for line in raw.splitlines()]
    require(type(layout) is dict and layout.get("record") == "layout"
            and layout.get("schema") == "hia.kernel-layout.phase0.v1"
            and layout.get("arena_allocated_before_dlopen") is True
            and layout.get("validation_only") is True, "actual untimed layout required")
    for key in ("mode", "length", "gap", "address_order"):
        require(layout.get(key) == case[key], "actual preflight layout differs: " + key)
    require(type(layout.get("cpu")) is int and layout["cpu"] == cpu
            and type(layout.get("arena_bytes")) is int and layout["arena_bytes"] == 262144
            and type(layout.get("page_bytes")) is int and layout["page_bytes"] == 4096
            and layout.get("relative_offsets") == [1, 16], "actual preflight CPU/arena differs")
    arena = adapter._number(layout.get("arena_base"), 1, adapter.MASK, "arena base")
    lower = adapter._number(layout.get("lower_base"), 1, adapter.MASK, "lower base")
    upper = adapter._number(layout.get("upper_base"), 1, adapter.MASK, "upper base")
    require(arena % 4096 == 0 and lower == arena + 4096 and upper == lower + case["gap"]
            and upper + 65536 + 32 <= arena + 262144, "actual preflight pointer bounds differ")
    src, dst = (upper, lower) if case["address_order"] == "src-high" else (lower, upper)
    expected_pointers = {"source_base": src, "destination_base": dst,
        "destination_minus_source": dst - src, "source_mod64": src % 64,
        "destination_mod64": dst % 64, "source_mod4096": src % 4096,
        "destination_mod4096": dst % 4096}
    require(all(type(layout.get(k)) is int and layout[k] == v
                for k, v in expected_pointers.items()), "actual preflight pointer phase/order differs")
    expected = {"record": "validation", "ok": True, "timed_samples": 0,
                "length": case["length"], "offsets_checked": 16,
                "checksum": adapter.expected_checksum(case["mode"], case["length"], case["calls_per_batch"])}
    require(type(validation) is dict and set(validation) == set(expected)
            and validation == expected and validation["ok"] is True
            and all(type(validation[k]) is int for k in ("timed_samples", "length", "offsets_checked", "checksum")),
            "actual complete untimed checks or independent checksum differ")
    return {"layout": layout, "validation": validation}


class _ValidationCampaign(adapter._Campaign):
    def __init__(self, *args):
        super().__init__(*args)
        self.report["schema"] = SCHEMA
        self.report["validation_cases"] = validation_inventory()
        self.report["validation_denominator"] = 77
        self.report["validation_complete"] = False
        self.report["timing_campaign_executed"] = False
        self.report["primary_comparison_domain"] = None
        self.report["source_identity"] = deepcopy(FROZEN_INPUTS)
        self.report["validation_scope"] = {
            "public_untimed_subset_only": True, "all_2489_measurement_rows_retained": True,
            "span_lengths": list(VALIDATION_LENGTHS), "scalar_calls_per_preflight": 257,
            "sse2_native_routes_only": True, "no_isa_performance_comparison": True,
            "no_model_or_private_task": True, "native_internal_objects_not_externally_retained": True,
        }

    def perform(self):
        tools = self.discover_toolchain()
        sources = ROOT / "benchmarks/hia_verified_kernels"
        layout_driver = self.output / "driver-layout-validate"
        scalar_driver = self.output / "driver-scalar-validate"
        probe = self.output / "runtime-probe"
        for source, target, flags in (
                (sources / "driver_layout.c", layout_driver, ["-O3", "-std=c11"]),
                (sources / "scalar_package_validate.c", scalar_driver, ["-O2", "-march=x86-64", "-std=c11"]),
                (sources / "runtime_package_identity.c", probe, ["-O2", "-march=x86-64", "-std=c11"])):
            self.success([tools["cc"], *flags, str(source), "-ldl", "-o", str(target)],
                         "limited-validation-preparation:" + target.name)
            self.capture(target)
        early = self.runtime(probe, [], "before-limited-validation-builds")
        plan = {"schema": SCHEMA + ".plan", "request_sha256": sha256(self.raw).hexdigest(),
                "validation_cases": validation_inventory(), "timed_samples": 0,
                "native_builds": [list(x) for x in NATIVE_BUILDS],
                "original_package": self.package.binding,
                "before_build_runtime_command": early["command_index"]}
        raw = profile.wire(plan)
        authored = _create(self.output / "VALIDATION-PLAN.json", raw)
        self.capture(self.output / "VALIDATION-PLAN.json", expected=profile.pin(raw),
                     maximum=262144, authored=authored)
        builder = self.capture(self.package.member_path("hia-build-object"),
            expected={k: self.package.members["hia-build-object"][k] for k in ("bytes", "sha256")},
            retain=True)
        packed = adapter.unpack_builder(builder)
        self.report["packed_builder"] = packed
        libraries = {}
        for arm, tool, name in (("c", "cc", "reference.c"), ("cpp", "cxx", "reference_package.cpp"),
                                ("rust", "rustc", "reference.rs")):
            case = next(c for c in profile.inventory() if c["arm"] == arm)
            output = self.output / ("reference-" + arm + ".so")
            result = self.success(profile.command_for(case, source=sources / name, output=output,
                                                       compiler=tools[tool]),
                                  "limited-validation-reference-compilation:" + arm)
            self.capture(output)
            libraries[("reference", arm)] = output
            self.report["builds"][arm] = {"command_index": result.document["index"],
                "file": str(output), "pin": {"bytes": self.physical.files[str(output)].bytes,
                                             "sha256": self.physical.files[str(output)].sha256},
                "independent_machine_proof": None}
        for mode, arm in NATIVE_BUILDS:
            case = next(c for c in profile.inventory() if (c["mode"], c["arm"]) == (mode, arm))
            source = ROOT / "examples/hia_verified_kernels" / (adapter.BUILD_SYMBOLS[mode] + ".hepta")
            output = self.output / (mode + "-" + arm + ".so")
            result = self.execute(profile.command_for(case, source=source, output=output, package=self.package),
                                  "limited-native-compilation-and-validation:" + mode + ":" + arm)
            key = mode + ":" + arm
            self.report["builds"][key] = {"command_index": result.document["index"],
                                         "status": result.document["status"]}
            require(result.completed, "original limited native build failed: " + key)
            require(result.stderr == b"", "original native build emitted diagnostics")
            artifact = self.capture(output, retain=True)
            core = self.capture(source, expected=FROZEN_INPUTS[str(source.relative_to(ROOT))], retain=True)
            document = adapter.inspect_native_report(result.stdout, case, artifact, core, packed)
            require(document.get("output") == str(output), "original native output path differs")
            libraries[(mode, arm)] = output
            self.report["builds"][key].update(file=str(output), pin=profile.pin(artifact), report=document,
                externally_retained_internal_object_and_query_inventory_complete=False)
            self.save()
        all_libraries = sorted({str(path) for path in libraries.values()})
        for binary in [layout_driver, scalar_driver, probe, *map(Path, all_libraries)]:
            self.success([tools["objdump"], "-d", str(binary)], "limited-disassembly:" + binary.name)
        before = self.runtime(probe, all_libraries, "before-untimed-validation")
        require(before["document"]["cpuid"] == early["document"]["cpuid"],
                "CPU/OS ISA changed before original validation")
        self.check()
        self.package.check_files(deadline_ns=_deadline())
        for row in self.report["validation_cases"]:
            scalar = row["mode"] == "scalar"
            key = ("reference", row["arm"]) if row["arm"] in ("c", "cpp", "rust") else (row["mode"], row["arm"])
            require(key in libraries, "fixed original validation build missing")
            library = libraries[key]
            symbol = ("reference_" + ("madd" if scalar else row["mode"])
                      if key[0] == "reference" else adapter.NATIVE_SYMBOLS[row["mode"]])
            argv = [str(scalar_driver), str(library), symbol] if scalar else [
                str(layout_driver), row["mode"], str(library), symbol, "21", str(row["calls_per_batch"]),
                str(row["length"]), str(row["gap"]), row["address_order"], "--validate-only"]
            row["status"] = "UNKNOWN"
            row["attempt"] = {"command_index": len(self.report["commands"]),
                              "original_validation_key": deepcopy(row["key"])}
            self.save()
            result = self.execute(argv, "limited-untimed-validation:" + str(row["key"]))
            row["attempt"]["command_index"] = result.document["index"]
            if not result.completed:
                row["status"] = "FAILED"
                self.save()
                raise adapter.CampaignError("original untimed validation failed")
            require(result.stderr == b"", "original validation emitted unexpected diagnostics")
            observation = (scalar_projection(result.stdout, self.request["cpu"]) if scalar else
                           span_projection(result.stdout, row, self.request["cpu"]))
            row.update(status="COMPLETED_OBSERVATION", observation=observation,
                       library=str(library), symbol=symbol)
            self.save()
        after = self.runtime(probe, all_libraries, "after-untimed-validation")
        require(after["document"] == before["document"]
                and after["loaded_file_inventory"] == before["loaded_file_inventory"],
                "actual original runtime/IFUNC/CPU/file identities changed")
        self.check()
        self.package.check_files(deadline_ns=_deadline())
        self.report["validation_runtime_binding"] = {
            "before": before["command_index"], "after": after["command_index"],
            "complete": True, "no_timing_or_main_comparison_authority": True}
        self.report["validation_complete"] = True
        self.report["execution_complete"] = False
        self.report["status"] = "UNSETTLED"


def run_validation(request_path, expected_request_sha256):
    """One new original request; existing output means stop, never resume/retry."""
    _hex(expected_request_sha256, "original request")
    request_path = _path(request_path, "original request")
    started = time.monotonic_ns()
    physical = profile._Physical()
    package = None
    state = None
    created_output = False
    output = None
    old_affinity = None
    try:
        original_fd_count = len(os.listdir("/proc/self/fd"))
        required_fds = descriptor_requirement(original_fd_count)
        original_limits = resource.getrlimit(resource.RLIMIT_NOFILE)
        require(original_limits[0] == resource.RLIM_INFINITY or original_limits[0] >= required_fds,
                "bounded original byte-custody domain exceeds the existing descriptor allowance; no limit is raised")
        raw = physical.capture(request_path, 262144, _deadline(), retain=True)
        require(sha256(raw).hexdigest() == expected_request_sha256, "original complete request pin differs")
        request = frozen_request(raw)
        implementation = Path(__file__).resolve()
        require(sha256(implementation.read_bytes()).hexdigest() == request["validator_sha256"],
                "source-bound adapter differs from original request")
        physical.capture(implementation, 1048576, _deadline(),
                         expected={"bytes": implementation.stat().st_size, "sha256": request["validator_sha256"]})
        require(Path(adapter.__file__).resolve() == ROOT / "tools/benchmark_hia_kernel_package.py",
                "loaded adapter is not the original frozen module")
        for relative, expected in FROZEN_INPUTS.items():
            physical.capture(_source(relative), expected["bytes"], _deadline(), expected=expected)
        owner_path = _source("tools/hia_selfhost_process_owner.py")
        require(physical.files[str(owner_path)].sha256 == OWNER_SHA256, "frozen original owner source differs")
        boot = Path("/proc/sys/kernel/random/boot_id").read_bytes()
        require(re.fullmatch(rb"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\n?", boot) is not None,
                "complete original boot identity required")
        old_affinity = os.sched_getaffinity(0)
        require(request["cpu"] in old_affinity, "selected CPU outside original allowed affinity")
        output = _path(request["output_dir"], "new output")
        output.mkdir(mode=0o700, parents=False, exist_ok=False)
        created_output = True
        require(stat.S_IMODE(output.stat().st_mode) == 0o700 and output.stat().st_uid == os.getuid(),
                "new private original output directory required")
        authored_request = _create(output / "REQUEST.json", raw)
        package = profile.read_package(request["package_path"], request["depot_path"], deadline_ns=_deadline())
        require(len(package._physical.files) == profile.PACKAGE_MEMBERS + 1
                and len(package._physical.directories) <= MAX_DIRECTORIES_PER_READER,
                "exact package/member descriptor domain differs")
        # Do not load the process owner or ctypes before complete package admission.
        spec = importlib.util.spec_from_file_location("hia_kernel_package_validation_owner", owner_path)
        owner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(owner)
        require(owner.__file__ == str(owner_path)
                and sha256(owner_path.read_bytes()).hexdigest() == OWNER_SHA256, "loaded owner source changed")
        os.sched_setaffinity(0, {request["cpu"]})
        state = _ValidationCampaign(request, raw, output, package, physical, owner, boot, sorted(old_affinity))
        state.report["descriptor_custody"] = {
            "original_limits": list(original_limits), "limits_changed": False,
            "original_open_count": original_fd_count, "required_available_soft_limit": required_fds,
            "actual_package_files": len(package._physical.files),
            "actual_package_directories": len(package._physical.directories),
            "maximum_nonpackage_files": MAX_NONPACKAGE_FILES,
            "maximum_directories_per_reader": MAX_DIRECTORIES_PER_READER,
            "reserved_descriptors": DESCRIPTOR_RESERVE,
            "maximum_observed_open": len(os.listdir("/proc/self/fd")),
            "historical_receipts": "closed after original terminal; complete original tuple and bytes rechecked on reopening",
        }
        state.capture(output / "REQUEST.json", expected=profile.pin(raw), maximum=262144, authored=authored_request)
        interpreter = state.resolve_tool(sys.executable)
        actual_interpreter = Path("/proc/self/exe").resolve(strict=True)
        require(interpreter == actual_interpreter and
                profile._signature(os.stat(interpreter)) == profile._signature(os.stat("/proc/self/exe")),
                "original running Python interpreter and owner launcher differ")
        machine = state.capture(Path("/etc/machine-id"), maximum=4096, retain=True)
        require(re.fullmatch(rb"[0-9a-f]{32}\n?", machine) is not None, "complete original machine identity required")
        state.report["host"] = {"node": os.uname().nodename, "machine": os.uname().machine,
            "machine_id_sha256": sha256(machine).hexdigest(),
            "boot_sha256": sha256(boot).hexdigest(), "initial_affinity": sorted(old_affinity),
            "actual_affinity": sorted(os.sched_getaffinity(0)), "python": str(interpreter),
            "operator_window": request["operator_window"], "exclusive_cpu_ownership_proved": False}
        require(state.report["host"]["machine"] == "x86_64", "original profile requires x86_64")
        state.report["source_preparation_interval"] = {"start_ns": started, "end_ns": time.monotonic_ns(),
            "scope": "actual original request/source/package/setup work before campaign dispatch",
            "no_renewed_business_allowance": True}
        state.save()
        try:
            state.perform()
        except BaseException as error:
            return state.finalize(error)
        return state.finalize()
    except BaseException as error:
        if state is None and created_output:
            failure = {"schema": SCHEMA + ".preparation-failure", "status": "UNSETTLED",
                "request_sha256": expected_request_sha256,
                "actual_preparation_interval": {"start_ns": started, "end_ns": time.monotonic_ns()},
                "error": {"type": type(error).__name__, "message": str(error)[:4096]},
                "source_pins_observed": {key: {"bytes": value.bytes, "sha256": value.sha256,
                                              "physical": list(value.physical)}
                                         for key, value in physical.files.items()},
                "native_execution_started": False, "provider_calls": 0,
                "package_or_process_capability_granted": False, "complete_economic_cost": None,
                "caller_terminal_and_final_serialization_complete": False}
            _create(output / "PREPARATION-FAILURE.json", profile.wire(failure))
        raise
    finally:
        if old_affinity is not None:
            os.sched_setaffinity(0, old_affinity)
        if package is not None:
            package.close()
        physical.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-original-validation", action="store_true")
    parser.add_argument("--request", type=Path)
    parser.add_argument("--request-sha256")
    args = parser.parse_args(argv)
    if not args.run_original_validation:
        require(args.request is None and args.request_sha256 is None, "plan-only needs no request")
        print(json.dumps({"schema": SCHEMA + ".plan-only", "status": "UNSETTLED",
            "package_sha256": profile.PACKAGE_SHA256, "validation_cases": validation_inventory(),
            "validation_denominator": 77, "measurement_denominator": 2489, "timed_samples": 0,
            "actual_package_capability": False, "native_or_provider_execution": False},
            sort_keys=True, indent=2))
        return 0
    require(args.request is not None and args.request_sha256 is not None, "original pinned request required")
    result = run_validation(args.request, args.request_sha256)
    print(json.dumps({"status": result["status"], "validation_complete": result["validation_complete"],
                      "qualified": False, "complete_economic_cost": None}, sort_keys=True))
    return 0 if result["validation_complete"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
