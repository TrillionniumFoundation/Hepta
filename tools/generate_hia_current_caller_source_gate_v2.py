"""Author a new caller comparison domain without changing older authorities."""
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
from tools import hia_current_caller_source_gate_v2 as gate


def committed_input(capture, index, name, *, template=None):
    """Bind current support to its complete declared Git bytes and mode."""
    gate.require(name in index and index[name]['kind'] == 'blob',
                 'complete actual caller input is absent from the selected Git base: ' + name)
    raw = capture.take(name)
    entry = index[name]
    mode = stat.S_IMODE(capture.files[capture.root / name][1][2])
    gate.require(mode == int(entry['mode'], 8) & 0o777,
                 'complete actual caller input mode differs from the selected Git base: ' + name)
    if template is None:
        matches = gate.lineage.git_hash('blob', raw) == entry['blob']
    else:
        matches = template(raw) == template(author.blob(entry['blob']))
    gate.require(matches,
                 'complete actual caller input differs from the selected Git base: ' + name)
    return raw


def generate(*, retained_source=None, source_base=None, write=False, replace_pending=False):
    gate.require(not replace_pending or write,
                 'pending source comparison replacement requires explicit write mode')
    if (source_base is None and (ROOT / gate.PROFILE).exists()
            and gate.PROFILE_PIN is not None and not replace_pending):
        bound = (ROOT / gate.PROFILE).read_bytes()
        gate.require(gate.PROFILE_PIN is not None and gate.pin(bound) == gate.PROFILE_PIN,
                     'existing caller source profile is not completely bound')
        source_base = json.loads(bound)['source_base']['head']
    source_base = source_base or 'HEAD'
    historical_git = author.git_index(gate.HISTORICAL_HEAD)
    source_git = author.git_index(source_base)
    gate.require(historical_git['tree'] == gate.HISTORICAL_TREE,
                 'complete original caller Git tree differs')
    old, base = historical_git['entries'], source_git['entries']
    capture = gate.package.Capture(ROOT)
    reader = committed_input(capture, base, gate.SELF, template=gate.reader_template)
    support = {name: gate.pin(committed_input(capture, base, name)) for name in gate.SUPPORT}
    readers = {}
    for module in gate.READERS:
        name = Path(module.__file__).resolve().relative_to(ROOT).as_posix()
        readers[name] = gate.pin(committed_input(capture, base, name))
    selected_root = Path(retained_source).resolve(strict=True) if retained_source else None

    def historical(name):
        entry = old[name]
        raw = ((selected_root / name).read_bytes() if selected_root is not None
               else author.blob(entry['blob']))
        gate.require(gate.lineage.git_hash('blob', raw) == entry['blob'],
                     'complete historical caller authoring input differs: ' + name)
        return raw

    original_raw = committed_input(capture, base, gate.ORIGINAL_PLAN)
    gate.require(gate.pin(original_raw) == gate.ORIGINAL_PLAN_PIN,
                 'original complete 183-control plan differs')
    original = json.loads(original_raw)
    partitions = gate.partition(original['test_ids'])
    names = set(gate.lineage.literal_inventory(historical('tools/hia_selfhost_contract.py'),
                                               'SOURCE_FILES'))
    names.update(gate.package.manifest_names(historical('MANIFEST.in')))
    # Retain both complete original source and source-distribution domains,
    # the generated contract, and all project Python import sources. No fallback
    # to the current repository is permitted in the comparison process.
    names.update({'docs/HIA_SELFHOST_CORE_SUPPORT.json', 'hepta/__init__.py'})
    names.update(name for name in old if name.endswith('.py')
                 and name.split('/', 1)[0] in ('hepta', 'tests', 'tools'))
    gate.require(names <= set(old), 'original complete caller input is absent from its Git tree')
    current, retained, relations, absent = {}, {}, {}, {}
    unchanged_methods = {}
    for name in sorted(names):
        previous = historical(name)
        retained[name] = {**gate.pin(previous), 'mode': int(old[name]['mode'], 8) & 0o777}
        if name in base:
            raw = committed_input(capture, base, name)
            mode = stat.S_IMODE(capture.files[ROOT / name][1][2])
            current[name] = {**gate.pin(raw), 'mode': mode}
            if previous != raw:
                relations[name] = author.relation(name, previous, raw)
        else:
            gate.require(not (ROOT / name).exists() and not (ROOT / name).is_symlink(),
                         'retired comparison input is physical: ' + name)
            absent[name] = {'pin': gate.pin(previous),
                            'base64': base64.b64encode(previous).decode('ascii')}
    for identity in partitions['retained']:
        name = identity.rsplit('.', 2)[0].replace('.', '/') + '.py'
        previous = gate.method_source(historical(name), identity)
        actual = gate.method_source(capture.take(name), identity)
        gate.require(actual == previous, 'original retained assertion changed: ' + identity)
        unchanged_methods[identity] = gate.pin(actual)
    history = {'schema': gate.SCHEMA + '.history', 'source_base_git': source_git,
               'historical_git': historical_git, 'names': sorted(names),
               'current': current, 'retained': retained, 'relations': relations, 'absent': absent}
    payload = gate.canonical(history)
    gate.require(len(payload) <= gate.package.MAX_BYTES, 'complete caller history exceeds its bound')
    packed = author.compressed(payload)
    profile = {'schema': gate.SCHEMA, 'scope': 'SOURCE_COMPARISON_ONLY',
        'reader_template': gate.pin(gate.reader_template(reader)),
        'source_base': {key: source_git[key] for key in ('head', 'tree')},
        'historical_source': {'head': gate.HISTORICAL_HEAD, 'tree': gate.HISTORICAL_TREE},
        'original_plan': {'path': gate.ORIGINAL_PLAN, **gate.ORIGINAL_PLAN_PIN},
        'partitions': partitions, 'unchanged_methods': unchanged_methods,
        'support': support,
        'readers': readers,
        'history': {'path': gate.HISTORY, 'compressed': gate.pin(packed), 'raw': gate.pin(payload)},
        'qualification': gate.QUALIFICATION}
    raw = gate.canonical(profile)
    capture.verify()
    if write:
        # This is a new versioned relation. Older caller profiles and every
        # original fixed authority remain untouched.
        if (ROOT / gate.PROFILE).exists() and gate.PROFILE_PIN is None:
            gate.require((ROOT / gate.PROFILE).read_bytes() == gate.canonical(gate.PENDING)
                         and (ROOT / gate.HISTORY).read_bytes() == author.compressed(gate.canonical(gate.PENDING)),
                         'unsealed caller comparison template differs')
        elif (ROOT / gate.PROFILE).exists():
            prior_raw = (ROOT / gate.PROFILE).read_bytes()
            gate.require(replace_pending and gate.pin(prior_raw) == gate.PROFILE_PIN,
                         'replacing a pending comparison requires its exact existing profile')
            prior = json.loads(prior_raw)
            gate.require(prior['schema'] == gate.SCHEMA
                         and prior['qualification'] == gate.QUALIFICATION
                         and prior['historical_source'] == profile['historical_source']
                         and prior['original_plan'] == profile['original_plan']
                         and prior['partitions'] == profile['partitions']
                         and prior['unchanged_methods'] == profile['unchanged_methods']
                         and gate.pin((ROOT / gate.HISTORY).read_bytes()) == prior['history']['compressed'],
                         'pending comparison replacement changed an original authority or assertion')
        else:
            gate.require(not replace_pending and not (ROOT / gate.HISTORY).exists(),
                         'initial caller comparison authoring has unexpected prior data')
        (ROOT / gate.HISTORY).write_bytes(packed)
        (ROOT / gate.PROFILE).write_bytes(raw)
        updated, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$',
            ('PROFILE_PIN = ' + repr(gate.pin(raw))).encode(), reader)
        gate.require(count == 1, 'one complete caller source profile binding required')
        (ROOT / gate.SELF).write_bytes(updated)
    else:
        gate.require((ROOT / gate.PROFILE).read_bytes() == raw
                     and (ROOT / gate.HISTORY).read_bytes() == packed,
                     'complete caller comparison source domain differs')
    return {'profile': gate.pin(raw), 'history': profile['history'],
            'complete_inputs': len(names), 'source_relations': len(relations),
            'absent_inputs': len(absent), 'unchanged_methods': len(unchanged_methods),
            'qualification': gate.QUALIFICATION}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--retained-source', type=Path)
    parser.add_argument('--source-base')
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--replace-pending', action='store_true')
    args = parser.parse_args()
    print(json.dumps(generate(retained_source=args.retained_source,
                              source_base=args.source_base, write=args.write,
                              replace_pending=args.replace_pending), sort_keys=True))
