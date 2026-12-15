#!/usr/bin/env python3
"""Observe the exact transport and installed namespace domains before qualification.

This separate, bounded environment probe runs one Python marker and one fixed
standalone ELF marker. It runs no HIA product, compiler, install or rebuild.
The retained product profile, observer, process owners and budgets are unchanged.
"""
import argparse
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import stat
import struct
import sys
import traceback

ROOT = Path(__file__).absolute().parents[2]
OBSERVER = ".github/scripts/qualify_hia_installed_native_inputs.py"
SELF = ".github/scripts/check_hia_installed_namespace_environment.py"
SOURCE_PINS = {
    OBSERVER: (24809, "920622c94f62fdb3efaa97f8817f2bc809e0eb92601761d92bab36a6aab78747"),
    "tools/hia_installed_native_inputs.py": (46058, "375423c86654bbb0dca405469769bd6e1c038201b93f17c4764361478a813c2e"),
    "tools/hia_selfhost_process_owner.py": (17601, "36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2"),
    "tools/hia_reference_fixture_process_owner.py": (7382, "65a4e0454f6cc873f7ba45964cb790381ff7199a118e2c132123a771fc884544"),
}
PACKAGE_VERSION = "0.6.1-1ubuntu0.3"
INNER_MARKER = b"HIA-NAMESPACE-ELF-PROBE-V1\n"
OUTER_MARKER = b"HIA-NAMESPACE-PYTHON-PROBE-V1\n"
FIELDS = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
          "st_size", "st_mtime_ns", "st_ctime_ns")
INNER_ENTRIES = '["dev", "installed", "output", "proc", "tmp"]'
OUTER_ENTRIES = '["candidate", "dev", "home", "lib", "lib64", "proc", "tmp", "usr", "work"]'

def require(condition, message):
    if not condition:
        raise ValueError(message)

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}

def identity(value):
    return [str(getattr(value, field)) for field in FIELDS]

def capture(path, maximum=67108864):
    path = Path(path)
    before = path.stat(follow_symlinks=False)
    require(stat.S_ISREG(before.st_mode) and before.st_size <= maximum,
            "bounded regular source required: " + str(path))
    with path.open("rb") as stream:
        require(identity(os.fstat(stream.fileno())) == identity(before), "descriptor identity differs")
        raw = stream.read(maximum + 1)
        require(len(raw) == before.st_size and len(raw) <= maximum, "complete source read differs")
        require(identity(os.fstat(stream.fileno())) == identity(before), "descriptor changed")
    require(identity(path.stat(follow_symlinks=False)) == identity(before), "source changed")
    return raw, {"path": str(path), "pin": pin(raw), "physical": identity(before)}

def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()

def create(path, raw, mode=0o400):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    path.chmod(mode)

def record_inputs(expected_self):
    rows, errors = {}, []
    expected = dict(SOURCE_PINS)
    expected[SELF] = (None, expected_self)
    for name, (size, digest) in expected.items():
        try:
            raw, row = capture(ROOT / name)
            rows[name] = row
            require((size is None or len(raw) == size) and pin(raw)["sha256"] == digest,
                    "frozen source differs: " + name)
        except BaseException:
            errors.append({"path": name, "error": traceback.format_exc()})
    return {"files": rows, "errors": errors, "passed": not errors}

def package_version():
    raw, unused = capture("/var/lib/dpkg/status", 16777216)
    rows = []
    for paragraph in raw.decode().split("\n\n"):
        values = {}
        for line in paragraph.splitlines():
            if not line or line[0].isspace():
                continue
            key, separator, value = line.partition(":")
            require(separator and key not in values, "invalid package status field")
            values[key] = value.lstrip(" ")
        if values.get("Package") == "bubblewrap":
            rows.append(values)
    require(len(rows) == 1 and rows[0].get("Status") == "install ok installed"
            and rows[0].get("Architecture") == "amd64", "installed namespace package differs")
    return rows[0]["Version"]

def environment_snapshot():
    rows, errors = {}, []
    actions = {
        "bwrap": lambda: capture(Path("/usr/bin/bwrap").resolve(strict=True))[1],
        "python": lambda: capture(Path(sys.executable).resolve(strict=True))[1],
        "os_release": lambda: capture(Path("/etc/os-release").resolve(strict=True))[1],
        "bubblewrap_version": package_version,
        "python_version": lambda: sys.version,
        "python_version_info": lambda: list(sys.version_info[:3]),
        "platform": lambda: platform.platform(),
        "machine": lambda: os.uname().machine,
        "kernel": lambda: list(os.uname()),
        "uid": os.getuid,
        "euid": os.geteuid,
    }
    for name, action in actions.items():
        try:
            rows[name] = action()
        except BaseException:
            errors.append({"item": name, "error": traceback.format_exc()})
    return {"values": rows, "errors": errors, "passed": not errors}

def admit_environment(snapshot):
    require(snapshot["passed"], "environment observation incomplete")
    value = snapshot["values"]
    os_bytes, os_observed = capture(Path("/etc/os-release").resolve(strict=True))
    require(os_observed == value["os_release"], "OS release changed before admission")
    os_raw = os_bytes.decode()
    release = {}
    for line in os_raw.splitlines():
        if line and not line.startswith("#"):
            key, sep, raw = line.partition("=")
            require(sep and key not in release, "OS release field differs")
            release[key] = raw.strip('"')
    require(release.get("ID") == "ubuntu" and release.get("VERSION_ID") == "22.04",
            "explicit Ubuntu 22.04 environment required")
    require(value["python_version_info"] == [3, 10, 12]
            and value["machine"] == "x86_64" and value["euid"] != 0,
            "explicit unprivileged Python/x86 environment required")
    require(value["bubblewrap_version"] == PACKAGE_VERSION, "pinned namespace package version differs")
    mode = int(value["bwrap"]["physical"][2])
    require(mode & 0o6000 == 0, "namespace probe must not use a setuid/setgid tool")

def load_observer(expected_self):
    source = record_inputs(expected_self)
    require(source["passed"], "preflight source admission failed")
    spec = importlib.util.spec_from_file_location("hia_namespace_environment_retained_observer", ROOT / OBSERVER)
    require(spec is not None and spec.loader is not None, "retained observer loader absent")
    observer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(observer)
    require(observer.ROOT == ROOT, "retained observer root differs")
    return observer

def elf_marker():
    # Two ELF64 program headers: RX image and a non-executable RW stack.
    # The fixed x86-64 program writes the marker once and exits 0 iff it was complete.
    code = (b"\xb8\x01\0\0\0\xbf\x01\0\0\0\x48\x8d\x35"
            + struct.pack("<i", 21) + b"\xba" + struct.pack("<I", len(INNER_MARKER))
            + b"\x0f\x05\x83\xf8" + bytes([len(INNER_MARKER)])
            + b"\x40\x0f\x95\xc7\xb8\x3c\0\0\0\x0f\x05")
    require(len(code) == 38 and len(INNER_MARKER) < 128, "fixed marker instruction shape differs")
    length = 176 + len(code) + len(INNER_MARKER)
    header = (b"\x7fELF\x02\x01\x01" + b"\0" * 9
              + struct.pack("<HHIQQQIHHHHHH", 2, 62, 1, 0x400000 + 176, 64, 0, 0, 64, 56, 2, 0, 0, 0))
    load = struct.pack("<IIQQQQQQ", 1, 5, 0, 0x400000, 0x400000, length, length, 4096)
    stack = struct.pack("<IIQQQQQQ", 0x6474e551, 6, 0, 0, 0, 0, 0, 16)
    raw = header + load + stack + code + INNER_MARKER
    require(len(raw) == length, "fixed marker ELF length differs")
    return raw

def outer_run_view(observer):
    product = observer.m
    raw = capture(ROOT / "tools/hia_installed_native_inputs.py")[0].decode()
    functions = {n.name: ast.get_source_segment(raw, n) for n in ast.parse(raw).body
                 if isinstance(n, ast.FunctionDef)}
    original_observe = functions["observe_isolation"]
    require(original_observe.count(INNER_ENTRIES) == 2, "retained root-observation literals differ")
    selected_observe = original_observe.replace(INNER_ENTRIES, OUTER_ENTRIES)
    require(selected_observe.replace(OUTER_ENTRIES, INNER_ENTRIES) == original_observe,
            "complete root-observer inverse differs")
    original_run = functions["isolated_run"]
    namespace = dict(product.__dict__)
    exec(compile(selected_observe + "\n\n" + original_run + "\n",
                 "<retained-namespace-preflight-outer-view>", "exec"), namespace)
    relation = {"original_observe": pin(original_observe.encode()),
                "selected_observe": pin(selected_observe.encode()),
                "complete_observe_inverse": True, "changed_root_literals": 2,
                "isolated_run_complete_original_bytes": pin(original_run.encode()),
                "namespace_prefix_source": OBSERVER,
                "product_module_modified": False, "command_relations": []}

    def selected_command(payload, output, info_fd, unused_command, block_fd):
        require(not unused_command, "outer marker command is fixed")
        original = observer.outer_command(payload, output, [])
        require(original[-5:] == ["/usr/bin/python3", "-I", "-S", "-B",
                                 "/candidate/tools/hia_installed_native_inputs.py"],
                "retained transport executable suffix differs")
        prefix = original[:-5]
        terminal = ["/usr/bin/python3", "-I", "-S", "-B",
                    "/candidate/" + SELF, "--outer-marker"]
        selected = prefix + ["--info-fd", str(info_fd), "--block-fd", str(block_fd)] + terminal
        require(selected[:len(prefix)] + original[-5:] == original,
                "complete transport-prefix relation differs")
        relation["command_relations"].append({
            "retained_full_argv": original, "probe_argv": selected,
            "unchanged_namespace_mount_environment_prefix": True,
            "only_appended_options": ["--info-fd", "--block-fd"],
            "terminal_marker_only": True})
        return selected

    namespace["isolation_command"] = selected_command
    return namespace["isolated_run"], relation

def stream_evidence(output, label):
    rows, errors = {}, []
    for suffix in (".stdout", ".stderr", ".isolation.json", ".result.json"):
        name = label + suffix
        try:
            rows[name] = capture(output / name, 1048576)[1]
        except BaseException:
            errors.append({"path": name, "error": traceback.format_exc()})
    return {"files": rows, "errors": errors, "complete": not errors}

def child(output, expected_self):
    source_before = record_inputs(expected_self)
    environment_before = environment_snapshot()
    report = {"schema": "hepta.audit.installed-namespace-preflight-child.v1",
              "passed": False, "hia_product_executions": 0, "probes": [],
              "source_before": source_before, "environment_before": environment_before}
    original_error = None
    try:
        require(source_before["passed"], "complete preflight child source admission failed")
        observer = load_observer(expected_self)
        product = observer.m
        admit_environment(environment_before)
        outer, relation = outer_run_view(observer)
        report["outer_view_relation"] = relation
        payload = output / "transport-payload"
        outer_output = output / "transport-output"
        inner_root = output / "installed-probe"
        inner_output = output / "installed-output"
        for path in (payload, outer_output, inner_root, inner_output):
            path.mkdir(mode=0o700)
        origins = [str(ROOT), str(output), observer.ORIGINAL]
        # The old supplier path is intentionally visible only in the transport domain.
        expected_outer = OUTER_MARKER
        outer_row = {"label": "transport", "passed": False}
        report["probes"].append(outer_row)
        try:
            received = outer(payload, outer_output, [], origins[:2], "transport")
            require(received == expected_outer, "transport marker differs")
            outer_row["passed"] = True
        except BaseException:
            outer_row["error"] = traceback.format_exc()
            raise
        finally:
            outer_row["streams"] = stream_evidence(outer_output, "transport")
        marker = elf_marker()
        marker_path = inner_root / "namespace-probe"
        create(marker_path, marker, 0o500)
        marker_before = capture(marker_path)
        report["standalone_marker"] = {"pin": pin(marker), "not_hia_product": True,
                                       "syscalls": ["write(1, fixed_marker)", "exit(complete ? 0 : 1)"]}
        inner_row = {"label": "installed", "passed": False}
        report["probes"].append(inner_row)
        try:
            received = product.isolated_run(inner_root, inner_output,
                ["/installed/namespace-probe"], origins, "installed")
            require(received == INNER_MARKER, "standalone native marker differs")
            require(capture(marker_path) == marker_before, "standalone marker changed")
            inner_row["passed"] = True
        except BaseException:
            inner_row["error"] = traceback.format_exc()
            raise
        finally:
            inner_row["streams"] = stream_evidence(inner_output, "installed")
        report["passed"] = all(row["passed"] and row["streams"]["complete"] for row in report["probes"])
        require(report["passed"] and len(report["probes"]) == 2, "complete two-domain probe required")
    except BaseException as error:
        original_error = error
        report["error"] = traceback.format_exc()
        raise
    finally:
        report["source_after"] = record_inputs(expected_self)
        report["environment_after"] = environment_snapshot()
        report["inputs_preserved"] = (source_before["passed"] and report["source_after"]["passed"]
                                      and environment_before["passed"] and report["environment_after"]["passed"]
                                      and report["source_after"] == source_before
                                      and report["environment_after"] == environment_before)
        report["passed"] = bool(report["passed"] and report["inputs_preserved"])
        create(output / "CHILD_RESULT.json", encoded(report))
        if not report["inputs_preserved"] and original_error is None:
            raise ValueError("namespace preflight inputs changed")

def observe(output, expected_self):
    require(not output.exists(), "new environment-preflight output required")
    output.mkdir(mode=0o700)
    source_before = record_inputs(expected_self)
    environment_before = environment_snapshot()
    report = {"schema": "hepta.audit.installed-namespace-environment.v1", "passed": False,
              "scope": "environment capability only; original installation and rebuild remain separate",
              "qualification_seconds": 180, "cleanup_seconds": 3,
              "product_qualification_seconds": 1830, "product_cleanup_seconds": 3,
              "product_inner_timeout_seconds": 1800, "hia_product_executions": 0,
              "current1913_qualification_granted": False,
              "runner_image": {key: os.environ.get(key) for key in ("ImageOS", "ImageVersion")},
              "commands": [], "source_before": source_before, "environment_before": environment_before}
    original_error = None
    child_output = output / "child"
    child_output.mkdir(mode=0o700)
    try:
        require(source_before["passed"], "complete preflight source admission failed")
        observer = load_observer(expected_self)
        admit_environment(environment_before)
        owner, guard, relation = observer.prepare_outer_owner(output)
        report["retained_owner_relation"] = relation
        observer.run_observed(
            [sys.executable, "-I", "-S", "-B", str(ROOT / SELF), "--child",
             "--source-sha256", expected_self, "--output", str(child_output)],
            label="namespace-preflight", timeout=180, owner=owner, source_guard=guard,
            log_dir=output, report=report, cwd=ROOT)
        child_raw = capture(child_output / "CHILD_RESULT.json", 1048576)[0]
        child_report = json.loads(child_raw)
        require(child_report["passed"] is True and child_report["hia_product_executions"] == 0
                and len(child_report["probes"]) == 2, "complete actual namespace preflight absent")
        report["child"] = pin(child_raw)
        report["passed"] = True
    except BaseException as error:
        original_error = error
        report["error"] = traceback.format_exc()
        raise
    finally:
        report["source_after"] = record_inputs(expected_self)
        report["environment_after"] = environment_snapshot()
        report["inputs_preserved"] = (source_before["passed"] and report["source_after"]["passed"]
                                      and environment_before["passed"] and report["environment_after"]["passed"]
                                      and report["source_after"] == source_before
                                      and report["environment_after"] == environment_before)
        report["passed"] = bool(report["passed"] and report["inputs_preserved"])
        create(output / "RESULT.json", encoded(report))
        if not report["inputs_preserved"] and original_error is None:
            raise ValueError("complete preflight environment changed")

def verify_environment(output, expected_self, phase):
    require(phase in ("BEFORE_NATIVE", "AFTER_NATIVE"), "closed environment observation phase required")
    source = record_inputs(expected_self)
    environment = environment_snapshot()
    report = {"schema": "hepta.audit.installed-environment-preservation.v1",
              "phase": phase, "source": source, "environment": environment, "passed": False}
    try:
        raw = capture(output / "RESULT.json", 1048576)[0]
        before = json.loads(raw)
        report["preflight_result"] = pin(raw)
        require(before["passed"] is True and source["passed"] and environment["passed"]
                and source == before["source_after"] and environment == before["environment_after"],
                "actual namespace environment differs from completed preflight")
        report["passed"] = True
    except BaseException:
        report["error"] = traceback.format_exc()
        raise
    finally:
        create(output / (phase + ".json"), encoded(report))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--child", action="store_true")
    modes.add_argument("--verify-environment", choices=("BEFORE_NATIVE", "AFTER_NATIVE"))
    modes.add_argument("--outer-marker", action="store_true")
    parser.add_argument("--source-sha256")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.outer_marker:
        require(args.output is None and args.source_sha256 is None, "closed marker invocation required")
        require(os.write(1, OUTER_MARKER) == len(OUTER_MARKER), "complete marker write failed")
        return
    require(type(args.source_sha256) is str and len(args.source_sha256) == 64
            and all(c in "0123456789abcdef" for c in args.source_sha256) and args.output is not None,
            "independent preflight source commitment and output required")
    os.umask(0o077)
    output = args.output.absolute()
    if args.child:
        child(output, args.source_sha256)
    elif args.verify_environment:
        verify_environment(output, args.source_sha256, args.verify_environment)
    else:
        observe(output, args.source_sha256)

if __name__ == "__main__":
    main()
