import unittest
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import execute_program, verify_program
from tools.hia_agent_polynomial import propose, compare
from tools.hia_portable_matrix import PRODUCERS

SAMPLE = """hia-asm.v1 hepta.hia.program.v8 pair
exports(pair_value)
fn pair_value(a:u8,b:u8) -> (u8) effects() entry(start)
block start(a:u8,b:u8)
  p:u8 = call(a,b) {"function":"bias"}
  q:u8 = call(b,a) {"function":"bias"}
  r:u8 = call(a,b) {"function":"bias"}
  same:u8 = int.sub.wrap(p,r)
  z:u8 = int.add.wrap(q,p)
  answer:u8 = int.add.wrap(same,z)
  ret(answer)
end
fn bias(x:u8,y:u8) -> (u8) effects() entry(start)
block start(x:u8,y:u8)
  k:u8 = const() {"value":7}
  c:u8 = int.mul.wrap(x,y)
  d:u8 = int.add.wrap(c,k)
  ret(d)
end
"""


class InterproceduralTests(unittest.TestCase):
    def test_multi_call_and_modular_equivalence(self):
        for width in ("u8", "u32", "u64"):
            src = assemble_program(SAMPLE.replace("u8", width))
            out = propose(src)
            receipt = compare(src, out)
            self.assertEqual(receipt["coefficients"], [[[], 14], [[0, 1], 2]])
            self.assertEqual(receipt["expanded_units"], [19, 5])
            self.assertFalse(receipt["machine_refinement_proved"])
            self.assertFalse(receipt["adoption_authorized"])
            for producer in PRODUCERS.values():
                self.assertTrue(producer(out).object_bytes)
            for args in [[0, 0], [1, 254], [255, 255], [17, 6]]:
                results = [execute_program(p,"pair_value",args)["values"] for p in (src, out)]
                self.assertEqual(results[0], results[1])
                self.assertEqual(results[1], [(2*(args[0]*args[1]+7)) % receipt["modulus"]])

    def test_arbitrary_external_candidate_and_wrong_sign(self):
        src = assemble_program(SAMPLE)
        algebra = SAMPLE.split("  p:")[0] + """  c:u8 = int.mul.wrap(a,b)
  sum:u8 = int.add.wrap(c,c)
  k:u8 = const() {"value":242}
  result:u8 = int.sub.wrap(sum,k)
  ret(result)
end
"""
        self.assertEqual(compare(src, assemble_program(algebra))["modulus"], 256)
        for bad in (algebra.replace("242","241"), algebra.replace("mul.wrap(a,b)", "mul.wrap(a,a)"),
                    algebra.replace("u8","u32"), algebra.replace("pair_value","other_name")):
            with self.assertRaises(ValueError):
                compare(src, assemble_program(bad))

    def test_actual_arguments_are_distinct_even_for_the_same_helper(self):
        src = assemble_program(SAMPLE.replace("int.mul.wrap", "int.sub.wrap"))
        out = propose(src)
        self.assertEqual(compare(src, out)["coefficients"], [[[], 14]])
        with self.assertRaises(ValueError):
            compare(src, assemble_program(SAMPLE.replace("int.mul.wrap", "int.sub.wrap")
                                           .replace("call(b,a)", "call(a,b)")))

    def test_domain_and_degree_guard(self):
        src = assemble_program(SAMPLE.replace("int.mul.wrap", "bit.and"))
        with self.assertRaises(ValueError):
            propose(src)
        d = assemble_program(SAMPLE).as_dict()
        block = d["functions"][1]["blocks"][0]
        for i in range(7):
            prev = block["term"]["values"][0]
            block["ops"].append({"op":"int.mul.wrap", "args":[prev, prev], "attrs":{},
                                 "out":[{"name":f"v{i}", "type":"u8"}]})
            block["term"]["values"] = [f"v{i}"]
        p = verify_program(d)
        with self.assertRaisesRegex(ValueError, "degree limit"):
            compare(p,p)

    def test_internal_temporary_collision_and_narrowing(self):
        src = assemble_program(SAMPLE.replace("a:u8","w0:u8").replace("call(a,b)","call(w0,b)")
                               .replace("call(b,a)","call(b,w0)").replace('"value":7','"value":255'))
        self.assertEqual(compare(src,propose(src))["coefficients"][0], [[], 254])
