"""Continue the admitted 9edc native chain from actual post-bootstrap.

This task-owned external observer derives from the complete pinned original
40341-byte hia_native_cold_chain.py. It never starts a new cold replay. The
previous exact current-source cold report and all original admission checks
are reread; all post, release, installation and rebuild checks are retained.
"""
from pathlib import Path
from hashlib import sha256
from datetime import datetime, timezone
import argparse
import json
import os
import re
import stat
import struct
import subprocess
import sys
import threading
import time
import traceback


if __package__ in (None, ""):
    sys.path.insert(0, "/home/qq/hia-audit-38b4-20261213/core08-enum-native-closed-1888-38b4/Hepta")


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def read_json(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            assert key not in result, key
            result[key] = value
        return result
    def invalid_constant(value):
        raise ValueError("non-JSON numeric token: " + value)
    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid_constant)


def regular(path, maximum=67108864, *, single_link=True, mode=None):
    assert not any(p.is_symlink() for p in (path, *path.parents)), str(path)
    before = path.stat(follow_symlinks=False)
    assert stat.S_ISREG(before.st_mode), str(path)
    assert before.st_size <= maximum and before.st_uid == os.geteuid(), str(path)
    assert not single_link or before.st_nlink == 1, str(path)
    if mode is not None:
        assert stat.S_IMODE(before.st_mode) == mode, str(path)
    descriptor = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, "rb") as stream:
        opened = os.fstat(stream.fileno())
        raw = stream.read(maximum + 1)
        after = os.fstat(stream.fileno())
    identity = lambda s: (s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_nlink,
                          s.st_size, s.st_mtime_ns, s.st_ctime_ns)
    assert identity(before) == identity(opened) == identity(after) == identity(path.stat(follow_symlinks=False))
    assert len(raw) == before.st_size
    return raw


def manifest(raw):
    assert len(raw) >= 32 and raw[:8] == b"HIASXM01"
    count, version, reserved = struct.unpack_from("<3Q", raw, 8)
    assert 1 <= count <= 4096 and version == 1 and reserved == 0
    rows, cursor, previous = {}, 32, b""
    for _ in range(count):
        assert cursor + 48 <= len(raw)
        length, size = struct.unpack_from("<2Q", raw, cursor)
        digest = raw[cursor + 16:cursor + 48]
        cursor += 48
        assert 1 <= length <= 4095 and cursor + length <= len(raw) and size <= 67108864
        name = raw[cursor:cursor + length]
        assert re.fullmatch(rb"[A-Za-z0-9_./-]+", name) and name > previous
        assert all(p not in (b"", b".", b"..", b".git", b"__pycache__") for p in name.split(b"/"))
        assert digest != bytes(32)
        rows[name.decode("ascii")] = dict(bytes=size, sha256=digest.hex())
        previous, cursor = name, cursor + length
    assert cursor == len(raw)
    return rows


def retained_evidence_pin(path):
    """Hash the complete native evidence without an observer-side extent guess."""
    assert not any(p.is_symlink() for p in (path, *path.parents)), str(path)
    before = path.stat(follow_symlinks=False)
    assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_uid == os.geteuid()
    digest, count = sha256(), 0
    descriptor = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, "rb") as stream:
        opened = os.fstat(stream.fileno())
        while raw := stream.read(1048576):
            digest.update(raw)
            count += len(raw)
        after = os.fstat(stream.fileno())
    identity = lambda s: (s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_nlink,
                          s.st_size, s.st_mtime_ns, s.st_ctime_ns)
    assert identity(before) == identity(opened) == identity(after) == identity(path.stat(follow_symlinks=False))
    assert count == before.st_size
    return dict(bytes=count, sha256=digest.hexdigest())


def package_members(raw):
    assert 24 <= len(raw) <= 268435456
    magic, count, reserved = struct.unpack_from("<8s2Q", raw)
    assert 1 <= count <= 384 and reserved == 0
    assert magic == (b"HIAREL01" if count <= 256 and len(raw) <= 134217728 else b"HIAREL02")
    rows, cursor, previous = {}, 24, b""
    for _ in range(count):
        assert cursor + 24 <= len(raw)
        length, mode, extent = struct.unpack_from("<3Q", raw, cursor)
        cursor += 24
        assert 1 <= length <= 127 and mode in (0o400, 0o500)
        assert cursor + length + extent <= len(raw)
        name = raw[cursor:cursor + length]
        assert re.fullmatch(rb"[A-Za-z0-9][A-Za-z0-9._-]*", name) and name > previous
        cursor += length
        rows[name.decode("ascii")] = dict(mode=mode, offset=cursor, **pin(raw[cursor:cursor + extent]))
        previous, cursor = name, cursor + extent
    assert cursor == len(raw)
    return rows


class ResourceObserver:
    """Read-only, out-of-process evidence; never participates in product admission."""
    def __init__(self, path, child_pid, storage_paths):
        self.path = path
        self.child_pid = child_pid
        self.storage_paths = storage_paths
        self.stop = threading.Event()
        self.error = None
        self.stream = path.open("x")
        self.thread = threading.Thread(target=self.observe_guarded, name="hia-resource-observer", daemon=True)

    def observe_guarded(self):
        try:
            self.observe()
        except BaseException as exc:
            self.error = repr(exc)

    def observe(self):
        while True:
            row = dict(monotonic_ns=time.monotonic_ns(), utc=datetime.now(timezone.utc).isoformat(),
                       observed_child_pid=self.child_pid, read_only=True)
            for name in ("cpu", "io", "memory"):
                try:
                    row[name + "_pressure"] = Path("/proc/pressure", name).read_text()
                except OSError as exc:
                    row[name + "_pressure_error"] = repr(exc)
            try:
                row["host_cpu_counters"] = Path("/proc/stat").read_text().splitlines()[0]
                row["loadavg"] = Path("/proc/loadavg").read_text().strip()
                row["disk_counters"] = [line for line in Path("/proc/diskstats").read_text().splitlines()
                                        if line.split()[2] in ("nvme0n1", "sda")]
                row["memory"] = {line.split(":", 1)[0]: line.split(":", 1)[1].strip()
                                 for line in Path("/proc/meminfo").read_text().splitlines()
                                 if line.split(":", 1)[0] in ("MemAvailable", "SwapFree", "Dirty", "Writeback")}
            except OSError as exc:
                row["host_read_error"] = repr(exc)
            try:
                row["child_cgroup"] = Path("/proc", str(self.child_pid), "cgroup").read_text()
                suffix = next(line[3:] for line in row["child_cgroup"].splitlines() if line.startswith("0::/"))
                group = Path("/sys/fs/cgroup") / suffix.lstrip("/")
                row["child_cgroup_counters"] = {name: (group / name).read_text()
                                                 for name in ("cpu.stat", "cpu.max", "cpu.pressure", "io.pressure", "memory.pressure")
                                                 if (group / name).is_file()}
            except (OSError, StopIteration) as exc:
                row["child_read_error"] = repr(exc)
            row["storage"] = {}
            for directory in self.storage_paths:
                try:
                    fs = os.statvfs(directory)
                    row["storage"][str(directory)] = dict(device=directory.stat().st_dev,
                                                          available_bytes=fs.f_bavail * fs.f_frsize,
                                                          block_size=fs.f_frsize)
                except OSError as exc:
                    row["storage"][str(directory)] = dict(error=repr(exc))
            self.stream.write(json.dumps(row, sort_keys=True) + "\n")
            self.stream.flush()
            if self.stop.is_set():
                break
            self.stop.wait(5)

    def start(self):
        self.thread.start()

    def close(self):
        self.stop.set()
        self.thread.join(timeout=10)
        if self.thread.is_alive():
            return dict(complete=False, reason="read-only resource observer did not terminate")
        self.stream.close()
        return dict(complete=self.error is None, error=self.error, path=str(self.path), **pin(self.path.read_bytes()))


def capture_chain_command(command, evidence, output, label, row, save, *,
                          timeout, packet=None, packet_path=None):
    """Close the complete native process group under the original stage bound.

    Detached tracing may outlive the entry process. Content pins are final only
    after both the entry and its group have terminated. Failed or interrupted
    observations retain the original exception and bounded cleanup evidence.
    """
    from tools.build_hia_native_distribution import (
        _cleanup_process_group, _wait_process_group,
    )

    assert packet is None or packet_path is None
    stdout_path, stderr_path = evidence / (label + ".stdout"), evidence / (label + ".stderr")
    started = time.monotonic_ns()
    deadline_ns = started + int(timeout * 1_000_000_000)
    child, resources, input_stream = None, None, None
    group_terminal = False
    row.update(observer_timeout_seconds=timeout, observer_started_ns=started,
               observer_deadline_ns=deadline_ns)
    try:
        with stdout_path.open("xb") as stdout, stderr_path.open("xb") as stderr:
            input_stream = packet_path.open("rb") if packet_path is not None else None
            child = subprocess.Popen(
                command,
                stdin=input_stream if input_stream is not None else (
                    subprocess.PIPE if packet is not None else subprocess.DEVNULL),
                stdout=stdout, stderr=stderr,
                env={"PATH": "", "LANG": "C", "LC_ALL": "C", "TZ": "UTC"},
                start_new_session=True)
            row["pid"] = child.pid
            resources = ResourceObserver(evidence / (label + ".resources.jsonl"),
                                         child.pid, [output, evidence])
            resources.start()
            save()
            if packet is not None:
                child.communicate(input=packet, timeout=max(
                    0, (deadline_ns - time.monotonic_ns()) / 1_000_000_000))
            _wait_process_group(child, command, deadline_ns, timeout)
            group_terminal = True
        return child
    except BaseException as error:
        if isinstance(error, subprocess.TimeoutExpired):
            row["observer_timeout"] = True
        if child is not None and not group_terminal:
            group_terminal = _cleanup_process_group(child, row)
        row["error"] = traceback.format_exc()
        raise
    finally:
        if resources is not None:
            try:
                row["read_only_resource_observation"] = resources.close()
            except BaseException as error:
                row["read_only_resource_observation"] = dict(
                    complete=False, error=type(error).__name__ + ": " + str(error))
        if input_stream is not None:
            input_stream.close()
        leader_terminal = child is not None and child.returncode is not None
        row.update(returncode=None if child is None else child.returncode,
                   observed_entry_process_terminal=leader_terminal,
                   leader_terminal=leader_terminal,
                   process_group_terminal=group_terminal,
                   terminal=leader_terminal and group_terminal,
                   elapsed_ns=time.monotonic_ns() - started)
        # Unknown cleanup means these files may still receive late writes.
        if row["terminal"]:
            row.update(stdout=pin(stdout_path.read_bytes()), stderr=pin(stderr_path.read_bytes()))
        save()


COLLECTION_LIMIT = 1073872896
COLLECTION_MANIFEST_LIMIT = 131072
COLLECTION_VOLUME_LIMIT = 268435456


def collection_members(raw, expected_sha256):
    """Independently read back every HIASET01 byte and its native receipt digest."""
    def require(condition, message):
        if not condition:
            raise ValueError("release collection " + message)
    require(type(raw) is bytes and 64 <= len(raw) <= COLLECTION_LIMIT,
            "complete extent differs")
    require(type(expected_sha256) is str
            and re.fullmatch(r"[0-9a-f]{64}", expected_sha256) is not None
            and sha256(raw).hexdigest() == expected_sha256,
            "whole-source digest differs from the native receipt")
    magic, version, volumes, count, manifest_bytes, total_bytes, payload_bytes, reserved = (
        struct.unpack_from("<8s7Q", raw))
    require(magic == b"HIASET01" and version == 1 and reserved == 0,
            "header identity differs")
    require(1 <= volumes <= 4 and 1 <= count <= 384,
            "volume or member domain differs")
    require(total_bytes == len(raw)
            and 64 + volumes * 64 + count * 73 <= manifest_bytes
            <= min(COLLECTION_MANIFEST_LIMIT, len(raw)), "manifest extent differs")
    view = memoryview(raw)
    actual, volume_rows = [], []
    next_volume, total_payload, previous = manifest_bytes, 0, b""
    for number in range(volumes):
        descriptor = 64 + number * 64
        start, size, first, files = struct.unpack_from("<4Q", raw, descriptor)
        declared_digest = raw[descriptor + 32:descriptor + 64]
        require(start == next_volume and first == len(actual)
                and 24 <= size <= COLLECTION_VOLUME_LIMIT
                and size <= len(raw) - start, "volume partition differs")
        end = start + size
        require(sha256(view[start:end]).digest() == declared_digest,
                "volume digest differs")
        old_magic, old_count, old_reserved = struct.unpack_from("<8s2Q", raw, start)
        require(1 <= old_count <= 384 and old_reserved == 0 and files == old_count
                and old_count <= count - len(actual), "legacy volume member domain differs")
        expected_magic = (b"HIAREL01" if old_count <= 256 and size <= 134217728
                          else b"HIAREL02")
        require(old_magic == expected_magic, "legacy volume magic is not canonical")
        cursor = start + 24
        for unused in range(old_count):
            require(cursor <= end and end - cursor >= 24, "legacy member header is truncated")
            length, mode, extent = struct.unpack_from("<3Q", raw, cursor)
            cursor += 24
            require(1 <= length <= 127 and mode in (0o400, 0o500)
                    and length <= end - cursor, "legacy member name or mode differs")
            name = raw[cursor:cursor + length]
            require(re.fullmatch(rb"[A-Za-z0-9][A-Za-z0-9._-]*", name) is not None
                    and name > previous, "global member ordering or name differs")
            cursor += length
            require(extent <= end - cursor, "legacy member payload is truncated")
            digest = sha256(view[cursor:cursor + extent]).digest()
            actual.append((name, mode, extent, number, cursor - start, digest, cursor))
            total_payload += extent
            previous, cursor = name, cursor + extent
        require(cursor == end, "legacy volume has unclaimed trailing bytes")
        volume_rows.append(dict(offset=start, bytes=size, first_member=first,
                                files=files, sha256=declared_digest.hex()))
        next_volume = end
    require(next_volume == len(raw) and len(actual) == count
            and total_payload == payload_bytes, "complete payload coverage differs")
    cursor, members = 64 + volumes * 64, {}
    for name, mode, extent, number, relative, digest, absolute in actual:
        require(cursor <= manifest_bytes and manifest_bytes - cursor >= 72,
                "manifest member header is truncated")
        declared = struct.unpack_from("<5Q", raw, cursor)
        require(declared == (len(name), mode, extent, number, relative),
                "manifest member and legacy volume differ")
        require(raw[cursor + 40:cursor + 72] == digest, "member digest differs")
        require(len(name) <= manifest_bytes - cursor - 72
                and raw[cursor + 72:cursor + 72 + len(name)] == name,
                "manifest member name differs")
        members[name.decode("ascii")] = dict(
            mode=mode, offset=absolute, bytes=extent, sha256=digest.hex())
        cursor += 72 + len(name)
    require(cursor == manifest_bytes, "manifest has unclaimed trailing bytes")
    return members, dict(volumes=volumes, members=count, manifest_bytes=manifest_bytes,
                         payload_bytes=payload_bytes, volume_rows=volume_rows)


def admit_release_plan(raw, expected_pin, requested="auto"):
    """Select a readback protocol only from the captured development plan."""
    assert type(raw) is bytes
    assert type(expected_pin) is dict and set(expected_pin) == {"bytes", "sha256"}
    assert type(expected_pin["bytes"]) is int and type(expected_pin["sha256"]) is str
    assert pin(raw) == expected_pin
    assert type(requested) is str and requested in ("auto", "package", "collection")
    plan = read_json(raw)
    assert type(plan) is dict
    declared = plan.get("release_format", "package")
    assert type(declared) is str and declared in ("package", "collection")
    assert requested == "auto" or requested == declared
    return plan, declared


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "preparation", "build", "export", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--release-format", choices=("auto", "package", "collection"), default="auto",
                        help="Read the pinned post-bootstrap release profile; an explicit format must agree.")
    parser.add_argument("--prior-chain", type=Path, required=True)
    parser.add_argument("--prior-cold-storage", type=Path, required=True)
    args = parser.parse_args()
    source = args.source.resolve(strict=True)
    head = subprocess.check_output(["/usr/bin/git", "rev-parse", "HEAD"], cwd=source, text=True).strip()
    assert head == args.head == "9edc26e5e1af676d639a956b95bd8268ebc9b9cd"
    assert subprocess.check_output(["/usr/bin/git", "rev-parse", "HEAD^{tree}"], cwd=source, text=True).strip() == "dee16ef13ffdb1a562b9fa420e8bd8b6c869004d"
    assert subprocess.check_output(["/usr/bin/git", "status", "--porcelain", "--untracked-files=all"], cwd=source) == b""
    original_driver = source / "tools/hia_native_cold_chain.py"
    assert pin(regular(original_driver)) == {"bytes": 40341, "sha256": "fb49df0f0c99de6b39368c4465fd937c7997cd16e18e93dec27d40459e7f11cb"}
    prior_raw = regular(args.prior_chain, 1048576)
    assert pin(prior_raw) == {"bytes": 45126, "sha256": "cb99afd8ee42ac7e8e0d1e30069e9c75d696c4a8d8671e0138d2c6946d6a400b"}
    prior = read_json(prior_raw)
    assert prior["passed"] is True and prior["qualification_scope"] == "NATIVE_COLD_COMPILER_ONLY"
    assert prior["source_head"] == head and prior["source"] == str(source)
    assert prior["source_count"] == 1888 and prior["whole_cold_qualified"] is True
    assert len(prior["commands"]) == 1 and prior["commands"][0]["label"] == "full-cold"
    assert prior["commands"][0]["terminal"] is True and prior["commands"][0]["returncode"] == 0
    assert prior["commands"][0]["native_descendants_only"] is True
    assert prior["driver"] == {"path": str(original_driver), **pin(regular(original_driver))}
    owner_path = source.parent / "CURRENT_CHAIN_OWNER.json"
    owner_raw = regular(owner_path, 1048576)
    assert pin(owner_raw) == {"bytes": 11109, "sha256": "d66b4c4ffb18d7dc0922e32697b029333b96cff922ca7ad2a573125db08beaf1"}
    prior_owner = read_json(owner_raw)
    assert prior_owner["passed"] is True and prior_owner["head"] == head and prior_owner["fresh_cold_qualified"] is True
    assert prior_owner["all_source_unchanged"] is True
    tracked = subprocess.check_output(["/usr/bin/git", "ls-files", "-z"], cwd=source).split(b"\0")
    tracked = [name.decode() for name in tracked if name]
    assert len(tracked) == 10992
    source_snapshot = {name: sha256(regular(source / name)).hexdigest() for name in tracked}
    source_snapshot_raw = (json.dumps(source_snapshot, sort_keys=True, indent=2) + "\n").encode()
    assert pin(source_snapshot_raw) == prior_owner["source_before"] == prior_owner["source_after"]
    preparation = read_json((args.preparation / "report.json").read_bytes())
    build = read_json((args.build / "qualification.json").read_bytes())
    exported = read_json((args.export / "qualification.json").read_bytes())
    assert preparation["passed"] and build["passed"] and exported["passed"]
    assert build["source_head"] == exported["source_head"] == head
    assert build["target_or_successor_compiler_used"] is False
    assert build["preparation"]["sha256"] == sha256((args.preparation / "report.json").read_bytes()).hexdigest()
    assert exported["build"]["sha256"] == sha256((args.build / "qualification.json").read_bytes()).hexdigest()
    native_source = Path(exported["native_only_copy"])
    sources = read_json((args.preparation / "source-manifest.json").read_bytes())
    source_pins = read_json((args.preparation / "after-source-pins.json").read_bytes())
    contract = read_json((source / "docs/HIA_SELFHOST_CORE_SUPPORT.json").read_bytes())
    assert contract["source_identity"]["files"] == {n: h for n, h in sources.items() if n != "docs/HIA_SELFHOST_CORE_SUPPORT.json"}
    native = contract["native_cold_qualification"]
    assert native["schema"] == "hepta.hia.selfhost-cold-replay.v2"
    assert native["qualification_wall_limit_seconds"] == 180 and native["cleanup_wall_limit_seconds"] == 3
    toolchain = args.build / "toolchain"
    expected_source_manifest = (args.preparation / "source-manifest.hiasxm").read_bytes()
    assert pin(expected_source_manifest) == build["source_manifest"]
    post_plan_name = "examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json"
    assert post_plan_name in source_pins
    post_plan_raw = regular(source / post_plan_name)
    post_plan, release_format = admit_release_plan(post_plan_raw, source_pins[post_plan_name], args.release_format)
    collection_mode = release_format == "collection"
    package_limit = COLLECTION_LIMIT if collection_mode else 268435456
    installer_name = "hia-release-set" if collection_mode else "hia-release"
    assert len(post_plan["stages"]) == 1 and post_plan["maximum_stage_imports"] <= 64
    output = args.output
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    cold_storage = args.prior_cold_storage
    assert cold_storage.is_absolute() and cold_storage.is_dir()
    assert not any(p.is_symlink() for p in (cold_storage, *cold_storage.parents))
    assert cold_storage.stat().st_uid == os.geteuid()
    assert not stat.S_IMODE(cold_storage.stat().st_mode) & 0o022
    assert not any(cold_storage.is_relative_to(root) for root in (source, native_source, toolchain))
    assert not any(output.is_relative_to(root) or root.is_relative_to(output)
                   for root in (source, native_source, toolchain, cold_storage))
    assert prior["cold_storage"] == str(cold_storage)
    assert prior["native_source"] == str(native_source)
    assert prior["cold"] == {"path": str(cold_storage / "cold/final-cold.json"),
                            "bytes": 260435,
                            "sha256": "c7498be0d5ae2244a675da80796b9e8a112578b64ff1f236b1b041e9e02f77de"}
    report = dict(schema="hepta.audit.enum-1888-native-post-release-continuation.v1", passed=False,
                  source_head=head, source=str(source), native_source=str(native_source),
                  release_format=release_format,
                  release_profile_basis=dict(path=post_plan_name, **pin(post_plan_raw), requested=args.release_format,
                                             declared=post_plan.get("release_format", "package")),
                  whole_cold_qualified=False, whole_native_delivery_qualified=False,
                  whole_stack_rewritten_in_hia=False, production_activated=False,
                  qualification_wall_limit_seconds=180, cleanup_wall_limit_seconds=3,
                  ordinary_release_timeout_seconds=1800,
                  commands=[], started_utc=datetime.now(timezone.utc).isoformat(),
                  driver=dict(path=__file__, **pin(Path(__file__).read_bytes())))
    report["cold_storage"] = str(cold_storage) if cold_storage is not None else str(output)
    report["resource_observation_affects_admission"] = False
    report["cold_executed_by_this_observer"] = False
    report["prior_cold_chain"] = {"path": str(args.prior_chain), **pin(prior_raw)}
    report["prior_cold_owner"] = {"path": str(owner_path), **pin(owner_raw)}
    report["original_observer"] = {"path": str(original_driver), **pin(regular(original_driver))}
    report["source_before"] = pin(source_snapshot_raw)
    report["source_files"] = len(source_snapshot)
    (output / "SOURCE_BEFORE.json").write_bytes(source_snapshot_raw)

    def save():
        (output / "qualification.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")

    def check_sources():
        assert subprocess.check_output(["/usr/bin/git", "status", "--porcelain", "--untracked-files=all"], cwd=source) == b""
        for name, expected in source_snapshot.items():
            assert sha256(regular(source / name)).hexdigest() == expected, name
        assert regular(args.prior_chain, 1048576) == prior_raw
        assert regular(owner_path, 1048576) == owner_raw
        assert subprocess.check_output(["/usr/bin/git", "rev-parse", "HEAD"], cwd=source, text=True).strip() == head
        for name, expected in source_pins.items():
            assert pin(regular(source / name)) == expected, name
        for name, digest in sources.items():
            path = native_source / name
            raw = regular(path, mode=0o400)
            assert sha256(raw).hexdigest() == digest, name
            assert raw[:4] != b"\x7fELF" and path.suffix.lower() not in (".py", ".pyc", ".rs", ".flat", ".so", ".o", ".elf", ".whl")
        actual = {p.relative_to(native_source).as_posix() for p in native_source.rglob("*") if not p.is_dir()}
        assert actual == set(sources)

    def run(label, argv, *, timeout=360, packet=None, packet_path=None):
        assert packet is None or packet_path is None
        assert label != "full-cold", "this continuation may not launch a cold replay"
        evidence = output
        stdout_path, stderr_path = evidence / (label + ".stdout"), evidence / (label + ".stderr")
        trace = evidence / (label + ".exec.trace")
        command = ["/usr/bin/strace", "-D", "-f", "--seccomp-bpf", "-e", "trace=execve,execveat", "-o", str(trace), "--", *map(str, argv)]
        row = dict(label=label, argv=list(map(str, argv)), trace_argv=command,
                   started_utc=datetime.now(timezone.utc).isoformat(), native_descendants_only=False)
        report["commands"].append(row)
        save()
        print("CURRENT_NATIVE_CHAIN_BEGIN", label, flush=True)
        child = capture_chain_command(command, evidence, output, label, row, save,
                                      timeout=timeout, packet=packet, packet_path=packet_path)
        stdout, stderr = stdout_path.read_bytes(), stderr_path.read_bytes()
        print("CURRENT_NATIVE_CHAIN_TERMINAL", label, child.returncode, row["elapsed_ns"], len(stdout), len(stderr), flush=True)
        assert child.returncode == 0 and not stderr, row
        trace_text = trace.read_text()
        execs = [line for line in trace_text.splitlines() if re.search(r"(?:^|\s)execve\(", line)]
        assert len(execs) == 1 and str(argv[0]) in execs[0], execs
        assert all("execveat(" not in line or "AT_EMPTY_PATH" in line or "<unfinished ...>" in line for line in trace_text.splitlines())
        row.update(native_descendants_only=True, execve=1, execveat=trace_text.count("execveat("), trace=pin(trace.read_bytes()))
        save()
        return stdout

    try:
        check_sources()
        for name, expected in build["installed"].items():
            assert pin(regular(toolchain / name)) == expected, name
        cold = (cold_storage if cold_storage is not None else output) / "cold"
        cold_raw = regular(cold / "final-cold.json")
        assert pin(cold_raw) == {key: prior["cold"][key] for key in ("bytes", "sha256")}
        assert pin(cold_raw) == prior["commands"][0]["stdout"]
        assert regular(cold / "final-cold.json") == cold_raw
        result = read_json(cold_raw)
        assert result["schema"] == "hepta.hia.selfhost-cold-replay.v2" and result["status"] == "NATIVE_COLD_SELFHOST_REPLAY_PASS"
        assert type(result["returncode"]) is int and result["returncode"] == 0
        assert result["profile"] == contract["profile"] and result["source_manifest"] == sources
        assert result["qualification_wall_limit_seconds"] == 180 and result["cleanup_wall_limit_seconds"] == 3
        assert 0 < result["nested_wall_elapsed_ns"] <= 180000000000
        assert 0 <= result["cleanup_wall_elapsed_ns"] <= 3000000000
        assert len(result["checks"]) == 14 and set(result["checks"]) == set(native["checks"])
        assert all(v is True for v in result["checks"].values())
        families = {"capacity", "cfg", "elf", "chain", "owned", "bulk", "loan", "resource", "tail", "select", "effects", "multi", "keyword", "signed", "scalar-casts", "explicit-traps", "cli", "names", "exports"}
        assert set(result["qualification_families"]) == families
        assert all(row == {"original": True, "modified": True} for row in result["qualification_families"].values())
        scheduler = result["scheduler"]
        assert {key: scheduler[key] for key in native["scheduler"]} == native["scheduler"]
        assert 1 <= scheduler["peak_phase_workers"] <= 2 and scheduler["peak_archive_workers"] == 1
        assert 0 <= scheduler["peak_pending_archives"] <= 2 and 1 <= scheduler["peak_unsealed_phases"] <= 4
        generations = {name: pin(regular(cold / "qualification/base" / (name + ".flat"), 1048576)) for name in ("B0", "B1", "B2", "B3", "M1", "M2", "M3")}
        assert result["seed_sha256"] == generations["B0"]["sha256"]
        assert result["generation_sha256"] == [generations[name]["sha256"] for name in ("B1", "B2", "B3")]
        assert result["modified_generation_sha256"] == [generations[name]["sha256"] for name in ("M1", "M2", "M3")]
        assert generations["B1"] == generations["B2"] == generations["B3"]
        assert generations["M1"] != generations["M2"] and generations["M2"] == generations["M3"] and generations["M3"] != generations["B3"]
        observer = regular(cold / "qualification/base/native-observer.elf", 1107)
        assert len(observer) == 1107 and observer.hex() == result["native_flat_observer_hex"]
        catalog = {row["id"]: row for row in native["phase_plan_catalog"]}
        assert len(catalog) == len(result["phases"]) == 60
        phases, seen, base_seen = [], set(), False
        for row in result["phases"]:
            identity = row["id"]
            assert identity in catalog and identity not in seen and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,126}", identity)
            seen.add(identity)
            expected = catalog[identity]
            assert all(row[key] == expected[key] for key in ("kind", "family", "label", "plan_sha256", "node_count"))
            assert row["returncode"] == 0 and row["nodes_retained"] == row["node_count"]
            assert row["cleanup_complete"] is True and row["sealed"] is True
            if row["kind"] == "reference":
                assert not base_seen
            elif row["kind"] == "base":
                assert not base_seen
                base_seen = True
            elif row["kind"] == "qualification":
                assert base_seen
            else:
                raise AssertionError(row["kind"])
            archive = cold / "qualification" / (identity + ".hiaqar")
            journal = cold / "qualification" / identity / "evidence.hiaqj"
            archive_pin = retained_evidence_pin(archive)
            journal_pin = retained_evidence_pin(journal)
            assert archive_pin["sha256"] == row["archive_sha256"]
            assert journal_pin["sha256"] == row["journal_sha256"]
            phases.append(dict(id=identity, archive=dict(path=str(archive), **archive_pin), journal=dict(path=str(journal), **journal_pin)))
        assert base_seen and seen == set(catalog)
        check_sources()
        report.update(admitted_prior_cold_qualified=True, cold=dict(path=str(cold / "final-cold.json"), **pin(cold_raw)),
                      cold_checks=result["checks"], scheduler=scheduler, generations=generations,
                      observer=pin(observer), phases=phases, source_count=len(sources),
                      qualification_nodes=sum(row["node_count"] for row in result["phases"]))
        save()
        print("ADMITTED_PRIOR_CURRENT_NATIVE_60_PHASE_COLD", result["nested_wall_elapsed_ns"], flush=True)

        post = output / "source-bootstrap"
        post_receipt = run("post-bootstrap", [toolchain / "hia-source-bootstrap", "--source", native_source,
                                             "--cold", cold, "--bootstrap", args.build / "bootstrap", "--output", post])
        assert len(post_receipt) == 128 and post_receipt[:8] == b"HIASBOK1"
        assert regular(post / "build.receipt", 128) == post_receipt
        installed = {row["path"]: row for row in post_plan["publications"] if row["flags"] == 1}
        expected_tools = {"cold-inputs.receipt", "hia-source-build", "hia-release-owner", "hia-subprocess", "hia-source-capture", "hia-release-build", "hia-source-bootstrap", "hia-release"}
        if collection_mode:
            expected_tools.add("hia-release-set")
        assert set(installed) == expected_tools
        header = struct.unpack_from("<7Q", post_receipt, 8)
        assert header[:4] == (1, 1, len(sources), len(installed)) and header[-1] == 0
        source_manifest = regular(post / "source.manifest.hiasxm", 1048576)
        tool_manifest = regular(post / "toolchain.manifest.hiasxm", 1048576)
        assert (len(source_manifest), len(tool_manifest)) == header[4:6]
        assert source_manifest == expected_source_manifest
        assert post_receipt[64:96] == sha256(source_manifest).digest() and post_receipt[96:128] == sha256(tool_manifest).digest()
        tool_rows = manifest(tool_manifest)
        assert set(tool_rows) == expected_tools
        for name, expected in tool_rows.items():
            assert pin(regular(post / name, 67108864, mode=installed[name]["mode"])) == expected, name
        assert regular(post / "hia-source-bootstrap") == regular(toolchain / "hia-source-bootstrap")
        inputs = regular(post / "cold-inputs.receipt", 120)
        expected_inputs = b"HIASBIN1" + bytes.fromhex(generations["B3"]["sha256"]) + sha256(cold_raw).digest() + b"HIAADC01" + bytes.fromhex(generations["B3"]["sha256"]) + struct.pack("<Q", len(sources))
        assert inputs == expected_inputs
        owner = regular(post / "process-owner.receipt", 1048576)
        assert len(owner) >= 256 and owner[:8] == b"HIACOR01"
        words = struct.unpack_from("<32Q", owner)
        assert len(owner) == 256 + words[16] * 40 + words[18] * 48
        assert words[6:8] == (180, 3000000000) and words[8] >= 2
        assert words[1] == 0 and words[9] == 0 and words[11:14] == (1, 1, 1)
        assert words[10] == words[14] == words[15] == words[17] == 0
        assert words[21] == 0 and words[22] == 1 and words[24] == 0
        assert words[16] <= 16384 and words[18] <= 4096
        assert words[25:32] == (4096, 16384, 65536, 1, 0, 0, 0)
        assert words[5] == words[4] + 180000000000
        assert words[4] <= words[19] <= words[5] and words[20] == words[19] + 3000000000
        assert words[19] <= words[23] <= words[20]
        assert words[19] - words[4] <= 180000000000 and words[23] - words[19] <= 3000000000
        stages = []
        for stage in post_plan["stages"]:
            folder = post / "build-evidence" / ("s" + str(stage["id"]))
            receipt = regular(folder / "driver.receipt", 64)
            journal_pin = retained_evidence_pin(folder / "evidence.hiaqj")
            assert len(receipt) == 64 and struct.unpack("<4Q", receipt[:32]) == (int.from_bytes(b"HIAQOK01", "little"), stage["nodes"], stage["plan_bytes"], journal_pin["bytes"])
            assert receipt[32:].hex() == journal_pin["sha256"]
            stages.append(dict(id=stage["id"], nodes=stage["nodes"], receipt=pin(receipt), journal=journal_pin))
        check_sources()
        report["post_bootstrap"] = dict(path=str(post), receipt=pin(post_receipt), source_manifest=pin(source_manifest),
                                       tool_manifest=pin(tool_manifest), inputs=pin(inputs), owner=pin(owner), stages=stages,
                                       installed={name: dict(**row, nlink=(post / name).stat().st_nlink) for name, row in tool_rows.items()})
        save()
        print("CURRENT_NATIVE_POST_BOOTSTRAP_PASS", len(tool_rows), flush=True)

        release = output / "release"
        compiler = cold / "qualification/base/B3.flat"
        finalize_raw = run("ordinary-release", [post / "hia-release-build", "--output", release,
                                               "--compiler", compiler, "--cold-report", cold / "final-cold.json", "--source", native_source,
                                               "--timeout-seconds", "1800"], timeout=1830)
        finalize = read_json(finalize_raw)
        package = release / "store.hiapack"
        package_raw = regular(package, package_limit, single_link=False, mode=0o400)
        package_pin = pin(package_raw)
        collection_review = None
        if collection_mode:
            members, collection_review = collection_members(package_raw, finalize.get("sha256"))
            assert finalize == dict(schema="hepta.hia.release-set-finalize.v1", **package_pin,
                                    files=len(members), volumes=collection_review["volumes"],
                                    published=True, source_attested=True)
        else:
            members = package_members(package_raw)
            assert finalize == dict(schema="hepta.hia.release-finalize.v1", **package_pin, files=len(members), published=True, source_attested=True)
        report["ordinary_release"] = dict(path=str(package), **package_pin, files=len(members), nlink=package.stat().st_nlink,
                                          receipt=pin(finalize_raw), source_attested=True)
        if collection_review is not None:
            report["ordinary_release"]["collection"] = collection_review
        save()
        depot = output / "depot"
        depot.mkdir(mode=0o700)
        installed_root = depot / package_pin["sha256"]
        receipts = {}
        for operation in ("install", "verify"):
            entry = post / installer_name if operation == "install" else installed_root / installer_name
            if operation == "verify":
                assert pin(regular(entry, mode=0o500)) == {k: members[installer_name][k] for k in ("bytes", "sha256")}
            raw = run("depot-" + operation, [entry, operation, depot, package_pin["sha256"]], packet_path=package)
            receipt = read_json(raw)
            if collection_mode:
                assert receipt == dict(schema="hepta.hia.release-set-install.v1", **package_pin,
                                       files=len(members), volumes=collection_review["volumes"],
                                       published=operation == "install")
            else:
                assert receipt == dict(schema="hepta.hia.release-install.v1", **package_pin, files=len(members), published=operation == "install")
            receipts[operation] = pin(raw)
        assert stat.S_IMODE(installed_root.stat().st_mode) == 0o500 and installed_root.stat().st_uid == os.geteuid()
        assert {p.name for p in installed_root.iterdir()} == set(members)
        for name, row in members.items():
            raw = regular(installed_root / name, 268435456, mode=row["mode"])
            assert raw == package_raw[row["offset"]:row["offset"] + row["bytes"]], name
        helper = read_json(regular(installed_root / "agent-identity-manifest.json", 4096))
        helper_image = regular(installed_root / "agent-identity.image.bin", 1048576)
        assert helper == dict(schema="hepta.hia.agent-identity-native.v1", source_sha256=sources["examples/hia_bootstrap/agent_identity.hepta"],
                             image_path="agent-identity.image.bin", image_sha256=sha256(helper_image).hexdigest(), compiler_sha256=generations["B3"]["sha256"])
        report["installation"] = dict(root=str(installed_root), receipts=receipts, member_count=len(members),
                                      all_member_bytes_modes_and_identities_match=True, helper=helper)
        save()
        rebuilt = output / "installed-rebuild"
        rebuilt_raw = run("installed-source-rebuild", [installed_root / "hia-release-build", "--output", rebuilt,
                                                       "--compiler", compiler, "--cold-report", cold / "final-cold.json", "--source", native_source,
                                                       "--timeout-seconds", "1800"], timeout=1830)
        assert read_json(rebuilt_raw) == finalize
        assert regular(rebuilt / "store.hiapack", package_limit, single_link=False, mode=0o400) == package_raw
        check_sources()
        assert regular(cold / "final-cold.json") == cold_raw
        for name, expected in tool_rows.items():
            assert pin(regular(post / name)) == expected, name
        after = (json.dumps({name: sha256(regular(source / name)).hexdigest() for name in tracked},
                            sort_keys=True, indent=2) + "\n").encode()
        assert after == source_snapshot_raw
        (output / "SOURCE_AFTER.json").write_bytes(after)
        report.update(source_after=pin(after), qualification_scope="POST_RELEASE_INSTALL_REBUILD_WITH_PREVIOUS_EXACT_NATIVE_COLD",
                      passed=True, installed_whole_source_rebuild_passed=True,
                      installed_rebuild=dict(path=str(rebuilt / "store.hiapack"), **package_pin, receipt=pin(rebuilt_raw)),
                      source_pins_preserved=True, native_product_construction_installation_and_rebuild=True,
                      remaining_scope="Whole Worker, MCP/public facade and final legacy retirement remain separate gates.")
        save()
        print("CURRENT_NATIVE_COLD_INSTALL_REBUILD_CHAIN_PASS", head, len(sources), package_pin["sha256"], flush=True)
    except BaseException:
        report["error"] = traceback.format_exc()
        save()
        raise


if __name__ == "__main__":
    main()
