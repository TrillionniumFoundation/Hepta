"""Current construction consumers with a complete, historical package inverse.

This checkout observer preserves the hosted construction domain. It does not
authorize a Python installation with a native-only contract. Native production
remains HOLD until a separately admitted producer from the same source exists.
"""
from __future__ import annotations

import ast
import base64
from hashlib import sha1, sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import zlib

from tools import hia_audit_package_successor as splices
from tools import hia_native_final_source_profile as current
from tools import hia_primitive_archive_package_successor as previous
from tools.hia_native_worker_source_authority import _capture_source_bytes, _object

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_native_final_consumer_successor.py'
AUTHOR = 'tools/generate_hia_native_final_consumer_successor.py'
TEST = 'tests/test_hia_native_final_consumer_successor.py'
DOCUMENT = 'docs/HIA_NATIVE_FINAL_CONSUMER_SOURCE_MIGRATION.md'
PROFILE = 'tests/fixtures/hia_native_final_consumer_successor_v1.json'
HISTORY = 'tests/fixtures/hia_native_final_consumer_predecessors_v1.json.gz'
PROFILE_PIN = {'bytes': 5759, 'sha256': 'f5abc26efefe456b9b3cf40af50a21806340a5c134a1548a2306487e9baef1b5'}
SCHEMA = 'hepta.hia.native-final-consumer-source-successor.v1'
STATUS = 'HOLD_FOR_SAME_SOURCE_NATIVE_CONTRACT'
CONSUMER_BASE = '804a7b3e9596085d98e78e2fea4a2865d0267175'
HISTORICAL_HEAD = '0c1c524edf58e22bef42b12c17ec858a277ffa6e'
HISTORICAL_TREE = 'dfe959c3e7a695559dee6db4828c12a59078bf79'
MANIFEST, AGENT, INVENTORY = 'MANIFEST.in', 'hepta/hia_agent_contract.py', 'tools/hia_selfhost_contract.py'
CONSUMERS = (MANIFEST, AGENT, INVENTORY)
AUDIT_SUPPORT = (SELF, AUTHOR, TEST, DOCUMENT, PROFILE, HISTORY)
BASE_PINS = {
    MANIFEST: {'bytes': 228748, 'sha256': '93d7bcf658ea35270c7ecd57e958242c6aa420f68f5620e1df4ff9a132ea5e3f'},
    AGENT: {'bytes': 39864, 'sha256': 'a5d18a84e6dc532e05b51228b03b1dbfae2b9d279272ca9d04263bb6577ff130'},
    INVENTORY: {'bytes': 394112, 'sha256': '6c3985f67601a9680097124c8ec14d28d75b8d61459d8e21e22c8108d7300c99'},
}
MAX_BYTES = 67108864
EXECUTED_SOURCE = Path(__file__).read_bytes()
require, pin, canonical = previous.require, previous.pin, previous.canonical
QUALIFICATION = dict(current.QUALIFICATION)


def relative(name):
    require(type(name) is str and name.isascii() and '\\' not in name
            and str(PurePosixPath(name)) == name and not name.startswith('/')
            and all(part not in ('', '.', '..') for part in name.split('/')),
            'current consumer requires a canonical relative source name')
    return name


def git_hash(kind, raw):
    return sha1(kind.encode() + b' ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def checked_git_index(record):
    """Rebuild every Git tree from the complete path/mode/blob index."""
    entries, tree = record['entries'], {}
    for name, row in entries.items():
        relative(name)
        require(set(row) == {'mode', 'kind', 'blob'} and row['mode'] in ('100644', '100755')
                and row['kind'] == 'blob' and re.fullmatch('[0-9a-f]{40}', row['blob']),
                'historical Git source entry differs')
        parent = tree
        parts = name.split('/')
        for part in parts[:-1]:
            parent = parent.setdefault(part, {})
            require(type(parent) is dict, 'historical Git tree has a file/directory collision')
        require(parts[-1] not in parent, 'historical Git source is duplicated')
        parent[parts[-1]] = (row['mode'], row['blob'])

    def digest(node):
        rows = []
        for name, value in node.items():
            directory = type(value) is dict
            mode, oid = ('40000', digest(value)) if directory else value
            rows.append(((name + ('/' if directory else '')).encode(),
                         mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(oid)))
        return git_hash('tree', b''.join(raw for _, raw in sorted(rows)))

    require(digest(tree) == record['tree'], 'complete historical Git tree reconstruction differs')
    commit = base64.b64decode(record['commit_base64'], validate=True)
    require(git_hash('commit', commit) == record['head']
            and commit.startswith(('tree ' + record['tree'] + '\n').encode()),
            'historical commit does not bind its complete source tree')
    return entries


def literal_inventory(raw, symbol):
    declarations = {}
    for node in ast.parse(raw).body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    require(target.id not in declarations, 'duplicate source declaration')
                    declarations[target.id] = node.value
    pending, cache = set(), {}

    def read(name):
        if name in cache:
            return cache[name]
        require(name not in pending and name in declarations, 'cyclic or absent source tuple')
        pending.add(name)
        node = declarations[name]
        require(isinstance(node, ast.Tuple), 'source inventory must remain a literal tuple')
        result = []
        for item in node.elts:
            if isinstance(item, ast.Starred) and isinstance(item.value, ast.Name):
                result.extend(read(item.value.id))
            else:
                require(isinstance(item, ast.Constant) and type(item.value) is str,
                        'source inventory contains an executable expression')
                result.append(relative(item.value))
        pending.remove(name)
        cache[name] = tuple(result)
        return cache[name]
    result = read(symbol)
    # Preserve the eleven repeated memberships in the sealed hosted tuple;
    # its original observer hashes the distinct set(SOURCE_FILES) domain.
    return result


def _tuple_delta(raw, symbol, *, removed, additions):
    declarations = {node.targets[0].id: node for node in ast.parse(raw).body
                    if isinstance(node, ast.Assign) and len(node.targets) == 1
                    and isinstance(node.targets[0], ast.Name)}
    groups, lines, observed = set(), raw.splitlines(keepends=True), set()

    def visit(name):
        require(name not in groups, 'source tuple group was repeated')
        groups.add(name)
        node = declarations[name].value
        require(isinstance(node, ast.Tuple), 'source tuple declaration changed')
        for item in node.elts:
            if isinstance(item, ast.Starred):
                require(isinstance(item.value, ast.Name), 'source tuple expansion changed')
                visit(item.value.id)
            elif isinstance(item, ast.Constant) and item.value in removed:
                require(item.lineno == item.end_lineno,
                        'retired source is not one explicit tuple member')
                stripped = lines[item.lineno - 1].strip()
                require(stripped in ((repr(item.value) + ',').encode(),
                                    (json.dumps(item.value) + ',').encode()),
                        'retired source line contains another statement')
                observed.add(item.value)
                lines[item.lineno - 1] = b''
    visit(symbol)
    require(observed == set(removed), 'source retirement differs from the explicit tuple intersection')
    result = b''.join(lines)
    target = next(node.value for node in ast.parse(result).body if isinstance(node, ast.Assign)
                  and any(isinstance(t, ast.Name) and t.id == symbol for t in node.targets))
    offset = sum(map(len, result.splitlines(keepends=True)[:target.end_lineno - 1])) + target.end_col_offset - 1
    require(result[offset:offset + 1] == b')', 'literal tuple closing delimiter changed')
    appended = b''.join(('    ' + repr(name) + ',\n').encode() for name in additions)
    result = result[:offset] + appended + result[offset:]
    require(set(literal_inventory(result, symbol)) ==
            (set(literal_inventory(raw, symbol)) - set(removed)) | set(additions),
            'current literal source tuple changed another input')
    return result


def compose_consumers(before):
    require(set(before) == set(CONSUMERS)
            and all(pin(before[name]) == BASE_PINS[name] for name in CONSUMERS),
            'complete 804 consumer predecessor differs')
    native = set(literal_inventory(before[AGENT], 'NATIVE_SOURCE_FILES'))
    hosted = set(literal_inventory(before[INVENTORY], 'SOURCE_FILES'))
    retired = set(current.RETIRED)
    require(len(native) == 253 and len(hosted) == 4579
            and len(native & retired) == 56 and retired <= hosted
            and not set((*current.ADDITIONS, *AUDIT_SUPPORT)) & (native | hosted), 'consumer predecessor domains differ')
    lines = before[MANIFEST].splitlines(keepends=True)
    removed = {('include ' + name + '\n').encode() for name in retired}
    require(all(lines.count(line) == 1 for line in removed)
            and all(('include ' + name + '\n').encode() not in lines for name in (*current.ADDITIONS, *AUDIT_SUPPORT)),
            'package source retirement or additions differ')
    manifest = b''.join(line for line in lines if line not in removed)
    manifest += b''.join(('include ' + name + '\n').encode() for name in (*current.ADDITIONS, *AUDIT_SUPPORT))
    return {MANIFEST: manifest,
            AGENT: _tuple_delta(before[AGENT], 'NATIVE_SOURCE_FILES', removed=native & retired, additions=current.ADDITIONS),
            INVENTORY: _tuple_delta(before[INVENTORY], 'SOURCE_FILES', removed=retired, additions=(*current.ADDITIONS, *AUDIT_SUPPORT))}


def reader_template(raw):
    result, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$', b'PROFILE_PIN = None', raw)
    require(count == 1, 'one complete current consumer profile pin required')
    return result


class Capture:
    def __init__(self, root):
        self.root = Path(root).resolve(strict=True)
        require(self.root == ROOT, 'consumer capture requires the actual executing checkout')
        self.rows = {}

    def read(self, name):
        path = self.root / relative(name)
        require(not any(p.is_symlink() for p in (path, *path.parents)), 'consumer source is redirected: ' + name)
        before = path.lstat()
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and before.st_uid == os.geteuid() and 0 <= before.st_size <= MAX_BYTES,
                'consumer source is not a bounded owned regular file: ' + name)
        raw = _capture_source_bytes(path, before=before, follow_symlinks=False)
        stamp = tuple(getattr(before, field) for field in
                      ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink', 'st_size', 'st_mtime_ns', 'st_ctime_ns'))
        row = {'identity': stamp, **pin(raw)}
        require(name not in self.rows or self.rows[name] == row, 'current consumer source changed: ' + name)
        self.rows[name] = row
        return raw

    def absent_retired(self):
        require(all(not (self.root / name).exists() and not (self.root / name).is_symlink()
                    for name in current.RETIRED), 'retired source became physical')

    def verify(self):
        for name in tuple(self.rows):
            self.read(name)
        self.absent_retired()


def load_history(capture):
    raw = capture.read(PROFILE)
    require(PROFILE_PIN is not None and pin(raw) == PROFILE_PIN, 'current consumer profile is missing or unbound')
    value = json.loads(raw, object_pairs_hook=_object)
    require(canonical(value) == raw and value['schema'] == SCHEMA and value['status'] == STATUS
            and value['qualification'] == QUALIFICATION and value['consumer_base'] == CONSUMER_BASE
            and value['historical_package']['head'] == HISTORICAL_HEAD
            and value['historical_package']['tree'] == HISTORICAL_TREE,
            'current consumer profile changed its source-only HOLD scope')
    require(capture.read(SELF) == EXECUTED_SOURCE
            and pin(reader_template(EXECUTED_SOURCE)) == value['reader_template'],
            'complete executing consumer reader differs')
    require(set(value['audit_support']) == set(AUDIT_SUPPORT) - {SELF, PROFILE, HISTORY},
            'current audit support inventory differs')
    for name, expected in value['audit_support'].items():
        require(pin(capture.read(name)) == expected, 'current audit support changed: ' + name)
    compressed = capture.read(HISTORY)
    require(pin(compressed) == value['history']['compressed'], 'complete predecessor archive differs')
    length = value['history']['raw']['bytes']
    require(type(length) is int and 0 < length <= MAX_BYTES, 'predecessor source archive exceeds the full-source ceiling')
    decoder = zlib.decompressobj(16 + zlib.MAX_WBITS)
    payload = decoder.decompress(compressed, length + 1)
    require(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail
            and pin(payload) == value['history']['raw'], 'complete predecessor source archive is truncated or changed')
    history = json.loads(payload, object_pairs_hook=_object)
    require(canonical(history) == payload and history['schema'] == SCHEMA + '.history',
            'predecessor source archive is noncanonical')
    return value, history


def profile(root=ROOT):
    capture = Capture(root)
    try:
        value, history = load_history(capture)
        current.checked_document(capture.read(current.DOCUMENT))
        current.inverse_authority(capture.read(current.AUTHORITY))
        current.inverse_cold(capture.read(current.COLD_FILES))
        capture.absent_retired()
        old = checked_git_index(history['historical_git'])
        base = checked_git_index(history['source_base_git'])
        require(history['historical_git']['head'] == HISTORICAL_HEAD
                and history['historical_git']['tree'] == HISTORICAL_TREE
                and {key: history['source_base_git'][key] for key in ('head', 'tree')} == value['source_base'],
                'complete source lineage differs')
        retired = set(current.RETIRED)
        require(set(old) - set(base) == retired and set(history['retired']) == retired,
                'complete historical deletion domain differs')
        consumer_before = {}
        for name in CONSUMERS:
            raw = capture.read(name)
            relation = history['consumers'][name]
            require(relation['path'] == name, 'complete consumer source relation path differs')
            before = previous.roundtrip(raw, relation)
            require(pin(before) == BASE_PINS[name] and git_hash('blob', before) == old[name]['blob'],
                    'complete original consumer source differs: ' + name)
            consumer_before[name] = before
        require(set(history['consumers']) == set(CONSUMERS)
                and compose_consumers(consumer_before) == {name: capture.read(name) for name in CONSUMERS},
                'current consumer changed bytes outside its exact literal-source delta')
        changed = {name for name in set(old) & set(base)
                   if old[name] != base[name] and name not in CONSUMERS and name not in AUDIT_SUPPORT}
        require(set(history['source_relations']) == changed, 'complete surviving predecessor relation domain differs')
        restored = dict(consumer_before)
        for name, relation in history['source_relations'].items():
            raw = capture.read(name)
            require(relation['path'] == name, 'complete surviving source relation path differs')
            require(git_hash('blob', raw) == base[name]['blob'], 'current source differs from its source-base Git endpoint: ' + name)
            restored[name] = previous.roundtrip(raw, relation)
            require(git_hash('blob', restored[name]) == old[name]['blob'], 'historical surviving Git blob differs: ' + name)
        deletion_rows = json.loads(capture.read(current.previous.DOCUMENT))['deleted_native_sources']
        declared = {row['path']: row for row in deletion_rows}
        for name, row in history['retired'].items():
            raw = base64.b64decode(row['base64'], validate=True)
            require(set(row) == {'git_blob', 'bytes', 'sha256', 'base64'}
                    and pin(raw) == {key: row[key] for key in ('bytes', 'sha256')}
                    == {key: declared[name][key] for key in ('bytes', 'sha256')}
                    and git_hash('blob', raw) == row['git_blob'] == declared[name]['git_blob'] == old[name]['blob'],
                    'complete retired historical bytes differ: ' + name)
            restored[name] = raw
        added = set(base) - set(old) - set(AUDIT_SUPPORT)
        require(set(history['added_sources']) == added and set(current.ADDITIONS) <= added,
                'complete current source additions differ')
        for name, expected in history['added_sources'].items():
            raw = capture.read(name)
            require(pin(raw) == expected and git_hash('blob', raw) == base[name]['blob'],
                    'actual added source differs: ' + name)
        # Historical fixtures, qualification receipts and source contracts stay
        # actual unchanged files. A byte inverse cannot excuse rewriting them.
        immutable = {name for name in old if name.startswith('tests/fixtures/') or name.endswith('.json.gz')}
        immutable.add(current.CONTRACT)
        for name in immutable:
            require(name not in changed and name not in retired
                    and git_hash('blob', capture.read(name)) == old[name]['blob'],
                    'immutable historical profile, contract or receipt changed: ' + name)

        def historical_read(name):
            require(name in old, 'historical package requested an undeclared source: ' + name)
            if name in retired:
                capture.absent_retired()
                return restored[name]
            raw = capture.read(name)
            result = restored.get(name, raw)
            require(git_hash('blob', result) == old[name]['blob'], 'complete historical source endpoint differs: ' + name)
            return result

        historical = previous.profile(historical_read)
        require(historical['native_state']['authority_count'] == 1934,
                'complete retained package reader selected another historical domain')
        from tools.hia_selfhost_contract import source_file_digests
        hosted = source_file_digests(ROOT)
        require(len(hosted) == 4828 + len(AUDIT_SUPPORT) and current.CONTRACT not in hosted
                and not set(hosted) & retired and set(current.ADDITIONS) <= set(hosted)
                and set(AUDIT_SUPPORT) <= set(hosted), 'complete current hosted construction domain differs')
        for name, digest in hosted.items():
            require(sha256(capture.read(name)).hexdigest() == digest, 'hosted construction observation changed: ' + name)
        authority = set(json.loads(capture.read(current.AUTHORITY))['paths'])
        old_map = json.loads(capture.read(current.CONTRACT))['source_identity']['files']
        native_changes = {name for name in authority & set(old_map)
                          if sha256(capture.read(name)).hexdigest() != old_map[name]}
        require(value['native_existing_changed'] == sorted(native_changes),
                'same-source native production dependency changed')
        # The retained hosted construction inventory is one observed domain.
        # Current native migration and historical-package inputs can additionally
        # be read by this observer; expose that complete physical union instead
        # of describing the hosted count as every current audit input.
        additional = {name: {key: row[key] for key in ('bytes', 'sha256')}
                      for name, row in sorted(capture.rows.items()) if name not in hosted}
        return {'schema': SCHEMA, 'status': STATUS, 'consumer_base': CONSUMER_BASE,
                'source_base': value['source_base'], 'source_inventory_checked': True,
                'historical_package_reader_checked': True, 'historical_native_sources': 1934,
                'native_sources': len(authority), 'native_existing_changed': sorted(native_changes),
                'retired_sources': len(retired), 'native_additions': list(current.ADDITIONS),
                'hosted_retirement_base_sources': 4828, 'hosted_construction_sources': len(hosted),
                'additional_audit_support_count': len(AUDIT_SUPPORT),
                'audit_support': {name: pin(capture.read(name)) for name in AUDIT_SUPPORT},
                'surviving_source_relations': len(changed),
                'consumer_relations': len(CONSUMERS), 'source_base_additions': len(added),
                'physical_capture_rewritten': False, 'historical_qualification_transferred': False,
                'python_installation_authorized_by_native_contract': False,
                'native_production_required': True, 'qualification': QUALIFICATION,
                'audit_reader': pin(EXECUTED_SOURCE),
                'additional_current_source_count': len(additional),
                'additional_current_source_observations': additional,
                'observed_current_sources': len(capture.rows)}
    finally:
        capture.verify()


def require_current_native_production(root=ROOT):
    # This source-only profile admits no producer. Refuse before installation or
    # native effects; the complete source observer is a separate operation.
    raise ValueError('E_HIA_NATIVE_FINAL_CONSUMER_HOLD: source-only succession grants no production; '
                     'a fresh same-source native producer/contract is not admitted; '
                     'native-only production cannot authorize the retained Python publisher')


if __name__ == '__main__':
    print(json.dumps(profile(), sort_keys=True))
