"""Offline checks only. Use the clean producer checkout as the sole argument."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from prepare import digest, HEAD, inputs, SOURCES, TREE
from qualify import expected, LAUNCHERS, parse


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = json.loads((HERE / "result.json").read_bytes())
        cls.observed = (HERE / "observed.stdout").read_bytes()
        cls.workload, cls.objects = inputs(ROOT)
        cls.oracle = expected(cls.workload, cls.objects)

    def test_sources_and_binaries(self):
        self.assertEqual(digest((HERE / "result.json").read_bytes()),
                         "81e75f6a08d82ed3f4848f45dbe0e762a965dc932a2ba4d8b7924c4b0378426a")
        self.assertEqual((HEAD, TREE), (self.result["source_commit"], self.result["source_tree"]))
        sources = {p: digest((HERE / p).read_bytes()) for p in (*SOURCES, "prepare.py", "qualify.py")}
        self.assertEqual(self.result["sources"], sources)
        self.assertEqual(self.result["binary_sha256"], json.loads((HERE / "binaries.json").read_bytes()))
        objects = {f["name"]: digest(image.object_bytes)
                   for f, image in zip(self.workload, self.objects, strict=True)}
        self.assertEqual(self.result["objects"], objects)
        from tools.qualify_hia_macos_arm64_scalar import _fixture_include
        fixture = _fixture_include(self.workload, [i.text_bytes for i in self.objects])
        inputs = {name + ".o": pin for name, pin in objects.items()}
        inputs.update({p: sources[p] for p in SOURCES})
        inputs["fixture.inc"] = digest(fixture.encode())
        inputs["hia_linux_proc_maps.h"] = digest((ROOT / "tools/hia_linux_proc_maps.h").read_bytes())
        self.assertEqual(inputs, json.loads((HERE / "inputs.json").read_bytes()))

    def test_retained_output(self):
        self.assertEqual(self.observed, self.oracle)
        self.assertEqual(digest(self.observed), self.result["oracle_sha256"])
        self.assertEqual(len(self.observed.splitlines()), 890)
        self.assertEqual(self.result["calls"], 4 * self.result["cases_per_phase"])
        self.assertEqual(self.result["jni_invocations_of_scalar_cases"], 2 * 868)
        obs = self.result["observations"]
        for field in ("binding_stable", "cleanup_confirmed", "files_stable", "shell_v2"):
            self.assertIs(obs[field], True)
        self.assertEqual(obs["process_pattern"], [0, 1, 1, 2])
        self.assertEqual([r["launcher"] for r in obs["runs"]], list(LAUNCHERS))
        self.assertEqual([r["phases"] for r in obs["runs"]], [1, 2, 1])
        for run in obs["runs"]:
            self.assertEqual((run["exit_status"], run["stderr_bytes"]), (0, 0))
            self.assertEqual(run["stderr_sha256"], digest(b""))
        self.assertFalse(self.result["app_installed"] or self.result["app_lifecycle_tested"])

    def test_strict_complete_phases(self):
        # Synthetic identifiers exercise the parser. Real process IDs remain private.
        art = self.observed + b"JNI 42\n"
        native = self.observed + b"CLOSED 43\n"
        for name in ("dalvikvm64", "app_process64"):
            self.assertEqual(parse(art, name, self.oracle), [42])
        self.assertEqual(parse(native * 2, "reopen", self.oracle), [43, 43])
        damaged = bytearray(art)
        damaged[8] ^= 1
        for launcher, raw in (("app_process64", bytes(damaged)), ("app_process64", art + b"extra\n"),
                              ("dalvikvm64", art.replace(b"CASE 0 ", b"CASE 1 ", 1)),
                              ("dalvikvm64", art.replace(b"JNI 42", b"JNI 0")), ("reopen", native),
                              ("reopen", native + native.replace(b"CLOSED 43", b"CLOSED 44")),
                              ("reopen", art * 2), ("other", art)):
            with self.subTest(launcher=launcher, size=len(raw)), self.assertRaises(ValueError):
                parse(raw, launcher, self.oracle)


if __name__ == "__main__":
    ROOT = Path(sys.argv.pop(1)).resolve()
    unittest.main()
