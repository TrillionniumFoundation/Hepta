"""One registered finite ABBA comparison of the explicit SHA stream component.

This observer is separate from the product checkout. It uses already qualified
component images, records every attempt, and grants no cold/release result.
"""
from __future__ import annotations

import argparse
import ctypes
from fractions import Fraction
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import resource
import stat
import statistics
import subprocess
import sys
import time

HEAD = "fe44bea60685fc11ffe64de841037d61990fbf97"
TREE = "a62edd1f17b285417b239f9f62952abdcad17f00"
COMPILER_SHA256 = "acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9"
COMPONENT_REPORT_SHA256 = "af4d290ccaad7cf6eb4bf3ba019251197447ea219fe78411626405c5f30d270d"
GUARD = b"\x91\xd3\x4a\x68" * 4


def require(condition, message):
    if not condition:
        raise ValueError("E_HIA_SHA_STREAM_ABBA: " + message)


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def write(path, raw):
    with path.open("xb") as output:
        output.write(raw)
        output.flush()
        os.fsync(output.fileno())
    require(path.read_bytes() == raw, "complete observer output differs")


def full(path, *, size=None, digest=None):
    def identity(value):
        return (value.st_dev, value.st_ino, value.st_mode, value.st_nlink,
                value.st_size, value.st_mtime_ns, value.st_ctime_ns)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and 0 <= before.st_size <= 4 << 20,
                "bounded regular input required")
        chunks = []
        left = before.st_size
        while left:
            chunk = os.read(fd, min(left, 1 << 20))
            require(chunk, "complete file ended early")
            chunks.append(chunk)
            left -= len(chunk)
        require(not os.read(fd, 1), "file grew during capture")
        raw = b"".join(chunks)
        require(identity(os.fstat(fd)) == identity(before) == identity(path.lstat()),
                "input physical identity changed")
    finally:
        os.close(fd)
    require(size is None or len(raw) == size, "complete input size changed")
    require(digest is None or sha256(raw).hexdigest() == digest, "complete input digest changed")
    return raw


def git(root, *arguments):
    return subprocess.check_output(["git", *arguments], cwd=root).decode().strip()


def checkout(root):
    require(git(root, "rev-parse", "HEAD") == HEAD
            and git(root, "rev-parse", "HEAD^{tree}") == TREE,
            "physical component checkout head/tree differs")
    require(not git(root, "status", "--porcelain"), "registered sparse source is not clean")


def registration(args):
    raw = full(args.registration, digest=args.registration_sha256)
    value = json.loads(raw)
    require(type(value) is dict and value["schema"] == "hepta.hia.sha-stream-abba-registration.v1",
            "registered protocol required")
    require(value["head"] == HEAD and value["tree"] == TREE,
            "only the registered exact component source is accepted")
    require(value["blocks_per_input"] == 4 and type(value["blocks_per_input"]) is int
            and value["order"] == ["original", "candidate", "candidate", "original"]
            and value["digest_calls"] == 64 and value["abi_entry_calls"] == 192
            and value["warmups"] == 0 and value["retries"] == 0,
            "the original fixed measurement inventory changed")
    require(value["limits"] == {"work_seconds": 20, "cleanup_seconds": 3,
                                "cpu_seconds": 10, "address_space_bytes": 256 << 20,
                                "stack_bytes": 8 << 20}, "registered resource limits changed")
    require(full(Path(__file__), digest=args.observer_sha256), "observer bytes required")
    return raw, value


def inputs(args, spec):
    checkout(args.source)
    sys.path.insert(0, str(args.source))
    from tools import qualify_hia_sha256_stream_inline_helpers as qualifier
    from tools.build_hia_source_build import _check_pack_output

    before = qualifier.capture()
    old_inventory = json.loads(full(args.components / "source-before.json"))
    inventory = {name: {"bytes": len(raw), "sha256": sha256(raw).hexdigest(), "mode": mode}
                 for name, (raw, mode) in before.items()}
    require(inventory == old_inventory, "original qualified complete component inputs changed")
    report = json.loads(full(args.components / "RESULT.json", digest=COMPONENT_REPORT_SHA256))
    require(report["passed"] is True and report["source_unchanged"] is True
            and report["compiler_unchanged"] is True and report["native_calls"] == 120,
            "original component control result is incomplete")
    compiler = full(args.compiler, size=641344, digest=COMPILER_SHA256)
    products = {}
    for label, path in (("original", "examples/hia_bootstrap/sha256_stream.hepta"),
                        ("candidate", "examples/hia_bootstrap/sha256_stream_inline_helpers.hepta")):
        receipt = json.loads(full(args.components / (label + ".receipt.json")))
        packed = full(args.components / (label + ".output.bin"), size=1 << 20)
        checked = _check_pack_output(receipt, packed, artifact=compiler, source=before[path][0])
        selected = spec["products"][label]
        image = full(args.components / (label + ".image.bin"),
                     size=selected["bytes"], digest=selected["sha256"])
        require(image == checked and report["products"][label] == selected,
                "full original compiler output or selected product changed")
        products[label] = image
    payloads = {}
    require(type(spec["inputs"]) is list and len(spec["inputs"]) == 4,
            "all four predetermined inputs required")
    for row in spec["inputs"]:
        require(row["id"] not in payloads, "input identity repeated")
        path = args.compiler if row["kind"] == "original-B3" else args.source / row["path"]
        payloads[row["id"]] = full(path, size=row["bytes"], digest=row["sha256"])
        if row["kind"] == "source":
            require(git(args.source, "hash-object", row["path"]) == row["git_blob"],
                    "input does not equal its frozen source Git blob")
    return qualifier, before, products, payloads


def mappings(address, size):
    spans = []
    for line in Path("/proc/self/maps").read_text().splitlines():
        fields = line.split(None, 5)
        first, last = (int(x, 16) for x in fields[0].split("-"))
        if first < address + size and last > address:
            require("r" in fields[1] and "x" in fields[1] and "w" not in fields[1],
                    "native image is not entirely RX")
            spans.append((max(first, address), min(last, address + size), fields[1]))
    spans.sort()
    require(spans and spans[0][0] == address and spans[-1][1] == address + size,
            "RX mapping does not cover the complete image")
    require(all(left[1] == right[0] for left, right in zip(spans, spans[1:])),
            "RX mapping has a gap or overlap")
    return [{"relative_start": left - address, "relative_end": right - address, "permissions": mode}
            for left, right, mode in spans]


def image_binding(image, raw):
    regions = mappings(image._image_address, len(raw))
    actual = ctypes.string_at(image._image_address, len(raw))
    require(actual == raw, "all mapped executable bytes differ from the actual B3 product")
    return {"bytes": len(actual), "sha256": sha256(actual).hexdigest(), "regions": regions}


def buffer(raw):
    return ctypes.create_string_buffer(GUARD + raw + GUARD, len(raw) + 32)


def log_row(stream, row):
    stream.write(encoded(row))
    stream.flush()
    os.fsync(stream.fileno())


def worker(args):
    registration_raw, spec = registration(args)
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    qualifier, before, products, payloads = inputs(args, spec)
    from hepta.hia_sha256_stream_native import NativeSha256Stream

    allowed = sorted(os.sched_getaffinity(0))
    require(allowed, "current CPU affinity is empty")
    cpu = allowed[0]
    os.sched_setaffinity(0, {cpu})
    require(os.sched_getaffinity(0) == {cpu}, "native affinity did not bind")
    require(platform.system() == "Linux" and platform.machine() == "x86_64",
            "only the registered Linux x86-64 ISA is admitted")
    fd_before = len(list(Path("/proc/self/fd").iterdir()))
    images = {name: NativeSha256Stream(raw, sha256(raw).hexdigest()) for name, raw in products.items()}
    storage = {}
    initial_state = bytes((index * 131 + 91) & 255 for index in range(1184 + 17))
    initial_output = b"\xa5" * 41
    for name, payload in payloads.items():
        commands = (b"\x00", b"\x01" + payload, b"\x02")
        wires = [buffer(command) for command in commands]
        output, state = buffer(initial_output), buffer(initial_state)
        argv = [(ctypes.byref(wire, 16), len(command), ctypes.byref(output, 16), 41,
                 ctypes.byref(state, 16), len(initial_state)) for wire, command in zip(wires, commands)]
        storage[name] = {"commands": commands, "wires": wires, "output": output, "state": state,
                         "argv": argv, "expected_digest": sha256(payload).digest()}
    environment = {"system": platform.system(), "machine": platform.machine(),
                   "cpu_affinity_before": allowed, "selected_cpu": cpu,
                   "cpu_affinity_during": sorted(os.sched_getaffinity(0)),
                   "clock": "time.monotonic_ns", "same_process": True,
                   "same_input_output_state_addresses_for_both_images": True}
    write(args.output / "ENVIRONMENT.json", encoded(environment))
    rows, references = [], {}
    try:
        with (args.output / "INTENTS.jsonl").open("xb") as intents, (args.output / "RAW.jsonl").open("xb") as rawlog:
            for block in range(4):
                for item in spec["inputs"]:
                    name = item["id"]
                    buffers = storage[name]
                    for label in spec["order"]:
                        index = len(rows)
                        image = images[label]
                        entry = image._entry
                        ctypes.memmove(ctypes.byref(buffers["output"], 16), initial_output, len(initial_output))
                        ctypes.memmove(ctypes.byref(buffers["state"], 16), initial_state, len(initial_state))
                        before_mapping = image_binding(image, products[label])
                        require(os.sched_getaffinity(0) == {cpu}, "measurement affinity changed")
                        log_row(intents, {"index": index, "block": block, "input": name, "image": label,
                                          "intent_ns": time.monotonic_ns(), "state": "before-three-ABI-calls"})
                        started = time.monotonic_ns()
                        codes = [entry(*argv) for argv in buffers["argv"]]
                        ended = time.monotonic_ns()
                        output = buffers["output"].raw[16:-16]
                        state = buffers["state"].raw[16:-16]
                        row = {"index": index, "block": block, "input": name, "image": label,
                               "started_ns": started, "ended_ns": ended, "elapsed_ns": ended - started,
                               "returncodes": codes, "output_hex": output.hex(), "state_hex": state.hex(),
                               "complete_three_calls_returned": True, "post_call_validation": "pending"}
                        # Retain the actual completed work even if a later RX or
                        # buffer check fails. No failed suffix is silently retried.
                        log_row(rawlog, row)
                        after_mapping = image_binding(image, products[label])
                        require(before_mapping == after_mapping, "RX mapping identity changed after actual calls")
                        for data, command in zip(buffers["wires"], buffers["commands"]):
                            require(data.raw == GUARD + command + GUARD, "complete source or source canaries changed")
                        for data in (buffers["output"], buffers["state"]):
                            require(data.raw[:16] == GUARD and data.raw[-16:] == GUARD, "native canary changed")
                        require(codes == [0, 0, 32] and output[:32] == buffers["expected_digest"]
                                and output[32:] == initial_output[32:] and state[1184:] == initial_state[1184:],
                                "complete digest result or untouched tail differs")
                        observed = (codes, output, state)
                        if name not in references:
                            require(label == "original", "first reference must be the registered original")
                            references[name] = observed
                        require(observed == references[name], "entire native output/state differs between registered images")
                        row.update({"post_call_validation": "passed", "before_mapping": before_mapping,
                                    "after_mapping": after_mapping, "all_ten_canaries_unchanged": True,
                                    "entire_input_output_state_equal_original": True,
                                    "digest_equal_independent_sha256": True})
                        rows.append(row)
                        write(args.output / ("ROW-%03d.json" % index), encoded(row))
        require(len(rows) == 64, "original fixed ABBA inventory did not complete")
    finally:
        for image in images.values():
            image._entry = None
            image._mapping.close()
    require(all(image._mapping.closed for image in images.values()), "an executable mapping stayed open")
    for line in Path("/proc/self/maps").read_text().splitlines():
        fields = line.split(None, 5)
        left, right = (int(value, 16) for value in fields[0].split("-"))
        for image in images.values():
            require(not ("x" in fields[1] and left < image._image_address + image._image_size
                         and right > image._image_address), "a released code interval remains executable")
    require(len(list(Path("/proc/self/fd").iterdir())) == fd_before, "component mapping resources were not released")
    qualifier.unchanged(before)
    checkout(args.source)
    require(full(args.registration, digest=args.registration_sha256) == registration_raw,
            "registration changed during measurement")
    summaries = []
    for item in spec["inputs"]:
        selected = [row for row in rows if row["input"] == item["id"]]
        blocks = []
        for block in range(4):
            group = [row for row in selected if row["block"] == block]
            require([row["image"] for row in group] == spec["order"], "ABBA row order changed")
            old = Fraction(group[0]["elapsed_ns"] + group[3]["elapsed_ns"], 2)
            new = Fraction(group[1]["elapsed_ns"] + group[2]["elapsed_ns"], 2)
            ratio = old / new
            blocks.append({"block": block, "original_mean_ns": [old.numerator, old.denominator],
                           "candidate_mean_ns": [new.numerator, new.denominator],
                           "speed_ratio": [ratio.numerator, ratio.denominator]})
        ratios = [Fraction(*row["speed_ratio"]) for row in blocks]
        median = statistics.median(ratios)
        summaries.append({"input": item["id"], "blocks": blocks,
                          "median_block_speed_ratio": [median.numerator, median.denominator]})
    result = {"schema": "hepta.hia.sha-stream-abba-observation.v1", "passed": True,
              "registration_sha256": args.registration_sha256, "observer_sha256": args.observer_sha256,
              "head": HEAD, "tree": TREE, "environment": environment, "digest_calls": 64,
              "abi_entry_calls": 192, "rows": rows, "summaries": summaries,
              "source_unchanged": True, "mapping_resources_closed": True,
              "scope": "four predetermined finite inputs; ordinary digest calls in one process",
              "warmups": 0, "retries": 0, "whole_cold_qualification_granted": False}
    write(args.output / "OBSERVATION.json", encoded(result))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "components", "compiler", "registration", "output"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--registration-sha256", required=True)
    parser.add_argument("--observer-sha256", required=True)
    parser.add_argument("--worker", action="store_true")
    args = parser.parse_args()
    if args.worker:
        worker(args)
        return 0
    registration_raw, spec = registration(args)
    qualifier, before, products, payloads = inputs(args, spec)
    checkout(args.source)
    args.output.mkdir(mode=0o700, exist_ok=False)
    (args.output / "tmp").mkdir(mode=0o700)
    (args.output / "pycache").mkdir(mode=0o700)
    write(args.output / "REGISTRATION.json", registration_raw)
    from tools.hia_selfhost_process_owner import run_owned
    command = [sys.executable, "-I", "-B", "-X", "pycache_prefix=" + str(args.output / "pycache"),
               str(Path(__file__).resolve()), "--worker"]
    for name in ("source", "components", "compiler", "registration", "output", "registration_sha256", "observer_sha256"):
        command.extend(("--" + name.replace("_", "-"), str(getattr(args, name))))
    owner = run_owned(command, cwd=args.source,
                      env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "TMPDIR": str(args.output / "tmp")},
                      stdout_path=args.output / "stdout.log", stderr_path=args.output / "stderr.log",
                      receipt_path=args.output / "owner.json", qualification_seconds=20, cleanup_seconds=3)
    qualifier.unchanged(before)
    checkout(args.source)
    _, after, final_products, final_payloads = inputs(args, spec)
    require(before == after and products == final_products and payloads == final_payloads,
            "complete original construction or benchmark inputs changed")
    registration(args)
    require(full(args.registration, digest=args.registration_sha256) == registration_raw,
            "registration changed at final observation")
    result = {"head": HEAD, "tree": TREE, "owner": owner,
              "source_unchanged": True, "whole_cold_qualification_granted": False}
    completed = (owner.get("status") == "OWNED_PROCESS_COMPLETED" and owner.get("returncode") == 0
                 and owner.get("cleanup", {}).get("complete") is True)
    if completed:
        observation = json.loads(full(args.output / "OBSERVATION.json"))
        require(observation["passed"] is True and observation["digest_calls"] == 64
                and observation["abi_entry_calls"] == 192, "actual worker observation is incomplete")
        result["observation_sha256"] = sha256(full(args.output / "OBSERVATION.json")).hexdigest()
        result["summaries"] = observation["summaries"]
    result["passed"] = completed
    write(args.output / "RESULT.json", encoded(result))
    print(json.dumps(result, sort_keys=True))
    return 0 if completed else 1


if __name__ == "__main__":
    raise SystemExit(main())
