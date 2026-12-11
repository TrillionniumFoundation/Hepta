"""Author an unqualified current package selection; preserve all old profiles."""
from __future__ import annotations

import argparse
import base64
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import generate_hia_native_final_consumer_successor as author
from tools import hia_native_final_component_package as selected


def historical_domain(ref, base):
    old_git = author.git_index(ref)
    old = old_git['entries']
    relations, absent = {}, {}
    for name in sorted(set(old) & set(base)):
        if old[name] == base[name] or name in selected.AUDIT_SUPPORT:
            continue
        before, after = author.blob(old[name]['blob']), author.blob(base[name]['blob'])
        relations[name] = author.relation(name, before, after)
    for name in sorted(set(old) - set(base)):
        raw = author.blob(old[name]['blob'])
        absent[name] = {'git_blob': old[name]['blob'], **selected.pin(raw),
                        'base64': base64.b64encode(raw).decode('ascii')}
    # Existing fixtures and archived receipts are historical inputs. A new
    # component selection cannot edit or remove them and then invert the edit.
    immutable = {name for name in old if name.startswith('tests/fixtures/')
                 or name.endswith('.json.gz')}
    selected.require(not immutable.intersection(set(relations) | set(absent)),
                     'component composition changed an original fixture or receipt')
    return {'git': old_git, 'relations': relations, 'absent': absent}


def generate(*, write=False, source_base=None, replace_pending=False):
    selected.require(not replace_pending or write,
                     'pending source selection replacement requires explicit write mode')
    old_record = None
    if (ROOT / selected.PROFILE).exists():
        old_raw = (ROOT / selected.PROFILE).read_bytes()
        selected.require(selected.PROFILE_PIN is not None
                         and selected.pin(old_raw) == selected.PROFILE_PIN,
                         'refuse replacing or reading an unbound component selection')
        old_record = json.loads(old_raw)
        selected.require(old_record['schema'] == selected.SCHEMA
                         and old_record['status'] == selected.STATUS
                         and old_record['qualification'] == selected.QUALIFICATION,
                         'refuse replacing an admitted or foreign source selection')
        if source_base is None:
            source_base = old_record['source_base']['head']
    source_base = source_base or 'HEAD'
    base_git = author.git_index(source_base)
    base = base_git['entries']
    domains = {
        'final': historical_domain(selected.FINAL_BASE, base),
        'public': historical_domain(selected.PUBLIC_BASE, base),
    }
    selected.require(not domains['final']['absent']
                     and set(domains['public']['absent']) == set(selected.native.RETIRED),
                     'component source base changed the exact retirement domain')
    registration = {name: author.blob(base[name]['blob']) for name in selected.REGISTRATION}
    expected = selected.compose_registration(registration)
    for name, raw in expected.items():
        actual = (ROOT / name).read_bytes()
        selected.require(actual in (registration[name], raw),
                         'component registration contains an unrelated edit: ' + name)
        if write:
            (ROOT / name).write_bytes(raw)
        else:
            selected.require(actual == raw, 'current component support is not registered: ' + name)
    for name, entry in base.items():
        if name in selected.AUDIT_SUPPORT or name in selected.REGISTRATION:
            continue
        raw = (ROOT / name).read_bytes()
        selected.require(selected.lineage.git_hash('blob', raw) == entry['blob'],
                         'current source differs from selected complete Git base: ' + name)
    history = {
        'schema': selected.SCHEMA + '.history',
        'source_base_git': base_git,
        'domains': domains,
        'registration': {name: author.relation(name, registration[name], expected[name])
                         for name in selected.REGISTRATION},
    }
    history_raw = selected.canonical(history)
    selected.require(len(history_raw) <= selected.MAX_BYTES, 'component history is too large')
    packed = author.compressed(history_raw)
    record = {
        'schema': selected.SCHEMA,
        'status': selected.STATUS,
        'qualification': selected.QUALIFICATION,
        'final_base': selected.FINAL_BASE,
        'public_base': selected.PUBLIC_BASE,
        'sidecar_base': selected.SIDECAR_BASE,
        'source_base': {key: base_git[key] for key in ('head', 'tree')},
        'reader_template': selected.pin(selected.reader_template((ROOT / selected.SELF).read_bytes())),
        'audit_support': {name: selected.pin((ROOT / name).read_bytes())
                          for name in selected.AUDIT_SUPPORT
                          if name not in (selected.SELF, selected.PROFILE, selected.HISTORY)},
        'history': {'path': selected.HISTORY, 'compressed': selected.pin(packed),
                    'raw': selected.pin(history_raw)},
    }
    raw = selected.canonical(record)
    if write:
        selected.require(old_record is None or raw == old_raw or replace_pending,
                         'a changed unqualified selection requires --replace-pending')
        if old_record is not None:
            selected.require(selected.pin((ROOT / selected.HISTORY).read_bytes())
                             == old_record['history']['compressed'],
                             'existing component history does not match its pending profile')
        (ROOT / selected.HISTORY).write_bytes(packed)
        (ROOT / selected.PROFILE).write_bytes(raw)
        reader = ROOT / selected.SELF
        updated, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$',
            ('PROFILE_PIN = ' + repr(selected.pin(raw))).encode(), reader.read_bytes())
        selected.require(count == 1, 'one current component profile binding required')
        reader.write_bytes(updated)
    else:
        selected.require(old_record is not None and old_raw == raw
                         and (ROOT / selected.HISTORY).read_bytes() == packed,
                         'complete current component source selection is stale')
    return {'schema': selected.SCHEMA, 'source_base': record['source_base'],
            'profile': selected.pin(raw), 'history': record['history'],
            'domains': {label: {'relations': len(row['relations']), 'absent': len(row['absent'])}
                        for label, row in domains.items()},
            'qualification': selected.QUALIFICATION}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--source-base')
    parser.add_argument('--replace-pending', action='store_true')
    args = parser.parse_args()
    print(json.dumps(generate(write=args.write, source_base=args.source_base,
                              replace_pending=args.replace_pending), sort_keys=True))
