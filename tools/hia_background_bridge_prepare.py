"""Select the bridge ABI successor around the complete generation preparer.

Every original statement, guard and publication is recovered by the AST inverse.
Historical generation comparisons receive explicit predecessor buffers; physical
capture records continue to describe the current checkout.
"""
from __future__ import annotations

import argparse
import ast
from copy import deepcopy
import json
from pathlib import Path

from tools import hia_generation_composite_prepare as previous
from tools import hia_background_bridge_successor as bridge

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_background_bridge_prepare.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
require = bridge.require


def selected_function(raw, name):
    original = previous.selected_function(raw, name)
    selected = deepcopy(original)
    if name == 'prepare':
        edits = (
            ('selected = strict.retained_graph(composite.retained_graph(raw, stage, profile=composite_profile), stage, profile=strict_profile)',
             'selected = strict.retained_graph(composite.retained_graph(bridge.retained_graph(raw, stage, profile=bridge_profile), stage, profile=composite_profile), stage, profile=strict_profile)'),
            ('selected = composite.bind_graph(selected, stage, profile=composite_profile)',
             'selected = composite.bind_graph(selected, stage, profile=composite_profile)\n'
             'selected = bridge.bind_graph(selected, stage, profile=bridge_profile)'),
        )
    else:
        edits = ((
            'raw = strict.retained_graph(composite.retained_graph(raw, stage, profile=composite_profile), stage, profile=strict.load_profile(root))',
            'raw = strict.retained_graph(composite.retained_graph(bridge.retained_graph(raw, stage, profile=bridge_profile), stage, profile=composite_profile), stage, profile=strict.load_profile(root))'),)
    parsed = [(ast.parse(before).body, ast.parse(after).body) for before, after in edits]
    for before, after in parsed:
        previous.replace(selected, before, after)
    restored = deepcopy(selected)
    for before, after in reversed(parsed):
        previous.replace(restored, after, before)
    require(previous.dump(restored) == previous.dump(original),
            'complete original generation preparation AST inverse differs')
    return selected


def _selected(root, name):
    from tests.hia_current_caller_input_profile import Capture
    root = Path(root).resolve(strict=True)
    capture = Capture(root)
    require(capture.read(SELF) == EXECUTED_SOURCE
            and capture.read(previous.SELF) == previous.EXECUTED_SOURCE
            and capture.read(bridge.SELF) == bridge.EXECUTED_SOURCE,
            'bridge preparation imported another physical source')
    runtime_verify = previous._runtime_custody(root, capture)
    profile = bridge.load_profile(root, read=capture.read)
    require(all(bridge.pin(capture.read(row['path'])) == row['current'] for row in profile['graphs'].values()),
            'normal bridge preparation requires its reviewed current graphs')
    retained = bridge.retained_reader(capture.read, profile=profile)
    composite_profile = previous.composite.load_profile(root, read=retained)
    selected = selected_function(capture.read(previous.status.SELF), name)
    scope = dict(vars(previous.status))
    scope.update(composite=previous.composite, composite_profile=deepcopy(composite_profile),
                 bridge=bridge, bridge_profile=deepcopy(profile))
    exec(compile(ast.fix_missing_locations(selected), '<background-bridge-preparation-selection>', 'exec'), scope)
    capture.verify()
    runtime_verify()
    return root, capture, profile, scope[name], runtime_verify


def retained_graph(stage, *, root=ROOT):
    root, capture, profile, selected, runtime_verify = _selected(root, 'retained_graph')
    try:
        return selected(stage, root=root)
    finally:
        require(bridge.load_profile(root, read=capture.read) == profile,
                'bridge relation changed during historical graph selection')
        capture.verify()
        runtime_verify()


def prepare(root=ROOT, *, write=False):
    root, capture, profile, selected, runtime_verify = _selected(root, 'prepare')
    try:
        result = selected(root, write=write)
        require(result['retained_graphs_replayed'] == 14
                and result['original_assertions_preserved'] is True
                and result['native_limits_changed'] is False,
                'original complete preparation result changed')
        return {'schema': 'hepta.hia.background-bridge-preparation.v1',
                'retained_preparation': result,
                'bridge_graphs': {stage: row['current'] for stage, row in profile['graphs'].items()},
                'complete_original_function_inverse_verified': True,
                'physical_capture_rewritten': False, 'native_execution_claimed': False,
                'whole_native_delivery_qualified': False}
    finally:
        require(bridge.load_profile(root, read=capture.read) == profile,
                'bridge relation changed during preparation')
        capture.verify()
        runtime_verify()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    print(json.dumps(prepare(args.root, write=args.write), sort_keys=True))


if __name__ == '__main__':
    main()
