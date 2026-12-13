"""Post-execution review of retained Mac originals using only the stdlib.

This does not invoke a compiler, linker, HIA implementation, solver or observer.
Its integer interpreter and Mach-O reader inspect the previously completed run.
It cannot retrospectively become a pre-execution gate.
"""
from __future__ import annotations
from datetime import datetime, timezone
from hashlib import sha1, sha256
import json
import os
from pathlib import Path, PurePosixPath
import stat
import struct
import sys
import zipfile

ROOT = Path("/private/tmp/hia-7e9761-root-20261213-38b4")
SOURCE = ROOT / "Hepta"
BUNDLE = ROOT / "bundle"
CONSUMER = ROOT / "mac-retained-v1"
OUT = ROOT / "mac-independent-review-v1"
HEAD = "7e9761f656f1ebb271f60927faa6514afbc70fcd"
TREE = "79ab2458cdaed38d9da9e82bf6454c5ec4ad0eca"
SOURCE_SHA = "8a506f5d2108a843afa6788193c693533672c3ee07e9d951a66c76363ccd2b81"
BUNDLE_SHA = "910b2106bb72eaaa2fed52b891b527ae2648d01f1c264c1acf25514483cd44a7"
SUMMARY_SHA = "567e833100c1f56c8b9ae18e48dd7477d93751c4c53fbc4104853dfca639288f"
NAMES = tuple(f"hia_portable_{kind}_{suffix}" for kind in ("u8", "u32", "u64")
              for suffix in ("added", "multiplied", "subtracted")) + (
                  "hia_portable_six_u64", "hia_portable_constant_u64")


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def digest(data):
    return sha256(data).hexdigest()


def raw(path):
    path = Path(path).absolute()
    require(path.resolve(strict=True) == path, f"symlink traversal: {path}")
    metadata = path.lstat()
    require(stat.S_ISREG(metadata.st_mode) and metadata.st_nlink == 1,
            f"not an independent regular file: {path}")
    return path.read_bytes()


def checked(path, expected):
    data = raw(path)
    require(digest(data) == expected, f"SHA256 changed: {path}")
    return data


def save(path, value):
    data = (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()
    with path.open("xb") as stream:
        stream.write(data)
    return {"bytes": len(data), "sha256": digest(data)}


def subject_bytes(reference):
    name = PurePosixPath(reference["path"])
    require(not name.is_absolute() and str(name) == reference["path"]
            and all(part not in ("", ".", "..") for part in name.parts), "invalid retained path")
    data = checked(BUNDLE.joinpath(*name.parts), reference["sha256"])
    require(len(data) == reference["bytes"], "retained size changed")
    return data


def git_tree(entries):
    nodes = {}
    for name, item in entries.items():
        parts = PurePosixPath(name).parts
        current = nodes
        for part in parts[:-1]:
            current = current.setdefault(part, {})
        require(parts[-1] not in current, "duplicate source path")
        current[parts[-1]] = item
    def directory(node):
        data = bytearray()
        for name, item in sorted(node.items(), key=lambda pair:
                                 (pair[0] + ("/" if isinstance(pair[1], dict) else "")).encode()):
            mode, identity = ("40000", directory(item)) if isinstance(item, dict) else item
            data += mode.encode() + b" " + name.encode() + b"\0" + identity
        return sha1(b"tree " + str(len(data)).encode() + b"\0" + data).digest()
    return directory(nodes).hex()


def current_source(manifest):
    actual_names = set()
    for directory, subdirs, names in os.walk(SOURCE):
        if Path(directory) == SOURCE:
            subdirs[:] = [name for name in subdirs if name != ".git"]
        require(not any((Path(directory) / name).is_symlink() for name in subdirs),
                "symlink source directory")
        actual_names.update((Path(directory) / name).relative_to(SOURCE).as_posix() for name in names)
    require(actual_names == set(manifest) and len(manifest) == 3250, "complete source inventory differs")
    identities, tree_entries = {}, {}
    for name in sorted(manifest):
        path = SOURCE / name
        data = checked(path, manifest[name])
        identities[name] = digest(data)
        tree_entries[name] = ("100755" if path.stat().st_mode & 0o111 else "100644",
                              sha1(b"blob " + str(len(data)).encode() + b"\0" + data).digest())
    require(git_tree(tree_entries) == TREE, "actual complete Git source tree differs")
    return identities


def evaluate(core, arguments):
    require(core["schema"] == "hepta.hia.program.v8" and len(core["functions"]) == 1,
            "independent interpreter requires this exact scalar Core subset")
    function = core["functions"][0]
    require(function["effects"] == [] and len(function["blocks"]) == 1
            and len(arguments) == len(function["params"]) and len(function["returns"]) == 1,
            "unsupported finite fixture shape")
    block = function["blocks"][0]
    require(block["id"] == function["entry"] and block["params"] == function["params"],
            "fixture entry or parameters differ")
    values = {}
    for parameter, value in zip(function["params"], arguments):
        require(parameter["type"] in ("u8", "u32", "u64") and type(value) is int,
                "unsupported argument")
        bits = int(parameter["type"][1:])
        require(0 <= value < 1 << bits, "argument outside logical unsigned type")
        values[parameter["name"]] = value
    for operation in block["ops"]:
        require(len(operation["out"]) == 1, "unsupported instruction result count")
        output = operation["out"][0]
        require(output["type"] in ("u8", "u32", "u64") and output["name"] not in values,
                "unsupported unsigned SSA output")
        modulus = 1 << int(output["type"][1:])
        args = operation["args"]
        if operation["op"] == "const":
            require(args == [] and set(operation["attrs"]) == {"value"}, "constant shape differs")
            value = operation["attrs"]["value"]
            require(type(value) is int and 0 <= value < modulus, "constant outside declared type")
        else:
            require(len(args) == 2 and operation["attrs"] == {}, "binary instruction shape differs")
            left, right = (values[name] for name in args)
            if operation["op"] == "int.add.wrap":
                value = left + right
            elif operation["op"] == "int.sub.wrap":
                value = left - right
            elif operation["op"] == "int.mul.wrap":
                value = left * right
            else:
                raise RuntimeError("instruction outside independent finite interpreter")
        values[output["name"]] = value % modulus
    require(block["term"]["op"] == "ret" and len(block["term"]["values"]) == 1,
            "unsupported fixture terminator")
    result = values[block["term"]["values"][0]]
    require(0 <= result < (1 << int(function["returns"][0][1:])), "return width differs")
    return result


def macho(data):
    require(len(data) >= 32, "short Mach-O")
    magic, cpu, subtype, filetype, count, command_bytes, flags, reserved = struct.unpack_from("<8I", data)
    require(magic == 0xfeedfacf and cpu == 0x0100000c and filetype in (1, 2),
            "expected AArch64 object or executable Mach-O")
    end = 32 + command_bytes
    require(end <= len(data), "load commands exceed file")
    cursor, sections, segments, symtab = 32, [], [], None
    for _ in range(count):
        require(cursor + 8 <= end, "short load command")
        command, size = struct.unpack_from("<II", data, cursor)
        require(size >= 8 and cursor + size <= end, "load command extent differs")
        if command == 0x19:
            require(size >= 72, "short 64-bit segment")
            segment = struct.unpack_from("<II16s4Q4I", data, cursor)
            segment_name = segment[2].split(b"\0", 1)[0]
            require(72 + 80 * segment[9] <= size, "sections exceed load command")
            segments.append({"name": segment_name, "vmaddr": segment[3], "vmsize": segment[4],
                             "fileoff": segment[5], "filesize": segment[6]})
            for index in range(segment[9]):
                section = struct.unpack_from("<16s16s2Q8I", data, cursor + 72 + index * 80)
                sections.append({"section": section[0].split(b"\0", 1)[0],
                                 "segment": section[1].split(b"\0", 1)[0],
                                 "address": section[2], "bytes": section[3], "offset": section[4]})
        elif command == 2:
            require(size == 24 and symtab is None, "ambiguous symbol table")
            symtab = struct.unpack_from("<4I", data, cursor + 8)
        cursor += size
    require(cursor == end and symtab is not None, "incomplete Mach-O load commands or missing symbols")
    symbol_offset, symbol_count, string_offset, string_bytes = symtab
    require(symbol_offset + symbol_count * 16 <= len(data)
            and string_offset + string_bytes <= len(data), "symbol/string extent exceeds file")
    strings, symbols = data[string_offset:string_offset + string_bytes], []
    for index in range(symbol_count):
        name_at, kind, section, description, value = struct.unpack_from("<IBBHQ", data, symbol_offset + 16 * index)
        require(name_at < len(strings), "symbol name outside table")
        tail = strings.find(b"\0", name_at)
        require(tail >= name_at, "unterminated symbol name")
        if kind & 0xe0 == 0 and kind & 0x0e == 0x0e:
            require(0 < section <= len(sections), "defined symbol outside section list")
            symbols.append({"name": strings[name_at:tail], "section": section - 1,
                            "address": value, "external": bool(kind & 1)})
    return {"data": data, "filetype": filetype, "sections": sections,
            "segments": segments, "symbols": symbols}


def function_extent(parsed, name, size=None):
    matches = [symbol for symbol in parsed["symbols"]
               if symbol["name"] == ("_" + name).encode() and symbol["external"]]
    require(len(matches) == 1, "function must have one exact external definition")
    symbol = matches[0]
    section = parsed["sections"][symbol["section"]]
    require(section["section"] == b"__text" and section["segment"] == b"__TEXT",
            "function is not in __TEXT,__text")
    start = symbol["address"]
    end = section["address"] + section["bytes"]
    require(section["address"] <= start < end, "symbol outside text")
    successors = [other["address"] for other in parsed["symbols"]
                  if other["section"] == symbol["section"] and start < other["address"] < end]
    boundary = min(successors, default=end)
    if size is None:
        require(parsed["filetype"] == 1 and start == section["address"]
                and boundary == end, "object function does not own complete text")
        size = section["bytes"]
    require(size > 0 and start + size <= boundary, "complete function overlaps next symbol or text boundary")
    offset = section["offset"] + start - section["address"]
    require(offset + size <= len(parsed["data"]), "function bytes exceed file")
    return parsed["data"][offset:offset + size], {
        "symbol_address": start, "file_offset": offset, "bytes": size,
        "symbol_interval_end": boundary, "available_symbol_interval_bytes": boundary - start}


def main():
    OUT.mkdir(mode=0o700)
    review = {"schema": "hepta.audit.retained-mac-independent-postreview.v1", "status": "STARTED",
              "source": HEAD, "tree": TREE, "original_job": "1a26f3a34e0-10ced-135d3",
              "source_manifest_sha256": SOURCE_SHA, "retained_manifest_sha256": BUNDLE_SHA,
              "original_summary_sha256": SUMMARY_SHA,
              "post_execution_review": True, "pre_execution_gate_claimed": False,
              "native_calls_by_review": 0, "solver_calls_by_review": 0,
              "compiler_or_linker_invoked_by_review": False,
              "independent_evaluator": "stdlib unsigned modular SSA const/add/sub/mul",
              "checks": {}, "programs": []}
    try:
        report = json.loads(checked(CONSUMER / "summary.json", SUMMARY_SHA))
        observation = json.loads(raw(ROOT / "mac-original-terminal-observation.json"))
        status = observation["status"]
        require(status["state"] == "succeeded" and status["exit_code"] == 0
                and status["output_complete"] is True and status["timed_out"] is False,
                "original external consumer terminal did not succeed")
        require(json.loads(observation["stdout"])["status"] == "PASS" and observation["stderr"] == "",
                "original consumer stdout/stderr differs")
        require(report["status"] == "PASS" and report["whole_timeout_seconds"] == 90
                and report["wall_seconds"] < 90, "original whole budget did not pass")
        require([row["label"] for row in report["commands"]]
                == ["compiler-version", "link-observer", "native-observer"], "original command inventory differs")
        for command in report["commands"]:
            require(command["returncode"] == 0 and command["status"] == "COMPLETED"
                    and command["wall_seconds"] <= command["effective_timeout_seconds"],
                    "original subcommand deadline/terminal failed")
            for stream in ("stdout", "stderr"):
                data = checked(CONSUMER / (command["label"] + "." + stream), command[stream + "_sha256"])
                require(len(data) == command[stream + "_retained_bytes"], "original command log size changed")
        manifest_raw = checked(ROOT / "SOURCE_SHA256.json", SOURCE_SHA)
        manifest = json.loads(manifest_raw)
        before = current_source(manifest)
        require(report["consumer_source_manifest_sha256"] == SOURCE_SHA
                and report["source_before"] == report["source_after"]
                and report["source_before"]["files"] == manifest
                and report["source_before"]["git_tree"] == TREE
                and report["source_before"]["sha256"] == digest((json.dumps(manifest, sort_keys=True, separators=(",", ":")) + "\n").encode()),
                "original complete source custody differs")
        require(report["observer_source_before"] == report["observer_source_after"], "observer source custody differs")
        for path, identity in report["observer_source_before"].items():
            checked(SOURCE / path, identity)
        require(raw(CONSUMER / "observer.c") == raw(SOURCE / "tools/macos_arm64_scalar_observer.c")
                and raw(CONSUMER / "observer.S") == raw(SOURCE / "tools/macos_arm64_scalar_observer.S"),
                "compiled observer sources differ from frozen source")
        require(report["artifact_before"] == report["artifact_after"], "original artifact custody differs")
        for name, identity in report["artifact_before"].items():
            checked(CONSUMER / name, identity)
        require(report["retained_subjects_before"] == report["retained_subjects_after"]
                and report["retained_subjects_before"]["manifest_sha256"] == BUNDLE_SHA
                and report["retained_subjects_before"]["objects_checked"] == 22
                and report["retained_subjects_before"]["retained_files"] == 210,
                "original retained-subject custody differs")
        bundle = json.loads(checked(BUNDLE / "subjects-manifest.json", BUNDLE_SHA))
        require(bundle["producer_source"]["commit"] == HEAD and bundle["producer_source"]["tree"] == TREE,
                "producer source differs")
        subjects = [item for item in bundle["subjects"] if item["target"] == "arm64-apple-macos13"]
        require([item["name"] for item in subjects] == list(NAMES), "complete ordered eleven-program inventory differs")
        proof_inventory = json.loads(raw(ROOT / "supplied-object-proofs-v1/bundle-after.json"))
        actual_bundle = {p.relative_to(BUNDLE).as_posix(): {"bytes": len(raw(p)), "sha256": digest(raw(p))}
                         for p in sorted(BUNDLE.rglob("*")) if p.is_file()}
        require(actual_bundle == proof_inventory and len(actual_bundle) == 210,
                "complete retained input inventory changed")
        linked = macho(raw(CONSUMER / "observer"))
        require(linked["filetype"] == 2, "final observer is not MH_EXECUTE")
        text_segments = [segment for segment in linked["segments"] if segment["name"] == b"__TEXT"]
        require(len(text_segments) == 1, "final text segment ambiguous")
        preferred_base = text_segments[0]["vmaddr"]
        lines = raw(CONSUMER / "native-observer.stdout").decode("ascii").splitlines()
        cases, texts, mappings = [], {}, {}
        for line in lines:
            words = line.split()
            if words[0] == "case":
                require(len(words) == 19, "case record field count differs")
                cases.append(words)
            elif words[0] == "text":
                require(len(words) == 4, "text record field count differs")
                key = (int(words[1]), words[2]); require(key not in texts, "duplicate loaded text")
                texts[key] = bytes.fromhex(words[3])
            elif words[0] == "mapping":
                require(len(words) == 9, "mapping record field count differs")
                key = (int(words[1]), words[2]); require(key not in mappings, "duplicate mapping")
                mappings[key] = tuple(map(int, words[3:]))
            else:
                raise RuntimeError("unparsed native observer output")
        require(len(cases) == 868 and len(texts) == 22 and len(mappings) == 22,
                "complete native observation inventory differs")
        case_index = 0
        for index, subject in enumerate(subjects):
            core_bytes, case_bytes = subject_bytes(subject["canonical_core"]), subject_bytes(subject["cases"])
            core, inputs = json.loads(core_bytes), json.loads(case_bytes)
            require(json.loads(subject_bytes(subject["raw_core"])) == core, "canonical and original fixture Core differ")
            require(report["fixture_sha256"][subject["name"] + ".cases.json"] == subject["cases"]["sha256"]
                    and report["fixture_sha256"][subject["name"] + ".core.json"] == subject["raw_core"]["sha256"],
                    "original fixture inventory differs")
            original_object = subject_bytes(subject["object"])
            require(raw(CONSUMER / (subject["name"] + ".o")) == original_object,
                    "target object is not the retained producer bytes")
            object_text, object_extent = function_extent(macho(original_object), subject["name"])
            linked_text, linked_extent = function_extent(linked, subject["name"], len(object_text))
            require(object_text == linked_text == texts[(index, "before")] == texts[(index, "after")],
                    "object, final function or loaded text bytes differ")
            require(mappings[(index, "before")] == mappings[(index, "after")], "actual mapping changed")
            function, base, region, size, protection, maximum = mappings[(index, "before")]
            require(base > 0 and function == base + linked_extent["symbol_address"] - preferred_base
                    and 0 <= region <= function < (1 << 64) and size > 0
                    and function + len(object_text) <= region + size <= (1 << 64)
                    and protection == 5 and maximum & 5 == 5,
                    "actual symbol address or RX mapping differs")
            if subject["name"].startswith("hia_portable_u8_"):
                require([item["arguments"] for item in inputs] == [[value] for value in range(256)],
                        "complete u8 coverage differs")
            for item in inputs:
                value = evaluate(core, item["arguments"])
                words = cases[case_index]
                require(words[:2] == ["case", str(case_index)], "native case order differs")
                numbers = [int(word, 16) for word in words[2:]]
                require(value == item["expected"] == numbers[0] == numbers[1],
                        "independent Core, declared expected, normalized result or full X0 differs")
                require(numbers[2] == numbers[3] and numbers[2] % 16 == 0
                        and numbers[4:15] == [0x13579bdf24680000 + register for register in range(19, 30)]
                        and numbers[15] == numbers[16], "observed integer ABI differs")
                case_index += 1
            review["programs"].append({"name": subject["name"], "cases": len(inputs),
                "canonical_core_sha256": subject["canonical_core"]["sha256"],
                "cases_sha256": subject["cases"]["sha256"], "object_sha256": subject["object"]["sha256"],
                "text_sha256": digest(object_text), "object_extent": object_extent,
                "linked_extent": linked_extent, "actual_mapping_before_after": list(mappings[(index, "before")])})
        require(case_index == 868 and current_source(manifest) == before, "postreview source changed")
        require({name: digest(raw(CONSUMER / name)) for name in report["artifact_after"]}
                == report["artifact_after"], "artifacts changed during postreview")
        require({name: digest(raw(SOURCE / name)) for name in report["observer_source_after"]}
                == report["observer_source_after"], "observer sources changed during postreview")
        require({p.relative_to(BUNDLE).as_posix(): {"bytes": len(raw(p)), "sha256": digest(raw(p))}
                 for p in sorted(BUNDLE.rglob("*")) if p.is_file()} == actual_bundle,
                "retained bundle changed during postreview")
        require(digest(raw(CONSUMER / "summary.json")) == SUMMARY_SHA, "original summary changed during review")
        review.update(status="PASS", cases=868, source_files=3250, retained_files=210,
                      original_wall_seconds=report["wall_seconds"], original_whole_budget_seconds=90)
        review["checks"] = {name: True for name in (
            "original_success_terminal_and_original_deadlines", "complete_source_and_git_tree",
            "observer_and_artifact_before_after", "retained_bundle_before_after",
            "independent_modular_Core_all_868", "all_full_X0_results", "all_saved_x19_x29_sentinels",
            "all_x18_unchanged", "all_SP_restored_and_aligned", "object_final_loaded_text_exact",
            "actual_final_symbol_runtime_addresses", "actual_RX_5_mappings_before_after_identical")}
    except Exception as error:
        review.update(status="FAIL", error={"type": type(error).__name__, "message": str(error)})
    review["completed_utc"] = datetime.now(timezone.utc).isoformat()
    review_pin = save(OUT / "ROOT_MAC_REVIEW.json", review)
    if review["status"] != "PASS":
        print(json.dumps({"status": "FAIL", "review": review_pin, "error": review["error"]}), flush=True)
        return 1
    public = {"schema": "hepta.audit.retained-mac-platform-summary.v1", "status": "PASS",
              "source": HEAD, "tree": TREE, "original_job": review["original_job"],
              "source_manifest_sha256": SOURCE_SHA, "retained_manifest_sha256": BUNDLE_SHA,
              "original_summary_sha256": SUMMARY_SHA, "independent_review": review_pin,
              "programs": 11, "calls": 868, "source_files": 3250, "retained_files": 210,
              "object_production_on_target": False, "target_objects_reemitted": False,
              "all_expected_and_full_X0": True, "x18_preserved": True, "x19_x29_preserved": True,
              "SP_restored_aligned": True, "object_final_loaded_bytes_equal": True,
              "RX_mapping_observed": True, "RX_mapping_protection": 5,
              "mapping_before_after_equal": True,
              "post_execution_review": True, "postreview_is_pre_execution_gate": False,
              "whole_ABI_formally_proved": False, "fp_simd_observed": False,
              "whole_language_or_release_qualified": False, "benchmark_or_performance_claim": False,
              "SDK_full_tree_hashed": False, "native_calls_by_review": 0,
              "original_whole_budget_seconds": 90, "original_wall_seconds": review["original_wall_seconds"],
              "checks": review["checks"]}
    save(OUT / "PUBLIC_MAC_SUMMARY.json", public)
    archive_members = {"original/" + p.name: p for p in sorted(CONSUMER.iterdir()) if p.is_file()}
    archive_members.update({"review/" + p.name: p for p in sorted(OUT.iterdir()) if p.is_file()})
    archive_members.update({"inputs/source-manifest.json": ROOT / "SOURCE_SHA256.json",
                            "inputs/subjects-manifest.json": BUNDLE / "subjects-manifest.json",
                            "observer/consumer-readiness-v1.json": ROOT / "consumer-readiness-v1.json",
                            "observer/original-terminal-observation.json": ROOT / "mac-original-terminal-observation.json",
                            "review/review_mac_originals_7e.py": Path(__file__).absolute()})
    inventory = {name: {"bytes": len(raw(path)), "sha256": digest(raw(path))}
                 for name, path in archive_members.items()}
    archive = ROOT / "mac-retained-original-v1.zip"
    with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as zipped:
        for name, path in archive_members.items():
            info = zipfile.ZipInfo(name); info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o600) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            zipped.writestr(info, raw(path), compresslevel=1)
    with zipfile.ZipFile(archive) as zipped:
        require(zipped.testzip() is None and set(zipped.namelist()) == set(inventory), "archive inventory/CRC differs")
        for name, identity in inventory.items():
            data = zipped.read(name)
            require(len(data) == identity["bytes"] and digest(data) == identity["sha256"], "archive bytes differ")
    receipt = {"schema": "hepta.audit.retained-mac-original-archive.v1", "archive": str(archive),
               "bytes": len(raw(archive)), "sha256": digest(raw(archive)), "files": len(inventory),
               "inventory": inventory, "source": HEAD, "tree": TREE,
               "original_summary_sha256": SUMMARY_SHA, "root_review": review_pin,
               "original_job": review["original_job"], "native_execution_repeated": False,
               "inherited_environment_requests_included": False}
    save(ROOT / "MAC_ORIGINAL_ARCHIVE.json", receipt)
    print(json.dumps({key: value for key, value in receipt.items() if key != "inventory"}, sort_keys=True), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
