"""Closed development models for real Worker protocol installations."""
from hashlib import sha256
from pathlib import Path

from tools.hia_worker_protocols import protocol as selected_protocol


# Version-specific metadata recovered from the audited historical release.
# Development-time only; runtime selector and installed routing are unchanged.
from hepta.hia_core_lowering_selection import _json

MAGIC_V2 = int.from_bytes(b'HIALOW02', 'little')
POOL_MAGIC = int.from_bytes(b'HIALIT01', 'little')
ABI_SOURCE_V2 = 'docs/HIA_CORE_LOWERING_ABI_V2.json'
SCHEMA_V2 = 'hepta.hia.core-lowering-native.v2'
UNIT_SCHEMA_V2 = 'hepta.hia.core-lowering-unit-native.v2'
INPROCESS_SCHEMA_V2 = 'hepta.hia.native-continuation-inprocess.v2'
EXTENDED_HELPERS = (
    ('bounded-read', 'bounded_read', 'bounded-read', 'hepta.hia.bounded-read-native.v3'),
    ('json-pretty', 'json_pretty', 'json-pretty', 'hepta.hia.json-pretty-native.v1'),
    ('artifact-page-policy', 'artifact_page', 'artifact-page-policy', 'hepta.hia.artifact-page-native.v2'),
    ('json-wire', 'json_wire', 'json-wire', 'hepta.hia.json-wire-native.v1'),
)
AGENT_HELPERS = (
    ('agent-query', 'agent_query', 'agent-query', 'hepta.hia.agent-query-native.v1'),
    ('cli-inspect', 'cli_inspect', 'cli-inspect', 'hepta.hia.cli-inspect-native.v1'),
    ('agent-native-metadata', 'agent_native_metadata', 'agent-native-metadata', 'hepta.hia.agent-native-metadata.v2'),
    ('agent-json-wire', 'agent_json_wire', 'agent-json-wire', 'hepta.hia.agent-json-wire-native.v1'),
)


def append_helpers(result, helpers):
    for candidate, source, wire, schema in helpers:
        result['helpers'].append(dict(
            role=len(result['helpers']) + 1, name=candidate,
            source='examples/hia_bootstrap/' + source + '.hepta',
            image_path=wire + '.image.bin', schema=schema, installed=True))


_MODE_ARITIES_V2 = (
    ('_reject', 2), ('_words', 1), ('_bounds', 1), ('_normalize', 3),
    ('_prologue', 2), ('_Function.__init__', 4), ('_Function.allocate', 2),
    ('_Function.label', 2), ('_Function.block_label', 2),
    ('_Function.load', 4), ('_Function.store', 4), ('_Function.immediate', 4),
    ('_Function.copy', 3), ('_Function.fail_if', 2),
    ('_Function.compare_imm', 3), ('_Function.range_check', 4),
    ('_Function.narrow_result', 3), ('_Function.condition_value', 2),
    ('_Function.edge', 3), ('_Function.operation', 2),
    ('_Function.allocate_buffer', 4), ('_Function.range_guard', 4),
    ('_Function.bulk', 3), ('_Function.push_chain', 3),
    ('_Function.pop_chain', 3), ('_Function.drop_chain', 2),
    ('_Function.render', 1), ('_native_globals', 0),
    ('_Emitter.__init__', 6), ('_Emitter.ordered_blocks', 2),
    ('_Emitter.label', 2), ('_Emitter.function_symbol', 2),
    ('_Emitter.wrapper', 2), ('_Emitter.render', 1),
    ('_native_generator_0', 1), ('_native_generator_1', 1),
)
_GENERATOR_MODES = ('_native_generator_0', '_native_generator_1')


def checked_abi_v2(raw):
    value = _json(raw)
    if (type(value) is not dict or set(value) != {
            'schema', 'protocol_magic', 'pool_magic', 'packet_bytes',
            'workspace_bytes', 'output_bytes', 'pool_bytes', 'literal_count',
            'units', 'modes', 'generator_modes'}
            or value['schema'] != 'hepta.hia.core-lowering-abi.v2'
            or type(value['protocol_magic']) is not int or value['protocol_magic'] != MAGIC_V2
            or type(value['pool_magic']) is not int or value['pool_magic'] != POOL_MAGIC
            or type(value['packet_bytes']) is not int or value['packet_bytes'] != 128):
        raise ValueError('native Core lowering ABI identity differs')
    for name, minimum in (('workspace_bytes', 1024), ('output_bytes', 128),
                          ('pool_bytes', 16), ('literal_count', 3)):
        if type(value[name]) is not int or not minimum <= value[name] <= 1048576:
            raise ValueError('native Core lowering ABI extent differs: ' + name)
    units = value['units']
    if (type(units) is not list or not units
            or any(type(name) is not str or name != 'core_lowering_v2_' + format(i, '03d')
                   for i, name in enumerate(units))):
        raise ValueError('native Core lowering unit inventory differs')
    if (type(value['generator_modes']) is not list
            or value['generator_modes'] != list(_GENERATOR_MODES)):
        raise ValueError('native Core lowering generator mode inventory differs')
    expected_modes = {name: {'number': index, 'arity': arity}
                      for index, (name, arity) in enumerate(_MODE_ARITIES_V2, 1)}
    modes = value['modes']
    if (type(modes) is not dict or set(modes) != set(expected_modes)
            or any(type(row) is not dict or set(row) != {'number', 'arity'}
                   or type(row['number']) is not int or type(row['arity']) is not int
                   for row in modes.values()) or modes != expected_modes):
        raise ValueError('native Core lowering mode inventory differs')
    return value


def worker_model(root: Path, native_source_authority=None, *, protocol="03") -> dict:
    from tools.generate_hia_worker_manifest import model, current_model
    selected = selected_protocol(protocol)
    result = model(root) if protocol == "01" else current_model(root)
    if protocol == "03":
        from hepta.hia_agent_contract import CONTINUATION_BUILD_FILES
        append_helpers(result, AGENT_HELPERS)
        matches = [f for f in result["families"] if f["name"] == "core-lowering"]
        if len(matches) != 1:
            raise ValueError("default Worker requires exactly one Core lowering family")
        family = matches[0]
        raw = (root / ABI_SOURCE_V2).read_bytes()
        abi = checked_abi_v2(raw)
        names = ("core_lowering_v2_pool", *abi["units"])
        if len(names) != 40 or len(set(names)) != 40:
            raise ValueError("Core v2 must contain all 39 controls and its separate pool")
        family.update(
            abi_source=ABI_SOURCE_V2, abi_sha256=sha256(raw).hexdigest(),
            schema=SCHEMA_V2, unit_schema=UNIT_SCHEMA_V2, abi=abi,
            units=[dict(name=name, source="examples/hia_bootstrap/" + name + ".hepta",
                        image_path=name + ".image.bin", schema=UNIT_SCHEMA_V2)
                   for name in names],
            continuation_schema=INPROCESS_SCHEMA_V2,
            continuation_resources=list(CONTINUATION_BUILD_FILES + (
                'docs/HIA_CORE_CONTINUATION_ABI_V2.json',
                'examples/hia_bootstrap/continuation_policy_v2.hepta',
                'examples/hia_bootstrap/continuation_inprocess_packer_v2.hepta',
            )),
            continuation_runtime=list(result["continuation_runtime"]),
            continuation_policy="examples/hia_bootstrap/continuation_policy_v2.hepta",
            continuation_packer="examples/hia_bootstrap/continuation_inprocess_packer_v2.hepta",
            continuation_frontend="source_worker_continuation_pack_v2.hepta",
            continuation_pack_magic="HIACTPK2", implementation_label="native-core-lowering-v2",
        )
    ordinal = 1
    for family in result["families"]:
        for unit in family["units"]:
            unit["role"] = ordinal
            ordinal += 1
    if len(result["helpers"]) != selected.helper_count:
        raise ValueError("Worker helper domain differs from its explicit protocol")
    if len({h["name"] for h in result["helpers"]}) != len(result["helpers"]):
        raise ValueError("Worker helper roles are not unique")
    if native_source_authority is not None:
        from tools.hia_native_worker_source_authority import native_model
        result = native_model(result, native_source_authority)
    return result
