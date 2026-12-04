"""One original, fixed 624-row SSE2 comparison; default is plan-only.

No provider or private maintenance task is used. The 2,489 historical rows
remain intact. Only an actual PackageReadback and original process owner can
dispatch. No retry, callback execution authority, or restored JSON capability
is accepted. Complete economics and whole-study qualification remain unset.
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
import statistics
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))
import benchmark_hia_kernel_package as original
import hia_kernel_package_profile as package
import hia_kernel_sse2_profile as profile

require = original.require
FINAL_READBACK_RESERVE_SECONDS = 60


def command_allowance(deadline_ns, now_ns, requested):
    """No command receives more than its original cap or remaining episode."""
    original._number(requested, 1, 120, "original command cap")
    original._number(now_ns, 0, 1 << 63, "actual dispatch observation")
    original._number(deadline_ns, 0, 1 << 63, "fixed original episode deadline")
    remaining = (deadline_ns - now_ns) // 1_000_000_000 - 3 - FINAL_READBACK_RESERVE_SECONDS
    require(remaining >= 1, "original episode dispatch boundary reached; no replacement")
    return min(requested, remaining)


def known_costs(report, operations):
    """Pure accounting of recorded actual endpoints, never terminal authority."""
    total = original.interval_union(operations)
    total["components"] = deepcopy(operations)
    total["nested_owner_and_proof_wall_not_added_again"] = True
    categories = {}
    for item in report["commands"]:
        interval = item["actual_outer_interval"]
        if interval["end_ns"] is None:
            continue
        role = item["intent"]["role"]
        category = ("measurement_with_untimed_checks_and_process_observation" if role.startswith("sse2-measurement:")
                    else "native_compilation_including_internal_proof" if role.startswith("sse2-native-build:")
                    else "ordinary_reference_compilation" if role.startswith("sse2-reference-build:")
                    else "preparation_and_readonly_tool_observation")
        categories.setdefault(category, []).append(deepcopy(interval))
    journal = report.get("projection_write_operations_before_finalization", [])
    if journal:
        categories["projection_serialization_and_io"] = deepcopy(journal)
    return {"union": total, "categories": {k: original.interval_union(v) for k, v in categories.items()},
            "category_values_are_not_added_to_enclosing_union": True,
            "category_intervals_can_overlap": True,
            "unknown_commands_retained": [x["index"] for x in report["commands"] if x["status"] == "UNKNOWN"],
            "complete_economic_cost": None, "model_cost_outside_no_provider_episode": None,
            "deployment_cost_before_episode": None, "independent_proof_only_cost": None}


class _Comparison(original._Campaign):
    def __init__(self, *args, episode_start_ns):
        super().__init__(*args)
        self.report.update(profile.initial_report())
        self.report["source_identity"] = deepcopy(profile.SOURCE_PINS)
        self.report["profile_source_sha256"] = self.request["profile_sha256"]
        self.report["runner_source_sha256"] = self.request["runner_sha256"]
        self.episode_start_ns = episode_start_ns
        self.episode_deadline_ns = episode_start_ns + profile.EPISODE_SECONDS * 1_000_000_000
        self.report["episode_boundary"] = {"start_ns": episode_start_ns,
            "deadline_ns": self.episode_deadline_ns, "seconds": profile.EPISODE_SECONDS,
            "is_terminal_endpoint": False, "per_command_max_seconds": 120,
            "cleanup_seconds": 3, "native_proof_milliseconds": 10000,
            "readback_reserve_seconds": FINAL_READBACK_RESERVE_SECONDS}
        self.report["source_preparation_interval"] = {"start_ns": episode_start_ns, "end_ns": time.monotonic_ns(),
            "scope": "actual preparation prefix before remaining host/source checks", "no_renewed_business_allowance": True}
        self._saved_lists = {}
        self._active_case_index = None
        self._dirty_case_indices = set()
        self._journal_operations = []

    def save(self, *, full=False):
        # Append changes to all original lists individually. Never rewrite a
        # prior projection. The frozen parent mutates only its last command;
        # receipt/runtime inventories append. This subclass marks current or
        # batch-changed cases explicitly. A final full scan still reconciles
        # every historical value before writing the final result.
        started = time.monotonic_ns()
        sequence, complete = self._journal_sequence, False
        lists = ("cases", "commands", "receipt_archive", "runtime_observations")
        try:
            require(type(full) is bool, "explicit full projection flag required")
            case_count = len(self.report["cases"])
            active = self._active_case_index
            require(active is None or type(active) is int and 0 <= active < case_count,
                    "current original case index differs")
            require(type(self._dirty_case_indices) is set and all(type(i) is int and 0 <= i < case_count
                    for i in self._dirty_case_indices), "changed original case indices differ")
            changes, updates = {}, {}
            for key in lists:
                saved = self._saved_lists.get(key, {})
                require(len(self.report[key]) >= len(saved), "original journal list shrank")
                indices = set(range(len(saved), len(self.report[key])))
                if full:
                    indices.update(range(len(self.report[key])))
                elif key == "cases":
                    indices.update(self._dirty_case_indices)
                    if active is not None:
                        indices.add(active)
                elif key == "commands" and self.report[key]:
                    indices.add(len(self.report[key]) - 1)
                rows, updates[key] = [], {}
                for index in sorted(indices):
                    value = self.report[key][index]
                    digest = sha256(original.canonical(value)).hexdigest()
                    if saved.get(index) != digest:
                        rows.append({"index": index, "value": deepcopy(value)})
                        updates[key][index] = digest
                changes[key] = rows
            fields, field_updates = {}, {}
            for key, value in self.report.items():
                if key in lists:
                    continue
                digest = sha256(original.canonical(value)).hexdigest()
                if self._saved_fields.get(key) != digest:
                    fields[key] = deepcopy(value)
                    field_updates[key] = digest
            value = {"schema": profile.SCHEMA + ".journal", "sequence": sequence,
                     "request_sha256": sha256(self.raw).hexdigest(), "fields": fields, "list_changes": changes}
            original._create(self.output / f"projection-{sequence:05d}.json", package.wire(value))
            # A failed append cannot advance the in-memory committed prefix.
            for key, changed in updates.items():
                self._saved_lists.setdefault(key, {}).update(changed)
            self._saved_fields.update(field_updates)
            self._dirty_case_indices.clear()
            self._journal_sequence += 1
            complete = True
        finally:
            self._journal_operations.append({"operation": "projection_serialization_and_io",
                "sequence": sequence, "start_ns": started, "end_ns": time.monotonic_ns(),
                "complete": complete, "full_reconciliation": full})

    def execute(self, command, role, *, seconds=120):
        allowance = command_allowance(self.episode_deadline_ns, time.monotonic_ns(), seconds)
        return super().execute(command, role, seconds=allowance)

    def _c_product(self, compiler, source, target, flags):
        suffix = ".ii" if "-std=c++17" in flags else ".i"
        preprocessed = target.with_name(target.name + suffix)
        preprocessing = self.success([compiler, *flags, "-E", str(source), "-o", str(preprocessed)],
                                     "preparation:complete-preprocessed-" + target.name)
        self.capture(preprocessed, maximum=original.MAX_OUTPUT_BYTES)
        command = [compiler, *flags, str(preprocessed)]
        if suffix == ".i":
            command += ["-ldl"]
        command += ["-o", str(target)]
        role = "sse2-reference-build:" if suffix == ".ii" else "preparation:"
        result = self.success(command, role + target.name)
        self.capture(target)
        return {"preprocessing_command": preprocessing.document["index"],
                "command_index": result.document["index"], "file": str(target),
                "complete_preprocessed_source": {"path": str(preprocessed),
                    "bytes": self.physical.files[str(preprocessed)].bytes,
                    "sha256": self.physical.files[str(preprocessed)].sha256},
                "pin": {"bytes": self.physical.files[str(target)].bytes,
                        "sha256": self.physical.files[str(target)].sha256}}

    def _join_process(self, observation, library, bindings):
        document, maps = observation["document"], observation["maps"]
        files = {}
        for row in maps:
            path = Path(row["path"])
            self.capture(path)
            original_file = self.physical.files[str(path)]
            require((os.major(original_file.physical[0]), os.minor(original_file.physical[0]), original_file.physical[1])
                    == (row["major"], row["minor"], row["inode"]), "same-process mapping and complete file differ")
            files[str(path)] = {"bytes": original_file.bytes, "sha256": original_file.sha256,
                                "physical": list(original_file.physical)}
        target = document["target"]
        require(str(library) in files, "measured library was not actually mapped")
        target_file = profile.mapped_file_offset(maps, str(library), target["base"],
            target["base"] + target["offset"], bindings["executable_segments"])
        api = document["ifunc_api"]
        libc = self.resolve_tool(api["path"])
        require(str(libc) in files and files[str(libc)]["sha256"] == self.request["expected_host"]["libc_sha256"],
                "actual libc differs from preregistered complete bytes")
        raw = self.capture(libc, retain=True)
        libc_binding = profile.elf_bindings(raw, "__libc_ifunc_impl_list")
        require(api["offset"] == libc_binding["target"]["address"], "actual query API is not the original libc export")
        mapped = {"ifunc_api": profile.mapped_file_offset(maps, str(libc), api["base"],
                  api["base"] + api["offset"], libc_binding["executable_segments"])}
        for function in document["memory_functions"]:
            mapped[function["symbol"]] = profile.mapped_file_offset(maps, str(libc), function["base"],
                function["address"], libc_binding["executable_segments"])
            for implementation in function["implementations"]:
                profile.mapped_file_offset(maps, str(libc), function["base"],
                    function["base"] + implementation["offset"], libc_binding["executable_segments"])
        return {"loaded_file_inventory": files, "target_file_offset": target_file,
                "libc_function_file_offsets": mapped,
                "scope": "actual owned process and original ELF/runtime byte association; no hardware proof"}

    def perform(self):
        tools = self.discover_toolchain()
        sources = ROOT / "benchmarks/hia_verified_kernels"
        driver, layout_driver, probe = (self.output / x for x in ("driver-sse2", "driver-layout-sse2", "runtime-probe"))
        preparation = {}
        for source, target in (("driver_sse2.c", driver), ("driver_layout_sse2.c", layout_driver),
                               ("runtime_package_identity.c", probe)):
            preparation[source] = self._c_product(tools["cc"], sources / source, target,
                                                 ["-O3", "-march=x86-64", "-std=c11"])
        self.report["preparation_products"] = preparation
        early = self.runtime(probe, [], "sse2-before-builds")
        self.report["native_host_available_isa"] = early["highest_hia_route"]
        # The measured domain is fixed before this CPU observation and never
        # selected by host-native performance or by a successful subset.
        plan = {"schema": profile.SCHEMA + ".plan", "request_sha256": sha256(self.raw).hexdigest(),
                "new_cases": profile.inventory(), "old_denominator_retained": 2489,
                "package": self.package.binding, "primary": self.report["primary_comparison_domain"]}
        raw = package.wire(plan)
        authored = original._create(self.output / "COMPARISON-PLAN.json", raw)
        self.capture(self.output / "COMPARISON-PLAN.json", expected=package.pin(raw), maximum=1048576, authored=authored)
        builder = self.capture(self.package.member_path("hia-build-object"),
            expected={k: self.package.members["hia-build-object"][k] for k in ("bytes", "sha256")}, retain=True)
        packed = original.unpack_builder(builder)
        self.report["packed_builder"] = packed
        libraries = {}
        cpp = self.output / "reference-cpp-sse2.so"
        self.report["builds"]["cpp-sse2"] = self._c_product(tools["cxx"], sources / "reference_package.cpp", cpp,
                                                          list(profile.CPP_FLAGS))
        libraries[("reference", "cpp-sse2")] = cpp
        rust = self.output / "reference-rust-sse2.so"
        result = self.success(profile.reference_command("rust-sse2", tools["rustc"], sources / "reference.rs", rust),
                              "sse2-reference-build:rust-sse2")
        self.capture(rust)
        self.report["builds"]["rust-sse2"] = {"command_index": result.document["index"], "file": str(rust),
            "pin": {"bytes": self.physical.files[str(rust)].bytes, "sha256": self.physical.files[str(rust)].sha256},
            "independent_machine_proof": None}
        libraries[("reference", "rust-sse2")] = rust
        for mode in ("scalar", "sum", "zero", "copy"):
            row = next(x for x in profile.inventory() if x["arm"] == "hia-sse2" and x["mode"] == mode)
            original_case = profile.original_hia_case(row)
            source = ROOT / "examples/hia_verified_kernels" / (original.BUILD_SYMBOLS[mode] + ".hepta")
            target = self.output / ("hia-" + mode + "-sse2.so")
            result = self.execute(package.command_for(original_case, source=source, output=target, package=self.package),
                                  "sse2-native-build:" + mode)
            self.report["builds"]["hia:" + mode] = {"command_index": result.document["index"], "status": result.document["status"]}
            if not result.completed:
                for case_index, case in enumerate(self.report["cases"][2489:], 2489):
                    if case["arm"] == "hia-sse2" and case["mode"] == mode:
                        self._dirty_case_indices.add(case_index)
                        case.update(status="BUILD_FAILED", attempt={"command_index": result.document["index"]})
                self.save()
                raise original.CampaignError("original same-ISA native build failed")
            require(result.stderr == b"", "original native build emitted unexpected diagnostics")
            artifact = self.capture(target, retain=True)
            core = self.capture(source, expected=profile.SOURCE_PINS[str(source.relative_to(ROOT))], retain=True)
            document = original.inspect_native_report(result.stdout, original_case, artifact, core, packed)
            require(document.get("output") == str(target), "actual native output differs")
            self.report["builds"]["hia:" + mode].update(file=str(target), pin=package.pin(artifact), report=document,
                externally_retained_internal_object_and_query_inventory_complete=False)
            libraries[(mode, "hia-sse2")] = target
            self.save()
        all_libraries = sorted(str(x) for x in libraries.values())
        for target in [driver, layout_driver, probe, *map(Path, all_libraries)]:
            self.success([tools["objdump"], "-d", str(target)], "preparation:complete-disassembly:" + target.name)
        before = self.runtime(probe, all_libraries, "sse2-before-timing")
        require(before["document"]["cpuid"] == early["document"]["cpuid"], "CPU/OS changed before timing")
        self.check()
        self.package.check_files(deadline_ns=original._deadline())
        self.report["primary_runtime_before_command"] = before["command_index"]
        self.save()
        binding_cache = {}
        for index, row in enumerate(self.report["cases"][2489:], 2489):
            self._active_case_index = index
            key = (row["mode"], "hia-sse2") if row["arm"] == "hia-sse2" else ("reference", row["arm"])
            library = libraries[key]
            symbol = (original.NATIVE_SYMBOLS[row["mode"]] if row["arm"] == "hia-sse2"
                      else "reference_" + ("madd" if row["mode"] == "scalar" else row["mode"]))
            cache_key = (str(library), symbol)
            if cache_key not in binding_cache:
                binding_cache[cache_key] = profile.elf_bindings(self.capture(library, retain=True), symbol)
            driver_path = layout_driver if row["phase"] == "controlled-layout" else driver
            argv = [str(driver_path), row["mode"], str(library), symbol, "21",
                    str(row["calls_per_batch"]), str(row["length"])]
            if row["phase"] == "controlled-layout":
                argv += [str(row["gap"]), row["address_order"]]
            row.update(status="UNKNOWN", attempt={"command_index": len(self.report["commands"]),
                                                   "original_case_key": deepcopy(row["key"])})
            self.save()
            command = self.execute(argv, "sse2-measurement:" + str(index))
            if not command.completed:
                row["status"] = "FAILED"
                self.save()
                raise original.CampaignError("original same-ISA measurement failed")
            require(command.stderr == b"", "measurement emitted unexpected diagnostics")
            data = profile.split_measurement(command.stdout, row, self.request["cpu"], library, symbol,
                                             binding_cache[cache_key])
            joins = [self._join_process(x, library, binding_cache[cache_key]) for x in data["observations"]]
            require(joins[0] == joins[1], "loaded original files changed during measurement")
            samples = data["samples"]
            row.update(status="COMPLETED_OBSERVATION", library=str(library), symbol=symbol, samples=samples,
                layout_observation=data["layout"], same_process_observations=data["observations"],
                complete_file_join=joins[0], median_ns_per_call=statistics.median(x["ns_per_call"] for x in samples),
                max_ns_per_call=max(x["ns_per_call"] for x in samples),
                costs={"original_command_index": command.document["index"],
                       "untimed_checks_and_observation_in_outer_cost_not_kernel_sample": True})
            self.save()
        self._active_case_index = None
        after = self.runtime(probe, all_libraries, "sse2-after-timing")
        require(after["document"] == before["document"] and after["loaded_file_inventory"] == before["loaded_file_inventory"],
                "actual CPU/libc/IFUNC/runtime file identity changed across original episode")
        self.check()
        self.package.check_files(deadline_ns=original._deadline())
        require(time.monotonic_ns() <= self.episode_deadline_ns, "complete observation exceeded original episode")
        self.report.update(primary_runtime_after_command=after["command_index"],
            execution_complete=True, same_process_binding_complete=True, status="UNSETTLED")

    def finalize(self, error=None):
        end = time.monotonic_ns()
        self.report["profile_observed_interval"] = {"start_ns": self.started_ns, "end_ns": end,
            "scope": "active caller through actual pre-final-accounting observation",
            "terminal_and_final_serialization_complete": False}
        if error is not None:
            self.report["status"] = "UNKNOWN" if isinstance(error, original.UnknownCommand) else "UNSETTLED"
            self.report["error"] = {"type": type(error).__name__, "message": str(error)[:4096]}
        self.report["projection_write_operations_before_finalization"] = deepcopy(self._journal_operations)
        self.report["final_projection_and_result_serialization_not_included_in_projection_subcost"] = True
        operations = [deepcopy(c["actual_outer_interval"]) for c in self.report["commands"]
                      if c["actual_outer_interval"]["end_ns"] is not None]
        operations += deepcopy(self.physical.operations) + deepcopy(self.package.costs["read_only_operations"])
        for archived in self.archived_commands:
            operations += deepcopy(archived.costs["read_only_operations"])
        operations.append(deepcopy(self.report["profile_observed_interval"]))
        operations.append(deepcopy(self.report["source_preparation_interval"]))
        accounting = known_costs(self.report, operations)
        self.report["known_cost_coverage"] = accounting["union"]
        self.report["cost_accounting"] = accounting
        self.report["cost_obligations"] = ["original outer caller terminal and final serialization",
            "deployment and preparation before this captured episode", "proof-only time inside enclosing native builds",
            "any model work outside this no-provider episode"]
        held = original.held_receipt_descriptors(self.physical, self.output)
        self.report["descriptor_custody"].update(archived_command_count=len(self.archived_commands),
            archived_receipt_files=len(self.archived_commands) * len(original.command_archive.NAMES),
            held_historical_receipt_fds=held["exact_open_count"], held_receipt_descriptor_observation=held)
        self.report.update(provider_calls=0, private_tasks_read=0, denominator=profile.DENOMINATOR,
            all_failed_unknown_unsupported_rows_retained=len(self.report["cases"]) == profile.DENOMINATOR,
            old_package_rows_unchanged=self.report["cases"][:2489] == package.initial_report()["cases"],
            complete=False, qualified=False, complete_economic_cost=None)
        require(self.report["all_failed_unknown_unsupported_rows_retained"] and self.report["old_package_rows_unchanged"],
                "fixed original denominator changed")
        self.save(full=True)
        original._create(self.output / "RESULT.json", package.wire(self.report))
        return deepcopy(self.report)


def run_original(request_path, expected_request_sha256):
    original._hex(expected_request_sha256, "original request")
    request_path = original._path(request_path, "original request")
    start = time.monotonic_ns()
    physical, package_cap, state, previous_affinity, output = package._Physical(), None, None, None, None
    created = False
    finalization_started = False
    try:
        original_fds = len(os.listdir("/proc/self/fd"))
        needed = original.descriptor_requirement(original_fds)
        limits = resource.getrlimit(resource.RLIMIT_NOFILE)
        require(limits[0] == resource.RLIM_INFINITY or limits[0] >= needed, "original FD allowance insufficient; never raised")
        raw = physical.capture(request_path, 262144, original._deadline(), retain=True)
        require(sha256(raw).hexdigest() == expected_request_sha256, "original request bytes differ")
        request = profile.frozen_request(raw)
        for module, relative, digest in ((sys.modules[__name__], "tools/benchmark_hia_kernel_sse2.py", request["runner_sha256"]),
                (profile, "tools/hia_kernel_sse2_profile.py", request["profile_sha256"]),
                (original, "tools/benchmark_hia_kernel_package.py", profile.ADAPTER_PIN["sha256"])):
            path = ROOT / relative
            require(Path(module.__file__).resolve() == path, "actual loaded module path differs")
            physical.capture(path, 1048576, original._deadline(), expected={"bytes": path.stat().st_size, "sha256": digest})
        for relative, pin in profile.SOURCE_PINS.items():
            path = ROOT / relative
            if str(path) not in physical.files:
                physical.capture(path, pin["bytes"], original._deadline(), expected=pin)
            else:
                require({"bytes": physical.files[str(path)].bytes, "sha256": physical.files[str(path)].sha256} == pin,
                        "source dependency pin conflicts")
        boot = Path("/proc/sys/kernel/random/boot_id").read_bytes()
        require(re.fullmatch(rb"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\n?", boot)
                and sha256(boot).hexdigest() == request["expected_host"]["boot_sha256"], "original boot differs")
        previous_affinity = os.sched_getaffinity(0)
        require(request["cpu"] in previous_affinity, "CPU outside original affinity")
        output = original._path(request["output_dir"], "new original output")
        output.mkdir(mode=0o700, parents=False, exist_ok=False)
        created = True
        require(stat.S_IMODE(output.stat().st_mode) == 0o700 and output.stat().st_uid == os.getuid(), "private original output required")
        authored = original._create(output / "REQUEST.json", raw)
        package_cap = package.read_package(request["package_path"], request["depot_path"], deadline_ns=original._deadline())
        owner_path = ROOT / "tools/hia_selfhost_process_owner.py"
        require(physical.files[str(owner_path)].sha256 == original.OWNER_SHA256, "original owner source differs")
        spec = importlib.util.spec_from_file_location("hia_sse2_original_owner", owner_path)
        owner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(owner)
        require(owner.__file__ == str(owner_path) and sha256(owner_path.read_bytes()).hexdigest() == original.OWNER_SHA256,
                "loaded original owner changed")
        os.sched_setaffinity(0, {request["cpu"]})
        state = _Comparison(request, raw, output, package_cap, physical, owner, boot, sorted(previous_affinity),
                            episode_start_ns=start)
        state.report["descriptor_custody"] = {"original_limits": list(limits), "limits_changed": False,
            "original_open_count": original_fds, "required_available_soft_limit": needed,
            "actual_package_files": len(package_cap._physical.files), "actual_package_directories": len(package_cap._physical.directories),
            "maximum_nonpackage_files": original.MAX_NONPACKAGE_FILES,
            "maximum_directories_per_reader": original.MAX_DIRECTORIES_PER_READER,
            "reserved_descriptors": original.DESCRIPTOR_RESERVE,
            "maximum_observed_open": len(os.listdir("/proc/self/fd"))}
        state.capture(output / "REQUEST.json", expected=package.pin(raw), maximum=262144, authored=authored)
        interpreter = state.resolve_tool(sys.executable)
        require(interpreter == Path("/proc/self/exe").resolve(strict=True)
                and package._signature(os.stat(interpreter)) == package._signature(os.stat("/proc/self/exe")), "actual interpreter differs")
        machine = state.capture(Path("/etc/machine-id"), maximum=4096, retain=True)
        require(re.fullmatch(rb"[0-9a-f]{32}\n?", machine), "complete original machine identity required")
        host = {"node": os.uname().nodename, "machine": os.uname().machine,
            "machine_id_sha256": sha256(machine).hexdigest(), "boot_sha256": sha256(boot).hexdigest(),
            "initial_affinity": sorted(previous_affinity), "actual_affinity": sorted(os.sched_getaffinity(0)),
            "python": str(interpreter), "operator_window": request["operator_window"], "exclusive_cpu_ownership_proved": False}
        require(host["machine"] == "x86_64" and all(host[k] == request["expected_host"][k]
                for k in ("node", "machine_id_sha256", "boot_sha256")), "preregistered host differs")
        state.report["host"] = host
        state.report["source_preparation_interval"] = {"start_ns": start, "end_ns": time.monotonic_ns(),
            "scope": "actual request/source/package/setup before dispatch", "no_renewed_business_allowance": True}
        state.save()
        try:
            state.perform()
        except BaseException as error:
            finalization_started = True
            return state.finalize(error)
        finalization_started = True
        return state.finalize()
    except BaseException as error:
        if state is not None and not finalization_started:
            finalization_started = True
            return state.finalize(error)
        if state is None and created:
            failure = profile.initial_report()
            failure.update(schema=profile.SCHEMA + ".preparation-failure", request_sha256=expected_request_sha256,
                actual_preparation_interval={"start_ns": start, "end_ns": time.monotonic_ns()},
                error={"type": type(error).__name__, "message": str(error)[:4096]},
                source_pins_observed={k: {"bytes": v.bytes, "sha256": v.sha256, "physical": list(v.physical)}
                                      for k, v in physical.files.items()},
                native_execution_started=False, provider_calls=0, package_or_process_capability_granted=False,
                caller_terminal_and_final_serialization_complete=False)
            original._create(output / "PREPARATION-FAILURE.json", package.wire(failure))
        raise
    finally:
        if previous_affinity is not None:
            os.sched_setaffinity(0, previous_affinity)
        if package_cap is not None:
            package_cap.close()
        physical.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-original", action="store_true")
    parser.add_argument("--request", type=Path)
    parser.add_argument("--request-sha256")
    args = parser.parse_args(argv)
    if not args.run_original:
        require(args.request is None and args.request_sha256 is None, "plan-only has no execution request")
        print(json.dumps(profile.initial_report(), sort_keys=True))
        return 0
    require(args.request is not None and args.request_sha256 is not None, "exact original pinned request required")
    report = run_original(args.request, args.request_sha256)
    print(json.dumps({"status": report["status"], "execution_complete": report["execution_complete"],
        "denominator": profile.DENOMINATOR, "new_comparison_denominator": profile.NEW_DENOMINATOR,
        "qualified": False, "complete_economic_cost": None}, sort_keys=True))
    return 0 if report["execution_complete"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
