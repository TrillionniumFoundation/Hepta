"""Bind three observed component identities while retaining every graph check.

All three lengths are unchanged. The original wrapper-length view is used
twice by its ELF header comparison; that comparison and every operand stay
byte-for-byte intact. Every complete graph has an exact predecessor inverse.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
from tools import hia_current_llvm_public_component_layout as layout
from tools import hia_current_release_toolchain_binding as previous

SELF = 'tools/hia_current_llvm_component_identity.py'
OBSERVER = 'tools/qualify_hia_current_llvm_component_layout.py'
OBSERVATION = 'docs/HIA_CURRENT_LLVM_COMPONENT_LAYOUT_NATIVE_V1.json'
OBSERVATION_PIN = {'bytes': 26164, 'sha256': 'b1f62d26ffa54fd9b7217ff349a07e221fd36e052c6a4a85a731ca97a7f06471'}
GRAPH = 'examples/hia_bootstrap/release_stage_llvm_public.hiastd'
PREVIOUS_GRAPH = {'bytes': 96804, 'sha256': '3fa58a5f40046b31e04327d51893c461d703328b30d632659004930ebb2fda34'}
CURRENT_GRAPH = {'bytes': 96804, 'sha256': 'e22d3271f08f6a9f4a64bd3e32b87040656d3f62b40afc94dd6d690b9913752a'}
LITERALS = ((1035, 700, 109, 'source'), (1041, 704, 121, 'flat'), (1593, 1094, 1088, 'filter'))


def read(name):
    return layout.compiler._read(ROOT / name)[0]


def observation():
    layout.compiler._verify_module(sys.modules[__name__], read(SELF))
    raw = read(OBSERVATION)
    layout.require(layout.pin(raw) == OBSERVATION_PIN, 'complete actual native component evidence differs')
    report = json.loads(raw, object_pairs_hook=layout.compiler._unique)
    layout.require(layout.canonical(report) == raw and report['passed'] is True
        and report['schema'] == 'hepta.hia.current-llvm-component-layout-native.v1'
        and report['scope'] == 'COMPLETE_COMPONENT_PACKET_AND_ORIGINAL_REFUSAL_CONTROLS'
        and report['source_before'] == report['source_after']
        and report['source_before']['commit'] == '8149f4a5bc0debb230980a3093867bb34e25912f'
        and report['budget_seconds'] == 1830 and report['per_native_call_seconds'] == 120
        and report['observer'] == layout.pin(read(OBSERVER))
        and report['source_relation'] == layout.PROFILE_PIN
        and report['source_builder'] == previous.load_profile(ROOT)['current_builder']
        and report['complete_predecessor_native_baseline_verified'] is True
        and report['two_current_packet_executions_identical'] is True
        and report['complete_unchanged_output_roles'] == 54
        and all(report[key] is False for key in ('original_native_runner_changed',
            'whole_cold_qualified', 'whole_release_qualified', 'whole_program_retirement', 'semantic_groups_rerun')),
        'native component scope, source or original limits differ')
    layout.predecessor(read(layout.SOURCE))
    calls = report['native_calls']
    layout.require(len(calls) == 20 and [row['ordinal'] for row in calls] == list(range(20))
        and all(row['sealed_memfd'] is True and row['per_call_limit_seconds'] == 120
            and row['environment'] == {'PATH': ''} and 0 <= row['elapsed_seconds'] <= 120
            and row['stderr'] == layout.pin(b'') for row in calls)
        and all(row['returncode'] == 0 for row in calls[:10])
        and all(row['returncode'] == 2 and row['stdout'] == layout.pin(b'') for row in calls[10:])
        and len(report['cases']) == 12 and all(row['passed'] is True for row in report['cases']),
        'complete actual construction, comparison or refusal call inventory differs')
    layout.require(all(calls[index]['stdin'] == layout.CURRENT_SOURCE
            and calls[index]['stdout'] == report['component_flat'] for index in (3, 4))
        and calls[6]['stdout'] == report['component_filter']
        and all(calls[index]['image'] == report['component_filter']
            and calls[index]['stdout'] == report['current_packet'] for index in (8, 9)),
        'complete current native compilation and packet lineage differs')
    boundary = report['native_flat_boundaries']
    layout.require(boundary['passed'] is True and boundary['flat'] == report['component_flat']
        and boundary['expected'] == report['current_packet']
        and [(row['name'], row['capacity'], row['returncode']) for row in boundary['cases']]
            == [('short-output', 7796127, 4294967294), ('exact-output', 7796128, 7796128),
                ('spare-output', 7796256, 7796128)]
        and all(row['passed'] is True and row['complete_output_and_tail_checked'] is True for row in boundary['cases'])
        and report['flat_boundary_process']['returncode'] == 0
        and report['flat_boundary_process']['timeout_seconds'] == 120,
        'independent native output bound or untouched guard differs')
    receipt = json.loads(read(layout.RECEIPT))
    original_module = next(row for row in receipt['modules'] if row['path'] == layout.SOURCE)
    before = {'source': layout.PREVIOUS_SOURCE, 'flat': original_module['flat'],
              'filter': receipt['wrappers']['program_llvm_public_depot_components']}
    after = {'source': layout.CURRENT_SOURCE, 'flat': report['component_flat'],
             'filter': report['component_filter']}
    layout.require(all(before[role]['bytes'] == after[role]['bytes'] for role in before),
                   'this component identity relation cannot change original lengths')
    return before, after


def transform(raw, before, after):
    count, nodes = previous.toolchain.parse_graph(raw)
    layout.require(count == 1 and len(nodes) == 1650 and sum(row[0] == 8 for row in nodes) == 513
                   and previous.toolchain.encode_graph(count, nodes) == raw,
                   'complete original LLVM graph shape differs')
    result = list(nodes)
    for index, handle, subject, role in LITERALS:
        left, right = (bytes.fromhex(side[role]['sha256']) for side in (before, after))
        layout.require(nodes[index] == (12, handle, (), left)
            and nodes[index - 1] == (13, handle - 1, (subject,), b'')
            and nodes[index + 1] == (8, 0, (handle - 1, handle), b''),
            'complete original typed SHA view or comparison differs')
        result[index] = (12, handle, (), right)
    layout.require([i for i, (a, b) in enumerate(zip(nodes, result, strict=True)) if a != b]
        == [row[0] for row in LITERALS]
        and all(a[:3] == b[:3] for a, b in zip(nodes, result, strict=True)),
        'a graph operation, operand, length or unrelated assertion changed')
    return previous.toolchain.encode_graph(count, result)


def forward(raw):
    before, after = observation()
    layout.require(layout.pin(raw) == PREVIOUS_GRAPH
        == previous.load_profile(ROOT)['graphs']['llvm_public']['current'],
        'complete retained compiler-bound LLVM graph differs')
    selected = transform(raw, before, after)
    layout.require(layout.pin(selected) == CURRENT_GRAPH and transform(selected, after, before) == raw,
                   'complete current graph or source inverse differs')
    return selected


def predecessor(raw):
    before, after = observation()
    layout.require(layout.pin(raw) == CURRENT_GRAPH, 'complete current component-bound graph differs')
    original = transform(raw, after, before)
    layout.require(layout.pin(original) == PREVIOUS_GRAPH and forward(original) == raw,
                   'complete predecessor graph or forward replay differs')
    return original
