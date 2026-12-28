"""Evidence controls independent of the whole-receipt SHA-256 check."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit
import repeat


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = (audit.HERE/"results.json").read_bytes()
        if audit.pin(raw) != audit.PIN:
            raise ValueError("unexpected retained result")
        cls.doc = json.loads(raw)

    def deny(self, path, replacement):
        changed = deepcopy(self.doc)
        obj = changed
        for part in path[:-1]:
            obj = obj[part]
        self.assertNotEqual(obj[path[-1]], replacement)
        obj[path[-1]] = replacement
        with self.assertRaises(ValueError, msg=str(path)):
            audit.verify(changed)

    def test_valid(self):
        self.assertEqual(len(audit.verify(self.doc)), 96)

    def test_scope(self):
        self.deny(["verification", "target"], "Android arm64-v8a")
        self.deny(["verification", "compiler_object", "machine"], "EM_AARCH64")
        self.deny(["verification", "compiler_object", "nonexecuting_stack_note"], False)
        self.deny(["verification", "executables", "exec", "dynamic_loader"], True)
        self.deny(["android", "pin_rechecked"], False)
        self.deny(["android", "cleanup_confirmed"], False)
        self.deny(["replay_verified"], False)

    def test_producer(self):
        self.deny(["build", "programs", "json", "exports"], ["f0"])
        self.deny(["build", "programs", "compiler", "calls"], 1947)
        self.deny(["build", "programs", "assembly", "target"], "aarch64-unknown-linux-gnu")
        self.deny(["build", "programs", "dispatch", "imports"], ["abort", "read"])
        self.deny(["build", "commands", 1, -3], "replacement.c")
        self.deny(["build", "files", "compiler.elf"], "0"*64)
        self.deny(["tools", "linker"], "0"*64)
        self.deny(["sources", "observer.c"], "0"*64)

    def test_readback_and_boundaries(self):
        runs = ["android", "runs"]
        self.deny([*runs, 0, "loaded_after_sha256"], "0"*64)
        self.deny([*runs, 12, "loaded_before_sha256"], "0"*64)
        self.deny([*runs, 2, "stdout_bytes"], 1)
        self.deny([*runs, 3, "rows", -2, "cap"], 1048576)
        self.deny([*runs, 3, "rows", 0, "return_u64"], 0xfffffffe)
        self.deny([*runs, 3, "rows", 0, "output_bytes"], 1)
        self.deny([*runs, 0, "rows", 0, "elapsed_ns"], 0)
        self.deny([*runs, 7, "rows", 0, "route"], 2)
        self.deny([*runs, 10, "rows", 3, "input_sha256"], "0"*64)

    def test_successors(self):
        self.deny(["verification", "compared"], [])
        self.deny(["verification", "partition", "successes"], 69)
        self.deny(["verification", "selfhost_chain", 0], "0"*64)
        self.deny(["verification", "edited_chain", 2], audit.MUTATION[0])
        self.deny(["verification", "rebuild", 2, "exec"], audit.PINS["elf"])
        self.deny(["verification", "rebuild", 0, "core_json_frontend.record"], "0"*64)
        self.deny(["verification", "cli", -1, 4], 0)
        self.deny(["verification", "cli", -1, 5], audit.pin(b""))

    def test_separate_replay(self):
        small = json.loads((audit.HERE/"second.json").read_bytes())
        second = repeat.reproduce(self.doc, small)
        self.assertEqual(repeat.delta(self.doc, repeat.canonical(second)), small)
        with self.assertRaises(ValueError):
            repeat.delta(self.doc, repeat.canonical(self.doc))
        small["batches"][1]["elapsed_ns"][0] += 1
        with self.assertRaises(ValueError):
            repeat.reproduce(self.doc, small)
        second["android"]["runs"][0]["rows"][0]["output_sha256"] = "0"*64
        with self.assertRaises(ValueError):
            repeat.delta(self.doc, repeat.canonical(second))


if __name__ == "__main__":
    unittest.main()
