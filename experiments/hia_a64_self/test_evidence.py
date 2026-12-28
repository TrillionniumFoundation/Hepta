"""Controls for altered chain edges, returned bytes, targets and scope."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit
import repeat


class Records(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = audit.retained()

    def deny(self, path, value):
        obj = deepcopy(self.data)
        node = obj
        for part in path[:-1]:
            node = node[part]
        self.assertNotEqual(node[path[-1]], value)
        node[path[-1]] = value
        with self.assertRaises(ValueError, msg=str(path)):
            audit.verify(obj)

    def test_fixed_point(self):
        self.deny(["images", "seed", "text_sha256"], self.data["images"]["compiler1"]["text_sha256"])
        self.deny(["images", "writer2", "object_sha256"], "0"*64)
        self.deny(["images", "reader3", "executable_sha256"], "1"*64)
        self.deny(["generations", 2, "compiler"], "seed")
        self.deny(["generations", 4, "edited"], False)
        self.deny(["generations", 7, "subjects", "partition"], "selfhost")
        self.deny(["images", "compiler1", "commands", 0, -3], "compiler.c")
        self.deny(["checks", "relink"], False)

    def test_mutation_and_recovery(self):
        self.deny(["images", "edit2", "object_sha256"], self.data["images"]["edit1"]["object_sha256"])
        self.deny(["images", "roundtrip", "text_sha256"], self.data["images"]["restored"]["text_sha256"])
        self.deny(["images", "restored", "object_sha256"], self.data["images"]["compiler3"]["object_sha256"])
        self.deny(["android", "runs", 12, "rows", 0, "input_sha256"], "0"*64)

    def test_device(self):
        self.deny(["android", "cleanup_confirmed"], False)
        self.deny(["android", "pin_rechecked"], False)
        self.deny(["android", "abi"], "x86_64")
        for path, value in (([0, "loaded_before"], "0"*64), ([17, "loaded_after"], "0"*64),
                            ([13, "stdout_bytes"], 0), ([31, "status"], 85),
                            ([7, "rows", -1, "rc"], 0xffffffff), ([5, "rows", 0, "rc"], 1),
                            ([31, "rows", 0, "trap_status"], 1), ([3, "rows", 0, "elapsed_ns"], 0),
                            ([32, "rows", 0, "output_sha256"], "0"*64)):
            self.deny(["android", "runs", *path], value)

    def test_cross_target_and_scalar(self):
        self.deny(["checks", "x86_compiler_object", "machine"], "EM_AARCH64")
        self.deny(["android", "runs", 33, "rows", 0, "output_sha256"], "0"*64)
        self.deny(["android", "runs", 35, "rows", 1, "input_sha256"], "0"*64)
        self.deny(["android", "scalar", "observer", "cases"], 867)
        self.deny(["android", "scalar", "observer", "whole_abi_formally_proved"], True)
        self.deny(["android", "scalar", "observer", "loaded_mapping_permissions_observed"], False)

    def test_repeated_execution(self):
        changes = json.loads((audit.HERE/"second.json").read_bytes())
        second = repeat.recover(self.data, changes)
        audit.verify(second)
        self.assertEqual(audit.pin(repeat.canonical(second)), audit.FULL_SECOND)
        with self.assertRaises(ValueError):
            repeat.recover(self.data, repeat.delta(self.data))
        changes["times"][0][0] += 1
        altered = repeat.recover(self.data, changes)
        self.assertNotEqual(audit.pin(repeat.canonical(altered)), audit.FULL_SECOND)


if __name__ == "__main__":
    unittest.main()
