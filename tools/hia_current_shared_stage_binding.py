"""Compose observed shared stages with every retained release layer.

Only observed identity literals change. Original Graph validation checks each
typed consumer, and the complete predecessor graphs remain recoverable.
"""
from __future__ import annotations

import argparse
import importlib
import json
from pathlib import Path
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_current_compiler_source_successor as compiler
from tools import hia_current_release_toolchain_binding as previous
from tools import hia_current_public_proof_binding as proof
from tools import hia_current_generation_sidecar_binding as sidecar
from tools import hia_current_ndu_compiler_binding as ndu
from tools import hia_current_llvm_component_identity as component
from tools import hia_current_llvm_public_component_layout as layout
from tools import qualify_hia_current_shared_source_stages as observer

SELF = 'tools/hia_current_shared_stage_binding.py'
PROFILE = 'docs/HIA_CURRENT_SHARED_STAGE_BINDING_V1.json'
PROFILE_PIN = {'bytes': 44512, 'sha256': 'de6a9c01fc1914252735387de160b50577b9e18b3b6a57f6104eb63535166144'}
PROFILE_NAME = 'current-compiler-shared-stages-v102'
OBSERVATION = 'docs/HIA_CURRENT_SHARED_STAGES_NATIVE_V1.json'
OBSERVATION_PIN = {'bytes': 1257286, 'sha256': '704556818083e9266623b7d40d0a36850bfb39b9a6c3ae579bf88c311197d9e9'}
BASE = '533563a0e8906a9d329d1a602154eecf41d2ccfa'
BASE_TREE = 'e345ec2d0f9d640eb35ebc47d78b994c3477d4d9'
STAGES = ('llvm_public', 'generation_prepare')
PATHS = tuple(previous.graph_path(stage) for stage in STAGES)
FALSE_CLAIMS = ('historical_qualification_transferred', 'whole_cold_qualified',
    'whole_release_qualified', 'whole_native_delivery_qualified',
    'native_dag_qualified', 'installed_release_qualified',
    'whole_program_retirement', 'semantic_groups_rerun', 'worker_qualified')
EXECUTED_SOURCE = Path(__file__).read_bytes()
pin, canonical, require = proof.pin, proof.canonical, observer.require


def read(name):
    return compiler._read(ROOT / name)[0]


def template(raw):
    result, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$', b'PROFILE_PIN = None', raw)
    require(count == 1, 'one shared stage profile declaration required')
    return result


def original_graph(raw, stage):
    require(stage in STAGES, 'unregistered shared stage')
    compiler._verify_module(observer, read(observer.SELF))
    _, namespace = observer.original_namespace(ROOT, 0, {})
    count, comparisons, _ = observer.SHAPES[stage]
    namespace['PINS'] = {stage: (len(raw), pin(raw)['sha256'], count, 1)}
    graph = namespace['Graph'](stage, raw, {}, None, 'typed-binding-only')
    require(sum(row[0] == 8 for row in graph.nodes) == comparisons,
            'complete original comparison count differs')
    return graph


def transform(raw, stage, profile, *, reverse=False):
    row = profile['graphs'][stage]
    left, right = ('after', 'before') if reverse else ('before', 'after')
    require(type(raw) is bytes and pin(raw) == row[left],
            'complete shared stage endpoint differs: ' + stage)
    graph = original_graph(raw, stage)
    nodes = list(graph.nodes)
    for edit in row['edits']:
        actual = graph.allowed.get(edit['handle'])
        expected = {key: value for key, value in edit.items() if key != 'after_hex'}
        expected['before_hex'] = edit['after_hex'] if reverse else edit['before_hex']
        require(actual == expected, 'original typed literal or complete consumers differ')
        subject = row['subjects'][edit['role']]
        observed = (bytes.fromhex(subject['sha256']) if edit['field'] == 'sha256'
                    else struct.pack('<Q', subject['bytes']))
        require(observed.hex() == edit['after_hex'],
                'literal differs from the complete observed native subject')
        payload = bytes.fromhex(edit['before_hex'] if reverse else edit['after_hex'])
        op, handle, args, _ = nodes[edit['node']]
        nodes[edit['node']] = (op, handle, args, payload)
    result = previous.toolchain.encode_graph(graph.published, nodes)
    require(pin(result) == row[right] and len(result) == len(raw)
        and [i for i, (a, b) in enumerate(zip(graph.nodes, nodes, strict=True)) if a != b]
            == [edit['node'] for edit in row['edits']]
        and all(a[:3] == b[:3] for a, b in zip(graph.nodes, nodes, strict=True)),
        'an instruction, operand, publication or unrelated comparison changed')
    original_graph(result, stage)
    return result


def forward(raw, stage, *, profile):
    selected = transform(raw, stage, profile)
    require(transform(selected, stage, profile, reverse=True) == raw,
            'complete shared graph inverse differs')
    return selected


def predecessor(raw, stage, *, profile=None):
    profile = load_profile() if profile is None else profile
    original = transform(raw, stage, profile, reverse=True)
    require(forward(original, stage, profile=profile) == raw,
            'complete shared graph forward replay differs')
    return original


def _comparisons(observed, nodes, *, strict):
    expected = [(i, list(args)) for i, (op, _, args, _) in enumerate(nodes) if op == 8]
    require([(row['node'], row['args']) for row in observed] == expected,
            'an original comparison is missing, reordered or replaced')
    require(all(row['matched'] is (row['left'] == row['right']) for row in observed),
            'equality verdict contradicts complete operand identities')
    if strict:
        require(all(row['matched'] is True for row in observed),
                'a strict original comparison failed')


def checked_observation(profile):
    raw = read(OBSERVATION)
    require(pin(raw) == OBSERVATION_PIN == profile['observation'],
            'complete actual native shared-stage observation differs')
    report = json.loads(raw, object_pairs_hook=compiler._unique)
    require(canonical(report) == raw
        and report['schema'] == 'hepta.hia.current-shared-source-stages.v1'
        and report['scope'] == 'CURRENT_NATIVE_COMPONENTS_WITH_COMPLETE_ORIGINAL_GRAPH_COMPARISONS'
        and report['source_before'] == report['source_after'] == {'commit': BASE, 'tree': BASE_TREE}
        and report['budget_seconds'] == 1830 and report['per_native_call_seconds'] == 120
        and 0 <= report['elapsed_seconds'] <= 1830
        and report['observer'] == pin(read(observer.SELF))
        and report['original_producer'] == observer.ORIGINAL_PIN == pin(read(observer.ORIGINAL))
        and report['compiler'] == compiler.CURRENT_COMPILER
        and report['source_builder'] == previous.load_profile(ROOT)['current_builder']
        and report['explicit_identity_targets'] == observer.TARGETS,
        'original source, producer, target roles or execution limits differ')
    require(all(report[key] is True for key in ('passed', 'actual_complete_function_code_verified',
        'complete_captured_inputs_unchanged', 'complete_original_graph_inverses_verified',
        'two_current_constructions_identical'))
        and all(report[key] is False for key in ('original_function_code_changed',
            'original_global_state_mutated', 'native_limits_changed', 'physical_source_substitutions',
            'historical_qualification_transferred', 'semantic_groups_rerun',
            'native_recipe_qualification_claimed', 'whole_cold_qualified',
            'whole_release_qualified', 'same_installation_qualified', 'whole_program_retirement')),
        'native component observation expanded its actual qualification')
    calls = report['native_calls']
    require(len(calls) == 121 and [row['ordinal'] for row in calls] == list(range(121))
        and all(row['returncode'] == 0 and row['sealed_memfd'] is True
            and row['environment'] == {'PATH': ''} and row['per_call_limit_seconds'] == 120
            and 0 <= row['elapsed_seconds'] <= 120 and row['stderr'] == pin(b'')
            for row in calls), 'complete actual sealed native call inventory differs')
    require(set(report['discovery']) == set(report['strict_replays'])
        == set(report['candidate_graphs']) == set(STAGES), 'native stage domain differs')
    for stage in STAGES:
        _stage_observation(stage, report, profile)
    _input_observation(report, profile)
    return report


def _stage_observation(stage, report, profile):
    row = profile['graphs'][stage]
    discovery = report['discovery'][stage]
    candidate = {key: report['candidate_graphs'][stage][key] for key in ('bytes', 'sha256')}
    raw = previous.before_inventory(read(previous.graph_path(stage)), stage,
                                    profile=previous.load_profile(ROOT))
    before = raw if pin(raw) == row['before'] else predecessor(raw, stage, profile=profile)
    after = forward(before, stage, profile=profile)
    old_nodes, nodes = (previous.toolchain.parse_graph(value)[1] for value in (before, after))
    count, comparisons, product = observer.SHAPES[stage]
    require(row['before'] == discovery['graph'] and row['after'] == candidate
        and row['subjects'] == discovery['subjects'] and row['edits'] == discovery['literal_edits']
        and discovery['publications'] == {product: row['subjects']['library_product']}
        and discovery['original_publications'] == 1 and discovery['nodes'] == count
        and len(discovery['comparisons']) == comparisons
        and discovery['native_recipe_qualification_claimed'] is False,
        'complete discovery, typed literals or publication differs')
    _comparisons(discovery['comparisons'], old_nodes, strict=False)
    replays = report['strict_replays'][stage]
    require(len(replays) == 2, 'two complete strict native replays required')
    for ordinal, replay in enumerate(replays, 1):
        require(replay['graph'] == candidate and replay['nodes'] == count
            and replay['original_publications'] == 1 and replay['literal_edits'] == []
            and replay['subjects'] == discovery['subjects']
            and replay['publications'] == discovery['publications']
            and replay['native_recipe_qualification_claimed'] is False,
            'strict native graph, subjects or publications differ')
        _comparisons(replay['comparisons'], nodes, strict=True)
    for phase in ('discovery', 'strict-1', 'strict-2'):
        calls = {call['label']: call for call in report['native_calls']
                 if call['label'].startswith(stage + ':' + phase + ':')}
        target = observer.TARGETS[stage]
        native = {}
        for role in ('object_product', 'library_product'):
            matches = [(i, op, args) for i, (op, handle, args, _) in enumerate(nodes)
                       if handle == target[role]]
            require(len(matches) == 1 and matches[0][1] == 6,
                    'original native product operation differs')
            native[role] = calls[stage + ':' + phase + ':node-' + str(matches[0][0]) + ':run']
            require(native[role]['stdout'] == row['subjects'][role],
                    'complete native product output differs')
        require(native['object_product']['stdin'] == row['subjects']['component_packet']
            and native['library_product']['stdin'] == row['subjects']['object_product'],
            'complete packet/object/library native call lineage differs')
        if stage == 'llvm_public':
            require(calls[stage + ':' + phase + ':node-1620:run']['stdout']
                == row['subjects']['component_packet'], 'native LLVM packet output differs')
        else:
            require(nodes[738][0:2] == (16, target['component_packet']),
                    'original complete preparation packet concatenation differs')
    compiler_profile = previous.load_profile(ROOT)
    proof_profile = proof.load_profile(ROOT)
    admitted = component.predecessor(before) if stage == 'llvm_public' else before
    require(proof.bind_graph(admitted, stage, profile=proof_profile,
        compiler_profile=compiler_profile) == admitted,
        'shared graph does not compose with the complete retained release layers')


def _input_observation(report, profile):
    require(report['component_identity_binding'] == {
        'reader': pin(read(component.SELF)), 'observation': component.OBSERVATION_PIN,
        'previous_graph': component.PREVIOUS_GRAPH, 'current_graph': component.CURRENT_GRAPH,
        'literal_nodes': [item[0] for item in component.LITERALS],
        'original_lengths_and_all_operands_unchanged': True},
        'separate complete three-digest component binding differs')
    component.observation()
    ndu_profile = ndu.load_profile(ROOT)
    require(set(report['changed_source_inverses']) == {
        observer.BOOT + 'core_admission.hepta', observer.BOOT + 'json_canonical.hepta', layout.SOURCE},
            'complete changed native source domain differs')
    for name, row in report['changed_source_inverses'].items():
        raw = read(name)
        before = (layout.predecessor(raw) if name == layout.SOURCE
                  else ndu.predecessor(name, raw, profile=ndu_profile))
        require(pin(raw) == row['current'] and pin(before) == row['previous'],
                'complete observed native source inverse differs: ' + name)
        if name == layout.SOURCE:
            require(row['exact_layout_profile'] == layout.PROFILE_PIN,
                    'observed exact component layout differs')
    require(set(report['actual_executed_sources']) == set(profile['executed_sources']),
            'actual executing source inventory differs')
    for name, row in report['actual_executed_sources'].items():
        raw = read(name)
        require(row['source'] == pin(raw) == profile['executed_sources'][name]
            and row['calls'] > 0 and row['definitions']
            and all(item['complete_nested_code_shape_checked'] is True
                for item in row['definitions'].values()),
            'actual complete executing definitions differ: ' + name)
        compiler._verify_module(importlib.import_module(compiler._module_name(name)), raw)
    prefix = profile['observed_source_root'] + '/'
    captures = {name[len(prefix):]: {key: row[key] for key in ('bytes', 'sha256')}
        for name, row in report['input_captures'].items() if name.startswith(prefix)}
    graph_paths = {observer.BOOT + 'release_stage_' + stage + '.hiastd' for stage in report['graphs']}
    physical = {name: row for name, row in captures.items() if name not in graph_paths}
    require(physical == profile['physical_native_inputs'],
            'complete observed native input inventory differs')
    for name, expected in physical.items():
        require(pin(read(name)) == expected, 'physical native input differs: ' + name)
    require(report['dependencies'] == profile['dependencies']
        and set(report['dependencies']) == {'hia-program-llvm-budget-values.so', 'hia-program-llvm-engine.so'},
        'complete observed dependency product domain differs')
    for row in report['dependencies'].values():
        name = observer.BOOT + 'release_stage_' + row['stage'] + '.hiastd'
        dependency = previous.before_inventory(read(name), row['stage'], profile=previous.load_profile(ROOT))
        require(row['whole_dependency_dag_executed'] is False
            and pin(dependency) == captures[name],
            'dependency graph changed or gained an unexecuted qualification')


def load_profile(root=ROOT):
    root = Path(root)
    require(root.absolute() == ROOT == root.resolve(strict=True),
            'complete executing physical shared-stage checkout required')
    own = read(SELF)
    require(own == EXECUTED_SOURCE and PROFILE_PIN is not None,
            'shared-stage reader changed or is not frozen')
    compiler._verify_module(sys.modules[__name__], own)
    raw = read(PROFILE)
    require(pin(raw) == PROFILE_PIN, 'complete shared-stage profile differs')
    profile = json.loads(raw, object_pairs_hook=compiler._unique)
    require(canonical(profile) == raw
        and profile['schema'] == 'hepta.hia.current-shared-stage-binding.v1'
        and profile['profile'] == PROFILE_NAME and profile['base_commit'] == BASE
        and profile['reader_template'] == pin(template(own))
        and profile['compiler_profile'] == previous.PROFILE_PIN
        and profile['public_proof_profile'] == proof.PROFILE_PIN
        and profile['ndu_profile'] == ndu.PROFILE_PIN
        and set(profile['graphs']) == set(STAGES)
        and profile['source_binding_only'] is True
        and profile['native_authority_paths_added'] == []
        and all(profile[key] is False for key in FALSE_CLAIMS),
        'shared-stage profile, complete predecessors or qualification scope differs')
    for name, expected in profile['retained_inputs'].items():
        raw = read(name)
        require(pin(raw) == expected, 'complete retained source differs: ' + name)
        if name.endswith('.py'):
            compiler._verify_module(importlib.import_module(compiler._module_name(name)), raw)
    checked_observation(profile)
    return profile


# This layer follows the retained compiler binding. No historical run is
# attributed to these new products. Replaying or inverting requires the full
# image, including every unaffected comparison and publication.
ROOT_BEFORE = {'bytes': 107716, 'sha256': 'ce478947421a62f5a8d356870fa4c33fcdc739d7dbe6ed79e07f16b28ffc21fc'}
ROOT_AFTER = {'bytes': 107716, 'sha256': '38bd0cf3e17aeab9033fd6cedd1906521b530179701c315c90cbc16f62995803'}
ROOT_INPUTS = {'docs/HIA_GENERATION_IDENTITY_COMPONENT_CATALOG.json': {'bytes': 3370, 'sha256': 'b56c4cd8c14e3ba49eec79ba742d67371a2cd61e24582fa042a91cdc0f227400'}, 'examples/hia_bootstrap/generation_component_identity_catalog.hepta': {'bytes': 57098, 'sha256': '53370f0ddd51e493bb3d055c74971b187061a4a5caadefd26f6e2010756d403b'}}
# Node, literal handle, view, subject, view opcode, old bytes, new bytes.
ROOT_EDITS = (
    (437, 302, 301, 300, 13, 'bf23e09352978ff7d5ba8d958efb1c834043be2f6bdbdca3605732599057f5aa', '6c18730a0991c541d843dcae49f5f8700ccb8d36fc12c570fc290598cb77690d'),
    (440, 304, 303, 300, 17, '1033560000000000', '1043560000000000'),
    (451, 312, 311, 310, 13, 'c87dc2b7f0654e269ed430db248919e611a0291f4011ee23a11a13faa79927a1', 'ff3da0624cdc146b771410b5e355c079f31456dc2f467bbd4500b9c694eb8545'),
    (458, 317, 316, 315, 13, 'c422efcb70d2bd42ce4511b839d3a37daa5afa2921646621c7cfc7a792b69a4b', '1966394f0bb9f3c2d5932815a94d100dc8ebd62e7a597f7015d674c48a638645'),
    (504, 349, 348, 5, 13, '4bd9a3196b46943b89779fecf24d7977da642be2f450f1352e754f6d595f24f1', '81d53d58b79fcb7f9b40b41f8876ae74103d7a6badabc8560d13d1f7b6c389ca'),
    (510, 353, 352, 17, 13, '44c69bf0ab6171f8368682c4d0f7c5ddc55f727f9eb0a3300af94456a38e0f1a', 'e112263850653173b356ff81aad62600aa3b9f1605f2e6de79bce957deefcb48'),
    (564, 389, 388, 10, 13, 'f656ea0bb0e665eadef93d61e0e9a4841045c38b930bd12182e21b601a9c7f2b', '53370f0ddd51e493bb3d055c74971b187061a4a5caadefd26f6e2010756d403b'),
    (567, 391, 390, 10, 17, '0fdf000000000000', '0adf000000000000'),
    (570, 393, 392, 22, 13, 'cae65482cde32fd38a8cd6a08b79937472289d2c0fa91fe365c4b09f77dc6a6a', 'cddc3e9d5f57b404eecf92754bd8f1887578ab3be741f98e9c63192ea6c8239a'),
    (840, 573, 572, 61, 13, 'de143b3023ddb02f64c602f5544f973a6200a39c562022af59287cf85abfd6d0', '59e50b24e081551aa5ec59b6281210561ccaf9a0cf9a258723f8db18e775ced5'),
    (843, 575, 574, 61, 17, '8590030000000000', '8290030000000000'),
    (846, 577, 576, 73, 13, 'b560697449936ee1236850cf9bf6f41ca1ca6d6caa97f25c7ee57446dea3dbd4', '56030037c6460846406ee8576edba91ee0e7dc7397fb6fe9f6f48b69b49668b1'),
    (1152, 781, 780, 115, 13, 'd90dd781b79c2e6eb0b2dfcedf9b5f62e106c625ac39df96a0f228f89358f47b', '9c688b58e718ae92080da4834b1e6e0e9b9d89dc66d2b778695c557ad90f2f82'),
    (1155, 783, 782, 115, 17, 'bd3f000000000000', 'be3f000000000000'),
    (1158, 785, 784, 127, 13, '2ea080b782ca499e5050b6fada9154a88c125cb92c78d1d324cd62a478431829', 'd6e84019cf1cb997b77a3e0637f40a97dd928c77bcaf06e867da5d897e076c3c'),
    (1284, 869, 868, 867, 13, 'c1b4095abeb4565f048810a10624645da124a14967b076076d21e434121ccedd', 'b56c4cd8c14e3ba49eec79ba742d67371a2cd61e24582fa042a91cdc0f227400'),
    (1536, 1047, 1046, 1045, 13, 'c479423d6bd07f5624b3fdb6ce8e9044b94507bad470de11348ed4aa86137a84', '8a091135d8071737a84a32ebf9c80ce66a092d5d68f7d4f31f38be0f5027b905'),
    (1543, 1052, 1051, 1050, 13, 'efe64a179e6ba420732e829865193f51021ffeb351b73ea8d80a238f44ffecc6', '30cf63a9620ed0722f9bf9255d551fda310fe0dd7721c0d2d98d6584cbf29c0e'),
    (1561, 1065, 1064, 1063, 13, 'dd0ac695fc307983194cc181b27aad8b881310ef38f47032b0617f628a40507e', '173d4380372997b3f02f81ed6acd4751f364ddbc3a5976d673e9acb6c16805bc'),
    (1568, 1070, 1069, 1068, 13, 'a99777482e8a27b24f3c39d6f42a61143047baf7c2f108a604fe9d0ff604c08c', '6b1ac9164445e9bdfb115dd46e4cf0a5c3f0c8cc932b657595a422788d4fb34d'),
    (1586, 1083, 1082, 1081, 13, 'ffc9984c1a917b38249ecb47ff10bbf854c3d57775a8c3dbbcdf99cd6c3ba2f6', 'b631e29c0da010cffdd45afd1b2fc4234cbb985b9ee4c0794f691d08feb4e5ff'),
    (1593, 1088, 1087, 1086, 13, '555ef6c8fd418a457ea4479d9e3630460d15ba18492c6112f6e51a5a87288d21', '64dc2f80c17e3744f6be49bf8b3d64150b40c3e63fdcfd44e8eaad9ab377d077'),
    (1601, 1094, 1093, 1092, 13, '49a3005db13c67b17b6f4b35dba5b98a6043b04c9532487d65c41c2abf6c00e4', 'a7193860f324a94f09134909d81d07d80e2a06efa3ad970a5f498221644ed2fe'),
    (1608, 1099, 1098, 1097, 13, '9da89659f66757dfdba2e45c3d4ca6f0d3dad5af46996147b0005545f2f5c6a3', '82ddd2c8e19502c339ed3cd82a2a71b3fae4636f73f07b90a8ea083e88a3a1d4'),
    (1652, 1131, 1130, 1129, 13, '4d82676d4b9501517d8d310f8db43213f0d2b25d0d663d3786021ea56ad3b8d6', '5ab0f630f87c160f70b6adfbc9a0a1d9a963b4eb270b6ef5bb42bee425a70ce2'),
    (1659, 1136, 1135, 1134, 13, '3732e977360f0d8a99b1fc2d3aec4e4911cc7e711ddb7dbbe8f82292526922a7', 'b1652d45902b3219917a460bb36d80b56006f67e4cf1da23dcdc8796f3b82f14'),
    (1666, 1141, 1140, 1139, 13, 'd8ad28f3f8ffee4da162c7253ea9e14321591e59e25739ba103074353b0e2e83', 'b87d9b0ba27be442aed59ab41f4117b4c7b0d431e6b9a21aca70d08fb41fcd0a'),
    (1673, 1146, 1145, 1144, 13, 'e78cdd7c8f3d00f2600ad075627dd388512045f95e485bb7095fbd5682f82c64', 'e463c52966e7b33a9e2bbd387eb517b9e9249c7c07aaa8d146189ccfcd29b83e'),
    (1825, 1257, 1256, 1255, 13, '2252150dc43f0a1d5998728545406f8e313002ff22b95cc316ce8e9e1d3621cc', '01d673aff2e02563136222c193da890a5aa053f37dcb907d7aeff8463bc0d842'),
    (1832, 1262, 1261, 1260, 13, '2671789b011f5c5c4dddc58471b399cbafa01c96bd2040a4dd0d98474a337594', 'b78b5f50ceadc6787a9cf3d4bff42c7ba63c949d88930edb0a2f3bda79a5ede5'),
    (1851, 1274, 1273, 1272, 13, 'cd60f433983aa6ec337241a6c0847cb66ba9586440ac139fdd2fdcc01c6b81ef', '627e001ffca0f1df242cd114c0d34739c10cb2c24360bc4a33cd5453c4779940'),
)


def root_transform(raw, *, inverse=False):
    before, after = (ROOT_AFTER, ROOT_BEFORE) if inverse else (ROOT_BEFORE, ROOT_AFTER)
    require(type(raw) is bytes and pin(raw) == before, 'whole component graph differs')
    published, nodes = previous.toolchain.parse_graph(raw)
    require(published == 1 and len(nodes) == 1867 and sum(n[0] == 8 for n in nodes) == 578
            and len({r[0] for r in ROOT_EDITS}) == len(ROOT_EDITS) == 31,
            'component graph shape differs')
    for i, h, v, subject, op, old, new in ROOT_EDITS:
        x, y = (bytes.fromhex(s) for s in ((new, old) if inverse else (old, new)))
        require(op in (13, 17) and len(x) == len(y) == (32 if op == 13 else 8) and x != y
                and nodes[i-1] == (op, v, (subject,), b'')
                and nodes[i] == (12, h, (), x)
                and nodes[i+1] == (8, 0, (v, h), b''),
                'component identity, literal or its assertion differs')
        nodes[i] = (12, h, (), y)
    result = previous.toolchain.encode_graph(published, nodes)
    require(pin(result) == after, 'complete reconstructed graph differs')
    return result


def bind_graph(raw, stage, *, profile, compiler_profile, proof_profile):
    before = previous.before_inventory(raw, stage, profile=compiler_profile)
    selected = _component_graph(before, stage, profile=profile,
                                compiler_profile=compiler_profile, proof_profile=proof_profile)
    return previous.inventory_graph(selected, stage, profile=compiler_profile)


def _component_graph(raw, stage, *, profile, compiler_profile, proof_profile):
    require(stage in previous.STAGES, 'stage outside the original fourteen graphs')
    if stage == 'generation_root' and pin(raw) == ROOT_AFTER:
        raw = root_transform(raw, inverse=True)
    if stage == sidecar.STAGE:
        require(stage not in STAGES and stage not in proof.STAGES and previous.graph_path(stage) == sidecar.GRAPH,
                'sidecar stage must retain a distinct binding')
        return sidecar.selected_graph(raw, compiler_profile=compiler_profile)
    if stage in STAGES and pin(raw) == profile['graphs'][stage]['after']:
        raw = predecessor(raw, stage, profile=profile)
    if stage == 'llvm_public' and pin(raw) == component.CURRENT_GRAPH:
        raw = component.predecessor(raw)
    selected = proof.bind_graph(raw, stage, profile=proof_profile, compiler_profile=compiler_profile)
    if stage == 'generation_root':
        result = root_transform(selected)
        require(root_transform(result, inverse=True) == selected, 'component inverse differs')
        return result
    if stage == 'llvm_public':
        selected = component.forward(selected)
    return forward(selected, stage, profile=profile) if stage in STAGES else selected


def git_predecessor(raw, stage, *, profile, compiler_profile, proof_profile):
    raw = previous.before_inventory(raw, stage, profile=compiler_profile)
    if stage == sidecar.STAGE:
        return sidecar.git_predecessor(raw, compiler_profile=compiler_profile)
    current = _component_graph(raw, stage, profile=profile,
        compiler_profile=compiler_profile, proof_profile=proof_profile)
    if stage == 'generation_root':
        current = root_transform(current, inverse=True)
    if stage in STAGES:
        current = predecessor(current, stage, profile=profile)
    if stage == 'llvm_public':
        current = component.predecessor(current)
    return proof.git_predecessor(current, stage,
        profile=proof_profile, compiler_profile=compiler_profile)


def prepare(root=ROOT, *, write=False):
    root = Path(root)
    profile = load_profile(root)
    compiler_profile, proof_profile = previous.load_profile(root), proof.load_profile(root)
    sidecar_profile = sidecar.load_profile(root)
    names = {SELF, PROFILE, OBSERVATION, previous.POLICY, *ROOT_INPUTS, *profile['retained_inputs'],
        sidecar.SELF, sidecar.PROFILE, sidecar.OBSERVATION, *sidecar_profile['retained_inputs'],
        *profile['physical_native_inputs'], *proof_profile['retained_inputs'],
        proof.SELF, proof.PROFILE, proof.OBSERVATION, proof.CALLS, proof.DECLARATION,
        compiler.SELF, compiler.FIXTURE, compiler.CONSTRUCTION, previous.SELF, previous.PROFILE,
        ndu.SELF, ndu.PROFILE, ndu.OBSERVATION, ndu.CALLS}
    captured = {name: compiler._read(root / name) for name in sorted(names)}
    require(all(pin(captured[name][0]) == expected for name, expected in ROOT_INPUTS.items()),
            'component catalog pair differs')
    prepared = []
    for stage in previous.STAGES:
        name = previous.graph_path(stage)
        before = compiler._read(root / name)
        after = bind_graph(before[0], stage, profile=profile,
            compiler_profile=compiler_profile, proof_profile=proof_profile)
        prepared.append((name, before, after))
    for name in (proof.METADATA, proof.PROOF_CATALOG, proof.RUNTIME_CATALOG, proof.FACTORY):
        before = compiler._read(root / name)
        old = (before[0] if pin(before[0]) == proof_profile['relations'][name]['before']
               else proof.predecessor(name, before[0], profile=proof_profile))
        prepared.append((name, before, proof.forward(name, old, profile=proof_profile)))
    require(write or all(before[0] == after for _, before, after in prepared),
            'explicit current shared-stage preparation required')
    require(all(compiler._read(root / name) == row for name, row in captured.items())
        and all(compiler._read(root / name) == before for name, before, _ in prepared)
        and sidecar.load_profile(root) == sidecar_profile
        and load_profile(root) == profile, 'complete input changed before publication')
    if write:
        for name, before, after in prepared:
            if before[0] != after:
                (root / name).write_bytes(after)
    require(all(compiler._read(root / name)[0] == after for name, _, after in prepared)
        and sidecar.load_profile(root) == sidecar_profile
        and all(compiler._read(root / name) == row for name, row in captured.items())
        and load_profile(root) == profile, 'complete publication or retained input changed')
    return {'schema': 'hepta.hia.current-shared-stage-preparation.v1',
        'source_graphs_bound': 14, 'builder_graphs_bound': 12,
        'public_proof_relations': 6, 'component_identity_literals': 3,
        'component_root_literals': len(ROOT_EDITS), 'shared_stages': 2, 'shared_identity_literals': 27, 'all_current': True,
        'all_complete_predecessors_recovered': True,
        'original_operations_and_business_assertions_preserved': True,
        'native_release_execution_claimed': False, 'source_binding_only': True,
        'profile': {'path': PROFILE, **PROFILE_PIN}, **{name: False for name in FALSE_CLAIMS}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    print(json.dumps(prepare(args.root, write=args.write), sort_keys=True))


if __name__ == '__main__':
    from tools import hia_current_shared_stage_binding as executing
    executing.main()
