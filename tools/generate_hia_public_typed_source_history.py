"""Record complete current source endpoints over the immutable CP predecessor.

This author writes only a new source-history fixture and its own reader's exact
fixture pin. It does not synthesize a native contract or transfer qualification.
"""
from __future__ import annotations
import argparse
from difflib import SequenceMatcher
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_public_typed_source_profile as current
from tools import hia_public_typed_source_history as history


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
             for op, i, j, k, l in SequenceMatcher(None, left, right, autojunk=False).get_opcodes()
             if op != 'equal']
    row = {'path': name, 'before': history.mapping_pin(before),
           'after': history.mapping_pin(after), 'edits': edits}
    current.require(history.splices.project(after, row, reverse=True) == before
                    and history.splices.project(before, row, reverse=False) == after,
                    'complete source-history endpoint replay differs')
    return row


def generate(root=ROOT, *, write=False):
    root = Path(root).resolve(strict=True)
    current.require(root == ROOT, 'source-history author requires its executing checkout')
    current.inverse_authority((root / current.AUTHORITY).read_bytes())
    current.inverse_cold((root / current.COLD_FILES).read_bytes())
    before_sources = {}
    for name in history.RELATION_PATHS:
        raw = subprocess.check_output(['/usr/bin/git', '--no-replace-objects', '-C', str(root),
            'show', history.BASE_COMMIT + ':' + name])
        before_sources[name] = raw
    old = history.previous.load_relation()['worker_records']
    for role, name in history.WORKER_PATHS.items():
        current.require(history.mapping_pin(before_sources[name]) == old[role]['after'],
                        'actual CP Git Worker blob differs from full typed predecessor')
    current.require(current.pin(before_sources[history.OWNER]) == history.frontend.OWNER_AFTER,
                    'actual CP Git release owner differs from full typed predecessor')
    current.require(before_sources[history.GATE_ALIAS] == before_sources[history.GATE_PRODUCT]
                    and current.pin(before_sources[history.GATE_ALIAS]) == history.PARENT_GATE_PIN,
                    'complete CP gate and non-authority alias predecessor differ')
    with current.custody(root, sources=history.RELATION_PATHS) as captured:
        current.require(captured[history.GATE_ALIAS][0] == captured[history.GATE_PRODUCT][0],
                        'actual full cold gate alias differs from native product')
        relations = {name: relation(name, before_sources[name], captured[name][0])
                     for name in history.RELATION_PATHS}
        value = {'schema': history.SCHEMA, 'base_commit': history.BASE_COMMIT,
            'native_source_profile': current.PROFILE, 'source_count': current.SOURCE_COUNT,
            'parent_source_count': current.PARENT_SOURCE_COUNT,
            'source_authority': dict(zip(('bytes', 'sha256'), current.AUTHORITY_PIN)),
            'parent_authority': dict(zip(('bytes', 'sha256'), current.PARENT_AUTHORITY_PIN)),
            'cold_catalog': dict(zip(('bytes', 'sha256'), current.COLD_PIN)),
            'native_additions': list(current.ADDITIONS), 'relations': relations,
            'physical_capture_rewritten': False, 'native_execution_claimed': False,
            'whole_cold_qualified': False, 'whole_native_delivery_qualified': False}
        raw = history.canonical(value)
    path = root / history.PROFILE
    if write:
        if path.exists():
            current.require(path.read_bytes() == raw, 'refuse replacing different source-history evidence')
        else:
            with path.open('xb') as stream:
                stream.write(raw)
        helper = root / history.SELF
        source = helper.read_bytes()
        replacement = ('PROFILE_PIN = ' + repr(history.mapping_pin(raw))).encode()
        selected, count = re.subn(rb'(?m)^PROFILE_PIN = (?:None|\{[^\n]*\})$', replacement, source)
        current.require(count == 1, 'one exact source-history profile pin required')
        helper.write_bytes(selected)
    else:
        current.require(path.read_bytes() == raw and history.PROFILE_PIN == history.mapping_pin(raw),
                        'complete source-history author output or reader pin differs')
        history.validate_current()
    return {'profile': history.PROFILE, **history.mapping_pin(raw), 'relations': len(relations),
            'native_execution_claimed': False, 'whole_cold_qualified': False,
            'whole_native_delivery_qualified': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    print(json.dumps(generate(args.source, write=args.write), sort_keys=True))


if __name__ == '__main__':
    main()
