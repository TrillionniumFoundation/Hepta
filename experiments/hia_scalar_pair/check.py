"""Recheck two pinned native scalar runs. Never run a transferred executable."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import stat
import struct
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools import hia_platform_evidence as platform
from tools import qualify_hia_macos_arm64_scalar as scalar
from hepta.hia_arm64_scalar import build_macos_arm64_scalar_object
from hepta.hia_program_native import build_program_machine

MODES = ("linux-x86_64-reference", "macos-arm64-scalar-object-hosted")
SUPPORT = ("tools/qualify_hia_macos_arm64_scalar.py", "tools/macos_arm64_scalar_observer.c",
           "tools/macos_arm64_scalar_observer.S")
OUTER = ("uname", "cpu", "qualifier")
INNER = ("compiler-version", "link-observer", "native-observer")
MIB = 1 << 20


class PairRejected(ValueError):
    """Only fixed diagnostics from this verifier can be printed on failure."""


def require(condition, reason):
    if not condition:
        raise PairRejected(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def exact(left, right, reason):
    # Plain Python equality accepts 1 for True and 0 for False.
    require(scalar.canonical(left) == scalar.canonical(right), reason)


def decoded(raw):
    data = json.loads(raw)
    require(type(data) is dict and scalar.canonical(data) == raw, "canonical JSON object required")
    return data


def hashes(files):
    return {name: digest(raw) for name, raw in files.items()}


def absolute(value):
    require(type(value) is str and value.startswith("/") and not value.startswith("//")
            and ".." not in PurePosixPath(value).parts and str(PurePosixPath(value)) == value
            and "\0" not in value, "invalid recorded absolute path")
    return PurePosixPath(value)


def read_set(directory, names, *, child=None):
    """Only fixed local filenames. Paths inside transferred reports are never opened."""
    directory = Path(directory).absolute()
    require(directory == directory.resolve(strict=True) and directory.is_dir(),
            "ordinary evidence directory required")
    expected = set(names) | ({child} if child else set())
    require({p.name for p in directory.iterdir()} == expected, "wrong evidence file inventory")
    files = {}
    for name in sorted(names):
        limit = 16 * MIB if name == "observer" else 4 * MIB if name in (
            "qualifier.stdout", "summary.json", "source-manifest.json") else MIB
        fd = os.open(directory / name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as stream:
            before = os.fstat(fd)
            require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_size <= limit,
                    "bounded ordinary evidence file required")
            raw = stream.read(limit + 1)
            after = os.fstat(fd)
        require(len(raw) == before.st_size and before.st_ctime_ns == after.st_ctime_ns
                and os.path.samestat(after, (directory / name).lstat()), "evidence changed while reading")
        files[name] = raw
    return files


def streams(labels):
    return {label + "." + stream for label in labels for stream in ("stdout", "stderr")}


def read_run(path, inputs, pin):
    outer = read_set(path, streams(OUTER) | {"TERMINAL.json", "source-manifest.json"},
                     child="qualification")
    require(digest(outer["TERMINAL.json"]) == pin, "terminal SHA-256 differs from independent pin")
    objects = {w["name"] + ".o" for w in scalar.fixtures()}
    inner = read_set(Path(path) / "qualification", objects | streams(INNER) |
                     {"observer", "observer.c", "observer.S", "fixture.inc", "summary.json"})
    fixtures = read_set(inputs, scalar.fixture_files())
    return outer, inner, fixtures


def check_commands(rows, expected, files, *, inner):
    require(type(rows) is list and len(rows) == len(expected), "incomplete command history")
    for row, (label, argv, timeout) in zip(rows, expected):
        elapsed = row["wall_seconds"]
        require(type(elapsed) in (float, int) and math.isfinite(elapsed)
                and 0 <= elapsed <= timeout, "command duration outside budget")
        want = dict(label=label, argv=argv, status="COMPLETED", returncode=0,
                    timeout_seconds=timeout, wall_seconds=elapsed)
        if inner:
            want["effective_timeout_seconds"] = timeout
        for stream in ("stdout", "stderr"):
            data = files[label + "." + stream]
            want[stream + "_sha256"] = digest(data)
            if inner:
                want[stream + "_retained_bytes"] = len(data)
        exact(row, want, "command, timing or retained stream differs")


def check_host(terminal, files, mac):
    system, arch = ("Darwin", "arm64") if mac else ("Linux", "x86_64")
    uname = terminal["uname"]
    line = files["uname.stdout"].decode()
    require(uname["system"] == system and uname["machine"] == arch and line.startswith(system + " ")
            and arch in line.split() and all(uname[key] and uname[key] in line
                                            for key in ("node", "release", "version")),
            "wrong native uname")
    if mac:
        require(files["cpu.stdout"].strip().startswith(b"Apple "), "Apple CPU identification required")
    else:
        rows = json.loads(files["cpu.stdout"])["lscpu"]
        require(any(row.get("data") == arch for row in rows), "x86-64 CPU identification required")


def check_objects(inner, workload, fixtures, output, mac):
    """Rebuild with the reviewed hosted emitters. Preserve original receipt semantics."""
    texts, receipts = [], []
    linked = inner["observer"]
    if mac:
        require(struct.unpack_from("<4I", linked) == (0xfeedfacf, 0x0100000c, 0, 2),
                "ARM64 Mach-O executable required")
    else:
        require(linked[:7] == b"\x7fELF\x02\x01\x01" and struct.unpack_from("<HH", linked, 16)
                in ((2, 62), (3, 62)), "x86-64 ELF executable required")
    with tempfile.TemporaryDirectory(prefix="hia-pair-") as scratch:
        for row in workload:
            name = row["name"]
            raw = fixtures[name + ".core.json"]
            target = Path(scratch) / (name + ".o")
            if mac:
                receipt = build_macos_arm64_scalar_object(raw, target)
                text = scalar.macho_function(target.read_bytes(), name, receipt["text_bytes"])
                require(scalar.macho_function(linked, name, len(text)) == text,
                        "Mac linked function differs from regenerated object")
                texts.append(text)
            else:
                receipt = build_program_machine(raw, target, kind="object")
                receipt["build_host"] = dict(system="Linux", machine="x86_64", byteorder="little",
                                             pointer_bits=64, long_bits=64, size_t_bits=64)
                texts.append(b"")
            require(inner[target.name] == target.read_bytes(), "object differs from regenerated bytes")
            receipt["output"] = str(output / target.name)
            receipts.append(receipt)
    require(inner["fixture.inc"] == scalar._fixture_include(workload, texts).encode(),
            "generated observer fixture differs")
    return texts, receipts


def replay(inner, workload, texts, mac):
    raw = inner["native-observer.stdout"]
    require(raw.endswith(b"\n") and not inner["native-observer.stderr"], "incomplete observer streams")
    observation = scalar.validate_observer(raw.decode("ascii"), workload, texts, mac)
    if mac:
        # The scalar executable maps __TEXT at file offset zero. Recheck each observed
        # address against its own final binary in addition to the symbol check above.
        rows = observation["mac_mapping_observation"]["records"]["before"]
        require(len({row["image_base"] for row in rows}) == 1
                and len({row["function_address"] for row in rows}) == len(texts),
                "expected one Mac image and distinct functions")
        for row, text in zip(rows, texts, strict=True):
            offset = row["function_address"] - row["image_base"]
            require(offset >= 0 and inner["observer"][offset:offset + len(text)] == text,
                    "Mac function address differs from retained executable")
    returns = b"".join(b" ".join(line.split()[:3]) + b"\n" for line in raw.splitlines()
                       if line.startswith(b"case "))
    require(observation["programs"] == 11 and observation["cases"] == 868,
            "unexpected scalar workload")
    return observation, returns


def check_run(run, source, manifest, mac):
    outer, inner, fixtures = run
    terminal = decoded(outer["TERMINAL.json"])
    summary = decoded(inner["summary.json"])
    mode = MODES[int(mac)]
    require(fixtures == scalar.fixture_files(), "original 22 canonical scalar inputs required")
    require(outer["source-manifest.json"] == scalar.canonical(manifest), "different Git file inventory")
    expected = dict(schema="hepta.hia.native-platform-terminal.v1", status="PASS", mode=mode,
                    source_before=source, source_after=source, emulator_fallback=False,
                    formal_refinement_proved=False, lan_installation_recovery_qualified=False,
                    physical_device_release_qualified=False,
                    artifact_sha256={"qualification/" + k: v for k, v in hashes(inner).items()},
                    qualification_sha256=digest(inner["summary.json"]))
    for key in ("commands", "python", "python_executable", "python_sha256", "runner_arch",
                "runner_image", "uname"):
        expected[key] = terminal[key]
    exact(terminal, expected, "terminal source, result, claims or artifacts differ")
    check_host(terminal, outer, mac)
    require(all(re.fullmatch("[0-9a-f]{64}", value) for value in
                (terminal["python_sha256"], summary["compiler_sha256"])), "invalid tool identity")
    interpreter = absolute(terminal["python_executable"])
    root = absolute(summary["source_root"])
    command = terminal["commands"][-1]
    inputs, output = map(absolute, (command["argv"][6], command["argv"][-1]))
    require(output.name == "qualification" and not output.is_relative_to(root),
            "wrong output layout")
    args = [str(interpreter), "-B", str(root / SUPPORT[0]), "--mode", mode, "--fixtures", str(inputs),
            "--source-root", str(root), "--source-manifest", str(output.parent / "source-manifest.json"),
            "--output", str(output)]
    cpu = ["sysctl", "-n", "machdep.cpu.brand_string"] if mac else ["lscpu", "--json"]
    check_commands(terminal["commands"], [("uname", ["uname", "-a"], 10),
                   ("cpu", cpu, 10), ("qualifier", args, 180)], outer, inner=False)
    elapsed = summary["wall_seconds"]
    require(type(elapsed) in (float, int) and 0 <= elapsed <= command["wall_seconds"],
            "qualification duration outside recorded parent interval")
    workload = scalar.fixtures()
    objects = [row["name"] + ".o" for row in workload]
    compiler = str(absolute(summary["commands"][0]["argv"][0]))
    link = [compiler, "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror"]
    if mac:
        link += ["-arch", "arm64", "-mmacosx-version-min=13.0", str(output / "observer.S")]
    binary = str(output / "observer")
    link += [str(output / "observer.c"), *[str(output / name) for name in objects], "-o", binary]
    check_commands(summary["commands"], [("compiler-version", [compiler, "--version"], 10),
                   ("link-observer", link, 30), ("native-observer", [binary], 20)], inner, inner=True)
    require(inner["compiler-version.stdout"].strip() and
            sum(row["wall_seconds"] for row in summary["commands"]) <= elapsed,
            "missing compiler version or inconsistent command durations")
    support = {name: manifest[name] for name in SUPPORT}
    for name, key in zip(("observer.c", "observer.S"), SUPPORT[1:]):
        require(digest(inner[name]) == support[key], "observer source changed")
    texts, builds = check_objects(inner, workload, fixtures, output, mac)
    observation, returns = replay(inner, workload, texts, mac)
    source_map = dict(files=manifest, sha256=source["manifest_sha256"])
    artifacts = {name: digest(inner[name]) for name in (*objects, "fixture.inc", "observer.c",
                                                        "observer.S", "observer")}
    expected = dict(schema="hepta.hia.macos-arm64-scalar-native-qualification.v2",
                    status="PASS", mode=mode, python=terminal["python"], platform=summary["platform"],
                    source_root=str(root), commands=summary["commands"], wall_seconds=elapsed,
                    source_before=source_map, source_after=source_map, source_files_stable=True,
                    observer_source_before=support, observer_source_after=support,
                    consumer_source_manifest_sha256=source["manifest_sha256"],
                    compiler_sha256=summary["compiler_sha256"], fixture_sha256=hashes(fixtures),
                    artifact_before=artifacts, artifact_after=artifacts, builds=builds,
                    observation=observation, mac_object_final_loaded_text_bound=mac,
                    linux_reference_functional_only=not mac, self_hosted=False, refinement_proof=False,
                    whole_release_qualified=False, benchmark=False, detached_descendant_containment=False,
                    proof_claim=False, whole_language_qualified=False)
    require(summary["platform"].startswith(("macOS-", "Darwin-") if mac else "Linux-")
            and terminal["uname"]["machine"] in summary["platform"], "wrong reported host platform")
    exact(summary, expected, "summary, build receipt or observer replay differs")
    printed = json.dumps(dict(status="PASS", mode=mode, observation=observation), sort_keys=True) + "\n"
    require(outer["qualifier.stdout"] == printed.encode(), "qualifier stdout differs")
    return returns


def validate(args):
    require(re.fullmatch("[0-9a-f]{40}", args.expected_commit), "explicit commit required")
    require(not any(k.startswith("HEPTA_HIA_") and k.endswith("_MANIFEST") and value
                    for k, value in os.environ.items()), "hosted emitter selection required")
    root = args.source_root.resolve(strict=True)
    source, manifest = platform.source_snapshot(root, args.expected_commit)
    for name in (*SUPPORT, "tools/hia_platform_evidence.py"):
        require(digest((ROOT / name).read_bytes()) == manifest[name], "review tooling differs from source")
    linux = read_run(args.linux, args.linux_inputs, args.linux_sha256)
    mac = read_run(args.mac, args.mac_inputs, args.mac_sha256)
    left = check_run(linux, source, manifest, False)
    right = check_run(mac, source, manifest, True)
    require(left == right and linux[2] == mac[2], "cross-host input or normalized return mismatch")
    require(platform.source_snapshot(root, args.expected_commit) == (source, manifest),
            "reference source changed during replay")
    return dict(schema="hepta.hia.linux-x64-macos-arm64-scalar-pair.v1", status="PASS",
                source=source, linux_terminal_sha256=args.linux_sha256, mac_terminal_sha256=args.mac_sha256,
                fixture_map_sha256=digest(scalar.canonical(hashes(linux[2]))), shared_files=22,
                programs=11, matched_logical_cases=868, normalized_returns_sha256=digest(left),
                regenerated_objects=22, mac_linked_and_loaded_functions=11,
                mac_integer_abi_rechecked=True, linux_reference_functional_only=True,
                transferred_code_executed=False, host_authenticity_attested=False,
                formal_refinement_proved=False, linux_aarch64_checked=False,
                mobile_or_lan_qualified=False, whole_release_qualified=False)


def arguments(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--expected-commit", required=True)
    for name in ("linux", "mac"):
        parser.add_argument("--" + name, type=Path, required=True)
        parser.add_argument("--" + name + "-inputs", type=Path, required=True)
        parser.add_argument("--" + name + "-sha256", required=True, help="Independent TERMINAL.json pin")
    return parser.parse_args(argv)


if __name__ == "__main__":
    try:
        print(json.dumps(validate(arguments()), sort_keys=True))
    except Exception as exc:
        # Avoid copying identity, hostnames or paths from private inputs to public output.
        reason = str(exc) if type(exc) is PairRejected else type(exc).__name__
        raise SystemExit("Scalar pair rejected: " + reason) from None
