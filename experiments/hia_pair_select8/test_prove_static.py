"""Focused controls for the final-image checker. No generated image is executed."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import prove_static as p
import static_images as images
from static_x64 import decode


class ProofTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        corpus = images.corpus(images.sources())
        cls.forward = next(corpus)
        cls.reverse = next(corpus)
        cls.decoded = decode(cls.forward.raw)

    def test_positive_and_negative_displacements(self):
        for case, sign in ((self.forward, 1), (self.reverse, -1)):
            image = decode(case.raw)
            self.assertEqual(image.constants(), (case.x, case.y, case.expected))
            call = image.entry[3]
            self.assertEqual(call.args[0], image.leaf[0].pc)
            self.assertGreater(sign * (call.args[0] - call.next_pc), 0)
            self.assertEqual(image.start[2].args[0], image.entry[0].pc)
            self.assertEqual(image.start[2].next_pc, image.start[3].pc)
            self.assertEqual(call.next_pc, image.entry[4].pc)

    def test_call_target_permissions_and_extra_bytes(self):
        image = self.decoded
        targets = [op.pc - 0x400000 + 1 for op in (image.start[2], image.entry[3])]
        for at in (0, 18, 24, 68, 124, 180, *targets, 255, 4095):
            changed = bytearray(self.forward.raw)
            changed[at] ^= 1
            with self.subTest(at=at), self.assertRaises(ValueError):
                decode(bytes(changed))

    def test_lift_only_immediate_fields(self):
        for i in (1, 2, 5):
            at = self.decoded.entry[i].pc - 0x400000
            for j in range(1, 5):
                changed = bytearray(self.forward.raw)
                changed[at + j] ^= 0x80
                new = decode(bytes(changed))
                self.assertNotEqual(new.constants(), self.decoded.constants())
                self.assertEqual(new.lift(), self.decoded.lift())
        changed = bytearray(self.forward.raw)
        changed[self.decoded.entry[1].pc - 0x400000] = 0xbe
        self.assertNotEqual(decode(bytes(changed)).lift(), self.decoded.lift())

    def test_mutations_have_distinguishing_inputs(self):
        controls = p.controls(self.forward)
        self.assertEqual(len(controls), 9)
        self.assertEqual({row["property"] for row in controls.values()},
                         {"calls_and_returns", "abi", "stack_and_memory", "leaf_result",
                          "caller_result", "linux_exit"})

    def test_incomplete_or_relabelled_corpus(self):
        data = images.sources()
        labels = images.json.loads(data["cold-static.json"])
        rows = labels["valid"]["0000"]["executables"]
        rows[0], rows[1] = rows[1], rows[0]
        data["cold-static.json"] = images.json.dumps(labels).encode()
        with self.assertRaisesRegex(ValueError, "inventory"):
            next(images.corpus(data))
        with self.assertRaisesRegex(ValueError, "missing programs"):
            p.prove([self.forward, self.reverse])
        with self.assertRaisesRegex(ValueError, "immediate inventory"):
            p.cover("missing", [(self.forward, self.decoded)] * 8)

    def test_false_native_exit_rejected(self):
        rows = []
        for i, case in enumerate(images.corpus(images.sources())):
            if i % 2 == 0:
                rows.append((case, decode(case.raw)))
            if len(rows) == 8:
                break
        rows[0] = (replace(rows[0][0], status=64), rows[0][1])
        with self.assertRaisesRegex(ValueError, "wrong exit specialization"):
            p.cover("bad-status", rows)


if __name__ == "__main__":
    unittest.main()
