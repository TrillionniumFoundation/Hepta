"""Read original Actions artifact bytes; never execute or rebuild target code."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import stat
import struct
import tarfile
import time
import traceback
import zipfile

RUN = 47636312293
JOB = 146040192745
ARTIFACT = 15987293474
WORKFLOW = "665e9989cfc567bf47c4c2abb143801481ab00dc"
SOURCE = "f1defcc186dbc44e87307be0b6e5a3b75ca95f68"
TREE = "4a79f9d6f0c80756d219b975eab9ee8634cedd8c"
DENOMINATORS = {"scenarios": 34, "positive_calls": 354, "trap_processes": 25, "negative_controls": 2}
ZIP_PIN = {"bytes": 2573998, "sha256": "05815f582cae0454abd88af2580051010f7231ddd68bc598f8e1fb89c83d2afb"}
TAR_PIN = {"bytes": 2650237, "sha256": "08f15f0cabe858539a1e9ccb290da2aa7b5a7b3580a55b019e050e3e36253dc1"}
PREPARED_PIN = {"bytes": 402600, "sha256": "b54612a745d6c370d277201674c53972cfa9e87a8967ca4660b3f169d56b39c0"}
MANIFEST_SHA = "a08f2a6e8970b9736c7180e5b2543fc869ca4102119704f3271aa6c4326c0ac2"
INVENTORY_SHA = "c3b2819470c6cf1f022eeeda3b0a41a772d4c4f4b7dedc00dbbb3b9b83a5fba6"
RUNTIME_EXPORTS = {"_start", "abort", "calloc", "free", "malloc", "memcpy", "memmove", "memset"}


def require(value, message):
    if not value:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pin(raw):
    return {"bytes": len(raw), "sha256": sha(raw)}


def strict(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate JSON key: " + key)
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def read(path):
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        before = os.fstat(stream.fileno())
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1, "input is not an ordinary single-link file")
        raw = stream.read()
        after = os.fstat(stream.fileno())
    fields = ("st_dev", "st_ino", "st_mode", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
    current = path.lstat()
    require(all(getattr(before, k) == getattr(after, k) == getattr(current, k) for k in fields), "input changed")
    require(len(raw) == before.st_size, "short input")
    return raw


def members(raw, prefix=""):
    result, modes, seen = {}, {}, set()
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:*") as archive:
        for item in archive:
            path = PurePosixPath(item.name)
            require(not path.is_absolute() and ".." not in path.parts and item.name not in seen,
                    "unsafe or duplicate tar member")
            require(item.isfile() or item.isdir(), "non-ordinary tar member")
            seen.add(item.name)
            if item.isfile():
                require(item.name.startswith(prefix), "tar prefix changed")
                name = item.name[len(prefix):]
                value = archive.extractfile(item).read()
                require(len(value) == item.size, "short tar member")
                result[name], modes[name] = value, item.mode
    return result, modes, len(seen)


def elf(raw, expected_type):
    require(raw[:7] == b"\x7fELF\x02\x01\x01" and len(raw) >= 64, "not ELF64 little endian")
    kind, machine, version, entry, phoff, shoff, flags, ehsize, phsize, phnum, shsize, shnum, shstr = struct.unpack_from("<HHIQQQIHHHHHH", raw, 16)
    require(kind == expected_type and machine == 183 and version == 1 and ehsize == 64, "wrong ELF target or type")
    require(shsize == 64 and shoff + shnum * shsize <= len(raw), "bad section table")
    sections = [struct.unpack_from("<IIQQQQIIQQ", raw, shoff + i * shsize) for i in range(shnum)]
    defined, undefined, functions = set(), set(), set()
    for section in sections:
        if section[1] != 2:
            continue
        require(section[9] == 24 and section[5] % 24 == 0 and section[6] < shnum, "bad symbol table")
        strings_header = sections[section[6]]
        strings = raw[strings_header[4]:strings_header[4] + strings_header[5]]
        require(section[4] + section[5] <= len(raw), "symbol bounds")
        for offset in range(section[4], section[4] + section[5], 24):
            name, info, other, index, value, size = struct.unpack_from("<IBBHQQ", raw, offset)
            if not name or not info >> 4:
                continue
            require(name < len(strings) and b"\0" in strings[name:], "bad symbol name")
            label = strings[name:].split(b"\0", 1)[0].decode()
            (defined if index else undefined).add(label)
            if index and info & 15 == 2:
                functions.add(label)
    require(defined, "no public definitions")
    if expected_type == 2:
        require(phsize == 56 and phoff + phnum * phsize <= len(raw), "bad program table")
        executable = []
        stack = []
        for i in range(phnum):
            ptype, pflags, offset, address, physical, filesz, memsz, align = struct.unpack_from("<IIQQQQQQ", raw, phoff + i * phsize)
            require(ptype not in (2, 3), "dynamic loader or dynamic section")
            require(offset + filesz <= len(raw) and filesz <= memsz, "program segment bounds")
            if ptype == 1:
                require(pflags & 3 != 3, "writable executable segment")
                if pflags & 1:
                    executable.append((address, address + memsz))
            if ptype == 0x6474E551:
                stack.append(pflags)
        require(any(a <= entry < b for a, b in executable), "entry outside executable load")
        require(len(stack) == 1 and not stack[0] & 1, "executable or missing GNU stack")
        require(not undefined, "unresolved final symbols")
    return {"defined": defined, "undefined": undefined, "functions": functions, "entry": entry}


def verify(root, output):
    started = time.monotonic_ns()
    raw_zip = read(root / "original-actions-artifact.zip")
    raw_tar = read(root / "original-hia-native-finite-consume.tar.gz")
    require(pin(raw_zip) == ZIP_PIN and pin(raw_tar) == TAR_PIN, "official archive pin")
    with zipfile.ZipFile(io.BytesIO(raw_zip)) as archive:
        require(archive.namelist() == ["hia-native-finite-consume.tar.gz"], "ZIP member set")
        require(archive.read(archive.namelist()[0]) == raw_tar, "ZIP/tar bytes differ")
    data, modes, count = members(raw_tar, "hia-native-finite-consume/")
    require(count == 1265 and len(data) == 1052 and sum(map(len, data.values())) == 11719267, "archive census")
    run = strict(read(root / "api-run.json"))
    jobs = strict(read(root / "api-jobs.json"))["jobs"]
    artifacts = strict(read(root / "api-artifacts.json"))["artifacts"]
    job = next(x for x in jobs if x["id"] == JOB)
    official = next(x for x in artifacts if x["id"] == ARTIFACT)
    require(run["id"] == RUN and run["run_attempt"] == 1 and run["head_sha"] == WORKFLOW
            and run["status"] == "completed" and run["conclusion"] == "success", "actual run terminal")
    require(job["run_id"] == RUN and job["head_sha"] == WORKFLOW and job["conclusion"] == "success"
            and job["status"] == "completed" and job["labels"] == ["ubuntu-24.04-arm"]
            and job["runner_name"] == "GitHub Actions 1000084111"
            and all(x["conclusion"] == "success" for x in job["steps"]), "actual job/runner/steps")
    require(official["workflow_run"]["id"] == RUN and official["workflow_run"]["head_sha"] == WORKFLOW
            and official["size_in_bytes"] == ZIP_PIN["bytes"]
            and official["digest"] == "sha256:" + ZIP_PIN["sha256"], "official artifact binding")
    workflow_raw = read(root / "original-workflow.yml")
    consumer_raw = read(root / "original-consumer.py")
    require(hashlib.sha1(b"blob " + str(len(workflow_raw)).encode() + b"\0" + workflow_raw).hexdigest()
            == "237dce0233051e76e20d4b50ee86a47affe2c2c1", "workflow Git blob")
    require(hashlib.sha1(b"blob " + str(len(consumer_raw)).encode() + b"\0" + consumer_raw).hexdigest()
            == "8d504d1f54b45a6a3617365aa25b272d7cae72ff", "consumer Git blob")
    before, after = data["whole-source-before.json"], data["whole-source-after.json"]
    require(before == after and sha(before) == INVENTORY_SHA, "whole source before/after")
    source = strict(before)
    require(len(source) == 8976 and sum(v["bytes"] for v in source.values()) == 591800546, "whole source census")
    require(canonical(source) == before, "whole source canonical bytes")
    for phase in ("before", "after"):
        receipt = strict(data["whole-source-" + phase + "-receipt.json"])
        require(receipt["phase"] == phase and receipt["files"] == 8976 and receipt["bytes"] == 591800546
                and receipt["source_commit"] == SOURCE and receipt["source_tree"] == TREE
                and receipt["canonical_sha256"] == INVENTORY_SHA, "whole source receipt")
    require({k: source["tools/qualify_hia_aarch64_native_finite.py"][k] for k in ("bytes", "sha256")}
            == pin(consumer_raw), "executed consumer source pin")
    require(pin(data["original-prepared.tar.xz"]) == PREPARED_PIN, "original producer archive")
    prepared, prepared_modes, prepared_count = members(data["original-prepared.tar.xz"])
    require(prepared_count == 414 and len(prepared) == 414 and sum(map(len, prepared.values())) == 5986055,
            "producer member census")
    require(all(data["prepared/" + k] == v and modes["prepared/" + k] == prepared_modes[k]
                for k, v in prepared.items()), "original producer bytes/modes changed")
    require({k[9:] for k in data if k.startswith("prepared/")} == set(prepared), "extra/missing prepared files")
    manifest_raw = prepared["MANIFEST.json"]
    require(sha(manifest_raw) == MANIFEST_SHA and data["native/admitted-prepared-manifest.json"] == manifest_raw,
            "admitted manifest pin")
    manifest = strict(manifest_raw)
    require(manifest["denominators"] == DENOMINATORS and len(manifest["payloads"]) == 412
            and set(prepared) - set(manifest["payloads"]) == {"MANIFEST.json", "REPORT.json"}, "manifest payload census")
    for name, expected in manifest["payloads"].items():
        require(pin(prepared[name]) == expected, "payload pin: " + name)
    require(sha(prepared["SCENARIOS.json"]) == manifest["original_scenarios_sha256"], "original scenario pin")
    require(prepared["source-inputs.json"] == data["native/source-inputs.json"]
            and sha(prepared["source-inputs.json"]) == manifest["source_inputs_sha256"], "source inputs binding")
    inputs = strict(prepared["source-inputs.json"])
    require(len(inputs) == 4028 and all(name in source and expected == {k: source[name][k] for k in ("bytes", "sha256")}
                                      for name, expected in inputs.items()), "entire 4028 source input projection")
    specs = strict(prepared["SCENARIOS.json"])
    report = strict(data["native/REPORT.json"])
    workflow = strict(data["WORKFLOW-RESULT.json"])
    require(report["passed"] is True and report["status"] == "finite-native-HIA-aarch64-pass"
            and report["native_linux_execution"] is True and report["core_codegen"] == "prepared-native-HIA"
            and report["source_inventory_equal"] is True and report["prepare_only"] is False, "native report state")
    require(report["denominators"] == manifest["denominators"] == workflow["denominators"] == DENOMINATORS,
            "complete denominator agreement")
    require(report["prepared_manifest_sha256"] == MANIFEST_SHA
            and report["source_inputs_sha256"] == manifest["source_inputs_sha256"], "native report input binding")
    require(report["budgets_seconds"] == {"execute": 25, "link": 45, "object": 30, "runtime_compile": 35}, "original budgets")
    require(report["host_before"] == report["host_after"], "actual host changed")
    host = report["host_before"]
    require(host["system"] == "Linux" and host["machine"] == "aarch64" and host["pointer_bytes"] == 8
            and host["byteorder"] == "little" and host["python_elf_machine"] == 183, "actual Linux ARM64 host")
    require(workflow["passed"] is True and workflow["source_commit"] == SOURCE and workflow["source_tree"] == TREE
            and workflow["workflow_commit"] == WORKFLOW and workflow["run_id"] == str(RUN)
            and workflow["run_attempt"] == "1" and workflow["runner_name"] == job["runner_name"]
            and workflow["runner_arch"] == "ARM64" and workflow["whole_source_before_after_equal"] is True,
            "workflow report binding")
    for key in ("hardware_attestation_claim", "physical_board_claim", "physical_device_execution",
                "installed_release_qualified", "ordinary_installed_package_qualified", "mcp_qualified",
                "loaded_machine_code_proved", "whole_backend_refinement_proved"):
        require(report[key] is False, "scope incorrectly enlarged: " + key)
    require(workflow["core_recompiled_on_target"] is False and workflow["installed_package_qualified"] is False
            and workflow["MCP_qualified"] is False and workflow["physical_board_attestation"] is False, "workflow scope")
    require(len(specs) == 34 and len(report["results"]) == 34
            and [s["name"] for s in specs] == [r["name"] for r in report["results"]], "ordered scenario set")
    derived_denominators = {"scenarios": len(specs), "positive_calls": sum(len(s["rows"]) for s in specs if s["expected_returncode"] == 0),
                           "trap_processes": sum(s["expected_returncode"] == 134 for s in specs),
                           "negative_controls": sum(s["expected_returncode"] not in (0, 134) for s in specs)}
    require(derived_denominators == DENOMINATORS, "recomputed original denominators")
    commands = report["commands"]
    require(len(commands) == 106 and [c["number"] for c in commands] == list(range(106)), "all original commands")
    command_files = set()
    by_label, outputs = {}, {}
    for command in commands:
        label, number = command["label"], command["number"]
        require(label not in by_label, "duplicate command label")
        by_label[label] = command
        prefix = f"native/commands/{number:04d}-{label}/"
        intent = strict(data[prefix + "INTENT.json"])
        result = strict(data[prefix + "RESULT.json"])
        require(result == command and intent == {key: command[key] for key in ("argv", "cwd", "stderr_limit", "stdout_limit", "timeout_seconds")},
                "raw command intent/result mismatch")
        require(command["complete"] is True and command["terminal_echild"] is True and command["capture_error"] is None
                and type(command["returncode"]) is int and 0 <= command["elapsed_ns"] < (command["timeout_seconds"] + 3) * 10**9,
                "command completion/custody")
        for stream in ("stdout", "stderr"):
            raw = data[prefix + stream]
            require(len(raw) == command[stream + "_bytes"] <= command[stream + "_limit"]
                    and sha(raw) == command[stream + "_sha256"], "raw command stream pin")
        outputs[label] = data[prefix + "stdout"]
        command_files.update(prefix + name for name in ("INTENT.json", "RESULT.json", "stdout", "stderr"))
    require({name for name in data if name.startswith("native/commands/")} == command_files, "extra/missing original command files")
    compiler, linker = report["tools"][0]["path"], report["tools"][1]["path"]
    require(by_label["compiler-target"]["argv"] == [compiler, "-dumpmachine"]
            and outputs["compiler-target"] == b"aarch64-linux-gnu\n", "actual compiler target")
    require(by_label["linker-version"]["argv"] == [linker, "--version"]
            and b"GNU ld" in outputs["linker-version"], "actual linker version")
    original_subtools = {
        "cc1": ("/usr/libexec/gcc/aarch64-linux-gnu/13/cc1", "/usr/libexec/gcc/aarch64-linux-gnu/13/cc1", 26761448,
                "64edfe466dd55c4216c006e9fa237af012e4974281dd4d11640aacfc3b3693af"),
        "as": ("as", "/usr/bin/aarch64-linux-gnu-as", 464304,
               "0a4b64d35e4e7a5498ce20c98b2eb8d9ff03e0734e2b822d19698e3e64f7a2df"),
    }
    for i, name in enumerate(("cc1", "as"), 2):
        require(by_label["compiler-" + name]["argv"] == [compiler, "-print-prog-name=" + name], "compiler subtool probe")
        emitted_name, resolved_path, size, digest = original_subtools[name]
        # GCC emitted the bare program name 'as'; the original Gate.tool resolved
        # that name through the original runner's PATH, then captured the file.
        # Do not pretend that this reader can resolve that departed runner's PATH.
        require(outputs["compiler-" + name].decode().strip() == emitted_name
                and report["tools"][i]["path"] == resolved_path
                and report["tools"][i]["bytes"] == size and report["tools"][i]["sha256"] == digest,
                "original subtool name and resolved identity")
    require(all(c["returncode"] == 0 and c["timeout_seconds"] == 10 for c in commands[:4]), "four original identity commands")
    case_rows, scenario_rows = [], []
    for index, (spec, result) in enumerate(zip(specs, report["results"])):
        name = spec["name"]
        require(strict(prepared[name + "/SCENARIO.json"]) == spec, "per-scenario document differs")
        require(strict(data["native/" + name + "/RESULT.json"]) == result, "per-scenario result differs")
        folder = report["output_directory"] + "/" + name
        for leaf in ("core.o", "runtime.c", "link.ld"):
            require(data["native/" + name + "/" + leaf] == prepared[name + "/" + leaf], "original prepared bytes differ: " + name + "/" + leaf)
        core, runtime, final = (data["native/" + name + "/" + leaf] for leaf in ("core.o", "runtime.o", "program.elf"))
        require(pin(core) == result["core_object"], "Core object pin")
        for raw, key, leaf in ((runtime, "runtime_object", "runtime.o"), (final, "final_elf", "program.elf")):
            require(pin(raw) == {k: result[key][k] for k in ("bytes", "sha256")} and result[key]["path"] == folder + "/" + leaf,
                    "retained product pin/path")
            require(result[key]["physical"]["st_nlink"] == 1 and result[key]["physical"]["st_size"] == len(raw), "original product identity")
        exports = {row["name"] for row in spec["rows"]}
        celf, relf, felf = elf(core, 1), elf(runtime, 1), elf(final, 2)
        require(celf["defined"] == exports and celf["undefined"] <= {"calloc", "free"}, "Core ABI")
        require(relf["defined"] == RUNTIME_EXPORTS and relf["undefined"] == exports, "finite caller ABI")
        require(felf["functions"] == set(result["elf_inventory"]["external_functions"])
                and felf["entry"] == result["elf_inventory"]["entrypoint"]
                and result["elf_inventory"]["no_unresolved_symbols"] is True, "final static ELF inventory")
        expected_cc = [compiler, "-x", "c", "-std=c11", "-ffreestanding", "-nostdinc", "-fno-builtin",
                       "-fno-stack-protector", "-fno-pie", "-fno-asynchronous-unwind-tables", "-fno-unwind-tables",
                       "-O2", "-Wall", "-Wextra", "-Werror", "-c", folder + "/runtime.c", "-o", folder + "/runtime.o"]
        expected_ld = [linker, "-m", "aarch64linux", "-static", "-z", "noexecstack", "-T", folder + "/link.ld",
                       folder + "/core.o", folder + "/runtime.o", "-o", folder + "/program.elf"]
        for offset, prefix, argv, timeout in ((0, "compile-", expected_cc, 35), (1, "link-", expected_ld, 45),
                                             (2, "execute-", [folder + "/program.elf"], 25)):
            command = commands[4 + index * 3 + offset]
            require(command["label"] == prefix + name and command["argv"] == argv and command["timeout_seconds"] == timeout,
                    "original compile/link/execute command changed")
            require(command["cwd"] == commands[0]["cwd"] and command["stderr_bytes"] == 0, "command cwd/stderr")
            if offset < 2:
                require(command["returncode"] == 0 and command["stdout_bytes"] == 0, "compile/link result")
        actual_code = by_label["execute-" + name]["returncode"]
        original_code = spec["expected_returncode"]
        expected_code = -5 if original_code == 134 else original_code
        require(actual_code == expected_code == result["returncode"] == result["expected_native_returncode"]
                and original_code == result["original_reference_returncode"] and result["native_observed"] is True,
                "original target exit")
        cases, counters = [], []
        for line in outputs["execute-" + name].decode("ascii").splitlines():
            fields = line.split()
            if len(fields) == 4 and fields[:2] == ["HIA_DIRECT_AARCH64", "case"]:
                cases.append([int(fields[2]), int(fields[3])])
            elif len(fields) == 6 and fields[:2] == ["HIA_AARCH64", "resources"]:
                counters.append(list(map(int, fields[2:])))
            else:
                raise ValueError("unrecognized original stdout")
        require(cases == result["observed_cases"] and counters == result["observed_counters"], "stdout/result values differ")
        expected_cases = [[i, int(row["expected"]) & ((1 << 64) - 1)] for i, row in enumerate(spec["rows"]) if "expected" in row]
        if original_code == 0:
            require(cases == expected_cases and counters == [spec["counters"]], "positive expected values/resources")
            case_rows.extend({"scenario": name, "case": i, "value": value, "expected": value} for i, value in cases)
        elif spec["leak_control"]:
            require(original_code == 38 and cases == expected_cases and counters == [[4, 0, 4, 1]], "leak negative specific cause")
        elif name == "wrong-sum-rejected":
            require(original_code == 11 and cases == [[0, 113]] and counters == [], "wrong sum negative specific cause")
        else:
            require(original_code == 134 and not cases and not counters and b"\x00\x00\x20\xd4" in core, "BRK trap specific result")
        scenario_rows.append({"scenario": name, "original_returncode": original_code, "actual_returncode": actual_code,
                              "positive_calls": len(cases) if original_code == 0 else 0, "core_sha256": sha(core),
                              "runtime_sha256": sha(runtime), "elf_sha256": sha(final), "stdout_sha256": sha(outputs["execute-" + name])})
    require(len(case_rows) == 354, "positive case CSV census")
    for filename, rows in (("scenarios.csv", scenario_rows), ("positive-cases.csv", case_rows)):
        with (output / filename).open("x", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    report_out = {"schema": "hia.aarch64.original-actions-independent-readback.v1", "passed": True,
                  "target_reexecuted": False, "target_recompiled": False, "run_id": RUN, "job_id": JOB,
                  "artifact_id": ARTIFACT, "workflow_commit": WORKFLOW, "source_commit": SOURCE, "source_tree": TREE,
                  "zip": ZIP_PIN, "tar": TAR_PIN, "target_report": pin(data["native/REPORT.json"]),
                  "denominators": derived_denominators, "commands_checked": len(commands), "raw_command_files_checked": len(command_files),
                  "prepared_files_checked": len(prepared), "manifest_payloads_checked": len(manifest["payloads"]),
                  "source_inputs_checked": len(inputs), "whole_source_files": len(source), "whole_source_bytes": 591800546,
                  "whole_source_canonical_sha256": INVENTORY_SHA, "whole_source_bytes_modes_equal": True,
                  "whole_source_cross_phase_inode_equality_claimed": False,
                  "all_34_core_objects_equal_original_prepared_bytes": True, "all_34_static_ELF_machine": 183,
                  "actual_native_elapsed_ns": report["elapsed_ns"], "actual_host": host,
                  "runner_name": job["runner_name"], "runner_labels": job["labels"],
                  "native_linux_execution": True, "named_physical_board": False, "installed_release_qualified": False,
                  "MCP_qualified": False, "LAN_qualified": False, "aarch64_host_compiler_qualified_by_this_run": False,
                  "actual_tools": report["tools"], "original_budgets_seconds": report["budgets_seconds"],
                  "independent_reader_elapsed_ns": time.monotonic_ns() - started,
                  "reader": pin(read(Path(__file__))), "workflow_source": pin(workflow_raw), "consumer_source": pin(consumer_raw)}
    (output / "REPORT.json").write_text(json.dumps(report_out, sort_keys=True, indent=2) + "\n")
    return report_out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(mode=0o700, exist_ok=False)
    try:
        result = verify(args.inputs, args.output)
        print(json.dumps({k: result[k] for k in ("passed", "run_id", "target_report", "denominators", "commands_checked", "reader")}, sort_keys=True))
    except BaseException as error:
        failed = {"passed": False, "scope": "independent artifact reader", "target_reexecuted": False,
                  "error": repr(error), "traceback": traceback.format_exc(), "reader": pin(read(Path(__file__)))}
        (args.output / "FAILURE.json").write_text(json.dumps(failed, sort_keys=True, indent=2) + "\n")
        raise


if __name__ == "__main__":
    main()
