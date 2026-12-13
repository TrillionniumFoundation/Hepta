"""Execute the actual selected HIA compiler under the native process owner."""
from __future__ import annotations

from contextlib import ExitStack
import ctypes
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import select
import shutil
import struct
import subprocess
import tempfile
import threading
import time
import unittest

from hepta.hia_compiler_producer import SelfhostProducer
from tests import test_hia_worker_compiler_capture as capture_tests
from tests.test_hia_worker_compiler_selection import (
    DELIVERY, EXECUTION, MANIFEST, PIN, SHARED, SHARED_EXECUTION, decode, wire,
)
from tools import generate_hia_worker_compiler_product as product
from tools import generate_hia_worker_compiler_product_bind as admission
from tools import generate_hia_worker_compiler_selection as selection
from tools.hia_agent_native_qualification import add_program

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ("magic", "exit_code", "stop_reason", "wait_status", "child_pid", "stdout_seen",
          "stdout_stored", "stderr_seen", "stderr_stored", "stdout_errno", "stderr_errno",
          "exec_errno", "output_complete", "output_durable", "elapsed_ns", "child_reaped")


def export_vector(names):
    return b"".join(struct.pack("<Q", len(name.encode())) + name.encode() for name in names)


def split_product(raw):
    if len(raw) < 160:
        raise AssertionError("truncated native product")
    magic, selected, object_size, core_size, export_count, export_size, inventory_size, receipt_size = struct.unpack_from("<8s7Q", raw)
    if magic != product.OUTPUT_MAGIC or selected < 160 or object_size < 64 or inventory_size < 64 or receipt_size != 128:
        raise AssertionError("invalid native product header")
    if len(raw) != 160 + selected + object_size + export_size + inventory_size + receipt_size:
        raise AssertionError("incomplete native product")
    at = 160
    admitted = raw[at:at + selected]; at += selected
    emitted = raw[at:at + object_size]; at += object_size
    exports = raw[at:at + export_size]; at += export_size
    inventory = raw[at:at + inventory_size]; at += inventory_size
    process = dict(zip(FIELDS, struct.unpack("<8s15Q", raw[at:])))
    return {"selection": decode(admitted), "object": emitted, "exports_wire": exports,
            "export_count": export_count, "core_bytes": core_size, "inventory": inventory,
            "process": process, "core_sha256": raw[64:96].hex(),
            "object_sha256": raw[96:128].hex(), "runner_sha256": raw[128:160].hex()}


def inventory_names(value):
    raw = value["inventory"]
    magic, status, count, exported, imported, at, reserved, reserved2 = struct.unpack_from("<8s7Q", raw)
    if magic != b"HIAOER01" or status or reserved or reserved2 or len(raw) != 64 + count * 24:
        raise AssertionError("invalid inventory result")
    packet = bytes(64) + value["object"] + value["exports_wire"]
    observed = {"defined": set(), "undefined": set()}
    for i in range(count):
        offset, size, kind = struct.unpack_from("<3Q", raw, 64 + i * 24)
        if kind not in (0, 1) or offset < 64 or offset + size > len(packet):
            raise AssertionError("inventory slice differs")
        observed["defined" if kind else "undefined"].add(packet[offset:offset + size].decode("ascii"))
    if (len(observed["defined"]), len(observed["undefined"])) != (exported, imported):
        raise AssertionError("inventory counts differ")
    return observed


class WorkerCompilerProductSourceTests(unittest.TestCase):
    def test_executable_native_owners_match_their_authors(self):
        self.assertEqual((ROOT / product.SOURCE).read_text(), product.render())
        self.assertEqual((ROOT / product.PACKER_SOURCE).read_text(), product.render_packer())
        self.assertEqual((ROOT / admission.SOURCE).read_text(), admission.render())


@unittest.skipUnless(os.environ.get("HIA_TEST_WORKER_COMPILER_PRODUCT"),
                     "requires actual native producer, supervisor and compiler")
class WorkerCompilerProductNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = Path(os.environ["HIA_TEST_WORKER_COMPILER_PRODUCT"]).resolve(strict=True)
        parts = json.loads((cls.directory / "parts.json").read_bytes())
        cls.executable = Path(parts["product_path"]).resolve(strict=True)
        cls.execution_root = cls.executable.parent
        cls.runner = Path(parts["runner_path"]).read_bytes()
        if sha256(cls.executable.read_bytes()).hexdigest() != parts["product_sha256"]:
            raise AssertionError("native producer differs")
        if sha256(cls.runner).hexdigest() != parts["runner_sha256"]:
            raise AssertionError("native supervisor differs")
        for source in (product.SOURCE, product.PACKER_SOURCE, admission.SOURCE, selection.SOURCE):
            if sha256((ROOT / source).read_bytes()).hexdigest() != parts["source_sha256"][source]:
                raise AssertionError("native producer source differs: " + source)
        cls.compiler = (cls.directory / "hia-core-json").read_bytes()
        cls.manifest_template = json.loads((cls.directory / "compiler-manifest.json").read_bytes())
        cls.sources = {name: (ROOT / name).read_bytes() for name in selection.SOURCE_FILES}
        cls.worker_pin = bytes.fromhex("a5" * 32)

    def setUp(self):
        capture_tests.WorkerCompilerCaptureNativeTests.setUp(self)
        self.program = add_program()
        self.program["schema"] = "hepta.hia.program.v8"
        self.program["exports"] = ["transform"]
        self.core = wire(self.program)

    def invoke(self, *, selected=None, core=None, exports=("transform",), runner_pin=None,
               unsealed=None, deadline=None, parent=None, mutate=None, arguments=()):
        source = os.fsencode(self.source_root)
        choice = wire(self.selected if selected is None else selected)
        names = export_vector(exports)
        with ExitStack() as stack:
            def owned(fd):
                stack.callback(os.close, fd)
                return fd

            def sealed(label, raw, mode):
                fd = owned(os.memfd_create(label, 2))
                at = 0
                while at < len(raw):
                    at += os.write(fd, raw[at:])
                os.fchmod(fd, mode)
                if unsealed != label:
                    fcntl.fcntl(fd, 1033, 15)
                os.lseek(fd, 0, os.SEEK_SET)
                return fd

            runner = sealed("runner", self.runner, 0o500)
            data = sealed("core", self.core if core is None else core, 0o400)
            cwd = owned(os.open(self.folder, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC))
            frame = struct.pack("<8s4Q32s3Q32s4Q", product.REQUEST_MAGIC,
                os.getpid() if parent is None else parent,
                time.monotonic_ns() + 15_000_000_000 if deadline is None else deadline,
                len(source), len(choice), self.worker_pin, runner, data, cwd,
                sha256(self.runner).digest() if runner_pin is None else runner_pin,
                len(exports), len(names), 0, 0) + source + choice + names
            if mutate is not None:
                frame = mutate(frame)
            request = sealed("request", frame, 0o400)
            observed = subprocess.run([str(self.executable), *arguments], stdin=request,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, pass_fds=(runner, data, cwd),
                env={"PATH": ""}, timeout=18)
        self.assertEqual(observed.stderr, b"")
        return observed

    def refusal(self, **kwargs):
        observed = self.invoke(**kwargs)
        self.assertIn(observed.returncode, (65, 74))
        self.assertEqual(observed.stdout, b"")
        return observed

    def check_product(self, observed, *, core=None, selected=None, delivery=None, execution=None):
        self.assertEqual(observed.returncode, 0)
        value = split_product(observed.stdout)
        expected_core = self.core if core is None else core
        self.assertEqual(value["core_bytes"], len(expected_core))
        self.assertEqual(value["core_sha256"], sha256(expected_core).hexdigest())
        self.assertEqual(value["object_sha256"], sha256(value["object"]).hexdigest())
        self.assertEqual(value["runner_sha256"], sha256(self.runner).hexdigest())
        self.assertEqual(value["exports_wire"], export_vector(["transform"]))
        self.assertEqual(value["export_count"], 1)
        self.assertEqual(inventory_names(value)["defined"], {"transform"})
        self.assertLessEqual(inventory_names(value)["undefined"], {"abort", "calloc", "free", "malloc", "memset", "memcpy", "memmove"})
        process = value["process"]
        self.assertEqual(process["magic"], b"HIASBR01")
        for name in ("exit_code", "stop_reason", "wait_status", "stderr_seen", "stderr_stored", "stdout_errno", "stderr_errno", "exec_errno"):
            self.assertEqual(process[name], 0, name)
        for name in ("output_complete", "output_durable", "child_reaped"):
            self.assertEqual(process[name], 1, name)
        self.assertGreater(process["child_pid"], 1)
        self.assertGreater(process["elapsed_ns"], 0)
        self.assertEqual((process["stdout_seen"], process["stdout_stored"]), (len(value["object"]), len(value["object"])))
        producer = SelfhostProducer(self.manifest_path, self.selected[PIN],
                                    delivery_profile=delivery, execution_profile=execution)
        self.assertEqual(value["selection"]["producer_raw"], wire(producer.description()))
        self.assertEqual(value["selection"]["backend_sha256"], producer.backend_identity(self.worker_pin.hex()))
        return value

    def test_actual_selected_compiler_emits_an_object_with_complete_native_custody(self):
        observed = self.invoke()
        value = self.check_product(observed)
        self.assertFalse(value["selection"]["producer"]["whole_worker_self_hosted"])
        self.assertEqual(value["selection"]["executable_sha256"], sha256(self.compiler).hexdigest())
        # An independent C caller observes every u8 input of the real object.
        # The owner itself does not link or execute generated programs.
        compiler = shutil.which("cc")
        self.assertIsNotNone(compiler, "an independent C observation is required")
        with tempfile.TemporaryDirectory(prefix="actual-product-call-", dir=self.execution_root) as temporary:
            directory = Path(temporary)
            obj = directory / "product.o"; obj.write_bytes(value["object"])
            source = directory / "caller.c"
            source.write_text("#include <stdint.h>\nextern uint8_t transform(uint8_t);\n"
                              "int main(void){for(unsigned x=0;x<256;++x)"
                              "if(transform((uint8_t)x)!=(uint8_t)(x+7))return 1;return 0;}\n")
            executable = directory / "observe"
            built = subprocess.run([compiler, "-std=c11", "-Werror", str(source), str(obj),
                "-Wl,-z,defs,-z,noexecstack", "-o", str(executable)], capture_output=True, timeout=20)
            self.assertEqual(built.returncode, 0, built.stderr)
            run = subprocess.run([str(executable)], capture_output=True, timeout=5)
            self.assertEqual((run.returncode, run.stdout, run.stderr), (0, b"", b""))
            evidence = self.directory / "observed-product"
            evidence.mkdir(mode=0o700, exist_ok=True)
            (evidence / "native-product.bin").write_bytes(observed.stdout)
            (evidence / "core.json").write_bytes(self.core)
            (evidence / "program.o").write_bytes(value["object"])
            (evidence / "compiler-manifest.json").write_bytes(self.manifest_path.read_bytes())
            (evidence / "caller.c").write_text(source.read_text())
            (evidence / "observation.json").write_text(json.dumps({
                "native_owner_returncode": observed.returncode,
                "core_sha256": value["core_sha256"], "object_sha256": value["object_sha256"],
                "compiler_executable_sha256": value["selection"]["executable_sha256"],
                "runner_sha256": value["runner_sha256"],
                "native_product_sha256": sha256(observed.stdout).hexdigest(),
                "independent_caller": {"input_count": 256, "compile_returncode": built.returncode,
                    "returncode": run.returncode, "executable_sha256": sha256(executable.read_bytes()).hexdigest()},
                "generated_program_executed_by_native_owner": False,
                "whole_native_worker_qualified": False,
            }, sort_keys=True, indent=2) + "\n")

    def test_changed_core_is_bound_to_changed_actual_object_bytes(self):
        original = self.check_product(self.invoke())
        changed = add_program(increment=9); changed["schema"] = "hepta.hia.program.v8"; changed["exports"] = ["transform"]
        changed_core = wire(changed)
        following = self.check_product(self.invoke(core=changed_core), core=changed_core)
        self.assertNotEqual(original["core_sha256"], following["core_sha256"])
        self.assertNotEqual(original["object_sha256"], following["object_sha256"])

    def test_object_precursor_retains_selected_delivery_and_execution_identity(self):
        identities = []
        for delivery, execution in ((None, None), (SHARED, None), (SHARED, SHARED_EXECUTION)):
            selected = dict(self.selected)
            if delivery is not None:
                selected[DELIVERY] = delivery
            if execution is not None:
                selected[EXECUTION] = execution
            value = self.check_product(self.invoke(selected=selected), delivery=delivery, execution=execution)
            self.assertEqual(value["object"][:4], b"\x7fELF")
            identities.append(value["selection"]["backend_sha256"])
        self.assertEqual(len(set(identities)), 3)

    def test_malformed_core_and_wrong_export_inventory_refuse_after_actual_compiler_invocation(self):
        for core in (b"not core", b"{}", self.core[:-1]):
            self.refusal(core=core)
        for names in (("different",), ("transform", "transform"), ("transform", "another")):
            self.refusal(exports=names)

    def test_selected_hash_source_and_profile_mismatches_stay_closed(self):
        for changed in ({**self.selected, PIN: "0" * 64}, {**self.selected, DELIVERY: "wrong"},
                        {**self.selected, EXECUTION: SHARED_EXECUTION}, {MANIFEST: str(self.manifest_path)},
                        {**self.selected, "ignored": None}):
            self.refusal(selected=changed)
        source = self.source_files[0]
        source.chmod(0o600); source.write_bytes(source.read_bytes() + b" "); source.chmod(0o400)
        self.refusal()

    def test_runner_pin_input_seals_parent_deadline_and_framing_are_enforced(self):
        self.refusal(runner_pin=bytes(32))
        for kind in ("request", "core", "runner"):
            self.refusal(unsealed=kind)
        self.refusal(deadline=1)
        self.refusal(parent=os.getpid() + 1)
        self.refusal(core=b"")
        self.refusal(core=b" " * (8 * 1024 * 1024 + 1))
        self.refusal(exports=())
        self.refusal(arguments=("ignored",))
        for mutation in (lambda raw: raw[:-1], lambda raw: raw + b"x", lambda raw: b"wrong!!!" + raw[8:]):
            self.refusal(mutate=mutation)
        for at, value in ((72, 0), (80, 1), (128, 129), (136, 0), (144, 1)):
            def mutation(raw, at=at, value=value):
                changed = bytearray(raw); struct.pack_into("<Q", changed, at, value); return bytes(changed)
            self.refusal(mutate=mutation)

    def test_selection_is_rechecked_after_the_real_compiler_process_lifetime(self):
        # The second open of the final source belongs to the completed initial
        # readback. The compiler path has already been rechecked at that point.
        # Replace it with identical bytes, let the retained sealed compiler run,
        # and require the post-execution file identity check to refuse output.
        replacement = self.folder / "replacement"
        replacement.write_bytes(self.compiler); replacement.chmod(0o500)
        libc = ctypes.CDLL(None, use_errno=True)
        descriptor = libc.inotify_init1(os.O_CLOEXEC | os.O_NONBLOCK)
        self.assertGreaterEqual(descriptor, 0); self.addCleanup(os.close, descriptor)
        self.assertGreaterEqual(libc.inotify_add_watch(descriptor, os.fsencode(self.source_files[-1]), 0x20), 0)
        observed = []
        errors = []

        def replace_after_initial_readback():
            try:
                count = 0
                until = time.monotonic() + 5
                while count < 2:
                    remaining = until - time.monotonic()
                    if remaining <= 0 or not select.select([descriptor], [], [], remaining)[0]:
                        raise AssertionError("native pre-execution captures were not observed")
                    raw = os.read(descriptor, 4096)
                    at = 0
                    while at + 16 <= len(raw):
                        _, mask, _, size = struct.unpack_from("iIII", raw, at)
                        count += int(bool(mask & 0x20)); at += 16 + size
                os.replace(replacement, self.compiler_path)
                observed.append(count)
            except BaseException as error:
                errors.append(error)

        thread = threading.Thread(target=replace_after_initial_readback)
        thread.start()
        try:
            self.refusal()
        finally:
            thread.join(timeout=6)
        self.assertFalse(thread.is_alive())
        self.assertEqual(errors, [])
        self.assertEqual(observed, [2])
        self.assertEqual(self.compiler_path.read_bytes(), self.compiler)


if __name__ == "__main__":
    unittest.main()
