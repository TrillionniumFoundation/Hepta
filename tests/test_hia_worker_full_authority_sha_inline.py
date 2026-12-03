"""Full-state VM witnesses for the actual full Worker authority SHA hot loop.

The reference reproduces f514's worker_evaluate_full_capsule.hepta, whose native
image is separately checked against the installed full launcher's embedded
authority by the component observer. These finite VM witnesses are not a
universal refinement proof, whole-Worker timing result or release qualification.
"""
from __future__ import annotations
import ast
from hashlib import sha256
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program_runtime import HIAProgramTrap, _Machine, _Owner, _View
from tools import generate_hia_readonly_worker_capsule as author
from tools.generate_hia_cli_discovery_json import document
from tools.generate_hia_sha256 import source_program as sha_source

ORIGINAL_SHA = "5f5abb810941f941e69ec09a6cdec22626f8e05212384d2b963ba8889401f24f"
OTHER_DEFAULTS = (
    ({}, "5f0e9e4f2dedc4643cb2722dad4b02f1a530d47a424193c614534520491964c3"),
    ({"artifact": True}, "7e4996f22ddf7534790bc1164e6ad38446cef606253a851f23f90c26e4be09f1"),
    ({"artifact": True, "evaluate_replay": True}, "25abc18365a05b4508bd04ee280a5ac0bfdf22235f0d6bd8042e5f3ebccf415b"),
    ({"artifact": True, "evaluate_intake": True}, "807ba84fef90d7e1fd489bef00955468cd8c9ea3f5576bc591c05a9404b4cf99"),
)
REJECTED = 0xfffffffd


def invoke(program, function, buffers, aliases=(0, 1, 2), scalars=()):
    owners = [_Owner(index + 1, bytearray(raw)) for index, raw in enumerate(buffers)]
    machine = _Machine(program, 2_000_000, 32 << 20, None, 128)
    try:
        parameters = machine.functions[function]["params"]
        arguments = [_View(owners[index], parameters[argument]["type"] == "mutbuf")
                     for argument, index in enumerate(aliases)]
        values = machine.invoke(machine.functions[function], [*arguments, *scalars])
        outcome = ("returned", tuple(values))
    except HIAProgramTrap as error:
        outcome = ("trapped", error.code)
    return outcome, tuple(bytes(owner.data) for owner in owners)


def pattern(size, seed=91):
    return bytes((index * 131 + seed) & 255 for index in range(size))


def elf(size):
    raw = bytearray(pattern(size))
    raw[:6] = b"\x7fELF\x02\x01"
    raw[18:20] = b"\x3e\x00"
    return bytes(raw)


def record(payload, *, operation=2, role=1, pin=None, declared=None):
    return (bytes(32) + (sha256(payload).digest() if pin is None else pin)
            + struct.pack("<3Q", operation, role, len(payload) if declared is None else declared))


class WorkerFullAuthorityShaInlineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old_source = author.source_program(artifact=True, evaluate_full=True, inline_full_sha=False)
        cls.new_source = author.source_program(artifact=True, evaluate_full=True)
        old = render_assembly(document(cls.old_source, module="worker_evaluate_full_capsule", word_memory=True))
        new = render_assembly(document(cls.new_source, module="worker_evaluate_full_capsule", word_memory=True))
        if sha256(old.encode()).hexdigest() != ORIGINAL_SHA:
            raise AssertionError("reference is not the original delivered runtime authority")
        cls.old = assemble_program(old.encode())
        cls.new = assemble_program(new.encode())
        cls.functions = {node.name: "f" + str(index) for index, node in enumerate(ast.parse(cls.old_source).body)}

    def compare(self, name, buffers, aliases=(0, 1, 2), scalars=()):
        function = self.functions[name]
        old = invoke(self.old, function, buffers, aliases, scalars)
        new = invoke(self.new, function, buffers, aliases, scalars)
        self.assertEqual(old, new)
        return old

    def test_only_sha_hot_loop_changes_all_authority_and_control_helpers_stay(self):
        old, new = ast.parse(self.old_source).body, ast.parse(self.new_source).body
        shape = lambda node: ast.dump(node, include_attributes=False)
        self.assertEqual([node.name for node in old], [node.name for node in new])
        self.assertEqual([a.name for a, b in zip(old, new) if shape(a) != shape(b)], ["sha256"])
        a = next(node for node in old if node.name == "sha256")
        b = next(node for node in new if node.name == "sha256")
        self.assertEqual([shape(n) for n in a.body[:73]], [shape(n) for n in b.body[:73]])
        hot = ast.Module(body=b.body[73:], type_ignores=[])
        self.assertFalse(any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                             and n.func.id in {"get", "put", "rotate"} for n in ast.walk(hot)))
        for boundary in ("8388608", "32", "1088"):
            self.assertIn(boundary, ast.unparse(b.body[0]))
        self.assertIn("168", self.new_source)

    def test_other_public_author_profiles_remain_byte_identical(self):
        for options, expected in OTHER_DEFAULTS:
            with self.subTest(options=options):
                before = author.source_program(**options, inline_full_sha=False)
                after = author.source_program(**options)
                self.assertEqual(before, after)
                self.assertEqual(sha256(after.encode()).hexdigest(), expected)

    def test_actual_route_domain_keeps_resource_read_and_component_boundaries(self):
        for tool, result in (("hia_read", 1), ("hia_describe", 2), ("hia_resource_read", 1),
                             ("hia_read_extra", 0), ("hia_resource_read_extra", 0)):
            raw = ('{"arguments":{},"schema":"hia-agent-worker-request-v1","tool":"'
                   + tool + '"}').encode()
            self.assertEqual(self.compare("route", (raw,), (0,)), (("returned", (result,)), (raw,)))

    def test_padding_and_full_memory_standard_hash_witnesses(self):
        for size in (0, 1, 7, 31, 32, 54, 55, 56, 57, 63, 64, 65, 119, 120, 127, 128, 129, 511):
            with self.subTest(size=size):
                payload, output, workspace = pattern(size), pattern(49), pattern(1105)
                outcome, owners = self.compare("sha256", (payload, output, workspace))
                self.assertEqual(outcome, ("returned", (32,)))
                self.assertEqual(owners[0], payload)
                self.assertEqual(owners[1], sha256(payload).digest() + output[32:])
                self.assertEqual(owners[2][1088:], workspace[1088:])

    def test_actual_guard_boundaries_refuse_without_any_write(self):
        payload, output, workspace = b"abc", pattern(49), pattern(1105)
        cases = [(payload, output[:n], workspace) for n in (0, 1, 7, 31)]
        cases += [(payload, output, workspace[:n]) for n in (0, 1, 7, 8, 511, 512, 1023, 1024, 1080, 1087)]
        cases.append((b"x" * (8388608 + 1), output, workspace))
        for index, before in enumerate(cases):
            with self.subTest(index=index):
                self.assertEqual(self.compare("sha256", before), (("returned", (REJECTED,)), before))

    def test_original_word_store_helper_retains_atomic_bounds_behavior(self):
        # The actual authority is the word-memory program, not the streaming
        # adapter that expands this operation into ordered byte stores.
        for available in range(8):
            raw = pattern(3 + available)
            observed = self.compare("put", (raw,), (0,), (3, 0xfedcba9876543210))
            self.assertEqual(observed, (("trapped", "bounds"), (raw,)))

    def test_foreign_alias_full_state_stress(self):
        for name, buffers, aliases in (
            ("output-workspace", (pattern(65), pattern(1105)), (0, 1, 1)),
            ("input-output", (pattern(65), pattern(1105)), (0, 0, 1)),
            ("input-workspace", (pattern(1105), pattern(49)), (0, 1, 0)),
            ("all-views", (pattern(1105),), (0, 0, 0)),
        ):
            with self.subTest(alias=name):
                self.compare("sha256", buffers, aliases)

    def test_full_authority_hashes_exact_role_edges_and_padding(self):
        for size in (64, 119, 120, 128, 129):
            payload = elf(size)
            for role in (1, 168):
                with self.subTest(size=size, role=role):
                    output = record(payload, role=role)
                    outcome, owners = self.compare("authenticate", (payload, output, pattern(1088)))
                    self.assertEqual(outcome, ("returned", (1,)))
                    self.assertEqual(owners[0], payload)
                    self.assertEqual(owners[1], sha256(payload).digest() + output[32:])

    def test_full_authority_all_refusals_keep_original_state(self):
        payload = elf(128)
        cases = [
            (payload, record(payload, pin=bytes(32)), pattern(1088)),
            (payload, record(payload, role=0), pattern(1088)),
            (payload, record(payload, role=169), pattern(1088)),
            (payload, record(payload, operation=4), pattern(1088)),
            (payload, record(payload, declared=127), pattern(1088)),
            (payload, record(payload, declared=129), pattern(1088)),
            (payload, record(payload)[:-1], pattern(1088)),
            (payload, record(payload) + b"x", pattern(1088)),
            (payload, record(payload), pattern(1087)),
        ]
        for bad in (b"x" * 128, elf(63), b"", b"x"):
            cases.append((bad, record(bad), pattern(1088)))
        for index, buffers in enumerate(cases):
            with self.subTest(index=index):
                self.assertEqual(self.compare("authenticate", buffers)[0], ("returned", (0,)))

    def test_private_inliner_rejects_changed_helper_and_hot_call_shapes(self):
        original = sha_source(word_memory=True)
        def changed(name, edit):
            module = ast.parse(original)
            node = next(n for n in module.body if n.name == name)
            edit(node)
            return ast.unparse(ast.fix_missing_locations(module)) + "\n"
        variants = []
        variants.append(changed("get", lambda n: setattr(n.body[0], "value", ast.Constant(0))))
        variants.append(changed("rotate", lambda n: setattr(n.body[0], "value", ast.Constant(0))))
        variants.append(changed("put", lambda n: n.body.reverse()))
        def prefix(n):
            n.body[1].value.args[1] = ast.Constant(8)
        variants.append(changed("sha256", prefix))
        def hot_get(n):
            call = next(x for x in ast.walk(n) if isinstance(x, ast.Call)
                        and isinstance(x.func, ast.Name) and x.func.id == "get")
            call.args[0] = ast.Name("o", ast.Load())
        variants.append(changed("sha256", hot_get))
        def rotate(n):
            call = next(x for x in ast.walk(n) if isinstance(x, ast.Call)
                        and isinstance(x.func, ast.Name) and x.func.id == "rotate")
            call.args[1] = ast.Constant(32)
        variants.append(changed("sha256", rotate))
        for index, raw in enumerate(variants):
            with self.subTest(index=index):
                with self.assertRaises(ValueError):
                    author._inline_full_authority_sha(raw)


if __name__ == "__main__":
    unittest.main()
