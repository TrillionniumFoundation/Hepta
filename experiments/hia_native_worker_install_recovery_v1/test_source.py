"""Source and packet controls; native member construction has its own gate."""
import ast
import importlib.util
from pathlib import Path
import struct
import sys
import subprocess
import tempfile
import unittest

from experiments.hia_native_worker_install_recovery_v1 import qualify_owner as owner
from experiments.hia_native_worker_release_recovery_v1 import source_admission as admission


class OwnerSourceControls(unittest.TestCase):
    def test_actual_author_and_manifest_preliminary_reads_refuse_fifo(self):
        script = r'''
import os,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from experiments.hia_native_worker_install_recovery_v1 import qualify_owner as q
q.HERE=Path(sys.argv[2]);q.AUTHOR_FILES=("qualify_owner.py",)
os.mkfifo(q.HERE/"qualify_owner.py");os.mkfifo(q.HERE/"SOURCE_PINS.json")
for call in (q.capture_author,q.load_inputs):
    try:call()
    except q.admission.SourceRefused:pass
    else:raise AssertionError("nonregular preliminary source accepted")
print("REFUSED")
'''
        with tempfile.TemporaryDirectory(prefix="hia-owner-preliminary-") as directory:
            result = subprocess.run([sys.executable, "-I", "-B", "-c", script,
                                     str(Path(owner.__file__).resolve().parents[2]), directory],
                                    capture_output=True, text=True, timeout=2)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout, "REFUSED\n")
        self.assertEqual(result.stderr, "")

    def test_all_original_sources_and_shared_helpers_are_exact(self):
        manifest, raw, captured, dependencies = owner.load_inputs()
        self.assertEqual(len(captured), 25)
        self.assertEqual(len(dependencies), 4)
        self.assertFalse(manifest["whole_worker_release_qualified"])
        self.assertFalse(manifest["subject_publication_authorized"])
        self.assertEqual(manifest["core"]["commit"], admission.CORE_COMMIT)
        self.assertEqual(manifest["historical"]["commit"], admission.HISTORICAL_COMMIT)
        self.assertIn("examples/hia_bootstrap/worker_install_owner.hepta", captured)
        self.assertIn("examples/hia_bootstrap/worker_install_dag.hepta", captured)
        self.assertIn("tools/qualify_hia_worker_install_sources.py", captured)

    def test_named_packets_preserve_source_order_and_bytes(self):
        _, _, captured, _ = owner.load_inputs()
        helpers = owner.packet_helpers(captured)
        sources = {"primary.hepta": b"first", "companion.hepta": b"\0second"}
        wire = helpers["_named_source_request"](sources, tag=b"HIAMUL01")
        expected = b"HIAMUL01" + struct.pack("<Q", 2)
        for name, data in sources.items():
            expected += struct.pack("<2Q", len(name), len(data)) + name.encode() + data
        self.assertEqual(wire, expected)

    def test_retained_member_objects_preserve_exact_source_order(self):
        _, _, captured, _ = owner.load_inputs()
        read = owner.packet_helpers(captured)["_member_with_objects"]
        sources = {"primary.hepta": b"a", "companion.hepta": b"b", "sha256_stream.hepta": b"c"}
        elf, images = b"\x7fELFcontent", [b"A", b"BB", b"CCC"]
        frame = elf + b"".join(images) + struct.pack("<5Q8s", len(elf), 1, 2, 3, 3, b"HIAOBJS1")
        self.assertEqual(read(frame, sources), (elf, dict(zip(sources, images, strict=True))))
        for bad in (frame[:-1], frame + b"\0", frame[:-8] + b"BADOBJS1",
                    frame[:len(elf)] + b"".join(images) +
                    struct.pack("<5Q8s", len(elf), 1, 2, 3, 2, b"HIAOBJS1")):
            with self.subTest(size=len(bad)), self.assertRaises(ValueError):
                read(bad, sources)

    def test_exact_helpers_do_not_execute_unrelated_module_builds(self):
        namespace = {}
        source = "raise AssertionError('unrelated builder ran')\ndef packet(x):\n    return x\n"
        owner.exact_functions(source, ("packet",), namespace)
        self.assertEqual(namespace["packet"](b"unchanged"), b"unchanged")
        with self.assertRaises(admission.SourceRefused):
            owner.exact_functions(source, ("missing",), {})

    def test_packet_import_scope_restores_prior_modules_after_error(self):
        _, _, captured, _ = owner.load_inputs()
        helpers = owner.packet_helpers(captured)
        names = ("tools.build_hia_source_build", "tools.build_hia_native_store_release")
        previous = {name: sys.modules.get(name) for name in names}
        with self.assertRaisesRegex(RuntimeError, "original failure"):
            with owner.packet_imports(helpers):
                from tools.build_hia_source_build import _named_source_request
                from tools.build_hia_native_store_release import _member_with_objects
                self.assertIs(_named_source_request, helpers["_named_source_request"])
                self.assertIs(_member_with_objects, helpers["_member_with_objects"])
                self.assertIs(sys.modules[names[0]]._named_source_request,
                              helpers["_named_source_request"])
                self.assertIs(sys.modules[names[1]]._member_with_objects,
                              helpers["_member_with_objects"])
                raise RuntimeError("original failure")
        self.assertEqual({name: sys.modules.get(name) for name in names}, previous)

    def test_original_member_qualifier_retains_all_three_roles(self):
        _, _, captured, _ = owner.load_inputs()
        tree = ast.parse(captured["tools/qualify_hia_worker_install_sources.py"])
        function = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "qualify")
        specifications = next(n.value for n in ast.walk(function) if isinstance(n, ast.Assign)
                              and any(isinstance(t, ast.Name) and t.id == "specifications" for t in n.targets))
        self.assertEqual(ast.literal_eval(specifications), (
            ("hia-worker-install-owner", "worker_install_owner", "worker_install_dag", True),
            ("hia-worker-config-bind", "worker_config_bind", "worker_config_json", True),
            ("hia-controller-install", "controller_install", "controller_probe", True),
        ))
        # The original fixture's own native calls retain their original limit.
        calls = [n for n in ast.walk(function) if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Attribute) and n.func.attr == "run"]
        self.assertEqual(len(calls), 1)
        timeout = next(k.value for k in calls[0].keywords if k.arg == "timeout")
        self.assertEqual(ast.literal_eval(timeout), 180)


if __name__ == "__main__":
    unittest.main()
