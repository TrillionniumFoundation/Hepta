"""Native v9 regression for the exact baseline and experimental scanner helpers.

Run this file on a trusted Linux x86-64 checkout with the matching GNU ld.
All images are freshly built and checked before use. No image path, machine
bytes, arbitrary source, selector or prior build is accepted from the caller.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import platform
import shutil
import signal
from struct import pack
import sys
import tempfile
import unittest

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import HIAProgramTrap, _Machine, _Owner, _View
from tools import qualify_hia_selfhost as bootstrap


COMPILER_SHA = "30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35"
CANDIDATE_SHA = "52983cad74a4e556df469ed00e3377a271add3f308067c27418f3158c7fd6c57"
SEED_SHA = "453d7169e99cad0d26fa8d888f8607ba756e0c0b054fc171bdff779823509ea7"
B1_SHA = "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
CHILD_SHA = "c5650a50c8bf3d2ecc5f3a43ceeff260643ea7c2201efa4bb7428e4ba5d66778"
PROBES = {
    "byte": ("aaacfd447b615727914a588e59f663f0e9b0adf3cad9ae86ea35b67237cc1a98",
             "f5388075ce266fbe692cb2a5fc3cd252bdd18efc322f1f494b72e76c8137a107"),
    "word": ("5e6fef560b2d2829692fe81c2e91c915ffda1372a5851cb6a0b8250fdfeae5cf",
             "0ad205dbb79d5fb71c9a56b7643899cb0465ffab3813beba9b7acb93876bc34a"),
}

# Keep the exact f38/f39 definitions and function names. Use the output view
# as their state, so a MAP_SHARED capture preserves writes even after SIGILL.
# The scratch mirror witnesses the entire u64 result before the u32 ABI cast.
ENTRY = b"""hia-asm.v1 hepta.hia.program.v9 selfhost
fn f0(input:readbuf,state:mutbuf,mirror:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(input:readbuf,state:mutbuf,mirror:mutbuf)
  first:usize = const() {"value":0}
  second:usize = const() {"value":8}
  third:usize = const() {"value":16}
  offset:u64 = buffer.load.u64.le(input,first)
  bits:u64 = buffer.load.u64.le(input,second)
  mode:u8 = buffer.load(input,third)
  put:u8 = const() {"value":1}
  writing:bool = compare.eq(mode,put)
  branch writing writer(state,mirror,offset,bits) reader(state,mirror,offset)
block writer(destination:mutbuf,write_result:mutbuf,write_at:u64,data:u64)
  status:u64 = call(destination,write_at,data) {"function":"f38"}
  jump finish(write_result,status)
block reader(source:mutbuf,read_result:mutbuf,read_at:u64)
  loaded:u64 = call(source,read_at) {"function":"f39"}
  jump finish(read_result,loaded)
block finish(result:mutbuf,value:u64)
  zero:usize = const() {"value":0}
  _ = buffer.store.u64.le(result,zero,value)
  low:u32 = int.cast(value) {"mode":"wrap"}
  ret(low)
end
"""


def pinned(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError("unreviewed fixture or native image " + path.name)
    return data


def sources():
    compiler = pinned(bootstrap.SOURCE, COMPILER_SHA)
    candidate = pinned(bootstrap.ROOT / "experiments/hia_scanner_state/state_fields.hepta", CANDIDATE_SHA)
    before = compiler[compiler.index(b"fn f38("):compiler.index(b"fn f40(")]
    after = candidate.split(b"\n", 1)[1]
    return compiler, {"byte": ENTRY + before, "word": ENTRY + after}


def cases():
    for offset in (0, 1, 7):
        for remaining in range(10):
            yield offset + remaining, offset, None
            yield offset + remaining, offset, 0x0123456789abcdef
            yield offset + remaining, offset, 0xffffffffffffffff
    for offset in (12, 1 << 32, (1 << 64) - 4, (1 << 64) - 1):
        yield 11, offset, None
        yield 11, offset, 0x0123456789abcdef
    # Every value bit at a deliberately unaligned in-bounds address.
    for bit in range(64):
        yield 18, 3, 1 << bit


def reference(size, offset, value):
    data = bytes(1 + (169 + 43 * i) % 255 for i in range(size))
    expected = bytearray(data)
    count = max(0, min(4, size - offset))
    if value is not None:
        for i in range(count):
            expected[offset + i] = (value >> (8 * i)) & 255
    answer = 0 if value is not None else int.from_bytes(data[offset:offset + 4], "little")
    packet = pack("<QQB", offset, value or 0, int(value is not None))
    return packet, data, bytes(expected), answer if count == 4 else None


def interpret(core, packet, initial):
    machine = _Machine(core, 256, 0, None, 2)
    source = _Owner(-1, bytearray(packet))
    state = _Owner(-2, bytearray(initial))
    result = _Owner(-3, bytearray(b"\xa5" * 8))
    try:
        values = machine.invoke(machine.functions["f0"],
                                [_View(source, False), _View(state, True), _View(result, True)])
    except HIAProgramTrap as error:
        if error.code != "bounds" or result.data != b"\xa5" * 8:
            raise
        returned = None
    else:
        returned = int.from_bytes(result.data, "little")
        if values != [returned]:
            raise AssertionError("u32 return and full u64 mirror differ")
    if source.data != packet:
        raise AssertionError("source changed")
    return bytes(state.data), returned


class ScannerStateNativeTests(unittest.TestCase):
    def test_changed_inputs_refused_before_build(self):
        compiler, programs = sources()
        self.assertTrue(compiler.startswith(b"hia-asm.v1 hepta.hia.program.v9 "))
        for name, program in programs.items():
            source_pin, _ = PROBES[name]
            self.assertEqual(sha256(program).hexdigest(), source_pin)
            with tempfile.TemporaryDirectory() as work:
                path = Path(work) / "mutated.hepta"
                path.write_bytes(program.replace(b"ret(low)", b"ret(value)"))
                with self.assertRaisesRegex(ValueError, "unreviewed"):
                    pinned(path, source_pin)

    @unittest.skipUnless(platform.system() == "Linux" and platform.machine() == "x86_64"
                         and shutil.which("ld"), "Linux x86-64 and GNU ld required")
    def test_native_v9_state(self):
        compiler, programs = sources()
        pinned(bootstrap.CHILD, CHILD_SHA)
        self.assertIsNone(bootstrap.NATIVE_OBSERVER)
        rows = list(cases())
        self.assertEqual(len(rows), 162)
        expected = [reference(*case) for case in rows]
        # Freeze and independently evaluate both closed subjects before B0.
        for name, raw in programs.items():
            self.assertEqual(sha256(raw).hexdigest(), PROBES[name][0])
            core = assemble_program(raw)
            for packet, data, output, result in expected:
                self.assertEqual(interpret(core, packet, data), (output, result), (name, packet.hex()))

        counts = {"returned": 0, "read_traps": 0, "write_traps": 0, "prefix_writes": 0}
        trace = sha256()
        with tempfile.TemporaryDirectory(prefix="hia-scanner-state-") as folder:
            work = Path(folder)
            seed, receipt = bootstrap.build_seed(work, compiler)
            self.assertEqual((receipt["source_sha256"], receipt["artifact_sha256"]), (COMPILER_SHA, SEED_SHA))
            pinned(seed, SEED_SHA)
            b1, built = bootstrap.compile_stage(work, "B1", seed, compiler, image_format="seed-shared")
            self.assertEqual((built["artifact_sha256"], built["produced_sha256"]), (SEED_SHA, B1_SHA))
            images = {}
            for name, raw in programs.items():
                pinned(b1, B1_SHA)
                image, report = bootstrap.compile_stage(work, name, b1, raw)
                self.assertEqual(report["artifact_sha256"], B1_SHA)
                self.assertEqual((report["input_sha256"], report["produced_sha256"]), PROBES[name])
                pinned(image, PROBES[name][1])
                images[name] = image

            for i, (packet, data, output, answer) in enumerate(expected):
                for name, image in images.items():
                    identity = PROBES[name][1]
                    pinned(image, identity)
                    # The child applies memory, CPU, file and core dump bounds.
                    # A fresh output file backs each MAP_SHARED observation.
                    report, actual = bootstrap.invoke(work, f"{name}-{i}", image, packet,
                        capacity=len(data), output_initial=data, observe_trap_writes=True,
                        workspace_size=8, workspace_fill=0xa5)
                    case = (name, rows[i])
                    self.assertEqual((report["artifact_sha256"], report["runner_sha256"],
                                      report["input_sha256"]), (identity, CHILD_SHA, sha256(packet).hexdigest()), case)
                    self.assertEqual(report["shared_output_observation"], {
                        "available": True, "observed_bytes": len(data), "unchanged": output == data,
                        "initial_sha256": sha256(data).hexdigest(),
                        "observed_sha256": sha256(output).hexdigest()}, case)
                    self.assertEqual(actual, output, case)
                    if answer is None:
                        self.assertEqual((report["status"], report["returncode"]),
                                         ("child_failed", -signal.SIGILL), case)
                        counts["write_traps" if packet[-1] else "read_traps"] += 1
                        if data != actual:
                            counts["prefix_writes"] += 1
                    else:
                        self.assertEqual(report["status"], "returned", case)
                        self.assertIs(report["source_unchanged"], True, case)
                        self.assertEqual((report["abi_status"], report["core_u32"],
                                          report["result_u64"], report["workspace_header"]["0"]),
                                         (0, answer, answer, answer), case)
                        counts["returned"] += 1
                    trace.update(name.encode() + packet + pack("<Iq", len(data),
                                 -signal.SIGILL if answer is None else report["result_u64"]) + data + actual)
            self.assertEqual(counts, {"returned": 236, "read_traps": 32, "write_traps": 56, "prefix_writes": 36})
            pinned(bootstrap.CHILD, CHILD_SHA)
            self.assertEqual(sources(), (compiler, programs))
            self.assertIsNone(bootstrap.NATIVE_OBSERVER)
            print(json.dumps({"schema": "hia.scanner-state.native-regression.v1",
                "compiler_source_sha256": COMPILER_SHA, "candidate_source_sha256": CANDIDATE_SHA,
                "seed_sha256": SEED_SHA, "b1_sha256": B1_SHA, "runner_sha256": CHILD_SHA,
                "probes": {k: {"source_sha256": v[0], "image_sha256": v[1]} for k, v in PROBES.items()},
                "native_calls": len(images) * len(rows), "vm_calls": len(programs) * len(rows),
                "counts": counts, "trace_sha256": trace.hexdigest(),
                "tested_production_replacement": False, "cold_qualification_performed": False,
                "execution_authority": False}, sort_keys=True))


if __name__ == "__main__":
    unittest.main()
