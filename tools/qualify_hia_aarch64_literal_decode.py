"""Independently decode exact AArch64 bytes without ELF mapping-symbol hints.

This is a bounded inspection oracle, not an ISA proof or execution authority.
The input image is never changed or executed. LLVM MC's concrete encoding for
every decoded instruction must reconstruct the complete admitted input.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import resource
import stat
import subprocess
import time
import traceback

IMAGE_LIMIT = 4 << 20
OUTPUT_LIMIT = 64 << 20
TOOL_LIMIT = 64 << 20


def run_bounded(command, output, name, data=None, *, timeout=20, output_limit=OUTPUT_LIMIT):
    """Retain bounded child output without capturing unbounded pipes in memory.

    This standalone observer is single threaded. Only the child receives the
    file-size limit; stdin is an owned regular file and output has no pipes.
    Hitting either output bound is an error even if the tool exits zero.
    """
    if not re.fullmatch(r"[a-z0-9-]+", name) or output_limit < 1:
        raise ValueError("ordinary command label and positive output limit required")
    current_hard = resource.getrlimit(resource.RLIMIT_FSIZE)[1]
    effective_limit = output_limit if current_hard == resource.RLIM_INFINITY else min(output_limit, current_hard)
    if effective_limit < 1:
        raise ValueError("child output file-size limit unavailable")

    def limit_child():
        resource.setrlimit(resource.RLIMIT_FSIZE, (effective_limit, effective_limit))

    paths = {kind: output / (name + "." + kind) for kind in ("stdin", "stdout", "stderr")}
    stdin = subprocess.DEVNULL
    if data is not None:
        with paths["stdin"].open("xb") as stream:
            stream.write(data)
        stdin = paths["stdin"].open("rb")
    started = time.monotonic()
    timed_out = False
    returncode = None
    error = None
    try:
        with paths["stdout"].open("xb") as stdout, paths["stderr"].open("xb") as stderr:
            try:
                result = subprocess.run(command, stdin=stdin, stdout=stdout, stderr=stderr,
                                        timeout=timeout, preexec_fn=limit_child)
                returncode = result.returncode
            except subprocess.TimeoutExpired:
                timed_out = True
            except OSError as failure:
                error = repr(failure)
    finally:
        if data is not None:
            stdin.close()
    stdout = read_regular(paths["stdout"], effective_limit)
    stderr = read_regular(paths["stderr"], effective_limit)
    record = {"name": name, "command": command, "timeout_seconds": timeout,
              "exit_code": returncode, "timed_out": timed_out,
              "output_file_limit_bytes": effective_limit,
              "output_limit_reached": max(len(stdout), len(stderr)) >= effective_limit,
              "seconds": time.monotonic() - started,
              "stdout": pin(stdout), "stderr": pin(stderr)}
    if data is not None:
        record["stdin"] = pin(data)
    if error is not None:
        record["launch_error"] = error
    return subprocess.CompletedProcess(command, returncode, stdout, stderr), record


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def read_regular(path, limit):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size > limit:
            raise ValueError("bounded single-link ordinary input required")
        chunks, count = [], 0
        while count <= limit:
            raw = os.read(fd, min(65536, limit + 1 - count))
            if not raw:
                break
            chunks.append(raw)
            count += len(raw)
        after = os.fstat(fd)
        fields = ("st_dev", "st_ino", "st_mode", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
        if count != before.st_size or count > limit or any(getattr(before, k) != getattr(after, k) for k in fields):
            raise ValueError("complete input changed during read")
        return b"".join(chunks)
    finally:
        os.close(fd)


def decode_instructions(raw, stdout, stderr=b"", returncode=0):
    if not raw or len(raw) % 4 or len(raw) > IMAGE_LIMIT:
        raise ValueError("nonempty bounded complete AArch64 words required")
    if returncode or stderr:
        raise ValueError("independent decoder returned an error or diagnostic")
    if len(stdout) > OUTPUT_LIMIT:
        raise ValueError("independent decoder output exceeded its bound")
    encoded = bytearray()
    instructions = []
    for line in stdout.decode("ascii").splitlines():
        stripped = line.strip()
        if not stripped or stripped == ".text" or re.fullmatch(r"//\s*=(?:0x[0-9a-fA-F]+|-?[0-9]+)", stripped):
            continue
        match = re.fullmatch(r"\s*(.*?)\s*(?://|#)\s*encoding:\s*\[([^\]]*)\]\s*", line)
        if not match:
            raise ValueError("unparsed independent decoder line")
        instruction = match[1].strip()
        if not instruction or instruction.startswith(".") or "unknown" in instruction.lower():
            raise ValueError("opaque data is not an independently decoded instruction")
        fields = [value.strip() for value in match[2].split(",")]
        if len(fields) != 4 or any(not re.fullmatch(r"0x[0-9a-fA-F]{2}", value) for value in fields):
            raise ValueError("every instruction needs four concrete encoding bytes")
        encoded.extend(int(value, 16) for value in fields)
        instructions.append(instruction)
    if bytes(encoded) != raw or len(instructions) * 4 != len(raw):
        raise ValueError("complete decoded encoding differs from the original input")
    return instructions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--image-sha256", required=True)
    parser.add_argument("--llvm-mc", type=Path, required=True)
    parser.add_argument("--llvm-mc-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if any(not re.fullmatch("[0-9a-f]{64}", value) for value in (args.image_sha256, args.llvm_mc_sha256)):
        parser.error("complete lowercase input and decoder SHA256 pins required")
    args.image = args.image.absolute()
    args.llvm_mc = args.llvm_mc.absolute()
    args.output = args.output.absolute()
    args.output.mkdir(mode=0o700)
    started = time.monotonic()
    report = {"schema": "hepta.hia.aarch64-literal-decode.v1", "passed": False,
              "scope": "INDEPENDENT_LITERAL_INSTRUCTION_DECODING_ONLY", "automatic_retries": 0,
              "target_image_executed": False, "target_image_modified": False,
              "whole_isa_formally_proved": False, "full_cold_qualified": False,
              "installed_service_qualified": False, "commands": []}

    def save(name, raw):
        with (args.output / name).open("xb") as stream:
            stream.write(raw)
        return pin(raw)

    def run(name, command, data=None):
        result, record = run_bounded(command, args.output, name, data)
        report["commands"].append(record)
        if record["timed_out"] or record["output_limit_reached"] or "launch_error" in record:
            raise ValueError("independent decoder command failed its bounded execution contract")
        return result

    try:
        image = read_regular(args.image, IMAGE_LIMIT)
        binary = read_regular(args.llvm_mc, TOOL_LIMIT)
        controller = read_regular(Path(__file__), 1 << 20)
        if sha256(image).hexdigest() != args.image_sha256 or sha256(binary).hexdigest() != args.llvm_mc_sha256:
            raise ValueError("complete input or independent decoder pin differs")
        if not image or len(image) % 4:
            raise ValueError("nonempty complete AArch64 words required")
        report.update(image=save("image.bin", image), decoder=pin(binary), controller=pin(controller))
        version = run("decoder-version", [str(args.llvm_mc), "--version"])
        if version.returncode or version.stderr:
            raise ValueError("independent decoder identity command failed")
        # One complete instruction per line bounds LLVM diagnostic expansion.
        wire = b"".join((" ".join("0x%02x" % byte for byte in image[offset:offset + 4]) + "\n").encode("ascii")
                        for offset in range(0, len(image), 4))
        result = run("literal-decode", [str(args.llvm_mc), "--disassemble", "--triple=aarch64", "--show-encoding"], wire)
        instructions = decode_instructions(image, result.stdout, result.stderr, result.returncode)
        if (read_regular(args.image, IMAGE_LIMIT) != image or read_regular(args.llvm_mc, TOOL_LIMIT) != binary
                or read_regular(Path(__file__), 1 << 20) != controller):
            raise ValueError("complete image, decoder or observer bytes changed")
        report.update(passed=True, instruction_count=len(instructions), every_encoding_matches_original_bytes=True,
                      no_opaque_data_directives=True, complete_inputs_unchanged=True)
    except BaseException as error:
        report.update(error=repr(error), traceback=traceback.format_exc())
    report["seconds"] = time.monotonic() - started
    save("REPORT.json", (json.dumps(report, sort_keys=True, indent=2) + "\n").encode())
    print(json.dumps({key: report[key] for key in ("passed", "scope", "instruction_count", "error") if key in report}))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
