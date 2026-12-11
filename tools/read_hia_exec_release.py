"""Independent DATA-only reader for executable release-builder evidence.

This file uses only the standard library. It does not import the producer,
candidate, original VM, compiler or a test. Captured raw bytes are parsed and
hashed once, reused by every validator, then reread before the final result.
A complete finite PASS does not resolve a cold, GC, resource or whole-VM HOLD.
"""
from __future__ import annotations
import argparse
from hashlib import sha1, sha256
import io
import json
import os
import stat
import subprocess
from pathlib import Path
import re
import struct

GROUPS = ('source-to-installed-exec', 'refusals', 'kernel-errors',
          'no-replace-and-corruption', 'copied-native-runtime')
VALID = ('assembly-echo', 'assembly-constant', 'core-json-echo')
STDIN = ('00', '49', 'ff')
REFUSALS = (
    ('empty', 2), ('bad-header', 2), ('bad-utf8', 2), ('flat-profile', 6),
    ('invalid-json', 2), ('source-digest-mismatch', 5), ('upper-digest', 64),
    ('unknown-syntax', 64), ('extra-argument', 64),
    ('assembly-input-overflow', 3), ('json-input-overflow', 3))
KERNEL = ('closed-stdin', 'full-stdout', 'mmap-failure')
CONTRACT = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
COLD_CHECKS = {
    'export_manifest_matches_qualification', 'isolated_python_without_site',
    'nested_full_qualification_pass', 'nested_process_exit_zero',
    'no_ancestor_git_identity', 'no_bytecode_cache_created',
    'no_inherited_home_or_python_cache', 'no_inherited_seed_or_successor_images',
    'origin_hashes_preserved', 'owned_process_tree_cleanup_confirmed',
    'source_export_hashes_preserved'}

# This complete ordered catalog preserves the original 479882-node graph.
# Each mutation phase adds four pure framing nodes; the complete 504-node Core
# reference derives its two changed structure assertions from checked source.
# The original consumers and full graph mapping remain frozen in tests.
CURRENT_PHASE_CATALOG_PIN = {
    'bytes': 10674,
    'sha256': '87686e9a518a7eec49575526e030ba8065910a50f183cb28154b55b5a429a36b',
}
CURRENT_QUALIFICATION_NODES = 479890

# The retained C2 catalog above stays byte pinned. The v96 source profile has
# one exact reference-core plan successor and selects its own complete catalog.
BORROWED_U64_PHASE_CATALOG_PIN = {
    'bytes': 10674,
    'sha256': '03a712b9fe260feeb2b87b7768d1a738c028ba32d8cd41deba967666265b9718',
}
BORROWED_U64_PROFILE = 'selfhost-core-linux-x86_64-v96-borrowed-u64-flat'
RETAINED_C2_PROFILE = 'selfhost-core-linux-x86_64-v95-bounded-recursion'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def exact(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is dict:
        return a.keys() == b.keys() and all(exact(a[k], b[k]) for k in a)
    if type(a) in (list, tuple):
        return len(a) == len(b) and all(exact(x, y) for x, y in zip(a, b))
    return a == b


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def reviewed_phase_catalog(entries):
    """Bind the complete reviewed graph, never an arbitrary same-sized catalog."""
    require(type(entries) is list and len(entries) == 60,
         'reviewed native sixty-phase catalog required')
    fields = {'family', 'id', 'kind', 'label', 'node_count', 'plan_sha256'}
    for row in entries:
        require(type(row) is dict and set(row) == fields
             and all(type(row[key]) is str for key in fields - {'node_count'})
             and type(row['node_count']) is int
             and 1 <= row['node_count'] <= CURRENT_QUALIFICATION_NODES,
             'reviewed native phase catalog field or type differs')
    raw = json.dumps(entries, sort_keys=True, separators=(',', ':'),
                     ensure_ascii=True, allow_nan=False).encode('utf-8')
    require(pin(raw) == CURRENT_PHASE_CATALOG_PIN,
         'complete reviewed native phase catalog bytes differ')
    return CURRENT_QUALIFICATION_NODES


def reviewed_borrowed_u64_phase_catalog(entries):
    """Bind all current records and replay the single declared plan successor."""
    require(type(entries) is list and len(entries) == 60
            and all(type(row) is dict for row in entries),
            'reviewed native sixty-phase catalog required')
    raw = json.dumps(entries, sort_keys=True, separators=(',', ':'),
                     ensure_ascii=True, allow_nan=False).encode('utf-8')
    require(pin(raw) == BORROWED_U64_PHASE_CATALOG_PIN,
            'complete reviewed native phase catalog bytes differ')
    retained = [dict(row) for row in entries]
    require(retained[12]['id'] == 'reference-core'
            and retained[12]['node_count'] == 504
            and retained[12]['plan_sha256'] ==
                '2180a1c89a9fd72afd39916180e576405af998ebde22245fa04f080504a9db9f',
            'complete current reference-core successor differs')
    retained[12]['plan_sha256'] = 'c270d00e9486451cec0dcbddaaf2f9839a1818879537d449cefe82c948841125'
    return reviewed_phase_catalog(retained)


def selected_phase_catalog(entries, profile):
    """Select only the two explicit source profiles; preserve both full pins."""
    if profile == BORROWED_U64_PROFILE:
        return reviewed_borrowed_u64_phase_catalog(entries)
    require(profile == RETAINED_C2_PROFILE, 'unreviewed native phase source profile')
    return reviewed_phase_catalog(entries)


def pairs(values):
    result = {}
    for key, value in values:
        require(key not in result, 'duplicate JSON object key')
        result[key] = value
    return result


def parsed(raw, *, native_integers=False):
    def bad(value):
        raise ValueError('nonfinite JSON token: ' + value)
    options = {'parse_int': lambda token: NEGATIVE_ZERO if token == '-0' else int(token)} if native_integers else {}
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=bad, **options)


class Capture:
    def __init__(self):
        self.raw = {}
        self.strict_paths = {}
        self.git_guards = []

    def take(self, path, expected=None):
        path = Path(path)
        require(path.is_absolute() and not path.is_symlink() and path.is_file(),
                'consumed raw must be an absolute regular nonsymlink file')
        if path not in self.raw:
            self.raw[path] = path.read_bytes()
        raw = self.raw[path]
        if expected is not None:
            require(exact(pin(raw), {'bytes': expected['bytes'], 'sha256': expected['sha256']}),
                    'consumed raw pin differs: ' + str(path))
        return raw

    def bounded(self, path, limit, *, expected=None, allow_empty=False):
        path = Path(path)
        raw, _ = bounded_regular(path, limit, allow_empty=allow_empty)
        require(path not in self.raw or self.raw[path] == raw, 'previous native input changed')
        self.raw[path] = raw
        self.strict_paths[path] = (limit, allow_empty)
        if expected is not None:
            require(type(expected) is dict and exact(pin(raw), {
                'bytes': expected.get('bytes'), 'sha256': expected.get('sha256')}),
                'native input byte pin differs')
        return raw

    def record(self, value):
        return parsed(self.take(value['path'], value))

    def stable(self):
        for path, raw in self.raw.items():
            require(not path.is_symlink() and path.read_bytes() == raw,
                    'consumed raw changed at terminal: ' + str(path))
        for path, (limit, allow_empty) in self.strict_paths.items():
            require(bounded_regular(path, limit, allow_empty=allow_empty)[0] == self.raw[path],
                    'original native input changed at terminal')
        for repo, head, captured, expected in self.git_guards:
            require(exact(git_bindings(repo, head, captured), expected),
                    'authoring Git custody changed at terminal')


# These are format specifications, not imports from the producer or admission
# helper. Git is used only to read raw existing objects; every object name and
# tree edge is independently recomputed below, without executing repository code.
NATIVE_COLD = 'hepta.hia.selfhost-cold-replay.v2'
NATIVE_AUTHORITY = 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json'
NATIVE_METADATA = 'docs/HIA_NATIVE_SELFHOST_METADATA.json'
SOURCE_SUFFIXES = {'.hepta', '.S', '.s', '.inc', '.hiastd'}
DATA_SUFFIXES = {'.hiacases', '.hiadat', '.hiabundle', '.json', '.tsv', '.md', '.txt'}
DEVELOPMENT_INPUTS = ('tools/hia_cold_compiler.py', 'tools/hia_component_input_custody.py')
EXEC_SOURCES = (
    'examples/hia_bootstrap/exec_release_policy.hepta',
    'examples/hia_bootstrap/exec_release_packer.hepta',
    'examples/hia_bootstrap/core_json_frontend.hepta',
    'examples/hia_bootstrap/sha256_stream.hepta',
    'examples/hia_bootstrap/selfhost.hepta',
    'tools/generate_hia_exec_release.py',
    'tools/hia_exec_release_syscalls.S',
    'tools/build_hia_exec_release.py',
    'tools/qualify_hia_exec_release.py',
    'tools/hia_exec_release_child.py',
    'tools/read_hia_exec_release.py',
    'tests/hia_exec_release_controls.py',
    'tests/test_hia_exec_release.py',
    'docs/HIA_EXEC_RELEASE_NATIVE.md',
)
INSTALLER_SOURCES = (
    'examples/hia_bootstrap/release_install_policy.hepta',
    'examples/hia_bootstrap/release_install_packer.hepta',
    'examples/hia_bootstrap/sha256_stream.hepta',
    'tools/generate_hia_release_install.py',
    'tools/hia_release_install_syscalls.S',
    'tools/build_hia_release_install.py',
    'tools/hia_sqlite_build_inputs.py',
)
NEGATIVE_ZERO = object()


def relative_name(name):
    require(type(name) is str and 0 < len(name) <= 4095
            and all(32 <= ord(c) < 127 and c not in '\\\\"' for c in name)
            and not name.startswith('/')
            and all(p not in ('', '.', '..', '.git') for p in name.split('/')),
            'native evidence source name is not a bounded relative path')
    return name


def bounded_regular(path, limit, *, allow_empty=False):
    path = Path(path)
    require(path.is_absolute() and '..' not in path.parts and len(str(path)) <= 4095,
            'native evidence location is not an absolute bounded path')
    parent = os.open(path.anchor, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    descriptor = None
    try:
        for part in path.parts[1:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
            os.close(parent)
            parent = child
        descriptor = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        before = os.fstat(descriptor)
        require(stat.S_ISREG(before.st_mode)
                and (0 if allow_empty else 1) <= before.st_size <= limit,
                'native evidence must be a bounded regular file')
        with os.fdopen(descriptor, 'rb') as stream:
            descriptor = None
            raw = stream.read(limit + 1)
            after = os.fstat(stream.fileno())
        identity = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
        require(len(raw) == before.st_size and identity(before) == identity(after),
                'native evidence changed while read')
        return raw, before.st_mode
    finally:
        if descriptor is not None:
            os.close(descriptor)
        os.close(parent)


def unsigned(value, low, high):
    return type(value) is int and low <= value <= high


def digest(value):
    return (type(value) is str and value != '0' * 64
            and re.fullmatch('[0-9a-f]{64}', value) is not None)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def native_contract(capture, repo, sources):
    require(type(sources) is dict and 1 <= len(sources) <= 4096,
            'complete native source map is required')
    raw = capture.bounded(repo / NATIVE_AUTHORITY, 1 << 20)
    authority = parsed(raw)
    require(type(authority) is dict and set(authority) == {'schema', 'paths'}
            and authority['schema'] == 'hepta.hia.native-source-authority.v1'
            and type(authority['paths']) is list and 1 <= len(authority['paths']) <= 4096,
            'native source authority schema differs')
    paths = authority['paths']
    for name in paths:
        relative_name(name)
        require(name == 'Makefile' or Path(name).suffix in SOURCE_SUFFIXES | DATA_SUFFIXES,
                'native authority contains a host-language implementation')
    require(paths == sorted(set(paths)) and set(paths) == set(sources)
            and {CONTRACT, NATIVE_AUTHORITY, NATIVE_METADATA}.issubset(paths)
            and 16 + sum(40 + len(name) for name in paths) <= 1 << 20,
            'native source authority is not the exact complete current map')
    for name, expected in sources.items():
        require(digest(expected) and sha256(capture.bounded(repo / name, 64 << 20,
                allow_empty=True)).hexdigest() == expected, 'native source bytes differ: ' + name)
    contract = parsed(capture.bounded(repo / CONTRACT, 16 << 20))
    metadata = parsed(capture.bounded(repo / NATIVE_METADATA, 16 << 20))
    require(type(metadata) is dict and type(metadata.get('source_identity')) is dict
            and metadata['source_identity'].get('files') == {}
            and metadata['source_identity'].get('roles', {}).get('authoring_authority') == NATIVE_AUTHORITY,
            'current native metadata has the wrong source domain')
    expected = {**metadata, 'source_identity': {**metadata['source_identity'],
                'files': {name: sources[name] for name in paths if name != CONTRACT}}}
    require(exact(contract, expected), 'current native contract differs from its complete metadata')
    return contract


def native_report(cold_raw, compiler, contract, sources):
    cold = parsed(cold_raw, native_integers=True)
    require(type(cold) is dict and cold.get('schema') == NATIVE_COLD
            and cold.get('status') == 'NATIVE_COLD_SELFHOST_REPLAY_PASS'
            and (cold.get('returncode') is NEGATIVE_ZERO or exact(cold.get('returncode'), 0)),
            'complete native cold terminal differs')
    require(cold.get('profile') == contract['profile']
            and exact(cold.get('source_manifest'), sources), 'native cold source/profile differs')
    metadata = contract['native_cold_qualification']
    require(metadata['schema'] == NATIVE_COLD
            and exact(metadata['qualification_wall_limit_seconds'], 180)
            and exact(metadata['cleanup_wall_limit_seconds'], 3),
            'native contract original budget differs')
    checks = cold.get('checks')
    require(type(checks) is dict and len(checks) == 14
            and set(checks) == set(metadata['checks'])
            and all(value is True for value in checks.values()), 'all fourteen native cold checks required')
    require(exact(cold.get('qualification_wall_limit_seconds'), 180)
            and exact(cold.get('cleanup_wall_limit_seconds'), 3)
            and unsigned(cold.get('nested_wall_elapsed_ns'), 1, 180_000_000_000)
            and unsigned(cold.get('cleanup_wall_elapsed_ns'), 0, 3_000_000_000),
            'native cold exceeded its original 180+3 limits')
    require(type(compiler) is bytes and 0 < len(compiler) <= 1 << 20, 'native compiler extent differs')
    compiler_sha = sha256(compiler).hexdigest()
    require(exact(cold.get('generation_sha256'), [compiler_sha] * 3),
            'native generations differ from the actual selected compiler')
    modified = cold.get('modified_generation_sha256')
    require(type(modified) is list and len(modified) == 3 and all(digest(v) for v in modified)
            and modified[0] != modified[1] == modified[2] != compiler_sha and digest(cold.get('seed_sha256')),
            'native modified-source generation relation differs')
    observer = cold.get('native_flat_observer_hex')
    require(type(observer) is str and re.fullmatch('[0-9a-f]{2214}', observer) is not None
            and sha256(bytes.fromhex(observer)).hexdigest()
                == '830b80e8b1acf852cb7cb103abe453cfdd800b34d6f992e5396769cb6c7f8e30',
            'native observer differs from the independent fixed 1107-byte ABI reference')
    limits = {'phase_workers': 2, 'archive_workers': 1, 'max_pending_archives': 2, 'max_unsealed_phases': 4}
    peaks = {'peak_phase_workers': (1, 2), 'peak_archive_workers': (1, 1),
             'peak_pending_archives': (0, 2), 'peak_unsealed_phases': (1, 4)}
    scheduler = cold.get('scheduler')
    require(exact(metadata['scheduler'], limits) and type(scheduler) is dict
            and set(scheduler) == set(limits) | set(peaks)
            and all(exact(scheduler[name], value) for name, value in limits.items())
            and all(unsigned(scheduler[name], *bound) for name, bound in peaks.items()),
            'native scheduler limits or peaks differ')
    families = {'capacity', 'cfg', 'elf', 'chain', 'owned', 'bulk', 'loan', 'resource', 'tail',
                'select', 'effects', 'multi', 'keyword', 'signed', 'scalar-casts',
                'explicit-traps', 'cli', 'names', 'exports'}
    require(exact(cold.get('qualification_families'),
                  {name: {'original': True, 'modified': True} for name in families}),
            'all nineteen original/modified native families required')
    entries = metadata['phase_plan_catalog']
    selected_phase_catalog(entries, contract['profile'])
    catalog = {row['id']: row for row in entries}
    phases = cold.get('phases')
    require(len(catalog) == 60 and type(phases) is list and len(phases) == 60,
            'complete sixty-phase native evidence required')
    seen, base_seen = set(), False
    for row in phases:
        require(type(row) is dict and type(row.get('id')) is str
                and row['id'] in catalog and row['id'] not in seen, 'native phase repeated or foreign')
        expected = catalog[row['id']]
        seen.add(row['id'])
        require(all(exact(row.get(key), expected[key]) for key in ('kind', 'family', 'label', 'plan_sha256'))
                and exact(row.get('node_count'), expected['node_count'])
                and exact(row.get('nodes_retained'), expected['node_count'])
                and exact(row.get('returncode'), 0) and row.get('cleanup_complete') is True
                and row.get('sealed') is True and digest(row.get('journal_sha256'))
                and digest(row.get('archive_sha256')), 'native phase plan, journal, archive or cleanup differs')
        if row['kind'] == 'reference':
            require(not base_seen, 'native reference followed the base compiler')
        elif row['kind'] == 'base':
            require(not base_seen, 'native base compiler repeated')
            base_seen = True
        else:
            require(row['kind'] == 'qualification' and base_seen, 'native phase generation order differs')
    require(base_seen and seen == set(catalog), 'native phase catalog incomplete')
    return cold


def native_locations(capture, binding, repo, sources, *, compiler=None, cold_raw=None):
    require(type(binding) is dict and set(binding) == {'report', 'location_index', 'generations'},
            'original native cold input binding required')
    for key in ('report', 'location_index'):
        row = binding[key]
        require(type(row) is dict and set(row) == {'path', 'bytes', 'sha256'},
                'native cold file binding shape differs')
    original_path = Path(binding['report']['path'])
    index_path = Path(binding['location_index']['path'])
    require(index_path == original_path.with_suffix('.generations.json'),
            'native index must remain beside the original report, never a copied report')
    original = capture.bounded(original_path, 16 << 20, expected=binding['report'])
    index_raw = capture.bounded(index_path, 16 << 20, expected=binding['location_index'])
    index = parsed(index_raw)
    require(type(index) is dict and set(index) == {'schema', 'source_head', 'native_report',
            'generations', 'location_index_only', 'hosted_qualification_claimed'}
            and index['schema'] == 'hepta.hia.native-cold-generation-index.v1'
            and index['location_index_only'] is True and index['hosted_qualification_claimed'] is False
            and type(index['source_head']) is str and re.fullmatch('[0-9a-f]{40}', index['source_head']) is not None,
            'original native generation index identity or authority differs')
    require(exact(index['native_report'], binding['report']), 'index does not bind the exact original report')
    rows, bound = index['generations'], binding['generations']
    require(type(rows) is list and type(bound) is list and len(rows) == len(bound) == 3,
            'three physical native generations required')
    paths, images = [], []
    for number, (row, selected) in enumerate(zip(rows, bound), 1):
        require(type(row) is dict and set(row) == {'name', 'produced_image', 'produced_bytes', 'produced_sha256'}
                and type(selected) is dict and set(selected) == {'name', 'path', 'bytes', 'sha256'}
                and exact(selected, {'name': 'B' + str(number), 'path': row['produced_image'],
                    'bytes': row['produced_bytes'], 'sha256': row['produced_sha256']})
                and row['name'] == 'B' + str(number), 'native generation binding/order differs')
        image = capture.bounded(selected['path'], 1 << 20, expected=selected)
        paths.append(Path(selected['path']))
        images.append(image)
    require(len(set(paths)) == 3 and images[0] == images[1] == images[2],
            'native generations need distinct original paths and identical actual bytes')
    require((compiler is None or compiler == images[2]) and (cold_raw is None or cold_raw == original),
            'copied builder inputs differ from original native cold inputs')
    contract = native_contract(capture, repo, sources)
    native_report(original, images[2], contract, sources)
    return {'compiler': images[2], 'cold': original, 'source_head': index['source_head'],
            'sources': sources, 'binding': binding}


def git_read(repo, *args, data=None):
    environment = {'PATH': os.defpath, 'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': os.devnull,
                   'GIT_NO_REPLACE_OBJECTS': '1', 'GIT_OPTIONAL_LOCKS': '0', 'GIT_NO_LAZY_FETCH': '1',
                   'GIT_LITERAL_PATHSPECS': '1'}
    try:
        result = subprocess.run(['git', '-c', 'core.fsmonitor=false', *args], cwd=repo, env=environment,
                                input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ValueError('independent Git object transport failed') from error
    require(result.returncode == 0, 'independent Git object transport refused')
    return result.stdout


def object_id(kind, raw):
    return sha1(kind.encode('ascii') + b' ' + str(len(raw)).encode('ascii') + b'\0' + raw).hexdigest()


def git_bindings(repo, expected_head, captured):
    require(repo == repo.resolve(strict=True)
            and Path(os.fsdecode(git_read(repo, 'rev-parse', '--show-toplevel').strip())) == repo,
            'authoring root is not the exact Git worktree')
    head = git_read(repo, 'rev-parse', '--verify', 'HEAD^{commit}').strip().decode('ascii')
    require(head == expected_head and re.fullmatch('[0-9a-f]{40}', head) is not None,
            'authoring Git commit differs from original native cold campaign')
    def object_bytes(identity, kind):
        require(re.fullmatch('[0-9a-f]{40}', identity) is not None, 'invalid raw Git object name')
        raw = git_read(repo, 'cat-file', kind, identity)
        require(object_id(kind, raw) == identity, 'raw Git ' + kind + ' identity differs')
        return raw
    commit = object_bytes(head, 'commit')
    headers = commit.split(b'\n\n', 1)[0].split(b'\n')
    require(re.fullmatch(rb'tree [0-9a-f]{40}', headers[0]) is not None
            and [line for line in headers if line.startswith(b'tree ')] == [headers[0]],
            'raw Git commit root tree differs')
    tree = headers[0][5:].decode('ascii')
    trees, entries = {}, {}
    for name in sorted(captured):
        parts = relative_name(name).split('/')
        parent = tree
        for number, part in enumerate(parts):
            if parent not in trees:
                raw, at, found = object_bytes(parent, 'tree'), 0, {}
                while at < len(raw):
                    space = raw.find(b' ', at)
                    end = raw.find(b'\0', space + 1) if space >= at else -1
                    require(space > at and end > space + 1 and end + 21 <= len(raw), 'truncated raw Git tree')
                    mode, entry_name = raw[at:space], raw[space + 1:end]
                    require(mode in (b'40000', b'100644', b'100755', b'120000', b'160000')
                            and b'/' not in entry_name and entry_name not in (b'.', b'..', b'')
                            and entry_name not in found, 'invalid or duplicate raw Git tree entry')
                    found[entry_name] = (mode.decode('ascii'), raw[end + 1:end + 21].hex())
                    at = end + 21
                trees[parent] = found
            entry = trees[parent].get(part.encode('ascii'))
            require(entry is not None, 'authoring input missing from exact Git tree: ' + name)
            mode, identity = entry
            if number + 1 == len(parts):
                require(mode in ('100644', '100755'), 'authoring input is not a regular Git blob')
                entries[name] = (mode, identity)
            else:
                require(mode == '40000', 'authoring parent is not a Git directory')
                parent = identity
    require(git_read(repo, 'status', '--porcelain=v1', '-z', '--untracked-files=no') == b'',
            'authoring tracked inputs are dirty')
    names = sorted(entries)
    batch = git_read(repo, 'cat-file', '--batch',
                     data=b''.join((entries[name][1] + '\n').encode('ascii') for name in names))
    at, result = 0, {}
    for name in names:
        mode, identity = entries[name]
        raw = captured[name]
        end = batch.find(b'\n', at)
        require(end >= at and batch[at:end] == (identity + ' blob ' + str(len(raw))).encode('ascii'),
                'Git blob type/length differs')
        at = end + 1
        require(batch[at:at + len(raw)] == raw and batch[at + len(raw):at + len(raw) + 1] == b'\n'
                and object_id('blob', raw) == identity, 'authoring bytes differ from verified Git blob')
        at += len(raw) + 1
        current, actual_mode = bounded_regular(repo / name, max(1, len(raw)), allow_empty=True)
        require(current == raw and bool(actual_mode & stat.S_IXUSR) == (mode == '100755')
                and actual_mode & (stat.S_ISUID | stat.S_ISGID | stat.S_ISVTX) == 0,
                'authoring file bytes or mode differ from Git')
        result[name] = {**pin(raw), 'git_blob': identity, 'git_mode': mode}
    require(at == len(batch) and git_read(repo, 'rev-parse', '--verify', 'HEAD^{commit}').strip()
            == head.encode('ascii'), 'authoring Git identity changed during independent read')
    return tree, result


def native_custody(capture, repo, custody, context, names):
    names = tuple(sorted(set(names)))
    captured = {name: capture.bounded(repo / relative_name(name), 64 << 20, allow_empty=True) for name in names}
    tree, entries = git_bindings(repo, context['source_head'], captured)
    native, authoring = {}, {}
    for name, raw in captured.items():
        if name in context['sources']:
            require(context['sources'][name] == sha256(raw).hexdigest(), 'custody native source differs')
            native[name] = entries[name]
        else:
            require(Path(name).suffix not in SOURCE_SUFFIXES, 'native source cannot become host authoring')
            authoring[name] = entries[name]
    expected = {'schema': 'hepta.hia.component-input-custody.v1',
                'source_head': context['source_head'], 'source_tree': tree,
                'compiler_sha256': sha256(context['compiler']).hexdigest(),
                'cold_report_sha256': sha256(context['cold']).hexdigest(),
                'native_source_manifest_sha256': sha256(canonical(context['sources'])).hexdigest(),
                'native_inputs': native, 'host_authoring_inputs': authoring,
                'host_authoring_is_native_qualified': False, 'whole_native_delivery_qualified': False}
    require(exact(custody, expected), 'component native/authoring custody differs')
    capture.git_guards.append((repo, context['source_head'], captured, (tree, entries)))
    return entries


def native_development_inputs(capture, repo, record):
    expected = {name: sha256(capture.bounded(repo / name, 64 << 20, allow_empty=True)).hexdigest()
                for name in DEVELOPMENT_INPUTS}
    require(exact(record, expected), 'native custody helper input inventory or hashes differ')


def plan():
    result = [{'id': 'original-first', 'group': 'original'},
              {'id': 'original-second', 'group': 'original'}]
    for case in VALID:
        result += [{'id': case + '-' + step, 'group': GROUPS[0]}
                   for step in ('build', 'install', 'verify', *('exec-' + x for x in STDIN))]
    result += [{'id': 'refusal-' + name, 'group': GROUPS[1]} for name, _ in REFUSALS]
    result += [{'id': 'kernel-' + name, 'group': GROUPS[2]} for name in KERNEL]
    result += [{'id': name, 'group': GROUPS[3]} for name in
               ('existing-install', 'existing-verify', 'corrupt-verify', 'restored-verify')]
    result += [{'id': name, 'group': GROUPS[4]} for name in
               ('copied-build', 'copied-install', 'copied-verify', *('copied-exec-' + x for x in STDIN))]
    return result


def elf(raw):
    require(len(raw) > 176 and raw[:16] == b'\x7fELF\x02\x01\x01' + bytes(9), 'ELF ident')
    require(struct.unpack_from('<HHIQQQIHHHHHH', raw, 16)
            == (2, 62, 1, 0x4000b0, 64, 0, 0, 64, 56, 2, 0, 0, 0), 'ELF complete header')
    require(struct.unpack_from('<IIQQQQQQ', raw, 64)
            == (1, 5, 0, 0x400000, 0x400000, len(raw), len(raw), 4096), 'ELF load segment')
    require(struct.unpack_from('<IIQQQQQQ', raw, 120)
            == (0x6474e551, 6, 0, 0, 0, 0, 0, 16), 'ELF stack segment')


def package(raw):
    stream = io.BytesIO(raw)
    require(len(raw) <= 64 << 20, 'package bound')
    head = stream.read(24)
    require(len(head) == 24 and struct.unpack('<3Q', head)
            == (int.from_bytes(b'HIAREL01', 'little'), 2, 0), 'package header')
    result = []
    for wanted, wanted_mode in ((b'source.hepta', 0o400), (b'program', 0o500)):
        header = stream.read(24)
        require(len(header) == 24, 'member header')
        n, mode, extent = struct.unpack('<3Q', header)
        require(n == len(wanted) and mode == wanted_mode and extent <= len(raw), 'member fields')
        require(stream.read(n) == wanted, 'member order/name')
        content = stream.read(extent)
        require(len(content) == extent, 'member extent')
        result.append(content)
    require(stream.read() == b'', 'package exact exhaustion')
    elf(result[1])
    return result


def owner(capture, row, code):
    raw = capture.take(row['owner.json']['path'], row['owner.json'])
    actual = parsed(raw)
    request_raw = capture.take(row['owner.json.request.json']['path'], row['owner.json.request.json'])
    request = parsed(request_raw)
    observed = row['observed_owner']
    require(actual.get('schema') == 'hepta.hia.selfhost-process-owner.v1'
            and request.get('schema') == actual['schema'], 'actual owner schema differs')
    require(type(actual.get('implementation_sha256')) is str
            and type(request.get('implementation_sha256')) is str
            and len(request['implementation_sha256']) == 64
            and all(c in '0123456789abcdef' for c in request['implementation_sha256'])
            and actual['implementation_sha256'] == request['implementation_sha256'],
            'actual owner receipt implementation does not bind the captured request')
    require(request['stdout_path'] == row['stdout.raw']['path']
            and request['stderr_path'] == row['stderr.raw']['path']
            and request['receipt_path'] == row['owner.json']['path'],
            'owner request does not bind the actual raw log paths')
    augmented = {**actual, 'supervisor_returncode': 0 if code == 0 else 1,
                 'receipt_sha256': sha256(raw).hexdigest()}
    require(exact(augmented, observed), 'returned owner observation differs from same raw receipt')
    require(actual.get('status') == ('OWNED_PROCESS_COMPLETED' if code == 0 else 'QUALIFICATION_FAILED')
            and type(actual.get('returncode')) is int and actual['returncode'] == code
            and actual.get('timed_out') is False and actual.get('exit_observed_before_deadline') is True
            and actual.get('subreaper_enabled') is True and actual.get('qualification_started') is True
            and actual.get('interrupted_signals') == [] and actual.get('event_overflow') is False,
            'actual owner did not complete the expected natural terminal')
    cleanup = actual.get('cleanup', {})
    require(cleanup.get('complete') is True and cleanup.get('leader_reaped') is True
            and cleanup.get('observed_echild') is True and cleanup.get('errors') == []
            and cleanup.get('deadline_exceeded') is False, 'actual owner cleanup incomplete')
    require(type(actual.get('supervisor_pid')) is int and actual['supervisor_pid'] > 0
            and type(actual.get('qualification_pid')) is int and actual['qualification_pid'] > 0,
            'real owner/leader identities missing')
    require(actual['request_sha256'] == sha256(request_raw).hexdigest()
            and exact(request['command'], row['command'])
            and request['cwd'] == row['directory']
            and exact(request['qualification_seconds'], 120)
            and exact(request['cleanup_seconds'], 3)
            and exact(actual['qualification_seconds'], 120)
            and exact(actual['cleanup_seconds'], 3)
            and request['deadline_ns'] - request['started_ns'] == 120000000000,
            'original owner request/limits differ')
    require(type(row['started_ns']) is int and type(row['stopped_ns']) is int
            and row['started_ns'] <= request['started_ns'] <= row['stopped_ns'],
            'actual ordered owner interval differs')
    for key in ('stdout.raw', 'stderr.raw', 'owner.json.stdout.log', 'owner.json.stderr.log'):
        capture.take(row[key]['path'], row[key])
    require(capture.take(row['owner.json.stderr.log']['path']) == b'', 'owner diagnostic stderr differs')
    return capture.take(row['stdout.raw']['path']), capture.take(row['stderr.raw']['path'])


def native_command(capture, row, code, image, data, args, mode='ordinary', *, expected_image_path):
    out, err = owner(capture, row, code)
    request_raw = capture.take(row['request']['path'], row['request'])
    request = parsed(request_raw)
    require(row['image']['path'] == str(expected_image_path),
            'actual image path is not the required built/installed/copied executable')
    actual_image = capture.take(expected_image_path, row['image'])
    actual_input = capture.take(row['input']['path'], row['input'])
    require(actual_image == image and actual_input == data, 'actual child image/input differs')
    expected = {'schema': 'hepta.hia.exec-release-exec-request.v1',
        'image': row['image']['path'], 'image_sha256': sha256(image).hexdigest(),
        'input': row['input']['path'], 'input_sha256': sha256(data).hexdigest(),
        'arguments': list(args), 'mode': mode}
    require(exact(request, expected), 'actual captured exec request differs')
    require(row['command'][-4:] == ['--request', row['request']['path'],
                                  '--sha256', sha256(request_raw).hexdigest()],
            'actual child argv does not bind captured request')
    return out, err


def native_compile(capture, folder, label, compiler, source, produced):
    receipt_raw = capture.take(folder / (label + '.receipt.json'))
    receipt = parsed(receipt_raw)
    request = parsed(capture.take(folder / (label + '.request.json')))
    input_raw = capture.take(folder / (label + '.input.bin'))
    output_raw = capture.take(folder / (label + '.output.bin'))
    require(input_raw == source and capture.take(request['source']) == source
            and capture.take(request['image']) == compiler
            and request['image_sha256'] == sha256(compiler).hexdigest()
            and request['source_sha256'] == sha256(source).hexdigest()
            and exact(request['capacity'], 1 << 20)
            and exact(request['workspace_size'], 1 << 20)
            and exact(request['workspace_fill'], 0)
            and request['format'] == 'flat-x86-64'
            and request['output'] == str(folder / (label + '.output.bin')),
            'actual native request/input differs')
    size = len(produced)
    require(0 < size <= len(output_raw) == 1 << 20 and output_raw[:size] == produced,
            'actual native output prefix/extent differs')
    for field, value in (('status', 'returned'), ('abi_status', 0), ('core_u32', size),
        ('result_u64', size), ('source_unchanged', True), ('forbidden_compiler_modules_loaded', []),
        ('artifact_sha256', sha256(compiler).hexdigest()), ('image_sha256', sha256(compiler).hexdigest()),
        ('input_sha256', sha256(source).hexdigest()), ('source_sha256', sha256(source).hexdigest()),
        ('input_bytes', len(source)), ('output_sha256', sha256(output_raw).hexdigest()),
        ('format', 'flat-x86-64'), ('return_encoding', 'zero-extended-u32')):
        require(field in receipt and exact(receipt[field], value), 'native receipt field differs: ' + field)
    require(capture.take(folder / (label + '.stderr.log')) == b'', 'native compiler/packer stderr differs')
    stdout = parsed(capture.take(folder / (label + '.stdout.log')))
    for key, value in stdout.items():
        require(key in receipt and exact(receipt[key], value), 'native raw child stdout differs from receipt')
    return receipt


def build_evidence(capture, report, repo, development, *, native_context=None):
    folder = Path(report['path']).parent
    build = capture.record(report)
    require(build['schema'] == 'hepta.hia.exec-release-build.v1'
            and build['status'] == 'NATIVE_EXEC_RELEASE_BUILT'
            and exact(build['development_only'], development)
            and build['authority'] == ('EXPLICIT_DEVELOPMENT_BUILD_ONLY' if development else 'CURRENT_SOURCE_COLD'),
            'builder authority differs')
    compiler = capture.take(folder / 'captured-compiler.image.bin')
    require(sha256(compiler).hexdigest() == build['compiler_sha256'], 'captured compiler pin differs')
    images = {}
    for label, source_name in (('policy', 'exec_release_policy'), ('packer', 'exec_release_packer'),
                               ('frontend', 'core_json_frontend'), ('sha256', 'sha256_stream')):
        image = capture.take(folder / build['image_paths'][label])
        source = capture.take(repo / 'examples/hia_bootstrap' / (source_name + '.hepta'))
        receipt = native_compile(capture, folder, label, compiler, source, image)
        require(exact(receipt, build['compile_receipts'][label])
                and sha256(image).hexdigest() == build['image_sha256'][label],
                'complete original compile receipt differs')
        images[label] = image
    frame = struct.pack('<5Q', int.from_bytes(b'HIAERB01', 'little'),
        len(images['policy']), len(images['frontend']), len(compiler), len(images['sha256']))
    frame += images['policy'] + images['frontend'] + compiler + images['sha256']
    executable = capture.take(folder / build['executable_path'])
    elf(executable)
    receipt = native_compile(capture, folder, 'native-pack', images['packer'], frame, executable)
    require(exact(receipt, build['pack_receipt']) and sha256(frame).hexdigest() == build['packer_frame_sha256']
            and len(frame) == build['packer_frame_bytes']
            and sha256(executable).hexdigest() == build['executable_sha256']
            and len(executable) == build['executable_bytes'], 'actual final executable binding differs')
    native = False
    if not development:
        cold_raw = capture.take(folder / 'captured-cold.json')
        cold = parsed(cold_raw)
        require(sha256(cold_raw).hexdigest() == build['cold_report_sha256'],
                'captured cold report pin differs')
        native = cold.get('schema') == NATIVE_COLD
        if native:
            context = (native_locations(capture, build.get('native_cold_inputs'), repo,
                build['source_manifest'], compiler=compiler, cold_raw=cold_raw)
                if native_context is None else native_context)
            require(exact(build.get('native_cold_inputs'), context['binding'])
                    and exact(build['source_manifest'], context['sources'])
                    and compiler == context['compiler'] and cold_raw == context['cold'],
                    'builder differs from the original native campaign')
            native_development_inputs(capture, repo, build.get('development_inputs'))
            native_custody(capture, repo, build.get('component_input_custody'), context,
                           (*EXEC_SOURCES, *DEVELOPMENT_INPUTS))
            require(set(build['source_sha256']) == set(EXEC_SOURCES),
                    'complete native exec builder source inventory differs')
        else:
            require(cold['schema'] == 'hepta.hia.selfhost-cold-replay.v1'
                    and cold['status'] == 'COLD_SELFHOST_REPLAY_PASS'
                    and exact(cold['returncode'], 0)
                    and set(cold['checks']) == COLD_CHECKS and all(v is True for v in cold['checks'].values())
                    and cold['generation_sha256'] == [build['compiler_sha256']] * 3
                    and exact(cold['source_manifest'], build['source_manifest']),
                    'complete matching-cold builder admission differs')
    else:
        require(build['cold_report_sha256'] is None
                and not any(name in build for name in ('native_cold_inputs', 'component_input_custody')),
                'DEV evidence cannot acquire a cold claim')
    for relative, source_sha in build['source_sha256'].items():
        relative_name(relative)
        require(sha256(capture.take(repo / relative)).hexdigest() == source_sha
                and (native or build['source_manifest'].get(relative) == source_sha),
                'specific builder source changed')
    return build, executable, compiler


def installer_evidence(capture, report, repo, development, compiler, *, native_context=None):
    folder = Path(report['path']).parent
    build = capture.record(report)
    if development:
        require(build['schema'] == 'hepta.hia.exec-release-dev-installer.v1'
                and build['development_only'] is True, 'DEV installer identity differs')
        labels = (('release_install_policy', 'release_install_policy'),
                  ('release_install_packer', 'release_install_packer'), ('sha256_stream', 'sha256_stream'))
        pack_label = 'installer-pack'
        executable = capture.take(build['executable']['path'], build['executable'])
    else:
        require(build['schema'] == 'hepta.hia.release-install-build.v1'
                and build['status'] == 'NATIVE_RELEASE_INSTALLER_BUILT', 'original installer identity differs')
        labels = (('policy', 'release_install_policy'), ('packer', 'release_install_packer'),
                  ('sha256', 'sha256_stream'))
        pack_label = 'release-pack'
        executable = capture.take(folder / build['executable_path'])
        require(sha256(executable).hexdigest() == build['executable_sha256'], 'installer executable pin differs')
    require(sha256(compiler).hexdigest() == build['compiler_sha256'], 'installer compiler pin differs')
    if native_context is not None:
        require(not development and exact(build['source_manifest'], native_context['sources'])
                and build['cold_report_sha256'] == sha256(native_context['cold']).hexdigest(),
                'installer differs from the original native cold campaign')
        expected_sources = {name: sha256(capture.bounded(repo / name, 64 << 20,
                            allow_empty=True)).hexdigest() for name in INSTALLER_SOURCES}
        require(exact(build['source_sha256'], expected_sources), 'installer source inventory/pins differ')
        native_development_inputs(capture, repo, build.get('development_inputs'))
        native_custody(capture, repo, build.get('component_input_custody'), native_context,
                       (*INSTALLER_SOURCES, *DEVELOPMENT_INPUTS))
    images = []
    for label, source_name in labels:
        image = capture.take(folder / (label + '.image.bin'))
        source = capture.take(repo / 'examples/hia_bootstrap' / (source_name + '.hepta'))
        actual = native_compile(capture, folder, label, compiler, source, image)
        require(exact(actual, build['compile_receipts'][label]), 'installer complete compile receipt differs')
        images.append(image)
    frame = struct.pack('<3Q', int.from_bytes(b'HIAINS01', 'little'), len(images[0]), len(images[2])) + images[0] + images[2]
    receipt = native_compile(capture, folder, pack_label, images[1], frame, executable)
    require(exact(receipt, build['pack_receipt']), 'installer pack receipt differs')
    elf(executable)
    return executable


def read_evidence(repo, report_path, expected_report_pin, output):
    repo, report_path, output = Path(repo).resolve(), Path(report_path).resolve(), Path(output).resolve()
    capture, errors = Capture(), []
    evidence = report_path.parent
    groups = {}
    observed = {}
    development = None
    try:
        report_raw = capture.take(report_path, expected_report_pin)
        report = parsed(report_raw)
        require(report['schema'] == 'hepta.hia.exec-release-qualification.v1', 'producer schema differs')
        development = report['development_only']
        require(type(development) is bool, 'authority choice is not an exact bool')
        require(report['status'] == ('PASS_EXPLICIT_DEVELOPMENT_FINITE_ONLY' if development else
                'PASS_CURRENT_SOURCE_NATIVE_EXEC_RELEASE_FINITE'), 'producer terminal remains HOLD')
        required = plan()
        require(exact(report['planned'], required)
                and exact(parsed(capture.take(evidence / 'planned.json')), required)
                and [{'id': r['id'], 'group': r['group']} for r in report['commands']] == required,
                'complete 44-command inventory/order differs')
        require(report['errors'] == [] and report['missing_commands'] == [], 'producer is incomplete')
        expected_groups = {GROUPS[0]: list(VALID), GROUPS[1]: [name for name, _ in REFUSALS],
            GROUPS[2]: list(KERNEL), GROUPS[3]: ['complete-no-replace-corruption'],
            GROUPS[4]: ['complete-copied-runtime']}
        require(set(report['groups']) == set(expected_groups), 'complete group inventory differs')
        for group, labels in expected_groups.items():
            require(exact(report['groups'][group], [{'id': name, 'status': 'PASS'} for name in labels]),
                    'producer group is incomplete or remains HOLD: ' + group)
        for flag in ('all_input_equivalence_proved', 'ordinary_cli_default_changed', 'public_vm_replaced',
                     'whole_native_delivery_qualified', 'cold_or_gc_or_existing_resource_holds_resolved'):
            require(report[flag] is False, 'finite evidence widened its scope')
        for key, relative in (('consumed_files', 'consumed-files.json'),
                              ('expectations', 'expectations.json'),
                              ('builder_report', 'builder/build.json'),
                              ('installer_report', 'installer-build/build.json')):
            require(type(report[key]) is dict and report[key]['path'] == str(evidence / relative),
                    'producer control path is not the required fresh evidence location: ' + key)
        ledger = capture.record(report['consumed_files'])
        paths = [row['path'] for row in ledger]
        require(len(paths) == len(set(paths)) and paths == sorted(paths), 'consumption ledger duplicates/order')
        for entry in ledger:
            capture.take(entry['path'], entry)
        source_map = report['source_manifest']
        require(type(source_map) is dict and source_map, 'complete source map is absent')
        for relative, digest in source_map.items():
            require(type(relative) is str and not Path(relative).is_absolute() and '..' not in Path(relative).parts,
                    'source path escapes repository')
            require(sha256(capture.take(repo / relative)).hexdigest() == digest, 'current source pin differs')
        contract_raw = capture.take(repo / CONTRACT)
        contract = parsed(contract_raw)
        require(exact({**contract['source_identity']['files'], CONTRACT: sha256(contract_raw).hexdigest()}, source_map),
                'producer map is not the complete current contract map')
        frozen = capture.record(report['expectations'])
        require(frozen['schema'] == 'hepta.hia.exec-release-expectations.v1'
                and frozen['candidate_started'] is False and frozen['whole_native_delivery_qualified'] is False
                and exact(frozen['source_manifest'], source_map) and exact(frozen['planned'], required),
                'original-first freeze differs')
        native_context, qualifier_inputs = None, None
        if report.get('native_cold_inputs') is not None:
            require(not development, 'DEV evidence cannot acquire native cold inputs')
            native_context = native_locations(capture, report['native_cold_inputs'], repo, source_map)
            require(exact(frozen.get('native_cold_inputs'), report['native_cold_inputs'])
                    and exact(frozen.get('component_input_custody'), report.get('component_input_custody')),
                    'original-first native input freeze differs')
            native_development_inputs(capture, repo, report.get('development_inputs'))
            qualifier_inputs = native_custody(capture, repo, report.get('component_input_custody'),
                native_context, (*EXEC_SOURCES, 'tools/hia_selfhost_process_owner.py', *DEVELOPMENT_INPUTS))
        original_raw = []
        for index in range(2):
            row = report['commands'][index]
            stdout, stderr = owner(capture, row, 0)
            require(stdout == b'' and stderr == b'', 'original child raw output differs')
            require(exact(row['original'], frozen['originals'][index]), 'original freeze raw pin differs')
            original_raw.append(capture.take(row['original']['path'], row['original']))
        require(original_raw[0] == original_raw[1], 'complete original-first and second bytes differ')
        reference = parsed(original_raw[0])
        require(reference['schema'] == 'hepta.hia.exec-release-originals.v1'
                and [r['id'] for r in reference['cases']] == list(VALID), 'original domain differs')
        expected_input_ids = list(VALID) + ['refusal-' + name for name, _ in REFUSALS]
        require(type(frozen['inputs']) is list
                and [row['id'] for row in frozen['inputs']] == expected_input_ids,
                'all fourteen original/refusal inputs must occur once in the fixed order')
        frozen_inputs = {row['id']: row for row in frozen['inputs']}
        require(len(frozen_inputs) == 14, 'complete valid/refusal input inventory differs')
        for row in frozen['inputs']:
            capture.take(row['path'], row)
        require(report['commands'][1]['stopped_ns'] <= frozen['frozen_ns']
                < report['commands'][2]['started_ns'], 'original freeze did not precede the actual candidate')
        for earlier, later in zip(report['commands'], report['commands'][1:]):
            require(earlier['stopped_ns'] <= later['started_ns'], 'child order overlaps/reverses')
        fixed_sources = tuple(repo / name for name in (
            'tools/hia_selfhost_process_owner.py', 'tools/hia_exec_release_child.py',
            'tests/hia_exec_release_controls.py'))
        python = report['commands'][0]['command'][0]
        require(type(python) is str and Path(python).is_absolute(), 'actual Python setup path is absent')
        for index, row in enumerate(report['commands']):
            require(set(row['source_pins']) == {str(path) for path in fixed_sources},
                    'complete actual owner/setup/original source inventory differs')
            for path, expected in row['source_pins'].items():
                raw = capture.take(path, expected)
                relative = str(Path(path).relative_to(repo))
                source_pin = (source_map.get(relative) if qualifier_inputs is None
                              else qualifier_inputs.get(relative, {}).get('sha256'))
                require(source_pin == sha256(raw).hexdigest(),
                        'actual owner/setup/original source is outside the admitted custody')
            actual_request = parsed(capture.take(row['owner.json.request.json']['path']))
            require(actual_request['implementation_sha256'] == sha256(capture.take(fixed_sources[0])).hexdigest(),
                    'owner actual implementation pin differs')
            env = actual_request['env']
            required_env = {'PATH': '/usr/bin:/bin', 'HOME': row['directory'],
                'LANG': 'C.UTF-8', 'LC_ALL': 'C.UTF-8', 'TZ': 'UTC'}
            require(type(env) is dict and set(env) in (set(required_env), set(required_env) | {'LD_LIBRARY_PATH'})
                    and all(type(value) is str for value in env.values())
                    and all(env.get(key) == value for key, value in required_env.items()),
                    'actual setup environment contains an unbound selection or differs')
            if index < 2:
                expected_command = [python, '-I', '-S', '-B', str(fixed_sources[2]),
                                    '--originals', row['original']['path']]
            else:
                request_raw = capture.take(row['request']['path'], row['request'])
                expected_command = [python, '-I', '-S', '-B', str(fixed_sources[1]),
                    '--request', row['request']['path'], '--sha256', sha256(request_raw).hexdigest()]
            require(exact(row['command'], expected_command),
                    'actual full original/setup command differs from the frozen source path')
        build, app, compiler = build_evidence(capture, report['builder_report'], repo, development,
                                               native_context=native_context)
        require(exact(build['source_manifest'], source_map), 'builder/full observation source map differs')
        release = installer_evidence(capture, report['installer_report'], repo, development, compiler,
                                     native_context=native_context)
        by_id = {row['id']: row for row in report['commands']}
        packages, programs, roots = {}, {}, {}
        for case in reference['cases']:
            identity, source = case['id'], bytes.fromhex(case['source_hex'])
            require(capture.take(frozen_inputs[identity]['path']) == source
                    and sha256(source).hexdigest() == case['source_sha256'], 'original exact source input differs')
            out, err = native_command(capture, by_id[identity + '-build'], 0, app, source,
                                     (case['syntax'], sha256(source).hexdigest()),
                                     expected_image_path=evidence / 'builder/hia-exec-release')
            source_member, program = package(out)
            require(source_member == source, 'entire raw source is not preserved in member')
            expected_receipt = {
                'schema': 'hepta.hia.exec-release.v1', 'status': 'PACKAGE_BUILT', 'syntax': case['syntax'],
                'profile': 'selfhost-exec-linux-x86_64.v1', 'source_sha256': sha256(source).hexdigest(),
                'image_sha256': sha256(program).hexdigest(), 'package_sha256': sha256(out).hexdigest(),
                'source_bytes': len(source), 'image_bytes': len(program), 'package_bytes': len(out),
                'members': 2, 'runtime_python': False, 'generated_program_executed': False,
                'installed': False, 'published': False}
            require(exact(parsed(err), expected_receipt), 'complete HIA package receipt differs')
            digest = sha256(out).hexdigest()
            root = evidence / 'releases' / identity
            for operation in ('install', 'verify'):
                stdout, stderr = native_command(capture, by_id[identity + '-' + operation], 0,
                    release, out, (operation, str(root), digest),
                    expected_image_path=evidence / 'installer-build/hia-release')
                require(stderr == b'' and exact(parsed(stdout), {
                    'schema': 'hepta.hia.release-install.v1', 'sha256': digest,
                    'files': 2, 'bytes': len(out), 'published': operation == 'install'}), 'native install/verify receipt')
            installed = root / digest
            require(installed.stat().st_mode & 0o7777 == 0o500
                    and sorted(p.name for p in installed.iterdir()) == ['program', 'source.hepta'],
                    'actual installed directory differs')
            for name, mode, raw in (('source.hepta', 0o400, source), ('program', 0o500, program)):
                target = installed / name
                require(capture.take(target) == raw and target.stat().st_mode & 0o7777 == mode,
                        'actual installed member bytes/mode differs')
            require([r['input_hex'] for r in case['executions']] == list(STDIN), 'complete original inputs differ')
            for result in case['executions']:
                original = result['result']
                require(original['status'] == 'returned' and exact(original['values'], [1, int(result['stdout_hex'], 16)])
                        and exact(original['resources']['live_owners'], 0)
                        and exact(original['resources']['live_local_loans'], 0), 'complete original VM record differs')
                stdout, stderr = native_command(capture, by_id[identity + '-exec-' + result['input_hex']],
                    0, program, bytes.fromhex(result['input_hex']), (),
                    expected_image_path=installed / 'program')
                require(stderr == b'' and stdout.hex() == result['stdout_hex'], 'actual native ET_EXEC result differs')
            packages[identity], programs[identity], roots[identity] = out, program, root
        groups[GROUPS[0]] = {'commands': 18, 'installed_program_executions': 9, 'status': 'PASS'}
        echo = bytes.fromhex(reference['cases'][0]['source_hex'])
        require(echo.count(b'v8 selfhost_exec\n') == 1, 'frozen original executable echo marker differs')
        flat = echo.replace(b'v8 selfhost_exec\n', b'v8 selfhost\n', 1)
        independent_refusals = (
            ('empty', b'', 'assembly', None, (), 2),
            ('bad-header', b'not HIA\n', 'assembly', None, (), 2),
            ('bad-utf8', b'\xff', 'assembly', None, (), 2),
            ('flat-profile', flat, 'assembly', None, (), 6),
            ('invalid-json', b'{}', 'core-json', None, (), 2),
            ('source-digest-mismatch', echo, 'assembly', '0' * 64, (), 5),
            ('upper-digest', echo, 'assembly', 'A' * 64, (), 64),
            ('unknown-syntax', echo, 'unknown', None, (), 64),
            ('extra-argument', echo, 'assembly', None, ('unexpected',), 64),
            ('assembly-input-overflow', b' ' * ((1 << 20) + 1), 'assembly', None, (), 3),
            ('json-input-overflow', b' ' * ((8 << 20) + 1), 'core-json', None, (), 3),
        )
        require([(name, code) for name, _, _, _, _, code in independent_refusals] == list(REFUSALS),
                'independent refusal inventory differs')
        for name, expected_data, syntax, wanted_digest, extra, code in independent_refusals:
            item = frozen_inputs['refusal-' + name]
            data = capture.take(item['path'], item)
            arguments = [syntax, sha256(expected_data).hexdigest() if wanted_digest is None else wanted_digest, *extra]
            require(data == expected_data and exact(item['arguments'], arguments)
                    and exact(item['expected_returncode'], code),
                    'frozen refusal bytes/arguments/class differ from the independent complete specification')
            out, err = native_command(capture, by_id['refusal-' + name], code, app, data, arguments,
                expected_image_path=evidence / 'builder/hia-exec-release')
            require(out == b'' and exact(parsed(err), {'schema': 'hepta.hia.exec-release.v1',
                'status': 'rejected', 'code': code, 'observed_stdout_bytes': 0,
                'installed': False, 'published': False}), 'complete refusal observation differs')
        groups[GROUPS[1]] = {'commands': 11, 'status': 'PASS'}
        echo = bytes.fromhex(reference['cases'][0]['source_hex'])
        for mode in KERNEL:
            out, err = native_command(capture, by_id['kernel-' + mode], 4, app, echo,
                ('assembly', sha256(echo).hexdigest()), mode,
                expected_image_path=evidence / 'builder/hia-exec-release')
            require(out == b'' and exact(parsed(err), {'schema': 'hepta.hia.exec-release.v1',
                'status': 'rejected', 'code': 4, 'observed_stdout_bytes': 0,
                'installed': False, 'published': False}), 'complete kernel refusal observation differs')
        groups[GROUPS[2]] = {'commands': 3, 'status': 'PASS'}
        package_raw, root = packages['assembly-echo'], roots['assembly-echo']
        digest = sha256(package_raw).hexdigest()
        for label, op, code in (('existing-install', 'install', 14), ('existing-verify', 'verify', 0),
                                ('corrupt-verify', 'verify', 11), ('restored-verify', 'verify', 0)):
            stdout, stderr = native_command(capture, by_id[label], code, release, package_raw,
                                           (op, str(root), digest),
                                           expected_image_path=evidence / 'installer-build/hia-release')
            if code == 0:
                require(stderr == b'' and exact(parsed(stdout), {
                    'schema': 'hepta.hia.release-install.v1', 'sha256': digest, 'files': 2,
                    'bytes': len(package_raw), 'published': False}), 'read-only verify receipt differs')
            else:
                require(stdout == b'', 'rejected installation wrote success output')
        before = capture.take(evidence / 'corruption-before.raw')
        during = capture.take(evidence / 'corruption-during.raw')
        restored = capture.take(evidence / 'corruption-restored.raw')
        mutation = parsed(capture.take(evidence / 'corruption.json'))
        require(before == echo and during == before + b'\n' and restored == before
                and exact(mutation['source_before'], pin(before))
                and exact(mutation['source_during'], pin(during))
                and exact(mutation['source_restored'], pin(restored))
                and type(mutation['inode_before']) is int
                and mutation['inode_before'] == mutation['inode_during'] == mutation['inode_restored']
                and mutation['test_owned_control'] is True, 'explicit real corruption/restoration evidence differs')
        groups[GROUPS[3]] = {'commands': 4, 'status': 'PASS'}
        out, err = native_command(capture, by_id['copied-build'], 0, app, echo,
                                 ('assembly', sha256(echo).hexdigest()),
                                 expected_image_path=evidence / 'copied/builder')
        require(out == package_raw and exact(parsed(err), parsed(capture.take(by_id['assembly-echo-build']['stderr.raw']['path']))),
                'copied runtime package/receipt differs')
        copied_root = evidence / 'copied' / 'releases'
        for op in ('install', 'verify'):
            stdout, stderr = native_command(capture, by_id['copied-' + op], 0, release, package_raw,
                (op, str(copied_root), digest), expected_image_path=evidence / 'copied/installer')
            require(stderr == b'' and exact(parsed(stdout), {'schema': 'hepta.hia.release-install.v1',
                'sha256': digest, 'files': 2, 'bytes': len(package_raw), 'published': op == 'install'}),
                'copied native installer differs')
        for result in reference['cases'][0]['executions']:
            stdout, stderr = native_command(capture, by_id['copied-exec-' + result['input_hex']], 0,
                programs['assembly-echo'], bytes.fromhex(result['input_hex']), (),
                expected_image_path=copied_root / digest / 'program')
            require(stderr == b'' and stdout.hex() == result['stdout_hex'], 'copied ET_EXEC differs')
        groups[GROUPS[4]] = {'commands': 6, 'status': 'PASS'}
        observed = {'original_complete_records': 2, 'actual_owned_commands': 44,
                    'native_installed_program_executions': 12, 'complete_case_order': required}
    except Exception as error:
        errors.append({'type': type(error).__name__, 'message': str(error)})
    try:
        capture.stable()
    except Exception as error:
        errors.append({'type': type(error).__name__, 'message': str(error)})
    status = ('PASS_READBACK_EXPLICIT_DEV_FINITE_ONLY' if development else
              'PASS_READBACK_CURRENT_SOURCE_NATIVE_EXEC_RELEASE_FINITE') if not errors else 'HOLD'
    result = {'schema': 'hepta.hia.exec-release-readback.v1', 'status': status,
        'evidence_integrity': 'PASS' if not errors else 'HOLD', 'errors': errors,
        'producer_report': {'path': str(report_path), **pin(capture.raw[report_path])}
            if report_path in capture.raw else {'path': str(report_path), **expected_report_pin},
        'development_only': development, 'groups': groups, 'observed': observed,
        'all_input_equivalence_proved': False, 'ordinary_cli_default_changed': False,
        'public_vm_replaced': False, 'whole_native_delivery_qualified': False,
        'cold_or_gc_or_existing_resource_holds_resolved': False}
    output.mkdir(mode=0o700)
    ledger = [{'path': str(path), **pin(raw)} for path, raw in sorted(capture.raw.items())]
    with (output / 'consumed-raw.json').open('x') as stream:
        json.dump(ledger, stream, sort_keys=True, indent=2); stream.write('\n')
    with (output / 'READBACK.json').open('x') as stream:
        json.dump(result, stream, sort_keys=True, indent=2); stream.write('\n')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--report-sha256', required=True)
    parser.add_argument('--report-bytes', type=int, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    require(re.fullmatch('[0-9a-f]{64}', args.report_sha256) is not None
            and args.report_bytes > 0, 'external producer raw pin is required')
    result = read_evidence(args.repo, args.report,
        {'bytes': args.report_bytes, 'sha256': args.report_sha256}, args.output)
    print(json.dumps({'status': result['status'], 'output': str(args.output)}))
    return 0 if result['status'].startswith('PASS_') else 1


if __name__ == '__main__':
    raise SystemExit(main())
