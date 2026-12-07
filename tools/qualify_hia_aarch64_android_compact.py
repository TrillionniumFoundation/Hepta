"""Execute compact one-MiB HIA self-bootstrap on physical Android.

This controller is standard-library-only. It transports pinned bytes, records
real adb shell exit statuses, observes complete outputs, and compares them. It
does not compile HIA or produce a runnable successor. Every successor compiler,
packer, and application ELF is emitted by a native HIA process on the device.
No installed service or full-language/cold qualification is implied.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shlex
import stat
import struct
import subprocess
import sys
import time
import traceback
import uuid

ROOT = Path(__file__).resolve().parents[1]
IMAGE_BYTES = 1 << 20
PACK_BYTES = IMAGE_BYTES + 32
# Original host4 negative input bytes remain retained and are never executable.
RETAINED_TEST_INPUT_BYTES = (4 << 20) + 1
PACK_MAGIC = b"HIAACM01"
PAYLOAD_NAMES = {"C0.flat", "C0.elf", "P0.flat", "P0.elf", "compiler.hepta",
                 "compiler-changed.hepta", "packer.hepta", "transform.hepta"}
SOURCE_BYTES = 1 << 20
METADATA_BYTES = 16 << 20
# Closed domain, deliberately repeated without importing any compiler module.
# The builder must capture every one; a self-reported subset is rejected.
SOURCE_FILES = {
    'examples/hia_bootstrap/selfhost_aarch64_compact.hepta',
    'examples/hia_bootstrap/flat_cli_aarch64_compact_packer.hepta',
    'examples/hia_bootstrap/selfhost.hepta',
    'tools/generate_hia_flat_cli_aarch64_compact.py',
    'tools/build_hia_aarch64_compact_selfbootstrap.py',
    'tools/qualify_hia_aarch64_android_compact.py',
    'tools/hia_aarch64_compact_profile.py',
    'tools/generate_hia_selfhost_aarch64_compact.py',
    'tools/hia_selfhost_aarch64_compact_codegen.py',
    'tools/qualify_hia_selfhost.py',
    'tools/hia_selfhost_child.py',
    'tools/generate_hia_selfhost.py',
    'tools/generate_hia_selfhost_aarch64.py',
    'tools/hia_selfhost_aarch64_codegen.py',
    'tools/hia_selfhost_aarch64_shared_call.py',
    'docs/HIA_SELFHOST_CORE_SUPPORT.json',
}
EXPECTED_PROFILE = {
    "schema": "hepta.hia.aarch64-compact-1m-construction.v1", "source_bytes": SOURCE_BYTES,
    "workspace_bytes": SOURCE_BYTES, "image_bytes": IMAGE_BYTES, "output_bytes": IMAGE_BYTES,
    "packing_bytes": PACK_BYTES, "native_cpu_seconds": 10, "invocation_wall_seconds": 20,
    "core_instructions": 8192, "core_blocks": 1536, "core_functions": 128,
    "original_one_mib_profile_qualified": False,
}
EXPECTED_EXECUTION_PROFILE = {
    "schema": "hepta.hia.aarch64-compact-linux-native-limits.v1", "cpu_seconds": 10,
    "address_bytes": 256 << 20, "stack_bytes": 8 << 20, "file_bytes": 16 << 20,
    "descriptor_count": 32, "core_dumpable": False,
    "enforcement": "freestanding prlimit64 set-and-readback before mmap or input",
    "wall_seconds": 20, "wall_owner": "external bounded process owner",
}


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def emit(path, raw):
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    return pin(raw)


def admit_pin(value):
    return (type(value) is dict and set(value) == {"bytes", "sha256"}
            and type(value["bytes"]) is int and value["bytes"] >= 0
            and type(value["sha256"]) is str
            and re.fullmatch("[0-9a-f]{64}", value["sha256"]) is not None)


def read_bounded(path, maximum):
    """Open an unchanged regular file without following links or blocking on FIFO."""
    path = Path(path)
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size > maximum:
        raise ValueError("bounded single-link regular file required: " + str(path))
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        opened = os.fstat(fd)
        identity = lambda s: (s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
        if identity(opened) != identity(before):
            raise ValueError("input changed before its bounded read: " + str(path))
        with os.fdopen(fd, "rb", closefd=False) as stream:
            raw = stream.read(maximum + 1)
        if len(raw) > maximum or len(raw) != opened.st_size or identity(os.fstat(fd)) != identity(opened):
            raise ValueError("input changed during its bounded read: " + str(path))
    finally:
        os.close(fd)
    if identity(path.lstat()) != identity(opened):
        raise ValueError("input path changed during its bounded read: " + str(path))
    return raw


def assert_bounded_payload(seed, payload):
    if type(payload) is not dict or set(payload) != PAYLOAD_NAMES:
        raise ValueError("closed physical target payload domain required")
    inputs = {}
    for name, value in payload.items():
        limit = SOURCE_BYTES if name.endswith(".hepta") else IMAGE_BYTES
        if not admit_pin(value) or not 0 < value["bytes"] <= limit:
            raise ValueError("payload extent outside the declared profile: " + name)
        raw = read_bounded(seed / "payload" / name, limit)
        if pin(raw) != value or name.endswith(".flat") and len(raw) % 4:
            raise ValueError("complete aligned target input bytes differ: " + name)
        inputs[name] = raw
    return inputs


def assert_manifest_domain(manifest):
    if (type(manifest) is not dict
            or set(manifest) != {"schema", "payload", "source_manifest", "profile", "execution_profile"}
            or manifest["schema"] != "hepta.hia.aarch64-compact-selfbootstrap-seeds.v1"
            or type(manifest["source_manifest"]) is not dict
            or set(manifest["source_manifest"]) != SOURCE_FILES
            or any(not admit_pin(value) for value in manifest["source_manifest"].values())
            or canonical(manifest["profile"]) != canonical(EXPECTED_PROFILE)
            or canonical(manifest["execution_profile"]) != canonical(EXPECTED_EXECUTION_PROFILE)):
        raise ValueError("complete source domain and exact retained resource profile required")


def source_identity():
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT, timeout=15, text=True).strip()
    identity = {"commit": git("rev-parse", "HEAD"), "tree": git("rev-parse", "HEAD^{tree}"),
                "worktree_clean": not git("status", "--porcelain", "--untracked-files=all")}
    if not identity["worktree_clean"] or Path(git("rev-parse", "--show-toplevel")).resolve() != ROOT:
        raise ValueError("target qualification requires the complete clean source checkout")
    return identity


def frame(raw):
    return struct.pack("<4Q", int.from_bytes(PACK_MAGIC, "little"), len(raw), 0, 2) + raw


class Observer:
    def __init__(self, args, report):
        self.args, self.report = args, report
        self.output = args.output.resolve()
        self.output.mkdir(mode=0o700)
        (self.output / "commands").mkdir(mode=0o700)
        (self.output / "artifacts").mkdir(mode=0o700)
        self.adb = str(args.adb.resolve(strict=True))
        self.adb_before = read_bounded(Path(self.adb), METADATA_BYTES)
        self.controller_before = read_bounded(Path(__file__), SOURCE_BYTES)
        self.device = "/data/local/tmp/hia-a64-selfbootstrap-" + uuid.uuid4().hex
        self.nonce = uuid.uuid4().hex.encode() + b"\n"
        self.device_created = False
        self.started = time.monotonic()
        self.files = {}

    def command(self, label, argv, *, expected=0, timeout=30):
        if time.monotonic() - self.started > 600:
            raise TimeoutError("original whole physical-target work envelope exhausted")
        index = len(self.report["commands"])
        stem = self.output / "commands" / (f"{index:03d}-" + label)
        start = time.monotonic_ns()
        record = {"label": label, "argv": argv, "timeout_seconds": timeout,
                  "started_unix_ns": time.time_ns(), "automatic_retries": 0}
        self.report["commands"].append(record)
        try:
            process = subprocess.run(argv, capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired as error:
            stdout, stderr = error.stdout or b"", error.stderr or b""
            record.update(state="controller_timeout", exit_code=None)
            self.report["unknown_effect"] = True
        else:
            stdout, stderr = process.stdout, process.stderr
            record.update(state="returned", exit_code=process.returncode)
        record.update(elapsed_ns=time.monotonic_ns() - start,
                      stdout=emit(stem.with_suffix(".stdout"), stdout),
                      stderr=emit(stem.with_suffix(".stderr"), stderr))
        emit(stem.with_suffix(".json"), canonical(record))
        if record["exit_code"] != expected:
            raise RuntimeError({"physical_command_failed": record, "expected": expected,
                                "stderr_tail": stderr[-2048:].decode(errors="replace")})
        return stdout

    def shell(self, label, words, *, expected=0):
        return self.command(label, [self.adb, "-s", self.args.serial, "shell", "-T",
                                   shlex.join(words)], expected=expected)

    def script(self, label, script, *, expected=0):
        return self.command(label, [self.adb, "-s", self.args.serial, "shell", "-T", script],
                            expected=expected)

    def push(self, name, raw, *, executable=False):
        if not re.fullmatch("[A-Za-z0-9][A-Za-z0-9_.-]{0,95}", name) or name in self.files:
            raise ValueError("new private target filename required")
        local = self.output / "artifacts" / name
        emit(local, raw)
        remote = self.device + "/" + name
        self.command("push-" + name, [self.adb, "-s", self.args.serial, "push", str(local), remote])
        self.shell("mode-" + name, ["chmod", "500" if executable else "400", remote])
        self.check_remote(name, raw)
        self.files[name] = pin(raw)
        return remote

    def check_remote(self, name, raw):
        answer = self.shell("sha-" + name, ["sha256sum", self.device + "/" + name]).decode("ascii")
        if answer.split()[0] != sha256(raw).hexdigest():
            raise ValueError("target file differs from complete retained bytes: " + name)

    def pull(self, name):
        if not re.fullmatch("[A-Za-z0-9][A-Za-z0-9_.-]{0,95}", name) or name in self.files:
            raise ValueError("new target output name required")
        local = self.output / "artifacts" / name
        if local.exists():
            raise ValueError("retained output already exists")
        self.command("pull-" + name,
                     [self.adb, "-s", self.args.serial, "pull", self.device + "/" + name, str(local)])
        raw = read_bounded(local, IMAGE_BYTES)
        self.check_remote(name, raw)
        self.files[name] = pin(raw)
        return raw

    def run(self, label, executable, input_name, *, output_name, expected=0, arguments=()):
        if any(not re.fullmatch("[A-Za-z0-9][A-Za-z0-9_.-]{0,95}", name)
               for name in (label, executable, input_name, output_name)):
            raise ValueError("private native invocation names required")
        if executable not in self.files or input_name not in self.files:
            raise ValueError("native input must already be completely observed")
        error_name = output_name + ".stderr"
        if output_name in self.files or error_name in self.files:
            raise ValueError("native output cannot replace a retained artifact")
        command = shlex.join(["/system/bin/toybox", "timeout", "-s", "KILL", "20",
                              self.device + "/" + executable, *arguments])
        command += " < " + shlex.quote(self.device + "/" + input_name)
        command += " > " + shlex.quote(self.device + "/" + output_name)
        command += " 2> " + shlex.quote(self.device + "/" + error_name)
        # exec-out has an observed false-success exit-status behavior on this
        # device. shell -T is the retained, negatively controlled transport.
        self.script("native-" + label, "set -C; " + command, expected=expected)
        raw, stderr = self.pull(output_name), self.pull(error_name)
        if stderr:
            raise ValueError("native image wrote unexpected stderr")
        if expected and raw:
            raise ValueError("rejected native invocation exposed output bytes")
        record = {"label": label, "native_target_execution": True,
                  "executable": executable, "executable_pin": self.files[executable],
                  "input": input_name, "input_pin": self.files[input_name],
                  "output": output_name, "output_pin": pin(raw), "exit_code": expected,
                  "wall_seconds": 20, "controller_timeout_seconds": 30,
                  "host_codegen_used": False, "automatic_retries": 0}
        self.report["native_invocations"].append(record)
        print(json.dumps({"native_phase": label, "exit": expected, "bytes": len(raw)}), flush=True)
        return raw

    def inspect(self, executable, flat):
        # The fixed prefix was emitted by HIA during seed construction; check
        # every byte after adjusting only the documented ELF file extents.
        prefix = bytearray(self.prefix)
        if not flat or len(flat) % 4 or len(executable) != len(prefix) + len(flat):
            raise ValueError("invalid native AArch64 image envelope")
        if len(executable) > IMAGE_BYTES:
            raise ValueError("native successor exceeds the original one-MiB image bound")
        struct.pack_into("<Q", prefix, 96, len(executable))
        struct.pack_into("<Q", prefix, 104, len(executable))
        if executable != prefix + flat:
            raise ValueError("target HIA packaging changed a fixed header, adapter, or emitted image")

    def pack(self, label, flat_name, *, packer="P0.elf"):
        flat = read_bounded(self.output / "artifacts" / flat_name, IMAGE_BYTES)
        request_name = label + ".pack"
        self.push(request_name, frame(flat))
        name = label + ".elf"
        executable = self.run(label + "-pack", packer, request_name, output_name=name)
        self.inspect(executable, flat)
        self.shell("execute-mode-" + name, ["chmod", "500", self.device + "/" + name])
        return name, executable

    def identity(self, label):
        return {key: self.shell(label + "-" + key, words).decode().strip()
                for key, words in (("machine", ["uname", "-m"]), ("kernel", ["uname", "-r"]),
                                   ("abi", ["getprop", "ro.product.cpu.abi"]),
                                   ("model", ["getprop", "ro.product.model"]),
                                   ("sdk", ["getprop", "ro.build.version.sdk"]))}

    def qualify(self):
        seed = self.args.seed.resolve(strict=True)
        identity = source_identity()
        expected_identity = {"commit": self.args.source_commit, "tree": self.args.source_tree, "worktree_clean": True}
        if identity != expected_identity:
            raise ValueError("current checkout differs from the explicitly pinned source commit/tree")
        report_raw = read_bounded(seed / "REPORT.json", METADATA_BYTES)
        manifest_raw = read_bounded(seed / "payload-manifest.json", METADATA_BYTES)
        if sha256(report_raw).hexdigest() != self.args.seed_report_sha256:
            raise ValueError("explicit seed report pin differs")
        seed_report, manifest = json.loads(report_raw), json.loads(manifest_raw)
        assert_manifest_domain(manifest)
        if seed_report.get("passed") is not True or seed_report.get("fresh_x86_fixed_point") is not True:
            raise ValueError("fresh bounded native seed construction did not pass")
        if (seed_report.get("source_identity_before") != identity
                or seed_report.get("source_identity_after") != identity
                or seed_report.get("source_commit") != identity["commit"]):
            raise ValueError("seed construction was not bound to this complete clean source identity")
        payload = manifest.get("payload")
        if type(payload) is not dict or set(payload) != PAYLOAD_NAMES or payload != seed_report.get("payload"):
            raise ValueError("closed, matching target payload manifest required")
        if any(not admit_pin(value) for value in payload.values()):
            raise ValueError("complete target payload pins required")
        if manifest.get("source_manifest") != seed_report.get("source_manifest"):
            raise ValueError("construction source manifests differ")
        sources_before = {}
        for name, value in manifest["source_manifest"].items():
            path = Path(name)
            if path.is_absolute() or ".." in path.parts or not admit_pin(value):
                raise ValueError("invalid construction source relation")
            raw = read_bounded(ROOT / path, SOURCE_BYTES)
            if pin(raw) != value:
                raise ValueError("current source differs from constructed payload: " + name)
            sources_before[name] = raw
        inputs = assert_bounded_payload(seed, payload)
        offset = len(inputs["C0.elf"]) - len(inputs["C0.flat"])
        self.prefix = inputs["C0.elf"][:offset]
        if (offset < 176 or offset % 4 or self.prefix[:7] != b"\x7fELF\x02\x01\x01"
                or struct.unpack_from("<HH", self.prefix, 16) != (2, 183)
                or inputs["C0.elf"][offset:] != inputs["C0.flat"]):
            raise ValueError("seed is not the exact native AArch64 compiler image")
        self.inspect(inputs["P0.elf"], inputs["P0.flat"])
        self.report.update(seed_report=pin(report_raw), seed_manifest=pin(manifest_raw),
                           source_commit=seed_report.get("source_commit"), source_manifest=manifest["source_manifest"],
                           profile=manifest["profile"], execution_profile=manifest["execution_profile"],
                           adb={"path": self.adb, **pin(self.adb_before)}, controller=pin(self.controller_before),
                           target_private_directory=self.device, serial=self.args.serial,
                           source_identity_before=identity)
        devices = self.command("physical-usb-device-inventory", [self.adb, "devices", "-l"]).decode("utf-8")
        matching = [line.split() for line in devices.splitlines()
                    if line.split() and line.split()[0] == self.args.serial]
        if (len(matching) != 1 or matching[0][1] != "device"
                or not any(field.startswith("usb:") for field in matching[0][2:])
                or self.args.serial.startswith("emulator-")):
            raise ValueError("this qualification requires the observed physical USB device")
        qemu = self.shell("android-emulator-negative-control", ["getprop", "ro.kernel.qemu"]).decode().strip()
        if qemu not in {"", "0"}:
            raise ValueError("Android emulator identity is outside the physical target qualification")
        self.report.update(physical_usb_device_record=matching[0], android_emulator_property=qemu)
        before = self.identity("before")
        if before["machine"] != "aarch64" or before["abi"] != "arm64-v8a":
            raise ValueError("physical Android AArch64 identity required")
        self.report["device_before"] = before
        self.shell("shell-exit-negative-control", ["/system/bin/false"], expected=1)
        self.shell("native-timeout-negative-control",
                   ["/system/bin/toybox", "timeout", "-s", "KILL", "20", "/system/bin/false"], expected=1)
        self.shell("create-private-directory", ["mkdir", "-m", "700", self.device])
        self.device_created = True
        self.push("OWNER", self.nonce)
        for name in sorted(inputs):
            self.push(name, inputs[name], executable=name.endswith(".elf"))
        stage_images, stage_executables = [], []
        previous = "C0.elf"
        for label in ("B1", "B2", "B3"):
            flat = self.run(label + "-selfcompile", previous, "compiler.hepta", output_name=label + ".flat")
            previous, executable = self.pack(label, label + ".flat")
            stage_images.append(flat)
            stage_executables.append(executable)
        if not inputs["C0.flat"] == stage_images[0] == stage_images[1] == stage_images[2]:
            raise ValueError("actual physical AArch64 C0/B1/B2/B3 flat bytes differ")
        if not inputs["C0.elf"] == stage_executables[0] == stage_executables[1] == stage_executables[2]:
            raise ValueError("actual physical AArch64 executable generations differ")
        packer_flat = self.run("P1-selfcompile", "B3.elf", "packer.hepta", output_name="P1.flat")
        _, packer_executable = self.pack("P1", "P1.flat")
        if packer_flat != inputs["P0.flat"] or packer_executable != inputs["P0.elf"]:
            raise ValueError("target-compiled HIA packer differs from native seed bytes")
        _, repacked = self.pack("B3-repacked", "B3.flat", packer="P1.elf")
        if repacked != stage_executables[2]:
            raise ValueError("target-compiled HIA packer did not reproduce the actual successor")
        changed_images, changed_executables = [], []
        previous = "B3.elf"
        for label in ("M1", "M2", "M3"):
            flat = self.run(label + "-changed-selfcompile", previous, "compiler-changed.hepta", output_name=label + ".flat")
            previous, executable = self.pack(label, label + ".flat", packer="P1.elf")
            changed_images.append(flat)
            changed_executables.append(executable)
        if (changed_images[0] == stage_images[0] or not changed_images[0] == changed_images[1] == changed_images[2]
                or not changed_executables[0] == changed_executables[1] == changed_executables[2]):
            raise ValueError("changed-source physical native fixed point did not hold")
        restored = self.run("restore-original-source", "M3.elf", "compiler.hepta", output_name="restored.flat")
        if restored != stage_images[2]:
            raise ValueError("changed native compiler cannot reconstruct the original compiler")
        _, restored_elf = self.pack("restored", "restored.flat", packer="P1.elf")
        if restored_elf != stage_executables[2]:
            raise ValueError("restored physical compiler ELF differs")
        normal = self.run("B3-new-program", "B3.elf", "transform.hepta", output_name="transform.flat")
        altered = self.run("M3-new-program", "M3.elf", "transform.hepta", output_name="transform-changed.flat")
        if normal != altered:
            raise ValueError("original and changed target-native compilers disagree on a fresh program")
        self.pack("transform", "transform.flat", packer="P1.elf")
        data = bytes((0, 1, 254, 255))
        self.push("transform.input", data)
        result = self.run("actual-generated-program", "transform.elf", "transform.input", output_name="transform.output")
        if result != bytes(value ^ 90 for value in data):
            raise ValueError("target-generated application returned incorrect bytes")
        negatives = (
            ("invalid-assembly", "B3.elf", b"not HIA\n", 2),
            ("compiler-source-oversize", "B3.elf", b"x" * ((1 << 20) + 1), 2),
            ("transport-oversize", "B3.elf", b"x" * ((4 << 20) + 1), 3),
            ("packer-wrong-magic", "P1.elf", b"BADMAGIC" + frame(normal)[8:], 2),
            ("packer-old-profile", "P1.elf", frame(normal)[:24] + struct.pack("<Q", 1) + normal, 2),
            ("packer-nonzero-reserved", "P1.elf", frame(normal)[:16] + struct.pack("<Q", 1) + frame(normal)[24:], 2),
            ("packer-misaligned", "P1.elf", frame(b"abcde"), 2),
            ("packer-overflow", "P1.elf", frame(bytes(IMAGE_BYTES - len(self.prefix) + 4)), 3),
            ("application-short-input", "transform.elf", data[:3], 2),
            ("compact-wire-oversize", "B3.elf", b"x" * (PACK_BYTES + 1), 3),
            ("compact-old-magic", "P1.elf", b"HIAAHC04" + frame(normal)[8:], 2),
        )
        for label, executable, raw, status in negatives:
            self.push(label + ".input", raw)
            self.run(label, executable, label + ".input", output_name=label + ".output", expected=status)
        self.run("unexpected-argument", "B3.elf", "compiler.hepta", output_name="unexpected-argument.output",
                 expected=64, arguments=("unexpected",))
        after = self.identity("after")
        if before != after:
            raise ValueError("target identity changed during physical qualification")
        for name in sorted(self.files):
            self.check_remote(name, read_bounded(self.output / "artifacts" / name, RETAINED_TEST_INPUT_BYTES))
        identity_after = source_identity()
        if (identity_after != identity
                or read_bounded(Path(self.adb), METADATA_BYTES) != self.adb_before
                or read_bounded(Path(__file__), SOURCE_BYTES) != self.controller_before
                or read_bounded(seed / "REPORT.json", METADATA_BYTES) != report_raw
                or read_bounded(seed / "payload-manifest.json", METADATA_BYTES) != manifest_raw
                or assert_bounded_payload(seed, payload) != inputs
                or any(read_bounded(ROOT / name, SOURCE_BYTES) != raw for name, raw in sources_before.items())):
            raise ValueError("observer, construction inputs, or authored sources changed")
        # Only our fresh directory is removed, after complete output mirrors and
        # owner readback. No existing device path, service, lease or setting is touched.
        self.check_remote("OWNER", self.nonce)
        self.shell("remove-owned-private-directory", ["rm", "-r", self.device])
        self.shell("removed-directory-negative-control", ["test", "-e", self.device], expected=1)
        self.report.update(passed=True, device_after=after, target_private_directory_removed=True,
            full_before_after_input_equality=True, retained_target_files=self.files,
            target_compiler_selfcompile=True, target_hia_packer_selfcompile=True,
            original_fixed_point={"flat": pin(stage_images[2]), "elf": pin(stage_executables[2]), "generations": 3},
            changed_fixed_point={"flat": pin(changed_images[2]), "elf": pin(changed_executables[2]), "generations": 3},
            changed_source_produces_different_image=True, original_source_restored_by_changed_compiler=True,
            actual_generated_program_executed=True, native_negative_controls=len(negatives) + 1,
            target_codegen_or_packaging_in_python=False, emulator_used=False,
            source_identity_after=identity_after)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=Path, required=True)
    parser.add_argument("--seed-report-sha256", required=True)
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--source-tree", required=True)
    parser.add_argument("--adb", type=Path, required=True)
    parser.add_argument("--serial", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if (not re.fullmatch("[A-Za-z0-9_.:-]{1,96}", args.serial)
            or not re.fullmatch("[0-9a-f]{64}", args.seed_report_sha256)
            or not re.fullmatch("[0-9a-f]{40}", args.source_commit)
            or not re.fullmatch("[0-9a-f]{40}", args.source_tree)):
        parser.error("explicit serial, complete seed digest, and exact source commit/tree required")
    report = {"schema": "hepta.hia.aarch64-android-compact-selfbootstrap.v1", "passed": False,
              "scope": "ACTUAL_ANDROID_COMPACT_1M_NATIVE_SELFBOOTSTRAP_ONLY", "started_unix_ns": time.time_ns(),
              "full_cold_qualified": False, "installed_package_qualified": False, "MCP_qualified": False,
              "original_one_mib_profile_qualified": False, "GNU_Linux_board_qualified": False,
              "automatic_retries": 0, "unknown_effect": False, "commands": [], "native_invocations": [],
              "whole_work_seconds": 600}
    observer = Observer(args, report)
    try:
        observer.qualify()
    except BaseException as error:
        report.update(error=repr(error), traceback=traceback.format_exc(),
                      private_directory_retained_after_failure=observer.device_created,
                      retained_target_files=observer.files)
    report["elapsed_seconds"] = time.monotonic() - observer.started
    report["completed_unix_ns"] = time.time_ns()
    emit(observer.output / "REPORT.json", canonical(report))
    print(json.dumps({key: report[key] for key in ("passed", "scope", "elapsed_seconds", "error") if key in report}), flush=True)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
