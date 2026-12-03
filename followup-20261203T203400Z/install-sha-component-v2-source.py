"""Private exact-D93 SHA literal construction and complete policy-frame comparison.

This observer retains all raw frames before asserting equality. It does not run
a release build, qualify an installed Worker, or replace the original parent.
"""
from __future__ import annotations
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import signal
import stat
import struct
import subprocess
import sys
import time
import traceback
import types
import zlib

D93 = "93dc38752bc4300664d57aee58086a7c6d92fda8"
D93_TREE = "7b48fe7bda828f7fc28f110ce84f04d6b3afcef3"
B3 = (641344, "acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9")
OBSERVER = (1107, "830b80e8b1acf852cb7cb103abe453cfdd800b34d6f992e5396769cb6c7f8e30")
PROFILE = (3464, "e1ca5eaf8dc0a30049ed6c82d8cb18871dafc90737550c4c0a18882504fda36f")
BUNDLE = (45885, "3dbcd6eedd048e18c2c5a4d165de70c8c561918d410b0720a7defbd44eb5bf8e")
OLD_POLICY = (194022, "720c7a0396c20a64f718f3f10743be93fc281d8d2dc2c1f020192b4a1426671d")
NEW_POLICY = (196664, "ec8856cbc29fe89069a6c80e7340535823059072cc98d892799f79d2b65660ca")
OLD_INSTALLER = (270112, "8cdc2c219a5b007cb238301adb508da517da952ee8969aa20e8155499f9941ba")
OWNER_GIT = "6f600ab75894859b9840c0311cc8891a67b6c53a"
GUARD = bytes.fromhex("91d34a68") * 8
WORK = 131072
CAPACITY = 1 << 20
MODULE = "release_collection_install_policy"


def need(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def pin(raw):
    return {"bytes": len(raw), "sha256": digest(raw),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def stamp(s):
    return [str(x) for x in (s.st_dev, s.st_ino, s.st_mode, s.st_uid,
                             s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns)]


def held(path, limit=16 << 20):
    path = Path(path)
    need(path.is_absolute() and ".." not in path.parts, "absolute ordinary input required")
    parents = []
    root = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    parents.append((None, "/", root, stamp(os.fstat(root))))
    leaf = None
    try:
        parent = root
        for name in path.parts[1:-1]:
            named = os.stat(name, dir_fd=parent, follow_symlinks=False)
            fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
                         dir_fd=parent)
            opened = os.fstat(fd)
            parents.append((parent, name, fd, stamp(opened)))
            need(stamp(named) == stamp(opened), "input parent changed while opening")
            parent = fd
        name = path.name
        before = os.stat(name, dir_fd=parent, follow_symlinks=False)
        leaf = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC,
                       dir_fd=parent)
        opened = os.fstat(leaf)
        need(stamp(before) == stamp(opened) and stat.S_ISREG(opened.st_mode)
             and opened.st_nlink == 1 and 0 <= opened.st_size <= limit,
             "input identity, link count, type or size differs")
        parts = []
        while True:
            chunk = os.read(leaf, 1 << 20)
            if not chunk:
                break
            parts.append(chunk)
            need(sum(map(len, parts)) <= limit, "input grew above its limit")
        raw = b"".join(parts)
        need(len(raw) == opened.st_size and stamp(os.fstat(leaf)) == stamp(opened)
             and stamp(os.stat(name, dir_fd=parent, follow_symlinks=False)) == stamp(opened),
             "input changed during its full read")
        return raw, {"path": str(path), **pin(raw), "stat": stamp(opened)}
    finally:
        try:
            for parent, name, fd, before in reversed(parents):
                need(stamp(os.fstat(fd)) == before, "held input directory changed")
                if parent is not None:
                    need(stamp(os.stat(name, dir_fd=parent, follow_symlinks=False)) == before,
                         "named input directory changed")
        finally:
            if leaf is not None:
                os.close(leaf)
            for _, _, fd, _ in reversed(parents):
                os.close(fd)


def exact(path, wanted):
    raw, row = held(path)
    need((len(raw), digest(raw)) == wanted, "fixed complete input pin differs: " + str(path))
    return raw, row


def write_new(path, raw, mode=0o600):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, mode)
    try:
        view = memoryview(raw)
        while view:
            n = os.write(fd, view)
            need(n > 0, "short private evidence write")
            view = view[n:]
        os.fchmod(fd, mode)
        os.fsync(fd)
    finally:
        os.close(fd)
    actual, row = held(Path(path).absolute())
    need(actual == raw, "private evidence full readback differs")
    return row


def wire(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def git_map(root):
    tree = subprocess.run(["git", "-C", str(root), "rev-parse", "--verify", D93 + "^{tree}"],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10, check=True)
    need(tree.stdout == (D93_TREE + "\n").encode() and not tree.stderr, "exact D93 Git tree differs")
    result = subprocess.run(["git", "-C", str(root), "ls-tree", "-rz", D93],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10, check=True)
    need(not result.stderr, "D93 tree inventory stderr")
    rows = {}
    for item in result.stdout.split(b"\0"):
        if not item:
            continue
        header, path = item.split(b"\t", 1)
        mode, kind, oid = header.decode().split(" ")
        name = path.decode("utf-8")
        need(kind == "blob" and mode in ("100644", "100755") and name not in rows,
             "D93 tree entry differs")
        rows[name] = {"mode": mode, "git_blob": oid}
    need(len(rows) == 8591, "D93 full tree count differs")
    return rows, pin(result.stdout)


def main(args):
    began = time.monotonic()
    deadline = began + 180
    root = Path(args.root)
    out = Path(args.output)
    need(root.is_absolute() and root.resolve(strict=True) == root, "source root is not direct")
    out.mkdir(mode=0o700, parents=False, exist_ok=False)
    calls = out / "calls"
    calls.mkdir(mode=0o700)
    records = out / "frames"
    records.mkdir(mode=0o700)
    report = {"schema": "hepta.hia.collection-sha-literal-native-component.v1",
              "passed": False, "scope": "independent exact-image construction and policy ABI",
              "whole_parent_qualified": False, "installation_qualified": False,
              "qualification_seconds": 180, "per_native_call_seconds": 20,
              "owner_cleanup_seconds": 3, "compilations": [], "packing": [],
              "frames": [], "benchmarks": [], "inputs_before": {}, "inputs_after": {}}
    progress = open(out / "progress.jsonl", "xb", buffering=0)

    def event(value):
        progress.write(wire(value))
        os.fsync(progress.fileno())

    def remaining():
        left = deadline - time.monotonic()
        need(left > 0, "original 180-second component deadline elapsed")
        return left

    def remember(key, path, wanted=None):
        raw, row = exact(path, wanted) if wanted else held(path)
        need(key not in report["inputs_before"], "duplicate captured input")
        report["inputs_before"][key] = row
        return raw

    try:
        b3_raw = remember("compiler", args.compiler, B3)
        native_observer = remember("native_observer", args.native_observer, OBSERVER)
        profile_raw = remember("literal_author", args.profile, PROFILE)
        bundle_raw = remember("candidate_bundle", args.bundle, BUNDLE)
        remember("component_observer", Path(__file__).absolute())
        source_map, map_pin = git_map(root)
        report["actual_d93_tree_inventory"] = map_pin
        bundle = json.loads(bundle_raw)
        for row in bundle["imported_sources"]:
            path = root / row["path"]
            raw = remember(row["path"], path)
            need(pin(raw) == {k: row[k] for k in ("bytes", "sha256", "git_blob")}
                 and source_map[row["path"]]["git_blob"] == pin(raw)["git_blob"],
                 "candidate source closure differs from D93")

        sys.path.insert(0, str(root))
        from hepta.hia_agent_assembly import render_assembly
        from hepta.hia_json_preflight_native import NativeHiaJsonImage
        from tools import generate_hia_release_collection_transport as transport
        from tools import generate_hia_release_collection_release as recipe
        from tools import qualify_hia_selfhost as qualification
        from tools import hia_selfhost_native_observer
        from tools import read_hia_cold_native_transport
        from hepta import hia_scalar_reference_native
        from tools.generate_hia_system_jobctl_request import document as original_document

        profile = types.ModuleType("captured_collection_sha_literal")
        profile.__file__ = str(args.profile)
        exec(compile(profile_raw, str(args.profile), "exec"), profile.__dict__)

        for module in tuple(sys.modules.values()):
            name = getattr(module, "__file__", None)
            if not isinstance(name, str):
                continue
            path = Path(name)
            if not path.is_relative_to(root):
                continue
            relative = str(path.relative_to(root))
            need(relative in source_map, "imported source is outside D93")
            if relative not in report["inputs_before"]:
                raw = remember(relative, path)
            else:
                raw, actual = held(path)
                need(actual == report["inputs_before"][relative], "earlier import source changed")
            need(pin(raw)["git_blob"] == source_map[relative]["git_blob"],
                 "imported source bytes are not exact D93: " + relative)

        policy_source = transport.installer_policy_source()
        original_source = render_assembly(original_document(policy_source, MODULE)).encode()
        candidate_source = render_assembly(profile.document(policy_source, MODULE)).encode()
        need((len(original_source), digest(original_source)) == OLD_POLICY, "baseline policy differs")
        need((len(candidate_source), digest(candidate_source)) == NEW_POLICY, "candidate policy differs")
        for name, generated in (("original-policy.hepta", original_source),
                                ("candidate-policy.hepta", candidate_source)):
            report[name] = write_new(out / name, generated, 0o400)
        source_paths = {
            "sha": "examples/hia_bootstrap/sha256_stream.hepta",
            "packer": "examples/hia_bootstrap/release_collection_install_packer.hepta",
            "adapter": "tools/hia_release_collection_install_syscalls.S",
            "baseline_policy": "examples/hia_bootstrap/release_collection_install_policy.hepta",
            "construction_author": "tools/generate_hia_cold_source_bootstrap.py"}
        sources = {}
        for label, relative in source_paths.items():
            if relative in report["inputs_before"]:
                raw, actual = held(root / relative)
                need(actual == report["inputs_before"][relative], "source changed")
            else:
                raw = remember(relative, root / relative)
            need(pin(raw)["git_blob"] == source_map[relative]["git_blob"], "native source differs from D93")
            sources[label] = raw
        expected_policy = sources["baseline_policy"]
        need(expected_policy == original_source, "physical baseline policy differs")
        qualification.NATIVE_OBSERVER = Path(args.native_observer)
        compiled = {}
        for label, source in (("policy-old", original_source), ("policy-new", candidate_source),
                              ("sha", sources["sha"]), ("packer", sources["packer"])):
            versions = []
            for fill in (0, 165):
                remaining()
                call = label + "-fill-" + str(fill)
                event({"phase": "compile", "call": call, "source": pin(source)})
                image, receipt = qualification.compile_stage(
                    calls, call, Path(args.compiler), source, workspace_fill=fill,
                    flat_observer=native_observer)
                image_raw, image_pin = held(image)
                report["compilations"].append({"call": call, "receipt": receipt, "image": image_pin})
                versions.append((image, image_raw))
            need(versions[0][1] == versions[1][1], "double native compilation differs: " + label)
            compiled[label] = versions[0]

        calls_map = (("policy_initial_hole", 0), ("policy_hole", 0), ("sha_hole", 1))
        prefix, offsets, adapter_digest = recipe.template(root, source_paths["adapter"], calls_map)
        need(adapter_digest == hashlib.sha256(sources["adapter"]).digest(), "adapter pin differs")
        for label in ("old", "new"):
            remaining()
            pieces = [compiled["policy-" + label][1], compiled["sha"][1]]
            request = b"HIAINS01" + struct.pack("<2Q", *map(len, pieces)) + b"".join(pieces)
            event({"phase": "pack", "call": label, "request": pin(request)})
            receipt, full_output = qualification.invoke(
                calls, "pack-" + label, compiled["packer"][0], request,
                flat_observer=native_observer)
            length = receipt.get("result_u64")
            need(receipt.get("status") == "returned" and receipt.get("abi_status") == 0
                 and type(length) is int and 0 < length <= CAPACITY
                 and receipt.get("core_u32") == length and len(full_output) == CAPACITY
                 and receipt.get("source_unchanged") is True
                 and receipt.get("input_sha256") == digest(request)
                 and receipt.get("artifact_sha256") == digest(compiled["packer"][1])
                 and receipt.get("output_sha256") == digest(full_output),
                 "native packer observation differs")
            actual = full_output[:length]
            expected = bytearray(prefix)
            total = len(prefix) + sum(map(len, pieces))
            struct.pack_into("<2Q", expected, 96, total, total)
            for name, target in calls_map:
                at = offsets[name]
                displacement = len(prefix) + sum(map(len, pieces[:target])) - at - 4
                need(0 <= displacement < 1 << 31, "adapter call displacement differs")
                struct.pack_into("<I", expected, at, displacement)
            expected = bytes(expected) + b"".join(pieces)
            raw_pin = write_new(out / ("installer-" + label + ".elf"), actual, 0o500)
            report["packing"].append({"label": label, "receipt": receipt,
                                      "actual": raw_pin, "expected": pin(expected)})
            need(actual == expected, "complete native packer and mechanical ELF differ")
            if label == "old":
                need((len(actual), digest(actual)) == OLD_INSTALLER,
                     "rebuilt complete installer is not the original retained actual image")

        # Each body is independent and compared through the actual six-word ABI.
        images = {}
        for label in ("old", "new"):
            raw = compiled["policy-" + label][1]
            image = NativeHiaJsonImage(raw, digest(raw))
            need(ctypes.string_at(image._image_address, len(raw)) == raw, "mapped policy bytes differ")
            images[label] = image
        libc = ctypes.CDLL(None, use_errno=True)
        need(libc.prctl(4, 0, 0, 0, 0) == 0 and libc.prctl(3, 0, 0, 0, 0) == 0,
             "component child dumpability control differs")

        def collection(volumes):
            volume_bytes = []
            members = []
            payload_total = 0
            for volume_index, entries in enumerate(volumes):
                body = bytearray(b"HIAREL02" if len(entries) > 256 else b"HIAREL01")
                body += struct.pack("<2Q", len(entries), 0)
                for name, payload, mode in entries:
                    name = name.encode("ascii")
                    body += struct.pack("<3Q", len(name), mode, len(payload)) + name
                    offset = len(body)
                    body += payload
                    members.append((name, mode, len(payload), volume_index, offset, digest(payload)))
                    payload_total += len(payload)
                volume_bytes.append(bytes(body))
            manifest_size = 64 + len(volumes) * 64 + sum(72 + len(m[0]) for m in members)
            total = manifest_size + sum(map(len, volume_bytes))
            out_wire = bytearray(b"HIASET01" + struct.pack(
                "<7Q", 1, len(volumes), len(members), manifest_size, total, payload_total, 0))
            start = manifest_size
            first = 0
            for body, entries in zip(volume_bytes, volumes):
                out_wire += struct.pack("<4Q", start, len(body), first, len(entries))
                out_wire += hashlib.sha256(body).digest()
                start += len(body)
                first += len(entries)
            for name, mode, size, volume, at, sha in members:
                out_wire += struct.pack("<5Q", len(name), mode, size, volume, at)
                out_wire += bytes.fromhex(sha) + name
            return bytes(out_wire) + b"".join(volume_bytes)

        cases = []
        for size in (0, 1, 55, 56, 63, 64, 65, 119, 120, 127, 128, 129, 4096, 65536):
            payload = bytes((i * 131 + 17) & 255 for i in range(size))
            cases.append(("payload-" + str(size), collection([[("a", payload, 256)]]), WORK, 0))
        cases.append(("two-volumes", collection([[("a", b"x" * 64, 320)],
                                                 [("b", b"y" * 65, 256)]]), WORK, 0))
        for count in (257, 384):
            entries = [("n%03d" % i, bytes([i & 255]), 256) for i in range(count)]
            cases.append(("members-" + str(count), collection([entries]), WORK, 0))
        base = collection([[("a", b"payload" * 13, 256)]])
        for name, offset in (("bad-volume-hash", 96), ("bad-member-hash", 128 + 40),
                             ("bad-member-body", len(base) - 1)):
            changed = bytearray(base)
            changed[offset] ^= 1
            cases.append((name, bytes(changed), WORK, 16))
        for name, offset, value in (("bad-version", 8, 2), ("bad-count", 24, 0),
                                    ("bad-length", 40, len(base) + 1),
                                    ("bad-volume-extent", 72, (1 << 64) - 1),
                                    ("bad-member-extent", 128 + 16, (1 << 64) - 1)):
            changed = bytearray(base)
            struct.pack_into("<Q", changed, offset, value)
            cases.append((name, bytes(changed), WORK, 16))
        cases += [("trailing", base + b"x", WORK, 16), ("truncated", base[:-1], WORK, 16),
                  ("short-header", b"HIASET01", WORK, 16), ("short-work", base, WORK - 1, 16),
                  ("duplicate-name", collection([[("a", b"x", 256), ("a", b"y", 256)]]), WORK, 16),
                  ("unordered-name", collection([[("b", b"x", 256), ("a", b"y", 256)]]), WORK, 16),
                  ("bad-mode", collection([[("a", b"x", 384)]]), WORK, 16)]
        legacy = b"HIAREL01" + struct.pack("<2Q", 1, 0) + struct.pack("<3Q", 1, 256, 3) + b"aabc"
        cases.append(("unchanged-legacy", legacy, WORK, 0))
        before_output = b"\xa5" * 4096
        before_work = bytes((i * 73 + 19) & 255 for i in range(WORK))
        before_work = struct.pack("<Q", 2) + before_work[8:]

        def call_frame(label, name, source, work_size):
            remaining()
            image = images[label]
            raws = (source, before_output, before_work[:work_size])
            buffers = [ctypes.create_string_buffer(GUARD + value + GUARD, len(value) + 64)
                       for value in raws]
            arguments = []
            for buffer, value in zip(buffers, raws):
                arguments += [ctypes.byref(buffer, 32), len(value)]
            expected_types = [ctypes.c_void_p, ctypes.c_uint64] * 3
            need(len(image._entry.argtypes) == 6
                 and all(a is b for a, b in zip(image._entry.argtypes, expected_types))
                 and image._entry.restype is ctypes.c_uint64
                 and not getattr(image._entry, "errcheck", None), "ABI declaration changed")
            event({"phase": "policy-call", "label": label, "name": name, "input": pin(source)})
            start_wall, start_cpu = time.perf_counter_ns(), time.process_time_ns()
            signal.setitimer(signal.ITIMER_REAL, min(20, remaining()))
            try:
                status = int(image._entry(*arguments))
            finally:
                signal.setitimer(signal.ITIMER_REAL, 0)
            wall, cpu = time.perf_counter_ns() - start_wall, time.process_time_ns() - start_cpu
            after = tuple(buffer.raw for buffer in buffers)
            frame = struct.pack("<4Q", status, *map(len, after)) + b"".join(after)
            filename = str(len(report["frames"])) + "-" + label + ".frame.zlib"
            stored = zlib.compress(frame, 1)
            artifact = write_new(records / filename, stored)
            row = {"name": name, "image": label, "status": status, "wall_ns": str(wall),
                   "process_cpu_ns": str(cpu), "full_frame": pin(frame), "stored_frame": artifact,
                   "all_canaries": all(value[:32] == GUARD and value[-32:] == GUARD for value in after),
                   "readonly_source_equal": after[0][32:-32] == source,
                   "output_unchanged": after[1][32:-32] == before_output,
                   "input": pin(source), "reported_work_bytes": work_size}
            report["frames"].append(row)
            need(row["all_canaries"] and row["readonly_source_equal"] and row["output_unchanged"],
                 "actual complete frame has a side effect outside policy workspace")
            return frame, row

        for name, source, work_size, expected in cases:
            write_new(records / (name + ".input.zlib"), zlib.compress(source, 1))
            old, old_row = call_frame("old", name, source, work_size)
            new, new_row = call_frame("new", name, source, work_size)
            need(old == new and old_row["status"] == expected and new_row["status"] == expected,
                 "complete policy ABI or original rejection differs: " + name)
        benchmark_source = collection([[("large", bytes(range(256)) * 4096, 256)]])
        write_new(records / "benchmark.input.zlib", zlib.compress(benchmark_source, 1))
        reference = None
        for round_index in range(2):
            for slot, label in enumerate(("old", "new", "new", "old")):
                frame, row = call_frame(label, "ABBA-%d-%d" % (round_index, slot),
                                        benchmark_source, WORK)
                if reference is None:
                    reference = frame
                need(frame == reference and row["status"] == 0, "benchmark complete frame differs")
                report["benchmarks"].append(row)
        report["case_count"] = len(cases)
        report["native_construction_calls"] = len(report["compilations"]) + len(report["packing"])
        report["policy_calls"] = len(report["frames"])
        report["full_state_bytes_per_policy_call"] = WORK
        report["benchmark_scope"] = "same-process policy ABI; two ABBA blocks; no original installation timing claim"
        for label, image in images.items():
            need(ctypes.string_at(image._image_address, len(compiled["policy-" + label][1]))
                 == compiled["policy-" + label][1], "mapped executable changed")
        for key, before in report["inputs_before"].items():
            _, after = held(Path(before["path"]))
            report["inputs_after"][key] = after
            need(before == after, "full input bytes or eight-field identity changed: " + key)
        for module in tuple(sys.modules.values()):
            name = getattr(module, "__file__", None)
            if isinstance(name, str) and Path(name).is_relative_to(root):
                need(str(Path(name).relative_to(root)) in report["inputs_before"],
                     "late imported source was not captured before native work")
        remaining()
        report["passed"] = True
    except BaseException:
        report["error"] = traceback.format_exc()
        raise
    finally:
        report["seconds"] = time.monotonic() - began
        report["passed"] = bool(report["passed"] and report["seconds"] < 180)
        progress.close()
        raw = wire(report)
        write_new(out / "report.json", raw)
        print(json.dumps({"passed": report["passed"], "seconds": report["seconds"],
                          "report": pin(raw), "scope": report["scope"]}, sort_keys=True), flush=True)
        if time.monotonic() > deadline:
            write_new(out / "late-output-HOLD.json", wire({"passed": False, "reason": "late output"}))
            raise SystemExit(1)


def cli():
    parser = argparse.ArgumentParser()
    for name in ("root", "compiler", "native-observer", "profile", "bundle", "output"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--supervise", action="store_true")
    parser.add_argument("--expected-self-sha256", required=True)
    args = parser.parse_args()
    self_raw, _ = held(Path(__file__).absolute())
    need(digest(self_raw) == args.expected_self_sha256, "component source self pin differs")
    if args.supervise:
        owner_raw, owner_pin = held(args.root / "tools/hia_selfhost_process_owner.py")
        need(owner_pin["git_blob"] == OWNER_GIT, "fixed original process owner differs")
        owner = types.ModuleType("captured_collection_component_owner")
        owner.__file__ = str(args.root / "tools/hia_selfhost_process_owner.py")
        exec(compile(owner_raw, owner.__file__, "exec"), owner.__dict__)
        command = [sys.executable, "-B", str(Path(__file__).absolute()),
                   "--expected-self-sha256", args.expected_self_sha256]
        for name in ("root", "compiler", "native_observer", "profile", "bundle", "output"):
            command += ["--" + name.replace("_", "-"), str(getattr(args, name))]
        destination = args.output.parent / (args.output.name + ".owner.json")
        result = owner.run_owned(
            command, cwd=str(args.output.parent),
            env={"PATH": "/usr/local/bin:/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1",
                 "PYTHONPATH": str(args.root), "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8"},
            stdout_path=Path(str(destination) + ".child.stdout"),
            stderr_path=Path(str(destination) + ".child.stderr"),
            receipt_path=destination, qualification_seconds=180, cleanup_seconds=3)
        print(json.dumps(result, sort_keys=True), flush=True)
        raise SystemExit(0 if result.get("status") == "OWNED_PROCESS_COMPLETED"
                         and result.get("returncode") == 0 and result.get("cleanup", {}).get("complete") else 1)
    main(args)


if __name__ == "__main__":
    cli()
