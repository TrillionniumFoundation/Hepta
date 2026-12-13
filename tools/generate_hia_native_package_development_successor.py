"""Author complete package comparison relations from committed source only."""
from __future__ import annotations

import argparse
from difflib import SequenceMatcher
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_native_package_development_successor as successor


def git(*args):
    return subprocess.check_output(['/usr/bin/git', '--no-replace-objects', '-C', str(ROOT), *args],
        env={**os.environ, 'GIT_NO_LAZY_FETCH': '1', 'GIT_OPTIONAL_LOCKS': '0'}, timeout=30)


def relation(name, before, after):
    left, right = before.splitlines(keepends=True), after.splitlines(keepends=True)
    def positions(lines):
        result = [0]
        for line in lines:
            result.append(result[-1] + len(line))
        return result
    a, b = positions(left), positions(right)
    edits = [{'old_offset': a[i], 'new_offset': b[k],
              'old_hex': before[a[i]:a[j]].hex(), 'new_hex': after[b[k]:b[l]].hex()}
             for kind, i, j, k, l in SequenceMatcher(None, left, right, autojunk=False).get_opcodes()
             if kind != 'equal']
    row = {'path': name, 'before': successor.pin(before), 'after': successor.pin(after), 'edits': edits}
    successor.require(successor.engine.project(after, row, reverse=True) == before
        and successor.engine.project(before, row, reverse=False) == after,
        'complete package comparison source replay differs: ' + name)
    return row


def predecessors(physical):
    inputs = {}
    for name, expected in successor.PARENTS.items():
        raw = (ROOT / name).read_bytes()
        successor.require(successor.pin(raw) == expected, 'complete predecessor relation changed: ' + name)
        inputs[name] = raw
    successor.checked_catalog_additions(lambda name: inputs[name])
    retained = successor.checked_retained_catalog_comparison(
        git('show', successor.SCALAR_CATALOG_SOURCE_BASE['head'] + ':' + successor.PROFILE))
    legacy_raw = (ROOT / successor.original.PROFILE).read_bytes()
    successor.require(successor.pin(legacy_raw) == successor.IMMUTABLE[successor.original.PROFILE],
                      'complete original optional comparison differs')
    legacy = json.loads(legacy_raw, object_pairs_hook=successor.pairs)
    borrowed, primitive = (json.loads(inputs[name]) for name in (
        'tests/fixtures/hia_typed_borrowed_package_source_successor_v1.json',
        'tests/fixtures/hia_primitive_archive_package_source_successor_v1.json'))
    result = {}
    for name in successor.COMPARISONS:
        raw = physical[name]
        if name == successor.SOURCE:
            layers = (primitive, borrowed)
        else:
            # The actual stage-37 author no longer has the old final reader's
            # stage-36 pin. Preserve that reader and use its already frozen
            # whole catalog relation only in this named historical data domain.
            successor.catalog_predecessor(raw, cold=name == successor.COLD_FILES)
            current = successor.scalar_catalog_predecessor(raw, cold=name == successor.COLD_FILES)
            row = retained['source_relations'][name]
            prior = successor.engine.project(current, row, reverse=True)
            successor.require(successor.engine.project(prior, row, reverse=False) == current
                              and successor.history.pin(prior) == legacy['unchanged_inputs'][name],
                              'complete retained public catalog replay differs: ' + name)
            result[name] = prior
            continue
        for layer in layers:
            row = layer['source_relations'][name]
            prior = successor.engine.project(raw, row, reverse=True)
            successor.require(successor.engine.project(prior, row, reverse=False) == raw,
                              'complete existing package predecessor replay differs: ' + name)
            raw = prior
        result[name] = raw
    for name in successor.CONTROLS:
        raw = git('show', successor.BASE_COMMIT + ':' + name)
        successor.require(successor.pin(raw) == successor.CONTROL_PINS[name],
                          'complete original package control Git blob differs: ' + name)
        result[name] = raw
    return result


def generate(*, write=False, replace_pending=False):
    bound_path = ROOT / successor.PROFILE
    successor.require(not replace_pending or write, 'pending replacement requires explicit write mode')
    ref = 'HEAD'
    if not write:
        raw = bound_path.read_bytes()
        successor.require(successor.PROFILE_PIN is not None and successor.pin(raw) == successor.PROFILE_PIN,
                          'default package comparison check requires its complete bound profile')
        ref = json.loads(raw)['source_base']['head']
    head = git('rev-parse', ref).decode().strip()
    tree = git('rev-parse', head + '^{tree}').decode().strip()
    names = successor.COMPARISONS + successor.CONTROLS
    physical = {name: (ROOT / name).read_bytes() for name in (*names, *successor.CATALOG_INPUTS)}
    for name, raw in physical.items():
        successor.require(git('show', head + ':' + name) == raw,
                          'commit complete comparison source before authoring: ' + name)
    for name in (successor.SELF, successor.AUTHOR, successor.TEST, successor.DOCUMENT):
        actual, committed = (ROOT / name).read_bytes(), git('show', head + ':' + name)
        if name == successor.SELF:
            actual, committed = successor.template(actual), successor.template(committed)
        successor.require(actual == committed, 'commit complete comparison support before authoring: ' + name)
    before = predecessors(physical)
    value = {'schema': successor.SCHEMA, 'scope': successor.SCOPE, 'status': successor.STATUS,
        'base_commit': successor.BASE_COMMIT, 'source_base': {'head': head, 'tree': tree},
        'additions': list(successor.ADDITIONS), 'parents': successor.PARENTS,
        'immutable': successor.IMMUTABLE, 'control_pins': successor.CONTROL_PINS,
        'reader_template': successor.pin(successor.template((ROOT / successor.SELF).read_bytes())),
        'support': {name: successor.pin((ROOT / name).read_bytes())
                    for name in (successor.AUTHOR, successor.TEST, successor.DOCUMENT)},
        'source_relations': {name: relation(name, before[name], physical[name]) for name in names},
        'qualification': successor.QUALIFICATION}
    raw = successor.canonical(value)
    if write:
        if bound_path.exists() and bound_path.read_bytes() != raw:
            prior_raw = bound_path.read_bytes()
            prior = json.loads(prior_raw, object_pairs_hook=successor.pairs)
            successor.require(replace_pending and successor.pin(prior_raw) == successor.PROFILE_PIN
                              and prior['schema'] == successor.SCHEMA
                              and prior['status'] == successor.STATUS
                              and prior['qualification'] == successor.QUALIFICATION,
                              'refuse replacing another or admitted profile; explicit pending re-freeze required')
        bound_path.write_bytes(raw)
        path = ROOT / successor.SELF
        updated, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$',
            ('PROFILE_PIN = ' + repr(successor.pin(raw))).encode(), path.read_bytes())
        successor.require(count == 1, 'one package comparison binding required')
        path.write_bytes(updated)
    else:
        successor.require(bound_path.read_bytes() == raw and successor.PROFILE_PIN == successor.pin(raw),
                          'complete package comparison profile is stale')
    return {'schema': successor.SCHEMA, 'status': successor.STATUS,
            'profile': successor.pin(raw), 'source_base': value['source_base'],
            'qualification': successor.QUALIFICATION}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--replace-pending', action='store_true')
    args = parser.parse_args()
    print(json.dumps(generate(write=args.write, replace_pending=args.replace_pending), sort_keys=True))


if __name__ == '__main__':
    main()
