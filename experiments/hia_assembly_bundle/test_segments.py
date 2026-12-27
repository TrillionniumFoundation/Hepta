"""Exercise cross-segment body checks, resource provenance and exact replay."""
from copy import deepcopy
from pathlib import Path
import json
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import segments as s

PARTS = [(HERE / "examples" / (name + ".hiaunit")).read_bytes() for name in ("answer", "twice")]
PIN = "463b1d7c0fd2e1dfba3ab036e59292f48006b5187c891fb90540286d0a0a72a9"


class Tests(unittest.TestCase):
    def test_v2_v1_and_whole(self):
        raw, report = s.review(PARTS)
        self.assertEqual(report, s.check(raw, PIN))
        self.assertEqual(report["ordinary_verifier"], "PASS")
        doc = json.loads(raw)
        stable = [x["source"].encode() for x in doc["segments"]]
        self.assertTrue(all(p.startswith(b"hia-asm.v1 ") for p in stable))
        self.assertEqual(s.review(stable)[0], raw)
        joined = PARTS[0] + PARTS[1].split(b"\n", 2)[2]
        self.assertEqual(s.review([joined])[1]["core_sha256"], PIN)
        self.assertEqual(s.asm.assemble_program(joined).sha256, PIN)
        self.assertEqual(doc["interfaces"]["twice"]["owner"], 1)
        self.assertEqual(doc["segments"][0]["imports"], {"twice": 1})

    def test_wrong_pin_and_noncanonical(self):
        raw, _ = s.review(PARTS)
        for value, expected in [(raw, "f" * 64), (raw, ""), (raw.rstrip(), PIN),
                                (raw + b"\n", PIN), (raw.replace(b'"header":', b'"header":0,"header":'), PIN)]:
            with self.assertRaises(ValueError):
                s.check(value, expected)

    def test_manifest_is_never_trusted(self):
        raw, _ = s.review(PARTS)
        obj = json.loads(raw)
        for path, v in [
            (("segments", 0, "imports", "twice"), 2),
            (("interfaces", "twice", "signature", "effects"), ["read"]),
            (("interfaces", "twice", "owner"), 0),
            (("segments", 1, "source_sha256"), "0" * 64),
            (("segments", 1, "nodes"), 1),
            (("segments", 1, "source"), obj["segments"][1]["source"].replace("int.add.wrap", "int.sub.wrap")),
            (("ordinary_verifier",), "E_HIA_LIMIT"),
        ]:
            data = deepcopy(obj)
            row = data
            for key in path[:-1]:
                row = row[key]
            row[path[-1]] = v
            with self.subTest(path=path), self.assertRaises(s.Refused):
                s.check(s.wire(data), PIN)

    def test_inventory_and_public_exports(self):
        for parts, code in [
            ([], "E_UNIT_COUNT"), (PARTS * 9, "E_UNIT_COUNT"),
            ([bytearray(PARTS[0])], "E_SOURCE_TYPE"),
            (PARTS + PARTS, "E_DEFINITION"),
            ([p.replace(b"exports(answer)", b"exports(missing)") for p in PARTS], "E_EXPORT_MISSING"),
            ([PARTS[0], PARTS[1].replace(b"joined", b"changed")], "E_INTERFACE"),
            ([PARTS[0]], "E_HIA_CALL"),
        ]:
            with self.subTest(code=code), self.assertRaisesRegex(s.Refused, code):
                s.review(parts)

    def test_original_body_checks(self):
        for before, after, code in [(b"u32", b"u64", "E_HIA_CALL"),
                                    (b"effects()", b"effects(read)", "E_HIA_EFFECT"),
                                    (b"ret(y)", b"ret(missing)", "E_HIA_SSA")]:
            with self.assertRaisesRegex(s.Refused, code):
                s.review([PARTS[0], PARTS[1].replace(before, after)])

    def test_mutual_recursion_uses_declared_interfaces(self):
        child = PARTS[1].replace(b"int.add.wrap(x,x)", b"call answer(x)")
        _, report = s.review([PARTS[0], child])
        self.assertEqual(report["ordinary_verifier"], "PASS")
        self.assertEqual(report["cross_segment_calls"], 2)
        self.assertFalse(report["executed"])

    def test_checked_edit_with_utf8_crlf_and_multiple_units(self):
        bad = PARTS[0].replace(b"call twice", b"call absent")
        bad = bad.replace(b"fn answer", "# 说明\nfn answer".encode()).replace(b"\n", b"\r\n")
        parts = [bad, PARTS[1]]
        result = s.choices(parts, ["missing", "twice"])
        self.assertIsNone(result["selected"])
        self.assertFalse(result["applied"])
        span = result["failure"]["details"]["span"]
        self.assertEqual(span["line"], 6)
        self.assertEqual(bad[span["byte_start"]:span["byte_end"]], b"absent")
        no, yes = result["candidates"]
        self.assertFalse(no["accepted"])
        self.assertEqual(yes["review"]["core_sha256"], PIN)
        self.assertEqual(parts[0], bad)
        self.assertEqual(yes["revised_unit_sha256"], s.digest(bad.replace(b"absent", b"twice")))
        self.assertEqual(yes["review"], s.review(PARTS)[1])

    def test_candidate_cannot_hide_bad_provider(self):
        parts = [PARTS[0].replace(b"call twice", b"call absent"),
                 PARTS[1].replace(b"int.add.wrap", b"unknown")]
        answer = s.choices(parts, ["twice"])
        self.assertFalse(answer["candidates"][0]["accepted"])
        for c in ([], ["twice", "twice"], ["fn x"], ["bad\n"], ["a" * 129], ["f" + str(i) for i in range(9)]):
            with self.assertRaisesRegex(s.Refused, "E_CANDIDATES"):
                s.choices(parts, c)

    def test_v1_reference_and_multiple_failures(self):
        raw = json.loads(s.review(PARTS)[0])
        stable = [x["source"].encode() for x in raw["segments"]]
        stable[0] = stable[0].replace(b'"twice"', b'"unknown"')
        data = s.choices(stable, ["twice"])
        self.assertEqual(data["original_spelling"], "unknown")
        self.assertEqual(data["candidates"][0]["review"]["core_sha256"], PIN)
        with self.assertRaisesRegex(s.Refused, "E_NO_FAILED_CALL"):
            s.choices(PARTS, ["twice"])

    def test_returned_loans(self):
        name = "examples/hia_program/returned_loans_cross_target_v8.hepta"
        doc = json.loads((HERE.parents[1] / name).read_bytes())
        fns = doc["functions"]
        parts = [s.asm._render_assembly_document(dict(doc, functions=group)).encode()
                 for group in (fns[:1], fns[1:])]
        raw, result = s.review(parts)
        self.assertEqual(result["ordinary_verifier"], "PASS")
        contract = json.loads(raw)["interfaces"][fns[0]["name"]]["signature"]
        self.assertEqual(contract["return_loans"], ["input"])
        with self.assertRaises(s.Refused):
            s.review([parts[0].replace(b'["input"]', b'["wrong"]'), parts[1]])

    def test_cli(self):
        pre = [sys.executable, "-I", "-S", "-B", str(HERE / "segments.py"), "review"]
        files = [str(HERE / "examples" / (name + ".hiaunit")) for name in ("answer", "twice")]
        result = subprocess.run(pre + files, capture_output=True, check=True)
        self.assertEqual(json.loads(result.stdout)["core_sha256"], PIN)
        result = subprocess.run(pre + files[:1], capture_output=True)
        self.assertEqual((result.returncode, result.stdout), (2, b""))
        self.assertEqual(json.loads(result.stderr)["code"], "E_HIA_CALL")


if __name__ == "__main__":
    unittest.main()
