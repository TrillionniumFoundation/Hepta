"""Qualify current-cold encoder installation, Worker selection and rollback.

This gate creates a fresh private release root. Native release tools install and
select immutable packages; the existing scalar-call qualifier executes actual
Worker processes. The extended CI gate also replays the two borrowed-buffer
proofs against the selected package before rollback. The host still supervises the gate and Worker transport. No
system service or pre-existing release root is changed.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import struct
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tools.build_hia_json_preflight import admit_cold_build, current_sources

SCHEMA = "hepta.hia.machine-encoding-release-qualification.v1"
PROFILE = "hepta.hia.machine-encoding-release-profile.v1"
CASES = ("repeated", "depth4")


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def wire(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def save(path, value):
    with path.open("xb") as stream:
        stream.write(wire(value))


def package(files):
    """Host transport; the native installer independently admits the package."""
    require(type(files) is dict and 1 <= len(files) <= 256, "invalid package member count")
    data = bytearray(b"HIAREL01" + struct.pack("<2Q", len(files), 0))
    for name, raw in files.items():
        require(type(name) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,126}", name)
                and type(raw) is bytes, "invalid package member")
        label = name.encode("ascii")
        data += struct.pack("<3Q", len(label), 0o400, len(raw)) + label + raw
        require(len(data) <= 64 << 20, "release exceeds native package limit")
    return bytes(data)


def worker_selection(directory, files, source_pin):
    """Consume only the exact native-verified, source-bound release profile."""
    require(set(p.name for p in directory.iterdir()) == set(files), "installed members differ")
    for name, raw in files.items():
        path = directory / name
        info = path.lstat()
        require(stat.S_ISREG(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o400
                and path.read_bytes() == raw, "installed member identity differs")
    profile = json.loads(files["profile.json"])
    require(type(profile) is dict and set(profile) == {"schema", "source_manifest_sha256", "encoder"}
            and profile["schema"] == PROFILE and profile["source_manifest_sha256"] == source_pin,
            "release profile does not bind the admitted source")
    if profile["encoder"] is None:
        require(set(files) == {"profile.json"}, "reference profile contains an encoder")
        return {}
    require(set(files) == {"profile.json", "manifest.json", "machine-encoding.image.bin"}
            and type(profile["encoder"]) is str
            and profile["encoder"] == digest(files["manifest.json"]), "encoder profile pin differs")
    return {"encoding_manifest": str(directory / "manifest.json"),
            "encoding_manifest_sha256": profile["encoder"]}


class ReleaseTools:
    def __init__(self, output, installer, selector):
        self.output = output
        self.root = output / "releases"
        self.root.mkdir(mode=0o700)
        self.images = {"install": installer.read_bytes(), "select": selector.read_bytes()}
        self.records = []
        self.sequence, self.current, self.previous = 0, None, None

    def call(self, tool, args, raw=b"", *, expected=0):
        from hepta.hia_program_selfhost import _sealed_executable
        directory = self.output / ("release-call-%03d" % len(self.records))
        directory.mkdir(mode=0o700)
        row = {"tool": tool, "arguments": list(map(str, args)), "expected_exit": expected,
               "image_sha256": digest(self.images[tool]), "input_sha256": digest(raw),
               "wall_limit_seconds": 30}
        self.records.append(row)
        (directory / "stdin.bin").write_bytes(raw)
        stdout = stderr = b""
        fd, row["kernel_seals"] = _sealed_executable(self.images[tool])
        try:
            result = subprocess.run(["/proc/self/fd/" + str(fd), *map(str, args)], input=raw,
                                    cwd=self.output, env={"PATH": ""}, pass_fds=(fd,),
                                    capture_output=True, timeout=30)
            stdout, stderr = result.stdout, result.stderr
            row["returncode"] = result.returncode
            require(result.returncode == expected and not stderr and (not expected or not stdout),
                    "native release command did not return its expected clean result")
            row["receipt"] = json.loads(stdout) if not expected else None
            return row["receipt"]
        except subprocess.TimeoutExpired as error:
            stdout, stderr = error.stdout or b"", error.stderr or b""
            row["timed_out"] = True
            raise
        finally:
            os.close(fd)
            (directory / "stdout.bin").write_bytes(stdout)
            (directory / "stderr.bin").write_bytes(stderr)
            row.update(stdout_sha256=digest(stdout), stderr_sha256=digest(stderr))
            save(directory / "process.json", row)

    def install(self, data, count, *, verify=False):
        pin = digest(data)
        result = self.call("install", ["verify" if verify else "install", self.root, pin], data)
        require(result == {"schema": "hepta.hia.release-install.v1", "sha256": pin,
                           "files": count, "bytes": len(data), "published": not verify},
                "native installation receipt differs")
        return pin

    def select(self, operation, data=b""):
        args = [operation, self.root]
        if operation != "status":
            args += [str(self.sequence), self.current or "-"]
            if operation != "verify":
                args.append(digest(data))
        result = self.call("select", args, data)
        if operation in ("activate", "rollback"):
            self.previous, self.current = self.current, digest(data)
            self.sequence += 1
        require(result == {"schema": "hepta.hia.release-selection.v1", "operation": operation,
                           "sequence": self.sequence, "current": self.current,
                           "previous": self.previous, "release_verified": operation != "status"},
                "native selection receipt differs")
        return result


def summarize_case(directory, result, encoding):
    from hepta.hia_agent_store import wire as request_wire
    require(result.get("complete") is True and result.get("transport") == "worker"
            and result.get("case") in CASES and result.get("actual_owned_children") == 3
            and result.get("retained_query_sets") == 9
            and result.get("repeated_emit_proof_evaluate_adopt_replayed") is True
            and result.get("durable_lease_reopened") is True
            and result.get("released_lease_rejected") == "E_HIA_LEASE",
            "Worker qualification incomplete")
    require(("machine_encoding" in result) == bool(encoding), "Worker used a different encoder selection")
    if encoding:
        require(result["machine_encoding"]["manifest_sha256"] == encoding["encoding_manifest_sha256"],
                "Worker encoder pin differs")
    records = json.loads((directory / "tool-records.json").read_bytes())
    invocations = sorted(directory.glob("worker-*/process.json"))
    require(records and len(records) == len(invocations), "Worker invocation accounting incomplete")
    images = set()
    for record, invocation in zip(records, invocations):
        process = json.loads(invocation.read_bytes())
        require(process.get("returncode") == 0 and process.get("timed_out") is False,
                "Worker invocation failed")
        stdout = invocation.with_name("stdout.bin").read_bytes()
        stderr = invocation.with_name("stderr.bin").read_bytes()
        request = json.loads(invocation.with_name("stdin.json").read_bytes())
        request_pin = request.pop("request_sha256")
        terminal = json.loads(stdout)
        require(not stderr and process["stdout_sha256"] == digest(stdout)
                and process["stderr_sha256"] == digest(stderr)
                and terminal["response"] == record["response"] and terminal["complete"] is True
                and terminal["tool"] == record["tool"] == request["tool"]
                and record["arguments"] == request["arguments"]
                and terminal["request_sha256"] == request_pin == digest(request_wire(request))
                and all(terminal[name] == result["installation"][name]
                        for name in ("worker_sha256", "backend_sha256", "catalog_sha256")),
                "Worker report accounting differs")
        if record["tool"] == "hia_emit":
            image_pin = record["response"]["result"]["native_artifact"]["sha256"]
            require(re.fullmatch(r"[0-9a-f]{64}", image_pin)
                    and digest((directory / "state/artifacts" / image_pin).read_bytes()) == image_pin,
                    "retained emitted image differs")
            images.add(image_pin)
    require(len(images) == 1, "original emit and replay did not retain one exact image")
    return {"case": result["case"], "complete": True, "worker_calls": len(records),
            "native_image_sha256": images.pop(), "installation": result["installation"],
            "owned_execution_children": result["actual_owned_children"],
            "report_sha256": digest((directory / "report.json").read_bytes())}


def check_borrowed_pair(rows, expected_profiles, scalar_backend):
    require([row["execution_profile"] for row in rows] == list(expected_profiles)
            and len(rows) == 2, "both borrowed profiles are required in order")
    for row in rows:
        require(row["complete"] is True and row["worker_requests"] == 27
                and row["actual_owned_children"] == 3 and row["fresh_solver_replays"] == 50,
                "incomplete borrowed execution or solver replay")
    require(len({scalar_backend, *(row["installation"]["backend_sha256"] for row in rows)}) == 3
            and len({row["acceptance_profile"]["sha256"] for row in rows}) == 2
            and len({row["native_artifact_sha256"] for row in rows}) == 2
            and len({row["target_buffer_sha256"] for row in rows}) == 2,
            "borrowed selection or outputs collapsed")


def check_borrowed(output, stage, options, checkout, image_pin):
    from hepta.hia_scalar_call_execution_scope import BORROWED_PROFILES
    from tools.hia_borrowed_release_replay import inspect
    from tools.qualify_hia_agent_borrowed_execution import qualify as run_borrowed

    manifest = Path(options["encoding_manifest"])
    pin = options["encoding_manifest_sha256"]
    rows = []
    stage["borrowed"] = rows
    for profile in BORROWED_PROFILES:
        directory = output / ("stage-1-" + profile)
        directory.mkdir(mode=0o700)
        run_borrowed(directory, profile, manifest, pin, checkout["head"])
        rows.append(inspect(directory, profile, checkout=checkout, manifest=manifest,
                            manifest_pin=pin, image_pin=image_pin))
    check_borrowed_pair(rows, BORROWED_PROFILES, stage["cases"][0]["installation"]["backend_sha256"])


def qualify(output, compiler, cold_report, *, expected_head=None,
            source_builder_manifest=None, source_builder_manifest_sha256=None, include_borrowed=False):
    from tools.build_hia_machine_encoding import build as build_encoder
    from tools.build_hia_release_install import build as build_installer
    from tools.build_hia_release_selection import build as build_selector
    from tools.qualify_hia_agent_scalar_call_execution import run_case
    from tools.qualify_hia_capability_trace import checkout_identity

    require((source_builder_manifest is None) == (source_builder_manifest_sha256 is None),
            "source-builder manifest and SHA256 must be selected together")
    require(not include_borrowed or expected_head is not None, "borrowed gate requires a pinned checkout")
    output, compiler, cold_report = map(lambda p: Path(p).resolve(), (output, compiler, cold_report))
    require(not output.is_relative_to(ROOT), "release qualification output must be outside the source checkout")
    compiler_raw, cold_raw = compiler.read_bytes(), cold_report.read_bytes()
    sources = admit_cold_build(compiler_raw, cold_raw)
    checkout = checkout_identity(expected_head, required_sources=tuple(sources))
    source_pin = digest(wire(sources))
    capture = None
    if source_builder_manifest is not None:
        from tools.build_hia_cli_native import _native_selection
        from tools.hia_encoder_release_build import verify as verify_build
        capture = _native_selection(source_builder_manifest, source_builder_manifest_sha256,
                                    compiler_raw, cold_raw, sources)
    output.mkdir(mode=0o700)
    started = time.monotonic()
    report = {"schema": SCHEMA, "status": "FAIL", "source_manifest_sha256": source_pin,
              "cold_report_sha256": digest(cold_raw), "compiler_sha256": digest(compiler_raw),
              "source_checkout": checkout, "stages": [], "native_release_calls": [],
              "whole_toolchain_native": False, "system_default_changed": False,
              "runtime_mcp_qualified": False, "worker_source": "current-cold-source-checkout"}
    if include_borrowed:
        report["schema"] = "hepta.hia.machine-encoding-release-qualification.v2"
    release = None
    try:
        selected = {"source_builder_manifest": source_builder_manifest,
                    "source_builder_manifest_sha256": source_builder_manifest_sha256}
        manifest = build_encoder(output / "encoder", compiler, cold_report, **selected)
        installer = build_installer(output / "installer", compiler, cold_report, native_pack=capture is not None,
                                    **selected)
        selector = build_selector(output / "selector", compiler, cold_report, **selected)
        manifest_raw = manifest.read_bytes()
        value = json.loads(manifest_raw)
        image = (manifest.parent / value["image_path"]).read_bytes()
        require(value["image_path"] == "machine-encoding.image.bin"
                and value["image_sha256"] == digest(image), "built encoder identity differs")
        report["encoding_manifest_sha256"] = digest(manifest_raw)
        report["build_records"] = {}
        for name in ("encoder", "installer", "selector"):
            build_raw = (output / name / "build.json").read_bytes()
            build = json.loads(build_raw)
            require(build["source_manifest"] == sources and build["cold_report_sha256"] == digest(cold_raw),
                    "release members do not share the cold source contract")
            report["build_records"][name] = digest(build_raw)
        if capture is not None:
            before = verify_build(output, report["build_records"], capture, digest(compiler_raw), manifest_raw)
        # The envelope is available in v2 and v3. The unselected reference
        # and legacy v1 path retain their historical transport.
        native_packages = capture is not None and "source_envelope" in capture
        if native_packages:
            from tools import hia_encoder_package
            members, packages, package_proof = hia_encoder_package.produce(
                output, manifest_raw, image, capture, sources)
        else:
            reference = {"profile.json": wire({"schema": PROFILE, "source_manifest_sha256": source_pin,
                                               "encoder": None})}
            encoded = {"profile.json": wire({"schema": PROFILE, "source_manifest_sha256": source_pin,
                                             "encoder": digest(manifest_raw)}),
                       "manifest.json": manifest_raw, "machine-encoding.image.bin": image}
            members = (reference, encoded)
            packages = tuple(package(files) for files in members)
        release = ReleaseTools(output, installer, selector)
        release.select("status")
        for index, data in enumerate(packages):
            (output / ("package-%d.hiapack" % index)).write_bytes(data)
            release.install(data, len(members[index]))
            release.install(data, len(members[index]), verify=True)
        # The current sequence and a changed package must both be refused before selection changes.
        controls = output / "refused-install"
        controls.mkdir(mode=0o700)
        release.call("install", ["install", controls, digest(packages[1])],
                     packages[1][:-1] + bytes([packages[1][-1] ^ 1]), expected=11)
        require(not list(controls.iterdir()), "refused package created an installation")
        for stage_index, (operation, index) in enumerate((("activate", 0), ("activate", 1), ("rollback", 0))):
            data = packages[index]
            release.select(operation, data)
            release.select("verify", data)
            state_before = (release.root / ".hia-selection.current").read_bytes()
            release.call("select", ["activate", release.root, str(release.sequence - 1),
                         release.previous or "-", digest(packages[1 - index])],
                         packages[1 - index], expected=19)
            require((release.root / ".hia-selection.current").read_bytes() == state_before,
                    "stale selection changed current release")
            stage = {"operation": operation, "release_sha256": release.current,
                     "sequence": release.sequence, "cases": []}
            report["stages"].append(stage)
            options = worker_selection(release.root / release.current, members[index], source_pin)
            for case in CASES:
                directory = output / ("stage-%d-%s" % (stage_index, case))
                directory.mkdir(mode=0o700)
                result = run_case(directory, case, transport="worker", expected_head=expected_head, **options)
                stage["cases"].append(summarize_case(directory, result, options))
            if include_borrowed and index == 1:
                check_borrowed(output, stage, options, checkout, digest(image))
                require((release.root / ".hia-selection.current").read_bytes() == state_before,
                        "borrowed run changed selected release")
            require(worker_selection(release.root / release.current, members[index], source_pin) == options,
                    "installed selection changed during Worker calls")
            release.select("verify", data)
        for case in CASES:
            rows = [next(row for row in stage["cases"] if row["case"] == case) for stage in report["stages"]]
            require(len({row["native_image_sha256"] for row in rows}) == 1,
                    "encoder selection or rollback changed the original emitted image")
            identities = [row["installation"] for row in rows]
            require(identities[0] == identities[2] and identities[0]["backend_sha256"] != identities[1]["backend_sha256"],
                    "Worker backend identity did not select and roll back the encoder")
        if capture is not None:
            after = verify_build(output, report["build_records"], capture, digest(compiler_raw), manifest_raw)
            require(after == before, "selected build differs after rollback")
            report["native_build_readback"] = after
        for i, expected in enumerate(packages):
            stored = output / f"package-{i}.hiapack"
            require(stored.resolve(strict=True) == stored and stored.is_file()
                    and stored.read_bytes() == expected, "retained release stream changed")
        if native_packages:
            proof = hia_encoder_package.readback(output, members, capture, sources, packages)
            require(proof == package_proof, "selected package writer changed after rollback")
            report["native_package_writer"] = proof
        require(all(digest((output / name / "build.json").read_bytes()) == pin
                    for name, pin in report["build_records"].items()), "release build record changed")
        require(compiler.read_bytes() == compiler_raw and cold_report.read_bytes() == cold_raw
                and current_sources() == sources
                and checkout_identity(expected_head, required_sources=tuple(sources)) == checkout,
                "cold compiler or source changed during release qualification")
        scalar = [row for stage in report["stages"] for row in stage["cases"]]
        borrowed = report["stages"][1]["borrowed"] if include_borrowed else []
        if include_borrowed:
            report["borrowed_solver_replays"] = sum(row["fresh_solver_replays"] for row in borrowed)
        report.update(status="PASS", worker_calls=sum(row["worker_calls"] for row in scalar)
                      + sum(row["worker_requests"] for row in borrowed),
                      actual_owned_children=sum(row["owned_execution_children"] for row in scalar)
                      + sum(row["actual_owned_children"] for row in borrowed),
                      same_native_images_after_selection_and_rollback=True, source_stable=True)
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        if release is not None:
            report["native_release_calls"] = release.records
        report["seconds"] = time.monotonic() - started
        save(output / "report.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("compiler", "cold-report", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--expected-head")
    parser.add_argument("--source-builder-manifest", type=Path)
    parser.add_argument("--source-builder-manifest-sha256")
    parser.add_argument("--include-borrowed", action="store_true",
                        help="check both borrowed profiles and replay their proofs before rollback")
    args = parser.parse_args()
    result = qualify(args.output, args.compiler, args.cold_report, expected_head=args.expected_head,
                     include_borrowed=args.include_borrowed,
                     source_builder_manifest=args.source_builder_manifest,
                     source_builder_manifest_sha256=args.source_builder_manifest_sha256)
    print(json.dumps({key: result[key] for key in ("schema", "status", "worker_calls", "seconds")}))


if __name__ == "__main__":
    main()
