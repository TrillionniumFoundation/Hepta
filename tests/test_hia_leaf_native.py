"""SSA allocation, must-fact, counterexample and observable trap tests."""
import copy
import ctypes as ct
import itertools
import json
import mmap
import os
from pathlib import Path
import platform
import random
import shutil
import signal
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_leaf_facts import analyze, check_certificate
from hepta.hia_leaf_registers import allocate, verify_allocation, parallel_moves
from hepta.hia_leaf_native import emit_leaf, build_leaf
from hepta.hia_program_native import build_program_machine, emit_program_machine, HIAProgramNativeRejected

SOURCE = (Path(__file__).resolve().parents[1] / "experiments/hia_state_workloads/tasks.hepta").read_text()
EXPORTS = (("histogram", 1048576), ("json_marks", 1048576))
MODES = ("registers", "ranges", "compact")


def checked(text=SOURCE):
    return assemble_program(text, source_name="tasks.hepta")


def pressure():
    # Rotate 12 overlapping live values on a backedge. The final block
    # consumes them in a noncommutative recurrence, so the rotation matters.
    labels = [f"v{i}" for i in range(12)]
    outputs = [f"out{i}" for i in range(12)]
    rows = [
        "hia-asm.v1 hepta.hia.program.v9 shuffled",
        "fn rotate(input:readbuf,output:mutbuf,seed:u32) -> (u32) effects(read,write,trap) entry(first)",
        "block first(input:readbuf,output:mutbuf,seed:u32)",
        '  start:usize = const() {"value":0}',
        "  x:u8 = buffer.load(input,start)",
        "  _ = buffer.store(output,start,x)",
        "  y:u32 = int.cast(x) {" + '"mode":"wrap"}',
        "  rounds:u32 = bit.xor(seed,y)",
        *[f'  c{i}:u32 = const() {{"value":{i+1}}}' for i in range(12)],
        "  jump loop(rounds," + ",".join(f"c{i}" for i in range(12)) + ")",
        "block loop(n:u32," + ",".join(v+":u32" for v in labels) + ")",
        '  zero:u32 = const() {"value":0}',
        '  one:u32 = const() {"value":1}',
        "  next:u32 = int.sub.wrap(n,one)",
        "  done:bool = compare.eq(n,zero)",
        "  branch done last(" + ",".join(labels) + ") loop(next," + ",".join(labels[1:]+labels[:1]) + ")",
        "block last(" + ",".join(v+":u32" for v in outputs) + ")",
        '  mult:u32 = const() {"value":131}',
        '  acc0:u32 = const() {"value":0}',
    ]
    for i, value in enumerate(outputs):
        rows.append(f"  tmp{i}:u32 = int.mul.wrap(acc{i},mult)")
        rows.append(f"  acc{i+1}:u32 = int.add.wrap(tmp{i},{value})")
    return checked("\n".join(rows+["  ret(acc12)", "end", ""]))


class AnalysisTests(unittest.TestCase):
    def test_parallel_copies(self):
        names = ["rbx", "r8", "r10", -56, -64]
        for sources in itertools.product([*names, ("imm", 42)], repeat=len(names)):
            pairs = list(zip(names, sources))
            values = {name: i for i, name in enumerate(names)}
            values[("imm", 42)] = 42
            expected = [values[src] for src in sources]
            for dst, src in parallel_moves(pairs):
                values[dst] = values[src]
            self.assertEqual([values[name] for name in names], expected)

    def test_clobber_rejected(self):
        fn = checked().as_dict()["functions"][1]
        loc = allocate(fn, True)
        verify_allocation(fn, loc)
        for atom, replacement in ((("at", 0), loc["raw", 0]), (("input", 0), "rdi"),
                                  (("capacity", 0), -8), (("mask", 0), ("imm", 0))):
            with self.assertRaises(HIAProgramNativeRejected):
                verify_allocation(fn, {**loc, atom: replacement})

    def test_induction_and_backedge(self):
        fn = checked().as_dict()["functions"][1]
        entry, actions = analyze(fn)
        self.assertEqual(actions["put"], {0: "prior-range", 2: "no-carry"})
        bad = copy.deepcopy(entry)
        bad["scan"].add(("fits", "data", "index", 1))
        with self.assertRaises(HIAProgramNativeRejected):
            check_certificate(fn, bad, actions)
        bad = copy.deepcopy(actions)
        bad["entry"][0] = "prior-range"
        with self.assertRaises(HIAProgramNativeRejected):
            check_certificate(fn, entry, bad)
        text = SOURCE.replace("compare.lt(index,n)", "compare.le(index,n)")
        edge = checked(text).as_dict()["functions"][1]
        self.assertNotIn(0, analyze(edge)[1]["body"])

    def test_explicit_checked_boundary(self):
        p = checked()
        opts = dict(foreign_buffer_exports=EXPORTS, mode="compact")
        original = emit_program_machine(p, foreign_buffer_exports=EXPORTS)
        result = emit_leaf(p, **opts)
        self.assertEqual(original, emit_program_machine(p, foreign_buffer_exports=EXPORTS))
        self.assertEqual(json.loads(result.manifest)["ordinary_object_sha256"], original.sha256)
        for bad in (dict(opts, mode="auto"), dict(opts, foreign_buffer_exports=EXPORTS[:1]),
                    dict(opts, foreign_buffer_exports=())):
            with self.assertRaises(ValueError):
                emit_leaf(p, **bad)
        with patch.dict(os.environ, {"HEPTA_HIA_CORE_LOWERING_MANIFEST": "unselected"}):
            with self.assertRaises(HIAProgramNativeRejected):
                emit_leaf(p, **opts)


@unittest.skipUnless(platform.system() == "Linux" and platform.machine() == "x86_64" and
                     shutil.which("cc"), "requires the Linux x86-64 linker driver")
class NativeTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.sequence = 0

    def libraries(self, p, exports=EXPORTS):
        for mode in ("ordinary", *MODES):
            self.sequence += 1
            path = self.root / f"test-{self.sequence}.so"
            opts = dict(foreign_buffer_exports=exports)
            if mode == "ordinary":
                build_program_machine(p, path, **opts)
            else:
                build_leaf(p, path, mode=mode, **opts)
            yield ct.CDLL(str(path))

    @staticmethod
    def function(lib, name):
        fn = getattr(lib, name)
        fn.argtypes = ct.c_void_p, ct.c_size_t, ct.c_void_p, ct.c_size_t, ct.c_uint32
        fn.restype = ct.c_uint64
        return fn

    def test_register_cycles_and_spills(self):
        for lib in self.libraries(pressure(), (("rotate", 128),)):
            fn = self.function(lib, "rotate")
            out = ct.create_string_buffer(1)
            for seed in range(64):
                values = list(range(1, 13))
                n = (seed ^ 45) % 12
                answer = 0
                for number in values[n:] + values[:n]:
                    answer = (answer*131 + number) & 0xffffffff
                self.assertEqual(fn(b"-", 1, out, 1, seed), answer)
                self.assertEqual(out.raw, b"-")

    def test_random_unaligned_buffers(self):
        rng = random.Random(129)
        libs = list(self.libraries(checked()))
        for index in range(128):
            data = rng.randbytes(rng.randrange(1, 8192))
            task = "histogram" if index % 2 else "json_marks"
            size = 2048 if task == "histogram" else len(data)
            seed = 0 if task == "histogram" else rng.randrange(3)
            initial = rng.randbytes(size+2)
            answers = []
            for lib in libs:
                out = ct.create_string_buffer(initial)
                status = self.function(lib, task)(data, len(data), ct.addressof(out)+1, size, seed)
                answers.append((status, out.raw))
            self.assertEqual(len(set(answers)), 1)

    def test_required_traps_and_prior_writes(self):
        import resource
        # A short output is admitted by the changed predicate. The first
        # marker must be visible even when the second write traps.
        variants = [
            (SOURCE.replace("bool.and(size_ok,seed_ok)", "bool.or(size_ok,seed_ok)"),
             "json_marks", b"{]", 1, b"{"),
            (SOURCE.replace('{"value":2048}', '{"value":2047}'),
             "histogram", b"\xff", 2047, b"\0"),
            (SOURCE.replace("compare.lt(index,n)", "compare.le(index,n)"),
             "json_marks", b"[", 1, b"["),
            (SOURCE.replace('step:usize = const() {"value":1}',
                            'step:usize = const() {"value":18446744073709551615}').replace(
                                "int.add.checked(offset,step)", "int.add.checked(step,step)"),
             "json_marks", b",", 1, b","),
        ]
        for text, task, data, size, prefix in variants:
            for lib in self.libraries(checked(text)):
                fn = self.function(lib, task)
                with mmap.mmap(-1, 4096) as target:
                    address = ct.addressof(ct.c_char.from_buffer(target))
                    pid = os.fork()
                    if pid == 0:
                        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
                        os.dup2(os.open(os.devnull, os.O_WRONLY), 2)
                        signal.alarm(5)
                        fn(data, len(data), address, size, 0)
                        os._exit(1)
                    _, status = os.waitpid(pid, 0)
                    self.assertEqual(os.waitstatus_to_exitcode(status), -signal.SIGABRT)
                    self.assertEqual(target[:1], prefix)

    def test_recheck_and_no_replace(self):
        output = self.root / "existing.so"
        args = dict(foreign_buffer_exports=EXPORTS, mode="compact")
        with patch("hepta.hia_program_native.verify_published", side_effect=ValueError("late")):
            with self.assertRaisesRegex(ValueError, "late"):
                build_leaf(checked(), output, **args)
        self.assertFalse(output.exists())
        output.write_bytes(b"preserve")
        with self.assertRaises(ValueError):
            build_leaf(checked(), output, **args)
        self.assertEqual(output.read_bytes(), b"preserve")
