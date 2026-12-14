"""Freeze current NDU source relations from original Git bytes and native calls."""
from __future__ import annotations

import argparse
from difflib import SequenceMatcher
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_current_ndu_compiler_binding as current
from tools.generate_hia_current_compiler_source_successor import git_blob


def relation(before, after, *, graph=False):
    result = {'before': current.pin(before), 'after': current.pin(after), 'edits': []}
    if graph:
        before_count, old = current.graphs.parse_graph(before)
        after_count, new = current.graphs.parse_graph(after)
        current.require(before_count == after_count and len(old) == len(new), 'complete graph topology differs')
        at = 24
        for left, right in zip(old, new, strict=True):
            current.require(left[:3] == right[:3] and len(left[3]) == len(right[3]), 'graph changed an operation or extent')
            at += 32 + 8 * len(left[2])
            if left != right:
                result['edits'].append({'old_offset': at, 'new_offset': at,
                                        'old_hex': left[3].hex(), 'new_hex': right[3].hex()})
            at += len(left[3])
        current.require(at == len(before) == len(after), 'complete graph extent differs')
    else:
        old, new = before.splitlines(keepends=True), after.splitlines(keepends=True)
        left_offsets, right_offsets = [0], [0]
        for item in old:
            left_offsets.append(left_offsets[-1] + len(item))
        for item in new:
            right_offsets.append(right_offsets[-1] + len(item))
        for tag, a, b, c, d in SequenceMatcher(a=old, b=new, autojunk=False).get_opcodes():
            if tag != 'equal':
                result['edits'].append({'old_offset': left_offsets[a], 'new_offset': right_offsets[c],
                                        'old_hex': b''.join(old[a:b]).hex(), 'new_hex': b''.join(new[c:d]).hex()})
    current.require(current.project(before, result, reverse=False) == after
                    and current.project(after, result, reverse=True) == before,
                    'complete byte relation forward/inverse differs')
    return result


def create():
    report_raw, calls_raw = ((ROOT / name).read_bytes() for name in (current.OBSERVATION, current.CALLS))
    report = json.loads(report_raw)
    current.require(report['passed'] is True and report['actual_executed_function_code_verified'] is True,
                    'actual complete current NDU construction is absent')
    previous, previous_git = {}, {}
    for name in (current.RANK, current.GRAPH, current.POLICY):
        previous[name], previous_git[name] = git_blob(current.BASE, name)
    sources, source_git = {}, {}
    for name in current.SOURCES:
        old, old_git = git_blob(current.SOURCE_BASE, name)
        actual, new_git = git_blob(current.BASE, name)
        current.require((ROOT / name).read_bytes() == actual, 'complete current NDU source differs from Git')
        sources[name] = old
        source_git[name] = {'before': old_git, 'after': new_git}
    rank = current.rank_forward(previous[current.RANK], report)
    old_read = lambda name: sources[name] if name in sources else previous[name] if name in previous else (ROOT / name).read_bytes()
    new_read = lambda name: rank if name == current.RANK else (ROOT / name).read_bytes()
    current.require(current.author_policy(old_read, profile_name='constructor-dispatch-v99', rank_pin=current.OLD_RANK)
                    == previous[current.POLICY], 'complete original package author replay differs from Git')
    policy = current.author_policy(new_read, profile_name=current.PROFILE_NAME, rank_pin=current.pin(rank))
    graph, edits = current.graph_forward(previous[current.GRAPH], previous[current.RANK], rank)
    current.require(current.author_graph(old_read) == previous[current.GRAPH]
                    and current.author_graph(new_read) == graph,
                    'complete original/current NDU graph author replays differ')
    outputs = {current.RANK: rank, current.GRAPH: graph, current.POLICY: policy}
    retained = {*report['executed_sources'], current.PACKAGE_AUTHOR, current.GRAPH_AUTHOR,
                'tools/hia_audit_package_successor.py', 'tools/hia_native_toolchain_binding.py',
                'tools/hia_ndu_rank_release.py', 'tools/hia_ndu_evaluator_release.py',
                'tools/generate_hia_release_stage_recipes.py', 'hepta/hia_agent_assembly.py',
                'tools/generate_hia_cold_sha256_stream.py', 'tools/generate_hia_sha256.py',
                'tools/generate_hia_selfhost.py', 'tools/generate_hia_worker_config_json.py',
                current.LEAF, current.OBSERVER}
    result = {'schema': 'hepta.hia.current-ndu-compiler-binding.v1',
              'profile': current.PROFILE_NAME, 'base_commit': current.BASE,
              'source_base_commit': current.SOURCE_BASE, 'graph_nodes': 1211,
              'publications': 8, 'source_files': 89, 'package_inputs': 99,
              'native_authority_paths_added': [], 'observation': current.pin(report_raw),
              'calls': current.pin(calls_raw), 'relations': {}, 'source_relations': {},
              'graph_edits': edits, 'git_previous_blobs': previous_git,
              'git_source_blobs': source_git, 'retained_inputs': {},
              'executed_sources': {name: row['source'] for name, row in report['executed_sources'].items()},
              **{name: False for name in current.FALSE_CLAIMS}}
    for name, raw in outputs.items():
        current.require((ROOT / name).read_bytes() in (previous[name], raw),
                        'physical source differs from both complete NDU endpoints')
        result['relations'][name] = relation(previous[name], raw, graph=name == current.GRAPH)
    for name, raw in sources.items():
        result['source_relations'][name] = relation(raw, (ROOT / name).read_bytes())
    for name in sorted(retained):
        raw = (ROOT / name).read_bytes()
        if name not in (current.OBSERVER, current.compiler.SELF):
            original, _ = git_blob(current.BASE, name)
            current.require(raw == original, 'original complete NDU execution source differs: ' + name)
        result['retained_inputs'][name] = current.pin(raw)
    own = (ROOT / current.SELF).read_bytes()
    result['reader_template'] = current.pin(current.template(own))
    current.checked_observation(lambda name: (ROOT / name).read_bytes(), result)
    return result, own


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    value, own = create()
    raw = current.canonical(value)
    identity = current.pin(raw)
    if args.write:
        selected, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$', ('PROFILE_PIN = ' + repr(identity)).encode(), own)
        current.require(count == 1 and current.template(selected) == current.template(own), 'profile source selection differs')
        (ROOT / current.PROFILE).write_bytes(raw)
        (ROOT / current.SELF).write_bytes(selected)
    else:
        current.require((ROOT / current.PROFILE).read_bytes() == raw and current.PROFILE_PIN == identity,
                        'current NDU profile requires explicit regeneration')
    print(json.dumps({'profile': current.PROFILE, **identity, 'graph_identity_changes': len(value['graph_edits']),
                      'source_relations': len(value['source_relations']), 'whole_release_qualified': False}, sort_keys=True))


if __name__ == '__main__':
    main()
