"""Explicit external-input component controls; never an installed-parent PASS.

Run this script directly with its pinned production-goal module and original
Runtime checkout. Synthetic source/payload/report fixtures are used only for
refusal controls. The three subprocess controls execute the unchanged R7 owner.
"""
import ast
import copy
import ctypes
import hashlib
import json
import mmap
import os
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import time
import types
import unittest

ROOT = Path(__file__).resolve().parent
MODULE_PATH = Path(os.environ.get("HIA_PRODUCTION_GOAL_SOURCE",
                                  str(ROOT / "hia_production_native_goal.py"))).resolve(strict=True)
RUNTIME = Path(os.environ.get("HIA_PRODUCTION_TEST_RUNTIME",
                             "/tmp/P1-production-mcp-adapter/frozen-r7")).resolve(strict=True)
TEMPLATE = Path(os.environ.get("HIA_PRODUCTION_TEMPLATE_SOURCE",
                              str(ROOT / "D411-generate_hia_native_filter.py"))).resolve(strict=True)


def load(name, path):
    module = types.ModuleType(name)
    module.__file__ = str(path)
    exec(compile(path.read_bytes(), str(path), "exec", dont_inherit=True), module.__dict__)
    return module


GOAL = load("production_native_goal_component", MODULE_PATH)
CONSUMER_PATH = RUNTIME / "tests/hia_current_native_acceptance.py"
assert hashlib.sha256(CONSUMER_PATH.read_bytes()).hexdigest() == "2eff41f7c61786df0eeee62233c4c5302eb1c30ec098031b3d02fa38b27254fa"
CONSUMER = load("exact_original_r7_goal_owner", CONSUMER_PATH)
TEMPLATE_RAW = TEMPLATE.read_bytes()
assert hashlib.sha256(TEMPLATE_RAW).hexdigest() == "27f3987cf94d33fca43dbfd23948d78cf9f9448dc565bf487e30891672dbcb80"
# These exact two original definitions need only stdlib struct in their default
# branch. No alternative template implementation or actual solver is supplied.
TEMPLATE_AST = ast.parse(TEMPLATE_RAW)
DEFINITIONS = [node for node in TEMPLATE_AST.body
               if isinstance(node, ast.FunctionDef) and node.name in {"template", "elf_header"}]
assert len(DEFINITIONS) == 2
TEMPLATE_NAMESPACE = {"struct": struct, "WIRE_BYTES": 8 << 20,
                      "OUTPUT_BYTES": 8 << 20, "WORKSPACE_BYTES": 16 << 20}
exec(compile(ast.Module(body=DEFINITIONS, type_ignores=[]), str(TEMPLATE), "exec"), TEMPLATE_NAMESPACE)
TEMPLATE_FUNCTION = TEMPLATE_NAMESPACE["template"]


class EvidenceCase(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-goal-component-")
        self.output = Path(self.temporary.name)

    def tearDown(self):
        destination = os.environ.get("HIA_PRODUCTION_COMPONENT_RECORDS")
        if destination:
            directory = Path(destination).resolve(strict=True) / self._testMethodName
            shutil.copytree(self.output, directory, symlinks=True)
        self.temporary.cleanup()


def fixture():
    source = b"component synthetic CNF source; not a production solver\n"
    packer = b"component synthetic source pin; original template follows\n"
    payload = b"\x31\xc0\xc3" + bytes(range(31))
    metadata = {"schema": "hepta.hia.current-proof-native-release.v1",
        "modules": [{"path": GOAL.CNF_SOURCE, "source": GOAL.pin(source), "flat": GOAL.pin(payload)}],
        "source_files": {GOAL.CNF_SOURCE: GOAL.pin(source), GOAL.PACKER_SOURCE: GOAL.pin(packer)},
        "compiler": {"bytes": 17, "sha256": "a" * 64}}
    prefix, calls = TEMPLATE_FUNCTION()
    binary = bytearray(prefix)
    struct.pack_into("<QQ", binary, 96, len(prefix) + len(payload), len(prefix) + len(payload))
    struct.pack_into("<i", binary, calls[0], len(prefix) - calls[0] - 4)
    binary.extend(payload)
    return bytes(binary), metadata, source, packer, payload, len(prefix), calls[0]


class EnvelopeControls(unittest.TestCase):
    def test_exact_original_default_envelope_extraction(self):
        binary, metadata, source, packer, payload, offset, call = fixture()
        actual, evidence = GOAL._extract_cnf(binary, metadata, source, packer, TEMPLATE_FUNCTION)
        self.assertEqual(actual, payload)
        self.assertEqual(offset, 489)
        self.assertEqual(evidence["payload_offset"], offset)
        self.assertEqual(evidence["unique_call_displacement_offset"], call)
        self.assertTrue(evidence["whole_elf_reconstructed_equal"])
        self.assertFalse(evidence["fresh_compilation_performed"])
        self.assertEqual(evidence["retained_metadata_compiler_declaration"], metadata["compiler"])

    def test_complete_prefix_and_payload_mutations_refused(self):
        binary, metadata, source, packer, payload, offset, call = fixture()
        # Whole-header, entry, PHDR, NX-stack, ordinary stub, relocation and tail.
        for at in (0, 18, 24, 56, 64, 96, 104, 120, 150, 180, call, offset - 1, offset, len(binary) - 1):
            with self.subTest(offset=at):
                changed = bytearray(binary)
                changed[at] ^= 1
                with self.assertRaises(ValueError):
                    GOAL._extract_cnf(bytes(changed), metadata, source, packer, TEMPLATE_FUNCTION)
        for changed in (binary[:-1], binary + b"\0"):
            with self.assertRaises(ValueError):
                GOAL._extract_cnf(changed, metadata, source, packer, TEMPLATE_FUNCTION)

    def test_duplicate_missing_and_foreign_source_modules_refused(self):
        binary, metadata, source, packer, *_ = fixture()
        changes = []
        changed = copy.deepcopy(metadata); changed["modules"].append(changed["modules"][0]); changes.append(changed)
        changed = copy.deepcopy(metadata); changed["modules"] = []; changes.append(changed)
        changed = copy.deepcopy(metadata); changed["source_files"][GOAL.CNF_SOURCE] = GOAL.pin(b"foreign"); changes.append(changed)
        changed = copy.deepcopy(metadata); changed["source_files"][GOAL.PACKER_SOURCE] = GOAL.pin(b"foreign"); changes.append(changed)
        for changed in changes:
            with self.assertRaises(ValueError):
                GOAL._extract_cnf(binary, changed, source, packer, TEMPLATE_FUNCTION)
        with self.assertRaises(ValueError):
            GOAL._extract_cnf(binary, metadata, source + b"x", packer, TEMPLATE_FUNCTION)

    def test_numeric_pin_bool_and_invalid_compiler_refused(self):
        binary, metadata, source, packer, *_ = fixture()
        for position in ("source", "flat", "compiler"):
            changed = copy.deepcopy(metadata)
            row = changed[position] if position == "compiler" else changed["modules"][0][position]
            row["bytes"] = True
            with self.assertRaises(ValueError):
                GOAL._extract_cnf(binary, changed, source, packer, TEMPLATE_FUNCTION)
        changed = copy.deepcopy(metadata); changed["compiler"]["sha256"] = "A" * 64
        with self.assertRaises(ValueError):
            GOAL._extract_cnf(binary, changed, source, packer, TEMPLATE_FUNCTION)

    def test_unique_original_call_and_template_required(self):
        binary, metadata, source, packer, *_ = fixture()
        prefix, calls = TEMPLATE_FUNCTION()
        for bad in ((), (True,), (calls[0], calls[0]), (2,)):
            with self.assertRaises(ValueError):
                GOAL._extract_cnf(binary, metadata, source, packer, lambda: (prefix, bad))
        changed = bytearray(prefix); changed[calls[0] - 1] ^= 1
        with self.assertRaises(ValueError):
            GOAL._extract_cnf(binary, metadata, source, packer, lambda: (changed, calls))

    def test_duplicate_json_keys_and_nonfinite_refused(self):
        for raw in (b'{"modules":[],"modules":[]}', b'{"x":NaN}', b'{"x":Infinity}', b'{"x":"\xff"}'):
            with self.assertRaises((ValueError, UnicodeError)):
                GOAL.strict_json(raw)


class PhysicalControls(EvidenceCase):
    def tree(self):
        root = self.output / "observer"
        root.mkdir(mode=0o700)
        (root / "tools").mkdir(mode=0o700)
        raw = b"# component only\n"
        identity = GOAL._write(root / "tools/example.py", raw, 0o644)
        inventory = {"tools/example.py": {**GOAL.pin(raw), "mode": 0o644, "identity": identity,
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}}
        return root, inventory

    def test_complete_closed_tree_accepts_then_rejects_extra_cache(self):
        root, inventory = self.tree()
        self.assertEqual(GOAL._checked_tree(root, inventory)["files"], 1)
        (root / "tools/__pycache__").mkdir()
        with self.assertRaises(ValueError):
            GOAL._checked_tree(root, inventory)

    def test_same_size_source_replacement_and_mode_change_refused(self):
        root, inventory = self.tree()
        path = root / "tools/example.py"
        raw = path.read_bytes()
        path.write_bytes(b"x" + raw[1:])
        with self.assertRaises(ValueError):
            GOAL._checked_tree(root, inventory)
        path.write_bytes(raw); path.chmod(0o600)
        with self.assertRaises(ValueError):
            GOAL._checked_tree(root, inventory)

    def test_symlink_and_hardlink_refused(self):
        root, inventory = self.tree()
        os.link(root / "tools/example.py", self.output / "extra-hardlink")
        with self.assertRaises(ValueError):
            GOAL._checked_tree(root, inventory)
        (self.output / "extra-hardlink").unlink()
        (root / "tools/example.py").unlink()
        (root / "tools/example.py").symlink_to("/dev/null")
        with self.assertRaises(ValueError):
            GOAL._checked_tree(root, inventory)

    def test_actual_loaded_rx_bytes_and_writable_refusal(self):
        image = b"\x31\xc0\xc3" + bytes(range(31))
        memory = mmap.mmap(-1, len(image), prot=mmap.PROT_READ | mmap.PROT_WRITE)
        try:
            memory.write(image)
            address = ctypes.addressof(ctypes.c_char.from_buffer(memory))
            protect = ctypes.CDLL(None, use_errno=True).mprotect
            protect.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
            protect.restype = ctypes.c_int
            self.assertEqual(protect(address, len(image), mmap.PROT_READ | mmap.PROT_EXEC), 0)
            native = types.SimpleNamespace(_image_address=address, _image_size=len(image),
                image_sha256=GOAL.pin(image)["sha256"], _entry=ctypes.CFUNCTYPE(ctypes.c_uint64)(address))
            row = GOAL._loaded(native, image, self.output, "component-not-executed")
            self.assertTrue(row["whole_loaded_bytes_equal_package_payload"])
            self.assertEqual(protect(address, len(image), mmap.PROT_READ | mmap.PROT_WRITE), 0)
            with self.assertRaises(ValueError):
                GOAL._loaded(native, image, self.output, "writable-refused")
        finally:
            memory.close()


def synthetic_goal():
    source, image = GOAL.pin(b"synthetic source"), GOAL.pin(b"synthetic image")
    goal = {"schema": "hepta.hia.agent.production-scalar-goal.v1", "status": "proved",
        "policy": copy.deepcopy(GOAL.POLICY), "finite_samples_used_as_proof": False,
        "host_solver_fallback_allowed": False, "native_proof_attempted": True,
        "native_identity": {"source_sha256": source["sha256"], "image_sha256": image["sha256"]},
        "verification": {"solver": {"name": "HIA", "library_sha256": image["sha256"]},
            "status": "verified", "claims": {"all_scalar_inputs_in_declared_widths": True},
            "obligations": [{"result": "unsat", "discharge": {"image_sha256": image["sha256"]}}]}}
    return goal, source, image


class ResultControls(unittest.TestCase):
    def test_goal_false_image_host_solver_and_policy_refused(self):
        goal, source, image = synthetic_goal()
        GOAL._validate_goal(goal, source, image)
        changes = []
        changed = copy.deepcopy(goal); changed["policy"]["timeout_ms"] = 5001; changes.append(changed)
        changed = copy.deepcopy(goal); changed["policy"]["max_obligations"] = True; changes.append(changed)
        changed = copy.deepcopy(goal); changed["verification"]["solver"]["name"] = "host"; changes.append(changed)
        changed = copy.deepcopy(goal); changed["native_identity"]["image_sha256"] = "f" * 64; changes.append(changed)
        changed = copy.deepcopy(goal); changed["verification"]["obligations"] = []; changes.append(changed)
        changed = copy.deepcopy(goal); changed["verification"]["claims"]["all_scalar_inputs_in_declared_widths"] = 1; changes.append(changed)
        for changed in changes:
            with self.assertRaises(ValueError):
                GOAL._validate_goal(changed, source, image)

    def test_refutation_requires_same_native_counterexample(self):
        goal, source, image = synthetic_goal()
        goal.update(status="refuted", counterexample={"component": 0})
        goal["verification"].update(status="rejected", obligations=[{"result": "sat", "counterexample_replay": {"component": 0}}])
        GOAL._validate_goal(goal, source, image)
        del goal["verification"]["obligations"][0]["counterexample_replay"]
        with self.assertRaises(ValueError):
            GOAL._validate_goal(goal, source, image)

    def test_original_absolute_deadline_refuses_bool_expired_and_reset(self):
        now = time.monotonic_ns()
        for deadline in (True, now - 1, now + 181_000_000_000):
            with self.assertRaises(ValueError):
                GOAL._valid_deadline(deadline)
        GOAL._valid_deadline(time.monotonic_ns() + 100_000_000)


class OwnedProcessControls(EvidenceCase):
    def run_owned(self, code, seconds, packet=b"component-only\n"):
        path = self.output / "fixture.py"
        GOAL._write(path, code.encode(), 0o600)
        result = GOAL._capture(CONSUMER,
            [str(Path(sys.executable).resolve()), "-I", "-B", str(path)], self.output,
            env={"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C"},
            packet=packet, deadline_ns=time.monotonic_ns() + int(seconds * 1e9))
        GOAL._save(self.output / "component-process-result.json", result)
        return result

    def test_actual_original_owner_success_and_raw_input(self):
        row = self.run_owned("import sys\nsys.stdout.buffer.write(sys.stdin.buffer.read())\n", 2)
        self.assertTrue(row["successful_execution"])
        self.assertTrue(row["owned_tree_closed"])
        self.assertEqual(row["command"]["owner"]["closure_proof"], "waitpid_echild")
        self.assertEqual((self.output / "assessor.stdin").read_bytes(), b"component-only\n")
        self.assertEqual((self.output / "assessor.stdout").read_bytes(), b"component-only\n")
        self.assertFalse(row["automatic_retry"])

    def test_actual_timeout_closes_and_retains_unknown(self):
        row = self.run_owned("import time\ntime.sleep(10)\n", 0.15)
        self.assertFalse(row["successful_execution"])
        self.assertTrue(row["owned_tree_closed"])
        self.assertTrue(row["command"]["timed_out"])
        self.assertTrue(row["command"]["owner"]["cancelled"])
        self.assertTrue(row["absolute_deadline_exceeded"])
        self.assertFalse(row["work_deadline_extended_for_cleanup"])
        self.assertFalse(row["outer_owner_proof_required"])
        self.assertLess(row["elapsed_ns"], 3_000_000_000)

    def test_actual_parent_exit_detached_child_is_not_success(self):
        row = self.run_owned("import os,time\nif os.fork()==0:\n os.setsid()\n time.sleep(10)\nelse:\n os._exit(0)\n", 2)
        self.assertFalse(row["successful_execution"])
        self.assertTrue(row["owned_tree_closed"])
        self.assertTrue(row["command"]["owner"]["descendants_after_leader_exit"])
        self.assertGreaterEqual(row["command"]["owner"]["reaped_descendants"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
