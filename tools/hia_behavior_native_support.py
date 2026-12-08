"""Complete development support for the unchanged historical native test view.

The fixed v7 reader still owns every predecessor byte and absent member.
This helper supplies the complete committed current support tree, then asks
explicit native HIA programs to produce that projected view's own contract.
It grants no cold, release, current semantic, or whole-stack qualification.
"""
from __future__ import annotations
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import stat
import struct
import subprocess
import time

SELF = 'tools/hia_behavior_native_support.py'
AUTHORITY = 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json'
CONTRACT = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
METADATA = 'docs/HIA_NATIVE_SELFHOST_METADATA.json'
ENVIRONMENT = {
    'inventory': 'HEPTA_HIA_BEHAVIOR_NATIVE_INVENTORY',
    'contract': 'HEPTA_HIA_BEHAVIOR_NATIVE_CONTRACT',
}
_EXECUTED_PATH = Path(__file__).resolve()
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()


def selected_tools(environment):
    values = {role: environment.get(name) for role, name in ENVIRONMENT.items()}
    if any(type(value) is not str or not value for value in values.values()):
        raise ValueError('historical native support requires both explicit native inventory and contract programs')
    return {role: Path(value) for role, value in values.items()}


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def _pairs(items):
    value = {}
    for key, item in items:
        if key in value:
            raise ValueError('duplicate historical native support field')
        value[key] = item
    return value


def _stamp(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns)


def _read(path):
    path = Path(path).absolute()
    for parent in (path, *path.parents):
        if parent.is_symlink():
            raise ValueError('historical native support acquired a symlink')
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        raise ValueError('historical native support requires independent regular files')
    raw = path.read_bytes()
    if _stamp(path.lstat()) != _stamp(before) or len(raw) != before.st_size:
        raise ValueError('historical native support changed while captured')
    return raw, stat.S_IMODE(before.st_mode)


class NativeSupport:
    def __init__(self, root, view, physical, history, tools, *, take):
        self.root = Path(root).resolve(strict=True)
        self.root_identity = (self.root.stat().st_dev, self.root.stat().st_ino)
        self.take = take
        if type(tools) is not dict or set(tools) != set(ENVIRONMENT):
            raise ValueError('historical native support program inventory differs')
        self.executables = {}
        for role, selected in tools.items():
            path = Path(selected).absolute()
            raw, mode = _read(path)
            if raw[:4] != b'\x7fELF' or not mode & 0o111:
                raise ValueError('historical native support needs explicit native executable programs')
            self.executables[role] = (path, raw, mode)
        self.head = self.git('rev-parse', 'HEAD').decode().strip()
        self.tree = self.git('rev-parse', 'HEAD^{tree}').decode().strip()
        self.inventory_raw = self.git('ls-tree', '-r', '-z', self.head)
        self.physical = {}
        self.git_rows = {}
        for record in self.inventory_raw.split(b'\0'):
            if not record:
                continue
            prefix, name_bytes = record.split(b'\t', 1)
            mode, kind, blob = prefix.split()
            name = name_bytes.decode('utf-8')
            if (kind != b'blob' or mode not in (b'100644', b'100755')
                    or name.startswith('/') or Path(name).as_posix() != name
                    or any(part in ('', '.', '..', '.git') for part in name.split('/'))
                    or name in self.physical):
                raise ValueError('historical support requires a complete regular committed tree')
            raw, actual_mode = _read(self.root / name)
            if take(self.root / name) != raw:
                raise ValueError('historical support callback differs from complete physical bytes')
            # Git records executability, while the actual checkout may use
            # a more restrictive umask. Preserve and recapture every POSIX bit.
            actual_git_mode = b'100755' if actual_mode & 0o111 else b'100644'
            if (actual_mode & 0o7000 or actual_git_mode != mode
                    or pin(raw)['git_blob'] != blob.decode('ascii')):
                raise ValueError('historical support physical source differs from committed source: ' + name)
            self.physical[name] = (raw, actual_mode)
            self.git_rows[name] = {'mode': mode.decode(), 'blob': blob.decode()}
        if (SELF not in self.physical or self.physical[SELF][0] != _EXECUTED_SOURCE
                or _EXECUTED_PATH != self.root / SELF):
            raise ValueError('historical native support reader differs from the complete committed tree')
        if any(self.physical.get(name) != row for name, row in physical.items()):
            raise ValueError('historical native support differs from fixed carrier captures')
        # The fixed reader, not a guessed Git checkout, defines the old domain.
        fixed = json.loads(physical['tests/fixtures/hia_behavior_input_history_v7.json'][0],
                           object_pairs_hook=_pairs)
        self.absent = tuple(sorted(set(fixed['stage_files']) - set(view)))
        declared_absent = {name for name, relation in fixed['entries'].items()
                           if relation['old'] is None}
        if set(self.absent) != declared_absent:
            raise ValueError('historical support did not retain every explicit absent predecessor')
        self.expected = {name: row for name, row in self.physical.items()
                         if name not in self.absent}
        self.predecessor = {name: (raw, physical[name][1]) for name, raw in view.items()}
        self.expected.update(self.predecessor)
        self.report = {
            'schema': 'hepta.hia.historical-native-support.v1',
            'scope': 'EXPLICIT_DEVELOPMENT_PREDECESSOR_WITH_COMPLETE_CURRENT_SUPPORT',
            'current_graph_qualified': False, 'whole_native_stack_qualified': False,
            'cold_qualification_transferred': False, 'historical_full_checkout_claimed': False,
            'physical_source_head': self.head, 'physical_source_tree': self.tree,
            'complete_git_inventory': pin(self.inventory_raw),
            'physical_current_before': self.pins(self.physical),
            'fixed_predecessor': self.pins(self.predecessor),
            'explicit_absent_predecessors': list(self.absent),
            'native_programs': {role: {'path': str(path), **pin(raw), 'mode': mode}
                                for role, (path, raw, mode) in self.executables.items()},
            'calls': [],
        }
        self.verify()

    def git(self, *arguments):
        return subprocess.check_output(
            ['/usr/bin/git', '--no-replace-objects', '-C', str(self.root), *arguments],
            env={'PATH': '/usr/bin:/bin', 'LANG': 'C', 'LC_ALL': 'C',
                 'GIT_OPTIONAL_LOCKS': '0', 'GIT_NO_LAZY_FETCH': '1'}, timeout=30)

    @staticmethod
    def pins(rows):
        return {name: {**pin(raw), 'mode': mode} for name, (raw, mode) in sorted(rows.items())}

    def verify(self):
        info = self.root.stat()
        if ((info.st_dev, info.st_ino) != self.root_identity
                or self.git('rev-parse', 'HEAD').decode().strip() != self.head
                or self.git('rev-parse', 'HEAD^{tree}').decode().strip() != self.tree
                or self.git('ls-tree', '-r', '-z', self.head) != self.inventory_raw):
            raise ValueError('historical native support committed source identity changed')
        for name, row in self.physical.items():
            if _read(self.root / name) != row or self.take(self.root / name) != row[0]:
                raise ValueError('historical native support physical source changed: ' + name)
        if _read(_EXECUTED_PATH)[0] != _EXECUTED_SOURCE:
            raise ValueError('historical native support loaded reader changed')
        for role, (path, raw, mode) in self.executables.items():
            if _read(path) != (raw, mode):
                raise ValueError('historical native support external program changed: ' + role)

    def build_contract(self, destination):
        from tools.hia_native_worker_source_authority import parse_native_source_authority
        from tools.generate_hia_source_release_cold_admit import native_authority_contract
        destination = Path(destination)
        paths = parse_native_source_authority(self.expected[AUTHORITY][0])
        if not {CONTRACT, AUTHORITY, METADATA} <= set(paths) or set(paths) - set(self.expected):
            raise ValueError('historical native support omits the complete explicit native authority')
        evidence = destination.parent / (destination.name + '-native-support')
        evidence.mkdir(mode=0o700)
        self.evidence = evidence
        owned = {}
        for role, (_, raw, _) in self.executables.items():
            path = evidence / ('hia-source-' + role)
            with path.open('xb') as stream:
                stream.write(raw)
            path.chmod(0o500)
            owned[role] = path

        def save():
            (evidence / 'support.json').write_text(
                json.dumps(self.report, sort_keys=True, indent=2) + '\n')

        def invoke(role, label, data):
            path = owned[role]
            raw = self.executables[role][1]
            if _read(path) != (raw, 0o500):
                raise ValueError('historical native support owned executable changed')
            (evidence / (label + '.stdin')).write_bytes(data)
            start = time.monotonic_ns()
            result = subprocess.run([str(path)], input=data, capture_output=True,
                                    cwd=destination, env={'PATH': ''}, timeout=30)
            (evidence / (label + '.stdout')).write_bytes(result.stdout)
            (evidence / (label + '.stderr')).write_bytes(result.stderr)
            self.report['calls'].append({
                'role': role, 'label': label, 'program': pin(raw), 'input': pin(data),
                'stdout': pin(result.stdout), 'stderr': pin(result.stderr),
                'returncode': result.returncode, 'elapsed_ns': time.monotonic_ns() - start,
                'timeout_seconds': 30, 'empty_path': True,
            })
            save()
            if result.returncode != 0 or result.stderr or _read(path) != (raw, 0o500):
                raise ValueError('historical native support native producer failed: ' + label)
            return result.stdout

        metadata = self.expected[METADATA][0]
        original_contract = self.expected[CONTRACT]
        expected_contract = native_authority_contract(destination, destination / AUTHORITY)
        first = None
        for repetition in range(2):
            rows = [(name.encode('ascii'), *_read(destination / name)) for name in paths]
            manifest = b'HIASXM01' + struct.pack('<3Q', len(rows), 1, 0) + b''.join(
                struct.pack('<2Q', len(name), len(raw)) + sha256(raw).digest() + name
                for name, raw, mode in rows)
            expected_inventory = b'HIASPI01' + struct.pack('<Q', len(rows)) + b''.join(
                struct.pack('<Q', len(name)) + sha256(raw).digest() + name
                for name, raw, mode in rows)
            inventory = invoke('inventory', str(repetition) + '-inventory', manifest)
            if inventory != expected_inventory:
                raise ValueError('historical native inventory differs from every actual source row')
            frame = b'HIASCG01' + struct.pack('<3Q', len(metadata), len(inventory), 0) + metadata + inventory
            contract = invoke('contract', str(repetition) + '-contract', frame)
            if json.loads(contract, object_pairs_hook=_pairs) != expected_contract:
                raise ValueError('historical native contract differs from the independent complete source closure')
            if first is None:
                first = contract
                (destination / CONTRACT).write_bytes(contract)
                (destination / CONTRACT).chmod(original_contract[1])
                self.expected[CONTRACT] = (contract, original_contract[1])
            elif contract != first:
                raise ValueError('historical native contract changed after real self-member recapture')
        if native_authority_contract(destination, destination / AUTHORITY) != expected_contract:
            raise ValueError('historical native source changed during contract production')
        if any(_read(destination / name) != row for name, row in self.predecessor.items()):
            raise ValueError('native support changed a fixed predecessor byte or mode')
        if any((destination / name).exists() for name in self.absent):
            raise ValueError('native support restored an explicitly absent predecessor')
        self.report.update({
            'complete_projected_support': self.pins(self.expected),
            'native_authority_files': len(paths),
            'physical_contract_before': {**pin(original_contract[0]), 'mode': original_contract[1]},
            'projected_native_contract': pin(first),
            'real_self_recapture_byte_fixed_point': True,
            'independent_complete_contract_equal': True,
            'fixed_predecessor_bytes_modes_and_absences_unchanged': True,
        })
        self.verify()
        save()
        self.save = save

    def finish(self):
        self.verify()
        self.report['physical_current_after'] = self.pins(self.physical)
        self.report['physical_current_unchanged'] = True
        self.save()
