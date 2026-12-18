"""Compile and compare both complete source-export policies as native programs.

This is a finite development component qualification. The retained 30-second
producer and 60-second export limits remain unchanged. It does not select a
default or replace the seven-stage or complete sixty-stage cold qualification.
"""
from __future__ import annotations
import argparse
import ast
import ctypes
import json
import os
from pathlib import Path
import resource
import shutil
import signal
import stat
import struct
import subprocess
import sys
import time
import traceback
from hashlib import sha256

from tools import generate_hia_cold_source_export as original
from tools import generate_hia_cold_source_export_batched_sync as generated
from tools import hia_cold_source_export_batched_sync as author
from tools import generate_hia_cold_qualification_driver as frame
from tools.qualify_hia_cold_driver_frame import (
    CurrentFrameCustody, CurrentFrameSeeds, FramePhysicalInputs,
    _frame_sealed, _frame_check_fd, pin)

ROOT = Path(__file__).resolve().parents[1]
COMPILES = (("cold_qualification_driver_packer.hepta", "v1"), ("seed_word_backend.hepta", "v1"),
            ("seed_backend_filter_packer.hepta", "v1"),
            ("cold_sha256_stream.hepta", "word"), ("seed_cold_endian_shift_backend.hepta", "v1"),
            ("cold_sha256_nonalias_rolling.hepta", "cold-endian-shift"),
            ("cold_sha256_alias_packer.hepta", "word"),
            ("seed_cold_bulk_word_backend.hepta", "v1"),
            ("old-driver.hepta", "cold-bulk-word"), ("new-driver.hepta", "cold-bulk-word"))
require = author.require


def reap_group(group, deadline):
    observed = []
    while True:
        try:
            pid, status = os.waitpid(-group, os.WNOHANG)
        except ChildProcessError:
            return observed
        if pid:
            observed.append({"pid": pid, "wait_status": status})
            continue
        require(time.monotonic() < deadline, "owned export group cleanup exceeded original three seconds")
        time.sleep(0.005)


def write(path, raw, executable=False):
    with path.open("xb") as stream:
        stream.write(raw)
    path.chmod(0o500 if executable else 0o400)
    require(path.read_bytes() == raw, "new complete file differs")
    return path


def packet(rows):
    return b"HIASXM01" + struct.pack("<3Q", len(rows), 1, 0) + b"".join(
        struct.pack("<2Q", len(name.encode()), len(raw)) + sha256(raw).digest() + name.encode()
        for name, raw in rows)


def directories(names):
    result = {""}
    for name in names:
        parts = name.split("/")
        result.update("/".join(parts[:i]) for i in range(1, len(parts)))
    return result


def tree_view(root):
    result = {}
    def visit(folder):
        for path in sorted(folder.iterdir()):
            info = path.lstat()
            row = {"mode": stat.S_IMODE(info.st_mode), "dev": info.st_dev, "ino": info.st_ino,
                   "nlink": info.st_nlink}
            relative = path.relative_to(root).as_posix()
            if stat.S_ISDIR(info.st_mode):
                row["kind"] = "directory"
                result[relative] = row
                visit(path)
            elif stat.S_ISREG(info.st_mode):
                row.update(kind="file", **pin(path.read_bytes()))
                result[relative] = row
            elif stat.S_ISLNK(info.st_mode):
                row.update(kind="symlink", target=os.readlink(path))
                result[relative] = row
            else:
                raise ValueError("unexpected special output file")
    visit(root)
    return result


def output_exact(run, rows):
    observed = tree_view(run)
    expected_dirs = {"source", "home", "tmp"} | {"source/" + n for n in directories(rows) if n}
    expected_files = {"source/" + name for name in rows}
    require(set(observed) == expected_dirs | expected_files, "complete export output domain differs")
    for name in expected_dirs:
        require(observed[name]["kind"] == "directory" and observed[name]["mode"] == 0o700,
                "export directory mode differs")
    for name, raw in rows.items():
        value = observed["source/" + name]
        require(value["kind"] == "file" and value["mode"] == 0o400 and value["nlink"] == 1
                and value["bytes"] == len(raw) and value["sha256"] == sha256(raw).hexdigest(),
                "complete exported file bytes or mode differ")
    return observed


def invoke(output, label, executable, source, run, manifest, count, mode, *, seeds, custody,
           expected, request_edit=None, manifest_sealed=True, alias=False, injected_sync=None,
           expect_no_writes=False, allow_timeout=False):
    folder = output / "cases" / label
    folder.mkdir(mode=0o700, parents=True, exist_ok=False)
    seeds.verify()
    tool, image, origin = seeds._artifact(executable)
    held = []
    before = tree_view(run)
    started = time.monotonic_ns()
    child = None
    row = {"label": label, "mode": mode, "expected_return": expected, "passed": False,
           "timeout_seconds": 60, "cleanup_seconds": 3, "artifact_origin": origin,
           "native_image": pin(image), "manifest": pin(manifest), "source_count": count,
           "source": str(source), "run": str(run), "injected_sync": injected_sync}
    try:
        src = os.open(source, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        dst = os.open(run, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        held += [src, dst]
        if manifest_sealed:
            man = _frame_sealed("source-manifest", manifest)
        else:
            man = os.memfd_create("unsealed-source-manifest", os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
            require(os.write(man, manifest) == len(manifest), "short controlled manifest write")
            os.lseek(man, 0, 0)
        held.append(man)
        request = b"HIASXQ01" + struct.pack("<7Q", mode, src, src if alias else dst, man,
                    len(manifest), count, 0) + sha256(manifest).digest() + bytes(32)
        if request_edit is not None:
            request = request_edit(request)
        req = _frame_sealed("source-export-request", request)
        exe = _frame_sealed("source-exporter", image, True)
        held += [req, exe]
        for name, raw in (("manifest.bin", manifest), ("request.bin", request)):
            path = write(folder / name, raw)
            custody.inputs.watch(path, raw)
        argv = ["/proc/self/fd/" + str(exe)]
        if injected_sync is not None:
            tracer = shutil.which("strace")
            require(tracer is not None, "original local strace required for explicit fsync-failure control")
            argv = [tracer, "-f", "-o", str(folder / "syscalls.txt"), "-e", "trace=fsync",
                    "-e", "inject=fsync:error=EIO:when=" + str(injected_sync), *argv]
        cpu0 = resource.getrusage(resource.RUSAGE_CHILDREN)
        started = time.monotonic_ns()
        child = subprocess.Popen(argv, stdin=req, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            pass_fds=tuple(held), start_new_session=True, env={"PATH": "", "LANG": "C", "LC_ALL": "C"})
        row["pid"] = child.pid
        row["executed_argv"] = argv
        timed_out = False
        try:
            stdout, stderr = child.communicate(timeout=60)
        except subprocess.TimeoutExpired:
            timed_out = True
            cleanup_start = time.monotonic_ns()
            cleanup_deadline = time.monotonic() + 3
            os.killpg(child.pid, signal.SIGKILL)
            stdout, stderr = child.communicate(timeout=max(0.001, cleanup_deadline-time.monotonic()))
            row["reaped_descendants"] = reap_group(child.pid, cleanup_deadline)
            row["cleanup_ns"] = time.monotonic_ns() - cleanup_start
        else:
            row["reaped_descendants"] = reap_group(child.pid, time.monotonic() + 3)
        row["owned_group_echild"] = True
        elapsed = time.monotonic_ns() - started
        cpu1 = resource.getrusage(resource.RUSAGE_CHILDREN)
        _frame_check_fd(exe, image, True)
        _frame_check_fd(req, request)
        if manifest_sealed:
            _frame_check_fd(man, manifest)
        for name, raw in (("stdout.bin", stdout), ("stderr.bin", stderr)):
            path = write(folder / name, raw)
            custody.inputs.watch(path, raw)
        if injected_sync is not None:
            trace = (folder / "syscalls.txt").read_bytes()
            require(trace.count(b"(INJECTED)") == 1 and b"EIO" in trace,
                    "actual declared fsync failure was not observed")
            custody.inputs.watch(folder / "syscalls.txt", trace)
            row["trace"] = pin(trace)
        after = tree_view(run)
        if expect_no_writes:
            require(after == before, "refused export modified output bytes, domain or physical identity")
        wanted = b"HIASXR01" + struct.pack("<3Q", mode, count, len(directories(
            name.removeprefix("source/") for name, item in after.items() if item["kind"] == "file" and name.startswith("source/")))) + sha256(manifest).digest() + struct.pack(
                "<8Q", 1, 1, 1, 1, 16384, 4095, 256, 67108864)
        correct = (not timed_out and child.returncode == expected and not stderr
                   and stdout == (wanted if expected == 0 else b""))
        row.update(returncode=child.returncode, elapsed_ns=elapsed, timed_out=timed_out,
                   child_user_seconds=cpu1.ru_utime-cpu0.ru_utime,
                   child_system_seconds=cpu1.ru_stime-cpu0.ru_stime,
                   stdout=pin(stdout), stderr=pin(stderr), stdout_hex=stdout.hex(),
                   output_before=before, output_after=after, passed=correct,
                   process_reaped=child.poll() is not None)
        require(correct or (allow_timeout and timed_out and stdout == b""),
                "actual complete exporter result differs: " + label)
        return row
    finally:
        if child is not None and child.poll() is None:
            cleanup_deadline = time.monotonic() + 3
            os.killpg(child.pid, signal.SIGKILL)
            child.communicate(timeout=max(0.001, cleanup_deadline-time.monotonic()))
            reap_group(child.pid, cleanup_deadline)
        for descriptor in reversed(held):
            os.close(descriptor)
        custody.check()
        seeds.verify()
        raw = (json.dumps(row, sort_keys=True, indent=2) + "\n").encode()
        path = write(folder / "invocation.json", raw)
        custody.inputs.watch(path, raw)


def qualify(bootstrap, output, expected_head, domain_source=None, domain_manifest=None, domain_json=None,
            baseline_image=None):
    require(sys.flags.optimize == 0, "native qualification assertions must remain active")
    libc = ctypes.CDLL(None, use_errno=True)
    require(libc.prctl(36, 1, 0, 0, 0) == 0, "owned export cleanup requires a real child subreaper")
    subreaper = ctypes.c_int()
    require(libc.prctl(37, ctypes.byref(subreaper), 0, 0, 0) == 0 and subreaper.value == 1,
            "actual child subreaper flag differs")
    output = Path(output).resolve()
    output.mkdir(mode=0o700, exist_ok=False)
    bootstrap = Path(bootstrap).resolve(strict=True)
    report = {"schema": "hia.source-export-batched-sync-native.v1", "passed": False,
              "profile": author.PROFILE, "whole_cold_qualified": False,
              "whole_native_delivery_qualified": False, "default_selected": False,
              "partial_copy_recovery_qualified": False, "products": {}, "cases": []}
    started = time.monotonic_ns()
    def git(*args):
        return subprocess.check_output(["git", "--no-replace-objects", "-C", str(ROOT), *args],
                                       timeout=30).decode().strip()
    require(git("rev-parse", "HEAD") == expected_head
            and not git("status", "--porcelain=v1", "--untracked-files=all"), "exact clean component Git source required")
    report["source"] = {"head": expected_head, "tree": git("rev-parse", "HEAD^{tree}")}
    paths = ["tools/qualify_hia_cold_source_export_batched_sync.py",
             "tools/generate_hia_cold_source_export_batched_sync.py",
             "tools/hia_cold_source_export_batched_sync.py", "tools/generate_hia_cold_source_export.py",
             "tools/generate_hia_cold_toolchain_build.py",
             "tools/hia_cold_qualification_driver_syscalls.S", generated.OUTPUT]
    paths += ["examples/hia_bootstrap/" + name + ".hepta" for name in
              ("cold_source_export", "cold_qualification_driver_packer", "cold_sha256_stream",
               "cold_sha256_nonalias_rolling", "cold_sha256_alias_packer", "seed_word_backend",
               "seed_cold_endian_shift_backend", "seed_cold_bulk_word_backend", "seed_backend_filter_packer")]
    custody = CurrentFrameCustody(ROOT, bootstrap, output, paths)
    seeds = CurrentFrameSeeds(ROOT, bootstrap, output / "construction", custody)
    def publish(name, raw, executable=False):
        path = write(output / name, raw, executable)
        seeds.record_product(path, raw, executable)
        report["products"][name] = pin(raw)
        return path
    def save():
        seeds.save()
        report["elapsed_ns"] = time.monotonic_ns() - started
        (output / "REPORT.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    def call(label, lane, source, run, manifest, count, mode, **kwargs):
        row = invoke(output, label + "-" + lane, drivers[lane], source, run, manifest, count, mode,
                     seeds=seeds, custody=custody, **kwargs)
        report["cases"].append(row)
        save()
        print("SOURCE_EXPORT_CASE", label, lane, row["passed"], row["elapsed_ns"], flush=True)
        return row
    try:
        current, relation = generated.rendered()
        old = custody.inputs.read(ROOT / "examples/hia_bootstrap/cold_source_export.hepta")
        require(current == custody.inputs.read(ROOT / generated.OUTPUT)
                and author.pin(old) == author.PARENT_HIA, "complete authored sources differ")
        operational = ast.parse(custody.inputs.read(ROOT / "tools/generate_hia_cold_toolchain_build.py"))
        selected = [ast.literal_eval(node.value) for node in operational.body
                    if isinstance(node, ast.Assign) and len(node.targets) == 1
                    and isinstance(node.targets[0], ast.Name) and node.targets[0].id == "OPERATIONAL_PROFILES"]
        require(len(selected) == 1 and selected[0]["cold_source_export"] == "v1",
                "retained ordinary exporter source requirements changed")
        stage = [node for node in operational.body if isinstance(node, ast.ClassDef) and node.name == "Stage"]
        method = [node for node in stage[0].body if isinstance(node, ast.FunctionDef)
                  and node.name == "operational_profile"] if len(stage) == 1 else []
        expected = ast.parse('''def operational_profile(self, role):
    profile = self.profile(role)
    expected = OPERATIONAL_PROFILES.get(role)
    if expected is None:
        return profile
    if profile != expected:
        raise ValueError("source requirements differ for fixed cold operational profile: " + role)
    return "cold-bulk-word"
''').body[0]
        require(len(method) == 1 and ast.dump(method[0]) == ast.dump(expected),
                "ordinary source requirements to emission profile relation changed")
        report["operational_profile_relation"] = {
            "requirements_profile": "v1", "emission_profile": "cold-bulk-word",
            "original_method_AST_preserved": True}
        report["source_relation"] = relation
        flat = seeds.compile(custody.inputs.read(ROOT / "examples/hia_bootstrap/cold_qualification_driver_packer.hepta"))
        packer = publish("driver-packer", seeds.invoke(seeds.output / "hia-seed-filter-pack",
            b"HIAFLT01" + struct.pack("<Q", len(flat)) + flat), True)
        fallback = seeds.compile(custody.inputs.read(ROOT / "examples/hia_bootstrap/cold_sha256_stream.hepta"), "word")
        fast = seeds.compile(custody.inputs.read(ROOT / "examples/hia_bootstrap/cold_sha256_nonalias_rolling.hepta"), "cold-endian-shift")
        sha_flat = seeds.compile(custody.inputs.read(ROOT / "examples/hia_bootstrap/cold_sha256_alias_packer.hepta"), "word")
        sha_packer = publish("sha-packer", seeds.invoke(seeds.output / "hia-seed-filter-pack",
            b"HIAFLT01" + struct.pack("<Q", len(sha_flat)) + sha_flat), True)
        sha = seeds.invoke(sha_packer, b"HIASHA01" + struct.pack("<2Q", len(fallback), len(fast)) + fallback + fast)
        publish("sha.flat", sha)
        drivers = {}
        for lane, raw in (("old", old), ("new", current)):
            source_path = publish(lane + "-driver.hepta", raw)
            flat = seeds.compile(raw, "cold-bulk-word", source_path=source_path)
            publish(lane + "-driver.flat", flat)
            image = seeds.invoke(packer, b"HIAQDP01" + struct.pack("<2Q", len(flat), len(sha)) + flat + sha)
            prefix, holes = frame.template()
            expected = bytearray(prefix + flat + sha)
            struct.pack_into("<Q", expected, 96, len(expected))
            struct.pack_into("<Q", expected, 104, len(expected))
            struct.pack_into("<I", expected, holes["policy_hole"], len(prefix) - holes["policy_hole"] - 4)
            struct.pack_into("<I", expected, holes["sha_hole"], len(prefix) + len(flat) - holes["sha_hole"] - 4)
            require(image == bytes(expected), "complete independent source-export pack reference differs")
            drivers[lane] = publish(lane + "-driver", image, True)
        require([(Path(row["source_path"]).name, row["profile"]) for row in seeds._compiles] == list(COMPILES)
                and len(seeds.calls) == 39, "complete 10-source/39-native producer domain differs")
        require({row[key] for row in seeds._compiles for key in ("assembly_call", "projector_call", "backend_call")}
                == {row["index"] for row in seeds.calls if row["input_kind"] in ("assembly", "projection", "backend")},
                "complete compile omitted or borrowed a producer invocation")
        seeds.verify()
        save()
        print("SOURCE_EXPORT_CONSTRUCTION_PASS", len(seeds.calls), flush=True)
        source = output / "fixture-source"
        source.mkdir(mode=0o700)
        rows = {}
        for index, size in enumerate((0, 1, 7, 31, 63, 64, 65, 4095, 4096, 16384, 65537)):
            name = ("nested/" if index % 2 else "") + ("%02d.hepta" % index)
            raw = (bytes(range(256)) * ((size + 255) // 256))[:size]
            path = source / name
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            write(path, raw)
            custody.inputs.watch(path, raw)
            rows[name] = raw
        rows = dict(sorted(rows.items()))
        manifest = packet(rows.items())
        manifests = {"valid": manifest, "source-hash": manifest[:48] + bytes(32) + manifest[80:],
                     "source-size": manifest[:40] + struct.pack("<Q", 1) + manifest[48:],
                     "unsorted": packet(tuple(reversed(tuple(rows.items())))),
                     "traversal": packet((("../escape.hepta", b""),))}
        for name, raw in manifests.items():
            custody.inputs.watch(write(output / ("fixture-" + name + ".hiasxm"), raw), raw)
        expected_labels = []
        for lane in ("old", "new"):
            run = output / ("valid-" + lane)
            run.mkdir(mode=0o700)
            for mode in (0, 1):
                name = "valid-mode" + str(mode)
                call(name, lane, source, run, manifest, len(rows), mode, expected=0, expect_no_writes=mode == 1)
                output_exact(run, rows)
                expected_labels.append(name + "-" + lane)
            call("occupied", lane, source, run, manifest, len(rows), 0, expected=74, expect_no_writes=True)
            expected_labels.append("occupied-" + lane)
            target = run / "source/nested/01.hepta"
            original_bytes = target.read_bytes()
            for kind in ("bytes", "mode", "extra", "symlink"):
                extra = run / "source/zz-extra.hepta"
                if kind == "bytes":
                    target.chmod(0o600); target.write_bytes(b"x"); target.chmod(0o400)
                elif kind == "mode":
                    target.chmod(0o600)
                elif kind == "extra":
                    write(extra, b"")
                else:
                    extra.symlink_to("nested/01.hepta")
                try:
                    call("audit-" + kind, lane, source, run, manifest, len(rows), 1,
                         expected=74 if kind == "symlink" else 65, expect_no_writes=True)
                    expected_labels.append("audit-" + kind + "-" + lane)
                finally:
                    if kind == "bytes":
                        target.chmod(0o600); target.write_bytes(original_bytes); target.chmod(0o400)
                    elif kind == "mode":
                        target.chmod(0o400)
                    else:
                        extra.unlink()
                output_exact(run, rows)
            refusal = (("invalid-mode", "valid", 2, {}, 65),
                       ("reserved", "valid", 0, {"request_edit": lambda b: b[:96]+b"x"+b[97:]}, 65),
                       ("request-digest", "valid", 0, {"request_edit": lambda b: b[:64]+bytes(32)+b[96:]}, 65),
                       ("unsealed", "valid", 0, {"manifest_sealed": False}, 65),
                       ("aliased", "valid", 0, {"alias": True}, 65),
                       ("source-hash", "source-hash", 0, {}, 65),
                       ("source-size", "source-size", 0, {}, 65),
                       ("unsorted", "unsorted", 0, {}, 65),
                       ("traversal", "traversal", 0, {}, 65))
            for name, selection, mode, kwargs, status in refusal:
                destination = output / (name + "-" + lane)
                destination.mkdir(mode=0o700)
                count = 1 if name == "traversal" else len(rows)
                call(name, lane, source, destination, manifests[selection], count, mode,
                     expected=status, expect_no_writes=name in ("invalid-mode", "reserved", "request-digest", "unsealed", "aliased"),
                     **kwargs)
                expected_labels.append(name + "-" + lane)
            for name, when in (("file-fsync-failure", 1), ("root-fsync-failure", len(rows)+len(directories(rows))+1)):
                destination = output / (name + "-" + lane)
                destination.mkdir(mode=0o700)
                call(name, lane, source, destination, manifest, len(rows), 0, expected=74, injected_sync=when)
                expected_labels.append(name + "-" + lane)
        require([row["label"] for row in report["cases"]] == expected_labels
                and len(expected_labels) == 36 and all(row["passed"] for row in report["cases"]),
                "complete original/candidate valid and refusal matrix differs")
        report["small_complete_comparison_passed"] = True
        report["comparison_calls"] = len(expected_labels)
        if domain_source is not None:
            domain = Path(domain_source).resolve(strict=True)
            packet_path = Path(domain_manifest).resolve(strict=True)
            json_path = Path(domain_json).resolve(strict=True)
            baseline_path = Path(baseline_image).resolve(strict=True)
            data = FramePhysicalInputs()
            manifest = data.watch(packet_path)
            domain_pins = json.loads(data.watch(json_path))
            require(type(domain_pins) is dict and 0 < len(domain_pins) <= 16384,
                    "complete explicit source manifest required")
            domain_rows = {}
            for name, digest in sorted(domain_pins.items()):
                require(type(name) is str and not name.startswith("/") and ".." not in Path(name).parts,
                        "source dataset path escaped")
                value = data.watch(domain / name)
                require(sha256(value).hexdigest() == digest, "complete source dataset byte binding differs")
                domain_rows[name] = value
            require(manifest == packet(domain_rows.items()), "binary and complete JSON source manifests differ")
            baseline = data.watch(baseline_path)
            require(baseline == custody.inputs.read(drivers["old"]),
                    "actual original native construction differs from explicit retained baseline")
            report["domain"] = {"source": str(domain), "manifest": pin(manifest),
                "members": len(domain_rows), "bytes": sum(map(len, domain_rows.values())),
                "baseline_image": {"path": str(baseline_path), **pin(baseline)},
                "pins": data.pins(), "native_calls": 0,
                "whole_cold_qualified": False, "new_copy_and_audit_passed": False}
            for lane in ("old", "new"):
                destination = output / ("complete-domain-" + lane)
                destination.mkdir(mode=0o700)
                data.check()
                row = call("complete-domain-mode0", lane, domain, destination, manifest, len(domain_rows), 0,
                           expected=0, allow_timeout=lane == "old")
                report["domain"]["native_calls"] += 1
                data.check()
                if row["timed_out"]:
                    require(lane == "old", "candidate exporter timed out")
                    report["domain"]["old_copy_timed_out"] = True
                    continue
                output_exact(destination, domain_rows)
                call("complete-domain-mode1", lane, domain, destination, manifest, len(domain_rows), 1,
                     expected=0, expect_no_writes=True)
                report["domain"]["native_calls"] += 1
                output_exact(destination, domain_rows)
                data.check()
                if lane == "new":
                    report["domain"]["new_copy_and_audit_passed"] = True
            require(report["domain"]["new_copy_and_audit_passed"], "complete current dataset candidate qualification absent")
            data.check()
        custody.check()
        seeds.verify()
        require(git("rev-parse", "HEAD") == expected_head
                and not git("status", "--porcelain=v1", "--untracked-files=all"), "component source changed")
        report.update(passed=True, compiler_invocations=len(seeds.calls),
                      export_invocations=len(report["cases"]), total_native_entries=len(seeds.calls)+len(report["cases"]),
                      per_compile_seconds=30, per_export_seconds=60, cleanup_seconds=3,
                      process_source_checks_complete=True)
        save()
        custody.check()
        seeds.verify()
        return report
    except BaseException:
        report.update(passed=False, error=traceback.format_exc())
        save()
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bootstrap", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--expected-head", required=True)
    for name in ("domain-source", "domain-manifest", "domain-json", "baseline-image"):
        parser.add_argument("--" + name, type=Path)
    args = parser.parse_args()
    optional = (args.domain_source, args.domain_manifest, args.domain_json, args.baseline_image)
    require(all(value is None for value in optional) or all(value is not None for value in optional),
            "complete explicit domain and retained native image must be selected together")
    result = qualify(args.bootstrap, args.output, args.expected_head, *optional)
    print(json.dumps({key: result[key] for key in ("passed", "compiler_invocations", "export_invocations",
          "total_native_entries", "whole_cold_qualified")}), flush=True)


if __name__ == "__main__":
    main()
