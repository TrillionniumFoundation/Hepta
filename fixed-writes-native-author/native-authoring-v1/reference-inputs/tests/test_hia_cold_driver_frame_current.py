"""Current-frame physical custody refusal controls.

Synthetic roots and subprocess returns in the ledger controls are explicitly
unexecuted unit doubles. They never produce a cold or native qualification.
The separate complete component command executes all original native cases.
"""
import ast
from contextlib import ExitStack, contextmanager
from copy import deepcopy
from hashlib import sha256
import importlib.machinery
import inspect
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tools import qualify_hia_cold_driver_frame as frame
from tools import hia_native_seed_test_support as support

ROOT = Path(__file__).resolve().parents[1]


class CurrentFramePhysicalTests(unittest.TestCase):
    def temporary(self):
        value = tempfile.TemporaryDirectory(prefix="hia-current-frame-control-")
        self.addCleanup(value.cleanup)
        return Path(value.name).resolve()

    def put(self, root, name, raw=b"# unexecuted source\n"):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        return path

    def test_original_mode_and_complete_historical_pins_remain_the_defaults(self):
        self.assertEqual(inspect.signature(frame.qualify).parameters["mode"].default, "original")
        self.assertEqual(frame.ORIGINAL_SOURCE_SHA256, "5566029a44371bc4260d8fbe370eae41905e227bf150c47bfb48547c987efaf2")
        self.assertEqual(frame.ORIGINAL_ASSEMBLY_SHA256, "42f9fdff43f738e1b932e28cc285b1cecaac93218760b273ff5b92831d8e051c")
        self.assertEqual(frame.ORIGINAL_NATIVE_SHA256, "033cbeae835b5ee70b867cce824106070f26dab1ee2698b3de653e5eb076c4c7")
        body = inspect.getsource(frame.qualify)
        self.assertIn('if name == "old" and mode == "original":', body)
        self.assertIn("assert sha256(flat).hexdigest() == ORIGINAL_NATIVE_SHA256", body)

    def test_unknown_or_nontext_mode_is_rejected_before_creating_output(self):
        root = self.temporary()
        for index, mode in enumerate(("current", "original-current", "", None, True, 1)):
            with self.subTest(mode=mode):
                output = root / str(index)
                with self.assertRaisesRegex(ValueError, "unknown.*mode"):
                    frame.qualify(root / "absent", output, mode=mode)
                self.assertFalse(output.exists())

    def test_physical_bytes_and_mode_are_bound_independently_of_their_digest(self):
        root = self.temporary()
        for index, mutation in enumerate(("bytes", "mode")):
            path = self.put(root, str(index), b"same-size")
            held = frame.FramePhysicalInputs()
            self.assertEqual(held.watch(path), b"same-size")
            if mutation == "bytes":
                path.write_bytes(b"changed!!")
            else:
                path.chmod(0o755)
            with self.assertRaises(ValueError):
                held.check()

    def test_empty_regular_source_is_valid_but_final_symlinks_are_rejected(self):
        root = self.temporary()
        empty = self.put(root, "empty.py", b"")
        held = frame.FramePhysicalInputs()
        self.assertEqual(held.watch(empty), b"")
        alias = root / "alias.py"
        alias.symlink_to(empty)
        with self.assertRaises(ValueError):
            held.watch(alias)

    def test_hardlinks_and_symlinked_ancestors_cannot_supply_physical_inputs(self):
        root = self.temporary()
        path = self.put(root, "ordinary/source.py")
        linked = root / "linked.py"
        os.link(path, linked)
        with self.assertRaises(ValueError):
            frame.FramePhysicalInputs().watch(linked)
        linked.unlink()
        (root / "redirect").symlink_to(root / "ordinary", target_is_directory=True)
        with self.assertRaises(ValueError):
            frame.FramePhysicalInputs().watch(root / "redirect/source.py")

    def test_static_closure_captures_relative_and_lazy_literal_dependencies_without_execution(self):
        root = self.temporary()
        entry = self.put(root, "tools/entry.py", b"from . import nested\nimport hepta.atom\nroute = 'tools.lazy'\n")
        self.put(root, "tools/nested.py", b"from hepta import atom\n")
        self.put(root, "tools/lazy.py", b"raise RuntimeError('must not execute closure inputs')\n")
        self.put(root, "hepta/__init__.py", b"raise RuntimeError('must not execute package inputs')\n")
        self.put(root, "hepta/atom.py", b"value = 1\n")
        captured = frame.frame_source_closure(root, [entry])
        self.assertEqual({path.relative_to(root).as_posix() for path in captured._snapshots},
                         {"tools/entry.py", "tools/nested.py", "tools/lazy.py",
                          "hepta/__init__.py", "hepta/atom.py"})
        captured.check()

    def test_late_imported_dependency_drift_is_refused(self):
        root = self.temporary()
        entry = self.put(root, "tools/entry.py", b"from . import leaf\n")
        leaf = self.put(root, "tools/leaf.py", b"value = 1\n")
        captured = frame.frame_source_closure(root, [entry])
        leaf.write_bytes(b"value = 2\n")
        with self.assertRaises(ValueError):
            captured.check()

    def test_anonymous_project_submodule_has_no_producer_origin(self):
        root = self.temporary()
        (root / "tools").mkdir()
        for name in ("tools.injected", "hepta.injected", "hepta"):
            with self.subTest(name=name):
                with self.assertRaisesRegex(ValueError, "no exact physical origin"):
                    frame.frame_module_origins(root, [(name, SimpleNamespace())])

    def test_identical_foreign_module_bytes_cannot_replace_the_selected_source_root(self):
        root, foreign = self.temporary(), self.temporary()
        local = self.put(root, "tools/producer.py")
        other = self.put(foreign, "tools/producer.py", local.read_bytes())
        self.assertEqual(frame.frame_module_origins(root, [
            ("tools.producer", SimpleNamespace(__file__=str(local), __spec__=None))]),
            {"tools.producer": {"path": str(local)}})
        with self.assertRaisesRegex(ValueError, "outside its exact source root"):
            frame.frame_module_origins(root, [
                ("tools.producer", SimpleNamespace(__file__=str(other), __spec__=None))])

    def test_only_the_exact_tools_namespace_is_allowed_without_a_file(self):
        root = self.temporary()
        tools = root / "tools"
        tools.mkdir()
        spec = importlib.machinery.ModuleSpec("tools", loader=None, is_package=True)
        spec.submodule_search_locations = [str(tools)]
        module = SimpleNamespace(__file__=None, __spec__=spec, __path__=[str(tools)])
        self.assertEqual(frame.frame_module_origins(root, [("tools", module)]),
                         {"tools": {"namespace": [str(tools)]}})
        # Existing controls repeat the same ROOT entry; no foreign directory is admitted.
        module.__path__.append(str(tools))
        spec.submodule_search_locations.append(str(tools))
        self.assertEqual(frame.frame_module_origins(root, [("tools", module)]),
                         {"tools": {"namespace": [str(tools)]}})
        module.__path__.append(str(root))
        with self.assertRaises(ValueError):
            frame.frame_module_origins(root, [("tools", module)])
        module.__path__ = [str(tools)]
        spec.submodule_search_locations.append(str(root))
        with self.assertRaises(ValueError):
            frame.frame_module_origins(root, [("tools", module)])

    def test_held_execution_fd_has_complete_bytes_mode_and_all_four_seals(self):
        raw = b"unexecuted descriptor control"
        descriptor = frame._frame_sealed("frame-control", raw, executable=True)
        try:
            frame._frame_check_fd(descriptor, raw, True)
            with self.assertRaises(OSError):
                os.write(descriptor, b"changed")
            os.fchmod(descriptor, 0o400)
            with self.assertRaisesRegex(ValueError, "four-seal"):
                frame._frame_check_fd(descriptor, raw, True)
        finally:
            os.close(descriptor)

    def _finalizer(self, root, *, mode="current-source-compiler", claim=False):
        report = {"mode": mode, "passed": True, "whole_cold_qualified": claim,
                  "whole_native_delivery_qualified": False, "original_native_image_qualified": False,
                  "counts": {"complete-overlap": 143, "source-argument-capture": 70,
                             "short-views-and-partial-writes": 2340, "short-source-before-call": 216,
                             "poisoned-owner-bytes": 45},
                  "benchmarks": [{"output_offset": offset, "calls_each_sample": 200000,
                                  "process_time_ns": {"old": [1] * 6, "new": [1] * 6}}
                                 for offset in (128, 135, 192)],
                  "plans": [{"group": group} for group in ("boundaries", "zero", "random", "driver-code")]}
        # These stubs exercise refusal only. No successful qualification is issued.
        seeds = SimpleNamespace(verify=lambda **kwargs: {"invocations": 51, "compiles": 14}, _saved={})
        custody = SimpleNamespace(verify_plans=lambda **kwargs: None, producer_paths=[],
                                  bootstrap_pins={}, used_root_names=[], plan_records=[],
                                  check=lambda: (_ for _ in ()).throw(ValueError("terminal producer drift")))
        return report, seeds, custody

    def test_terminal_producer_failure_cannot_leave_a_pass_report(self):
        root = self.temporary()
        (root / "qualification.json").write_text('{"passed":true}\n')
        report, seeds, custody = self._finalizer(root)
        with self.assertRaisesRegex(ValueError, "terminal producer drift"):
            frame._frame_save_current(root, report, seeds, custody)
        observed = json.loads((root / "qualification.json").read_bytes())
        self.assertIs(observed["passed"], False)
        self.assertIs(observed["original_native_image_qualified"], False)
        self.assertIn("terminal producer drift", observed["finalization_error"])

    def test_mixed_original_mode_or_whole_cold_claim_is_refused(self):
        root = self.temporary()
        for mode, claim in (("original", False), ("current-source-compiler", True)):
            report, seeds, custody = self._finalizer(root, mode=mode, claim=claim)
            with self.assertRaisesRegex(ValueError, "modes or authority"):
                frame._frame_save_current(root, report, seeds, custody)
            self.assertIs(json.loads((root / "qualification.json").read_bytes())["passed"], False)

    def test_original_native_memory_benchmark_and_plan_budgets_are_intact(self):
        source = inspect.getsource(frame.qualify)
        for text in ("for shift in range(-71, 72)", "for work_size in range(9)",
                     "for output_size in range(65)", "for source_size in range(72)",
                     "count = 200000", "for round_index in range(6)"):
            self.assertIn(text, source)
        tree = ast.parse(inspect.getsource(frame.run_plan))
        calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Attribute) and node.func.attr == "run"]
        self.assertEqual(len(calls), 1)
        self.assertEqual([value.value for node in calls for keyword in node.keywords
                          if keyword.arg == "timeout" for value in [keyword.value]
                          if isinstance(value, ast.Constant)], [183])
        self.assertIn("180_000_000_000", inspect.getsource(frame.run_plan))


class CurrentFrameInvocationTests(unittest.TestCase):
    @contextmanager
    def harness(self):
        with ExitStack() as stack:
            temporary = stack.enter_context(tempfile.TemporaryDirectory(prefix="hia-frame-ledger-control-"))
            base = Path(temporary).resolve()
            bootstrap, output = base / "bootstrap", base / "output"
            bootstrap.mkdir()
            output.mkdir()
            names = (*support.PINS, *frame.PROCESS_ROOTS, frame._FRAME_UNUSED_ROOT)
            raw_roots = {name: ("unexecuted-unit-root:" + name).encode() for name in names}
            for name, raw in raw_roots.items():
                (bootstrap / name).write_bytes(raw)
            stack.enter_context(patch.dict(support.PINS, {
                name: sha256(raw_roots[name]).hexdigest() for name in support.PINS}, clear=True))
            stack.enter_context(patch.dict(frame.PROCESS_ROOTS, {
                name: sha256(raw_roots[name]).hexdigest() for name in frame.PROCESS_ROOTS}, clear=True))
            custody = frame.CurrentFrameCustody(ROOT, bootstrap, output,
                                               ("tools/qualify_hia_cold_driver_frame.py",
                                                "tools/hia_native_seed_test_support.py"))
            seeds = frame.CurrentFrameSeeds(ROOT, bootstrap, output / "construction", custody)
            source = output / "unit-source.hepta"
            source.write_bytes(b"unexecuted-unit-source")
            source.chmod(0o400)
            custody.product(source, source.read_bytes(), "authored-source")
            calls = []
            def native(argv, *, input, capture_output, timeout, pass_fds, env):
                self.assertEqual(timeout, 30)
                self.assertTrue(capture_output)
                self.assertEqual(len(pass_fds), 1)
                descriptor, = pass_fds
                self.assertEqual(argv[0], "/proc/self/fd/" + str(descriptor))
                artifact = os.pread(descriptor, 4096, 0)
                frame._frame_check_fd(descriptor, artifact, True)
                name = next(name for name, raw in raw_roots.items() if raw == artifact)
                self.assertEqual(env, {"PATH": "", "LANG": "C", "LC_ALL": "C", "TZ": "UTC"})
                calls.append((name, bytes(input), list(argv)))
                values = {"hia-seed-assembly": b"[unexecuted-core]",
                          "hia-seed-projector": b"unexecuted-projection",
                          "hia-seed-backend": b"unexecuted-flat"}
                return SimpleNamespace(returncode=0, stdout=values[name], stderr=b"")
            stack.enter_context(patch.object(frame.subprocess, "run", side_effect=native))
            yield SimpleNamespace(base=base, bootstrap=bootstrap, output=output,
                                  source=source, custody=custody, seeds=seeds, calls=calls)

    def test_current_receipts_reconstruct_each_call_and_separate_six_used_roots(self):
        with self.harness() as h:
            self.assertEqual(h.seeds.compile(h.source.read_bytes()), b"unexecuted-flat")
            self.assertEqual(h.seeds.verify(), {"invocations": 3, "compiles": 1})
            self.assertEqual(len(h.custody.bootstrap_pins), 7)
            self.assertEqual(len(h.custody.used_root_names), 6)
            self.assertIs(h.custody.bootstrap_pins[frame._FRAME_UNUSED_ROOT]["used"], False)
            self.assertEqual([row["input_kind"] for row in h.seeds.calls], ["assembly", "projection", "backend"])
            self.assertEqual([row["dependencies"] for row in h.seeds.calls], [[], [0], [1]])
            self.assertFalse((h.output / "qualification.json").exists())

    def test_authored_source_origin_is_explicit_under_both_directory_orders(self):
        for directory in ("aaa-checkout", "zzz-checkout"):
            with self.subTest(directory=directory), self.harness() as h:
                raw = h.source.read_bytes()
                captured = h.base / directory / "checked-in.hepta"
                captured.parent.mkdir()
                captured.write_bytes(raw)
                h.custody.inputs.watch(captured, raw)
                h.custody.producer_paths = h.custody.producer_paths | {captured}
                self.assertEqual(captured < h.source, directory == "aaa-checkout")
                with self.assertRaisesRegex(ValueError, "multiple physical origins"):
                    h.seeds.compile(raw)
                self.assertEqual(h.calls, [])
                flat = h.seeds.compile(raw, source_path=h.source)
                self.assertEqual(h.seeds.calls[0]["source_path"], str(h.source))
                self.assertEqual(h.seeds._compiles[0]["source_path"], str(h.source))
                product = h.source.with_suffix(".flat")
                product.write_bytes(flat)
                h.seeds.record_product(product, flat)
                self.assertEqual(h.seeds._products[str(product)], 2)
                self.assertEqual(h.seeds.verify(), {"invocations": 3, "compiles": 1})

    def test_source_selection_refuses_unregistered_identical_and_registered_different_bytes(self):
        with self.harness() as h:
            raw = h.source.read_bytes()
            foreign = h.base / "foreign.hepta"
            foreign.write_bytes(raw)
            different = h.output / "different.hepta"
            different.write_bytes(raw + b"-different")
            h.custody.product(different, different.read_bytes(), "authored-source")
            ordinary = h.output / "ordinary.hepta"
            ordinary.write_bytes(raw)
            h.custody.inputs.watch(ordinary, raw)
            for path in (foreign, different, ordinary):
                with self.subTest(path=path.name):
                    with self.assertRaisesRegex(ValueError, "not an admitted complete physical input"):
                        h.seeds.compile(raw, source_path=path)
                    self.assertEqual(h.calls, [])

    def test_selected_source_must_still_match_its_complete_physical_capture(self):
        for mutation in ("bytes", "mode"):
            with self.subTest(mutation=mutation), self.harness() as h:
                raw = h.source.read_bytes()
                if mutation == "bytes":
                    h.source.chmod(0o600)
                    h.source.write_bytes(b"X" * len(raw))
                    h.source.chmod(0o400)
                else:
                    h.source.chmod(0o600)
                with self.assertRaisesRegex(ValueError, "captured input changed"):
                    h.seeds.compile(raw, source_path=h.source)
                self.assertEqual(h.calls, [])

    def test_equal_native_bytes_do_not_relabel_a_different_selected_source(self):
        with self.harness() as h:
            raw = h.source.read_bytes()
            other = h.output / "other-source.hepta"
            other.write_bytes(raw)
            h.custody.product(other, raw, "authored-source")
            flat = h.seeds.compile(raw, source_path=other)
            product = h.source.with_suffix(".flat")
            product.write_bytes(flat)
            with self.assertRaisesRegex(ValueError, "no matching physical producer"):
                h.seeds.record_product(product, flat)
            self.assertEqual(h.seeds._products, {})
            self.assertEqual(h.seeds.calls[0]["source_path"], str(other))
            self.assertEqual(h.seeds.verify(), {"invocations": 3, "compiles": 1})

    def test_old_legal_artifact_without_a_current_invocation_is_not_admitted(self):
        with self.harness() as h:
            stale = h.seeds.output / "seed-word"
            stale.write_bytes(b"unexecuted-old-flat-pack")
            stale.chmod(0o500)
            with self.assertRaisesRegex(ValueError, "no matching physical producer"):
                h.seeds.invoke(stale, b"unexecuted-projection")
            self.assertEqual(h.calls, [])

    def test_receiver_rereads_actual_stdout_before_first_consumption(self):
        with self.harness() as h:
            ordinary = h.custody.inputs.read
            changed = []
            def read(path):
                path = Path(path)
                if path.name.endswith(".stdout.bin") and not changed:
                    path.chmod(0o600)
                    path.write_bytes(b"changed physical producer stdout")
                    path.chmod(0o400)
                    changed.append(path)
                return ordinary(path)
            with patch.object(h.custody.inputs, "read", side_effect=read):
                with self.assertRaises(ValueError):
                    h.seeds.compile(h.source.read_bytes())
            self.assertEqual(len(changed), 1)
            self.assertEqual(len(h.calls), 1)

    def test_argv_input_kind_and_producer_receipt_cannot_be_substituted_after_execution(self):
        with self.harness() as h:
            h.seeds.compile(h.source.read_bytes())
            original = deepcopy(h.seeds.calls)
            for field, value in (("argv", ["different"]), ("input_kind", "flat-pack"),
                                 ("artifact_origin", {"kind": "old-legal-artifact"})):
                with self.subTest(field=field):
                    h.seeds.calls[0][field] = value
                    with self.assertRaisesRegex(ValueError, "receipt or argv"):
                        h.seeds.verify()
                    h.seeds.calls[:] = deepcopy(original)
            h.seeds.verify()

    def test_all_physical_source_tool_input_stdout_and_unused_root_drifts_are_refused(self):
        for selected in ("source", "copied-root", "bootstrap", "unused", "input", "stdout", "mode", "receipt"):
            with self.subTest(input=selected), self.harness() as h:
                h.seeds.compile(h.source.read_bytes())
                if selected == "receipt":
                    h.seeds.save()
                paths = {
                    "source": h.source,
                    "copied-root": h.seeds.output / "hia-seed-assembly",
                    "bootstrap": h.bootstrap / "hia-seed-assembly",
                    "unused": h.bootstrap / frame._FRAME_UNUSED_ROOT,
                    "input": h.seeds.physical_calls / "call-0000.input.bin",
                    "stdout": h.seeds.physical_calls / "call-0001.stdout.bin",
                    "mode": h.seeds.output / "hia-seed-backend",
                    "receipt": h.seeds.output / "construction.json"}
                path = paths[selected]
                if selected == "mode":
                    path.chmod(0o700)
                else:
                    old = path.read_bytes()
                    path.chmod(0o600)
                    path.write_bytes(old + b"\nchanged\n")
                with self.assertRaises(ValueError):
                    h.seeds.verify()

    def test_partial_compile_and_plan_inventory_cannot_claim_complete_component_scope(self):
        with self.harness() as h:
            h.seeds.compile(h.source.read_bytes())
            with self.assertRaisesRegex(ValueError, "14-compile/51-invocation"):
                h.seeds.verify(complete=True)
            with self.assertRaisesRegex(ValueError, "four paired groups"):
                h.custody.verify_plans(complete=True)
            self.assertFalse((h.output / "qualification.json").exists())


class CurrentFrameChildIsolationTests(unittest.TestCase):
    """Real kernel child controls; these tiny probes do not qualify HIA products."""

    def image(self, raw):
        return frame.NativeHiaJsonImage(raw, sha256(raw).hexdigest())

    def before(self):
        raw = bytearray(b"\x11" * 512)
        frame.struct.pack_into("<Q", raw, 504, frame.MASK)
        return bytes(raw)

    def test_actual_native_child_is_nondumpable_and_parent_is_unchanged(self):
        libc = frame.ctypes.CDLL(None, use_errno=True)
        libc.prctl.argtypes = (frame.ctypes.c_int, *(frame.ctypes.c_ulong,) * 4)
        libc.prctl.restype = frame.ctypes.c_int
        parent_dumpable = libc.prctl(3, 0, 0, 0, 0)
        parent_core = frame.resource.getrlimit(frame.resource.RLIMIT_CORE)
        # Linux x86-64 syscall 157, PR_GET_DUMPABLE=3; return actual kernel value.
        probe = self.image(bytes.fromhex("b89d000000bf0300000031f631d24531d24531c00f05c3"))
        before = self.before()
        status, after = frame.memory_call(probe, before, 64, 72, 128, 64, 192, 8)
        self.assertEqual(status, 0)
        self.assertEqual(after[:504], before[:504])
        self.assertEqual(frame.struct.unpack_from("<Q", after, 504), (0,))
        self.assertEqual(libc.prctl(3, 0, 0, 0, 0), parent_dumpable)
        self.assertEqual(frame.resource.getrlimit(frame.resource.RLIMIT_CORE), parent_core)

    def test_real_SIGILL_keeps_every_preceding_shared_write_without_a_dump(self):
        # Actual stores to source[0] and output[1], followed by UD2.
        probe = self.image(bytes.fromhex("c6075ac64201a70f0b"))
        before = self.before()
        expected = bytearray(before)
        expected[64] = 0x5A
        expected[129] = 0xA7
        status, after = frame.memory_call(probe, before, 64, 72, 128, 64, 192, 8)
        self.assertTrue(os.WIFSIGNALED(status))
        self.assertEqual(os.WTERMSIG(status), frame.signal.SIGILL)
        self.assertFalse(os.WCOREDUMP(status))
        self.assertEqual(after, bytes(expected))

    def test_core_control_failure_refuses_before_any_native_write(self):
        # This entry would visibly write source[0]; all guard failures must keep
        # the complete allocation unchanged and report ordinary exit 125.
        probe = self.image(bytes.fromhex("c6075a31c0c3"))
        before = self.before()
        from unittest.mock import Mock
        for results in ((-1,), (0, 1), (0, -1)):
            with self.subTest(results=results):
                fake = SimpleNamespace(prctl=Mock(side_effect=results))
                with patch.object(frame.ctypes, "CDLL", return_value=fake):
                    status, after = frame.memory_call(probe, before, 64, 72, 128, 64, 192, 8)
                self.assertTrue(os.WIFEXITED(status))
                self.assertEqual(os.WEXITSTATUS(status), 125)
                self.assertEqual(after, before)


if __name__ == "__main__":
    unittest.main()
