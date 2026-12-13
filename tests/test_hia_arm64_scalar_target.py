"""Independent ordinary-Core VM controls for the new finite target owner.

These controls run no native image and grant no cold/native qualification.
"""
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

from hepta.hia_arm64_scalar import MacOSArm64ScalarRejected, _checked_scalar
from hepta.hia_arm64_scalar_target_native import SOURCE, TARGET_ERRORS, scratch_sizes
from hepta.hia_program import HIAProgramRejected, verify_program
from tests.test_hia_arm64_scalar import scalar_document


def interpreted(raw, sizes=scratch_sizes, *, max_steps=3000000):
    from tools.hia_selfhost_bulk import Body
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import execute_program
    parser, arena = sizes(len(raw))
    body, constants, owners, views = Body(0), {}, [], []

    def constant(typ, value):
        key = typ, value
        if key not in constants:
            constants[key] = body.const(typ, value)
        return constants[key]

    # Reusing identical constants only shortens fixture initialization. The
    # 65-operation input and the original VM/assembly budgets remain intact.
    for size, initial in ((len(raw), raw), (parser, b""), (arena, b"")):
        owner = body.value("buffer", "buffer.new", [constant("usize", size)])
        view = body.value("mutbuf", "borrow.mut", [owner])
        for index, value in enumerate(initial):
            if value:
                body.effect("buffer.store", [view, constant("usize", index), constant("u8", value)])
        owners.append(owner)
        views.append(view)
    body.effect("loan.end", [views[0]])
    views[0] = body.value("readbuf", "borrow.read", [owners[0]])
    result = body.value("u32", "call", views, {"function": "f0"})
    for view in views:
        body.effect("loan.end", [view])
    for owner in owners:
        body.effect("owner.drop", [owner])
    text = ("hia-asm.v1 hepta.hia.program.v8 target_observer\n"
        "fn observe() -> (u32) effects(alloc,read,write,trap) entry(b0)\nblock b0()\n"
        + body.text() + "  ret(" + result + ")\nend\n"
        + SOURCE.read_text().split("\n", 1)[1])
    observed = execute_program(assemble_program(text), "observe", [], max_steps=max_steps)
    assert observed["status"] == "returned", observed
    assert observed["resources"]["live_owners"] == observed["resources"]["live_local_loans"] == 0
    return observed["result"]


def identity(typ):
    parameter = {"name": "x", "type": typ}
    return {"schema": "hepta.hia.program.v8", "module": "identity_fixture",
        "functions": [{"name": "identity", "params": [parameter],
            "returns": [typ], "effects": [], "entry": "entry", "blocks": [{
                "id": "entry", "params": [dict(parameter)], "ops": [],
                "term": {"op": "ret", "values": ["x"]}}]}]}


def two_blocks(document):
    value = deepcopy(document)
    fn = value["functions"][0]
    returned = fn["blocks"][0]["term"]["values"][0]
    typ = fn["returns"][0]
    fn["blocks"][0]["term"] = {"op": "jump", "target": "exit", "args": [returned]}
    fn["blocks"].append({"id": "exit", "params": [{"name": "result", "type": typ}],
        "ops": [], "term": {"op": "ret", "values": ["result"]}})
    return value


class Arm64ScalarTargetSourceTests(unittest.TestCase):
    def assert_policy(self, document, expected, *, max_steps=3000000):
        checked = verify_program(document)
        if expected:
            with self.assertRaises(MacOSArm64ScalarRejected) as failure:
                _checked_scalar(checked)
            self.assertEqual(str(failure.exception),
                             "E_HIA_MACOS_ARM64_SCALAR: " + TARGET_ERRORS[expected])
        else:
            self.assertEqual(_checked_scalar(checked)[0], checked)
        # The VM sees actual full canonical bytes and cannot call host policy.
        with patch("hepta.hia_arm64_scalar._checked_scalar",
                   side_effect=AssertionError("host target policy")):
            self.assertEqual(interpreted(checked.canonical_bytes, max_steps=max_steps), expected)

    def test_generated_source_fits_the_original_compiler_domain(self):
        from tools.generate_hia_arm64_scalar_target import document
        from hepta.hia_agent_assembly import render_assembly, assemble_program
        value = document()
        self.assertEqual(SOURCE.read_bytes(), render_assembly(value).encode())
        assemble_program(SOURCE.read_bytes())
        self.assertLessEqual(len(value["functions"]), 128)
        self.assertLessEqual(sum(len(f["blocks"]) for f in value["functions"]), 1536)
        self.assertLessEqual(sum(len(b["ops"]) for f in value["functions"]
                                 for b in f["blocks"]), 8192)
        for function in value["functions"]:
            self.assertLessEqual(len(function["blocks"]), 256)
            names = [v["name"] for block in function["blocks"] for v in block["params"]]
            names += [v["name"] for block in function["blocks"] for op in block["ops"]
                      for v in op["out"]]
            self.assertLess(max(int(name[1:]) for name in names), 2048)

    def test_actual_core_bytes_preserve_widths_parameters_and_exports(self):
        self.assert_policy(identity("u8"), 0)
        self.assert_policy(scalar_document("u32", count=0, operations=1), 0)
        value = scalar_document("u64", count=6, operations=1)
        value["exports"] = [value["functions"][0]["name"]]
        self.assert_policy(value, 0)

    def test_six_original_target_refusals_have_the_same_first_error(self):
        old = scalar_document(operations=1)
        old["schema"] = "hepta.hia.program.v1"
        reserved = scalar_document(count=7, operations=1, name="_init")
        abi = two_blocks(identity("i32"))
        blocks = two_blocks(scalar_document(operations=1))
        straight = scalar_document(operations=1)
        # Keep all 65 operations while minimizing irrelevant reference edges
        # in this ordinary-VM witness. Native target limits are not changed.
        straight_block = straight["functions"][0]["blocks"][0]
        straight_block["ops"] = [{"op": "const", "args": [],
            "out": [{"name": "v" + str(i), "type": "u8"}], "attrs": {"value": 0}}
            for i in range(65)]
        straight_block["term"]["values"] = ["v64"]
        # A non-target opcode is valid Core but the op-count refusal comes first.
        straight_block["ops"][0] = {
            "op": "bit.xor", "args": ["p0", "p0"],
            "out": [{"name": "v0", "type": "u8"}], "attrs": {}}
        operation = scalar_document(operations=1)
        operation["functions"][0]["blocks"][0]["ops"][0] = {
            "op": "bit.xor", "args": ["p0", "p0"],
            "out": [{"name": "v0", "type": "u8"}], "attrs": {}}
        for expected, value in enumerate((old, reserved, abi, blocks, straight, operation), 1):
            with self.subTest(status=expected):
                # This new large-fixture observation uses the existing VM's
                # legal 10M ceiling. Its earlier 3M budget failure is retained
                # as a cost limitation, not promoted into native evidence.
                self.assert_policy(value, expected,
                    max_steps=10000000 if expected == 5 else 3000000)

    def test_implicit_exports_use_all_core_scalars_before_unsigned_abi(self):
        for typ in ("i32", "bool", "unit"):
            with self.subTest(typ=typ):
                self.assert_policy(identity(typ), 3)
        resource = scalar_document(operations=1)
        fn = resource["functions"][0]
        fn["params"][0]["type"] = fn["blocks"][0]["params"][0]["type"] = "readbuf"
        self.assert_policy(resource, 2)
        empty = identity("u8")
        empty["exports"] = []
        self.assert_policy(empty, 2)

    def test_decoded_name_prefix_and_zero_effect_order_are_preserved(self):
        self.assert_policy(scalar_document(operations=1, name="__private"), 2)
        value = identity("u8")
        value["functions"][0]["effects"] = ["trap"]
        self.assert_policy(value, 3)
        # The helper's own parser must decode identifier escapes from input.
        raw = verify_program(identity("u8")).canonical_bytes.replace(b'"identity"', b'"\\u0069dentity"')
        self.assertEqual(interpreted(raw), 0)

    def test_target_success_is_not_whole_core_admission(self):
        value = identity("u8")
        value["functions"][0]["blocks"][0]["term"]["values"] = ["undefined"]
        with self.assertRaises(HIAProgramRejected):
            verify_program(value)
        raw = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
        # The new owner checks the target predicates only. Public composition
        # must reject this input in the preceding independent Core admission.
        self.assertEqual(interpreted(raw), 0)

    def test_raw_parser_and_scratch_refusals_are_not_target_success(self):
        for raw, expected in ((b"{", 0xffffffff), (b"[]", 0xfffffffb),
                (b'{"same":1,"same":2}', 0xfffffffc),
                (b"[" * 65 + b"0" + b"]" * 65, 0xfffffffe)):
            with self.subTest(raw=raw[:20]):
                self.assertEqual(interpreted(raw), expected)
        self.assertEqual(interpreted(b"{}", sizes=lambda _size: (127, 128)), 0xfffffffd)


if __name__ == "__main__":
    unittest.main()
