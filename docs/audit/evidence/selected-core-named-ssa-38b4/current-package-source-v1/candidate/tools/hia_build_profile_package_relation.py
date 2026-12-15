"""Explicit data relations for the build-profile current package composition.

This module never imports a historical package reader, substitutes a physical
capture callback, or executes reconstructed source.  A named retained buffer
is data.  The existing Selection/Capture, fixture pins and default entry remain
unchanged.  Whole-source binding requires every changed Git endpoint; the two
registration insertions alone cannot authorize that larger source domain.
"""
from __future__ import annotations

import ast
import base64
from dataclasses import dataclass
from hashlib import sha1, sha256
import json
import zlib
from types import MappingProxyType


REGISTRATION = ('MANIFEST.in', 'tools/hia_selfhost_contract.py')
BUILD_PROFILE_SUPPORT = (
    'tools/hia_build_profiles_source.py',
    'tests/test_hia_build_profile_source_projection.py',
)
BASE_REGISTRATION = {
    'MANIFEST.in': (247778, 'c5dcd5cb9c75ebcf70095073715fda0cc4592676'),
    'tools/hia_selfhost_contract.py': (443876, '50cb9ad17340b67a3cc357779d5398fd3c30de44'),
}
MAX_FILE = 64 << 20
SCHEMA = 'hepta.hia.build-profile-current-package-source-relation.v1'
RETAINED_BASE_HEAD = 'd869ec9e0b24d858e50cf1d133604bcb1210e50b'
RETAINED_BASE_TREE = '5cfd3f02d3c156686bb3c5ccee9283a1eaa1cefc'
RETAINED_HISTORY_SIZE = 3207486
RETAINED_HISTORY_SHA256 = 'e2f7ec41f8f72e5c33e3da5e52ff8d3572ca9b2b73fd34deff35d682a013a57c'
RETAINED_HISTORY_RAW_SIZE = 21503703
RETAINED_HISTORY_RAW_SHA256 = '89e934e69ba052ebda268ee9bf1e5d6cd0754765d00d224b112d59c735766b56'
LEGACY_REGISTRATION_PINS = {
    'MANIFEST.in': (
        {'bytes': 234488, 'sha256': '9a8a73abf00d69c85946687c2fac0c25e5b67924f0edf0e7912ea94f6a86da71'},
        {'bytes': 234602, 'sha256': '601590650707ea48ed73c02d88c98c901eaad136bb49d3d5dc45f34b58896db2'},
    ),
    'tools/hia_selfhost_contract.py': (
        {'bytes': 399700, 'sha256': 'f29ae3cfa111951d7d92ef6b3d66da572c317e64823570aa194290f836e95e30'},
        {'bytes': 399812, 'sha256': 'd9727456b7f0abbb303cf1dc479fcc6cd518761b087599ec816e80cd1f642014'},
    ),
}
# The final main/native/build-profile composition is not frozen yet.  No
# production Selection adapter is activated by this source/data draft.
CURRENT_COMPOSITION_PROFILE = None
QUALIFICATION = MappingProxyType({
    'historical_qualification_transferred': False,
    'physical_current_capture_rewritten': False,
    'native_execution_claimed': False,
    'whole_native_delivery_qualified': False,
})


def require(condition, message):
    if not condition:
        raise ValueError(message)


def relative(name):
    require(type(name) is str and 1 <= len(name.encode('utf-8')) <= 4095,
            'source path must be bounded text')
    require(not name.startswith('/') and all(x not in ('', '.', '..', '.git')
            for x in name.split('/')) and '\\' not in name
            and all(32 <= ord(x) <= 126 for x in name),
            'source path must be a canonical repository member')
    return name


def pin(raw):
    require(type(raw) is bytes and len(raw) <= MAX_FILE,
            'source relation requires bounded complete immutable bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def checked_pin(record):
    require(type(record) is dict and set(record) == {'bytes', 'sha256', 'git_blob'},
            'source pin has an undeclared field')
    require(type(record['bytes']) is int and 0 <= record['bytes'] <= MAX_FILE,
            'source pin size is outside its original bound')
    for key, size in (('sha256', 64), ('git_blob', 40)):
        value = record[key]
        require(type(value) is str and len(value) == size
                and all(c in '0123456789abcdef' for c in value),
                'source pin digest is not canonical')
    return dict(record)


def manifest_names(raw):
    pin(raw)
    names = []
    for line in raw.decode('utf-8').splitlines():
        if not line.strip() or line.startswith('#'):
            continue
        require(line.startswith('include ') and line == 'include ' + line[8:]
                and not any(c in line[8:] for c in '*?['),
                'source registration requires explicit include lines')
        names.append(relative(line[8:]))
    require(len(names) == len(set(names)), 'source registration duplicates a path')
    return tuple(names)


def registration_successor(previous):
    """The actual two-file draft, with complete fixed predecessor admission."""
    require(type(previous) is dict and set(previous) == set(REGISTRATION),
            'registration predecessor requires both complete original files')
    after = {}
    for name in REGISTRATION:
        raw = previous[name]
        observed = pin(raw)
        size, blob = BASE_REGISTRATION[name]
        require((observed['bytes'], observed['git_blob']) == (size, blob),
                'registration predecessor is not the fixed native307 input')
        text = raw.decode('utf-8')
        if name == 'MANIFEST.in':
            manifest_names(raw)
            anchor = 'include tools/generate_hia_cli_discovery_json.py\n'
            addition = ''.join('include ' + x + '\n' for x in BUILD_PROFILE_SUPPORT)
        else:
            ast.parse(text)
            anchor = "    'tools/generate_hia_cli_discovery_json.py',\n"
            addition = ''.join('    ' + repr(x) + ',\n' for x in BUILD_PROFILE_SUPPORT)
        require(text.count(anchor) == 1 and all(x not in text for x in BUILD_PROFILE_SUPPORT),
                'registration is already present or its exact insertion point changed')
        result = text.replace(anchor, anchor + addition, 1)
        require(result.count(anchor + addition) == 1
                and result.replace(anchor + addition, anchor, 1) == text,
                'registration insertion does not have its complete inverse')
        after[name] = result.encode('utf-8')
    return after


def checked_index(index):
    """Validate a complete declared Git member index; do not infer a new tree."""
    require(type(index) is dict and index, 'source index must be nonempty')
    result = {}
    for name, row in index.items():
        relative(name)
        require(type(row) is dict and set(row) == {'mode', 'git_blob'},
                'source index row fields differ')
        require(row['mode'] in ('100644', '100755')
                and type(row['git_blob']) is str and len(row['git_blob']) == 40
                and all(c in '0123456789abcdef' for c in row['git_blob']),
                'source index requires an ordinary complete Git blob')
        result[name] = dict(row)
    return result


def endpoint_domain(previous, current):
    """Compute the full finite domain, including mode-only differences."""
    previous, current = checked_index(previous), checked_index(current)
    return {
        'changed': tuple(sorted(name for name in previous.keys() & current.keys()
                                if previous[name] != current[name])),
        'added': tuple(sorted(current.keys() - previous.keys())),
        'removed': tuple(sorted(previous.keys() - current.keys())),
    }


def checked_relation_domain(previous, current, relation_names, removed_names):
    """Require the entire declared delta before reading endpoint payloads.

    This is a finite source-index check only.  Matching names grants no byte,
    physical-source, producer or installation qualification.
    """
    domain = endpoint_domain(previous, current)
    require(type(relation_names) is tuple and type(removed_names) is tuple
            and len(relation_names) == len(set(relation_names))
            and len(removed_names) == len(set(removed_names)),
            'source relation paths must be explicit unique tuples')
    for name in (*relation_names, *removed_names):
        relative(name)
    require(set(relation_names) == set(domain['changed'])
            and set(removed_names) == set(domain['removed']),
            'whole source relation must cover exactly every changed/removed endpoint')
    return domain


def git_tree(index):
    """Reconstruct the full Git Merkle root, including executable modes."""
    index = checked_index(index)
    root = {}
    for name, row in index.items():
        parts = name.split('/')
        directory = root
        for part in parts[:-1]:
            child = directory.setdefault(part, {})
            require(type(child) is dict, 'Git path is both a file and directory')
            directory = child
        require(parts[-1] not in directory, 'Git source path is duplicated')
        directory[parts[-1]] = (row['mode'], row['git_blob'])

    def visit(directory):
        items = []
        for name, child in directory.items():
            if type(child) is dict:
                mode, digest = '40000', visit(child)
                order = (name + '/').encode('ascii')
            else:
                mode, digest = child
                order = name.encode('ascii')
            items.append((order, mode.encode('ascii') + b' ' + name.encode('ascii')
                          + b'\0' + bytes.fromhex(digest)))
        raw = b''.join(row for _, row in sorted(items))
        return sha1(b'tree ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    return visit(root)


def checked_commit(raw, expected_head, expected_tree):
    require(type(raw) is bytes and 1 <= len(raw) <= 1 << 20,
            'Git commit must be complete bounded bytes')
    digest = sha1(b'commit ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    require(digest == expected_head, 'complete source commit differs from its fixed head')
    header = raw.split(b'\n\n', 1)[0].splitlines()
    trees = [line[5:] for line in header if line.startswith(b'tree ')]
    require(trees == [expected_tree.encode('ascii')],
            'source commit does not bind the complete expected tree')
    return digest


def _pairs(items):
    result = {}
    for name, value in items:
        require(name not in result, 'retained source data has a duplicate field')
        result[name] = value
    return result


def retained_history(packed):
    """Read the original unchanged full history; never replace its fixed pin."""
    require(type(packed) is bytes and len(packed) == RETAINED_HISTORY_SIZE
            and sha256(packed).hexdigest() == RETAINED_HISTORY_SHA256,
            'complete retained package history differs')
    decoder = zlib.decompressobj(16 + zlib.MAX_WBITS)
    raw = decoder.decompress(packed, RETAINED_HISTORY_RAW_SIZE + 1)
    require(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail
            and len(raw) == RETAINED_HISTORY_RAW_SIZE
            and sha256(raw).hexdigest() == RETAINED_HISTORY_RAW_SHA256,
            'retained package history is incomplete')
    data = json.loads(raw, object_pairs_hook=_pairs)
    source = data['source_base_git']
    require(source['head'] == RETAINED_BASE_HEAD and source['tree'] == RETAINED_BASE_TREE,
            'retained package history changed its original source subject')
    index = {}
    for name, row in source['entries'].items():
        require(set(row) == {'blob', 'kind', 'mode'} and row['kind'] == 'blob',
                'retained Git source row differs')
        index[name] = {'git_blob': row['blob'], 'mode': row['mode']}
    index = checked_index(index)
    require(git_tree(index) == RETAINED_BASE_TREE,
            'retained source index does not reconstruct its original full tree')
    commit = base64.b64decode(source['commit_base64'], validate=True)
    checked_commit(commit, RETAINED_BASE_HEAD, RETAINED_BASE_TREE)
    require(set(data['registration']) == set(REGISTRATION),
            'retained package history changed its registration domain')
    return index, data['registration']


def legacy_registration(before, records):
    """Reproduce the original registration after-view as separately named data.

    Inputs must come from retained_history and the complete admitted base view.
    The original Selection._load inverse must still be checked by its eventual
    explicitly selected consumer; this function does not bypass that inverse.
    """
    require(type(before) is dict and set(before) == set(REGISTRATION)
            and type(records) is dict and set(records) == set(REGISTRATION),
            'legacy registration requires both complete original members')
    result = {}
    for name in REGISTRATION:
        raw, row = before[name], records[name]
        require(type(row) is dict and set(row) == {'path', 'before', 'after', 'edits'}
                and row['path'] == name and type(row['edits']) is list
                and (row['before'], row['after']) == LEGACY_REGISTRATION_PINS[name],
                'legacy registration relation path differs')
        require({k: pin(raw)[k] for k in ('bytes', 'sha256')} == row['before'],
                'legacy registration base bytes differ')
        pieces, cursor, next_offset = [], 0, 0
        for edit in row['edits']:
            require(set(edit) == {'old_offset', 'new_offset', 'old_hex', 'new_hex'}
                    and type(edit['old_offset']) is int and type(edit['new_offset']) is int,
                    'legacy registration edit fields differ')
            old, new = bytes.fromhex(edit['old_hex']), bytes.fromhex(edit['new_hex'])
            require(old.hex() == edit['old_hex'] and new.hex() == edit['new_hex'],
                    'legacy registration edit bytes are noncanonical')
            at = edit['old_offset']
            require(cursor <= at <= len(raw) and raw[at:at + len(old)] == old
                    and next_offset + at - cursor == edit['new_offset'],
                    'legacy registration edit coordinates differ')
            pieces.extend((raw[cursor:at], new))
            next_offset += at - cursor + len(new)
            cursor = at + len(old)
        require(cursor <= len(raw), 'legacy registration edit exceeds its original member')
        after = b''.join((*pieces, raw[cursor:]))
        require({k: pin(after)[k] for k in ('bytes', 'sha256')} == row['after'],
                'legacy registration forward replay differs')
        result[name] = after
    return result


def require_bound_composition():
    """Fail closed until a separately frozen full composition profile exists."""
    require(CURRENT_COMPOSITION_PROFILE is not None,
            'full current package composition is not yet frozen and bound')
    return CURRENT_COMPOSITION_PROFILE


@dataclass(frozen=True)
class SourceRelation:
    """One named, complete before/after relation; neither endpoint is executed."""
    path: str
    before: bytes
    after: bytes

    def check(self, previous, current):
        relative(self.path)
        require(self.path in previous and self.path in current,
                'source relation is outside the common declared domain')
        require(pin(self.before)['git_blob'] == previous[self.path]['git_blob']
                and pin(self.after)['git_blob'] == current[self.path]['git_blob'],
                'complete source relation endpoints differ from Git')
        return self


class NamedPackageView:
    """Bind actual captured data and every retained endpoint before comparison.

    The caller supplies complete captured immutable bytes and complete Git
    indices.  This is content admission, not loaded-code/descriptor attestation.
    It deliberately offers no legacy Selection constructor or callback hook.
    A production selector must separately bind the complete final source head
    and keep the original physical owner; that selector is not activated here.
    """

    def __init__(self, previous, current, actual, relations, removed):
        previous, current = checked_index(previous), checked_index(current)
        require(type(relations) is dict and type(removed) is dict,
                'source relations and removed buffers require concrete dictionaries')
        domain = checked_relation_domain(previous, current, tuple(relations), tuple(removed))
        require(type(actual) is dict and set(actual) == set(current),
                'current capture must cover every current indexed source')
        for name, raw in actual.items():
            require(pin(raw)['git_blob'] == current[name]['git_blob'],
                    'actual current bytes differ from the declared complete source')
        retained = {}
        for name in previous:
            if name in removed:
                raw = removed[name]
            elif name in relations:
                relation = relations[name]
                require(type(relation) is SourceRelation and relation.path == name,
                        'source relation has the wrong path or concrete type')
                relation.check(previous, current)
                require(relation.after == actual[name],
                        'source relation does not end at actual captured bytes')
                raw = relation.before
            else:
                raw = actual[name]
            require(pin(raw)['git_blob'] == previous[name]['git_blob'],
                    'retained source differs from its complete prior Git endpoint')
            retained[name] = raw
        self._actual = MappingProxyType(dict(actual))
        self._retained = MappingProxyType(retained)
        self.domain = MappingProxyType(domain)

    def actual_read(self, name):
        return self._actual[relative(name)]

    def base_read(self, name):
        return self._retained[relative(name)]

    def registration_before(self):
        require(set(REGISTRATION) <= set(self._retained),
                'retained registration files are absent')
        return {name: self.base_read(name) for name in REGISTRATION}

    def current_sdist_support(self, resources, expected):
        """Check a separately declared current support domain, never infer trust."""
        require(type(resources) is tuple and type(expected) is tuple
                and len(resources) == len(set(resources))
                and len(expected) == len(set(expected)),
                'current support and resources must be explicit unique tuples')
        for name in (*resources, *expected):
            relative(name)
        declared = manifest_names(self.actual_read('MANIFEST.in'))
        require(not set(resources).intersection(expected)
                and set(resources) | set(expected) == set(declared)
                and set(declared) <= set(self._actual),
                'actual source registration does not exactly match the declared package domain')
        return expected
