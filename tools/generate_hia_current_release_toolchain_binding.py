"""Freeze the explicit current compiler relation from complete original Git graphs."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_current_release_toolchain_binding as current
from tools.generate_hia_current_compiler_source_successor import git_blob


def create():
    current._readers()
    generations = current.compiler.checked_generations(ROOT)
    report_raw = (ROOT / current.compiler.CONSTRUCTION).read_bytes()
    report = json.loads(report_raw, object_pairs_hook=current.compiler._unique)
    prior_raw = (ROOT / current.PREVIOUS_PROFILE).read_bytes()
    current.require(current.pin(prior_raw) == current.PREVIOUS_PROFILE_PIN,
                    'complete original borrowed-u64 profile differs')
    prior = json.loads(prior_raw, object_pairs_hook=current.compiler._unique)
    first, second = (report['constructions'][name] for name in ('current-first', 'current-second'))
    result = {
        'schema': 'hepta.hia.current-release-toolchain-binding.v1',
        'base_commit': current.BASE, 'stages': list(current.STAGES),
        'builder_stages': prior['builder_stages'],
        'previous_toolchain': prior['current_toolchain'],
        'previous_builder': prior['current_builder'],
        'current_toolchain': current.construction_toolchain(first),
        'current_builder': first['builder'],
        'construction': generations['construction'],
        'retained_inputs': {}, 'graphs': {},
        'source_binding_only': True, 'native_release_execution_claimed': False,
        'historical_qualification_transferred': False, 'whole_cold_qualified': False,
        'whole_release_qualified': False, 'whole_native_delivery_qualified': False,
        'whole_program_retirement': False,
    }
    current.require(current.construction_toolchain(second) == result['current_toolchain']
                    and second['builder'] == result['current_builder']
                    and current.construction_toolchain(report['constructions']['previous']) == result['previous_toolchain']
                    and report['constructions']['previous']['builder'] == result['previous_builder'],
                    'actual complete component construction endpoints differ')
    for name in current.RETAINED:
        actual = (ROOT / name).read_bytes()
        retained, _ = git_blob(current.BASE, name)
        current.require(actual == retained, 'complete retained release lineage changed: ' + name)
        result['retained_inputs'][name] = current.pin(actual)
    for stage in current.STAGES:
        name = current.graph_path(stage)
        previous, oid = git_blob(current.BASE, name)
        selected, edits = current.forward(previous, stage, profile=result)
        current.require(current.reverse(selected, stage, profile=result) == previous,
                        'complete original Git graph inverse differs: ' + stage)
        actual = (ROOT / name).read_bytes()
        current.require(actual in (previous, selected),
                        'physical graph differs from both explicit complete source endpoints: ' + stage)
        published, nodes = current.toolchain.parse_graph(previous)
        _, after = current.toolchain.parse_graph(selected)
        row = {'path': name, 'git_previous_blob': oid,
               'previous': current.pin(previous), 'current': current.pin(selected),
               'nodes': len(nodes), 'publications': published, 'edits': edits,
               'changed_identity_nodes': [index for index, (old, new) in enumerate(zip(nodes, after, strict=True))
                                          if old != new]}
        current._unchanged_structure(previous, selected, row)
        result['graphs'][stage] = row
    own = (ROOT / current.SELF).read_bytes()
    result['reader_template'] = current.pin(current.template(own))
    return result, own


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    profile, own = create()
    raw = current.canonical(profile)
    binding = current.pin(raw)
    if args.write:
        selected, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$',
                                 ('PROFILE_PIN = ' + repr(binding)).encode(), own)
        current.require(count == 1 and current.template(selected) == current.template(own),
                        'current release profile declaration differs')
        (ROOT / current.PROFILE).write_bytes(raw)
        (ROOT / current.SELF).write_bytes(selected)
        current.require((ROOT / current.PROFILE).read_bytes() == raw
                        and (ROOT / current.SELF).read_bytes() == selected,
                        'current release profile/source publication readback differs')
    else:
        current.require((ROOT / current.PROFILE).read_bytes() == raw and current.PROFILE_PIN == binding,
                        'current release binding requires explicit regeneration')
    print(json.dumps({'profile': current.PROFILE, **binding, 'source_graphs': len(profile['graphs']),
                      'actual_identity_changes': sum(len(row['changed_identity_nodes']) for row in profile['graphs'].values()),
                      'source_binding_only': True, 'whole_release_qualified': False}, sort_keys=True))


if __name__ == '__main__':
    main()
