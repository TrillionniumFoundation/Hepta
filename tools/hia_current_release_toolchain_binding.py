"""Select current compiler identities in fourteen complete retained HIA graphs.

The original typed rewriters remain unchanged. Every complete predecessor is
an independently read Git blob. Forward/reverse replay changes only bound
compiler, builder and kit identities; original operations, business assertions,
publication names and budgets survive byte for byte. This source author does
not execute or qualify the complete release, cold build or installation.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_current_compiler_source_successor as compiler
from tools import hia_native_toolchain_binding as toolchain
from tools import hia_borrowed_u64_release_binding as borrowed

SELF = 'tools/hia_current_release_toolchain_binding.py'
PROFILE = 'docs/HIA_CURRENT_RELEASE_TOOLCHAIN_BINDING_V1.json'
PROFILE_PIN = {'bytes': 68711, 'sha256': 'b8ae03be834d1c609bd94d094743281703d5a736eac9cf5ccf3966f889b40fb8'}
BASE = 'f98c98e9109b7bed4b8896c2972ed51059d10085'
STAGES = toolchain.STAGES
READERS = {
    'tools/hia_native_toolchain_binding.py': (14359, '06dda1c502257a6728d8fb56a9fcc3ed48c0f85e8eafebe2b18220616593af76'),
    'tools/hia_borrowed_u64_release_binding.py': (12997, 'a96414490ef19dcc15b0586b4625318475faa4c2f0d032b3b2ad69bbc49bd369'),
}
PREVIOUS_PROFILE = 'docs/HIA_NATIVE_BORROWED_U64_RELEASE_BINDING_V1.json'
PREVIOUS_PROFILE_PIN = {'bytes': 64860, 'sha256': 'ea3a72f53481b7890a6526d7ab37b672148102d51d10212271542d73531e9142'}
RETAINED = (
    *READERS, PREVIOUS_PROFILE,
    'tools/hia_background_error_status.py',
    'tools/hia_background_rank_status.py',
    'tools/hia_ndu_binding_release_successor.py',
    'tools/hia_generation_composite_successor.py',
    'tools/hia_generation_composite_prepare.py',
    'tools/hia_background_bridge_successor.py',
    'tools/hia_background_bridge_prepare.py',
    'tools/hia_proof_constructor_successor.py',
    'tools/hia_native_final_release_prepare.py',
    'docs/HIA_NATIVE_TOOLCHAIN_BINDING_V3.json',
    'docs/HIA_NATIVE_BACKGROUND_ERROR_STATUS_V1.json',
    'docs/HIA_NATIVE_BACKGROUND_RANK_STATUS_V1.json',
    'docs/HIA_NDU_BINDING_RELEASE_SUCCESSOR_V1.json',
    'docs/HIA_GENERATION_BORROWED_COMPOSITE_SUCCESSOR_V1.json',
    'docs/HIA_BACKGROUND_BRIDGE_SUCCESSOR_V1.json',
    'docs/HIA_PROOF_CONSTRUCTOR_SUCCESSOR.json',
    'docs/HIA_BACKGROUND_NATIVE_PROOF_QUALIFICATION.json',
)
EXECUTED_SOURCE = Path(__file__).read_bytes()


def require(value, message):
    if not value:
        raise ValueError('current release toolchain: ' + message)


def pin(raw):
    require(type(raw) is bytes, 'complete immutable graph bytes required')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def template(raw):
    result, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$', b'PROFILE_PIN = None', raw)
    require(count == 1, 'one complete current release profile declaration required')
    return result


def graph_path(stage):
    require(stage in STAGES, 'stage outside the fourteen complete release graphs')
    return toolchain.BOOT + 'release_stage_' + stage + '.hiastd'


def _readers():
    for name, module in ((next(iter(READERS)), toolchain),
                         ('tools/hia_borrowed_u64_release_binding.py', borrowed)):
        raw = compiler._read(ROOT / name)[0]
        require(pin(raw) == dict(zip(('bytes', 'sha256'), READERS[name])),
                'complete original typed rewriter differs: ' + name)
        compiler._verify_module(module, raw)
    require(borrowed.toolchain is toolchain and borrowed.STAGES == STAGES,
            'original typed rewriter object bindings differ')


def construction_toolchain(lane):
    result = {'selfhost_source': lane['compiler_source'], 'selfhost_flat': lane['compiler']}
    for kind in ('small', 'wide'):
        kit = lane['kits'][kind]
        require(kit['all_three_sections_equal_separate_native_compilation'] is True
                and kit['direct_body_equals_object_view_body'] is True
                and kit['two_actual_object_builds_identical'] is True,
                'complete actual native kit construction differs')
        result[kind + '_body'] = kit['body']
        result[kind + '_raw'] = kit['object_view']
        result[kind + '_footer'] = kit['footer_hex']
    require(lane['two_native_self_rebuilds_equal'] is True,
            'complete native builder self reproduction differs')
    return result


# The compiler construction record predates the HIAINV02 collection limit.
# The recorded kit and its builder stay immutable. Apply the inventory change
# only after the original release layers have selected their complete graphs.
POLICY = 'examples/hia_bootstrap/source_build_policy.hepta'
COLLECTION_POLICY = {'bytes': 95089, 'sha256': 'db77bb7fdc7821481cba9837216d81563a9730f1836ae40d4b6dcb3299a9847c'}
COLLECTION_BUILDER = {'bytes': 819827, 'sha256': '543cc036b2913dfc1971a271df51a3817905d5c79282e080a4c5cae36093dd67'}
CONSTRUCTION_PROFILE = {'bytes': 68711, 'sha256': '433b024f933570ac13863c06aba27811dba5fd72ef0205f27748e1e0dabb1c46'}


def construction_policy(raw):
    current = b'  v81:u64 = const() {"value":400}\n'
    original = b'  v81:u64 = const() {"value":384}\n'
    require(pin(raw) == COLLECTION_POLICY and raw.count(current) == 1,
            'complete collection inventory source differs')
    before = raw.replace(current, original, 1)
    require(before.count(original) == 1 and before.replace(original, current, 1) == raw,
            'inventory policy does not recover its construction source')
    return before


def inventory_graph(raw, stage, *, profile, reverse=False):
    """Retarget only the checked digest of the imported hia-source-build."""
    require(type(raw) is bytes and stage in STAGES, 'unregistered inventory graph')
    if stage not in profile['builder_stages']:
        return raw
    old, new = profile['current_builder'], COLLECTION_BUILDER
    require(old['bytes'] == new['bytes'] and old != new, 'inventory builder pair differs')
    transition = {'previous_builder': old, 'current_builder': new}
    left, right = (new, old) if reverse else (old, new)
    changed, edits = borrowed.rewrite_builder(raw, left, right, profile=transition)
    recovered, _ = borrowed.rewrite_builder(changed, right, left, profile=transition)
    require(recovered == raw and [row['field'] for row in edits
            if row['before_hex'] != row['after_hex']] == ['sha256'],
            'inventory binding must change exactly one builder digest')
    return changed


def before_inventory(raw, stage, *, profile):
    """Leave earlier inputs to their original whole-graph endpoint checks."""
    require(type(raw) is bytes and stage in STAGES, 'unregistered inventory input')
    if stage in profile['builder_stages'] and bytes.fromhex(COLLECTION_BUILDER['sha256']) in raw:
        return inventory_graph(raw, stage, profile=profile, reverse=True)
    return raw


def load_profile(root=ROOT):
    root = Path(root)
    require(root.absolute() == ROOT == root.resolve(strict=True),
            'current release binding requires its executing physical checkout')
    own = compiler._read(root / SELF)[0]
    require(own == EXECUTED_SOURCE, 'current release binding source changed after import')
    compiler._verify_module(sys.modules[__name__], own)
    require(PROFILE_PIN is not None, 'current release binding is not frozen')
    raw = compiler._read(root / PROFILE)[0]
    require(pin(raw) == PROFILE_PIN, 'complete current release profile differs')
    profile = json.loads(raw, object_pairs_hook=compiler._unique)
    require(canonical(profile) == raw
            and profile['schema'] == 'hepta.hia.current-release-toolchain-binding.v1'
            and profile['reader_template'] == pin(template(own))
            and profile['base_commit'] == BASE and profile['stages'] == list(STAGES)
            and set(profile['graphs']) == set(STAGES)
            and profile['builder_stages'] == list(STAGES[:12])
            and set(profile['retained_inputs']) == set(RETAINED)
            and profile['source_binding_only'] is True
            and all(profile[key] is False for key in (
                'historical_qualification_transferred', 'native_release_execution_claimed',
                'whole_cold_qualified', 'whole_release_qualified',
                'whole_native_delivery_qualified', 'whole_program_retirement')),
            'complete current release profile domain or scope differs')
    prior_profile = dict(profile, reader_template={
        'bytes': 13591, 'sha256': 'e4bfb258a8e017bd1cfcf2f835d1a4fc5e2e7c8f2106c017fa33db41cbbdaf3a'})
    require(pin(canonical(prior_profile)) == CONSTRUCTION_PROFILE,
            'original release toolchain profile differs beyond the reader')
    _readers()
    for name, expected in profile['retained_inputs'].items():
        require(pin(compiler._read(root / name)[0]) == expected,
                'complete retained lineage input differs: ' + name)
    old_raw = compiler._read(root / PREVIOUS_PROFILE)[0]
    require(pin(old_raw) == PREVIOUS_PROFILE_PIN, 'complete previous toolchain profile differs')
    old = json.loads(old_raw, object_pairs_hook=compiler._unique)
    require(profile['previous_toolchain'] == old['current_toolchain']
            and profile['previous_builder'] == old['current_builder'],
            'previous native toolchain endpoint differs')
    generations = compiler.checked_generations(root)
    report_raw = compiler._read(root / compiler.CONSTRUCTION)[0]
    require(profile['construction'] == generations['construction']
            and pin(report_raw) == {key: profile['construction'][key] for key in ('bytes', 'sha256')},
            'actual current compiler construction binding differs')
    report = json.loads(report_raw, object_pairs_hook=compiler._unique)
    prior = report['constructions']['previous']
    first, second = (report['constructions'][name] for name in ('current-first', 'current-second'))
    require(construction_toolchain(prior) == profile['previous_toolchain']
            and prior['builder'] == profile['previous_builder']
            and construction_toolchain(first) == construction_toolchain(second) == profile['current_toolchain']
            and first['builder'] == second['builder'] == profile['current_builder']
            and first['compiler_source'] == compiler.CURRENT_SOURCE
            and first['compiler'] == compiler.CURRENT_COMPILER,
            'independently constructed complete compiler, builder or kit endpoints differ')
    require(POLICY in report['source_pins'], 'missing source builder policy')
    for name, expected in report['source_pins'].items():
        actual = compiler._read(root / name)[0]
        if name == POLICY:
            actual = construction_policy(actual)
        require(pin(actual) == expected,
                'current native component source differs: ' + name)
    return profile


def forward(raw, stage, *, profile):
    require(stage in STAGES, 'unregistered complete current release graph')
    # These are the unchanged, role-aware original whole-graph functions.
    return borrowed.forward(raw, stage, profile=profile)


def reverse(raw, stage, *, profile):
    require(stage in STAGES, 'unregistered complete current release graph')
    return borrowed.reverse(raw, stage, profile=profile)


def _unchanged_structure(before, after, row):
    old_publications, old_nodes = toolchain.parse_graph(before)
    publications, nodes = toolchain.parse_graph(after)
    require(publications == old_publications == row['publications']
            and len(nodes) == len(old_nodes) == row['nodes'] and len(before) == len(after),
            'original graph count, publication or byte budget changed')
    selected = {edit['node'] for group in row['edits'].values() for edit in group}
    actual_changes = []
    for index, (old, new) in enumerate(zip(old_nodes, nodes, strict=True)):
        require(old[:3] == new[:3] and (index in selected or old == new),
                'original operation, order, operand or business assertion changed')
        if old != new:
            require(old[0] == 12 and len(old[3]) == len(new[3]),
                    'current equal-extent binding changed more than identity bytes')
            actual_changes.append(index)
    require(actual_changes == row['changed_identity_nodes'],
            'complete actual identity change inventory differs')


def bind_graph(raw, stage, *, profile):
    require(stage in STAGES, 'unregistered complete current release graph')
    row = profile['graphs'][stage]
    identity = pin(raw)
    require(identity in (row['previous'], row['current']),
            'graph differs from both complete admitted endpoints')
    if identity == row['current']:
        previous = reverse(raw, stage, profile=profile)
        require(pin(previous) == row['previous'], 'complete predecessor inverse differs')
        selected, edits = forward(previous, stage, profile=profile)
        require(selected == raw, 'complete current graph replay differs')
    else:
        previous = raw
        selected, edits = forward(previous, stage, profile=profile)
        require(pin(selected) == row['current'] and reverse(selected, stage, profile=profile) == previous,
                'complete current graph or full predecessor inverse differs')
    require(edits == row['edits'], 'complete typed identity edit table differs')
    _unchanged_structure(previous, selected, row)
    return selected


def retained_graph(raw, stage, *, profile):
    current = bind_graph(raw, stage, profile=profile)
    previous = reverse(current, stage, profile=profile)
    require(pin(previous) == profile['graphs'][stage]['previous'],
            'complete named historical graph differs')
    return previous


def prepare(root=ROOT, *, write=False):
    root = Path(root)
    profile = load_profile(root)
    sources = json.loads((root / compiler.CONSTRUCTION).read_bytes())['source_pins']
    names = {*RETAINED, SELF, PROFILE, compiler.SELF, compiler.FIXTURE, compiler.CONSTRUCTION, *sources}
    inputs = {name: compiler._read(root / name) for name in sorted(names)}
    prepared = []
    for stage in STAGES:
        name = graph_path(stage)
        before = compiler._read(root / name)
        after = bind_graph(before[0], stage, profile=profile)
        prepared.append((stage, name, before, after))
    require(write or all(before[0] == after for _, _, before, after in prepared),
            'complete release graphs require explicit current compiler binding')
    require(all(compiler._read(root / name) == row for name, row in inputs.items())
            and all(compiler._read(root / name) == before for _, name, before, _ in prepared)
            and load_profile(root) == profile,
            'physical release inputs changed before publication')
    if write:
        for _, name, before, after in prepared:
            if before[0] != after:
                (root / name).write_bytes(after)
    require(all(compiler._read(root / name)[0] == after for _, name, _, after in prepared)
            and all(compiler._read(root / name) == row for name, row in inputs.items())
            and load_profile(root) == profile,
            'complete release publication or retained input readback differs')
    return {'schema': 'hepta.hia.current-release-toolchain-binding-preparation.v1',
            'source_graphs_bound': len(prepared), 'builder_graphs_bound': len(profile['builder_stages']),
            'all_current': True, 'profile': {'path': PROFILE, **PROFILE_PIN},
            'original_operations_and_business_assertions_preserved': True,
            'all_complete_predecessors_recovered': True,
            'source_binding_only': True, 'native_release_execution_claimed': False,
            'historical_qualification_transferred': False, 'whole_cold_qualified': False,
            'whole_release_qualified': False, 'whole_native_delivery_qualified': False,
            'whole_program_retirement': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    print(json.dumps(prepare(args.root, write=args.write), sort_keys=True))


if __name__ == '__main__':
    from tools import hia_current_release_toolchain_binding as executing
    executing.main()
