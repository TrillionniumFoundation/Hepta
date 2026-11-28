"""Execute the old and guarded cold syscall frames as real native HIA code.

Four pinned native seed roots independently compile both complete drivers and
the extracted frame controls. Forked controls retain every byte of shared
memory after SIGILL, including the first short-view trap's partial writes.
Sealed-fd plans compare complete physical journals and receipts. This finite
component qualification does not replace the original traced cold gate.
"""
import argparse
import ast
import ctypes
import fcntl
from hashlib import sha256
import json
import mmap
import os
from pathlib import Path
import random
import resource
import signal
import statistics
import struct
import subprocess
import sys
import time

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools.generate_hia_cold_document import bulk_word_document
from tools.generate_hia_cold_qualification_driver import policy_source, template
from tools.generate_hia_cold_qualification_plan import Plan
from tools.hia_cold_driver_frame import CALL_SHA256, PUT_SHA256, guarded_driver_frame
from tools.hia_native_seed_test_support import NativeSeeds


ROOT = Path(__file__).resolve().parents[1]
MASK = (1 << 64) - 1
ORIGINAL_SOURCE_SHA256 = "5566029a44371bc4260d8fbe370eae41905e227bf150c47bfb48547c987efaf2"
ORIGINAL_ASSEMBLY_SHA256 = "42f9fdff43f738e1b932e28cc285b1cecaac93218760b273ff5b92831d8e051c"
ORIGINAL_NATIVE_SHA256 = "033cbeae835b5ee70b867cce824106070f26dab1ee2698b3de653e5eb076c4c7"
PROCESS_ROOTS = {
    "hia-independent-subprocess": "85d1e1a6b05351a4bc35ec210b69fa86d32ea7f63dfb629c477d93af606ee99b",
    "hia-cold-process-owner": "c1afe45376530e8a59b40164b85ee54a129d158fccf33fc45d0f7f91818d49c6",
}
ENTRY = """def probe(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    return call(o,w,word_load(s,0),word_load(s,8),word_load(s,16),word_load(s,24),word_load(s,32),word_load(s,40),word_load(s,48),word_load(s,56),word_load(s,64))
"""
BENCH = """def probe(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    count = word_load(s,0)
    i = 0
    while i < count:
        call(o,w,i,i+1,i+2,i+3,i+4,i+5,i+6,i+7,i+8)
        i = i + 1
    return 1
"""


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def sources():
    new = policy_source()
    tree = ast.parse(new)
    call = next(node for node in tree.body if node.name == "call")
    call.body = call.body[1:]
    old = ast.unparse(tree) + "\n"
    assert sha256(old.encode()).hexdigest() == ORIGINAL_SOURCE_SHA256
    assert guarded_driver_frame(old) == new
    for name, digest in (("call", CALL_SHA256), ("put", PUT_SHA256)):
        node = next(node for node in ast.parse(old).body if node.name == name)
        assert sha256(ast.get_source_segment(old, node).encode()).hexdigest() == digest
    return {"old": old, "new": new}


def helpers(source, entry):
    nodes = {node.name: ast.get_source_segment(source, node) for node in ast.parse(source).body}
    return entry + "\n" + nodes["call"] + "\n\n" + nodes["put"]


def memory_call(image, before, source_at, source_size, output_at, output_size, work_at, work_size):
    # All three views share one allocation, so out-of-view writes and any
    # captured-argument reload after an overlapping write remain observable.
    shared = mmap.mmap(-1, len(before), flags=mmap.MAP_SHARED,
                       prot=mmap.PROT_READ | mmap.PROT_WRITE)
    shared[:] = before
    address = ctypes.addressof(ctypes.c_char.from_buffer(shared))
    pid = os.fork()
    if pid == 0:
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        signal.alarm(3)
        result = image._entry(address + source_at, source_size,
                              address + output_at, output_size,
                              address + work_at, work_size)
        struct.pack_into("<Q", shared, len(before) - 8, result)
        os._exit(0)
    _, status = os.waitpid(pid, 0)
    after = shared[:]
    shared.close()
    assert not (os.WIFSIGNALED(status) and os.WTERMSIG(status) == signal.SIGALRM), "native frame did not terminate"
    return status, after


def expected_memory(before, source_at, source_size, output_at, output_size, work_at, work_size):
    expected = bytearray(before)
    if source_size < 72:
        # Each argument is one original atomic word load; call has not begun.
        return bytes(expected), {"view": "source", "offset": (source_size // 8) * 8,
                                 "completed_byte_stores": 0}
    captured = struct.unpack_from("<9Q", before, source_at)
    completed = 0
    for name, address, extent, offset, value in [
            ("work", work_at, work_size, 0, captured[0]),
            *(("output", output_at, output_size, i * 8, value)
              for i, value in enumerate(captured[1:]))]:
        for j, byte in enumerate(struct.pack("<Q", value)):
            if offset + j >= extent:
                return bytes(expected), {"view": name, "offset": offset + j,
                                         "completed_byte_stores": completed}
            expected[address + offset + j] = byte
            completed += 1
    struct.pack_into("<Q", expected, len(before) - 8, 1)
    return bytes(expected), None


def sealed(name, raw):
    fd = os.memfd_create(name, os.MFD_ALLOW_SEALING | os.MFD_CLOEXEC)
    with os.fdopen(os.dup(fd), "wb") as stream:
        stream.write(raw)
    os.lseek(fd, 0, 0)
    # Linux F_ADD_SEALS and all four immutable-file seals. Some supported
    # CPython distributions omit these names while exposing fcntl itself.
    fcntl.fcntl(fd, 1033, 15)
    return fd


def run_plan(output, executable, bootstrap, plan, sample):
    output.mkdir(mode=0o700)
    fds = []
    try:
        directory = os.open(output, os.O_RDONLY | os.O_DIRECTORY)
        fds.append(directory)
        imports = []
        for alias, raw in (("fast", (bootstrap / "hia-independent-subprocess").read_bytes()),
                           ("cold", (bootstrap / "hia-cold-process-owner").read_bytes()),
                           ("sample", sample)):
            fd = sealed(alias, raw)
            fds.append(fd)
            imports.append((alias, fd, raw))
        plan_raw = plan.pack()
        plan_fd = sealed("plan", plan_raw)
        journal_fd = os.open(output / "journal.hiaqj", os.O_CREAT | os.O_EXCL | os.O_RDWR, 0o600)
        fds.extend((plan_fd, journal_fd))
        request = struct.pack("<11Q", int.from_bytes(b"HIAQDR01", "little"), os.getpid(),
                              time.monotonic_ns() + 180_000_000_000, directory,
                              imports[0][1], imports[1][1], plan_fd, journal_fd,
                              len(imports), len(plan_raw), len(plan.nodes))
        request += sha256(plan_raw).digest() + bytes(8)
        for alias, fd, raw in imports:
            request += struct.pack("<4Q", fd, len(raw), len(alias), 0)
            request += sha256(raw).digest() + alias.encode().ljust(128, b"\0")
        request_fd = sealed("request", request)
        fds.append(request_fd)
        began = time.monotonic_ns()
        child = subprocess.run([str(executable)], stdin=request_fd,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               pass_fds=fds, timeout=183,
                               env={"PATH": "", "LANG": "C", "LC_ALL": "C"})
        elapsed = time.monotonic_ns() - began
        (output / "stdout.bin").write_bytes(child.stdout)
        (output / "stderr.bin").write_bytes(child.stderr)
        (output / "plan.bin").write_bytes(plan_raw)
        actual = (output / "journal.hiaqj").read_bytes()
        assert child.returncode == 0 and not child.stderr and len(child.stdout) == 64
        assert child.stdout[:8] == b"HIAQOK01" and child.stdout[32:] == sha256(actual).digest()
        return {"nodes": len(plan.nodes), "plan": pin(plan_raw), "sample": pin(sample),
                "elapsed_ns": elapsed, "returncode": child.returncode,
                "journal": pin(actual), "receipt": pin(child.stdout)}
    finally:
        for fd in reversed(fds):
            os.close(fd)


def qualify(bootstrap, output):
    bootstrap = Path(bootstrap).resolve()
    output = Path(output).resolve()
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    seeds = NativeSeeds(ROOT, bootstrap, output / "construction")
    report = {"schema": "hepta.hia.cold-driver-frame-qualification.v1", "passed": False,
              "whole_cold_qualified": False, "whole_native_delivery_qualified": False,
              "historical_qualification_reused": False,
              "budget_cleanup_and_trace_changed": False,
              "scope": __doc__, "products": {}, "counts": {}, "plans": [], "benchmarks": []}
    report["environment"] = {"python": sys.version, "executable": sys.executable,
                              "uname": tuple(os.uname()), "cpu_affinity": sorted(os.sched_getaffinity(0)),
                              "pid": os.getpid()}
    paths = ("tools/hia_cold_driver_frame.py", "tools/qualify_hia_cold_driver_frame.py",
             "tools/generate_hia_cold_qualification_driver.py", "tools/hia_cold_byte_loops.py",
             "tools/hia_cold_codec_loops.py", "tools/generate_hia_cold_document.py",
             "tools/hia_native_seed_test_support.py", "hepta/hia_json_preflight_native.py",
             "examples/hia_bootstrap/cold_qualification_driver.hepta",
             "examples/hia_bootstrap/cold_qualification_driver_packer.hepta",
             *("examples/hia_bootstrap/" + name + ".hepta" for name in
               ("cold_sha256_stream", "cold_sha256_nonalias", "cold_sha256_alias_packer",
                "seed_word_backend", "seed_cold_endian_shift_backend", "seed_cold_bulk_word_backend",
                "seed_backend_filter_packer")))
    captured = {name: (ROOT / name).read_bytes() for name in paths}
    report["source_pins"] = {name: pin(raw) for name, raw in captured.items()}
    report["process_roots"] = {name: pin((bootstrap / name).read_bytes()) for name in PROCESS_ROOTS}
    for name, digest in PROCESS_ROOTS.items():
        assert report["process_roots"][name]["sha256"] == digest, name
    began = time.monotonic_ns()
    log = (output / "cases.jsonl").open("x", buffering=1)

    def save():
        seeds.save()
        report["elapsed_ns"] = time.monotonic_ns() - began
        (output / "qualification.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")

    def publish(name, raw, executable=False):
        path = output / name
        path.write_bytes(raw)
        path.chmod(0o500 if executable else 0o400)
        report["products"][name] = pin(raw)
        return path

    def compile_source(name, text):
        raw = render_assembly(bulk_word_document(text, name.replace("-", "_"))).encode()
        publish(name + ".hepta", raw)
        flat = seeds.compile(raw, "cold-bulk-word")
        publish(name + ".flat", flat)
        return NativeHiaJsonImage(flat, sha256(flat).hexdigest())

    try:
        source = sources()
        frames = {name: compile_source(name + "-frame", helpers(text, ENTRY)) for name, text in source.items()}
        benches = {name: compile_source(name + "-benchmark", helpers(text, BENCH)) for name, text in source.items()}
        drivers = {}
        packer = seeds.compile(captured["examples/hia_bootstrap/cold_qualification_driver_packer.hepta"], "v1")
        packer = seeds.invoke(output / "construction/hia-seed-filter-pack",
                              b"HIAFLT01" + struct.pack("<Q", len(packer)) + packer)
        packer = publish("driver-packer", packer, executable=True)
        fallback = seeds.compile(captured["examples/hia_bootstrap/cold_sha256_stream.hepta"], "word")
        fast = seeds.compile(captured["examples/hia_bootstrap/cold_sha256_nonalias.hepta"], "cold-endian-shift")
        sha_packer = seeds.compile(captured["examples/hia_bootstrap/cold_sha256_alias_packer.hepta"], "word")
        sha_packer = seeds.invoke(output / "construction/hia-seed-filter-pack",
                                  b"HIAFLT01" + struct.pack("<Q", len(sha_packer)) + sha_packer)
        sha_packer = publish("sha-packer", sha_packer, executable=True)
        sha = seeds.invoke(sha_packer, b"HIASHA01" + struct.pack("<2Q", len(fallback), len(fast)) + fallback + fast)
        publish("sha.flat", sha)
        for name, text in source.items():
            raw = render_assembly(bulk_word_document(text, "cold_qualification_driver")).encode()
            if name == "old":
                assert sha256(raw).hexdigest() == ORIGINAL_ASSEMBLY_SHA256
            else:
                assert raw == captured["examples/hia_bootstrap/cold_qualification_driver.hepta"]
            publish(name + "-driver.hepta", raw)
            flat = seeds.compile(raw, "cold-bulk-word")
            if name == "old":
                assert sha256(flat).hexdigest() == ORIGINAL_NATIVE_SHA256
            publish(name + "-driver.flat", flat)
            packed = seeds.invoke(packer, b"HIAQDP01" + struct.pack("<2Q", len(flat), len(sha)) + flat + sha)
            prefix, holes = template()
            reference = bytearray(prefix + flat + sha)
            struct.pack_into("<Q", reference, 96, len(reference))
            struct.pack_into("<Q", reference, 104, len(reference))
            struct.pack_into("<I", reference, holes["policy_hole"], len(prefix) - holes["policy_hole"] - 4)
            struct.pack_into("<I", reference, holes["sha_hole"], len(prefix) + len(flat) - holes["sha_hole"] - 4)
            assert packed == reference
            drivers[name] = publish(name + "-driver", packed, executable=True)
        save()
        print("NATIVE_DRIVER_CONSTRUCTION_PASS", len(seeds.calls), flush=True)

        rng = random.Random(0xF24A9E)
        def one(group, source_at, source_size, output_at, output_size, work_at, work_size, poison=None):
            before = bytearray(rng.randbytes(512) if poison is None else bytes([poison]) * 512)
            # Unique nonzero bytes make each ordered write identifiable.
            before[source_at:source_at + 72] = bytes(range(1, 73))
            struct.pack_into("<Q", before, 504, MASK)
            before = bytes(before)
            args = source_at, source_size, output_at, output_size, work_at, work_size
            expected, trap = expected_memory(before, *args)
            outcomes = [memory_call(frames[name], before, *args) for name in ("old", "new")]
            assert outcomes[0] == outcomes[1], (group, args, "native mismatch")
            status, after = outcomes[0]
            assert after == expected, (group, args, trap, "full allocation differs from independent ordered-byte oracle")
            if trap is None:
                assert status == 0
            else:
                assert os.WIFSIGNALED(status) and os.WTERMSIG(status) == signal.SIGILL, (group, args, status)
            report["counts"][group] = report["counts"].get(group, 0) + 1
            log.write(json.dumps({"group": group, "views": args, "poison": poison,
                                  "status": status, "first_trap": trap,
                                  "before": pin(before), "complete_after": pin(after)}, separators=(",", ":")) + "\n")

        for shift in range(-71, 72):
            one("complete-overlap", 384, 72, 192 + shift, 64, 192, 8)
        for source_at in (64, 121, 128, 135, 160, 191, 192, 199, 224, 384):
            for output_at in (121, 128, 135, 160, 192, 199, 224):
                one("source-argument-capture", source_at, 72, output_at, 80, 160, 16)
        for work_size in range(9):
            for output_size in range(65):
                for output_at in (121, 128, 135, 192):
                    one("short-views-and-partial-writes", 384, 72, output_at, output_size, 128, work_size)
        for source_size in range(72):
            for source_at in (128, 192, 384):
                one("short-source-before-call", source_at, source_size, 128, 64, 160, 8)
        for poison in (0, 0x6D, 0xFF):
            for work_size, output_size in ((8, 64), (7, 64), (8, 63), (0, 0), (9, 65)):
                for output_at in (128, 135, 192):
                    one("poisoned-owner-bytes", 384, 72, output_at, output_size, 128, work_size, poison)
        save()
        print("NATIVE_FRAME_MEMORY_TRAP_PASS", report["counts"], flush=True)

        for output_at in (128, 135, 192):
            per_image = {"old": [], "new": []}
            count = 200000
            for round_index in range(6):
                order = ("old", "new") if round_index % 2 == 0 else ("new", "old")
                for name in order:
                    memory = ctypes.create_string_buffer(bytes(512), 512)
                    struct.pack_into("<Q", memory, 384, count)
                    address = ctypes.addressof(memory)
                    start = time.process_time_ns()
                    assert benches[name]._entry(address + 384, 8, address + output_at, 64, address + 128, 8) == 1
                    elapsed = time.process_time_ns() - start
                    per_image[name].append(elapsed)
                    final = bytes(memory)
                    if name == order[0]:
                        observed = final
                    else:
                        assert final == observed
            report["benchmarks"].append({"calls_each_sample": count, "output_offset": output_at,
                                          "process_time_ns": per_image,
                                          "median_new_over_old": statistics.median(per_image["new"]) / statistics.median(per_image["old"])})
        save()
        print("NATIVE_FRAME_BENCHMARK_PASS", report["benchmarks"], flush=True)

        samples = (("boundaries", rng.randbytes(65536), (0, 1, 7, 8, 15, 31, 32, 63, 64, 65, 127, 128, 16383, 16384, 16385, 65504)),
                   ("zero", bytes(65536), (64,) * 128),
                   ("random", rng.randbytes(65536), (64,) * 128),
                   ("driver-code", (output / "old-driver.flat").read_bytes()[:65536], (64,) * 128))
        for group, sample, sizes in samples:
            plan = Plan()
            handle = plan.imported("sample")
            for size in sizes:
                child = plan.slice(handle, 0, size)
                plan.drop(child)
            plan.drop(handle)
            pair = {name: run_plan(output / (group + "-" + name), drivers[name], bootstrap, plan, sample)
                    for name in ("old", "new")}
            assert pair["old"]["journal"] == pair["new"]["journal"], group
            assert pair["old"]["receipt"] == pair["new"]["receipt"], group
            report["plans"].append({"group": group, "runs": pair})
            save()
            print("NATIVE_SEALED_PLAN_PASS", group, pair, flush=True)
        for name, raw in captured.items():
            assert (ROOT / name).read_bytes() == raw, name
        report["cases"] = pin((output / "cases.jsonl").read_bytes())
        report["passed"] = True
    finally:
        log.close()
        save()
    print("NATIVE_COLD_DRIVER_FRAME_PASS", output / "qualification.json", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bootstrap", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    qualify(args.bootstrap, args.output)
