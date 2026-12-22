#!/usr/bin/env python3
"""Finite same-Core Linux x64/AArch64 and macOS arm64 scalar qualification.

This is an explicit native test, not an installation permit, selfhost route,
refinement proof, or benchmark. Source controls may import fixtures without
running native code. The caller supplies an exact file-hash manifest for the
source tree; independently compare that manifest to the reviewed source.
The explicit retained mode consumes original six-owner worker objects; it does
not map Linux HIA images or invoke an object producer on the Mac. Its separate
90-second whole bound also requires the original external process terminal.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import shutil
import struct
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
MODES = ("linux-x86_64-reference", "macos-arm64-scalar-object-hosted",
         "macos-arm64-scalar-object-retained-six-owner", "linux-aarch64-reference")
RETAINED_WHOLE_SECONDS = 90
CTYPE = {"u8": "uint8_t", "u32": "uint32_t", "u64": "uint64_t"}


def require(condition, message):
    if not condition:
        raise ValueError("E_HIA_MACOS_SCALAR_QUALIFICATION: " + message)


def canonical(document):
    return (json.dumps(document, sort_keys=True, separators=(",", ":")) + "\n").encode()


def file_hash(path):
    digest = sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _document(name, typ, count, operations, result):
    params = [{"name": "p" + str(i), "type": typ} for i in range(count)]
    return {"schema": "hepta.hia.program.v8", "module": "portable_scalar_qualification",
            "functions": [{"name": name, "params": params, "returns": [typ],
                           "effects": [], "entry": "entry",
                           "blocks": [{"id": "entry", "params": params, "ops": operations,
                                       "term": {"op": "ret", "values": [result]}}]}]}


def _operation(name, typ, opcode, args=(), value=None):
    return {"op": opcode, "args": list(args), "out": [{"name": name, "type": typ}],
            "attrs": {"value": value} if opcode == "const" else {}}


def fixtures():
    """Frozen eleven-program functional workload, independent of host or ISA."""
    result = []
    for typ in ("u8", "u32", "u64"):
        mask = (1 << int(typ[1:])) - 1
        inputs = list(range(256)) if typ == "u8" else sorted({
            0, 1, 2, 3, 127, 128, 255, 256, mask // 3, mask // 3 + 1,
            mask // 2, mask // 2 + 1, mask - 2, mask - 1, mask,
        })
        operations = [
            _operation("maximum", typ, "const", value=mask),
            _operation("added", typ, "int.add.wrap", ("p0", "maximum")),
            _operation("three", typ, "const", value=3),
            _operation("multiplied", typ, "int.mul.wrap", ("added", "three")),
            _operation("one", typ, "const", value=1),
            _operation("subtracted", typ, "int.sub.wrap", ("multiplied", "one")),
        ]
        for stage, returned in enumerate(("added", "multiplied", "subtracted")):
            name = "hia_portable_" + typ + "_" + returned
            cases = []
            for value in inputs:
                added = (value + mask) & mask
                multiplied = (added * 3) & mask
                subtracted = (multiplied - 1) & mask
                cases.append({"arguments": [value],
                              "expected": (added, multiplied, subtracted)[stage]})
            result.append({"name": name, "type": typ,
                           "document": _document(name, typ, 1, operations, returned),
                           "cases": cases, "domain": "all-u8" if typ == "u8" else "boundary-samples"})
    operations = [_operation("factor", "u64", "const", value=17)]
    previous = "p0"
    for index in range(1, 6):
        product, total = "m" + str(index), "a" + str(index)
        operations += [_operation(product, "u64", "int.mul.wrap", (previous, "factor")),
                       _operation(total, "u64", "int.add.wrap", (product, "p" + str(index)))]
        previous = total
    rows = [[0] * 6, [1, 2, 3, 4, 5, 6], [(1 << 64) - 1] * 6]
    rows += [[(1 << 64) - 1 if i == column else 0 for i in range(6)] for column in range(6)]
    cases = []
    for arguments in rows:
        expected = arguments[0]
        for value in arguments[1:]:
            expected = ((expected * 17) + value) & ((1 << 64) - 1)
        cases.append({"arguments": arguments, "expected": expected})
    name = "hia_portable_six_u64"
    result.append({"name": name, "type": "u64",
                   "document": _document(name, "u64", 6, operations, previous),
                   "cases": cases, "domain": "six-register-samples"})
    name, value = "hia_portable_constant_u64", 0xfedcba9876543210
    result.append({"name": name, "type": "u64",
                   "document": _document(name, "u64", 0,
                                        [_operation("constant", "u64", "const", value=value)], "constant"),
                   "cases": [{"arguments": [], "expected": value}], "domain": "one-constant"})
    return result


def fixture_files():
    files = {}
    for fixture in fixtures():
        files[fixture["name"] + ".core.json"] = canonical(fixture["document"])
        files[fixture["name"] + ".cases.json"] = canonical(fixture["cases"])
    return files


def source_snapshot(source, manifest, *, expected_tree=None):
    require(type(manifest) is dict and 1 <= len(manifest) <= 10000, "bounded source hash map")
    observed, source_rows = {}, {}
    if expected_tree is not None:
        from tools.hia_arm64_scalar_subjects import digest, _tree
        require(digest(expected_tree, 40), "explicit consumer source Git tree")
        actual = set()
        for member in source.rglob("*"):
            relative = member.relative_to(source)
            if relative.parts[0] == ".git":
                continue
            require(not member.is_symlink(), "ordinary complete consumer source")
            if member.is_file():
                actual.add(relative.as_posix())
        require(actual == set(manifest), "exact complete consumer source inventory")
    for relative, expected in sorted(manifest.items()):
        require(type(relative) is str and type(expected) is str and len(expected) == 64,
                "exact source manifest record")
        path = source / relative
        require(not Path(relative).is_absolute() and ".." not in Path(relative).parts
                and path.resolve().is_relative_to(source) and not path.is_symlink()
                and path.is_file(), "ordinary in-tree source member")
        if expected_tree is None:
            observed[relative] = file_hash(path)
        else:
            from hashlib import sha1
            raw = path.read_bytes()
            observed[relative] = sha256(raw).hexdigest()
            source_rows[relative] = {
                "mode": "100755" if path.stat().st_mode & 0o111 else "100644",
                "size": len(raw), "sha256": observed[relative],
                "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}
        require(observed[relative] == expected, "source hash differs: " + relative)
    require(all(name in observed for name in
                ("hepta/hia_program.py", "hepta/clang_capture.py",
                 "hepta/hia_program_native.py", "docs/HIA_SELFHOST_CORE_SUPPORT.json")),
            "source manifest must bind current Core, capture and native route")
    result = {"files": observed, "sha256": sha256(canonical(observed)).hexdigest()}
    if expected_tree is not None:
        actual_tree = _tree(source_rows)
        require(actual_tree == expected_tree, "actual complete consumer source tree differs")
        result.update(git_tree=actual_tree, scope="complete-tracked-tree")
    return result


def macho_function(image, name, length):
    """Read one linked non-fat ARM64 Mach-O text extent; no loader proof implied."""
    require(type(image) is bytes and 32 <= len(image) <= 16 * 1024 * 1024, "bounded Mach-O")
    header = struct.unpack_from("<8I", image)
    require(header[0] == 0xfeedfacf and header[1] == 0x0100000c
            and header[3] in (1, 2) and 1 <= header[4] <= 64, "ARM64 object or executable")
    commands_end = 32 + header[5]
    require(commands_end <= len(image), "complete load commands")
    cursor, sections, symbols = 32, [], None
    for _ in range(header[4]):
        require(cursor + 8 <= commands_end, "load command header")
        command, size = struct.unpack_from("<II", image, cursor)
        require(size >= 8 and size % 8 == 0 and cursor + size <= commands_end, "load command extent")
        if command == 0x19:
            require(size >= 72, "segment header")
            count = struct.unpack_from("<I", image, cursor + 64)[0]
            require(count <= 64 and size == 72 + 80 * count, "segment section count")
            for index in range(count):
                row = struct.unpack_from("<16s16sQQIIIIIIII", image, cursor + 72 + 80 * index)
                sections.append(row)
        elif command == 2:
            require(size == 24 and symbols is None, "single symbol table")
            symbols = struct.unpack_from("<4I", image, cursor + 8)
        cursor += size
    require(cursor == commands_end and symbols is not None, "complete exact commands")
    offset, count, strings_at, strings_size = symbols
    require(1 <= count <= 65536 and offset + count * 16 <= len(image)
            and strings_at + strings_size <= len(image), "bounded complete symbol tables")
    strings = image[strings_at:strings_at + strings_size]
    matches = []
    for index in range(count):
        string, typ, section, _, value = struct.unpack_from("<IBBHQ", image, offset + index * 16)
        require(string < len(strings), "symbol string index")
        end = strings.find(b"\0", string)
        require(end >= string, "terminated symbol name")
        if strings[string:end] == ("_" + name).encode() and (typ & 0x0e) == 0x0e:
            require(0 < section <= len(sections), "defined symbol section")
            row = sections[section - 1]
            require(row[0].rstrip(b"\0") == b"__text" and row[1].rstrip(b"\0") == b"__TEXT"
                    and row[2] <= value and value - row[2] + length <= row[3], "whole function in text")
            start = row[4] + value - row[2]
            require(start + length <= len(image), "whole file text extent")
            matches.append(image[start:start + length])
    require(len(matches) == 1, "one exact ordinary function symbol")
    return matches[0]


def _fixture_include(workload, texts):
    lines = []
    targets, cases = [], []
    for index, fixture in enumerate(workload):
        typ, name = CTYPE[fixture["type"]], fixture["name"]
        count = len(fixture["document"]["functions"][0]["params"])
        lines.append("extern " + typ + " " + name + "(" + (",".join([typ] * count) or "void") + ");")
        arguments = ",".join("(" + typ + ")a[" + str(i) + "]" for i in range(count))
        lines.append("static uint64_t call_" + str(index) + "(const uint64_t *a) { "
                     + ("(void)a; " if count == 0 else "") + "return " + name + "(" + arguments + "); }")
        code = texts[index]
        lines.append("static const unsigned char text_" + str(index) + "[] = {"
                     + (",".join(str(x) for x in code) or "0") + "};")
        targets.append("{(const unsigned char *)(uintptr_t)&" + name + ", text_" + str(index)
                       + "," + str(len(code)) + ",call_" + str(index) + "}")
        for row in fixture["cases"]:
            args = row["arguments"] + [0] * (6 - len(row["arguments"]))
            cases.append("{" + str(index) + ",{" + ",".join("UINT64_C(" + str(x) + ")" for x in args)
                         + "},UINT64_C(" + str(row["expected"]) + ")}")
    lines += ["static const struct target targets[] = {" + ",".join(targets) + "};",
              "static const struct test_case cases[] = {" + ",".join(cases) + "};"]
    return "\n".join(lines) + "\n"


def validate_observer(output, workload, texts, mac):
    lines = output.splitlines()
    expected = [case["expected"] for fixture in workload for case in fixture["cases"]]
    case_lines = [line.split() for line in lines if line.startswith("case ")]
    require(len(case_lines) == len(expected), "complete case output")
    for index, (row, value) in enumerate(zip(case_lines, expected)):
        require(len(row) == (19 if mac else 3) and row[:2] == ["case", str(index)]
                and all(re.fullmatch(r"[0-9a-f]{16}", word) for word in row[2:])
                and int(row[2], 16) == value, "actual normalized scalar return")
        if mac:
            observation = [int(word, 16) for word in row[3:]]
            require(observation[0] == value and observation[1] == observation[2]
                    and observation[1] % 16 == 0 and observation[14] == observation[15],
                    "full return, restored aligned SP and unchanged x18")
            require(observation[3:14] == [0x13579bdf24680000 | i for i in range(19, 30)],
                    "x19-x29 preserved")
    text_lines = [line.split() for line in lines if line.startswith("text ")]
    mapping_lines = [line.split() for line in lines if line.startswith("mapping ")]
    require(len(lines) == len(case_lines) + len(text_lines) + len(mapping_lines), "no unparsed observer output")
    mapping_observation = None
    if mac:
        require(len(workload) == len(texts) and texts and all(texts), "whole target text inventory")
        require(len(text_lines) == len(texts) * 2 and len(mapping_lines) == len(texts) * 2,
                "complete pre/post loaded-code observations")
        ordered, before, records = [], [], {"before": [], "after": []}
        fields = ("function_address", "image_base", "region_start", "region_size",
                  "protection", "max_protection", "basic_shared", "inheritance",
                  "object_offset", "extended_share_mode")
        share_modes = {1: "SM_COW", 2: "SM_PRIVATE", 3: "SM_EMPTY", 4: "SM_SHARED",
                       5: "SM_TRUESHARED", 6: "SM_PRIVATE_ALIASED",
                       7: "SM_SHARED_ALIASED", 8: "SM_LARGE_PAGE"}
        for phase in ("before", "after"):
            for index, code in enumerate(texts):
                rows = [row for row in text_lines if row[1:3] == [str(index), phase]]
                require(len(rows) == 1 and rows[0] == ["text", str(index), phase, code.hex()],
                        "exact loaded bytes before and after calls")
                mappings = [row for row in mapping_lines if row[1:3] == [str(index), phase]]
                require(len(mappings) == 1 and len(mappings[0]) == 13, "one complete Mach mapping observation")
                values = mappings[0][3:]
                require(all(re.fullmatch(r"0|[1-9][0-9]*", word) and len(word) <= 20 for word in values),
                        "canonical bounded Mach mapping integers")
                values = tuple(map(int, values))
                require(all(value < 1 << 64 for value in values), "64-bit Mach mapping facts")
                pointer, base, start, size, prot, maximum, shared, inheritance, offset, share_mode = values
                require(base > 0 and pointer > 0 and start > 0 and size > 0
                        and pointer % 4 == 0 and pointer + len(code) < 1 << 64
                        and start + size < 1 << 64 and start <= pointer
                        and pointer + len(code) <= start + size
                        and prot == 5 and maximum in (5, 7), "actual whole RX loaded-code mapping")
                require(shared == 0 and inheritance == 1,
                        "actual nonshared Mach entry and VM_INHERIT_COPY")
                require(share_mode in share_modes, "known observed Darwin extended share mode")
                # The extended share mode describes backing objects/pages and
                # can change as VM internals change. Entry identity below binds
                # the address/range/protections/shared flag/inheritance/offset.
                identity = values[:-1]
                if phase == "before":
                    before.append(identity)
                else:
                    require(identity == before[index], "same actual Mach region before and after calls")
                record = {"target_index": index, **dict(zip(fields, values)),
                          "extended_share_mode_name": share_modes[share_mode]}
                records[phase].append(record)
                ordered.extend((mappings[0], rows[0]))
            if phase == "before":
                ordered.extend(case_lines)
        require([line.split() for line in lines] == ordered,
                "exact mappings/text before, calls, mappings/text after observation order")
        mapping_observation = {
            "api": "mach_vm_region: VM_REGION_BASIC_INFO_64 and VM_REGION_EXTENDED_INFO",
            "complete_function_ranges": True, "current_read_execute_nonwritable": True,
            "basic_shared_false": True, "inheritance": "VM_INHERIT_COPY",
            "region_identity_equal_before_after": True,
            "region_identity_fields": list(fields[:-1]),
            "extended_share_mode_scope": "Darwin backing-object/page sharing fact; recorded in each phase",
            "physical_page_exclusivity_proved": False,
            "linux_proc_maps_private_equivalence_claimed": False,
            "maximum_protection_can_include_write": any(r["max_protection"] & 2 for r in records["before"]),
            "records": records,
        }
    else:
        require(not text_lines and not mapping_lines, "Linux reference does not claim Mac byte custody")
    return {"cases": len(expected), "programs": len(workload),
            "all_expected_results": True, "mac_integer_abi_observed": mac,
            "mac_observed_registers": ["x0", "x18", *["x" + str(i) for i in range(19, 30)], "sp"] if mac else [],
            "fp_simd_registers_observed": False, "whole_abi_formally_proved": False,
            "mac_actual_loaded_bytes_equal_before_after": mac,
            "mac_loaded_mapping_permissions_observed": mac,
            "mac_mapping_observation": mapping_observation}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare-fixtures", type=Path)
    parser.add_argument("--mode", choices=MODES)
    parser.add_argument("--fixtures", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--source-root", type=Path, default=ROOT)
    parser.add_argument("--source-manifest", type=Path)
    parser.add_argument("--source-tree", help="Exact consumer tree; required for retained six-owner objects")
    parser.add_argument("--retained-subjects", type=Path)
    parser.add_argument("--retained-subjects-sha256")
    parser.add_argument("--sdk-path", type=Path, help="Previously observed Apple SDK for retained mode")
    args = parser.parse_args(argv)
    if args.prepare_fixtures is not None:
        require(not any((args.mode, args.fixtures, args.output, args.source_manifest,
                         args.source_tree, args.retained_subjects, args.retained_subjects_sha256,
                         args.sdk_path)),
                "prepare-only arguments")
        args.prepare_fixtures.mkdir(parents=True, exist_ok=False)
        for name, payload in fixture_files().items():
            (args.prepare_fixtures / name).write_bytes(payload)
        return 0
    require(all((args.mode, args.fixtures, args.output, args.source_manifest)), "explicit qualification arguments")
    # macOS /tmp and /var are system symlinks. Resolve the caller's evidence
    # directory once; the production API still requires an ordinary parent.
    args.output = args.output.resolve()
    args.fixtures = args.fixtures.resolve()
    retained_mode = args.mode == MODES[2]
    require(bool(args.retained_subjects) == retained_mode
            and bool(args.retained_subjects_sha256) == retained_mode
            and bool(args.source_tree) == retained_mode
            and bool(args.sdk_path) == retained_mode, "exact retained-subject mode and pins")
    mac = args.mode in (MODES[1], MODES[2])
    linux_aarch64 = args.mode == MODES[3]
    if linux_aarch64:
        native_host = sys.platform == "linux" and platform.machine().lower() in {"aarch64", "arm64"}
    else:
        native_host = ((sys.platform == "darwin" and platform.machine() == "arm64") if mac
                       else (sys.platform == "linux" and platform.machine() == "x86_64"))
    require(native_host, "actual matching native host")
    source = args.source_root.resolve()
    require(not retained_mode or source == ROOT, "retained consumer must use its actual source root")
    require(not retained_mode or sys.dont_write_bytecode, "retained consumer requires Python -B")
    require(not linux_aarch64 or (source == ROOT and sys.dont_write_bytecode),
            "Linux AArch64 reference requires its actual source root and Python -B")
    require(not args.output.resolve().is_relative_to(source), "keep evidence outside source tree")
    args.output.mkdir(parents=True, exist_ok=False)
    report = {"schema": "hepta.hia.macos-arm64-scalar-native-qualification.v2",
              "status": "STARTED", "mode": args.mode, "python": sys.version,
              "platform": platform.platform(), "source_root": str(source), "commands": [],
              "self_hosted": False, "refinement_proof": False, "whole_release_qualified": False,
              "benchmark": False, "detached_descendant_containment": False}
    started = time.monotonic()
    deadline = started + RETAINED_WHOLE_SECONDS if retained_mode else None
    subjects = None
    if retained_mode:
        report.update(whole_timeout_seconds=RETAINED_WHOLE_SECONDS,
                      whole_deadline_scope="cooperative IO plus required external90s terminal",
                      target_object_reemitted=False, native_owner_images_mapped_on_target=False)
    def remaining():
        available = float("inf") if deadline is None else deadline - time.monotonic()
        require(available > 0, "retained consumer original whole deadline expired")
        return available
    def save():
        report["wall_seconds"] = time.monotonic() - started
        (args.output / "summary.json").write_bytes(canonical(report))
    def capture(label, command, timeout):
        row = {"label": label, "argv": command, "timeout_seconds": timeout, "status": "STARTED"}
        report["commands"].append(row); save()
        started = time.monotonic()
        effective = timeout if deadline is None else min(timeout, remaining() - 3)
        require(effective > 0, "no original whole budget for command and capture cleanup")
        row["effective_timeout_seconds"] = effective
        try:
            result = run_bounded(command, cwd=args.output, timeout=effective,
                                 stdout_limit=1024 * 1024, stderr_limit=1024 * 1024)
            out = result.raw_stdout if result.raw_stdout is not None else result.stdout.encode()
            err = result.raw_stderr if result.raw_stderr is not None else result.stderr.encode()
            row.update(returncode=result.returncode, status="COMPLETED")
        except BaseException as error:
            failure = getattr(error, "capture", None)
            out = failure.stdout if failure is not None else b""
            err = failure.stderr if failure is not None else b""
            row.update(status="REJECTED", error=type(error).__name__ + ": " + str(error),
                       returncode=failure.returncode if failure is not None else None,
                       stdout_total_bytes=failure.stdout_total_bytes if failure is not None else None,
                       stderr_total_bytes=failure.stderr_total_bytes if failure is not None else None,
                       capture_error=getattr(error, "capture_error", None))
            raise
        finally:
            row["wall_seconds"] = time.monotonic() - started
            for stream, raw in (("stdout", out), ("stderr", err)):
                (args.output / (label + "." + stream)).write_bytes(raw)
                row[stream + "_sha256"] = sha256(raw).hexdigest()
                row[stream + "_retained_bytes"] = len(raw)
            save()
        require(row["wall_seconds"] <= effective, "command returned after its original wall budget")
        remaining()
        require(result.returncode == 0, "native command failed: " + label)
        return result.stdout
    try:
        source_manifest_raw = args.source_manifest.read_bytes()
        source_manifest = json.loads(source_manifest_raw)
        if retained_mode:
            sys.path.insert(0, str(source))
        before = source_snapshot(source, source_manifest, expected_tree=args.source_tree)
        report["consumer_source_manifest_sha256"] = sha256(source_manifest_raw).hexdigest()
        report["source_before"] = before
        support = {p: file_hash(ROOT / p) for p in (
            "tools/qualify_hia_macos_arm64_scalar.py", "tools/macos_arm64_scalar_observer.c",
            "tools/macos_arm64_scalar_observer.S")}
        report["observer_source_before"] = support
        sys.path.insert(0, str(source))
        from hepta.clang_capture import run_bounded
        from hepta.hia_program import verify_program, execute_program
        if retained_mode:
            from tools.hia_arm64_scalar_subjects import RetainedScalarSubjects
            require("tools/hia_arm64_scalar_subjects.py" in source_manifest,
                    "consumer source binds strict retained-subject reader")
        elif mac:
            from hepta.hia_arm64_scalar import build_macos_arm64_scalar_object as build, emit_macos_arm64_scalar_object as emit
            require("hepta/hia_arm64_scalar.py" in source_manifest
                    and "hepta/hia_machine_aarch64_macho.py" in source_manifest, "manifest binds new hosted producer")
        elif linux_aarch64:
            from hepta.hia_program_aarch64_direct import (
                build_program_aarch64_direct as build, emit_program_aarch64_direct as emit)
            require(all(name in source_manifest for name in (
                "hepta/hia_program_aarch64_direct.py", "hepta/hia_machine_aarch64_direct.py",
                "hepta/hia_machine_aarch64_elf.py", "hepta/hia_native_aarch64_byte_abi.py")),
                "manifest binds the explicit hosted Linux AArch64 producer")
        else:
            from hepta.hia_program_native import build_program_machine as build, emit_program_machine as emit
        require(not any(k.startswith("HEPTA_HIA_") and k.endswith("_MANIFEST") and v
                        for k, v in os.environ.items()), "explicit hosted/reference selection only")
        frozen = fixture_files()
        require(set(p.name for p in args.fixtures.iterdir()) == set(frozen), "exact shared fixture inventory")
        for name, payload in frozen.items():
            require((args.fixtures / name).read_bytes() == payload, "exact frozen fixture bytes")
        report["fixture_sha256"] = {name: sha256(raw).hexdigest() for name, raw in frozen.items()}
        workload, texts, artifacts = fixtures(), [], {}
        if retained_mode:
            subjects = RetainedScalarSubjects(args.retained_subjects, args.retained_subjects_sha256,
                target="arm64-apple-macos13", consumer_source=source_manifest,
                workload=workload, fixtures=frozen)
            report["retained_subjects_before"] = subjects.check()
            remaining()
        report["builds"] = []
        for fixture in workload:
            raw = (args.fixtures / (fixture["name"] + ".core.json")).read_bytes()
            checked = verify_program(raw)
            for case in fixture["cases"]:
                result = execute_program(checked, fixture["name"], case["arguments"], max_steps=128)
                require(result["status"] == "returned" and result["values"] == [case["expected"]],
                        "independent current Core execution differs from modular reference")
            path = args.output / (fixture["name"] + ".o")
            if subjects is None:
                image = emit(checked)
                built = build(raw, path) if mac else build(raw, path, kind="object")
                require(path.read_bytes() == image.object_bytes, "public builder matches direct emitter bytes")
            else:
                image = subjects.object(fixture["name"])
                with path.open("xb") as stream:
                    stream.write(image.object_bytes)
                require(path.read_bytes() == image.object_bytes, "retained object copied without re-emission")
                built = image.receipt
            remaining()
            report["builds"].append(built)
            texts.append(image.text_bytes if mac else b"")
            artifacts[path.name] = file_hash(path)
            if mac:
                require(macho_function(path.read_bytes(), fixture["name"], len(image.text_bytes)) == image.text_bytes,
                        "exact object text extent")
        (args.output / "fixture.inc").write_text(_fixture_include(workload, texts))
        observer = args.output / "observer.c"
        observer.write_bytes((ROOT / "tools/macos_arm64_scalar_observer.c").read_bytes())
        assembly = args.output / "observer.S"
        assembly.write_bytes((ROOT / "tools/macos_arm64_scalar_observer.S").read_bytes())
        compiler = shutil.which("clang" if mac else "cc")
        require(compiler is not None, "ordinary pre-existing platform C compiler")
        compiler = str(Path(compiler).resolve())
        report["compiler_sha256"] = file_hash(compiler)
        if retained_mode:
            require(args.sdk_path.is_absolute() and args.sdk_path.is_dir(),
                    "explicit existing pre-observed Apple SDK")
            sdk = args.sdk_path.resolve(strict=True)
            report["sdk"] = {"path": str(sdk), "full_tree_hashed": False,
                             "scope": "pre-observed trusted platform SDK"}
        capture("compiler-version", [compiler, "--version"], 10)
        executable = args.output / "observer"
        command = [compiler, "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror"]
        if mac:
            command += ["-arch", "arm64", "-mmacosx-version-min=13.0", str(assembly)]
        if retained_mode:
            command += ["-isysroot", str(sdk)]
        command += [str(observer), *[str(args.output / name) for name in artifacts], "-o", str(executable)]
        capture("link-observer", command, 30)
        if mac:
            linked = executable.read_bytes()
            for fixture, code in zip(workload, texts):
                require(macho_function(linked, fixture["name"], len(code)) == code, "whole linked HIA text differs")
        artifacts.update({name: file_hash(args.output / name) for name in
                          ("fixture.inc", "observer.c", "observer.S", "observer")})
        report["artifact_before"] = artifacts
        output = capture("native-observer", [str(executable)], 20)
        report["observation"] = validate_observer(output, workload, texts, mac)
        report["source_after"] = source_snapshot(source, source_manifest, expected_tree=args.source_tree)
        report["observer_source_after"] = {p: file_hash(ROOT / p) for p in support}
        report["artifact_after"] = {name: file_hash(args.output / name) for name in artifacts}
        require(report["source_after"] == before and report["observer_source_after"] == support
                and report["artifact_after"] == artifacts and file_hash(compiler) == report["compiler_sha256"],
                "source, observer, compiler or artifact changed")
        require(all((args.fixtures / name).read_bytes() == raw for name, raw in frozen.items()),
                "shared fixture changed during qualification")
        require(args.source_manifest.read_bytes() == source_manifest_raw, "source manifest changed")
        if subjects is not None:
            report["retained_subjects_after"] = subjects.check()
            require(report["retained_subjects_after"] == report["retained_subjects_before"],
                    "retained inputs changed during target observation")
        remaining()
        report.update(status="PASS", source_files_stable=True,
                      mac_object_final_loaded_text_bound=mac,
                      linux_reference_functional_only=not mac,
                      proof_claim=False, whole_language_qualified=False)
    except BaseException as error:
        report.update(status="FAIL", error=type(error).__name__ + ": " + str(error))
        raise
    finally:
        save()
    print(json.dumps({key: report[key] for key in ("status", "mode", "observation")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
