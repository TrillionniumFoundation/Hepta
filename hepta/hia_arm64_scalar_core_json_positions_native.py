"""Explicit v4 object production with the same six-owner position decoder.

Public dict inputs still imply no earlier raw intake. Target limits and native
packet/lowerer/container execution are the existing finite scalar pipeline.
"""
from __future__ import annotations

from hashlib import sha256
import json

from .hia_core_json_intake_native import POSITION_PROFILE as PROFILE
from .hia_core_json_source_map_intake import validate_positioned_json_intake_fields
from .hia_arm64_scalar_core_json_native import _core_json_profile, _selection, _emit
from .hia_arm64_scalar_core_native import validate_retained_core_admission, _source_snapshot
from .hia_arm64_scalar_native_lowering import _destination, _publish_native_scalar_object
from .hia_native_helpers import require_no_raw_core_intake, require_core_arm64_composition
from .hia_program import verify_program

BUILD_SCHEMA = 'hepta.hia.arm64-scalar-native-lowering-object-build.v4'


def arm64_scalar_core_json_positions_native_profile(target):
    return _core_json_profile(target, PROFILE)


def validate_retained_positioned_json_intake(observation, raw, canonical, artifact_ref, owners):
    validate_positioned_json_intake_fields(observation, raw, canonical, artifact_ref, owners)
    validate_retained_core_admission(observation['core_admission_observation'], canonical, owners)
    return observation


def emit_arm64_scalar_object_with_native_core_json_positions(
        program, *, target, lowering_manifest, lowering_manifest_sha256,
        container_manifest, container_manifest_sha256,
        core_admission_manifest, core_admission_manifest_sha256,
        json_decode_manifest, json_decode_manifest_sha256,
        json_canonical_manifest, json_canonical_manifest_sha256,
        packet_manifest, packet_manifest_sha256,
        machine_plan=None, foreign_buffer_exports=()):
    return _emit(program, target=target, lowering_manifest=lowering_manifest,
        lowering_manifest_sha256=lowering_manifest_sha256,
        container_manifest=container_manifest, container_manifest_sha256=container_manifest_sha256,
        core_admission_manifest=core_admission_manifest,
        core_admission_manifest_sha256=core_admission_manifest_sha256,
        json_decode_manifest=json_decode_manifest, json_decode_manifest_sha256=json_decode_manifest_sha256,
        json_canonical_manifest=json_canonical_manifest, json_canonical_manifest_sha256=json_canonical_manifest_sha256,
        packet_manifest=packet_manifest, packet_manifest_sha256=packet_manifest_sha256,
        machine_plan=machine_plan, foreign_buffer_exports=foreign_buffer_exports,
        owner_profile=PROFILE)[0]


def build_arm64_scalar_object_with_native_core_json_positions(
        document, output, *, target, lowering_manifest, lowering_manifest_sha256,
        container_manifest, container_manifest_sha256,
        core_admission_manifest, core_admission_manifest_sha256,
        json_decode_manifest, json_decode_manifest_sha256,
        json_canonical_manifest, json_canonical_manifest_sha256,
        packet_manifest, packet_manifest_sha256):
    profile = arm64_scalar_core_json_positions_native_profile(target)
    require_no_raw_core_intake()
    require_core_arm64_composition(_selection(
        lowering_manifest, lowering_manifest_sha256, container_manifest, container_manifest_sha256,
        core_admission_manifest, core_admission_manifest_sha256,
        json_decode_manifest, json_decode_manifest_sha256,
        json_canonical_manifest, json_canonical_manifest_sha256,
        packet_manifest, packet_manifest_sha256, owner_profile=PROFILE))
    destination = _destination(output)
    image, selections = _emit(verify_program(document), target=target,
        lowering_manifest=lowering_manifest, lowering_manifest_sha256=lowering_manifest_sha256,
        container_manifest=container_manifest, container_manifest_sha256=container_manifest_sha256,
        core_admission_manifest=core_admission_manifest,
        core_admission_manifest_sha256=core_admission_manifest_sha256,
        json_decode_manifest=json_decode_manifest, json_decode_manifest_sha256=json_decode_manifest_sha256,
        json_canonical_manifest=json_canonical_manifest, json_canonical_manifest_sha256=json_canonical_manifest_sha256,
        packet_manifest=packet_manifest, packet_manifest_sha256=packet_manifest_sha256,
        machine_plan=None, foreign_buffer_exports=(), owner_profile=PROFILE)
    receipt = _publish_native_scalar_object(image, selections, destination, _source_snapshot)
    return {
        'schema': BUILD_SCHEMA, 'ok': True,
        'status': 'native_core_json_selected_arm64_scalar_object_published', **profile,
        'output': str(destination), 'artifact_sha256': image.sha256,
        'artifact_bytes': len(image.object_bytes), 'text_sha256': sha256(image.text_bytes).hexdigest(),
        'text_bytes': len(image.text_bytes), 'core_sha256': image.core_sha256,
        'input_sha256': image.input_sha256, 'source_snapshot_sha256': image.source_snapshot_sha256,
        'source_files_stable': True, 'core_admission_identity': dict(image.core_admission_identity),
        'json_decode_identity': dict(image.json_decode_identity),
        'json_canonical_identity': dict(image.json_canonical_identity),
        'packet_identity': dict(image.packet_identity), 'packet_input_core_sha256': image.core_sha256,
        'packet_input_bytes': image.packet_input_bytes,
        'packet_sha256': sha256(image.lowering_packet_bytes).hexdigest(),
        'packet_bytes': len(image.lowering_packet_bytes),
        'lowering_identity': dict(image.lowering_identity), 'container_identity': dict(image.container_identity),
        'core_admission_observation': json.loads(image.core_admission_observation),
        'native_owners_share_compiler_sha256': True,
        'compiler_sha256': dict(image.core_admission_identity)['compiler_sha256'],
        'exports': list(image.exports), 'frame_bytes': image.frame_bytes,
        'publication_receipt': receipt,
    }
