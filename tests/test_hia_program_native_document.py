"""Local document reuse preserves complete original emitter results.

These tests emit and inspect object bytes as data. They do not load or execute
an image, invoke a linker, run a VM, or qualify a selected native decoder.
The two frozen callables below are literal source from Hepta commit
1f2508052d714de26cf4b412f06d2ac513625aa6. Their old private emit body and old
scalar property run against the same current unchanged backend dependencies;
this compares behavior, not the historical implementation identity digest.
"""
from dataclasses import replace
import json
import os
import unittest
from unittest.mock import patch

from hepta import hia_native_helpers as helpers
from hepta import hia_program as core
from hepta import hia_program_native as native
from tests.hia_owned_manifest_environment import owned_manifest_environment

_ORIGINAL_EMIT_SOURCE = 'def _emit_program_machine_with_encoding(program, *, target=TARGET, machine_plan=None, foreign_buffer_exports=()):\n    """Recheck immutable Core and emit deterministic native object bytes."""\n    from .hia_program import VerifiedProgram, verify_program\n    before = _implementation_hash()\n    if not isinstance(program, VerifiedProgram):\n        _reject("an immutable VerifiedProgram from verify_program is required")\n    checked = verify_program(program)\n    if (checked.canonical_bytes != program.canonical_bytes\n            or checked.input_sha256 != program.input_sha256):\n        _reject("verified program identity changed", "E_HIA_PROGRAM_ORIGIN")\n    from .hia_native_byte_abi import normalize_exports, PROFILE as BYTE_PROFILE\n    byte_exports = normalize_exports(foreign_buffer_exports, checked)\n    plan = None if machine_plan is None else validate_block_layout_plan(checked, machine_plan)\n    plan_hash = None if plan is None else sha256(json.dumps(\n        plan, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()\n    emitter = _Emitter(checked.as_dict(), checked.scalar_entrypoints,\n                       None if plan is None else plan["block_order"], byte_exports, plan)\n    text, obj = emitter.render()\n    if len(obj) > MAX_ARTIFACT_BYTES:\n        _reject("object exceeds artifact byte budget", "E_HIA_PROGRAM_LIMIT")\n    exports = tuple(sorted(emitter.exports))\n    _inspect_object(obj, exports)\n    if _implementation_hash() != before:\n        _reject("verifier/emitter changed during generation", "E_HIA_PROGRAM_STALE")\n    return HIAProgramMachine(obj, text, sha256(obj).hexdigest(), checked.sha256,\n                             before, exports, BYTE_PROFILE if byte_exports else PROFILE, target, checked.input_sha256,\n                             tuple(emitter.frames), plan_hash, byte_exports)\n'
_ORIGINAL_PROPERTY_SOURCE = '@property\ndef scalar_entrypoints(self):\n    # A nominal aggregate erased into scalar slots is still not a scalar\n    # public signature.  Generated protocol helpers are internal too.\n    document = self.as_dict()\n    if "exports" in document:\n        return frozenset(document["exports"])\n    return frozenset(fn["name"] for fn in document["functions"]\n                     if all(type(p["type"]) is str and p["type"] in SCALARS for p in fn["params"])\n                     and all(type(t) is str and t in SCALARS for t in fn["returns"]))\n'


def _original_emit(program, **kwargs):
    # Copy module globals, never the process environment. Frozen source is
    # compiled into test-local functions; there is no dynamic project loader.
    namespace = dict(vars(native))
    exec(compile(_ORIGINAL_EMIT_SOURCE, '<original-c631-emitter>', 'exec'), namespace)
    property_namespace = {'SCALARS': core.SCALARS}
    exec(compile(_ORIGINAL_PROPERTY_SOURCE, '<original-c631-property>', 'exec'), property_namespace)
    with patch.object(native, '_emit_program_machine_with_encoding',
                      namespace['_emit_program_machine_with_encoding']), \
            patch.object(core.VerifiedProgram, 'scalar_entrypoints',
                         property_namespace['scalar_entrypoints']):
        return native.emit_program_machine(program, **kwargs)


def _scalar_document():
    parameters = [{'name': 'x', 'type': 'u64'}]
    return {
        'schema': 'hepta.hia.program.v1', 'module': 'document_reuse',
        'functions': [{
            'name': 'answer', 'params': parameters, 'returns': ['u64'],
            'effects': [], 'entry': 'entry', 'blocks': [{
                'id': 'entry', 'params': parameters, 'ops': [
                    {'op': 'const', 'args': [], 'out': [{'name': 'delta', 'type': 'u64'}],
                     'attrs': {'value': 7}},
                    {'op': 'int.add.wrap', 'args': ['x', 'delta'],
                     'out': [{'name': 'result', 'type': 'u64'}], 'attrs': {}},
                ], 'term': {'op': 'ret', 'values': ['result']},
            }],
        }],
    }


def _borrowed_document():
    parameters = [{'name': 'input', 'type': 'readbuf'}, {'name': 'status', 'type': 'u32'}]
    return {
        'schema': 'hepta.hia.program.v8', 'module': 'document_reuse_borrowed',
        'functions': [{
            'name': 'echo_status', 'params': parameters, 'returns': ['u32'],
            'effects': [], 'entry': 'entry', 'blocks': [{
                'id': 'entry', 'params': parameters, 'ops': [],
                'term': {'op': 'ret', 'values': ['status']},
            }],
        }],
    }


class _PropertyProbe:
    def __init__(self, value=None, error=None):
        self.value = value
        self.error = error
        self.reads = 0

    @property
    def scalar_entrypoints(self):
        self.reads += 1
        if self.error is not None:
            raise self.error
        return self.value


class DocumentReuseSourceTests(unittest.TestCase):
    def setUp(self):
        # The ordinary source gate must not accidentally become an admitted
        # decoder execution gate. The selected-path cases below use only
        # property probes and never supply an image or an admission receipt.
        self.assertIsNone(helpers._CORE_ARM64_BINDING)
        self.assertFalse(os.environ.get('HEPTA_HIA_JSON_DECODE_MANIFEST'))

    def test_public_property_keeps_full_projection_and_a_fresh_decode_per_access(self):
        functions = [
            {'name': 'scalar', 'params': [{'type': 'u64'}], 'returns': ['u64']},
            {'name': 'resource', 'params': [{'type': 'readbuf'}], 'returns': ['u32']},
            {'name': 'nominal', 'params': [{'type': {'record': 'Point'}}], 'returns': ['u64']},
            {'name': 'nominal_result', 'params': [], 'returns': [{'record': 'Point'}]},
        ]
        cases = [
            ({'functions': functions}, frozenset({'scalar'})),
            ({'functions': functions, 'exports': []}, frozenset()),
            ({'functions': functions, 'exports': ['nominal']}, frozenset({'nominal'})),
        ]
        # This property is a projection, not an admission API. Even the
        # deliberately unverified constructor inputs retain their old result.
        for document, expected in cases:
            with self.subTest(document=document):
                program = core.VerifiedProgram(json.dumps(
                    document, sort_keys=True, separators=(',', ':')).encode())
                with patch.object(core, 'decode_internal_canonical',
                                  wraps=core.decode_internal_canonical) as decode:
                    self.assertEqual(program.scalar_entrypoints, expected)
                    self.assertEqual(program.scalar_entrypoints, expected)
                self.assertEqual(decode.call_count, 2)

    def test_full_object_and_metadata_match_the_original_with_one_fewer_local_decode(self):
        explicit = _scalar_document()
        explicit['exports'] = ['answer']
        cases = [
            ('implicit-scalar', _scalar_document(), {}),
            ('explicit-scalar', explicit, {}),
            ('borrowed', _borrowed_document(),
             {'foreign_buffer_exports': (('echo_status', 4096),)}),
        ]
        for name, document, options in cases:
            with self.subTest(name=name):
                program = core.verify_program(document)
                with patch.object(core, 'decode_internal_canonical',
                                  wraps=core.decode_internal_canonical) as before_decode:
                    expected = _original_emit(program, **options)
                with patch.object(core, 'decode_internal_canonical',
                                  wraps=core.decode_internal_canonical) as after_decode:
                    actual = native.emit_program_machine(program, **options)
                self.assertEqual(actual, expected)
                self.assertTrue(actual.object_bytes.startswith(b'\x7fELF'))
                self.assertEqual(before_decode.call_count, after_decode.call_count + 1)

    def test_original_rejections_and_precedence_are_unchanged(self):
        program = core.verify_program(_scalar_document())
        no_exports = _scalar_document()
        no_exports['exports'] = []
        cases = [
            ('constructor', object(), {}),
            ('forged-before-byte-and-plan', replace(program, canonical_bytes=b'{}'),
             {'foreign_buffer_exports': [], 'machine_plan': {}}),
            ('byte-before-plan', program,
             {'foreign_buffer_exports': [], 'machine_plan': {}}),
            ('plan', program, {'machine_plan': {}}),
            ('empty-explicit-entrypoints', core.verify_program(no_exports), {}),
        ]
        for name, value, options in cases:
            with self.subTest(name=name):
                with self.assertRaises(ValueError) as before:
                    _original_emit(value, **options)
                with self.assertRaises(ValueError) as after:
                    native.emit_program_machine(value, **options)
                self.assertIs(type(after.exception), type(before.exception))
                self.assertEqual(str(after.exception), str(before.exception))

    def test_any_core_binding_preserves_the_public_property_and_its_late_refusal(self):
        # Non-None is intentional: a non-JSON/broken binding must not be
        # pre-probed or treated as permission to skip the original property.
        for binding in (object(), {'profile': 'not-json'}):
            with self.subTest(binding=type(binding).__name__), \
                    patch.object(helpers, '_CORE_ARM64_BINDING', binding), \
                    patch.object(core, '_scalar_entrypoints_from_document',
                                 side_effect=AssertionError('selected owner was bypassed')):
                probe = _PropertyProbe(frozenset({'selected'}))
                self.assertEqual(native._emission_scalar_entrypoints(probe, {}), probe.value)
                self.assertEqual(probe.reads, 1)
                error = ValueError('original late decoder refusal')
                refused = _PropertyProbe(error=error)
                with self.assertRaises(ValueError) as raised:
                    native._emission_scalar_entrypoints(refused, {})
                self.assertIs(raised.exception, error)
                self.assertEqual(refused.reads, 1)

    def test_explicit_decoder_selector_preserves_property_and_late_refusal(self):
        with owned_manifest_environment(os.environ, {
                'HEPTA_HIA_JSON_DECODE_MANIFEST': '/missing/selection-only-test.json'}), \
                patch.object(core, '_scalar_entrypoints_from_document',
                             side_effect=AssertionError('selected decoder was bypassed')):
            probe = _PropertyProbe(frozenset({'selected'}))
            self.assertEqual(native._emission_scalar_entrypoints(probe, {}), probe.value)
            self.assertEqual(probe.reads, 1)
            error = ValueError('original manifest decoder refusal')
            refused = _PropertyProbe(error=error)
            with self.assertRaises(ValueError) as raised:
                native._emission_scalar_entrypoints(refused, {})
            self.assertIs(raised.exception, error)
            self.assertEqual(refused.reads, 1)

    def test_empty_selector_uses_only_the_already_decoded_local_document(self):
        probe = _PropertyProbe(error=AssertionError('unselected duplicate decode'))
        with owned_manifest_environment(os.environ, {'HEPTA_HIA_JSON_DECODE_MANIFEST': ''}):
            self.assertEqual(native._emission_scalar_entrypoints(
                probe, {'exports': ['local'], 'functions': []}), frozenset({'local'}))
        self.assertEqual(probe.reads, 0)


if __name__ == '__main__':
    unittest.main()
