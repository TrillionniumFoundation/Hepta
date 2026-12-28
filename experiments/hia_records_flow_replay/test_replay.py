"""Check source and transcript bindings independently of the retained file digests."""
from copy import deepcopy
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent
V = runpy.run_path(str(HERE/"verify.py"))


class Replay(unittest.TestCase):
    def test_retained(self):
        V["main"]()

    def test_replaced_executable_and_options(self):
        old = V["load"](V["ORIGINAL"]/"build.json", V["ORIGINAL_BUILD"])
        new = V["load"](HERE/"build.json", V["BUILD"])
        V["check_build"](old, new)
        changed = {name for name in old["images"] if old["images"][name] != new["images"][name]}
        self.assertEqual(changed, {"rust", "plan_rust"})
        self.assertEqual(new["versions"]["cpp"], old["versions"]["cpp"])
        for key in ("reader_opt", "lanes_short", "plan_fused", "writer_opt"):
            bad = deepcopy(new)
            bad["images"][key]["sha256"] = "0" * 64
            with self.subTest(key=key), self.assertRaises(ValueError):
                V["check_build"](old, bad)
        bad = deepcopy(new)
        bad["flags"]["cpp"].remove("-flto")
        with self.assertRaises(ValueError):
            V["check_build"](old, bad)

    def test_request_reply_identity_and_freshness(self):
        old = V["load"](V["ORIGINAL"]/"flow.json", V["ORIGINAL_FLOW"])
        new = V["load"](HERE/"flow.json", V["FLOW"])
        V["check_flow"](old, new)
        for pos in (3, 4):
            bad = deepcopy(new)
            bad["inventory"][0]["requests"][-1][pos] = "0" * 64
            with self.subTest(pos=pos), self.assertRaises(ValueError):
                V["check_flow"](old, bad)
        for index in (0, 1):
            bad = deepcopy(new)
            bad["blocks"][index] = old["blocks"][index]
            with self.subTest(index=index), self.assertRaises(ValueError):
                V["check_flow"](old, bad)

    def test_truncated_or_concatenated_data(self):
        flow = V["load"](HERE/"flow.json", V["FLOW"])
        text = (HERE/"flow-0.csv.xz.b64").read_bytes()
        pin = flow["blocks"][0]["sha256"]
        with TemporaryDirectory() as d:
            dst = Path(d)/"bad"
            for altered in (text[:-80], text + text):
                dst.write_bytes(altered)
                with self.assertRaises(ValueError):
                    V["unpack"](dst, pin)


if __name__ == "__main__":
    unittest.main()
