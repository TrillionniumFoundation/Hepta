"""Source/metadata controls for v4; these are not native qualification evidence."""
from __future__ import annotations

from contextlib import redirect_stderr
from copy import deepcopy
from hashlib import sha256
import io
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hepta import hia_agent_worker as worker
from hepta import hia_native_helpers as helpers
from hepta import hia_core_json_intake_native as original
from hepta import hia_core_json_source_map_intake as positioned
from hepta import hia_core_json_decode_positions_native as decoder
from hepta import hia_json_source_positions_native as standalone
from hepta.hia_program import VerifiedProgram, verify_program
from hepta.hia_core_json_source_map import mapping_for_admitted_core
from hepta.hia_json_source_positions import SourcePositionsUnavailable, ReferenceJsonPositions
from tests.test_hia_core_json_arm64_composition import argv, V3_VALUES, synthetic_observation
from tests.test_hia_core_json_source_map import simple_program


def synthetic_positioned_observation():
    result, raw, canonical, ref, owners = synthetic_observation()
    owners['json_decode_identity'] = {'schema': decoder.SCHEMA, 'fixture': 'synthetic'}
    result['owner_binding'] = owners
    result['core_admission_observation']['owner_binding'] = deepcopy(owners)
    result['schema'] = original.POSITION_OBSERVATION_SCHEMA
    result['owner_profile'] = original.POSITION_PROFILE
    result['source_positions'] = {
        'schema': positioned.POSITION_BINDING_SCHEMA, 'stage': 'core_submitted_decode',
        'observation_scope': result['observation_scope'], 'invocation': result['invocation'],
        'raw_input_sha256': sha256(raw).hexdigest(), 'raw_input_bytes': len(raw),
        'canonical_core_sha256': sha256(canonical).hexdigest(), 'canonical_bytes': len(canonical),
        'arena_sha256': 'f' * 64, 'arena_bytes': 240, 'node_count': 2,
        'decoder_identity': deepcopy(owners['json_decode_identity']),
        'mapping_grants_admission': False,
    }
    return result, raw, canonical, ref, owners


def synthetic_live_intake():
    raw = ('\r\n' + json.dumps(simple_program(), indent=2) + '\r\n').encode()
    checked = verify_program(raw)
    ref = {'id': 'source-fixture', 'uri': 'fixture:source', 'sha256': sha256(raw).hexdigest()}
    observation, _, _, _, owners = synthetic_positioned_observation()
    binding = SimpleNamespace(profile=original.POSITION_PROFILE, _observation_scope='1' * 32,
        _json_intake=None, _last_admission=None, check=lambda: None,
        checkpoint=lambda: object(), identity=lambda: deepcopy(owners))
    intake = positioned.PositionedRawCoreArtifactIntake(binding, raw, ref, 'agent_program', 1)
    binding._json_intake = intake
    intake.canonical = checked.canonical_bytes
    intake.admission = {
        'schema': 'hepta.hia.core-admission-observation.v1',
        'observation_scope': intake.scope, 'invocation': 1,
        'canonical_core_sha256': checked.sha256, 'canonical_bytes': len(checked.canonical_bytes),
        'native_entry_completed': True, 'return_status': 0, 'owner_binding': deepcopy(owners)}
    binding.observation = lambda canonical, checkpoint: deepcopy(intake.admission)
    intake._submitted_positions = SimpleNamespace(wire=raw, _arena=b'x' * 152, _rows=((),))
    for index, stage in enumerate(original.STAGES):
        data = raw if index < 3 else checked.canonical_bytes
        intake.events.append({'stage': stage, 'owner_role': (
            'json_decode_identity', 'json_decode_identity', 'json_canonical_identity',
            'json_decode_identity', 'core_admission_identity')[index],
            'input_sha256': sha256(data).hexdigest(), 'input_bytes': len(data),
            'max_nodes': 262144 if index < 4 else None,
            'max_depth': (128 if index == 0 else 64) if index < 4 else None,
            'api_completed': True,
            'output_sha256': checked.sha256 if index == 2 else None,
            'output_bytes': len(checked.canonical_bytes) if index == 2 else None})
    intake.counts.update(json_decode_identity=3, json_canonical_identity=1, core_admission_identity=1)
    with intake.phase('core_verify'):
        intake.note_verified_program(checked)
    return intake, checked, raw


class CoreJsonPositionIntakeSourceTests(unittest.TestCase):
    def test_decoder_role_keeps_original_status_refusal_types_and_messages(self):
        from hepta.hia_json_decode_native import NativeJsonDecoder
        for status in (0xfffffffe, 0xfffffffc, 0xffffffff, 0xfffffffd, 0):
            observed = []
            for factory in (NativeJsonDecoder, decoder.NativeCoreJsonPositionDecoder):
                image = object.__new__(factory)
                calls = []
                def refused_entry(*arguments):
                    calls.append(arguments)
                    return status
                image._entry = refused_entry
                with self.assertRaises((ValueError, OverflowError, RuntimeError)) as failure:
                    image.arena(b'{}', max_nodes=8, max_depth=4)
                self.assertEqual(len(calls), 1)
                observed.append((type(failure.exception).__name__, str(failure.exception)))
            with self.subTest(status=status):
                self.assertEqual(observed[0], observed[1])

    def test_v4_is_a_distinct_explicit_six_owner_selection(self):
        values = (original.POSITION_PROFILE, *V3_VALUES[1:])
        with (patch.object(helpers, 'native_helpers_scope', side_effect=ValueError('fixed owner gate')) as selected,
              redirect_stderr(io.StringIO())):
            self.assertEqual(worker.main(argv(values)), 2)
        self.assertEqual(selected.call_args.kwargs['core_arm64_object_owner'], values)
        self.assertIsNone(selected.call_args.kwargs['arm64_object_owner'])

    def test_missing_v4_field_refuses_before_owner_construction(self):
        for index in range(len(V3_VALUES)):
            values = [original.POSITION_PROFILE, *V3_VALUES[1:]]
            values[index] = None
            with self.subTest(index=index), patch.object(helpers, 'native_helpers_scope') as selected:
                with redirect_stderr(io.StringIO()):
                    self.assertEqual(worker.main(argv(values)), 2)
                selected.assert_not_called()

    def test_decoder_uses_same_hia_source_but_distinct_schema_and_factory(self):
        self.assertEqual(decoder.SOURCE, standalone.SOURCE)
        self.assertNotEqual(decoder.SCHEMA, standalone.SCHEMA)
        self.assertNotEqual(decoder.NativeCoreJsonPositionDecoder, standalone.NativeJsonSourcePositions)
        self.assertEqual(decoder.MAX_DEPTH, 128)
        self.assertEqual(standalone.MAX_DEPTH, 64)

    def test_new_depth_does_not_change_standalone_gate(self):
        legacy = object.__new__(standalone.NativeJsonSourcePositions)
        with patch.object(standalone, '_native_position_arena', side_effect=AssertionError('native called')):
            with self.assertRaises(ValueError):
                legacy.arena(b'[]', max_nodes=4, max_depth=65)

    def test_v4_dispatch_passes_original_depth_without_promoting_core_limit(self):
        current = object.__new__(decoder.NativeCoreJsonPositionDecoder)
        for depth in (64, 128):
            with self.subTest(depth=depth), patch.object(decoder, '_native_position_arena', return_value=b'arena') as entry:
                self.assertEqual(current.arena(b'[]', max_nodes=262144, max_depth=depth), b'arena')
                self.assertEqual(entry.call_args.kwargs,
                                 {'max_nodes': 262144, 'max_depth': depth, 'depth_limit': 128})
        intake, checked, raw = synthetic_live_intake()
        with self.assertRaises(ValueError):
            intake._input(raw, 262144, 128, 'core_submitted_decode')

    def test_position_observation_requires_exact_new_profile(self):
        result, raw, canonical, ref, owners = synthetic_positioned_observation()
        self.assertIs(positioned.validate_positioned_json_intake_fields(result, raw, canonical, ref, owners), result)
        with self.assertRaises(ValueError):
            original.validate_json_intake_fields(result, raw, canonical, ref, owners)
        legacy = synthetic_observation()
        with self.assertRaises(ValueError):
            positioned.validate_positioned_json_intake_fields(*legacy)

    def test_position_observation_rejects_identity_and_bound_changes(self):
        result, raw, canonical, ref, owners = synthetic_positioned_observation()
        changes = {'schema': 'other', 'stage': 'edit_decode', 'observation_scope': '2' * 32,
            'invocation': True, 'raw_input_sha256': '0' * 64, 'raw_input_bytes': True,
            'canonical_core_sha256': '0' * 64, 'canonical_bytes': True,
            'arena_sha256': 'not-a-digest', 'arena_bytes': 151, 'node_count': True,
            'decoder_identity': {}, 'mapping_grants_admission': True}
        for key, value in changes.items():
            changed = deepcopy(result)
            changed['source_positions'][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                positioned.validate_positioned_json_intake_fields(changed, raw, canonical, ref, owners)
        changed = deepcopy(result)
        changed['source_positions']['unreviewed'] = True
        with self.assertRaises(ValueError):
            positioned.validate_positioned_json_intake_fields(changed, raw, canonical, ref, owners)

    def test_forged_verified_program_is_not_original_call_authority(self):
        intake, checked, raw = synthetic_live_intake()
        forged = VerifiedProgram(checked.canonical_bytes)
        with patch.object(intake, 'positions_for_raw', side_effect=AssertionError('positions requested')) as positions:
            with self.assertRaises(ValueError):
                intake.mapping_bytes(forged, raw, 'fixture')
            positions.assert_not_called()

    def test_another_scope_cannot_reuse_same_verified_object(self):
        first, checked, raw = synthetic_live_intake()
        second, _, _ = synthetic_live_intake()
        with self.assertRaises(ValueError):
            second.mapping_bytes(checked, raw, 'fixture')
        first.binding._json_intake = second
        with self.assertRaises(ValueError):
            first.mapping_bytes(checked, raw, 'fixture')

    def test_no_prior_success_survives_abort_or_finish_state(self):
        for action in ('abort', 'finished', 'closed'):
            intake, checked, raw = synthetic_live_intake()
            if action == 'abort':
                intake.abort()
                self.assertIsNone(intake._submitted_positions)
                self.assertIsNone(intake._verified_program)
            else:
                setattr(intake, action, True)
            with self.subTest(action=action), self.assertRaises(ValueError):
                intake.mapping_bytes(checked, raw, 'fixture')

    def test_same_call_mapping_is_immutable_metadata_not_raw_replay(self):
        intake, checked, raw = synthetic_live_intake()
        values = ReferenceJsonPositions(raw)
        with (patch.object(intake, 'positions_for_raw', return_value=values),
              patch('hepta.hia_program.verify_program', side_effect=AssertionError('Core replay')),
              patch('hepta.hia_json_source_positions.ReferenceJsonPositions', side_effect=AssertionError('raw replay'))):
            payload = intake.mapping_bytes(checked, raw, 'original.json')
        self.assertIs(type(payload), bytes)
        data = json.loads(payload)
        self.assertEqual(data['source_sha256'], sha256(raw).hexdigest())
        self.assertEqual(data['core_sha256'], checked.sha256)
        self.assertEqual(data['native_intake_positions']['observation_scope'], intake.scope)
        intake.abort()
        self.assertEqual(json.loads(payload), data)

    def test_changed_raw_or_missing_original_decode_refuses(self):
        intake, checked, raw = synthetic_live_intake()
        with self.assertRaises(SourcePositionsUnavailable):
            intake.positions_for_raw(raw + b' ')
        intake._submitted_positions = None
        with self.assertRaises(SourcePositionsUnavailable):
            intake.positions_for_raw(raw)

    def test_map_requires_all_original_stage_observations_before_publication(self):
        for change in ('extra_decode', 'wrong_order', 'incomplete'):
            intake, checked, raw = synthetic_live_intake()
            if change == 'extra_decode':
                intake.counts['json_decode_identity'] += 1
            elif change == 'wrong_order':
                intake.events[0], intake.events[1] = intake.events[1], intake.events[0]
            else:
                intake.events.pop()
            with self.subTest(change=change), self.assertRaises(ValueError):
                intake.mapping_bytes(checked, raw, 'fixture')

    def test_successful_finish_clears_the_arena_and_verified_object(self):
        intake, checked, raw = synthetic_live_intake()
        receipt = intake.finish(checked.canonical_bytes, primitive_document=True)
        self.assertEqual(receipt['owner_profile'], original.POSITION_PROFILE)
        self.assertIsNone(intake._submitted_positions)
        self.assertIsNone(intake._verified_program)
        with self.assertRaises(ValueError):
            intake.mapping_bytes(checked, raw, 'fixture')

    def test_closed_v3_or_v4_never_replays_in_host_mapper(self):
        checked = verify_program(simple_program())
        with (patch.object(helpers, 'core_json_arm64_composition_selected', return_value=True),
              patch.object(helpers, 'current_core_json_intake', return_value=None),
              patch('hepta.hia_program.verify_program', side_effect=AssertionError('Core replay'))):
            with self.assertRaises(SourcePositionsUnavailable):
                mapping_for_admitted_core(checked, checked.canonical_bytes, 'original.json')


if __name__ == '__main__':
    unittest.main()
