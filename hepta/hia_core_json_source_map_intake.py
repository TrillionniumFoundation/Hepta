"""Same-call source positions for the explicit six-owner v4 composition.

The original five stages, limits and semantic entry remain mandatory. A map
uses the arena returned by the original Core decode; it does not reparse raw
JSON, remap an image, reuse a prior success or treat VerifiedProgram as authority.
"""
from __future__ import annotations

from hashlib import sha256

from .hia_core_json_intake_native import (
    RawCoreArtifactIntake, POSITION_PROFILE, POSITION_OBSERVATION_SCHEMA,
    MAX_BYTES, MAX_NODES, _copy, _digest, _validate_json_intake_fields, _wire,
)

POSITION_BINDING_SCHEMA = 'hepta.hia.core-json-intake-positions.v1'


class PositionedRawCoreArtifactIntake(RawCoreArtifactIntake):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._submitted_positions = None
        self._verified_program = None

    def check(self):
        self.binding.check()
        if (self.closed or self.binding._json_intake is not self
                or self.binding.profile != POSITION_PROFILE):
            raise ValueError('positioned Core intake does not belong to this active composition')

    def decode_submitted(self, text, *, max_nodes, max_depth,
                         object_pairs_hook=None, parse_int=None):
        if self.active_phase not in ('edit_decode', 'core_verify'):
            raise ValueError('submitted JSON decode is outside its raw Core phase')
        stage = 'edit_decode' if self.active_phase == 'edit_decode' else 'core_submitted_decode'
        wire = text.encode('utf-8')
        event = self._input(wire, max_nodes, max_depth, stage)
        self._submitted_positions = None
        self._verified_program = None
        if wire != self.raw:
            raise ValueError('positioned Core decode differs from its original raw input')
        try:
            positioned = self.binding.json_image('json_decode').decode_positioned(
                wire, max_nodes=max_nodes, max_depth=max_depth,
                object_pairs_hook=object_pairs_hook, parse_int=parse_int)
        except BaseException:
            self.failed = True
            raise
        if stage == 'core_submitted_decode':
            self._submitted_positions = positioned
        self._record(event, 'json_decode_identity')
        return positioned.value

    def note_verified_program(self, checked):
        """Called only where verify_program returns its actual native admission."""
        from .hia_program import VerifiedProgram
        self.check()
        if (self.failed or self.finished or self.active_phase != 'core_verify'
                or self._verified_program is not None
                or type(checked) is not VerifiedProgram or checked.structured_bytes is not None
                or checked.canonical_bytes != self.canonical
                or self._submitted_positions is None
                or self.binding.observation(checked.canonical_bytes, self.checkpoint) != self.admission):
            raise ValueError('source positions require the original same-call verified program')
        self._verified_program = checked

    def positions_for_raw(self, raw):
        """Detached arena data for diagnostics during the original intake only."""
        from .hia_json_source_positions import SourcePositionsUnavailable
        from .hia_json_source_positions_native import PositionedJson
        self.check()
        if (self.failed or self.finished or type(raw) is not bytes or raw != self.raw
                or self._submitted_positions is None
                or self._submitted_positions.wire != self.raw):
            raise SourcePositionsUnavailable('no completed same-call Core decode positions')
        # A fresh foreign object view prevents callers from mutating the retained
        # value tree. This is arena relocation/materialization, never JSON parsing.
        return PositionedJson(self._submitted_positions._arena, self.raw)

    def _position_binding(self):
        positioned = self._submitted_positions
        if positioned is None or self.canonical is None:
            raise ValueError('original Core position arena is unavailable')
        return {
            'schema': POSITION_BINDING_SCHEMA,
            'stage': 'core_submitted_decode',
            'observation_scope': self.scope, 'invocation': self.invocation,
            'raw_input_sha256': sha256(self.raw).hexdigest(), 'raw_input_bytes': len(self.raw),
            'canonical_core_sha256': sha256(self.canonical).hexdigest(),
            'canonical_bytes': len(self.canonical),
            'arena_sha256': sha256(positioned._arena).hexdigest(),
            'arena_bytes': len(positioned._arena), 'node_count': len(positioned._rows),
            'decoder_identity': self.owners['json_decode_identity'],
            'mapping_grants_admission': False,
        }

    def mapping_bytes(self, checked, raw, source_name):
        """Copy an immutable publication payload while every owner is live."""
        from .hia_program import VerifiedProgram
        self.check()
        if (self.failed or self.finished or self.active_phase is not None
                or type(checked) is not VerifiedProgram
                or checked is not self._verified_program
                or checked.canonical_bytes != self.canonical
                or self.binding.observation(checked.canonical_bytes, self.checkpoint) != self.admission):
            raise ValueError('source mapping requires this intake\'s actual admitted program')
        observation = self._complete_observation(checked.canonical_bytes)
        from .hia_core_json_source_map import _map_from_positions
        mapping = _map_from_positions(checked, raw, source_name, self.positions_for_raw(raw))
        mapping['native_intake_positions'] = observation['source_positions']
        payload = _wire(mapping)
        self.check()
        return payload

    def complete_mapping_bytes(self, checked, raw, source_name):
        """Complete metadata from this live original arena, without raw replay."""
        from .hia_program import VerifiedProgram
        self.check()
        if (self.failed or self.finished or self.active_phase is not None
                or type(checked) is not VerifiedProgram
                or checked is not self._verified_program
                or checked.canonical_bytes != self.canonical
                or self.binding.observation(checked.canonical_bytes, self.checkpoint) != self.admission):
            raise ValueError("complete source mapping requires this intake's actual admitted program")
        observation = self._complete_observation(checked.canonical_bytes)
        from .hia_context_source_map import _primitive_map_from_positions
        mapping = _primitive_map_from_positions(
            checked, raw, source_name, self.positions_for_raw(raw), {
                "kind": "same-call-v4-native-position-arena",
                "native_intake_positions": observation["source_positions"],
                "additional_native_owner": False, "raw_replay": False,
            })
        payload = _wire(mapping)
        self.check()
        return payload

    def finish(self, canonical, *, primitive_document):
        self.check()
        if self.finished or self.failed or self.active_phase is not None:
            raise ValueError('raw Core intake is not a fresh completed call')
        if type(primitive_document) is not bool:
            raise ValueError('primitive Core classification is required')
        if not primitive_document:
            self.finished = True
            self._submitted_positions = None
            self._verified_program = None
            return None
        observation = self._complete_observation(canonical)
        self.finished = True
        # Only immutable publication bytes and detached observation metadata may
        # leave the intake. Do not leave a reusable program/arena lookup behind.
        self._submitted_positions = None
        self._verified_program = None
        return _copy(observation)

    def _complete_observation(self, canonical):
        self.check()
        if (self.overflow or canonical != self.canonical
                or self._verified_program is None
                or self._verified_program.canonical_bytes != canonical):
            raise ValueError('positioned Core canonical chain is incomplete')
        admission = self.binding.observation(canonical, self.checkpoint)
        if admission != self.admission:
            raise ValueError('raw Core intake lost its same-call semantic entry')
        observation = {
            'schema': POSITION_OBSERVATION_SCHEMA, 'owner_profile': POSITION_PROFILE,
            'observation_scope': self.scope, 'invocation': self.invocation,
            'caller_kind': self.caller, 'original_artifact_reference': self.artifact_ref,
            'raw_input_sha256': sha256(self.raw).hexdigest(), 'raw_input_bytes': len(self.raw),
            'canonical_core_sha256': sha256(canonical).hexdigest(), 'canonical_bytes': len(canonical),
            'stages': self.events, 'completed_owner_calls_by_role': self.counts,
            'core_admission_observation': admission, 'owner_binding': self.owners,
            'source_positions': self._position_binding(),
        }
        validate_positioned_json_intake_fields(observation, self.raw, canonical,
                                              self.artifact_ref, self.binding.identity())
        return observation

    def abort(self):
        super().abort()
        self._submitted_positions = None
        self._verified_program = None


def validate_positioned_json_intake_fields(observation, raw, canonical, artifact_ref, owners):
    if type(observation) is not dict or 'source_positions' not in observation:
        raise ValueError('positioned intake requires its original arena observation')
    original = {key: value for key, value in observation.items() if key != 'source_positions'}
    _validate_json_intake_fields(original, raw, canonical, artifact_ref, owners,
                                profile=POSITION_PROFILE, schema=POSITION_OBSERVATION_SCHEMA)
    positioned = observation['source_positions']
    from .hia_core_json_decode_positions_native import SCHEMA
    expected = {
        'schema': POSITION_BINDING_SCHEMA, 'stage': 'core_submitted_decode',
        'observation_scope': observation['observation_scope'],
        'invocation': observation['invocation'],
        'raw_input_sha256': sha256(raw).hexdigest(), 'raw_input_bytes': len(raw),
        'canonical_core_sha256': sha256(canonical).hexdigest(), 'canonical_bytes': len(canonical),
        'decoder_identity': owners['json_decode_identity'], 'mapping_grants_admission': False,
    }
    if (type(positioned) is not dict
            or type(owners['json_decode_identity']) is not dict
            or owners['json_decode_identity'].get('schema') != SCHEMA
            or set(positioned) != {*expected, 'arena_sha256', 'arena_bytes', 'node_count'}
            or any(positioned[key] != value for key, value in expected.items())
            or positioned['mapping_grants_admission'] is not False
            or not _digest(positioned['arena_sha256'])
            or type(positioned['node_count']) is not int
            or not 1 <= positioned['node_count'] <= MAX_NODES
            or type(positioned['arena_bytes']) is not int
            or not 64 + 88 * positioned['node_count'] <= positioned['arena_bytes'] <= 64 + 88 * MAX_NODES + MAX_BYTES
            or any(type(positioned[key]) is not int for key in
                   ('invocation', 'raw_input_bytes', 'canonical_bytes'))):
        raise ValueError('source-position observation differs from its original intake')
    return observation
