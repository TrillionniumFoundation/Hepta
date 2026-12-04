"""Pure fixed SSE2 comparison schema. No JSON value creates authority."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import re
import struct

import benchmark_hia_kernel_package as original
import hia_kernel_package_profile as package

SCHEMA = "hepta.hia.kernel-sse2-comparison.v1"
REQUEST_SCHEMA = SCHEMA + ".request"
EPISODE_SECONDS = 600
ORIGINAL_DENOMINATOR = 2489
NEW_DENOMINATOR = 624
DENOMINATOR = 3113
ARMS = ("cpp-sse2", "rust-sse2", "hia-sse2")
ADAPTER_PIN = {"bytes": 72304, "sha256": "0991321668ce024330894c71bfe837e2bd8cc530c6f29e04478a58ccdfd204f1"}
HIGH_FEATURES = ("AVX", "AVX2", "AVX512F", "AVX512VL", "AVX512BW", "AVX512DQ",
                 "SSSE3", "SSE4_1", "SSE4_2", "FMA", "FMA4", "BMI1", "BMI2",
                 "LZCNT", "MOVBE", "POPCNT", "RTM")
TUNABLES = ("glibc.cpu.hwcaps=-AVX,-AVX2,-AVX512F,-AVX512VL,-AVX512BW,-AVX512DQ,"
            "-AVX512CD,-AVX512ER,-AVX512PF,-AVX_Fast_Unaligned_Load,-SSSE3,-SSE4_1,"
            "-SSE4_2,-FMA,-FMA4,-BMI1,-BMI2,-LZCNT,-MOVBE,-POPCNT,-RTM")
CPP_FLAGS = ("-O3", "-march=x86-64", "-fPIC", "-shared", "-std=c++17")
RUST_FLAGS = ("--crate-type", "cdylib", "--edition=2021", "-C", "opt-level=3",
              "-C", "target-cpu=x86-64", "-C", "panic=abort")
SOURCE_PINS = dict(original.FROZEN_INPUTS, **{
    "tools/benchmark_hia_kernel_package.py": ADAPTER_PIN,
    "benchmarks/hia_verified_kernels/runtime_sse2_observer.h": {
        "bytes": 10420, "sha256": "6ab22e55c89f8eee165872d8c0f5183727df998437b8d78a40043c161d4901bd"},
    "benchmarks/hia_verified_kernels/driver_sse2.c": {
        "bytes": 487, "sha256": "4a50e3c57ad90592ed3da85c43259fb613f27912716a8971621b36d7033ca11d"},
    "benchmarks/hia_verified_kernels/driver_layout_sse2.c": {
        "bytes": 487, "sha256": "04206b685d6f2dac6a74902d9342f1d59b388d6a7397e4a2439eeea4baa29855"},
})
require = original.require
number = original._number


def inventory():
    """All old rows stay intact. New arms rotate before any timing exists."""
    cases = []
    groups = [row for row in package.inventory() if row["arm"] == "rust"]
    require(len(groups) == 208, "original fixed input/layout inventory changed")
    for group, template in enumerate(groups):
        for position in range(3):
            arm = ARMS[(group + position) % 3]
            row = deepcopy(template)
            row.update(arm=arm, original_case_key=deepcopy(template["key"]),
                       group=group, position=position,
                       key=["sse2-v1", template["phase"], template["mode"], arm,
                            template["length"], template["layout"]])
            cases.append(row)
    require(len(cases) == len({tuple(x["key"]) for x in cases}) == NEW_DENOMINATOR,
            "complete new comparison domain changed")
    return cases


def original_hia_case(row):
    require(row in inventory() and row["arm"] == "hia-sse2", "registered HIA comparison row required")
    arm = "scalar-verified" if row["mode"] == "scalar" else "verified-sse2-64"
    found = [x for x in package.inventory() if x["phase"] == row["phase"]
             and x["mode"] == row["mode"] and x["arm"] == arm
             and x["length"] == row["length"] and x["layout"] == row["layout"]]
    require(len(found) == 1, "one exact installed HIA route required")
    return found[0]


def initial_report():
    report = package.initial_report()
    report["schema"] = SCHEMA
    report["cases"].extend({**row, "status": "NOT_ATTEMPTED", "attempt": None,
                            "samples": [], "costs": None} for row in inventory())
    report.update(denominator=DENOMINATOR, original_package_denominator=ORIGINAL_DENOMINATOR,
                  new_comparison_denominator=NEW_DENOMINATOR,
                  primary_comparison_keys=[r["key"] for r in inventory()
                                           if r["phase"] == "controlled-layout" or r["mode"] == "scalar"],
                  primary_comparison_denominator=417, primary_fixed_layout_span_denominator=414,
                  primary_scalar_denominator=3, legacy_malloc_control_denominator=207,
                  new_expected_samples=NEW_DENOMINATOR * 21,
                  expected_samples=DENOMINATOR * 21, execution_complete=False,
                  same_process_binding_complete=False, qualified=False,
                  prior_validation_77_replayed=False,
                  same_instruction_sequence_claim=False,
                  hardware_or_libc_correctness_proved=False)
    report["primary_comparison_domain"] = {
        "policy": "fixed x86-64/SSE2 compiler target and actual SSE2-or-REP-MOVSB libc dispatch",
        "new_keys_only": True, "arms": list(ARMS), "measured_input_groups": 208,
        "primary_fixed_layout_groups": 138, "primary_scalar_groups": 1,
        "primary_rule": "controlled-layout spans plus the separately identified scalar group",
        "legacy_malloc_rows": "all 207 retained and measured as controls, not strict-layout superiority evidence",
        "cpp_flags": list(CPP_FLAGS), "rust_flags": list(RUST_FLAGS),
        "glibc_tunables": TUNABLES, "glibc_version": "2.43",
        "optimized_ordinary_reference_sources_unchanged": True,
        "erms_and_fsrm_preferences_not_disabled": True,
        "old_native_ceiling_domain_retained_as_unattempted": True,
        "ordering": "original Rust row order; group g uses ARMS[(g+position)%3]",
    }
    report["missing_obligations"] = [
        "actual original complete package and all source/tool/host byte custody",
        "same-process target and libc IFUNC plus loaded-file joins for every measured row",
        "complete original owner/EOF/cleanup and all 21 samples for every new row",
        "old unsupported and unattempted domain retained without qualification",
        "external caller terminal/final serialization and upstream economic coverage",
    ]
    return report


def frozen_request(raw):
    request = original.strict_json(raw)
    require(type(request) is dict and request.get("schema") == REQUEST_SCHEMA,
            "new fixed same-ISA request required")
    extra = {"runner_sha256", "profile_sha256", "episode_seconds", "expected_host"}
    require(extra <= set(request), "complete original source/host request required")
    for key in ("runner_sha256", "profile_sha256"):
        original._hex(request[key], key)
    require(type(request["episode_seconds"]) is int and request["episode_seconds"] == EPISODE_SECONDS,
            "fixed episode cap changed")
    host = request["expected_host"]
    require(type(host) is dict and set(host) == {"node", "machine_id_sha256", "boot_sha256", "libc_sha256"}
            and type(host["node"]) is str and re.fullmatch("[A-Za-z0-9._-]{1,255}", host["node"]),
            "exact preregistered original host required")
    for key in ("machine_id_sha256", "boot_sha256", "libc_sha256"):
        original._hex(host[key], key)
    require(request.get("adapter_sha256") == ADAPTER_PIN["sha256"], "frozen dependency changed")
    base = deepcopy(request)
    for key in extra:
        del base[key]
    base["schema"] = original.REQUEST_SCHEMA
    env = base.get("environment")
    require(type(env) is dict and env.get("GLIBC_TUNABLES") == TUNABLES,
            "registered IFUNC ceiling required")
    del env["GLIBC_TUNABLES"]
    original.frozen_request(package.wire(base))
    require(package.wire(request) == raw, "exact canonical original request required")
    return request


def reference_command(arm, compiler, source, output):
    require(arm in ARMS[:2], "ordinary reference arm required")
    for p in (compiler, source, output):
        original._path(str(p), "reference compiler/source/output")
    flags = CPP_FLAGS if arm == "cpp-sse2" else RUST_FLAGS
    return [str(compiler), *flags, str(source), "-o", str(output)]


def elf_bindings(raw, symbol):
    """Read dynamic target/relocations and executable file intervals, no run."""
    original.elf_function(raw, symbol)
    h = struct.unpack_from("<16sHHIQQQI6H", raw)
    require(h[9] == 56 and h[10] <= 4096 and h[5] + 56 * h[10] <= len(raw),
            "complete ELF program table required")
    segments = []
    for i in range(h[10]):
        p = struct.unpack_from("<II6Q", raw, h[5] + 56 * i)
        if p[0] == 1 and p[1] & 1:
            require(p[2] + p[5] <= len(raw) and p[5] <= p[6], "complete executable segment required")
            segments.append({"file": p[2], "address": p[3], "bytes": p[5]})
    sections = [struct.unpack_from("<IIQQQQIIQQ", raw, h[6] + 64 * i) for i in range(h[12])]
    exports, relocations = [], []
    for section_index, section in enumerate(sections):
        if section[1] != 11:
            continue
        strings = sections[section[6]]
        names = raw[strings[4]:strings[4] + strings[5]]
        symbols = []
        for at in range(section[4], section[4] + section[5], 24):
            no, info, other, index, address, size = struct.unpack_from("<IBBHQQ", raw, at)
            end = names.find(b"\0", no)
            require(0 <= no <= end < len(names), "complete dynamic name required")
            name = names[no:end]
            symbols.append(name)
            if name == symbol.encode():
                exports.append({"address": address, "bytes": size})
        for rel in sections:
            if rel[1] not in (4, 9) or rel[6] != section_index:
                continue
            require(rel[1] == 4 and rel[9] == 24 and rel[5] % 24 == 0
                    and rel[4] + rel[5] <= len(raw), "complete original RELA table required")
            for at in range(rel[4], rel[4] + rel[5], 24):
                address, info, addend = struct.unpack_from("<QQq", raw, at)
                number_, kind = info >> 32, info & 0xffffffff
                require(number_ < len(symbols), "relocation symbol outside table")
                if symbols[number_] not in (b"memcpy", b"memmove"):
                    continue
                require(kind in (6, 7) and addend == 0, "unregistered memory-function relocation")
                relocations.append({"symbol": symbols[number_].decode(), "offset": address, "type": kind})
    require(len(exports) == 1 and segments and len(relocations) <= 32
            and len({x["offset"] for x in relocations}) == len(relocations),
            "one target and bounded distinct relocation domain required")
    return {"target": exports[0], "executable_segments": segments,
            "memory_relocations": sorted(relocations, key=lambda x: x["offset"])}


def _maps(raw):
    rows = []
    for line in raw.decode("utf-8").splitlines():
        parts = line.split(maxsplit=5)
        require(len(parts) in (5, 6), "complete original map row required")
        region, flags, offset, dev, inode = parts[:5]
        require(re.fullmatch("[0-9a-f]+-[0-9a-f]+", region)
                and re.fullmatch("[r-][w-][x-][ps]", flags)
                and re.fullmatch("[0-9a-f]+", offset)
                and re.fullmatch("[0-9a-f]+:[0-9a-f]+", dev) and inode.isdigit(),
                "original map grammar changed")
        start, end = (int(x, 16) for x in region.split("-"))
        require(start < end, "empty mapping")
        if len(parts) == 5 or not parts[5].startswith("/"):
            require(int(inode) == 0, "unnamed file mapping")
            continue
        path = parts[5]
        original._path(path, "mapped file")
        require(not path.endswith(" (deleted)") and "\\" not in path and int(inode) > 0,
                "deleted/escaped original map refused")
        major, minor = (int(x, 16) for x in dev.split(":"))
        rows.append({"path": path, "start": start, "end": end, "permissions": flags,
                     "offset": int(offset, 16), "major": major, "minor": minor, "inode": int(inode)})
    require(rows and len(rows) <= 512, "bounded complete file map domain required")
    return rows


def _identity(value, phase, cpu, library, symbol, bindings):
    fields = {"record", "schema", "phase", "cpu", "glibc_version", "tunables",
              "active_features", "ifunc_api", "target", "memory_functions", "memory_relocations"}
    require(type(value) is dict and set(value) == fields
            and value["record"] == "sse2-identity" and value["schema"] == "hepta.hia.kernel-sse2-process.v1"
            and value["phase"] == phase and type(value["cpu"]) is int and value["cpu"] == cpu
            and value["glibc_version"] == "2.43" and value["tunables"] == TUNABLES,
            "actual same-process observation identity changed")
    active = value["active_features"]
    require(type(active) is dict and set(active) == {"SSE2", *HIGH_FEATURES}
            and active["SSE2"] is True and all(active[x] is False for x in HIGH_FEATURES),
            "actual glibc active features exceed the frozen ceiling")
    api = value["ifunc_api"]
    require(type(api) is dict and set(api) == {"path", "base", "offset"}, "actual IFUNC API binding required")
    original._path(api["path"], "actual IFUNC API file")
    for k in ("base", "offset"):
        number(api[k], 1, original.MASK, "IFUNC API " + k)
    target = value["target"]
    require(type(target) is dict and set(target) == {"path", "symbol", "base", "offset"}
            and target["path"] == str(library) and target["symbol"] == symbol
            and type(target["offset"]) is int and target["offset"] == bindings["target"]["address"],
            "actual target does not join original dynamic ELF export")
    number(target["base"], 1, original.MASK, "actual target load base")
    functions = value["memory_functions"]
    require(type(functions) is list and len(functions) == 2
            and [x.get("symbol") for x in functions] == ["memcpy", "memmove"], "complete memory-function observations required")
    addresses = {}
    for function in functions:
        require(type(function) is dict and set(function) ==
                {"symbol", "address", "base", "offset", "path", "implementations"}
                and function["path"] == api["path"] and function["base"] == api["base"],
                "memory function and implementation list use different runtime")
        offset = number(function["offset"], 1, original.MASK, "actual function offset")
        require(type(function["address"]) is int and function["address"] == api["base"] + offset,
                "actual memory-function address differs")
        implementations = function["implementations"]
        require(type(implementations) is list and 0 < len(implementations) < 64,
                "complete bounded implementation list required")
        names, selected = set(), []
        for row in implementations:
            require(type(row) is dict and set(row) == {"name", "offset", "usable"}
                    and type(row["name"]) is str and re.fullmatch("__[A-Za-z0-9_]+", row["name"])
                    and type(row["usable"]) is bool and row["name"] not in names,
                    "actual implementation entry differs")
            names.add(row["name"])
            number(row["offset"], 1, original.MASK, "implementation offset")
            if row["offset"] == offset:
                selected.append(row)
        allowed = {"__" + function["symbol"] + suffix
                   for suffix in ("_erms", "_sse2_unaligned", "_sse2_unaligned_erms")}
        require(selected and all(x["usable"] is True and x["name"] in allowed for x in selected),
                "resolved memcpy/memmove is not an actual allowed SSE2/REP-MOVSB implementation")
        addresses[function["symbol"]] = function["address"]
    relocations = value["memory_relocations"]
    require(type(relocations) is list and len(relocations) == len(bindings["memory_relocations"]),
            "actual complete relocation inventory differs")
    actual = []
    for row in relocations:
        require(type(row) is dict and set(row) == {"symbol", "offset", "type", "slot", "address"},
                "actual memory relocation fields differ")
        require(row["symbol"] in addresses and all(type(row[k]) is int for k in ("offset", "type", "slot", "address"))
                and row["slot"] == target["base"] + row["offset"]
                and row["address"] == addresses[row["symbol"]], "actual GOT binding is not the observed IFUNC")
        actual.append({k: row[k] for k in ("symbol", "offset", "type")})
    require(sorted(actual, key=lambda x: x["offset"]) == bindings["memory_relocations"],
            "actual GOT inventory does not join complete original ELF")
    return value


def split_measurement(raw, case, cpu, library, symbol, bindings):
    """Project complete stdout only; caller still needs actual OwnedCommand."""
    require(type(raw) is bytes and raw.endswith(b"\n") and len(raw) <= original.MAX_OUTPUT_BYTES,
            "complete original measurement stdout required")
    lines, clean, observations = raw.splitlines(keepends=True), [], []
    cursor = 0
    while cursor < len(lines):
        line = lines[cursor]
        value = original.strict_json(line)
        if type(value) is not dict or value.get("record") != "sse2-identity":
            clean.append(line); cursor += 1; continue
        phase = "before" if not observations else "after"
        require(len(observations) < 2 and cursor + 1 < len(lines)
                and lines[cursor + 1] == b"---SSE2-PROCESS-MAPS---\n", "complete same-process maps marker required")
        _identity(value, phase, cpu, library, symbol, bindings)
        cursor += 2
        maps = []
        while cursor < len(lines) and lines[cursor] != b"---END-SSE2-PROCESS-MAPS---\n":
            maps.append(lines[cursor]); cursor += 1
        require(cursor < len(lines) and maps, "complete original maps EOF required")
        observations.append({"document": value, "maps": _maps(b"".join(maps)),
                             "preceding_original_records": len(clean)})
        cursor += 1
    require(len(observations) == 2, "both actual same-process observations required")
    controlled = case["phase"] == "controlled-layout"
    require([x["preceding_original_records"] for x in observations] == ([1, 22] if controlled else [0, 21]),
            "observations must bracket the unchanged timing body and preserve allocation order")
    before, after = observations
    require({k: v for k, v in before["document"].items() if k != "phase"} ==
            {k: v for k, v in after["document"].items() if k != "phase"}
            and before["maps"] == after["maps"], "same-process target/runtime/maps changed")
    layout, samples = original.parse_samples(b"".join(clean), case, cpu)
    return {"layout": layout, "samples": samples, "observations": observations}


def mapped_file_offset(maps, path, base, address, segments):
    """Join an actually observed address with complete file-backed ELF bytes."""
    virtual = address - base
    expected = [s["file"] + virtual - s["address"] for s in segments
                if s["address"] <= virtual < s["address"] + s["bytes"]]
    actual = [r["offset"] + address - r["start"] for r in maps
              if r["path"] == path and "x" in r["permissions"] and r["start"] <= address < r["end"]]
    require(len(expected) == len(actual) == 1 and expected == actual,
            "observed executable address does not join original ELF-backed bytes")
    return actual[0]
