"""Source-only controls: literal words are data, never machine-executed."""
import copy
import hashlib
import json
from pathlib import Path
import struct
import unittest

from hepta.hia_arm64_text_decode import Arm64TextRejected, decode_text
from hepta.hia_arm64_text_validation import PROFILE, validate_scalar_text, _Arena

PROLOGUE16 = (0xA9BF7BFD, 0x910003FD, 0xD10043FF)
PROLOGUE32 = (0xA9BF7BFD, 0x910003FD, 0xD10083FF)
TAIL = (0x910003BF, 0xA8C17BFD, 0xD65F03C0)
NORM9 = {8: (0xD3481D29, 0xD378FD29),
         32: (0xD3607D29, 0xD360FD29), 64: ()}
NORM0 = {8: (0xD3481C00, 0xD378FC00),
         32: (0xD3607C00, 0xD360FC00), 64: ()}
# Hand-transcribed words for ((x XOR 90)+17) modulo 256. No encoder is imported.
FRESH_WORDS = (
    0xA9BF7BFD, 0x910003FD, 0xD100C3FF,
    0xAA0003E9, 0xD3481D29, 0xD378FD29, 0xD10023B0, 0xF9000209,
    0xD2800B49, 0xD3481D29, 0xD378FD29, 0xD10043B0, 0xF9000209,
    0xD10023B0, 0xF9400209, 0xD10043B0, 0xF940020A,
    0xCA0A0129, 0xD3481D29, 0xD378FD29, 0xD10063B0, 0xF9000209,
    0xD2800229, 0xD3481D29, 0xD378FD29, 0xD10083B0, 0xF9000209,
    0xD10063B0, 0xF9400209, 0xD10083B0, 0xF940020A,
    0xAB0A0129, 0xD3481D29, 0xD378FD29, 0xD100A3B0, 0xF9000209,
    0xD100A3B0, 0xF9400200, 0xD3481C00, 0xD378FC00,
    0x910003BF, 0xA8C17BFD, 0xD65F03C0,
)


def packed(words):
    return b"".join(struct.pack("<I", word) for word in words)


def core(width=64, operation=None, constant=None):
    typ = f"u{width}"
    params = [{"name": "x", "type": typ}]
    ops = []
    result = "x"
    if constant is not None:
        params = []
        ops = [{"op": "const", "args": [], "attrs": {"value": constant},
                "out": [{"name": "result", "type": typ}]}]
        result = "result"
    elif operation is not None:
        params.append({"name": "y", "type": typ})
        ops = [{"op": operation, "args": ["x", "y"], "attrs": {},
                "out": [{"name": "result", "type": typ}]}]
        result = "result"
    return {"schema": "hepta.hia.program.v8", "module": "test",
            "functions": [{"name": "scalar", "params": params, "returns": [typ],
                "effects": [], "entry": "entry", "blocks": [
                    {"id": "entry", "params": copy.deepcopy(params), "ops": ops,
                     "term": {"op": "ret", "values": [result]}}]}]}


def raw(program):
    return json.dumps(program, sort_keys=True, separators=(",", ":")).encode()


def identity_words(width=64):
    # This is intentionally NOT the producer's stack-slot schedule. It checks
    # semantic independence from byte-for-byte re-emission.
    return PROLOGUE16 + NORM0[width] + TAIL


def binary_words(width, instruction):
    # Fixed literal instruction fixture, with only an explicit operation word
    # and one of three literal normalization pairs selected by the test.
    return PROLOGUE32 + (
        0xAA0003E9,) + NORM9[width] + (0xD10023B0, 0xF9000209,
        0xAA0103E9,) + NORM9[width] + (0xD10043B0, 0xF9000209,
        0xD10023B0, 0xF9400209, 0xD10043B0, 0xF940020A, instruction,
        ) + NORM9[width] + (0xD10063B0, 0xF9000209,
        0xD10063B0, 0xF9400200,) + NORM0[width] + TAIL


class Arm64TextValidationTests(unittest.TestCase):
    def checked(self, program, words):
        return validate_scalar_text(raw(program), packed(words), profile=PROFILE)

    def rejected(self, program, words, message=None):
        with self.assertRaises(Arm64TextRejected) as caught:
            self.checked(program, words)
        if message:
            self.assertIn(message, str(caught.exception))

    def test_three_unsigned_widths_and_all_four_binary_semantics(self):
        for width in (8, 32, 64):
            for opcode, word in (
                    ("int.add.wrap", 0xAB0A0129), ("int.sub.wrap", 0xEB0A0129),
                    ("int.mul.wrap", 0x9B0A7D29), ("bit.xor", 0xCA0A0129)):
                with self.subTest(width=width, opcode=opcode):
                    result = self.checked(core(width, opcode), binary_words(width, word))
                    self.assertEqual(result.parameter_widths, (width, width))
                    self.assertEqual(result.return_width, width)
                    self.assertFalse(result.evidence()["native_execution_observed"])

    def test_noncanonical_but_equivalent_schedule_is_accepted(self):
        for width in (8, 32, 64):
            with self.subTest(width=width):
                result = self.checked(core(width), identity_words(width))
                self.assertEqual(result.written_slots, 0)

    def test_u8_and_u32_returns_must_remove_arbitrary_argument_high_bits(self):
        for width in (8, 32):
            self.rejected(core(width), identity_words(64), "not established")

    def test_actual_fresh_core_with_handwritten_text_and_no_authority(self):
        path = Path(__file__).resolve().parents[1] / (
            "examples/hia_portable_scalar_xor_v2/fresh_agent.core.hepta")
        data = path.read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(),
            "5d2a4740f61d881aa90e4cbbaea25cecb60281242da9ef50ab22c33cc91cab00")
        text = packed(FRESH_WORDS)
        self.assertEqual(hashlib.sha256(text).hexdigest(),
            "0bfc35be2b4fd090c1568380df2e2b469dc6416a6fb3890ed779eb87fe0f717c")
        result = validate_scalar_text(data, text, profile=PROFILE)
        evidence = result.evidence()
        self.assertEqual((result.instructions, result.frame_bytes), (43, 48))
        for field in ("object_binding", "final_image_binding", "loaded_bytes_binding",
                      "native_execution_observed", "producer_reemission_used",
                      "solver_used", "formal_model_proof_checked",
                      "execution_authority", "global_safety_claim"):
            self.assertIs(evidence[field], False)
        evidence["execution_authority"] = True
        self.assertIs(result.evidence()["execution_authority"], False)

    def test_movz_and_movk_preserve_and_replace_the_selected_constant_lanes(self):
        words = PROLOGUE16 + (
            0xD299BDE9, 0xF2B13569, 0xF2C8ACE9, 0xF2E02469,
            0xD10023B0, 0xF9000209, 0xD10023B0, 0xF9400200) + TAIL
        self.checked(core(64, constant=0x0123456789ABCDEF), words)

    def test_movk_never_assumes_uninitialized_register_zero(self):
        self.rejected(core(64, constant=1),
                      PROLOGUE16 + (0xF2800029, 0xAA0903E0) + TAIL,
                      "uninitialized")

    def test_movk_on_nonconstant_symbolic_input_is_outside_model(self):
        self.rejected(core(), PROLOGUE16 + (0xF2800000,) + TAIL,
                      "initialized constant")

    def test_xzr_is_zero_only_in_data_classes(self):
        self.checked(core(64, constant=0),
                     PROLOGUE16 + (0xAA1F03E0,) + TAIL)
        self.rejected(core(), PROLOGUE16 + (0xAA0003FF,) + TAIL,
                      "destination")

    def test_stack_pointer_forms_are_not_xzr_data_or_general_addresses(self):
        for word in (0xD10023F0, 0xF94003E0, 0xAA1D03E0):
            with self.subTest(word=hex(word)):
                self.rejected(core(), PROLOGUE16 + (word,) + TAIL)

    def test_reserved_platform_and_callee_saved_register_writes_rejected(self):
        for register in (18, 19, 28, 29, 30):
            with self.subTest(register=register):
                self.rejected(core(), PROLOGUE16 + (0xAA0003E0 | register,) + TAIL)

    def test_unknown_call_branch_flags_and_system_forms_rejected(self):
        for word in (0x94000000, 0x14000000, 0x54000000, 0xD503201F,
                     0xD4000001, 0x9A9F17E0, 0x1E602800):
            with self.subTest(word=hex(word)):
                self.rejected(core(), PROLOGUE16 + (word,) + TAIL)

    def test_shifted_alu_and_32_bit_instruction_forms_rejected(self):
        for word in (0xCA0A0529, 0xAB4A0129, 0x4A0A0129, 0x52800009):
            with self.subTest(word=hex(word)):
                self.rejected(core(), PROLOGUE16 + (word,) + TAIL)

    def test_arbitrary_ubfm_extract_is_not_silently_a_normalization(self):
        self.rejected(core(8), PROLOGUE16 + (0xD3401C00,) + TAIL,
                      "UBFM")

    def test_wrong_normalization_or_operation_is_not_established(self):
        self.rejected(core(8), identity_words(32), "not established")
        self.rejected(core(8, "bit.xor"), binary_words(8, 0xAB0A0129),
                      "not established")

    def test_frame_save_restore_and_only_final_return_required(self):
        valid = identity_words()
        for words in (valid[1:], valid[:-1], valid + (0xD65F03C0,),
                      PROLOGUE16 + (0xD65F03C0,) + TAIL,
                      PROLOGUE16 + (0x910003BF,) + TAIL,
                      PROLOGUE16 + (0xD10043FF,) + TAIL):
            with self.subTest(words=words):
                self.rejected(core(), words)

    def test_frame_record_area_and_outside_allocated_frame_are_inaccessible(self):
        for address in (0xD10003B0, 0xD10063B0):
            with self.subTest(address=hex(address)):
                self.rejected(core(), PROLOGUE16 + (address, 0xF9000200) + TAIL)

    def test_missing_address_unwritten_slot_and_pointer_as_data_rejected(self):
        for body in ((0xF9400200,),
                     (0xD10023B0, 0xF9400200),
                     (0xD10023B0, 0xF9000210),
                     (0xD10023B0, 0xAA1003E0)):
            with self.subTest(body=body):
                self.rejected(core(), PROLOGUE16 + body + TAIL)

    def test_slot_aliases_follow_actual_stores_not_ssa_schedule(self):
        # Store x, overwrite the same slot with zero, load zero: identity fails.
        words = PROLOGUE16 + (
            0xD10023B0, 0xF9000200, 0xD2800009, 0xF9000209, 0xF9400200) + TAIL
        self.rejected(core(), words, "not established")

    def test_maximum_frame_is_bounded_and_restore_region_stays_disjoint(self):
        words = (0xA9BF7BFD, 0x910003FD, 0xD108C3FF,
                 0xD2800020, 0xD108C3B0, 0xF9000200, 0xF9400200) + TAIL
        result = self.checked(core(64, constant=1), words)
        self.assertEqual(result.frame_bytes, 560)
        for allocation in (0xD10903FF, 0xD108A3FF):
            self.rejected(core(), (0xA9BF7BFD, 0x910003FD, allocation) + TAIL)

    def test_unknown_profiles_and_mutable_or_truncated_text_rejected(self):
        for profile in (None, "macos", "hepta.hia.program.macos-arm64-scalar-xor-object-hosted.v2"):
            with self.assertRaises(Arm64TextRejected):
                validate_scalar_text(raw(core()), packed(identity_words()), profile=profile)
        for text in (bytearray(packed(identity_words())), b"", b"\x00", b"\x00" * 4100):
            with self.assertRaises(Arm64TextRejected):
                validate_scalar_text(raw(core()), text, profile=PROFILE)


    def test_core_duplicate_json_keys_and_noninteger_constants_rejected(self):
        data = raw(core())
        duplicate = data.replace(b'"module":"test"', b'"module":"test","module":"other"')
        with self.assertRaises(Arm64TextRejected):
            validate_scalar_text(duplicate, packed(identity_words()), profile=PROFILE)
        for value in (True, False, -1, 256, 1.5, "1", None):
            with self.subTest(value=value):
                program = core(8, constant=1)
                program["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"] = value
                with self.assertRaisesRegex(Arm64TextRejected,
                        "bounded exact unsigned constant required|floating/nonfinite JSON number"):
                    self.checked(program, PROLOGUE16 + (0xD2800020,) + TAIL)

    def test_core_exact_fields_primitive_schema_and_effect_restrictions(self):
        controls = []
        p = core(); p["schema"] = "hepta.hia.program.v7"; controls.append(p)
        p = core(); p["types"] = {}; controls.append(p)
        p = core(); p["functions"][0]["effects"] = ["io"]; controls.append(p)
        p = core(); p["functions"][0]["name"] = "__hia_native"; controls.append(p)
        p = core(); p["exports"] = ["other"]; controls.append(p)
        p = core(); p["functions"][0]["blocks"][0]["term"]["op"] = "jump"; controls.append(p)
        p = core(); p["functions"][0]["return_loans"] = ["x"]; controls.append(p)
        for p in controls:
            with self.subTest(program=p):
                self.rejected(p, identity_words())

    def test_core_parameter_and_return_signature_boundaries(self):
        controls = []
        p = core(); p["functions"][0]["blocks"][0]["params"][0]["name"] = "other"; controls.append(p)
        p = core(); p["functions"][0]["returns"] = ["u8", "u8"]; controls.append(p)
        p = core(); p["functions"][0]["returns"] = ["i64"]; controls.append(p)
        p = core(); p["functions"][0]["blocks"][0]["term"]["values"] = ["absent"]; controls.append(p)
        p = core(); p["functions"][0]["returns"] = ["u8"]; controls.append(p)
        p = core(); p["functions"][0]["params"] = [
            {"name": f"x{i}", "type": "u64"} for i in range(7)]
        p["functions"][0]["blocks"][0]["params"] = copy.deepcopy(p["functions"][0]["params"])
        controls.append(p)
        for p in controls:
            with self.subTest(program=p):
                self.rejected(p, identity_words())

    def test_core_ssa_alias_arity_cross_width_and_unsupported_ops_rejected(self):
        controls = []
        p = core(8, "bit.xor"); p["functions"][0]["blocks"][0]["ops"][0]["out"][0]["name"] = "x"; controls.append(p)
        p = core(8, "bit.xor"); p["functions"][0]["blocks"][0]["ops"][0]["args"][0] = "later"; controls.append(p)
        p = core(8, "bit.xor"); p["functions"][0]["blocks"][0]["ops"][0]["args"] = ["x"]; controls.append(p)
        p = core(8, "bit.xor"); p["functions"][0]["blocks"][0]["ops"][0]["out"][0]["type"] = "u32"; controls.append(p)
        p = core(8, "bit.xor"); p["functions"][0]["blocks"][0]["ops"][0]["attrs"] = {"signed": False}; controls.append(p)
        for opcode in ("call", "int.add.checked", "region.load", "bit.and"):
            p = core(8, opcode); controls.append(p)
        for p in controls:
            with self.subTest(program=p):
                self.rejected(p, binary_words(8, 0xCA0A0129))

    def test_core_budgets_and_json_depth_fail_closed(self):
        p = core(64, constant=1)
        p["functions"][0]["blocks"][0]["ops"] = [
            {"op": "const", "args": [], "attrs": {"value": i},
             "out": [{"name": f"v{i}", "type": "u64"}]} for i in range(65)]
        self.rejected(p, identity_words(), "64")
        p = core(); p["functions"] *= 2
        self.rejected(p, identity_words(), "one scalar")
        for data in (b" " * 65537, b"[" * 2000 + b"]" * 2000,
                     b"\xff", b'{"schema": NaN}'):
            with self.subTest(data_length=len(data)):
                with self.assertRaises(Arm64TextRejected):
                    validate_scalar_text(data, packed(identity_words()), profile=PROFILE)

    def test_shared_expression_dag_stays_linear_with_duplicate_uses(self):
        p = core()
        operations, previous = [], "x"
        for i in range(64):
            name = f"d{i}"
            operations.append({"op": "int.add.wrap", "args": [previous, previous],
                "attrs": {}, "out": [{"name": name, "type": "u64"}]})
            previous = name
        p["functions"][0]["blocks"][0]["ops"] = operations
        result = self.checked(p, identity_words())
        self.assertLess(result.symbolic_nodes, 80)
        self.assertEqual(result.core_operations, 64)

    def test_decoder_retains_all_instruction_offsets_and_raw_words(self):
        words = binary_words(32, 0x9B0A7D29)
        decoded = decode_text(packed(words))
        self.assertEqual(tuple(x.word for x in decoded), words)
        self.assertEqual(tuple(x.offset for x in decoded), tuple(range(0, len(words) * 4, 4)))
        self.assertEqual([x.kind for x in decoded].count("mul"), 1)


    def test_shift_pair_rewrite_obeys_finite_64_bit_semantics(self):
        # Numeric samples check this implementation, not the universal claim.
        for count in (1, 8, 32, 56, 63):
            arena = _Arena()
            value = arena.input(0)
            result = arena.shift("lsr", arena.shift("lsl", value, count), count)
            for x in (0, 1, 255, 256, (1 << 32) - 1, 1 << 63, (1 << 64) - 1,
                      0xA5F10203040506C7):
                with self.subTest(count=count, x=x):
                    self.assertEqual(interpret(arena, result, [x]),
                        ((x << count) & ((1 << 64) - 1)) >> count)

    def test_modular_projection_rewrites_match_integer_boundary_calculation(self):
        for bits in (8, 32):
            for operation in ("add", "sub", "mul", "xor"):
                arena = _Arena()
                a, b = arena.input(0), arena.input(1)
                result = arena.project(arena.binary(operation, 64, a, b), bits)
                for x, y in ((0, 1), ((1 << 64) - 1, 3), (1 << 63, 1 << 32),
                             (0xA55AF00FF00F5AA5, 0xF0F00FF05555AAAA)):
                    expected = {"add": lambda: x + y, "sub": lambda: x - y,
                                "mul": lambda: x * y, "xor": lambda: x ^ y}[operation]()
                    with self.subTest(bits=bits, operation=operation, x=x, y=y):
                        self.assertEqual(interpret(arena, result, [x, y]),
                                         expected & ((1 << bits) - 1))

    def test_symbolic_expression_depth_budget_rejects_before_python_recursion(self):
        arena = _Arena(); x = arena.input(0); y = arena.input(1)
        with self.assertRaises(Arm64TextRejected):
            for _ in range(129):
                x = arena.binary("add", 64, x, y)


def interpret(arena, root, arguments):
    """Test-only integer interpreter for normalized terms, with no rewrites."""
    values = []
    for n in arena.nodes:
        operands = [values[i] for i in n.children]
        if n.op == "input":
            result = arguments[n.value]
        elif n.op == "const":
            result = n.value
        elif n.op in {"zext", "low"}:
            result = operands[0]
        elif n.op == "lsl":
            result = operands[0] << n.value
        elif n.op == "lsr":
            result = operands[0] >> n.value
        else:
            a, b = operands
            result = {"add": lambda: a + b, "sub": lambda: a - b,
                      "mul": lambda: a * b, "xor": lambda: a ^ b}[n.op]()
        values.append(result & ((1 << n.width) - 1))
    return values[root]


if __name__ == "__main__":
    unittest.main()
