"""Core references consumed by both generations of the native CLI gate."""
from __future__ import annotations

import struct
import unittest

from tools.hia_selfhost_owned_exec import independent_reference


class SelfhostOwnedExecutableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reference = independent_reference()
        cls.cases = {row["id"]: row for row in cls.reference["cases"]}

    def test_page_boundaries_preserve_exact_extent_initial_zero_and_last_byte(self):
        for operation in ("new", "try"):
            for size in (0, 1, 8, 4095, 4096, 4097, 65535, 1 << 20):
                with self.subTest(operation=operation, size=size):
                    row = self.cases[f"{operation}-{size}"]
                    observed = bytes.fromhex(row["reference"]["output_hex"])
                    self.assertEqual(struct.unpack_from("<Q", observed)[0], size)
                    self.assertEqual(observed[8:11], b"\x01\0\0")
                    self.assertEqual(observed[11:13], bytes([183 if size == 1 else 57, 183]) if size else bytes(2))
                    self.assertEqual(observed[13:], bytes(51))
                    resources = row["reference"]["resources"]
                    self.assertEqual(resources["allocation_attempts"], int(size != 0))
                    self.assertEqual(resources["owners_created"], resources["owners_dropped"])
                    self.assertEqual(resources["live_bytes"], 0)

    def test_oversize_and_allocator_failure_have_distinct_independent_controls(self):
        for size in (1 << 63, (1 << 64) - 1):
            optional = self.cases["try-oversize-" + str(size)]["reference"]
            mandatory = self.cases["new-oversize-" + str(size)]["reference"]
            self.assertEqual(optional["status"], "returned")
            self.assertEqual(optional["output_hex"], bytes(64).hex())
            self.assertEqual(optional["resources"]["allocation_attempts"], 0)
            self.assertEqual(mandatory["error"]["code"], "allocation")
        self.assertGreater(self.reference["failed_kernel_request_bytes"],
                           self.reference["kernel_address_space_limit_bytes"])
        for operation in ("new", "try"):
            row = self.cases[operation + "-kernel-enomem"]
            self.assertEqual(row["mode"], "owned-memory-limit")
            self.assertEqual(row["reference"]["allocation_fail_at"], 1)
            self.assertEqual(row["reference"]["resources"]["allocation_attempts"], 1)
            self.assertGreaterEqual(row["reference"]["heap_budget_bytes"],
                                    self.reference["failed_kernel_request_bytes"])

    def test_release_loop_closes_each_allocation_before_next_iteration(self):
        row = self.cases["repeated-release-under-address-space-limit"]
        resources = row["reference"]["resources"]
        self.assertEqual(row["mode"], "owned-memory-limit")
        self.assertEqual(resources["allocations"], 128)
        self.assertEqual(resources["frees"], 128)
        self.assertEqual(resources["peak_bytes"], 1 << 20)
        self.assertEqual(resources["live_bytes"], 0)
        self.assertEqual(row["expected_hex"], "80")

    def test_nonaliasing_and_surviving_neighbor_bytes_are_observed(self):
        row = self.cases["distinct-owners-and-surviving-neighbor"]
        self.assertEqual(row["expected_hex"], "3939b7b7")
        self.assertEqual(row["reference"]["output_hex"], "3939b7b7" + "00" * 60)
        self.assertEqual(row["reference"]["resources"]["peak_bytes"], 8192)
        self.assertEqual(row["reference"]["resources"]["frees"], 2)

    def test_move_call_cfg_tuple_and_owned_parent_returned_loans_are_closed(self):
        expected_groups = ("flow-repeated-move", "flow-forward-owner", "flow-tail-self",
            "flow-nested-loan", "flow-owner-from-later", "flow-owner-and-loan-loop",
            "owner-return-buffer", "owner-return-u8-buffer", "owner-return-buffer-usize",
            "owner-backward-transfer", "owner-fallible-empty", "owner-tail-transfer",
            "loan-caller-owned-parent")
        for group in expected_groups:
            selected = [row for name, row in self.cases.items() if name.startswith(group)]
            self.assertTrue(selected, group)
            for row in selected:
                self.assertEqual(row["reference"]["status"], "returned")
                self.assertEqual(row["reference"]["resources"]["live_owners"], 0)
                self.assertEqual(row["reference"]["resources"]["live_local_loans"], 0)

    def test_profile_refusals_remain_distinct_from_invalid_resource_programs(self):
        rows = {row["id"]: row["general_core"] for row in self.reference["refusals"]}
        for name in ("flat-allocator-imports-refused", "chain-operations-require-object-mode",
                     "chain-in-dormant-signature-requires-object-mode"):
            self.assertEqual(rows[name], "accepted_general_core")
        for name in ("leaked-owner", "duplicate-owner-drop"):
            self.assertEqual(rows[name], "E_HIA_RESOURCE")
        self.assertEqual(rows["drop-with-live-loan"], "E_HIA_LOAN")
        self.assertEqual(rows["missing-alloc-effect"], "E_HIA_EFFECT")
        self.assertTrue(self.reference["before_B0"])
        self.assertFalse(self.reference["whole_language_or_all_input_proof"])


class SelfhostOwnedExecutableProfileSourceTests(unittest.TestCase):
    """Exercise actual authoring profile functions with inert byte transports."""

    @staticmethod
    def _author_function(name, state, errors, emissions):
        import ast
        from tools import generate_hia_selfhost as author
        node = next(node for node in ast.parse(author.source_program()).body
                    if isinstance(node, ast.FunctionDef) and node.name == name)
        namespace = {
            "u64": int, "readbuf": bytes, "mutbuf": dict,
            "get": lambda _workspace, offset: state.get(offset, 0),
            "byte": lambda _workspace, offset: state.get(offset, 0),
            "state_get32": lambda _workspace, offset: state.get(offset, 0),
            "next_token": lambda _source, _workspace: 0,
            "fail": lambda _workspace, code: errors.append(code) or 0,
            "require_effects": lambda _workspace, effect: 0,
            "owned_allocate_libc": lambda *_args: emissions.append("allocate") or 0,
            "chain_instruction": lambda *_args: emissions.append("chain") or 0,
        }
        tree = ast.Module(body=[node], type_ignores=[])
        exec(compile(tree, "<current-owned-profile-author>", "exec"), namespace)
        return namespace[name]

    def test_buffer_and_chain_types_keep_both_flat_profiles_closed(self):
        from tools import generate_hia_selfhost as author
        for schema in ("hepta.hia.program.v6", "hepta.hia.program.v8"):
            for kind in ("buffer", "chain"):
                for mode in (0, 1, 2, 3):
                    with self.subTest(schema=schema, kind=kind, mode=mode):
                        state = {8: author.W[kind], 232: mode,
                                 author.SCHEMA_STATE: author.W[schema]}
                        errors, emissions = [], []
                        observed = self._author_function("read_type", state, errors, emissions)(b"", state)
                        accepted = (mode in (1, 2) and kind == "buffer") or (
                            mode == 1 and kind == "chain" and schema != "hepta.hia.program.v6")
                        self.assertEqual(errors, [] if accepted else [64])
                        self.assertEqual(observed, author.W[kind] - author.W["u64"] + 1 if accepted else 0)
                        self.assertEqual(emissions, [])

    def test_owned_emission_requires_object_or_buffer_executable_profile(self):
        from tools import generate_hia_selfhost as author
        for operation in ("buffer.new", "chain.empty"):
            for mode in (0, 1, 2, 3):
                with self.subTest(operation=operation, mode=mode):
                    state = {232: mode, 288: 1, author.RESULT_OUTPUTS: 7,
                             author.RESULT_OUTPUTS + 8: 8}
                    errors, emissions = [], []
                    self._author_function("owned_instruction", state, errors, emissions)(
                        bytearray(), state, author.W[operation], 1, 0, 2)
                    accepted = mode == 1 or (mode == 2 and operation == "buffer.new")
                    self.assertEqual(errors, [] if accepted else [64])
                    self.assertEqual(emissions, [("allocate" if operation == "buffer.new" else "chain")] if accepted else [])

    def test_borrowed_u32_author_profile_restores_retained_expanded_source(self):
        # Complete source identity; this does not run or qualify an A64 target.
        from hashlib import sha256
        from tools import generate_hia_selfhost as author
        source = author.source_program(entry_profile="borrowed-u32-v95").encode()
        self.assertEqual(len(source), 110337)
        self.assertEqual(sha256(source).hexdigest(),
                         "cd82b02a63c042f8d5ad53e3b57aab483bee3d1e846bfe5b77147a5ff665745f")

    def test_default_profile_retains_current_complete_author_source(self):
        from hashlib import sha256
        from tools import generate_hia_selfhost as author
        names = author.NAMES_SOURCE.encode()
        self.assertEqual(len(names), 8507)
        self.assertEqual(sha256(names).hexdigest(),
                         "738827eb552fb50fda889aa4e7ddf99036d6374264f322fb02dc97f0cf9f0c52")
        source = author.source_program().encode()
        self.assertEqual(len(source), 111824)
        self.assertEqual(sha256(source).hexdigest(),
                         "3ff4168ae2daf995aef030d08afccaed817f55e3b6a18a29da9c876e49c43114")


if __name__ == "__main__":
    unittest.main()
