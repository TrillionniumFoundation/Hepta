"""Actual HIA production caller and complete leaf-subject bundle controls."""
from __future__ import annotations
import ast
import ctypes
import _ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import stat
import struct
import subprocess
import tempfile
import unittest

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import verify_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from hepta.hia_safe_core_leaf_elf import bind_scalar_leaf_artifact
from tests.test_hia_scalar_leaf_input_native import fixture, packet
from tests.test_hia_scalar_leaf_linker_native import image, close_image
from tools import generate_hia_scalar_leaf_pipeline as author
from tools import generate_hia_scalar_workspace_pipeline as predecessor

ROOT = Path(__file__).resolve().parents[1]
_COMPONENTS = None

def pack_input(parts):
    return struct.pack("<8Q", author.MAGIC, 3, *(len(p) for p in parts), 0, 0, 0) + b"".join(parts)

def unpack_result(raw):
    if len(raw) < 64:
        raise ValueError("short complete-subject bundle")
    magic, version, pair_size, frame_size, object_size, shared_size, a, b = struct.unpack_from("<8Q", raw)
    if (magic, version, a, b) != (int.from_bytes(b"HIALBC01", "little"), 1, 0, 0):
        raise ValueError("closed bundle header differs")
    sizes = (pair_size, frame_size, object_size, shared_size)
    if (not 2 <= pair_size <= author.WIRE_LIMIT or not 64 <= frame_size <= author.wire.MAX_FRAME
            or not 64 <= object_size <= 4096 or not 64 <= shared_size <= 16384):
        raise ValueError("closed bundle bounds differ")
    if len(raw) != 64 + sum(sizes) or len(raw) > author.RESULT_LIMIT:
        raise ValueError("complete bundle extent differs")
    items = []
    at = 64
    for size in sizes:
        items.append(raw[at:at + size]); at += size
    return tuple(items)

def reference(checked, raw, capacity):
    machine = _Machine(checked, 50000000, 64 << 20, None, 256)
    roots = [_Owner(-1, bytearray(raw)), _Owner(-2, bytearray(b"\xa5" * capacity)),
             _Owner(-3, bytearray())]
    result = machine.invoke(checked.as_dict()["functions"][0],
        [_View(roots[0], False), _View(roots[1], True), _View(roots[2], True)])[0]
    assert bytes(roots[0].data) == raw
    return result, bytes(roots[1].data)

def limits():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (512 << 20, 512 << 20))

def refusal_source(value):
    return ("hia-asm.v1 hepta.hia.program.v8 leaf_caller_refusal_fixture\n"
            "fn f0(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(read,write,trap) entry(b0)\n"
            "block b0(s:readbuf,o:mutbuf,w:mutbuf)\n"
            f'  answer:u32 = const() {{"value":{value}}}\n'
            "  ret(answer)\nend\n").encode()

def components():
    global _COMPONENTS
    if _COMPONENTS is not None:
        return _COMPONENTS
    from tools.qualify_hia_selfhost import compile_stage
    selected = os.environ.get("HEPTA_HIA_LEAF_PIPELINE_EVIDENCE")
    temporary = None if selected else tempfile.TemporaryDirectory(prefix="hia-leaf-pipeline-")
    folder = Path(selected) if selected else Path(temporary.name)
    if selected:
        folder.mkdir(mode=0o700)
    compiler = Path(os.environ["HEPTA_HIA_LEAF_COMPONENT_COMPILER"])
    expected = os.environ["HEPTA_HIA_LEAF_COMPONENT_COMPILER_SHA256"]
    compiler_raw = compiler.read_bytes()
    if len(expected) != 64 or sha256(compiler_raw).hexdigest() != expected:
        raise AssertionError("explicit component compiler identity differs")
    paths = (*author.PART_SOURCES, author.PACKER)
    captured = {name: (ROOT / name).read_bytes() for name in paths}
    images, receipts = {}, {}
    for role, name in zip((*author.ROLES, "packer"), paths):
        path, receipt = compile_stage(folder, role, compiler, captured[name])
        images[role], receipts[role] = path.read_bytes(), receipt
        print("native leaf caller component", role, len(images[role]),
              sha256(images[role]).hexdigest(), flush=True)
    # Deliberate error/extent fixtures only exercise carrier refusals. They
    # never supply successful producer/proof evidence.
    for role, value in (("refusal", 0xffffffff), ("zero", 0), ("overflow", 0x1000001), ("space", 0xfffffffe)):
        path, receipt = compile_stage(folder, "fixture-" + role, compiler, refusal_source(value))
        images[role], receipts["fixture-" + role] = path.read_bytes(), receipt
    if compiler.read_bytes() != compiler_raw or any((ROOT / n).read_bytes() != b for n, b in captured.items()):
        raise AssertionError("caller compilation inputs changed")
    observation = {"schema": "hepta.hia.leaf-pipeline-components.v1",
        "compiler_sha256": expected,
        "source_sha256": {name: sha256(raw).hexdigest() for name, raw in captured.items()},
        "native_compile_receipts": receipts,
        "current_aggregate_source_qualified": False, "whole_native_delivery_qualified": False,
        "native_leaf_byte_proof_qualified": False, "agent_leaf_lifecycle_qualified": False}
    (folder / "component-observation.json").write_text(json.dumps(observation, indent=2, sort_keys=True) + "\n")
    _COMPONENTS = folder, images, temporary
    return _COMPONENTS

class ScalarLeafPipelineSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.document = author.document()
        cls.checked = verify_program(cls.document)

    def test_physical_source_shared_encoder_and_original_graph_limits(self):
        self.assertEqual((ROOT / author.PACKER).read_bytes(), render_assembly(self.document).encode())
        self.assertEqual(predecessor.ROLES, ("workspace", "admission", "projector", "module", "linker"))
        self.assertEqual(author.ROLES, ("input", "producer", "shared"))
        functions = self.document["functions"]
        self.assertLessEqual(len(functions), 128)
        self.assertLessEqual(sum(len(f["blocks"]) for f in functions), 1536)
        self.assertLessEqual(sum(len(b["ops"]) for f in functions for b in f["blocks"]), 8192)
        for fn in functions:
            self.assertLessEqual(len(fn["blocks"]), 256)
            definitions = [p["name"] for b in fn["blocks"] for p in b["params"]]
            definitions += [p["name"] for b in fn["blocks"] for op in b["ops"] for p in op["out"]]
            self.assertLess(max(int(n[1:]) for n in definitions), 2048)
        source = author.source_program()
        self.assertNotIn("subprocess", source)
        self.assertNotIn(".S", source)
        self.assertLessEqual(len(author.LABELS) * 8, 176)

    def test_actual_hia_vm_binds_complete_images_and_exact_rel32_sites(self):
        prefix, holes = author.template()
        parts = (b"first-part", b"SECOND", b"third.native")
        payload = pack_input(parts)
        expected = bytearray(prefix)
        extent = len(prefix) + sum(map(len, parts))
        struct.pack_into("<QQ", expected, 96, extent, extent)
        offset = len(prefix)
        for role, part in zip(author.ROLES, parts):
            struct.pack_into("<i", expected, holes[role], offset - holes[role] - 4)
            offset += len(part)
        expected.extend(b"".join(parts))
        size, output = reference(self.checked, payload, 4096)
        self.assertEqual((size, output[:size]), (len(expected), bytes(expected)))
        self.assertEqual(output[size:], b"\xa5" * (4096 - size))
        self.assertEqual(struct.unpack_from("<HHI", output, 16), (2, 62, 1))
        self.assertEqual(struct.unpack_from("<HHH", output, 52), (64, 56, 2))
        self.assertEqual(struct.unpack_from("<II", output, 64), (1, 5))
        self.assertEqual(struct.unpack_from("<II", output, 120), (0x6474e551, 6))

    def test_closed_packing_refuses_before_any_output(self):
        payload = pack_input((b"a", b"bb", b"ccc"))
        cases = [b"", payload[:63], payload[:-1], payload + b"x"]
        for offset, value in ((0, 0), (8, 2), (16, 0), (16, 1048577),
                              (24, 0), (32, 0), (40, 1), (48, 1), (56, 1)):
            changed = bytearray(payload); struct.pack_into("<Q", changed, offset, value); cases.append(bytes(changed))
        for raw in cases:
            status, output = reference(self.checked, raw, 4096)
            self.assertGreaterEqual(status, 4294967292)
            self.assertEqual(output, b"\xa5" * 4096)
        status, output = reference(self.checked, payload, 8)
        self.assertEqual((status, output), (0xfffffffe, b"\xa5" * 8))


class ScalarLeafReleaseSourceTests(unittest.TestCase):
    def test_physical_release_closes_actual_native_sources_before_publication(self):
        from tools.generate_hia_scalar_leaf_release import build_recipe, RECIPE, SOURCES, OUTPUTS
        from tools.hia_native_release_dependencies import read_recipe
        raw = (ROOT / RECIPE).read_bytes()
        recipe = build_recipe(ROOT)
        self.assertEqual(recipe.binary(), raw)
        decoded = read_recipe(raw)
        self.assertEqual(decoded["publications"], list(OUTPUTS))
        self.assertEqual(OUTPUTS, ("hia-scalar-leaf-build",))
        self.assertEqual(set(decoded["sources"]), set(SOURCES))
        self.assertTrue(set((*author.PART_SOURCES, author.PACKER)).issubset(SOURCES))
        self.assertTrue(all(name.startswith("examples/hia_bootstrap/") and name.endswith(".hepta")
                            for name in SOURCES))
        self.assertEqual(recipe.nodes[-1][0], 7)
        self.assertLessEqual(len(recipe.nodes), 8192)
        self.assertLessEqual(recipe.next_handle - 1, 2048)
        self.assertLessEqual(len(raw), 1048576)

class NativeScalarLeafPipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder, cls.images, cls.temporary = components()
        cls.packer = image(cls.images["packer"])
        cls.addClassCleanup(close_image, cls.packer)

    def pack(self, parts, *, name="leaf-build", raw=None, capacity=author.BUNDLE_LIMIT):
        raw = pack_input(parts) if raw is None else raw
        source = ctypes.create_string_buffer(raw, max(1, len(raw)) + 32)
        output = ctypes.create_string_buffer(b"\xa5" * (capacity + 32), capacity + 32)
        scratch = ctypes.create_string_buffer(b"\x5a" * 32, 32)
        before = bytes(source)
        size = self.packer._entry(source, len(raw), output, capacity, scratch, 0)
        self.assertEqual(bytes(source), before)
        self.assertEqual(bytes(output)[capacity:], b"\xa5" * 32)
        self.assertEqual(bytes(scratch), b"\x5a" * 32)
        if size >= 4294967292:
            self.assertEqual(bytes(output), b"\xa5" * (capacity + 32))
            return size, None
        self.assertLessEqual(size, capacity)
        self.assertEqual(bytes(output)[size:capacity], b"\xa5" * (capacity - size))
        path = self.folder / name
        data = bytes(output)[:size]
        if path.exists():
            found = path.lstat()
            self.assertTrue(stat.S_ISREG(found.st_mode))
            self.assertEqual((stat.S_IMODE(found.st_mode), found.st_nlink, found.st_uid),
                             (0o500, 1, os.getuid()))
            self.assertEqual(path.read_bytes(), data)
        else:
            with path.open("xb") as out:
                out.write(data)
            path.chmod(0o500)
        return size, path

    def product(self):
        parts = tuple(self.images[role] for role in author.ROLES)
        size, path = self.pack(parts)
        self.assertLess(size, 4294967292)
        return path

    def run_product(self, product, payload, *, arguments=(), stdout=subprocess.PIPE, stdin=None):
        if stdin is None:
            process = subprocess.run([str(product.resolve()), *arguments], input=payload,
                stdout=stdout, stderr=subprocess.PIPE, timeout=20, cwd=self.folder,
                env={"PATH": "/nonexistent", "LC_ALL": "C"}, preexec_fn=limits)
        else:
            process = subprocess.run([str(product.resolve()), *arguments], stdin=stdin,
                stdout=stdout, stderr=subprocess.PIPE, timeout=20, cwd=self.folder,
                env={"PATH": "/nonexistent", "LC_ALL": "C"}, preexec_fn=limits)
        return process

    def test_actual_syscall_product_holds_original_subjects_and_executes_every_operation(self):
        product = self.product()
        expected_functions = {"identity": lambda x: x, "const": lambda x: 3,
            "int.add.wrap": lambda x: x + 3, "int.sub.wrap": lambda x: x - 3,
            "int.mul.wrap": lambda x: x * 3, "bit.and": lambda x: x & 3,
            "bit.or": lambda x: x | 3, "bit.xor": lambda x: x ^ 3, "bit.not": lambda x: ~x}
        observations = []
        for operation, expected in expected_functions.items():
            core, plan, frame = fixture(operation)
            original = json.dumps([core, plan], indent=2).encode()
            result = self.run_product(product, original)
            self.assertEqual((result.returncode, result.stderr), (0, b""))
            pair, actual_frame, obj, final = unpack_result(result.stdout)
            self.assertEqual((pair, actual_frame), (original, frame))
            self.assertTrue(bind_scalar_leaf_artifact(obj, final, "calculate"))
            artifact = self.folder / ("caller-" + operation + ".so")
            artifact.write_bytes(final)
            library = ctypes.CDLL(str(artifact.resolve()), mode=os.RTLD_LOCAL | os.RTLD_NOW)
            try:
                fn = library.calculate; fn.argtypes, fn.restype = [ctypes.c_uint64], ctypes.c_uint64
                for high in (0, 0xffffffffffffff00, 0x8000000000000000, 0x123456789abcde00):
                    for low in range(256):
                        self.assertEqual(fn(high | low), expected(low) & 255)
                del fn
            finally:
                _ctypes.dlclose(library._handle)
            self.assertEqual(artifact.read_bytes(), final)
            (self.folder / ("bundle-" + operation + ".bin")).write_bytes(result.stdout)
            observations.append({"operation": operation, "input_sha256": sha256(original).hexdigest(),
                "bundle_sha256": sha256(result.stdout).hexdigest(), "object_sha256": sha256(obj).hexdigest(),
                "shared_sha256": sha256(final).hexdigest(), "returncode": result.returncode})
        (self.folder / "actual-subject-observation.json").write_text(json.dumps(observations, indent=2) + "\n")

    def test_original_large_subjects_survive_actual_stdin_stdout(self):
        product = self.product(); core, plan, expected = fixture()
        a = json.dumps(core, separators=(",", ":")).encode()
        b = json.dumps(plan, separators=(",", ":")).encode()
        a = b"{" + b" " * (8388608 - len(a)) + a[1:]
        b = b"{" + b" " * (8388608 - len(b)) + b[1:]
        raw = b"[" + a + b"," + b + b"]"
        self.assertEqual(len(raw), 16777219)
        result = self.run_product(product, raw)
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        subjects = unpack_result(result.stdout)
        self.assertEqual((subjects[0], subjects[1]), (raw, expected))
        self.assertTrue(bind_scalar_leaf_artifact(subjects[2], subjects[3], "calculate"))
        overflow = self.run_product(product, raw + b" ")
        self.assertEqual((overflow.returncode, overflow.stdout), (3, b""))

    def test_core_plan_liveness_argv_and_io_refusals_publish_no_bundle(self):
        product = self.product(); core, plan, _ = fixture("int.add.wrap")
        raw = packet(core, plan)
        wrong = dict(plan, core_sha256="0" * 64)
        interference = json.loads(json.dumps(plan)); interference["value_registers"]["answer"] = "r9"
        for payload in (b"", b"{}", raw[:-1], packet(core, wrong), packet(core, interference)):
            result = self.run_product(product, payload)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, b"")
        usage = self.run_product(product, raw, arguments=("--unknown",))
        self.assertEqual((usage.returncode, usage.stdout), (64, b""))
        # A directory is a real stdin read error, not a parser fixture.
        fd = os.open(self.folder, os.O_RDONLY | os.O_DIRECTORY)
        try:
            io_error = self.run_product(product, b"", stdin=fd)
        finally:
            os.close(fd)
        self.assertEqual((io_error.returncode, io_error.stdout), (4, b""))
        with open("/dev/full", "wb") as full:
            write_error = self.run_product(product, raw, stdout=full)
        self.assertEqual(write_error.returncode, 4)

    def test_each_native_stage_error_zero_and_oversized_return_stops_publication(self):
        core, plan, _ = fixture(); raw = packet(core, plan)
        for kind in ("refusal", "zero", "overflow", "space"):
            for index, role in enumerate(author.ROLES):
                parts = [self.images[name] for name in author.ROLES]
                parts[index] = self.images[kind]
                status, path = self.pack(tuple(parts), name=f"fault-{kind}-{role}")
                self.assertLess(status, 4294967292)
                result = self.run_product(path, raw)
                self.assertEqual((result.returncode, result.stdout),
                                 (3 if kind == "space" else 2, b""), (kind, role))
        wrong = [self.images["producer"], self.images["input"], self.images["shared"]]
        status, path = self.pack(wrong, name="wrong-order")
        self.assertLess(status, 4294967292)
        result = self.run_product(path, raw)
        self.assertEqual((result.returncode, result.stdout), (2, b""))

    def test_packer_full_role_boundaries_reservations_and_native_vm_equality(self):
        parts = tuple(self.images[role] for role in author.ROLES)
        raw = pack_input(parts)
        expected_size, expected = reference(verify_program(author.document()), raw, author.BUNDLE_LIMIT)
        status, product = self.pack(parts)
        self.assertEqual((status, product.read_bytes()), (expected_size, expected[:expected_size]))
        prefix, holes = author.template()
        self.assertEqual(len(product.read_bytes()), len(prefix) + sum(map(len, parts)))
        raw_product = product.read_bytes()
        self.assertEqual(struct.unpack_from("<II", raw_product, 64), (1, 5))
        self.assertEqual(struct.unpack_from("<II", raw_product, 120), (0x6474e551, 6))
        offset = len(prefix)
        for role, part in zip(author.ROLES, parts):
            target = holes[role] + 4 + struct.unpack_from("<i", raw_product, holes[role])[0]
            self.assertEqual(target, offset)
            self.assertEqual(raw_product[offset:offset + len(part)], part)
            offset += len(part)
        for offset, value in ((8, 5), (16, 0), (24, 1048577), (40, 1), (48, 1), (56, 1)):
            changed = bytearray(raw); struct.pack_into("<Q", changed, offset, value)
            self.assertGreaterEqual(self.pack(parts, raw=bytes(changed))[0], 4294967292)
        self.assertGreaterEqual(self.pack(parts, raw=raw + b"x")[0], 4294967292)
        self.assertEqual(self.pack(parts, capacity=1)[0], 0xfffffffe)
        maximum = (b"a" * author.IMAGE_LIMIT, b"b" * author.IMAGE_LIMIT, b"c" * author.IMAGE_LIMIT)
        status, path = self.pack(maximum, name="bounded-nonexecutable-packing-fixture")
        self.assertEqual(status, len(prefix) + 3 * author.IMAGE_LIMIT)
        path.chmod(0o400)  # This is a packing extent fixture and is never executed.
        self.assertGreaterEqual(self.pack((maximum[0] + b"x", maximum[1], maximum[2]))[0], 4294967292)

if __name__ == "__main__":
    unittest.main()
