"""Exact integrated CLI inputs and separately named historical regression bytes.

The physical current files remain the only production inputs. This reader proves
complete inverse/forward relations to the ad80 source commit and to each retained
CLI fixture endpoint. The retained endpoints span several actual Git commits;
they are not relabelled as a historical checkout or a current cold qualification.
"""
from __future__ import annotations
import base64
from copy import deepcopy
from hashlib import sha1, sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
import zlib

from tools import hia_cli_discovery_source_history as previous
from tools import hia_cli_assembly_source_history as assembly
from tools import hia_frozen_component_sources as engine

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_cli_discovery_platform_history.py'
FIXTURE = 'tests/fixtures/hia_cli_discovery_platform_history_v1.json'
FIXTURE_PIN = {'bytes': 922930, 'sha256': 'fef1d6366e58fa033a136773aaf357b2625d2210aa6db37a755c42b0dce11248'}
BASE_COMMIT = 'ad80d119f23ee2b2397df896daadff71a930fe84'
PRODUCT_COMMIT = '1b581c7b590a17b5d0b1958de890b0993c6bfe29'
PATHS = (
    'examples/hia_bootstrap/cli_control.hepta',
    'examples/hia_bootstrap/cli_discovery_json.hepta',
    'examples/hia_bootstrap/cli_format.hepta',
    'examples/hia_bootstrap/core_cli/capabilities.hepta',
    'hepta/cli.py', 'hepta/hia_cli_native.py', 'tests/test_hia_cli_native.py',
    'tools/generate_hia_cli_discovery_json.py',
)
IMMUTABLE = (
    previous.SELF, previous.FIXTURE, previous.WORD_SUCCESSOR,
    previous.AST_IDENTITY_SUCCESSOR, previous.OPTIONAL_HELPER_SUCCESSOR,
    assembly.SOURCE, assembly.FIXTURE, previous.ENGINE,
)
QUALIFICATION = {
    'physical_capture_rewritten': False,
    'retained_inputs_are_a_single_historical_checkout': False,
    'historical_qualification_transferred': False,
    'native_execution_claimed': False,
    'whole_native_delivery_qualified': False,
}
EXECUTED_PATH = Path(__file__).resolve(strict=True)
EXECUTED_SOURCE = EXECUTED_PATH.read_bytes()


def require(value, message):
    if not value:
        raise ValueError(message)


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':')) + '\n').encode()


def pin(raw):
    require(type(raw) is bytes, 'platform history requires complete immutable bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def blob(raw):
    return sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def reader_template(raw):
    result, count = re.subn(rb'(?m)^FIXTURE_PIN = [^\n]+$', b'FIXTURE_PIN = None', raw)
    require(count == 1, 'platform history requires one fixture binding')
    return result


def unpack(raw, expected):
    require(type(raw) is str and len(raw) <= 8 << 20, 'platform relation encoding is unbounded')
    decoder = zlib.decompressobj()
    data = decoder.decompress(base64.b64decode(raw, validate=True), (4 << 20) + 1)
    require(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail
            and len(data) <= 4 << 20 and pin(data) == expected,
            'platform relation complete compressed bytes differ')
    value = json.loads(data, object_pairs_hook=previous._pairs)
    require(canonical(value) == data, 'platform relation is not canonical')
    return value


def inverse(raw, row):
    require(type(row) is dict and set(row) == {'before', 'after', 'before_git_blob',
            'after_git_blob', 'relation', 'relation_zlib_base64'},
            'platform relation fields differ')
    require(pin(raw) == row['after'] and blob(raw) == row['after_git_blob'],
            'platform complete current endpoint differs')
    if row['relation'] is None:
        require(row['relation_zlib_base64'] is None and row['before'] == row['after']
                and row['before_git_blob'] == row['after_git_blob'],
                'platform identity relation differs')
        return raw
    relation = unpack(row['relation_zlib_base64'], row['relation'])
    result = engine.history_inverse(raw, relation, row['before'])
    require(blob(result) == row['before_git_blob'], 'platform retained Git blob differs')
    return result


def git_inputs(proof, expected_commit):
    """Verify embedded real commit/tree objects without needing a live checkout."""
    require(type(proof) is dict and set(proof) == {'commit_base64', 'trees'},
            'platform Git proof fields differ')
    def git_hash(kind, raw):
        return sha1(kind + b' ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    commit = base64.b64decode(proof['commit_base64'], validate=True)
    require(len(commit) <= 1 << 20 and git_hash(b'commit', commit) == expected_commit,
            'platform Git commit object differs')
    match = re.fullmatch(rb'tree ([0-9a-f]{40})', commit.split(b'\n', 1)[0])
    require(match is not None, 'platform Git commit has no unique root tree')
    roots = proof['trees']
    require(type(roots) is dict and len(roots) <= 32, 'platform Git tree inventory differs')
    decoded, used = {}, set()
    def tree(identity):
        require(identity in roots, 'platform Git path tree is absent')
        used.add(identity)
        if identity in decoded:
            return decoded[identity]
        row = roots[identity]
        require(type(row) is dict and set(row) == {'bytes', 'sha256', 'zlib_base64'},
                'platform Git tree object fields differ')
        decoder = zlib.decompressobj()
        raw = decoder.decompress(base64.b64decode(row['zlib_base64'], validate=True), (4 << 20) + 1)
        require(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail
                and pin(raw) == {key: row[key] for key in ('bytes', 'sha256')}
                and len(raw) <= 4 << 20 and git_hash(b'tree', raw) == identity,
                'platform Git tree object differs')
        values, at = {}, 0
        while at < len(raw):
            space, zero = raw.find(b' ', at), raw.find(b'\0', at)
            require(at < space < zero and zero + 21 <= len(raw), 'platform Git tree entry is truncated')
            mode, name = raw[at:space], raw[space+1:zero].decode('utf-8')
            require(mode in (b'40000', b'100644', b'100755', b'120000', b'160000')
                    and name and '/' not in name and name not in ('.', '..') and name not in values,
                    'platform Git tree entry is invalid or duplicated')
            values[name] = (mode.decode(), raw[zero+1:zero+21].hex())
            at = zero + 21
        decoded[identity] = values
        return values
    result = {}
    for name in sorted(set(PATHS) | set(IMMUTABLE)):
        identity = match.group(1).decode()
        parts = name.split('/')
        for index, part in enumerate(parts):
            entries = tree(identity)
            require(part in entries, 'platform Git committed source is absent: ' + name)
            mode, identity = entries[part]
            require(mode == ('100644' if index == len(parts)-1 else '40000'),
                    'platform Git committed source mode differs: ' + name)
        result[name] = identity
    require(used == set(roots), 'platform Git proof contains an unused tree')
    return result


def _historical_relation(row):
    data = zlib.decompress(base64.b64decode(row['relation_zlib_base64'], validate=True))
    require(pin(data) == {'bytes': row['relation_bytes'], 'sha256': row['relation_sha256']},
            'retained discovery source relation differs')
    return json.loads(data, object_pairs_hook=previous._pairs)


def original_inputs(retained, immutable):
    """Compose every unchanged retained relation, including each author step."""
    frozen = json.loads(immutable[previous.FIXTURE], object_pairs_hook=previous._pairs)
    assembled = json.loads(immutable[assembly.FIXTURE], object_pairs_hook=previous._pairs)
    result = {}
    for name, row in frozen['files'].items():
        raw = retained[name]
        current = raw
        steps = []
        if name in assembly.PATHS:
            steps.append(assembled['files'][name])
        if name == previous.WORD_AUTHOR:
            steps.extend(json.loads(immutable[path], object_pairs_hook=previous._pairs)
                for path in (previous.OPTIONAL_HELPER_SUCCESSOR,
                             previous.AST_IDENTITY_SUCCESSOR, previous.WORD_SUCCESSOR))
        currents = []
        for step in steps:
            relation = step['to_predecessor']
            currents.append((current, step['to_original']))
            current = engine.history_inverse(current, relation, {
                'bytes': relation['old_bytes'], 'sha256': relation['old_sha256']})
        require(blob(current) == row['current_git_blob'], 'retained discovery endpoint differs')
        relation = _historical_relation(row)
        old_pin = {'bytes': relation['old_bytes'], 'sha256': relation['old_sha256']}
        original = engine.history_inverse(current, relation, old_pin)
        require(blob(original) == row['old_git_blob'], 'complete original discovery Git blob differs')
        for intermediate, composed in currents:
            require(engine.history_inverse(intermediate, composed, old_pin) == original,
                    'complete composed retained relation differs')
        result[name] = original
    native = retained[assembly.NATIVE_SOURCE]
    require(pin(native) == assembly.NATIVE_CURRENT
            and blob(native) == assembly.NATIVE_GIT_BLOBS['current'],
            'retained native assembly bridge differs')
    result[assembly.NATIVE_SOURCE] = engine.history_inverse(
        native, assembly.NATIVE_RELATION, assembly.NATIVE_PREDECESSOR)
    require(blob(result[assembly.NATIVE_SOURCE]) == assembly.NATIVE_GIT_BLOBS['previous'],
            'complete native bridge predecessor Git blob differs')
    return result


class PlatformHistory:
    def __init__(self, root=ROOT, *, take=Path.read_bytes):
        self.root = Path(root).absolute()
        require(self.root == self.root.resolve(strict=True), 'platform history root is redirected')
        self.take = take
        self._root, self._take = self.root, take
        self._rows = {}
        self._initial_rows = self._rows
        require(self.capture(SELF) == EXECUTED_SOURCE, 'platform executing reader differs')
        raw = self.capture(FIXTURE)
        require(FIXTURE_PIN is not None and pin(raw) == FIXTURE_PIN,
                'platform complete fixture differs')
        value = json.loads(raw, object_pairs_hook=previous._pairs)
        require(type(value) is dict and set(value) == {'schema', 'base_commit', 'product_commit',
                'reader_template', 'qualification', 'immutable', 'files', 'retained_provenance', 'git'}
                and value['schema'] == 'hepta.hia.cli-discovery-platform-history.v1'
                and value['base_commit'] == BASE_COMMIT and value['product_commit'] == PRODUCT_COMMIT
                and value['qualification'] == QUALIFICATION
                and value['reader_template'] == pin(reader_template(EXECUTED_SOURCE))
                and canonical(value) == raw,
                'platform fixture scope or executing source differs')
        require(set(value['immutable']) == set(IMMUTABLE)
                and set(value['files']) == set(PATHS)
                and set(value['retained_provenance']) == set(PATHS),
                'platform complete source domain differs')
        require(type(value['git']) is dict and set(value['git']) == {'base', 'product'},
                'platform Git source domains differ')
        base_git = git_inputs(value['git']['base'], BASE_COMMIT)
        product_git = git_inputs(value['git']['product'], PRODUCT_COMMIT)
        immutable = {name: self.capture(name) for name in IMMUTABLE}
        require(all(pin(immutable[name]) == expected
                    and blob(immutable[name]) == base_git[name] == product_git[name]
                    for name, expected in value['immutable'].items()),
                'platform changed an immutable historical reader or fixture')
        for module, name in ((previous, previous.SELF), (assembly, assembly.SOURCE),
                             (engine, previous.ENGINE)):
            require(Path(module.__file__).resolve(strict=True).read_bytes() == immutable[name],
                    'platform loaded historical reader differs')
        current = {name: self.capture(name) for name in PATHS}
        base, retained = {}, {}
        for name, row in value['files'].items():
            require(set(row) == {'to_base', 'to_retained'}, 'platform source layer domain differs')
            base[name] = inverse(current[name], row['to_base'])
            require(blob(base[name]) == base_git[name] and blob(current[name]) == product_git[name],
                    'platform physical or base source differs from actual Git objects')
            retained[name] = inverse(current[name], row['to_retained'])
            provenance = value['retained_provenance'][name]
            require(set(provenance) == {'git_blob', 'authority'} and type(provenance['authority']) is str
                    and provenance['git_blob'] == blob(retained[name]),
                    'platform retained source provenance differs')
        self.fixture = value
        self.current, self.base, self.retained = current, base, retained
        self.original = original_inputs(retained, immutable)
        self._snapshot = deepcopy((value, current, base, retained, self.original))
        self._fixed_rows = dict(self._rows)
        self.verify()

    def capture(self, name):
        path = PurePosixPath(name)
        require(type(name) is str and str(path) == name and not path.is_absolute()
                and '..' not in path.parts and '.git' not in path.parts,
                'platform source path is outside the fixed root')
        target = self.root / name
        before = target.lstat()
        fields = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink',
                  'st_size', 'st_mtime_ns', 'st_ctime_ns')
        stamp = lambda item: tuple(getattr(item, field) for field in fields)
        raw, mode = previous.read(target)
        require(mode == 0o644 and before.st_uid == os.geteuid(),
                'platform source must retain its owned regular Git mode')
        require(self.take(target) == raw and previous.read(target) == (raw, mode)
                and stamp(before) == stamp(target.lstat()),
                'platform callback or physical source changed during capture')
        row = (raw, mode, stamp(before))
        require(self._rows.setdefault(name, row) == row, 'platform source changed between captures')
        return raw

    def verify(self):
        require(self.root == self._root and self.take is self._take and self._rows is self._initial_rows
                and self._rows == self._fixed_rows,
                'platform physical custody state changed')
        require((self.fixture, self.current, self.base, self.retained, self.original) == self._snapshot,
                'platform relation or projected bytes changed')
        require(previous.read(EXECUTED_PATH)[0] == EXECUTED_SOURCE,
                'platform executing reader changed')
        for name, row in self._fixed_rows.items():
            require(self.capture(name) == row[0], 'platform terminal source differs')
        for name, row in self._fixed_rows.items():
            target = self.root / name
            fields = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink',
                      'st_size', 'st_mtime_ns', 'st_ctime_ns')
            before = target.lstat()
            require(previous.read(target) == row[:2]
                    and tuple(getattr(before, field) for field in fields) == row[2]
                    and tuple(getattr(target.lstat(), field) for field in fields) == row[2],
                    'platform final source readback differs')

    def predecessor(self, name, *, domain):
        self.verify()
        require(name in PATHS and domain in ('base', 'retained', 'original'),
                'platform historical view requires an explicit fixed domain')
        return getattr(self, domain)[name]

    def report(self):
        self.verify()
        return {'schema': 'hepta.hia.cli-discovery-platform-history-report.v1',
                'base_commit': BASE_COMMIT, 'product_commit': PRODUCT_COMMIT,
                'physical_current': {name: pin(raw) for name, raw in self.current.items()},
                'retained_regression_inputs': {name: pin(raw) for name, raw in self.retained.items()},
                'complete_originals': {name: pin(raw) for name, raw in self.original.items()},
                'qualification': dict(QUALIFICATION)}
