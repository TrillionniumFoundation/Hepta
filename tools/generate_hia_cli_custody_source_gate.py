"""Bind the unchanged 21 CLI custody tests to their complete be1a7 Git inputs."""
from __future__ import annotations
import argparse
import base64
import json
from pathlib import Path
import re
import stat
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import generate_hia_native_final_consumer_successor as author
from tools import hia_cli_custody_source_gate as gate


def generate(*, source_base=None, write=False, replace_pending=False):
    gate.require(not replace_pending or write, 'pending CLI comparison replacement requires write mode')
    previous = None
    if (ROOT / gate.PROFILE).exists():
        previous_raw = (ROOT / gate.PROFILE).read_bytes()
        gate.require(gate.PROFILE_PIN is not None and gate.pin(previous_raw) == gate.PROFILE_PIN,
                     'existing CLI source profile is not completely bound')
        previous = json.loads(previous_raw)
        if source_base is None and not replace_pending:
            source_base = previous['source_base']['head']
    source_git = author.git_index(source_base or 'HEAD')
    historical_git = author.git_index(gate.HISTORICAL_HEAD)
    old, base = historical_git['entries'], source_git['entries']
    def historical(name):
        return author.blob(old[name]['blob'])
    names = gate.source_names(old, historical('tools/hia_selfhost_contract.py'), historical('MANIFEST.in'))
    retained, current, relations, absent = {}, {}, {}, {}
    for name in names:
        prior = historical(name)
        retained[name] = {**gate.pin(prior), 'mode': int(old[name]['mode'], 8) & 0o777}
        if name in base:
            raw = (ROOT / name).read_bytes()
            mode = stat.S_IMODE((ROOT / name).stat().st_mode)
            gate.require(gate.lineage.git_hash('blob', raw) == base[name]['blob']
                         and mode == int(base[name]['mode'], 8) & 0o777,
                         'complete current CLI source differs from the selected Git base: ' + name)
            current[name] = {**gate.pin(raw), 'mode': mode}
            if prior != raw:
                relations[name] = author.relation(name, prior, raw)
        else:
            gate.require(not (ROOT / name).exists() and not (ROOT / name).is_symlink(),
                         'retired CLI comparison input became physical: ' + name)
            absent[name] = {'pin': gate.pin(prior), 'base64': base64.b64encode(prior).decode('ascii')}
    ids = gate.test_ids({name: historical(name) for name in gate.TEST_FILES})
    gate.require(all((ROOT / name).read_bytes() == historical(name) for name in gate.TEST_FILES),
                 'the complete original CLI test files changed')
    history = {'schema': gate.SCHEMA + '.history', 'historical_git': historical_git,
        'source_base_git': source_git, 'names': names, 'current': current,
        'retained': retained, 'relations': relations, 'absent': absent}
    payload = gate.canonical(history)
    gate.require(len(payload) <= gate.package.MAX_BYTES, 'CLI source history exceeds its full-source bound')
    packed = author.compressed(payload)
    profile = {'schema': gate.SCHEMA, 'scope': 'SOURCE_COMPARISON_ONLY',
        'reader_template': gate.pin(gate.reader_template((ROOT / gate.SELF).read_bytes())),
        'source_base': {key: source_git[key] for key in ('head', 'tree')},
        'historical_source': {key: historical_git[key] for key in ('head', 'tree')},
        'support': {name: gate.pin((ROOT / name).read_bytes()) for name in (gate.AUTHOR, gate.TEST)},
        'readers': {name: gate.pin(raw) for name, raw in gate.READER_BYTES.items()},
        'history': {'path': gate.HISTORY, 'raw': gate.pin(payload), 'compressed': gate.pin(packed)},
        'original_ids': ids, 'original_tests': gate.TEST_FILES, 'qualification': gate.QUALIFICATION}
    raw = gate.canonical(profile)
    if write:
        if previous is not None:
            gate.require(replace_pending and previous['historical_source'] == profile['historical_source']
                         and previous['original_ids'] == ids and previous['original_tests'] == gate.TEST_FILES
                         and previous['qualification'] == profile['qualification']
                         and gate.pin((ROOT / gate.HISTORY).read_bytes()) == previous['history']['compressed'],
                         'pending CLI comparison replacement changed an original test or qualification')
        else:
            gate.require(not replace_pending and not (ROOT / gate.HISTORY).exists(),
                         'initial CLI source comparison found unexpected prior bytes')
        updated, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$',
            ('PROFILE_PIN = ' + repr(gate.pin(raw))).encode(), (ROOT / gate.SELF).read_bytes())
        gate.require(count == 1, 'one complete CLI source profile binding required')
        (ROOT / gate.HISTORY).write_bytes(packed)
        (ROOT / gate.PROFILE).write_bytes(raw)
        (ROOT / gate.SELF).write_bytes(updated)
    else:
        gate.require((ROOT / gate.PROFILE).read_bytes() == raw and (ROOT / gate.HISTORY).read_bytes() == packed,
                     'complete CLI custody source relation regeneration differs')
    return {'profile': gate.pin(raw), 'history': profile['history'], 'historical_source': profile['historical_source'],
            'current_source_base': profile['source_base'], 'complete_inputs': len(names),
            'source_relations': len(relations), 'absent_inputs': len(absent), 'original_controls': len(ids),
            'qualification': gate.QUALIFICATION}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-base')
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--replace-pending', action='store_true')
    args = parser.parse_args()
    print(json.dumps(generate(source_base=args.source_base, write=args.write,
                              replace_pending=args.replace_pending), sort_keys=True))
