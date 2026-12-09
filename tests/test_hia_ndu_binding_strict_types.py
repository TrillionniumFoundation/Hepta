"""Execute the strict NDU response successor in actual native HIA.

The distributed HIA seeds derive the checked division backend, which compiles
both the checked binding source and its JSON decoder.  These are response-policy
and retained proof-binding controls, not a
whole-rank, cold-delivery, or release qualification.  The historical Python
numeric-equality oracle remains unchanged and is not this successor's oracle.
"""
from __future__ import annotations

import ctypes
from hashlib import sha256
import json
import mmap
import os
from pathlib import Path
import platform
import struct
import subprocess
import sys
import unittest

from hepta.hia_agent_assembly import render_assembly
from tools.build_hia_ndu_evaluator import _sealed
from tools.generate_hia_ndu_rank_binding import program


ROOT = Path(__file__).resolve().parents[1]
NATIVE = (sys.platform == "linux" and platform.machine().lower() in {"x86_64", "amd64"}
          and hasattr(os, "memfd_create"))
U64_MAX = (1 << 64) - 1
INVALID_FRAME = (1 << 32) - 3
SHORT_OUTPUT = (1 << 32) - 2
GUARD = b"\xdb" * 16
ERROR_MESSAGES = {
    1: "E_HIA_NDU: native evaluator response does not bind the exact request",
    2: "E_HIA_NDU: native evaluator returned a malformed digest",
    3: "E_HIA_NDU: native evaluator recommended an unavailable or unproved candidate",
    6: "E_HIA_NDU: native evaluator omitted its recommendation field",
    7: "E_HIA_NDU: native evaluator returned a malformed recommendation",
}


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode()


class BindingSourceTests(unittest.TestCase):
    def test_checked_hia_replays_complete_current_author(self):
        self.assertEqual((ROOT / "examples/hia_bootstrap/ndu_rank_binding.hepta").read_bytes(),
                         render_assembly(program()).encode())


@unittest.skipUnless(NATIVE, "Linux x86-64 and executable sealed memfds are required")
class StrictBindingNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        bootstrap = ROOT / "native/bootstrap/linux-x86_64"
        manifest = json.loads((bootstrap / "manifest.json").read_bytes())
        seeds = {}
        for name in ("hia-seed-assembly", "hia-seed-projector", "hia-seed-backend"):
            row = manifest["executables"][name]
            image = (bootstrap / row["path"]).read_bytes()
            if (len(image), sha256(image).hexdigest()) != (row["bytes"], row["sha256"]):
                raise AssertionError("distributed native seed identity differs: " + name)
            seeds[name] = _sealed(image)
            cls.addClassCleanup(os.close, seeds[name])

        def native(name, raw, *arguments):
            descriptor = seeds[name]
            result = subprocess.run(["/proc/self/fd/" + str(descriptor), *arguments],
                                    input=raw, capture_output=True, timeout=20,
                                    pass_fds=(descriptor,), env={"PATH": "", "LANG": "C"})
            if result.returncode != 0 or result.stderr or not result.stdout:
                raise AssertionError((name, result.returncode, result.stderr))
            return result.stdout

        def load_flat(flat):
            image = mmap.mmap(-1, len(flat), prot=mmap.PROT_READ | mmap.PROT_WRITE)
            cls.addClassCleanup(image.close)
            image.write(flat)
            address = ctypes.addressof(ctypes.c_char.from_buffer(image))
            libc = ctypes.CDLL(None, use_errno=True)
            libc.mprotect.argtypes = (ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int)
            if libc.mprotect(address, len(flat), mmap.PROT_READ | mmap.PROT_EXEC) != 0:
                raise OSError(ctypes.get_errno(), "NDU binding test executable mapping")
            signature = ctypes.CFUNCTYPE(ctypes.c_uint32,
                                        *([ctypes.c_void_p, ctypes.c_uint64] * 3))
            return signature(address)

        def compile_source(name, backend=None):
            source = (ROOT / "examples/hia_bootstrap" / (name + ".hepta")).read_bytes()
            core = native("hia-seed-assembly", source, "--agent-compact")
            wire = native("hia-seed-projector", b"[" + core + b',"f0",1]')
            if backend is None:
                return load_flat(native("hia-seed-backend", wire))
            request = ctypes.create_string_buffer(wire)
            output = ctypes.create_string_buffer(1 << 20)
            workspace = ctypes.create_string_buffer(1 << 20)
            count = backend(request, len(wire), output, len(output), workspace, len(workspace))
            if not 0 < count <= len(output) or request.raw[:len(wire)] != wire:
                raise AssertionError((name, "native division backend refused", count))
            return load_flat(output.raw[:count])

        division_backend = compile_source("seed_div_backend")
        cls.binding = compile_source("ndu_rank_binding", division_backend)
        cls.decoder = compile_source("ndu_rank_json", division_backend)

    def setUp(self):
        self.request = {
            "schema": "hepta.hia.ndu-request.v1",
            "objective_sha256": "1" * 64,
            "generation": 1,
            "candidates": [
                {"id": "abstain", "hard_violation": False},
                {"id": "proved", "hard_violation": False},
                {"id": "unproved", "hard_violation": True},
            ],
        }

    def response(self):
        return {
            "schema": "hepta.hia.ndu-native-response.v1",
            "upstream_commit": "d3c2d760eca5065fc966820379c35c6e8d56e855",
            "entry_point": "hepta.hia.ndu_evaluator.v1",
            "reference_entry_point": "codex_hepta_ndu::evaluate_candidates_with_policy",
            "authority": "ADVISORY_ONLY",
            "objective_sha256": self.request["objective_sha256"],
            "generation": self.request["generation"],
            "request_sha256": sha256(encode(self.request)).hexdigest(),
            "proves_program_safety": False,
            "global_optimality_established": False,
            "evaluation_digest_v2": "2" * 64,
            "evaluation_policy_digest": "3" * 64,
            "utility_profile_digest": "4" * 64,
            "advisory_recommendation": "abstain",
        }

    def arena(self, raw):
        source = ctypes.create_string_buffer(raw)
        sizing = ctypes.create_string_buffer(64)
        workspace = ctypes.create_string_buffer(128)
        self.assertEqual(type(self).decoder(source, len(raw), sizing, len(sizing),
                                            workspace, len(workspace)), 0)
        header = struct.unpack("<8s7Q", sizing.raw)
        self.assertEqual(header[0], b"HIANJS01")
        output = ctypes.create_string_buffer(header[4])
        workspace = ctypes.create_string_buffer(header[5])
        struct.pack_into("<QQ", workspace, 48, header[1], header[3])
        struct.pack_into("<QQ", workspace, 96, header[2], 1)
        self.assertEqual(type(self).decoder(source, len(raw), output, len(output),
                                            workspace, len(workspace)), 0)
        self.assertEqual(source.raw[:len(raw)], raw)
        return output.raw[:struct.unpack_from("<Q", output, 24)[0]]

    def response_frame(self, response=None, *, raw=None):
        request_raw = encode(self.request)
        if raw is None:
            raw = encode(self.response() if response is None else response)
        request_arena, response_arena = self.arena(request_raw), self.arena(raw)
        header = bytearray(256)
        header[:8] = b"HIANBD01"
        struct.pack_into("<6Q", header, 8, 1, len(request_raw), len(request_arena),
                         len(raw), len(response_arena), self.request["generation"])
        header[64:96] = sha256(request_raw).digest()
        return bytes(header) + request_raw + request_arena + raw + response_arena

    def invoke(self, frame, *, output_size=4096, expected_return=0):
        source = ctypes.create_string_buffer(frame)
        output = ctypes.create_string_buffer(output_size + 32)
        ctypes.memset(output, 0xdb, len(output))
        workspace = ctypes.create_string_buffer((4 << 20) + 32)
        ctypes.memset(workspace, 0xdb, 16)
        ctypes.memset(ctypes.addressof(workspace) + len(workspace) - 16, 0xdb, 16)
        result = type(self).binding(source, len(frame), ctypes.addressof(output) + 16,
                                    output_size, ctypes.addressof(workspace) + 16, 4 << 20)
        self.assertEqual(result, expected_return)
        self.assertEqual(source.raw[:len(frame)], frame)
        self.assertEqual(output.raw[:16] + output.raw[-16:], GUARD * 2)
        self.assertEqual(workspace.raw[:16] + workspace.raw[-16:], GUARD * 2)
        if expected_return != 0:
            self.assertEqual(output.raw, b"\xdb" * len(output))
            return None
        header = struct.unpack("<8s15Q", output.raw[16:144])
        self.assertEqual(header[0], b"HIANBDR1")
        self.assertEqual(header[5:], (0,) * 11)
        self.assertLessEqual(header[4], output_size - 128)
        error = json.loads(output.raw[144:144 + header[4]]) if header[4] else None
        return header[1:4], error

    def assert_response(self, response=None, *, raw=None, error=0):
        actual, envelope = self.invoke(self.response_frame(response, raw=raw))
        self.assertEqual(actual, (int(error != 0), int(error == 0), error))
        self.assertEqual(envelope, None if error == 0 else {
            "type": "OptimizationRejected", "message": ERROR_MESSAGES[error]})

    def test_exact_integer_generations_and_present_null_are_admitted(self):
        for generation in (1, 2, (1 << 32) - 1, 1 << 32, (1 << 53) - 1,
                           1 << 53, (1 << 53) + 1, (1 << 63) - 1, U64_MAX):
            self.request["generation"] = generation
            for recommendation in ("abstain", "proved", None):
                with self.subTest(generation=generation, recommendation=recommendation):
                    response = self.response()
                    response["advisory_recommendation"] = recommendation
                    self.assert_response(response)

    def test_boolean_and_noninteger_generation_types_are_rejected(self):
        for value in (True, False, None, "1", [], {}, 1.0, 0, 2, -1, U64_MAX + 1):
            with self.subTest(generation=value):
                response = self.response()
                response["generation"] = value
                self.assert_response(response, error=1)

    def test_equal_looking_fraction_and_exponent_generations_are_rejected(self):
        for generation, token in ((1, b"1.0"), (1, b"1e0"), (1, b"1E+0"),
                                  (1, b"0.1e1"), (1, b"1.00000000000000001"),
                                  (1 << 53, b"9007199254740992.0"),
                                  (1 << 53, b"9007199254740993.0"),
                                  (U64_MAX, b"18446744073709551615.0")):
            with self.subTest(generation=generation, token=token):
                self.request["generation"] = generation
                response = self.response()
                response["generation"] = "__TOKEN__"
                self.assert_response(raw=encode(response).replace(b'"__TOKEN__"', token), error=1)

    def test_only_literal_false_is_admitted_for_both_claims(self):
        for field in ("proves_program_safety", "global_optimality_established"):
            for token in (b"0", b"-0", b"0.0", b"-0.0", b"1e-9999", b"1e309",
                          b"true", b"null", b'"false"', b"[]", b"{}"):
                with self.subTest(field=field, token=token):
                    response = self.response()
                    response[field] = "__TOKEN__"
                    self.assert_response(raw=encode(response).replace(b'"__TOKEN__"', token), error=1)
            response = self.response()
            del response[field]
            self.assert_response(response, error=1)

    def test_recommendation_must_be_present_even_when_null_is_allowed(self):
        response = self.response()
        response["advisory_recommendation"] = None
        self.assert_response(response)
        del response["advisory_recommendation"]
        self.assert_response(response, error=6)

    def test_malformed_recommendations_are_domain_rejections(self):
        for value in ([], {}, ["abstain"], {"id": "abstain"}, True, False, 0, 1, 1.0):
            with self.subTest(recommendation=value):
                response = self.response()
                response["advisory_recommendation"] = value
                self.assert_response(response, error=7)

    def test_recommendation_still_requires_available_proved_candidate(self):
        for value in ("unproved", "missing", ""):
            with self.subTest(recommendation=value):
                response = self.response()
                response["advisory_recommendation"] = value
                self.assert_response(response, error=3)
        self.request["candidates"][0]["hard_violation"] = 0
        self.assert_response(error=3)

    def test_identity_and_digest_errors_keep_precedence(self):
        for field, expected in (("schema", 1), ("evaluation_digest_v2", 2),
                                ("evaluation_policy_digest", 2), ("utility_profile_digest", 2)):
            for recommendation in ([], {}, "unproved"):
                with self.subTest(field=field, recommendation=recommendation):
                    response = self.response()
                    response[field] = "bad"
                    response["advisory_recommendation"] = recommendation
                    self.assert_response(response, error=expected)
            response = self.response()
            response[field] = "bad"
            del response["advisory_recommendation"]
            self.assert_response(response, error=expected)

    def test_exact_request_binding_cannot_be_substituted(self):
        for field in ("upstream_commit", "entry_point", "reference_entry_point", "authority",
                      "objective_sha256", "request_sha256"):
            with self.subTest(field=field):
                response = self.response()
                response[field] = "0" * 64
                self.assert_response(response, error=1)

    def test_nonobject_response_is_rejected(self):
        for value in (None, True, 1, [], "response"):
            with self.subTest(response=value):
                self.assert_response(raw=encode(value), error=1)

    def test_retained_proof_binding_still_checks_exact_name_and_all_digests(self):
        name = b"calculate"
        expected = {
            "schema": "hepta.hia.translation-validation.v1",
            "profile": "hia.scalar-acyclic-bitvector-traps.v1",
            "status": "proved",
            "scope": "selected_public_scalar_function",
            "function": name.decode(),
            "before_sha256": "1" * 64,
            "after_sha256": "2" * 64,
            "before_input_sha256": "3" * 64,
            "after_input_sha256": "4" * 64,
        }

        def invoke_proof(proof, proved):
            raw = encode(proof)
            arena = self.arena(raw)
            header = bytearray(256)
            header[:8] = b"HIANBD01"
            struct.pack_into("<6Q", header, 8, 0, len(raw), len(arena), 0, 0, 0)
            struct.pack_into("<Q", header, 56, len(name))
            for index, field in enumerate(("before_sha256", "after_sha256",
                                           "before_input_sha256", "after_input_sha256")):
                header[64 + index * 32:96 + index * 32] = bytes.fromhex(expected[field])
            self.assertEqual(self.invoke(bytes(header) + name + raw + arena),
                             ((0, int(proved), 0), None))

        invoke_proof(expected, True)
        for field in expected:
            with self.subTest(field=field):
                invoke_proof(dict(expected, **{field: "changed"}), False)
                missing = dict(expected)
                del missing[field]
                invoke_proof(missing, False)

    def test_malformed_private_frames_do_not_publish_output(self):
        frame = self.response_frame()
        for offset, value in ((0, 0), (8, 2), (16, 0), (24, 0), (32, 0), (40, 0),
                              (48, 0), (56, 1), (96, 1), (192, 1), (248, 1)):
            with self.subTest(offset=offset):
                damaged = bytearray(frame)
                struct.pack_into("<Q", damaged, offset, value)
                self.invoke(bytes(damaged), expected_return=INVALID_FRAME)

    def test_short_outputs_do_not_publish_partial_acceptance_or_errors(self):
        self.invoke(self.response_frame(), output_size=127, expected_return=SHORT_OUTPUT)
        response = self.response()
        response["generation"] = True
        self.invoke(self.response_frame(response), output_size=128, expected_return=SHORT_OUTPUT)


if __name__ == "__main__":
    unittest.main()
