"""Compare disposable native observer transfers with identical, pinned inputs.

This standalone benchmark cannot produce a qualification receipt. It runs the
existing observer binary in a new process on every call. No cold-chain owner,
phase, deadline, interpreter, VM reference or installed release is changed.
"""
import argparse
from contextlib import contextmanager
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
from statistics import median
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools import hia_selfhost_native_observer as native

PINS = {
    "observer": "830b80e8b1acf852cb7cb103abe453cfdd800b34d6f992e5396769cb6c7f8e30",
    "compiler": "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96",
    "sample": "74bbcc3a6e0ac0962ec32017f4d8c971c91bca0f53c3de7846d65de6194ce4ae",
    "host": "d0c6232ce806e21fabb019f0de14fe550c402c5180cf6ee0e329a71ad4cb2f5f",
}
SEALS = 15  # F_SEAL_WRITE | F_SEAL_GROW | F_SEAL_SHRINK | F_SEAL_SEAL on Linux


def require(value, reason):
    if not value:
        raise ValueError(reason)


def checked(data, name):
    require(sha256(data).hexdigest() == PINS[name], "unexpected " + name)
    return data


def seal(fd):
    fcntl.fcntl(fd, getattr(fcntl, "F_ADD_SEALS", 1033), SEALS)
    require(fcntl.fcntl(fd, getattr(fcntl, "F_GET_SEALS", 1034)) & SEALS == SEALS, "unsealed descriptor")


@contextmanager
def private_fd(data=None):
    fd = os.memfd_create("hia-observer-benchmark", os.MFD_ALLOW_SEALING | os.MFD_CLOEXEC)
    try:
        if data is not None:
            view = memoryview(data)
            while view:
                n = os.write(fd, view)
                require(n > 0, "short write")
                view = view[n:]
            seal(fd)
            os.lseek(fd, 0, os.SEEK_SET)
        yield fd
    finally:
        os.close(fd)


def snapshot(fd):
    seal(fd)
    size = os.fstat(fd).st_size
    require(size <= 16 << 20, "observer file size limit")
    data = os.pread(fd, size, 0)
    return data if len(data) == size else native.read_capture(fd, size)


def memory_files(observer, request, *, cwd, output_fd=None):
    """Keep the same observer, environment, execution timeout and shared capture."""
    with private_fd(observer) as exe, private_fd(request) as src, private_fd() as dst:
        extra = (exe,) if output_fd is None else (exe, output_fd)
        try:
            run = subprocess.run(["/proc/self/fd/" + str(exe)], cwd=cwd, stdin=src, stdout=dst,
                                 stderr=subprocess.PIPE, pass_fds=extra, timeout=20,
                                 env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8",
                                      "LC_ALL": "C.UTF-8", "TZ": "UTC"})
        except subprocess.TimeoutExpired as exc:
            exc.output = snapshot(dst)
            raise
        run.stdout = snapshot(dst)
        return run


def normalized(result, expected):
    """Only the native monotonic duration at bytes [16, 24) may change."""
    if expected is None:
        require(result.returncode == 2 and not result.stdout and not result.stderr, "invalid frame accepted")
        return result.returncode, result.stdout, result.stderr
    raw = result.stdout
    require(result.returncode == 0 and not result.stderr and len(raw) == expected
            and raw[:8] == b"HIAOBR02", "response shape")
    return result.returncode, raw[:16] + raw[24:], result.stderr


def benchmark(work, observer, compiler, sample, pairs):
    cap = native.LIMIT
    request = native.frame(compiler, sample, cap, cap, 90)
    warm = native.execute(observer, request, cwd=work)
    expected = 24 + len(sample) + 2 * cap
    normalized(warm, expected)
    size = int.from_bytes(warm.stdout[8:16], "little")
    require(0 < size <= cap and warm.stdout[24:24+len(sample)] == sample, "compile sample")
    program = warm.stdout[24+len(sample):24+len(sample)+size]
    source = bytes(range(256)) * 4
    cases = {
        "compile": (request, expected),
        "invalid_source": (native.frame(compiler, b"invalid", cap, cap, 0), 31 + 2 * cap),
        "small_output": (native.frame(compiler, sample, size - 1, cap, 0), 23 + len(sample) + size + cap),
        "run": (native.frame(program, source, 1, 1, 0), 26 + len(source)),
        "bad_frame": (request[:-1], None),
    }
    # Exercise shared memory with both transports and a fresh descriptor each time.
    captures = []
    for implementation in (native.execute, memory_files):
        with native.shared_output(b"\xa5", True) as fd:
            payload = native.frame(program, source, 1, 1, 0, fd)
            observed = implementation(observer, payload, cwd=work, output_fd=fd)
            answer = normalized(observed, 26 + len(source))
            shared = native.read_capture(fd, 1)
            require(shared == observed.stdout[-2:-1], "shared output mismatch")
            captures.append((answer, shared))
    require(captures[0] == captures[1], "shared response changed")

    expected_values = {"compile": 1549, "invalid_source": 0xffffffff, "small_output": 0xfffffffe,
                       "run": 2733176069}
    results = {}
    for name, (payload, n) in cases.items():
        schedule = (native.execute, memory_files)
        records = []
        anchor = None
        for i in range(pairs):
            times = [0, 0]
            for j in (i % 2, 1 - i % 2):
                start = time.monotonic_ns()
                observed = schedule[j](observer, payload, cwd=work)
                times[j] = time.monotonic_ns() - start
                value = normalized(observed, n)
                if n is not None:
                    require(int.from_bytes(value[1][8:16], 'little') == expected_values[name], 'unexpected ABI value')
                if anchor is None:
                    anchor = value
                require(value == anchor, "different response in " + name)
            records.append(times)
        results[name] = dict(returned=expected_values.get(name), request_bytes=len(payload), response_bytes=n or 0,
                             normalized_sha256=sha256(anchor[1]).hexdigest(),
                             returncode=anchor[0], elapsed_ns=records,
                             medians_ns=[median(col) for col in zip(*records)],
                             paired_delta_ns=median(b - a for a, b in records))
    return dict(schema="hepta.hia.observer-io-benchmark.v1", inputs=PINS, pairs=pairs,
                columns=["pipe", "sealed_input_output_memfd"], shared_capture_matched=True,
                qualification_performed=False, results=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--pairs", type=int, default=24)
    args = parser.parse_args()
    require(2 <= args.pairs <= 500 and args.pairs % 2 == 0, "even pair count required")
    checked(Path(native.__file__).read_bytes(), "host")
    observer = checked((args.evidence / "native-observer.elf").read_bytes(), "observer")
    compiler = checked((args.evidence / "B3.image.bin").read_bytes(), "compiler")
    sample = checked((ROOT / "examples/hia_bootstrap/bytesum.hepta").read_bytes(), "sample")
    with tempfile.TemporaryDirectory() as work:
        result = benchmark(work, observer, compiler, sample, args.pairs)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
