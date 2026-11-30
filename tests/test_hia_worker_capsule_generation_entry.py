"""Exercise the author command used to refresh every installed capsule route."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CAPSULES = (
    "worker_readonly_capsule.hepta",
    "worker_native_capsule.hepta",
    "worker_evaluate_replay_capsule.hepta",
    "worker_evaluate_intake_capsule.hepta",
)


class WorkerCapsuleGenerationEntryTests(unittest.TestCase):
    def test_generation_command_replaces_all_registered_capsules(self):
        author = ROOT / "tools/generate_hia_readonly_worker_capsule.py"
        held = {author: author.read_bytes()}
        held.update((ROOT / "examples/hia_bootstrap" / name,
                     (ROOT / "examples/hia_bootstrap" / name).read_bytes())
                    for name in CAPSULES)
        with tempfile.TemporaryDirectory(prefix="hia-capsule-generation-") as directory:
            base = Path(directory)
            target = base / "examples/hia_bootstrap"
            target.mkdir(parents=True)
            for name in CAPSULES:
                (target / name).write_bytes(b"stale capsule")
            sentinel = target / "unrelated.input"
            sentinel.write_bytes(b"preserve independent input")
            environment = {key: value for key, value in os.environ.items()
                           if not key.startswith(("HEPTA_", "HIA_", "PYTHON", "LD_"))}
            environment.update(PATH="", TMPDIR=str(base))
            script = ("import runpy,sys;sys.path.insert(0,sys.argv[1]);"
                      "runpy.run_module('tools.generate_hia_readonly_worker_capsule',"
                      "run_name='__main__')")
            child = subprocess.run([sys.executable, "-I", "-B", "-c", script, str(ROOT)],
                                   cwd=base, env=environment, capture_output=True, timeout=30)
            self.assertEqual((child.returncode, child.stdout, child.stderr), (0, b"", b""))
            self.assertEqual({path.name for path in target.iterdir()},
                             {*CAPSULES, sentinel.name})
            self.assertEqual(sentinel.read_bytes(), b"preserve independent input")
            for name in CAPSULES:
                with self.subTest(capsule=name):
                    self.assertEqual((target / name).read_bytes(),
                                     held[ROOT / "examples/hia_bootstrap" / name])
        for path, raw in held.items():
            self.assertEqual(path.read_bytes(), raw)
