"""Construct a bound installation entry from exact HIA component sources.

The native programs own source capture, execution and binding. This development
driver retains their actual bytes and tests; it does not issue a cold receipt
or authorize a complete Worker subject.
"""
from __future__ import annotations

import argparse
import ast
from contextlib import contextmanager
from hashlib import sha256
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import time
import traceback
import types
import unittest

HERE = Path(__file__).resolve().parent
CORE_ROOT = HERE.parents[1]
if str(CORE_ROOT) not in sys.path:
    sys.path.insert(0, str(CORE_ROOT))

from experiments.hia_native_worker_release_recovery_v1 import collection_contract as native
from experiments.hia_native_worker_release_recovery_v1 import source_admission as admission
from experiments.hia_native_worker_release_recovery_v1 import qualify_collection as current
from experiments.hia_native_worker_install_recovery_v1 import qualify_owner as owner

PROGRAMS = (
    "source_capture", "source_capture_packer", "subprocess", "subprocess_packer",
    "worker_install_entry", "worker_install_entry_packer", "worker_install_entry_bind",
)
CAPABILITIES = (
    "hia-worker-install-owner", "hia-subprocess", "hia-source-build", "hia-source-capture",
)
AUTHOR_FILES = ("__init__.py", "qualify_entry.py")
ENTRY_LAYOUT = {"prefix_bytes": 976, "pins": 824, "metadata": 952,
                "holes": {"policy_hole": 428, "sha_hole": 797}}
DEPENDENCY = {"commit": "09c160d340dfb22d5a37e307f4dbee1748cf02f6",
              "tree": "53891d1dbe96f93a959501a536c0d21bb2f806c1"}


def require(value, message):
    if not value:
        raise admission.SourceRefused(message)


def capture_author():
    return {name: admission.pin(admission.capture(
        HERE, name, owner.source_pin(admission.read_regular(HERE / name)))) for name in AUTHOR_FILES}


def load_inputs():
    raw = admission.read_regular(HERE / "SOURCE_PINS.json")
    value = json.loads(raw, object_pairs_hook=admission.unique_object)
    require(value["core"] == {"commit": admission.CORE_COMMIT, "tree": admission.CORE_TREE}
            and value["historical"] == {"commit": admission.HISTORICAL_COMMIT,
                                       "tree": admission.HISTORICAL_TREE}
            and value["dependency_source"] == DEPENDENCY
            and value["whole_worker_release_qualified"] is False
            and value["subject_publication_authorized"] is False,
            "bound entry source profile differs")
    captured = {p: admission.capture(HERE / "historical", p, expected)
                for p, expected in value["component_files"].items()}
    dependencies = {p: admission.pin(admission.capture(CORE_ROOT, p, expected))
                    for p, expected in value["dependency_files"].items()}
    return value, raw, captured, dependencies


def capture_frame(directory, rows, *, tag=b"HIANAM01", native_lengths=False):
    """Frame independent expected pins; the native owner reads each source."""
    require(type(directory) is int and directory >= 0, "invalid captured directory")
    require(1 <= len(rows) <= 128 and len(tag) == 8, "capture group extent differs")
    frame = bytearray(struct.pack("<8sQ8sQ", b"HIACAP02" if native_lengths else b"HIACAP01",
                                  directory, tag, len(rows)))
    for path, alias, raw in rows:
        path, alias = path.encode("ascii"), alias.encode("ascii")
        frame += struct.pack("<3Q", len(path), len(alias), 0 if native_lengths else len(raw))
        frame += sha256(raw).digest() + path + alias
    return bytes(frame)


def named_packet(rows, tag=b"HIANAM01"):
    if tag == b"HIARAW01":
        require(len(rows) == 1, "raw capture requires one source")
        return rows[0][2]
    return (struct.pack("<8sQ", tag, len(rows))
            + b"".join(struct.pack("<2Q", len(alias.encode("ascii")), len(raw))
                       + alias.encode("ascii") + raw for _, alias, raw in rows))


def entry_elf(packer, policy, hasher, source_view):
    labels = (("policy_hole", 0), ("sha_hole", 1),
              ("entry_pins", 2), ("entry_metadata", 3))
    prefix, locations, _ = native.template(
        source_view, "tools/hia_worker_install_entry_syscalls.S", labels)
    layout = {"prefix_bytes": len(prefix), "pins": locations["entry_pins"],
              "metadata": locations["entry_metadata"],
              "holes": {k: locations[k] for k in ("policy_hole", "sha_hole")}}
    require(layout == ENTRY_LAYOUT, "original entry adapter layout differs")
    actual = native.Native(packer).invoke(
        struct.pack("<8s2Q", b"HIAENPK1", len(policy), len(hasher)) + policy + hasher)
    expected = bytearray(prefix + policy + hasher)
    struct.pack_into("<2Q", expected, 96, len(expected), len(expected))
    struct.pack_into("<2Q", expected, layout["metadata"] + 8, len(policy), len(hasher))
    for name, index in (("policy_hole", 0), ("sha_hole", 1)):
        at = locations[name]
        target = len(prefix) + (len(policy) if index else 0)
        struct.pack_into("<i", expected, at, target - at - 4)
    require(actual == expected, "native unbound entry differs from complete independent ELF")
    return actual


def verify_bound(unbound, bound, pins):
    require(len(pins) == 128 and len(bound) == len(unbound), "native entry binding extent differs")
    at = ENTRY_LAYOUT["pins"]
    require(bound[:at] == unbound[:at] and bound[at:at + 128] == pins
            and bound[at + 128:] == unbound[at + 128:],
            "native entry binding changed bytes outside its four capability pins")


def publish(directory, name, raw):
    path = directory / name
    with path.open("xb") as stream:
        stream.write(raw)
    path.chmod(0o500)
    return path


def qualify(output, compiler):
    output = Path(output).absolute()
    output.mkdir(mode=0o700, parents=False, exist_ok=False)
    report = {
        "schema": "hepta.hia.native-bound-install-entry-recovery.v1",
        "component_profile": "isolated-bound-native-install-entry-on-core7f-development-v1",
        "passed": False, "whole_worker_release_qualified": False,
        "subject_publication_authorized": False, "cold_qualified": False,
        "ordinary_mcp_worker_qualified": False, "installed_worker_qualified": False,
        "release_or_recovery_qualified": False, "production_activated": False,
        "fixture_owner_used_for_bound_entry": False,
        "capability_order": list(CAPABILITIES), "compilations": {}, "products": {},
        "calls": [], "controls": [],
        "native_compile_limit_seconds": 20,
        "source_boundary": "Core7f plus isolated historical construction components; not the old complete authority",
    }
    try:
        require(shutil.which("strace") is not None, "original subprocess trace control requires strace")
        authors = capture_author()
        manifest, manifest_raw, captured, dependencies = load_inputs()
        base, base_raw = admission.load_manifest()
        before = admission.capture_core(CORE_ROOT, base)
        compiler = Path(compiler).resolve(strict=True)
        compiler_raw = admission.read_regular(compiler, max_bytes=current.B3_BYTES)
        require(admission.pin(compiler_raw) == {"bytes": current.B3_BYTES,
                                               "sha256": current.B3_SHA256},
                "bound entry compiler differs from the exact Core7f B3")
        report.update(source_manifest=admission.pin(manifest_raw),
                      core_sources_before=before, author_sources_before=authors,
                      dependency_sources=dependencies,
                      component_sources={p: admission.pin(raw) for p, raw in captured.items()})
        original = owner.qualify(output / "installation-components", compiler)
        report["original_install_members"] = {
            "report": "installation-components/qualification.json",
            "sha256": admission.pin((output / "installation-components/qualification.json").read_bytes())["sha256"],
            "native_calls": len(original["calls"]),
            "members": original["original_member_qualification"]["members"],
            "refusal_cases": original["original_member_qualification"]["refusal_cases"],
        }
        source_view = output / "source-view"
        source_view.mkdir(mode=0o700)
        for path, raw in captured.items():
            target = source_view / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
            target.chmod(0o644)
        compiler_source = admission.capture(CORE_ROOT, current.B3_SOURCE,
                                             base["core_files"][current.B3_SOURCE])
        target = source_view / current.B3_SOURCE
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(compiler_source)
        target.chmod(0o644)
        boot = output / "entry-products"
        boot.mkdir(mode=0o700)
        compiles = output / "compiles"
        compiles.mkdir(mode=0o700)
        images = {}
        from tools.qualify_hia_selfhost import compile_stage
        for stem in PROGRAMS:
            logical = "examples/hia_bootstrap/" + stem + ".hepta"
            start = time.monotonic()
            path, receipt = compile_stage(compiles, stem, compiler, captured[logical],
                                          output_extension=".flat")
            raw = path.read_bytes()
            images[stem] = raw
            report["compilations"][logical] = {
                "source": admission.pin(captured[logical]), "image": admission.pin(raw),
                "elapsed_seconds": time.monotonic() - start, "native_compile_receipt": receipt,
            }
        previous_images = {}
        for logical, item in original["compilations"].items():
            path = Path(item["native_compile_receipt"]["produced_image"])
            raw = path.read_bytes()
            require(admission.pin(raw) == item["image"], "retained native member image changed")
            previous_images[Path(logical).stem] = raw
        hasher = previous_images["sha256_stream"]
        for name, policy, packer, magic, parts, adapter, calls in (
            ("hia-source-capture", "source_capture", "source_capture_packer", b"HIACAPK1",
             (images["source_capture"], hasher), "tools/hia_source_capture_syscalls.S",
             (("policy_hole", 0), ("sha_hole", 1))),
            ("hia-subprocess", "subprocess", "subprocess_packer", b"HIASUPK1",
             (images["subprocess"],), "tools/hia_subprocess_syscalls.S",
             (("subprocess_policy_call_hole", 0),)),
        ):
            prefix, holes, _ = native.template(source_view, adapter, calls)
            raw = owner.packed_elf(images[packer], magic, parts, prefix, holes, dict(calls))
            publish(boot, name, raw)
            report["products"][name] = {**admission.pin(raw), "complete_elf_comparison": True}
        unbound = entry_elf(images["worker_install_entry_packer"], images["worker_install_entry"],
                            hasher, source_view)
        publish(boot, "hia-worker-install-unbound", unbound)
        # The original source-builder transport implements the binder's native
        # argument/input/output phases. Compiler and packer slots remain actual
        # captured programs; no host policy evaluates the binding request.
        _, _, owner_sources, _ = owner.load_inputs()
        prefix, holes = owner.source_template(owner_sources,
                    output / "installation-components/source-view")
        binder = owner.packed_elf(previous_images["source_build_packer"], b"HIASBL01",
                  (images["worker_install_entry_bind"], compiler_raw,
                   previous_images["source_build_packer"]), prefix, holes,
                  {"policy_initial_hole": 0, "policy_hole": 0, "compiler_hole": 1, "packer_hole": 2})
        binder_path = publish(boot, "hia-worker-install-entry-bind", binder)
        assets = {
            "hia-worker-install-owner": (output / "installation-components/original-member-controls/"
                                         "hia-worker-install-owner/hia-worker-install-owner").read_bytes(),
            "hia-subprocess": (boot / "hia-subprocess").read_bytes(),
            "hia-source-build": (output / "installation-components/hia-source-build").read_bytes(),
            "hia-source-capture": (boot / "hia-source-capture").read_bytes(),
        }
        installed = output / "bound-tools"
        installed.mkdir(mode=0o700)
        for name, raw in assets.items():
            publish(installed, name, raw)
        pins = b"".join(sha256(assets[name]).digest() for name in CAPABILITIES)
        (output / "calls").mkdir(mode=0o700)
        real_run = subprocess.run
        def recorded_run(argv, *, input=None, **kwargs):
            index = len(report["calls"])
            folder = output / "calls" / ("%04d" % index)
            folder.mkdir(mode=0o700)
            if input is not None:
                (folder / "stdin.bin").write_bytes(input)
            started = time.monotonic()
            try:
                result = real_run(argv, input=input, **kwargs)
            except subprocess.TimeoutExpired as exc:
                for name, raw in (("stdout", exc.stdout or b""), ("stderr", exc.stderr or b"")):
                    (folder / (name + ".bin")).write_bytes(raw)
                report["calls"].append({"argv": list(map(str, argv)), "timeout": True,
                    "elapsed_seconds": time.monotonic() - started, "evidence": str(folder)})
                raise
            for name, raw in (("stdout", result.stdout or b""), ("stderr", result.stderr or b"")):
                (folder / (name + ".bin")).write_bytes(raw)
            report["calls"].append({"argv": list(map(str, argv)), "returncode": result.returncode,
                "timeout": False, "elapsed_seconds": time.monotonic() - started,
                "stdin": admission.pin(input or b""), "stdout": admission.pin(result.stdout or b""),
                "stderr": admission.pin(result.stderr or b""), "evidence": str(folder)})
            return result

        def run(argv, wire=b"", *, timeout=30, pass_fds=()):
            return recorded_run(list(map(str, argv)), input=wire, capture_output=True,
                                env={"PATH": ""}, cwd=output, timeout=timeout, pass_fds=pass_fds)

        def control(name, condition, **detail):
            report["controls"].append({"name": name, "passed": bool(condition), **detail})
            require(condition, "native entry control failed: " + name)

        request = b"HIAENBD1" + pins + unbound
        result = run((binder_path, "build"), request)
        control("native-four-capability-binding-return", result.returncode == 0 and not result.stderr)
        bound = result.stdout
        verify_bound(unbound, bound, pins)
        control("native-binding-exact-prefix-and-suffix", True)
        entry = publish(installed, "hia-worker-install", bound)
        report["products"]["hia-worker-install"] = {
            **admission.pin(bound), "unbound": admission.pin(unbound),
            "binder": admission.pin(binder), "four_capabilities": {
                k: admission.pin(v) for k, v in assets.items()},
            "pins_offset": ENTRY_LAYOUT["pins"], "native_binding_verified": True,
        }
        mutations = {
            "wrong-magic": b"BADENBD1" + request[8:],
            "zero-owner-pin": request[:8] + bytes(32) + request[40:],
            "dirty-entry-pins": request[:136 + ENTRY_LAYOUT["pins"]] + b"x"
                                + request[137 + ENTRY_LAYOUT["pins"]:],
            "wrong-prefix": request[:200] + bytes((request[200] ^ 1,)) + request[201:],
            "wrong-call": request[:564] + bytes((request[564] ^ 1,)) + request[565:],
            "trailing-data": request + b"x",
        }
        for name, payload in mutations.items():
            result = run((binder_path, "build"), payload)
            control("binding-refuses-" + name, result.returncode != 0 and not result.stdout)
        result = run((entry, "--help"))
        control("actual-bound-entry-help", result.returncode == 0 and not result.stderr
                and result.stdout.startswith(b"usage: hia-worker-install "))
        result = run((entry, "--unknown"))
        control("actual-bound-entry-unknown-option", result.returncode != 0 and not result.stdout)

        directory = os.open(source_view, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            rows = [(current.B3_SOURCE, "selfhost.hepta", compiler_source)]
            result = run((installed / "hia-source-capture",), capture_frame(directory, rows),
                         pass_fds=(directory,))
            control("native-capture-current-compiler-source",
                    (result.returncode, result.stdout, result.stderr) == (0, named_packet(rows), b""))
            compiler_call = run((installed / "hia-source-build", "sources"), result.stdout)
            helpers = owner.packet_helpers(owner_sources)
            recovered = helpers["_compiled_sources"](compiler_call.stdout,
                                                      {"selfhost.hepta": compiler_source})
            control("native-captured-current-compiler-reproduces-B3",
                    compiler_call.returncode == 0 and not compiler_call.stderr
                    and recovered == {"selfhost.hepta": compiler_raw})
            for native_lengths in (False, True):
                raw = capture_frame(directory, rows, tag=b"HIARAW01", native_lengths=native_lengths)
                result = run((installed / "hia-source-capture",), raw, pass_fds=(directory,))
                control("native-raw-capture-v" + ("2" if native_lengths else "1"),
                        (result.returncode, result.stdout, result.stderr) == (0, compiler_source, b""))
                wrong = bytearray(raw); wrong[56] ^= 1
                result = run((installed / "hia-source-capture",), bytes(wrong), pass_fds=(directory,))
                control("native-capture-refuses-wrong-pin-v" + ("2" if native_lengths else "1"),
                        (result.returncode, result.stdout, result.stderr) == (19, b"", b""))
            audited = [(p, "source-" + str(i), raw) for i, (p, raw) in enumerate(captured.items())]
            result = run((installed / "hia-source-capture",),
                         capture_frame(directory, audited, tag=b"HIAAUD01", native_lengths=True),
                         pass_fds=(directory,))
            control("native-audit-all-declared-entry-inputs",
                    (result.returncode, result.stdout, result.stderr) ==
                    (0, struct.pack("<8s2Q", b"HIAAOK01", len(audited),
                                    sum(len(row[2]) for row in audited)), b""))
        finally:
            os.close(directory)

        previous_env = os.environ.get("HIA_TEST_SUBPROCESS_EXE")
        os.environ["HIA_TEST_SUBPROCESS_EXE"] = str(installed / "hia-subprocess")
        module = types.ModuleType("original_subprocess_entry_controls")
        module.__file__ = str(source_view / "tests/test_hia_subprocess.py")
        try:
            exec(compile(captured["tests/test_hia_subprocess.py"], module.__file__, "exec"),
                 module.__dict__)
            suite = unittest.defaultTestLoader.loadTestsFromModule(module)
            require(suite.countTestCases() == 17, "original subprocess control inventory differs")
            with (output / "original-subprocess-tests.log").open("w") as stream:
                result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
            report["original_subprocess_tests"] = {
                "run": result.testsRun, "failures": len(result.failures),
                "errors": len(result.errors), "skipped": len(result.skipped),
                "tests_changed": False, "fixture_scope": "original child workload and lifetime observations",
            }
            require(result.wasSuccessful() and result.testsRun == 17 and not result.skipped,
                    "original native subprocess controls did not all pass")
        finally:
            if previous_env is None:
                os.environ.pop("HIA_TEST_SUBPROCESS_EXE", None)
            else:
                os.environ["HIA_TEST_SUBPROCESS_EXE"] = previous_env

        # This actual component receipt deliberately is not a qualified cold
        # report. The real installed entry/owner must not turn it into one.
        false_cold = output / "non-cold-component-control.json"
        false_cold.write_bytes((json.dumps({
            "schema": "hepta.hia.native-bound-entry-noncold-control.v1",
            "source_manifest": {current.B3_SOURCE: sha256(compiler_source).hexdigest()},
            "component_only": True, "cold_qualified": False,
            "subject_publication_authorized": False}, sort_keys=True) + "\n").encode())
        package = output / "nonrelease-component-control.bin"
        package.write_bytes(b"not-a-qualified-HIASET01-Worker")
        package.chmod(0o400)
        destination = output / "must-not-publish-worker"
        trace = output / "actual-entry-noncold.trace"
        argv = (shutil.which("strace"), "-f", "-qq", "-e",
                "trace=execve,execveat,clone,fork,vfork,wait4,waitid,unlinkat,rmdir",
                "-o", trace, entry, "--output", destination, "--compiler", compiler,
                "--cold-report", false_cold, "--source", source_view,
                "--package", package, "--package-sha256", sha256(package.read_bytes()).hexdigest(),
                "--timeout-seconds", "8")
        result = run(argv, timeout=30)
        control("actual-owner-rejects-component-as-cold-and-worker",
                result.returncode != 0 and not result.stdout and not destination.exists(),
                returncode=result.returncode, trace=admission.pin(trace.read_bytes()))
        trace_text = trace.read_text()
        control("actual-entry-calls-real-owned-child", "execveat(" in trace_text
                and ("wait4(" in trace_text or "waitid(" in trace_text),
                real_owner_sha256=sha256(assets["hia-worker-install-owner"]).hexdigest())
        after = admission.capture_core(CORE_ROOT, base)
        report["core_sources_after"] = after
        report["author_sources_after"] = capture_author()
        require(after == before and report["author_sources_after"] == authors
                and load_inputs()[1:] == (manifest_raw, captured, dependencies)
                and admission.load_manifest()[1] == base_raw
                and admission.read_regular(compiler, max_bytes=current.B3_BYTES) == compiler_raw,
                "bound entry construction source changed")
        for p, raw in captured.items():
            require(admission.capture(source_view, p, owner.source_pin(raw)) == raw,
                    "retained component source changed")
        for name, raw in assets.items():
            require((installed / name).read_bytes() == raw,
                    "installed capability changed")
        require(entry.read_bytes() == bound, "bound entry changed")
        report["current_business_worker"] = {
            "canonical_mcp_roles": 64, "current_author_sources": 219,
            "provider_path": "tools/generate_hia_mcp_job_bridge_provider.py",
            "current_provider_starts": "python -B -E -s -m hepta.hia_agent_worker",
            "native_business_provider_implemented": False,
        }
        report["passed"] = True
        return report
    except BaseException as exc:
        report["error"] = repr(exc)
        report["traceback"] = traceback.format_exc()
        raise
    finally:
        raw = (json.dumps(report, sort_keys=True, indent=2) + "\n").encode()
        (output / "qualification.json").write_bytes(raw)
        print(json.dumps({"passed": report["passed"], "report": str(output / "qualification.json"),
                          "sha256": admission.pin(raw)["sha256"],
                          "whole_worker_release_qualified": False}, sort_keys=True), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--compiler", type=Path, required=True)
    args = parser.parse_args()
    qualify(args.output, args.compiler)


if __name__ == "__main__":
    main()

