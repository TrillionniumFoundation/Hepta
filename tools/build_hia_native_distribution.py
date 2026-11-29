"""Build the default command distribution from the matching native cold campaign.

This module is a development frontend. Product source capture, compilation,
release construction and wheel emission execute the HIA owners. No hosted
Python package is installed by this distribution. The explicit reference
adapter remains a separate caller of build_hia_default_release.
"""
from __future__ import annotations

import base64
import csv
from datetime import datetime, timezone
from hashlib import sha256
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import signal
import stat
import struct
import subprocess
import sys
import time
import traceback
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DIST = "hia_core-0.3.0.dist-info"
SCRIPTS = "hia_core-0.3.0.data/scripts/"
WHEEL_NAME = "hia_core-0.3.0-py3-none-linux_x86_64.whl"
METADATA = (b"Metadata-Version: 2.1\nName: hia-core\nVersion: 0.3.0\n"
            b"Summary: HIA Core\nRequires-Python: >=3.11\n\n")
WHEEL = (b"Wheel-Version: 1.0\nGenerator: hepta.hia.native-wheel.v1\n"
         b"Root-Is-Purelib: false\nTag: py3-none-linux_x86_64\n")
WHEEL_SET = WHEEL.replace(b"hepta.hia.native-wheel.v1", b"hepta.hia.native-wheel-set.v1")
SCHEMA = "hepta.hia.native-default-distribution.v1"


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def _json(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            _require(key not in result, "duplicate JSON field: " + key)
            result[key] = value
        return result
    def invalid(value):
        raise ValueError("invalid JSON numeric token: " + value)
    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)


def _identity(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid,
            info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def fingerprint(path):
    """Read an ordinary immutable input without following a redirected path."""
    path = Path(path).absolute()
    _require(not any(p.is_symlink() for p in (path, *path.parents)),
             "native distribution input is redirected: " + str(path))
    before = path.stat(follow_symlinks=False)
    _require(stat.S_ISREG(before.st_mode), "native distribution input is not a file: " + str(path))
    digest, size = sha256(), 0
    descriptor = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, "rb") as stream:
        opened = os.fstat(stream.fileno())
        while part := stream.read(1048576):
            digest.update(part)
            size += len(part)
        after = os.fstat(stream.fileno())
    _require(_identity(before) == _identity(opened) == _identity(after)
             == _identity(path.stat(follow_symlinks=False)) and size == before.st_size,
             "native distribution input changed during readback: " + str(path))
    return {"bytes": size, "sha256": digest.hexdigest(),
            "mode": stat.S_IMODE(before.st_mode), "identity": _identity(before)}


def _content_pin(record):
    return {key: record[key] for key in ("bytes", "sha256")}


def _git_head(root):
    return subprocess.check_output(
        ["/usr/bin/git", "rev-parse", "HEAD"], cwd=root,
        env=dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0"),
        text=True, timeout=20).strip()


class NativeCampaign:
    """Bind the public cold entry's physical outputs, never a fabricated receipt."""
    def __init__(self, source, compiler, cold_report):
        from tools.hia_cold_compiler import read_cold_build_inputs
        from tools.hia_native_cold_chain import manifest

        self.source = Path(source).resolve(strict=True)
        self.cold_report = Path(cold_report).absolute()
        self.compiler = Path(compiler).absolute()
        self.captured = {}
        self.inputs = read_cold_build_inputs(self.cold_report)
        _require(self.inputs.native, "the default distribution requires the complete native cold profile")
        _require(self.compiler == self.inputs.compiler,
                 "default distribution compiler is not the admitted physical B3")
        self.head = _git_head(self.source)
        _require(self.head == self.inputs.source_head,
                 "native distribution source commit differs from the cold campaign")
        self.campaign = self.cold_report.with_suffix(".native-cold")
        campaign = self.read_json(self.campaign / "campaign.json")
        _require(campaign.get("schema") == "hepta.hia.native-cold-development-campaign.v1"
                 and campaign.get("passed") is True and campaign.get("source_head") == self.head
                 and campaign.get("native_report") == {
                     "path": str(self.cold_report), **_pin(self.inputs.report_bytes)}
                 and campaign.get("native_source_manifest") == self.inputs.sources,
                 "default distribution has no matching completed native cold campaign")
        self.preparation = self.campaign / "preparation"
        self.build_directory = self.campaign / "build"
        self.toolchain = self.build_directory / "toolchain"
        self.bootstrap = self.build_directory / "bootstrap"
        prep_path = self.preparation / "report.json"
        prep = self.read_json(prep_path)
        build_path = self.build_directory / "qualification.json"
        build = self.read_json(build_path)
        exported = self.read_json(self.campaign / "export/qualification.json")
        chain = self.read_json(self.campaign / "chain/qualification.json")
        _require(prep.get("passed") is True and prep.get("changed_sources") == []
                 and build.get("passed") is True and exported.get("passed") is True
                 and chain.get("passed") is True and chain.get("whole_cold_qualified") is True,
                 "native build/export/cold preparation did not pass")
        _require(build.get("source_head") == exported.get("source_head")
                 == chain.get("source_head") == self.head
                 and build.get("target_or_successor_compiler_used") is False
                 and build.get("no_python_or_host_compiler_descendant") is True,
                 "native construction has another source or execution domain")
        _require(build.get("preparation") == {"path": str(prep_path),
                 **_content_pin(self.captured[prep_path])}
                 and exported.get("build") == {"path": str(build_path),
                 **_content_pin(self.captured[build_path])},
                 "native campaign receipts do not bind one physical construction")
        _require(exported.get("all_exported_files_exact") is True
                 and exported.get("no_legacy_language_files") is True
                 and exported.get("no_compiled_images") is True,
                 "native source export has not been verified")
        self.native_source = Path(exported["native_only_copy"]).absolute()
        _require(self.native_source.is_relative_to(self.campaign / "export"),
                 "native source export escaped its campaign")
        self.sources = self.read_json(self.preparation / "source-manifest.json")
        _require(self.sources == self.inputs.sources, "native export sources differ from original cold admission")
        source_manifest = self.read(self.preparation / "source-manifest.hiasxm")
        _require(build.get("source_manifest") == _pin(source_manifest)
                 and self.read(self.toolchain / "source.manifest.hiasxm") == source_manifest,
                 "native toolchain has a different source manifest")
        rows = manifest(source_manifest)
        _require(set(rows) == set(self.sources), "native source manifest has a different complete scope")
        for name, expected in rows.items():
            _require(expected["sha256"] == self.sources[name], "native source manifest digest differs: " + name)
            for root in (self.source, self.native_source):
                _require(_content_pin(self.capture(root / name)) == expected,
                         "native physical source differs: " + name)
        actual = {p.relative_to(self.native_source).as_posix()
                  for p in self.native_source.rglob("*") if not p.is_dir()}
        _require(actual == set(self.sources), "native source export has missing or extra members")
        self.installed_tools = build.get("installed")
        _require(type(self.installed_tools) is dict
                 and "hia-source-bootstrap" in self.installed_tools,
                 "native construction omitted the source bootstrap")
        for name, expected in self.installed_tools.items():
            _require(Path(name).name == name
                     and _content_pin(self.capture(self.toolchain / name)) == expected,
                     "native construction tool changed: " + name)
        bootstrap_rows = build.get("bootstrap")
        _require(type(bootstrap_rows) is list and bootstrap_rows,
                 "native construction omitted its historical bootstrap bindings")
        for row in bootstrap_rows:
            path = self.bootstrap / row["name"]
            _require(Path(row["path"]).absolute() == path
                     and _content_pin(self.capture(path)) == _content_pin(row),
                     "native bootstrap input changed")
        self.cold_directory = self.compiler.parent.parent.parent
        original_report = self.cold_directory / "final-cold.json"
        _require(self.read(original_report) == self.inputs.report_bytes,
                 "post-bootstrap cold directory differs from the admitted original report")
        self.source_manifest = source_manifest
        self.verify_unchanged()

    def capture(self, path):
        path = Path(path).absolute()
        row = fingerprint(path)
        if path in self.captured:
            _require(self.captured[path] == row, "native campaign input changed: " + str(path))
        self.captured[path] = row
        return row

    def read(self, path):
        path = Path(path).absolute()
        before = self.capture(path)
        _require(before["bytes"] <= 67108864, "native campaign document exceeds its bounded domain")
        raw = path.read_bytes()
        _require(_pin(raw) == _content_pin(before), "native campaign read changed")
        self.capture(path)
        return raw

    def read_json(self, path):
        return _json(self.read(path))

    def verify_unchanged(self):
        self.inputs.unchanged()
        _require(_git_head(self.source) == self.head, "native source Git HEAD changed")
        for path, expected in tuple(self.captured.items()):
            _require(fingerprint(path) == expected, "native distribution source changed: " + str(path))

    def review(self):
        return {"source_head": self.head, "cold_report": _pin(self.inputs.report_bytes),
                "compiler": _pin(self.inputs.compiler_bytes),
                "native_source": str(self.native_source), "source_count": len(self.sources),
                "physical_inputs": {str(path): _content_pin(row) for path, row in self.captured.items()}}


def _save(path, value):
    pending = path.with_suffix(path.suffix + ".pending")
    with pending.open("w") as stream:
        json.dump(value, stream, sort_keys=True, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(pending, path)


def _native_call(output, label, argv, timeout, report):
    stdout_path, stderr_path = output / (label + ".stdout"), output / (label + ".stderr")
    trace = output / (label + ".exec.trace")
    command = ["/usr/bin/strace", "-D", "-f", "--seccomp-bpf", "-qq",
               "-e", "trace=execve,execveat", "-o", str(trace), "--", *map(str, argv)]
    row = {"label": label, "argv": list(map(str, argv)), "timeout_seconds": timeout,
           "native_descendants_only": False}
    report["calls"].append(row)
    _save(output / "build.json", report)
    started = time.monotonic_ns()
    child = None
    try:
        with stdout_path.open("xb") as stdout, stderr_path.open("xb") as stderr:
            child = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                env={"PATH": "", "LANG": "C", "LC_ALL": "C", "TZ": "UTC"}, start_new_session=True)
            row["pid"] = child.pid
            _save(output / "build.json", report)
            try:
                child.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                row["timed_out"] = True
                os.killpg(child.pid, signal.SIGTERM)
                try:
                    child.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    os.killpg(child.pid, signal.SIGKILL)
                    child.wait()
                raise
        stdout_raw, stderr_raw = stdout_path.read_bytes(), stderr_path.read_bytes()
        _require(child.returncode == 0 and stderr_raw == b"",
                 "native product construction failed: " + label)
        text = trace.read_text()
        execs = [line for line in text.splitlines() if re.search(r"(?:^|\s)execve\(", line)]
        _require(len(execs) == 1 and str(argv[0]) in execs[0]
                 and all("execveat(" not in line or "AT_EMPTY_PATH" in line
                         or "<unfinished ...>" in line for line in text.splitlines()),
                 "native product construction used an unexpected descendant")
        row.update(native_descendants_only=True, execve=1, execveat=text.count("execveat("),
                   trace=_pin(trace.read_bytes()))
        return stdout_raw
    finally:
        row.update(returncode=None if child is None else child.returncode,
                   terminal=child is not None and child.returncode is not None,
                   elapsed_ns=time.monotonic_ns() - started)
        for key, path in (("stdout", stdout_path), ("stderr", stderr_path)):
            if path.exists():
                row[key] = _content_pin(fingerprint(path))
        _save(output / "build.json", report)


def _elf_header(raw, name, executable):
    if not raw.startswith(b"\x7fELF"):
        _require(not executable, "native command is not an ELF: " + name)
        return
    _require(len(raw) >= 64 and raw[:7] == b"\x7fELF\x02\x01\x01"
             and struct.unpack_from("<H", raw, 18)[0] == 62,
             "native member has a different ELF target: " + name)
    offset = struct.unpack_from("<Q", raw, 32)[0]
    extent, count = struct.unpack_from("<HH", raw, 54)
    _require(extent == 56 and count <= 128 and offset + extent * count <= len(raw),
             "native ELF program table is incomplete: " + name)
    _require(all(struct.unpack_from("<I", raw, offset + extent * i)[0] != 3
                 for i in range(count)), "native member requires a hosted interpreter: " + name)


def verify_native_wheel(path, expected_members=None, *, required_profile=None, expected_archive_members=None):
    """Independently read the complete native archive and RECORD."""
    path = Path(path).absolute()
    before = fingerprint(path)
    members, metadata = {}, {}
    with zipfile.ZipFile(path) as archive:
        infos = archive.infolist()
        names = [info.filename for info in infos]
        _require(len(names) == len(set(names)) and 5 <= len(names) <= 388,
                 "native wheel has repeated or missing archive members")
        for info in infos:
            name = info.filename
            relative = PurePosixPath(name)
            _require(not relative.is_absolute() and all(part not in ("", ".", "..")
                     for part in relative.parts) and not info.is_dir()
                     and info.compress_type == zipfile.ZIP_STORED and info.flag_bits & 1 == 0,
                     "native wheel has an unsupported or escaping member")
            _require(not name.lower().endswith((".py", ".pyc", ".pyo", ".pth", ".rs", ".sh"))
                     and not name.endswith("/entry_points.txt"),
                     "native wheel contains a hosted language or script launcher")
            mode = info.external_attr >> 16
            _require(stat.S_ISREG(mode) and stat.S_IMODE(mode) in (0o400, 0o500),
                     "native wheel has another member kind or mode")
            h, size, prefix = sha256(), 0, bytearray()
            with archive.open(info) as stream:
                while part := stream.read(1048576):
                    h.update(part)
                    size += len(part)
                    if len(prefix) < 1048576:
                        prefix.extend(part[:1048576 - len(prefix)])
            _require(size == info.file_size and not bytes(prefix).startswith(b"#!"),
                     "native wheel member has a different size or script body")
            row = {"bytes": size, "sha256": h.hexdigest(), "mode": stat.S_IMODE(mode)}
            if name.startswith(SCRIPTS):
                leaf = name[len(SCRIPTS):]
                _require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", leaf) is not None,
                         "native wheel command path differs")
                _elf_header(bytes(prefix), leaf, bool(row["mode"] & 0o111))
                members[leaf] = row
            else:
                _require(name.startswith(DIST + "/") and name.count("/") == 1
                         and row["mode"] == 0o400 and size <= 16777216,
                         "native wheel has a member outside its complete command profile")
                metadata[name[len(DIST) + 1:]] = archive.read(info)
        _require("hia" in members and members["hia"]["mode"] == 0o500,
                 "native wheel omitted the public command")
        _require(metadata.get("METADATA") == METADATA and metadata.get("WHEEL") in (WHEEL, WHEEL_SET),
                 "native wheel metadata differs from the PEP 517 contract")
        _require(set(metadata) == {"METADATA", "WHEEL", "native-package.json", "RECORD"},
                 "native wheel metadata inventory differs")
        rows = list(csv.reader(io.StringIO(metadata["RECORD"].decode("utf-8"), newline="")))
        _require(len(rows) == len(infos) and all(len(row) == 3 for row in rows)
                 and len({row[0] for row in rows}) == len(rows)
                 and {row[0] for row in rows} == set(names),
                 "native wheel RECORD has a different complete member scope")
        pins = {SCRIPTS + n: row for n, row in members.items()}
        pins.update({DIST + "/" + n: {**_pin(raw), "mode": 0o400} for n, raw in metadata.items()})
        for name, digest, size in rows:
            if name == DIST + "/RECORD":
                _require(digest == size == "", "native RECORD self row is not empty")
            else:
                wanted = "sha256=" + base64.urlsafe_b64encode(
                    bytes.fromhex(pins[name]["sha256"])).rstrip(b"=").decode("ascii")
                _require(digest == wanted and size == str(pins[name]["bytes"]),
                         "native wheel RECORD does not bind a complete member")
        provenance = _json(metadata["native-package.json"])
        _require(type(provenance) is dict, "native wheel provenance is not an object")
        schema = provenance.get("schema")
        if schema == "hepta.hia.native-wheel-package.v1":
            profile = "legacy"
            expected_fields = {"schema", "package_sha256", "package_bytes", "member_count"}
            expected_metadata = WHEEL
        elif schema == "hepta.hia.native-wheel-set-package.v1":
            profile = "collection"
            expected_fields = {"schema", "package_sha256", "package_bytes", "member_count",
                               "volumes", "original_dispatcher_sha256", "wheel_dispatcher_sha256"}
            expected_metadata = WHEEL_SET
            _require(type(provenance.get("volumes")) is int and 1 <= provenance["volumes"] <= 4
                     and provenance["wheel_dispatcher_sha256"] == members["hia"]["sha256"],
                     "native collection provenance differs from its actual dispatcher")
        else:
            raise ValueError("unrecognized native wheel provenance")
        _require(set(provenance) == expected_fields
                 and type(provenance.get("member_count")) is int
                 and provenance["member_count"] == len(members)
                 and metadata["WHEEL"] == expected_metadata
                 and (required_profile is None or profile == required_profile),
                 "native wheel complete profile differs")
        for field in ("package_sha256", "original_dispatcher_sha256", "wheel_dispatcher_sha256"):
            if field in provenance:
                _require(type(provenance[field]) is str
                         and re.fullmatch(r"[0-9a-f]{64}", provenance[field]) is not None,
                         "native wheel provenance contains an incomplete digest")
        _require(type(provenance.get("package_bytes")) is int
                 and 24 <= provenance["package_bytes"] <= (1073872896 if profile == "collection" else 268435456),
                 "native wheel package extent differs")
        if expected_archive_members is not None:
            _require(pins == expected_archive_members,
                     "native wheel differs from its complete source-qualified archive inventory")
        if expected_members is not None:
            _require(members == expected_members,
                     "native wheel differs from the complete source-qualified release inventory")
    _require(fingerprint(path) == before, "native wheel changed during complete readback")
    return {"wheel": _content_pin(before), "members": members,
            "member_count": len(members), "archive_members": len(infos), "archive_member_pins": pins,
            "provenance": provenance, "profile": profile, "no_hosted_runtime_files": True}


def prepare_metadata(metadata_directory):
    from tools.build_hia_native_command_wheel import expected_wheel_metadata
    metadata, wheel_metadata = expected_wheel_metadata(ROOT)
    _require(metadata == METADATA and wheel_metadata == WHEEL_SET,
             "selected native source has another default metadata profile")
    destination = Path(metadata_directory) / DIST
    destination.mkdir(parents=True, exist_ok=False)
    (destination / "METADATA").write_bytes(metadata)
    (destination / "WHEEL").write_bytes(wheel_metadata)
    return DIST


def validate_prepared_metadata(metadata_directory):
    if metadata_directory is None:
        return
    root = Path(metadata_directory)
    if root.name != DIST:
        root = root / DIST
    _require((root / "METADATA").read_bytes() == METADATA
             and (root / "WHEEL").read_bytes() == WHEEL_SET,
             "prepared metadata differs from the default native wheel")
    _require({p.name for p in root.iterdir()} == {"METADATA", "WHEEL"},
             "prepared native metadata has unexpected additional files")


def build(output, compiler, cold_report):
    """Build a complete native command wheel with the unchanged public input shape."""
    _require(not sys.flags.optimize, "native distribution requires enabled qualification assertions")
    _require(sys.platform == "linux" and os.uname().machine == "x86_64",
             "default native distribution requires Linux x86-64")
    output = Path(output).absolute()
    output.mkdir(mode=0o700, parents=False, exist_ok=False)
    report = {"schema": SCHEMA, "passed": False, "profile": "complete-native-command-distribution",
              "started_utc": datetime.now(timezone.utc).isoformat(), "calls": [],
              "whole_native_delivery_qualified": False}
    _save(output / "build.json", report)
    campaign = None
    try:
        campaign = NativeCampaign(ROOT, compiler, cold_report)
        report["campaign"] = campaign.review()
        _save(output / "build.json", report)
        post = output / "source-bootstrap"
        raw = _native_call(output, "post-bootstrap", [
            campaign.toolchain / "hia-source-bootstrap", "--source", campaign.native_source,
            "--cold", campaign.cold_directory, "--bootstrap", campaign.bootstrap,
            "--output", post], 360, report)
        _require(len(raw) == 128 and raw[:8] == b"HIASBOK1"
                 and (post / "build.receipt").read_bytes() == raw,
                 "native post-bootstrap did not return its exact receipt")
        from tools.hia_native_cold_chain import manifest
        source_manifest = campaign.read(post / "source.manifest.hiasxm")
        tool_manifest = campaign.read(post / "toolchain.manifest.hiasxm")
        header = struct.unpack_from("<7Q", raw, 8)
        post_plan = campaign.read_json(ROOT / "examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json")
        publications = {row["path"]: row for row in post_plan["publications"] if row["flags"] == 1}
        _require(header[:4] == (1, len(post_plan["stages"]), len(campaign.sources), len(publications))
                 and header[4:6] == (len(source_manifest), len(tool_manifest)) and header[6] == 0
                 and raw[64:96] == sha256(source_manifest).digest()
                 and raw[96:128] == sha256(tool_manifest).digest()
                 and source_manifest == campaign.source_manifest,
                 "native post-bootstrap source/tool receipt differs from the captured plan")
        tools = manifest(tool_manifest)
        _require(set(tools) == set(publications), "native post-bootstrap publications differ")
        for name, expected in tools.items():
            row = campaign.capture(post / name)
            _require(_content_pin(row) == expected and row["mode"] == publications[name]["mode"],
                     "native post-bootstrap product changed: " + name)
        inputs = (b"HIASBIN1" + bytes.fromhex(sha256(campaign.inputs.compiler_bytes).hexdigest())
                  + sha256(campaign.inputs.report_bytes).digest() + b"HIAADC01"
                  + sha256(campaign.inputs.compiler_bytes).digest()
                  + struct.pack("<Q", len(campaign.sources)))
        _require(campaign.read(post / "cold-inputs.receipt") == inputs,
                 "native post-bootstrap did not admit the original complete cold")
        campaign.verify_unchanged()
        release = output / "release"
        raw = _native_call(output, "ordinary-release", [
            post / "hia-release-build", "--output", release, "--compiler", campaign.compiler,
            "--cold-report", campaign.cold_directory / "final-cold.json",
            "--source", campaign.native_source, "--timeout-seconds", "1800"], 1830, report)
        finalizer = _json(raw)
        package = release / "store.hiapack"
        package_pin = _content_pin(campaign.capture(package))
        _require(finalizer.get("schema") in (
                     "hepta.hia.release-finalize.v1", "hepta.hia.release-set-finalize.v1")
                 and finalizer.get("published") is True and finalizer.get("source_attested") is True
                 and {key: finalizer.get(key) for key in ("bytes", "sha256")} == package_pin,
                 "native release did not publish its exact source-attested package")
        report["release"] = {"path": str(package), **package_pin, "finalizer": finalizer}
        _save(output / "build.json", report)
        from tools.build_hia_native_command_wheel import build as native_wheel
        wheel = Path(native_wheel(ROOT, package, package_pin["sha256"],
                    campaign.compiler, sha256(campaign.inputs.compiler_bytes).hexdigest(),
                    campaign.cold_directory / "final-cold.json",
                    sha256(campaign.inputs.report_bytes).hexdigest(), output / "wheel")).absolute()
        _require(wheel.parent == output / "wheel" and wheel.name == WHEEL_NAME,
                 "native wheel producer returned another output path")
        producer_path = output / "wheel/build.json"
        producer_pin = fingerprint(producer_path)
        producer = _json(producer_path.read_bytes())
        _require(all(producer.get(key) is True for key in (
                     "passed", "native_zip_all_bytes", "complete_release_members_preserved",
                     "source_and_inputs_unchanged"))
                 and _content_pin(producer["package"]) == package_pin
                 and _content_pin(producer["compiler"]) == _pin(campaign.inputs.compiler_bytes)
                 and _content_pin(producer["cold"]) == _pin(campaign.inputs.report_bytes),
                 "native wheel producer lost its actual product/input binding")
        dispatch = producer["dispatch_qualification"]
        _require(all(dispatch.get(key) is True for key in (
                     "passed", "exact_native_v2_cold_admitted", "ordinary_reproduced_equal",
                     "source_seed_reproduces_current_B3", "original_180_plus_3_gate_unchanged",
                     "only_dispatcher_changed", "original_source_and_release_unchanged"))
                 and dispatch["source_manifest"] == campaign.sources,
                 "native wheel did not retain its complete source/dispatcher qualification")
        expected = {}
        for row in producer["wheel_members"]:
            _require(set(row) == {"name", "mode", "bytes", "sha256"} and row["name"] not in expected,
                     "native wheel producer repeated or shortened a member")
            expected[row["name"]] = {key: row[key] for key in ("mode", "bytes", "sha256")}
        archive = verify_native_wheel(wheel, required_profile="collection",
                                      expected_archive_members=expected)
        _require(archive["wheel"] == _content_pin(producer["wheel"])
                 and _content_pin(archive["members"]["hia"]) == producer["wheel_dispatch"]
                 and archive["provenance"]["package_sha256"] == package_pin["sha256"]
                 and archive["provenance"]["package_bytes"] == package_pin["bytes"]
                 and fingerprint(producer_path) == producer_pin,
                 "native wheel readback differs from its actual production report")
        report["native_wheel_build"] = _content_pin(producer_pin)
        report["archive_readback"] = archive
        campaign.verify_unchanged()
        report.update(passed=True, terminal_inputs_unchanged=True,
                      finished_utc=datetime.now(timezone.utc).isoformat(), wheel=str(wheel))
        _save(output / "build.json", report)
        return wheel
    except BaseException:
        report["error"] = traceback.format_exc()
        raise
    finally:
        if campaign is not None:
            try:
                campaign.verify_unchanged()
            except BaseException:
                report["passed"] = False
                report["terminal_input_error"] = traceback.format_exc()
                _save(output / "build.json", report)
                raise
        _save(output / "build.json", report)
