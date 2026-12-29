"""Pure planning checks, including all published matching products. No native calls."""
from copy import deepcopy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from hepta import hia_context_planner as planner
from hepta.hia_agent_assembly import assemble_program, render_assembly

D = ROOT / "experiments" / "hia_portable_agent"


def read(name):
    return json.loads((D / name).read_bytes())


def source(plan, width):
    names = plan[::2]
    typ = f"u{width}"
    params = ",".join(f"{x}:{typ}" for x in names)
    lines = ["hia-asm.v2 hepta.hia.program.v8 plan_fixture", "exports(combine)",
             f"fn combine({params}) -> ({typ}) effects() entry(start)", "block start(*)"]
    acc = names[0]
    for i, op in enumerate(plan[1::2], 1):
        kind = "add" if op == "+" else "sub"
        lines.append(f"  out{i}:{typ} = int.{kind}.wrap({acc},{names[i]})")
        acc = f"out{i}"
    return "\n".join([*lines, f"  ret({acc})", "end", ""])


def named(result):
    return {entry["name"]: entry for entry in result["candidates"]}


class PlannerTests(unittest.TestCase):
    def setUp(self):
        self.req = read("context-records.json")
        self.img = read("context-images.json")

    def retained(self, req, observation=None):
        result = planner.plan_context(req, evidence=observation)
        self.assertEqual(result["status"], "retain")
        self.assertEqual(result["candidates"], [])
        self.assertEqual(result["fallback"], "original")
        self.assertFalse(result["execution_authorized"])
        self.assertFalse(result["replacement_enabled"])

    def test_124_direct_profiles_and_596_products(self):
        scalar = {(p, w, ("serial", "split")[s]): row[:3]
                  for p, w, m, s, *row in read("check-loop.json")["records"] if m == 0}
        packed = {(p, w, "packed"): values[:3]
                  for p, w, *values in read("packed-static.json")["checked"]["records"]}
        wide = {(p, w, "avx2" if bits == 256 else "avx512"): values[:3]
                for p, w, bits, _, *values in read("wide-static.json")["wide"]["products"]}
        expected = {**scalar, **packed, **wide}
        actual = {}
        for plan, width, _ in packed:
            self.req["terms"] = [dict(sign="+", offset=0, source=source(plan, width))]
            result = planner.plan_context(self.req)
            self.assertEqual(result["status"], "candidates", result)
            self.assertEqual((result["plan"], result["width"]), (plan, width))
            self.assertEqual(result["cost"]["suggestion"], "original")
            for i, entry in enumerate(result["candidates"]):
                ref = entry["reference"]
                key = (plan, width, entry["name"])
                actual[key] = [ref[k+"_sha256"] for k in ("object", "image", "text")]
                data = bytes([width, 0, i, (len(plan)+1)//2]) + plan[1::2].encode().ljust(5, b"\0")
                self.assertEqual(ref["packet"], (data+b"fold_loop").hex())
        self.assertEqual(len(actual), 596)
        self.assertEqual(actual, expected)

    def test_112_fusions_match_independent_records(self):
        groups = read("wide-static.json")["checks"]["groups"]
        self.assertEqual(len(groups), 112)
        for row in groups:
            w = row["width"]
            self.req["terms"] = [dict(sign=sign, offset=at, source=source(local, w))
                                 for sign, at, local, _ in row["inputs"]]
            result = planner.plan_context(self.req)
            self.assertEqual(result["status"], "candidates", result)
            self.assertEqual((result["plan"], result["width"]), (row["plan"], w))
            for strategy, msg in row["requests"].items():
                self.assertEqual(named(result)[strategy]["reference"]["packet"], msg)

    def test_two_image_references_and_tail_contract(self):
        report = read("sad-static.json")
        result = planner.plan_context(self.img)
        self.assertEqual(result["inputs"][0]["core"], report["pixel"])
        self.assertEqual(set(named(result)), {"sad_one", "sad_four"})
        for item, reference in zip(result["candidates"], report["products"], strict=True):
            self.assertEqual(item["reference"]["packet"], reference["packet"])
            for key in ("object", "image", "text"):
                self.assertEqual(item["reference"][key+"_sha256"], reference[key])
        for n in (0, 1, 63, 64, 65, 255, 257, 1 << 24):
            self.img["contract"].update(count=n, bytes_readable=[n, n])
            self.assertEqual(planner.plan_context(self.img)["status"], "candidates")
        self.img["contract"].update(count=(1 << 24)+1, bytes_readable=[1 << 25]*2)
        self.retained(self.img)

    def test_unsupported_and_incomplete_contracts(self):
        for key, value in (("final_only", False), ("immutable", False), ("reduction", "chain"),
                           ("count", 32767), ("count", True), ("bytes_readable", [1572863])):
            req = deepcopy(self.req)
            req["contract"][key] = value
            self.retained(req)
        for key, value in (("abi", "win64"), ("target", "aarch64-unknown-linux-gnu")):
            req = deepcopy(self.req)
            req["target"][key] = value
            self.retained(req)
        req = deepcopy(self.req)
        del req["contract"]["immutable"]
        self.retained(req)
        self.req["workload"]["mod64"] = [3]
        self.retained(self.req)
        self.img["contract"]["bytes_readable"][1] -= 1
        self.retained(self.img)

    def test_changed_cores_and_hidden_aliases(self):
        for change in (dict(offset=1), dict(plan="a-b"), dict(sign="!"), dict(source="invalid"),
                       dict(source=source("a-b", 32)),
                       dict(source=source("a-b", 64).replace("(a,b)", "(b,a)")),
                       dict(source=source("a-b", 64).replace("ret(out1)", "ret(a)")),
                       dict(source=source("a-b", 64).replace("effects()", "effects(read)"))):
            req = deepcopy(self.req)
            req["terms"][1].update(change)
            self.retained(req)
        self.img["terms"][0]["source"] = self.img["terms"][0]["source"].replace("lt(a,b)", "lt(b,a)")
        self.retained(self.img)

    def test_feature_filter_and_identity_separation(self):
        a = planner.plan_context(self.req)
        item = named(a)["avx2"]
        self.req["target"]["usable_features"] = ["avx2"]
        b = named(planner.plan_context(self.req))
        self.assertEqual(set(b), {"serial", "split", "avx2"})
        self.assertEqual(item["proof_key"], b["avx2"]["proof_key"])
        self.assertNotEqual(item["timing_key"], b["avx2"]["timing_key"])
        self.img["target"]["usable_features"].remove("avx512bw")
        self.retained(self.img)

    def test_v1_and_v2_and_mutation_isolation(self):
        a = planner.plan_context(self.req)
        for item in self.req["terms"]:
            item["source"] = render_assembly(assemble_program(item["source"]))
        b = planner.plan_context(self.req)
        self.assertNotEqual(a["source_sha256"], b["source_sha256"])
        self.assertEqual(a["semantic_key"], b["semantic_key"])
        self.assertEqual(a["candidates"], b["candidates"])
        a["candidates"][0]["reference"]["image_sha256"] = "changed"
        self.assertEqual(b, planner.plan_context(self.req))

    def test_advisory_cost_gate_and_stale_measurements(self):
        # Deliberately synthetic costs. They exercise the rule only.
        r = planner.plan_context(self.req)
        observation = dict(timing_key=named(r)["avx2"]["timing_key"], pairs_ns=[[1000, 500]]*16,
                           lookup_ns=50, setup_ns=1000)
        result = planner.plan_context(self.req, evidence=observation)
        self.assertEqual(result["cost"]["suggestion"], "avx2")
        self.assertFalse(result["execution_authorized"])
        self.assertFalse(result["cost"]["measurements_verified"])
        for extra in (dict(lookup_ns=400), dict(setup_ns=32768*450//2), dict(lookup_ns=900)):
            decision = planner.plan_context(self.req, evidence={**observation, **extra})
            self.assertEqual(decision["cost"]["suggestion"], "original")
        self.retained(self.req, dict(observation, pairs_ns=[[1, 2]]))
        for change in (dict(cpu="other"), dict(calls=120), dict(mod64=[8])):
            other = deepcopy(self.req)
            other["workload"].update(change)
            self.retained(other, observation)
        self.req["terms"][2]["sign"] = "-"
        self.retained(self.req, observation)

    def test_report_mutation_and_bad_json(self):
        with self.assertRaises(planner.ContextRejected):
            planner.read_request(b'{"cpu":1,"cpu":2}')
        with self.assertRaises(planner.ContextRejected):
            planner.read_request(b'{"cost":NaN}')
        with self.assertRaises(planner.ContextRejected):
            planner.read_request(b"0"*(1 << 18))
        with TemporaryDirectory() as temp:
            changed = Path(temp)
            (changed/"check-loop.json").write_bytes(b"{}")
            with patch.object(planner, "DIRECTORY", changed):
                planner._catalog.cache_clear()
                try:
                    self.retained(self.req)
                finally:
                    planner._catalog.cache_clear()


if __name__ == "__main__":
    unittest.main()
