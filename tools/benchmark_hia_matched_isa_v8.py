"""Prospective same-host C/C++/Rust/HIA kernel comparison with complete costs.

This v8 experiment leaves the original v6/v7 protocols and runners unchanged.
It uses their exact layout driver and independent complete sample validator.
All commands have the unchanged Linux descendant owner with a 120+3 maximum.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import importlib.util
import json
import math
import os
from pathlib import Path
import platform
import random
import re
import resource
import shutil
import statistics
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = "benchmarks/hia_verified_kernels/PROTOCOL_MATCHED_ISA_V8.json"
ARMS = ("c-gcc", "cpp-gcc", "cpp-clang", "rust",
        "hia-direct-packed-u32", "hia-verified-avx2")
BASE_COMMIT = "458e7b1d74dc3b8d31c19e853b1b0956298516ba"
DRIVER_SHA256 = "f93e8d411b38bae2093d5a6e93c834adb2c7d97dc70dd1106f6affe7117af146"
LEGACY_LAYOUT_SHA256 = "54cce49b15be996a117bca542966c70f675363e6c1a826d1580e4b6e4af809fe"
OWNER_SHA256 = "36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2"
ISA_AUDITOR = "tools/hia_benchmark_isa_audit.py"
ISA_COST_ADDENDUM = "docs/qualification/direct-backend-v8/ISA_COST_ADDENDUM.json"
ABI_RESOURCES = ("docs/HIA_CORE_LOWERING_ABI.json", "docs/HIA_CORE_EMITTER_ABI.json",
                 "docs/HIA_BYTE_WRAPPER_ABI.json", "docs/HIA_MACHINE_OBJECT_ABI.json")


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def inventory(protocol):
    cells = []
    for mode in ("sum", "zero", "copy"):
        for length in protocol["lengths"]:
            layouts = [(131072, "src-low")] if mode != "copy" else [
                (gap, order) for gap in (131072, 131136) for order in ("src-low", "src-high")]
            for gap, order in layouts:
                cells.append(dict(mode=mode, length=length, gap=gap, address_order=order))
    require(len(cells) == 138, "complete layout cell inventory differs")
    rng = random.Random(protocol["order"]["seed"])
    rng.shuffle(cells)
    arms = list(ARMS)
    rng.shuffle(arms)
    result = []
    for index, cell in enumerate(cells):
        for position in range(len(arms)):
            result.append(dict(cell, arm=arms[(position + index) % len(arms)]))
    require(len(result) == 828 and len({tuple(sorted(row.items())) for row in result}) == 828,
            "complete unique candidate inventory differs")
    return result


def protocol():
    require((ROOT / "pyproject.toml").is_file() and
            all((ROOT / path).is_file() for path in ABI_RESOURCES),
            "tracked pyproject.toml and complete HIA ABI resources are required in a source checkout")
    value = json.loads((ROOT / PROTOCOL).read_bytes())
    addendum = json.loads((ROOT / ISA_COST_ADDENDUM).read_bytes())
    require(addendum["protocol_sha256"] == digest(ROOT / PROTOCOL)
            == "2dbd9ffb043871079871e8ecad3afb4981d1e5f7c17a609ac12776f0f7f7f748"
            and digest(ROOT / "benchmarks/hia_verified_kernels/reference.cpp")
            == "1272651188108293db810e5dbbcef612d05d1326d926e10131cf387c255c97cd",
            "frozen v8 protocol or genuine C++ reference differs")
    require(value["schema"] == "hepta.hia.direct-backend-matched-isa.v8" and
            value["arms"] == list(ARMS) and value["cases"] == 828 and value["samples"] == 17388 and
            value["samples_per_case"] == 21 and value["warmup_batches"] == 3,
            "prospective protocol denominator differs")
    require(value["isa"]["profile"] == "x86-64-v3" and
            value["isa"]["host_avx512_allowed"] is False and
            value["budgets"] == dict(single_command_seconds=120, cleanup_seconds=3,
                                     whole_campaign_seconds=7200),
            "frozen ISA or command budgets differ")
    require(digest(ROOT / value["controlled_driver"]["path"]) == DRIVER_SHA256 ==
            value["controlled_driver"]["sha256"], "original controlled driver changed")
    require(digest(ROOT / "tools/benchmark_hia_verified_kernels_layout.py") == LEGACY_LAYOUT_SHA256,
            "independent original sample validator changed")
    require(digest(ROOT / "tools/hia_selfhost_process_owner.py") == OWNER_SHA256,
            "original descendant owner changed")
    legacy = json.loads((ROOT / "benchmarks/hia_verified_kernels/PROTOCOL.json").read_bytes())
    require(value["lengths"] == legacy["lengths"] and
            value["span_iterations"] == legacy["span_iterations"],
            "original lengths or iteration counts changed")
    return value


def validate_untimed_layout(case, metadata):
    require(metadata["record"] == "layout" and metadata["schema"] == "hia.kernel-layout.phase0.v1" and
            metadata["arena_allocated_before_dlopen"] is True and metadata["validation_only"] is True,
            "actual untimed layout receipt required")
    for name in ('mode', 'length', 'gap', 'address_order'):
        require(metadata[name] == case[name], 'actual driver layout differs: ' + name)
    require(metadata['arena_bytes'] == 262144 and metadata['page_bytes'] == 4096 and
            metadata['relative_offsets'] == [1, 16], 'arena or relative offsets differ')
    arena, lower, upper = (metadata[k] for k in ('arena_base', 'lower_base', 'upper_base'))
    require(all(type(x) is int and x > 0 for x in (arena, lower, upper)) and arena % 4096 == 0 and
            lower == arena + 4096 and upper == lower + case['gap'] and
            upper + 65536 + 32 <= arena + 262144, 'actual arena allocation relationship differs')
    src, dst = (upper, lower) if case['address_order'] == 'src-high' else (lower, upper)
    require(metadata['source_base'] == src and metadata['destination_base'] == dst and
            metadata['destination_minus_source'] == dst - src and
            metadata['source_mod64'] == src % 64 and metadata['destination_mod64'] == dst % 64 and
            metadata['source_mod4096'] == src % 4096 and metadata['destination_mod4096'] == dst % 4096,
            'actual pointer phases, order or signed distance differ')


def arm_costs(report):
    """Partition observed commands; keep unperformed lifecycle/model work null."""
    result = {}
    for arm in ARMS:
        phases = {}
        for phase in ("build-and-proof", "loaded-isa-validation", "untimed-validation", "measurement"):
            rows = [row for row in report["commands"]
                    if row.get("arm") == arm and row.get("phase") == phase]
            phases[phase] = dict(
                status="observed" if rows else "not-executed", command_count=len(rows),
                complete_command_count=sum(row["owner"].get("status") == "OWNED_PROCESS_COMPLETED"
                                           and row["owner"].get("returncode") == 0 for row in rows),
                command_labels=[row["label"] for row in rows],
                wall_seconds=sum(row["wall_seconds"] for row in rows) if rows else None,
                child_cpu_seconds=sum(row["child_user_seconds"] + row["child_system_seconds"]
                                      for row in rows) if rows else None)
        selected = [row for row in report["rows"] if row["arm"] == arm]
        copies = [row for row in report["costs"].get("artifact_copy_rows", []) if row["arm"] == arm]
        result[arm] = dict(
            phases=phases, measured_cases=len(selected),
            measured_samples=sum(len(row["samples"]) for row in selected),
            timed_call_elapsed_seconds=(sum(sample["elapsed_ns"] for row in selected
                                             for sample in row["samples"])/1e9 if selected else None),
            artifact_copy_deployment=dict(status="observed" if copies else "not-executed",
                files=copies, bytes=sum(row["bytes"] for row in copies) if copies else None,
                wall_seconds=sum(row["wall_seconds"] for row in copies) if copies else None,
                scope="fsynced benchmark artifact copies; no package or service installation"),
            build_vs_proof_split=dict(status=("not-executed" if not phases["build-and-proof"]["command_count"]
                                      else "combined-observed" if arm.startswith("hia-")
                                      else "compile-observed-no-formal-proof"), proof_seconds=None),
            package_installation=dict(status="not-executed", wall_seconds=None),
            service_restart=dict(status="not-executed", wall_seconds=None),
            rollback=dict(status="not-executed", wall_seconds=None),
            model_calls_inside_campaign=dict(status="not-executed", tokens=None, dollars=None),
            authoring_and_prior_research=dict(status="unknown", tokens=None, dollars=None,
                                              wall_seconds=None),
            environment_preparation=dict(status="external-preexisting-environment", wall_seconds=None),
            measurement_scope="complete command includes fresh process, load, driver validation, three warmups and all 21 samples; these costs are not separately inferred")
    return result


def build_hia(output, mode, arm):
    sys.path.insert(0, str(ROOT))
    from hepta.hia_program import verify_program
    from hepta.hia_program_native import emit_program_machine, compile_program_machine
    from hepta.hia_verified_kernel import build_verified_kernel
    from hepta.hia_verified_simd import simd_kernel_program
    kind = {"sum": "sum_u8", "zero": "all_zero_u8", "copy": "copy_u8"}[mode]
    directory = Path(output)
    directory.mkdir(mode=0o700)
    core = verify_program(simd_kernel_program(kind))
    symbol = core.as_dict()["functions"][0]["name"]
    library = directory / "candidate.so"
    if arm == "hia-direct-packed-u32":
        document = core.as_dict()
        function = document["functions"][0]
        done = next(block for block in function["blocks"] if block["id"] == "done")
        returned = done["term"]["values"][0]
        done["ops"].append({"op": "int.cast", "args": [returned],
                           "out": [{"name": "packed_result", "type": "u32"}], "attrs": {"mode": "wrap"}})
        done["term"]["values"] = ["packed_result"]
        function["returns"] = ["u32"]
        core = verify_program(document)
        image = emit_program_machine(core, foreign_buffer_exports=((symbol, 65536),))
        (directory / "candidate.o").write_bytes(image.object_bytes)
        built = compile_program_machine(image, program=core, output=library)
    else:
        artifacts = directory / "artifacts"
        artifacts.mkdir()
        built = build_verified_kernel(
            core, library, strategy="simd", simd_isa="avx2", simd_unroll=4,
            simd_copy_tail="endpoints-fast" if mode == "copy" else None,
            simd_reduce_tail="bounded-one" if mode != "copy" else None,
            query_directory=directory / "queries", artifact_directory=artifacts, timeout_ms=60000)
        require(built["ok"] is True and built["validation"]["complete"] is True,
                "independent final-byte proof did not complete")
    (directory / "source.core.hepta").write_bytes(core.canonical_bytes)
    record = dict(arm=arm, mode=mode, symbol=symbol, library=str(library), build=built,
                  core_sha256=digest(directory / "source.core.hepta"),
                  library_sha256=digest(library), library_bytes=library.stat().st_size)
    (directory / "BUILD.json").write_text(json.dumps(record, sort_keys=True, indent=2) + "\n")


def probe_loaded_library(path, output, symbols):
    """Read every actual executable PT_LOAD byte after a real Linux dlopen."""
    import ctypes
    import struct
    path = Path(path).absolute()
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        before = os.fstat(fd)
        require(before.st_size <= 32 << 20, "bounded benchmark library required")
        with os.fdopen(os.dup(fd), "rb") as stream:
            data = stream.read()
        header = struct.unpack_from("<16sHHIQQQIHHHHHH", data)
        ident, kind, machine, version, entry, phoff, shoff, flags, ehsize, phentsize, phnum, *_ = header
        require(ident[:7] == b"\x7fELF\x02\x01\x01" and kind == 3 and machine == 62 and version == 1 and
                ehsize == 64 and phentsize == 56 and 1 <= phnum <= 128 and
                phoff + phnum * phentsize <= len(data), "exact x86-64 shared ELF required")
        segments = []
        for i in range(phnum):
            typ, permissions, offset, virtual, physical, filesz, memsz, alignment = struct.unpack_from(
                "<IIQQQQQQ", data, phoff + i * phentsize)
            if typ == 1 and permissions & 1:
                require(permissions & 4 and not permissions & 2 and 0 < filesz <= memsz and
                        offset + filesz <= len(data), "read-only executable segment required")
                segments.append(dict(index=i, offset=offset, virtual=virtual, bytes=filesz))
        require(segments, "no executable PT_LOAD")
        loaded = ctypes.CDLL(str(path), mode=os.RTLD_NOW | os.RTLD_LOCAL)
        page = os.sysconf("SC_PAGE_SIZE")
        mappings = []
        for line in Path("/proc/self/maps").read_text().splitlines():
            columns = line.split(None, 5)
            start, end = (int(word, 16) for word in columns[0].split("-"))
            major, minor = (int(word, 16) for word in columns[3].split(":"))
            if int(columns[4]) == before.st_ino and (major, minor) == (
                    os.major(before.st_dev), os.minor(before.st_dev)):
                mappings.append(dict(start=start, end=end, permissions=columns[1],
                    offset=int(columns[2], 16), inode=int(columns[4]), device=columns[3]))
        candidates = {row["start"] - (segment["virtual"] // page) * page
            for row in mappings for segment in segments
            if row["offset"] == (segment["offset"] // page) * page and "x" in row["permissions"]}
        require(len(candidates) == 1, "one actual library load bias required")
        bias = candidates.pop()
        observed = []
        for segment in segments:
            start = bias + segment["virtual"]
            cursor, stop = start, start + segment["bytes"]
            while cursor < stop:
                rows = [row for row in mappings if row["start"] <= cursor < row["end"]]
                require(len(rows) == 1, "actual executable range is unmapped or ambiguous")
                row = rows[0]
                require("r" in row["permissions"] and "x" in row["permissions"] and
                        "w" not in row["permissions"] and
                        row["offset"] + cursor - row["start"] ==
                        segment["offset"] + cursor - start, "actual file/permission mapping differs")
                cursor = min(stop, row["end"])
            raw = ctypes.string_at(start, segment["bytes"])
            expected = data[segment["offset"]:segment["offset"]+segment["bytes"]]
            require(raw == expected, "actual loaded executable bytes differ from the exact file")
            observed.append(dict(segment, loaded_address=start, sha256=sha256(raw).hexdigest(),
                                 exact_file_bytes_match=True))
        after = os.fstat(fd)
        require((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns) ==
                (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns) and
                digest(path) == sha256(data).hexdigest(), "candidate file changed during actual load")
        require(loaded._handle != 0, "actual dynamic loader handle missing")
        result = dict(schema="hepta.hia.direct-v8.actual-loaded-executable.v1", ok=True,
                      path=str(path), elf_sha256=sha256(data).hexdigest(), elf_bytes=len(data),
                      pid=os.getpid(), mappings=mappings, executable_segments=observed,
                      loaded_executable_bytes=sum(row["bytes"] for row in observed),
                      scope="all executable PT_LOAD bytes in this independent validation process")
        sys.path.insert(0, str(ROOT))
        from tools.hia_benchmark_isa_audit import audit_loaded_symbols
        result["kernel_isa"] = audit_loaded_symbols(path, symbols)
        with Path(output).open("x") as stream:
            stream.write(json.dumps(result, sort_keys=True, indent=2) + "\n")
    finally:
        os.close(fd)


def benchmark(output, cpu, expected_head):
    p = protocol()
    require(re.fullmatch(r"[0-9a-f]{40}", expected_head), "exact prospective commit required")
    require(sys.platform == "linux" and platform.machine() == "x86_64", "Linux x86-64 required")
    require(cpu in os.sched_getaffinity(0), "selected CPU is outside original affinity")
    excluded_env = [key for key in os.environ if key in ("LD_PRELOAD", "LD_AUDIT", "GLIBC_TUNABLES") or
                    key.startswith("HEPTA_HIA_")]
    require(not excluded_env, "unregistered loader or HIA selectors present: " + repr(excluded_env))
    initial_affinity = sorted(os.sched_getaffinity(0))
    os.sched_setaffinity(0, {cpu})
    cpuinfo = Path("/proc/cpuinfo").read_text()
    blocks = [dict(line.split(":", 1) for line in block.splitlines() if ":" in line)
              for block in cpuinfo.split("\n\n") if block.strip()]
    selected_cpu = next({key.strip(): value.strip() for key, value in block.items()}
                        for block in blocks if block.get("processor\t", "").strip() == str(cpu) or
                        any(key.strip() == "processor" and value.strip() == str(cpu)
                            for key, value in block.items()))
    flags = selected_cpu["flags"].split()
    require("avx2" in flags and not any(flag.startswith("avx512") for flag in flags),
            "protocol requires actual AVX2 with no AVX512")
    destination = Path(output).absolute()
    require(not destination.is_relative_to(ROOT), "benchmark artifacts must remain outside source")
    destination.mkdir(mode=0o700)
    commands = destination / "commands"
    commands.mkdir()
    deployment = destination / "deployed"
    deployment.mkdir()
    validator = load_module("hia_v8_original_layout_reader", ROOT / "tools/benchmark_hia_verified_kernels_layout.py")
    owner = load_module("hia_v8_original_process_owner", ROOT / "tools/hia_selfhost_process_owner.py")
    started = time.monotonic()
    self_cpu_started = resource.getrusage(resource.RUSAGE_SELF)
    deadline = started + p["budgets"]["whole_campaign_seconds"]
    report = dict(schema=p["schema"], ok=False, status="RUNNING", expected_head=expected_head,
                  producer_base=BASE_COMMIT, protocol=p, protocol_sha256=digest(ROOT / PROTOCOL),
                  started_utc=datetime.now(timezone.utc).isoformat(), builds={}, commands=[], rows=[],
                  validation_rows=[], binaries={}, costs={}, case_order=inventory(p),
                  host=dict(node=platform.node(), platform=platform.platform(), cpu=cpu,
                            initial_affinity=initial_affinity, actual_affinity=[cpu], cpuinfo=cpuinfo,
                            loadavg_before=Path("/proc/loadavg").read_text().strip(),
                            affinity_implies_exclusive_ownership=False))
    (destination / "protocol.json").write_bytes((ROOT / PROTOCOL).read_bytes())

    def save():
        (destination / "RESULT.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")

    def run(argv, label, timeout=120, *, arm=None, phase=None):
        remaining = deadline - time.monotonic()
        require(remaining > 0, "complete campaign deadline reached")
        seconds = min(timeout, 120, remaining)
        argv = [str(word) for word in argv]
        before = resource.getrusage(resource.RUSAGE_CHILDREN)
        tick = time.monotonic()
        receipt = owner.run_owned(argv, cwd=ROOT, env=dict(os.environ),
            stdout_path=commands / (label + ".stdout"),
            stderr_path=commands / (label + ".stderr"),
            receipt_path=commands / (label + ".owner.json"),
            qualification_seconds=seconds, cleanup_seconds=3)
        after = resource.getrusage(resource.RUSAGE_CHILDREN)
        stdout = (commands / (label + ".stdout")).read_bytes()
        stderr = (commands / (label + ".stderr")).read_bytes()
        row = dict(label=label, argv=argv, arm=arm, phase=phase,
                   wall_seconds=time.monotonic() - tick,
                   child_user_seconds=after.ru_utime-before.ru_utime,
                   child_system_seconds=after.ru_stime-before.ru_stime,
                   child_cpu_scope="owner and its fully reaped ordinary descendants",
                   stdout_bytes=len(stdout), stdout_sha256=sha256(stdout).hexdigest(),
                   stderr_bytes=len(stderr), stderr_sha256=sha256(stderr).hexdigest(),
                   owner=receipt)
        report["commands"].append(row)
        with (destination / "COMMANDS.jsonl").open("a") as stream:
            stream.write(json.dumps(row, sort_keys=True) + "\n")
        require(receipt.get("status") == "OWNED_PROCESS_COMPLETED" and
                receipt.get("returncode") == receipt.get("supervisor_returncode") == 0 and
                receipt.get("cleanup", {}).get("complete") is True and
                receipt["cleanup"].get("observed_echild") is True and
                receipt["cleanup"].get("leader_reaped") is True,
                "owned command failed: " + label + " (" + receipt.get("status", "missing") + ")")
        require(time.monotonic() < deadline, "complete campaign deadline reached after command")
        return stdout.decode()

    def source_identity():
        require(run(["git", "rev-parse", "HEAD"], "source-head-" + str(len(report["commands"])), 10).strip() ==
                expected_head, "checkout head differs from registered prospective input")
        require(not run(["git", "status", "--porcelain=v1", "--untracked-files=all"],
                        "source-clean-" + str(len(report["commands"])), 15), "source worktree is not clean")
        names = [*sorted(path for path in (ROOT / "hepta").rglob("*") if path.is_file()),
                 ROOT / "pyproject.toml", *(ROOT / path for path in ABI_RESOURCES),
                 ROOT / PROTOCOL, ROOT / ISA_AUDITOR, ROOT / ISA_COST_ADDENDUM,
                 Path(__file__), ROOT / "tools/hia_selfhost_process_owner.py",
                 ROOT / "tools/benchmark_hia_verified_kernels_layout.py",
                 *(ROOT / "benchmarks/hia_verified_kernels" / name for name in
                   ("PROTOCOL.json", "PROTOCOL_LAYOUT_V7.json", "driver_layout.c", "driver.c",
                    "reference.c", "reference.cpp", "reference.rs", "runtime_identity.c"))]
        return {str(path.relative_to(ROOT)): digest(path) for path in names}

    save()
    try:
        report["source_identity"] = source_identity()
        run(["git", "merge-base", "--is-ancestor", BASE_COMMIT, expected_head], "source-base-ancestor", 10)
        report["source_parent"] = run(["git", "rev-parse", "HEAD^"], "source-parent", 10).strip()
        tools = {}
        for key, supplied in (("gcc", "gcc"), ("g++", "g++"), ("clang++", "clang++"),
                              ("rustc", "rustc"), ("objdump", "objdump"), ("as", "as"), ("ldd", "ldd")):
            located = shutil.which(supplied)
            require(located is not None, key + " is required")
            path = Path(located).absolute()
            tools[key] = str(path)
            report.setdefault("toolchain", {})[key] = dict(path=str(path),
                resolved_path=str(path.resolve()), sha256=digest(path),
                version=run([path, "--version"], "version-" + key, 10))
        sysroot = Path(run([tools["rustc"], "--print", "sysroot"], "rust-sysroot", 10).strip())
        actual_rust = sysroot / "bin/rustc"
        report["toolchain"]["rustc"].update(compiler_path=str(actual_rust), compiler_sha256=digest(actual_rust))
        src = ROOT / "benchmarks/hia_verified_kernels"
        driver = destination / "driver-layout"
        run([tools["gcc"], "-O3", "-std=c11", src / "driver_layout.c", "-ldl", "-o", driver], "build-driver")
        runtime_probe = destination / "runtime-identity"
        run([tools["gcc"], "-O2", "-march=x86-64", "-std=c11", src / "runtime_identity.c",
             "-ldl", "-o", runtime_probe], "build-runtime-identity")
        runtime = run([runtime_probe], "runtime-before").splitlines()
        require(len(runtime) == 3 and runtime[2].isdigit(), "complete glibc/IFUNC binding required")
        libc = Path(runtime[1]).resolve(strict=True)
        report["runtime_dependency"] = dict(glibc_version=runtime[0], libc_path=str(libc),
            libc_sha256=digest(libc), memcpy_ifunc_offset=int(runtime[2]),
            scope="same actual affinity and environment for every arm")
        libraries = {}
        for arm, compiler, source, flags in (
            ("c-gcc", tools["gcc"], src / "reference.c", p["compiler_flags"]["c"]),
            ("cpp-gcc", tools["g++"], src / "reference.cpp", p["compiler_flags"]["cpp"]),
            ("cpp-clang", tools["clang++"], src / "reference.cpp", p["compiler_flags"]["cpp"]),
            ("rust", tools["rustc"], src / "reference.rs", p["compiler_flags"]["rust"])):
            path = destination / (arm + ".so")
            run([compiler, *flags, source, "-o", path], "build-" + arm,
                arm=arm, phase="build-and-proof")
            for mode in ("sum", "zero", "copy"):
                libraries[(arm, mode)] = (path, "reference_" + mode)
        for arm in ARMS[-2:]:
            for mode in ("sum", "zero", "copy"):
                build_dir = destination / (arm + "-" + mode)
                run([sys.executable, "-I", "-B", Path(__file__), "--build-hia", build_dir,
                     "--mode", mode, "--arm", arm], "build-" + arm + "-" + mode,
                    arm=arm, phase="build-and-proof")
                record = json.loads((build_dir / "BUILD.json").read_bytes())
                report["builds"][arm + "/" + mode] = record
                libraries[(arm, mode)] = (Path(record["library"]), record["symbol"])
        unique = sorted({path for path, _ in libraries.values()})
        dependencies = {}
        for index, path in enumerate([driver, runtime_probe, *unique]):
            report["binaries"][str(path.relative_to(destination))] = dict(
                sha256=digest(path), bytes=path.stat().st_size)
            run([tools["objdump"], "-d", path], "disassembly-" + str(index))
            text = run([tools["ldd"], path], "dependencies-" + str(index))
            for line in text.splitlines():
                match = re.search(r"=>\s+(/\S+)", line) or re.match(r"\s*(/\S+)", line)
                if match:
                    dependency = Path(match.group(1)).resolve(strict=True)
                    dependencies[str(dependency)] = digest(dependency)
        report["dynamic_dependencies"] = dependencies
        copy_started = time.monotonic()
        deployed = {}
        for index, path in enumerate(unique):
            owners = {arm for (arm, mode), (library, symbol) in libraries.items() if library == path}
            require(len(owners) == 1, "one measured arm must own each deployed library")
            copy_tick = time.monotonic()
            target = deployment / ("%02d-" % index + path.name)
            with path.open("rb") as source, target.open("xb") as stream:
                shutil.copyfileobj(source, stream)
                stream.flush()
                os.fsync(stream.fileno())
            require(digest(target) == digest(path), "deployment copy differs")
            deployed[path] = target
            report["costs"].setdefault("artifact_copy_rows", []).append(dict(
                arm=owners.pop(), source=str(path), destination=str(target), bytes=path.stat().st_size,
                sha256=digest(target), wall_seconds=time.monotonic()-copy_tick, fsync=True))
        report["costs"]["artifact_copy_deployment"] = dict(
            wall_seconds=time.monotonic()-copy_started,
            bytes=sum(path.stat().st_size for path in unique), fsync=True)
        report["actual_loaded_code"] = []
        for index, path in enumerate(unique):
            target = deployed[path]
            receipt_path = destination / ("loaded-%02d.json" % index)
            exports = sorted({symbol for (arm, mode), (library, symbol) in libraries.items() if library == path})
            owners = {arm for (arm, mode), (library, symbol) in libraries.items() if library == path}
            require(len(owners) == 1, "loaded library must have one measured arm")
            run([sys.executable, "-I", "-B", Path(__file__), "--probe-library", target,
                 "--probe-output", receipt_path,
                 *(item for symbol in exports for item in ("--probe-symbol", symbol))],
                "loaded-validation-%02d" % index, arm=owners.pop(), phase="loaded-isa-validation")
            receipt = json.loads(receipt_path.read_bytes())
            require(receipt["ok"] is True and receipt["elf_sha256"] == digest(target) and
                    receipt["loaded_executable_bytes"] > 0 and
                    all(row["exact_file_bytes_match"] is True for row in receipt["executable_segments"])
                    and receipt["kernel_isa"]["ok"] is True
                    and receipt["kernel_isa"]["feature_check"]["profile"] == p["isa"]["profile"]
                    and set(receipt["kernel_isa"]["selected_exports"]) == set(exports),
                    "actual loaded-code validation missing")
            report["actual_loaded_code"].append(receipt)
        save()
        # Every arm/layout passes untimed actual calls before the first timed sample.
        for index, case in enumerate(report["case_order"]):
            path, symbol = libraries[(case["arm"], case["mode"])]
            calls = p["span_iterations"][str(case["length"])]
            argv = [driver, case["mode"], deployed[path], symbol, 21, calls,
                    case["length"], case["gap"], case["address_order"]]
            raw = run([*argv, "--validate-only"], "validate-%04d" % index,
                      arm=case["arm"], phase="untimed-validation")
            rows = [json.loads(line) for line in raw.splitlines()]
            require(len(rows) == 2 and rows[0]["validation_only"] is True and rows[0]["cpu"] == cpu and
                    rows[1]["record"] == "validation" and rows[1]["ok"] is True and
                    rows[1]["timed_samples"] == 0 and rows[1]["offsets_checked"] == 16 and
                    rows[1]["checksum"] == validator.checksum(case["mode"], case["length"], calls),
                    "actual validation-only result differs")
            validate_untimed_layout(case, rows[0])
            report["validation_rows"].append(dict(case, observation=rows,
                                                   scope="untimed validation; no timing rows"))
            with (destination / "VALIDATION.jsonl").open("a") as stream:
                stream.write(json.dumps(report["validation_rows"][-1], sort_keys=True) + "\n")
        require(len(report["validation_rows"]) == 828, "complete pre-timing validation missing")
        for index, case in enumerate(report["case_order"]):
            path, symbol = libraries[(case["arm"], case["mode"])]
            calls = p["span_iterations"][str(case["length"])]
            raw = run([driver, case["mode"], deployed[path], symbol, 21, calls,
                       case["length"], case["gap"], case["address_order"]], "measure-%04d" % index,
                      arm=case["arm"], phase="measurement")
            rows = [json.loads(line) for line in raw.splitlines()]
            require(len(rows) == 22 and rows[0]["cpu"] == cpu, "missing actual layout or sample inventory")
            metadata, samples = rows[0], rows[1:]
            validator.validate_samples(case, metadata, samples, calls)
            record = dict(case, symbol=symbol, library=str(deployed[path].relative_to(destination)),
                          layout_observation=metadata, samples=samples,
                          median_ns_per_call=statistics.median(row["ns_per_call"] for row in samples),
                          max_ns_per_call=max(row["ns_per_call"] for row in samples))
            report["rows"].append(record)
            with (destination / "SAMPLES.jsonl").open("a") as stream:
                stream.write(json.dumps(record, sort_keys=True) + "\n")
            if index % 24 == 0:
                print(json.dumps(dict(completed_cases=index+1, total_cases=828)), flush=True)
        require(source_identity() == report["source_identity"], "source bytes changed during experiment")
        for path, identity in report["binaries"].items():
            require(digest(destination / path) == identity["sha256"], "binary changed during experiment")
        for original, target in deployed.items():
            require(digest(original) == digest(target), "deployed bytes changed during experiment")
        for path, expected in report["dynamic_dependencies"].items():
            require(digest(path) == expected, "loaded runtime dependency changed during experiment")
        for name, info in report["toolchain"].items():
            require(digest(info["path"]) == info["sha256"], "compiler or observer changed: " + name)
        require(digest(actual_rust) == report["toolchain"]["rustc"]["compiler_sha256"],
                "actual Rust compiler changed")
        require(run([runtime_probe], "runtime-after").splitlines() == runtime, "memcpy IFUNC changed")
        require(os.sched_getaffinity(0) == {cpu}, "actual affinity changed")
        require(len(report["rows"]) == 828 and sum(len(row["samples"]) for row in report["rows"]) == 17388,
                "prospective complete denominator missing")
        require(time.monotonic() < deadline, "complete campaign exceeded its budget")
        report.update(ok=True, status="PASS")
    except BaseException as error:
        report.update(status="FAIL", error=dict(type=type(error).__name__, message=str(error)))
    finally:
        report["elapsed_seconds"] = time.monotonic() - started
        report["finished_utc"] = datetime.now(timezone.utc).isoformat()
        report["host"]["loadavg_after"] = Path("/proc/loadavg").read_text().strip()
        self_cpu_after = resource.getrusage(resource.RUSAGE_SELF)
        report["costs"]["parent_cpu_seconds"] = (self_cpu_after.ru_utime + self_cpu_after.ru_stime -
            self_cpu_started.ru_utime - self_cpu_started.ru_stime)
        report["costs"]["categories"] = {}
        for category in ("build", "loaded-validation", "validate", "measure"):
            selected = [row for row in report["commands"] if row["label"].startswith(category + "-")]
            report["costs"]["categories"][category] = dict(commands=len(selected),
                wall_seconds=sum(row["wall_seconds"] for row in selected),
                child_cpu_seconds=sum(row["child_user_seconds"] + row["child_system_seconds"] for row in selected))
        report["costs"].update(
            measured_command_wall_seconds=sum(row["wall_seconds"] for row in report["commands"]),
            measured_child_cpu_seconds=sum(row["child_user_seconds"]+row["child_system_seconds"]
                                          for row in report["commands"]),
            timed_call_elapsed_seconds=sum(sample["elapsed_ns"] for row in report["rows"]
                                            for sample in row["samples"])/1e9,
            model_invocation_inside_campaign=False, assistant_authoring_model_tokens=None,
            assistant_authoring_model_dollars=None, all_in_agent_cost_qualified=False)
        report["costs"]["by_arm"] = arm_costs(report)
        report["costs"]["shared_observation_commands"] = [row["label"] for row in report["commands"]
                                                        if row.get("arm") is None]
        report["costs"]["shared_cost_apportioned_to_arms"] = False
        save()
    print(json.dumps(dict(ok=report["ok"], status=report["status"], cases=len(report["rows"]),
                          samples=sum(len(row["samples"]) for row in report["rows"]),
                          error=report.get("error")), sort_keys=True), flush=True)
    return 0 if report["ok"] else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--cpu", type=int)
    parser.add_argument("--expected-head")
    parser.add_argument("--plan-only", action="store_true")
    parser.add_argument("--probe-library", type=Path)
    parser.add_argument("--probe-output", type=Path)
    parser.add_argument("--probe-symbol", action="append", default=[])
    parser.add_argument("--build-hia", type=Path)
    parser.add_argument("--mode", choices=("sum", "zero", "copy"))
    parser.add_argument("--arm", choices=ARMS[-2:])
    args = parser.parse_args()
    if args.probe_library is not None:
        require(args.probe_output is not None, "fresh loaded-code receipt required")
        require(args.probe_symbol, "exact kernel export names are required for ISA validation")
        probe_loaded_library(args.probe_library, args.probe_output, args.probe_symbol)
        return 0
    if args.build_hia is not None:
        require(args.mode is not None and args.arm is not None, "exact HIA build required")
        build_hia(args.build_hia, args.mode, args.arm)
        return 0
    if args.plan_only:
        p = protocol()
        print(json.dumps(dict(cases=len(inventory(p)), samples=p["samples"],
                              executed=False, protocol_sha256=digest(ROOT / PROTOCOL)), sort_keys=True))
        return 0
    require(args.output is not None and args.cpu is not None and args.expected_head is not None,
            "complete output, CPU and expected source required")
    return benchmark(args.output, args.cpu, args.expected_head)


if __name__ == "__main__":
    raise SystemExit(main())
