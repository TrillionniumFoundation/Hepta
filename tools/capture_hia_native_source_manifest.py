"""Capture committed native inputs before development source preparation.

This observer grants no cold or image qualification. Every source byte comes
from its admitted regular file descriptor, reached through directory handles
without following links. Git supplies the independently selected complete path
and blob authority; the preparation result must later equal this capture.
"""
from pathlib import Path
from hashlib import sha1, sha256
import argparse
import json
import os
import re
import stat
import struct
import subprocess
import sys

MAXIMUM_SOURCE_BYTES = 67108864
# Complete sorted path set from F2 510183899726a93c5a6cd219533228d476ca9433.
# The digest covers every ASCII path followed by one newline, including the last.
ORIGINAL_SOURCE_PATHS_SHA256 = '4154048cf53580c7d542672cbb0b1e1cf814595a37164816b4d34da6002b238d'
SEALED_CONFIG_SOURCE_PATHS = (
    'docs/HIA_MCP_SEALED_CONFIG_BOOTSTRAP_V1.json',
    'examples/hia_bootstrap/mcp_service_sealed_config_bootstrap_v1.hepta',
)
PRIVATE_COLD_SHA_SOURCE_PATHS = ('examples/hia_bootstrap/seed_cold_sha_backend.hepta',)
DIRECT_COLD_SHA_SOURCE_PATHS = ('examples/hia_bootstrap/seed_cold_direct_backend.hepta',)
WORKER_BOOTSTRAP_SOURCE_PATHS = ('examples/hia_bootstrap/mcp_service_operator_cwd_v1.hepta', 'examples/hia_bootstrap/worker_bootstrap_root_v1.hepta', 'examples/hia_bootstrap/worker_bootstrap_root_v1_packer.hepta', 'tools/hia_worker_root_ports.S')
DIRECTORY_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC


def require(condition, message):
    if not condition:
        raise ValueError(message)


def directory_identity(info):
    return info.st_dev, info.st_ino, info.st_mode, info.st_uid


def file_identity(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_nlink,
            info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def relative_parts(name):
    require(type(name) is str and 1 <= len(name) <= 4095
            and re.fullmatch('[A-Za-z0-9_./-]+', name) is not None, 'invalid source path')
    parts = name.split('/')
    require(all(part not in ('', '.', '..', '.git', '__pycache__') for part in parts),
            'invalid source path component')
    return parts


def validate_source_paths(paths):
    """Admit complete original, sealed-config and explicit private SHA source domains."""
    require(type(paths) is list and len(paths) in (1897, 1899, 1900, 1901, 1905)
            and all(type(name) is str for name in paths)
            and paths == sorted(set(paths)), 'complete source path authority differs')
    for name in paths:
        relative_parts(name)
    additions = set(paths).intersection(SEALED_CONFIG_SOURCE_PATHS)
    require(not additions or additions == set(SEALED_CONFIG_SOURCE_PATHS),
            'sealed configuration source successor must contain both declared inputs')
    private = set(paths).intersection(PRIVATE_COLD_SHA_SOURCE_PATHS)
    require(not private or (private == set(PRIVATE_COLD_SHA_SOURCE_PATHS)
            and additions == set(SEALED_CONFIG_SOURCE_PATHS)),
            'private SHA source successor requires its exact sealed-config predecessor')
    direct = set(paths).intersection(DIRECT_COLD_SHA_SOURCE_PATHS)
    require(not direct or (direct == set(DIRECT_COLD_SHA_SOURCE_PATHS)
            and private == set(PRIVATE_COLD_SHA_SOURCE_PATHS)),
            'direct-register source successor requires its complete private SHA predecessor')
    worker = set(paths).intersection(WORKER_BOOTSTRAP_SOURCE_PATHS)
    require(not worker or (worker == set(WORKER_BOOTSTRAP_SOURCE_PATHS)
            and direct == set(DIRECT_COLD_SHA_SOURCE_PATHS)),
            'Worker root source successor requires all four inputs and its complete direct predecessor')
    original = [name for name in paths
                if name not in SEALED_CONFIG_SOURCE_PATHS
                and name not in PRIVATE_COLD_SHA_SOURCE_PATHS
                and name not in DIRECT_COLD_SHA_SOURCE_PATHS
                and name not in WORKER_BOOTSTRAP_SOURCE_PATHS]
    require(len(original) == 1897
            and sha256(''.join(name + '\n' for name in original).encode('ascii')).hexdigest()
                == ORIGINAL_SOURCE_PATHS_SHA256,
            'original complete source path authority differs')


class SourceTree:
    """Hold the admitted source directory chain for complete descriptor reads."""
    def __init__(self, source):
        self.source = Path(source)
        require(self.source.is_absolute() and '..' not in self.source.parts,
                'source root must be an absolute path without parent traversal')
        self.handles, self.entries = [], []
        try:
            descriptor = os.open('/', DIRECTORY_FLAGS)
            self.handles.append(descriptor)
            self.root_identity = directory_identity(os.fstat(descriptor))
            for part in self.source.parts[1:]:
                descriptor = self._directory(descriptor, part, self.handles, self.entries)
            self.descriptor = descriptor
            self.verify()
        except BaseException:
            self.close()
            raise

    @staticmethod
    def _directory(parent, name, handles, entries):
        before = os.stat(name, dir_fd=parent, follow_symlinks=False)
        require(stat.S_ISDIR(before.st_mode), 'source parent is not a directory')
        descriptor = os.open(name, DIRECTORY_FLAGS, dir_fd=parent)
        handles.append(descriptor)
        expected = directory_identity(before)
        require(directory_identity(os.fstat(descriptor)) == expected,
                'opened source directory differs from admitted entry')
        require(directory_identity(os.stat(name, dir_fd=parent, follow_symlinks=False)) == expected,
                'source directory changed during admission')
        entries.append((parent, name, descriptor, expected))
        return descriptor

    @staticmethod
    def _verify_entries(entries):
        for parent, name, descriptor, expected in entries:
            require(directory_identity(os.fstat(descriptor)) == expected
                    and directory_identity(os.stat(name, dir_fd=parent, follow_symlinks=False)) == expected,
                    'admitted source directory binding changed')

    def verify(self):
        require(directory_identity(os.fstat(self.handles[0])) == self.root_identity,
                'root directory identity changed')
        self._verify_entries(self.entries)

    def read(self, name, maximum=MAXIMUM_SOURCE_BYTES):
        parts = relative_parts(name)
        require(type(maximum) is int and 0 <= maximum <= MAXIMUM_SOURCE_BYTES, 'invalid source read limit')
        self.verify()
        handles, entries, descriptor = [], [], None
        try:
            parent = self.descriptor
            for part in parts[:-1]:
                parent = self._directory(parent, part, handles, entries)
            before = os.stat(parts[-1], dir_fd=parent, follow_symlinks=False)
            require(stat.S_ISREG(before.st_mode) and before.st_uid == os.geteuid()
                    and before.st_nlink == 1 and before.st_size <= maximum,
                    'source is not an admitted owned single-link regular file')
            descriptor = os.open(parts[-1], FILE_FLAGS, dir_fd=parent)
            opened = os.fstat(descriptor)
            require(file_identity(opened) == file_identity(before),
                    'opened source file differs from admitted entry')
            chunks, count = [], 0
            while count <= before.st_size:
                chunk = os.read(descriptor, min(1048576, before.st_size - count + 1))
                if not chunk:
                    break
                chunks.append(chunk)
                count += len(chunk)
            after = os.fstat(descriptor)
            require(file_identity(after) == file_identity(before)
                    and count == before.st_size, 'admitted source file changed during complete read')
            require(file_identity(os.stat(parts[-1], dir_fd=parent, follow_symlinks=False))
                    == file_identity(before), 'source pathname no longer names the admitted file')
            self._verify_entries(entries)
            self.verify()
            return b''.join(chunks), before
        finally:
            if descriptor is not None:
                os.close(descriptor)
            for handle in reversed(handles):
                os.close(handle)

    def close(self):
        for descriptor in reversed(self.handles):
            os.close(descriptor)
        self.handles.clear()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'duplicate source authority field')
        result[key] = value
    return result


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def publish_new(output, files):
    require(output.is_absolute() and '..' not in output.parts, 'output must be an absolute new path')
    handles, entries = [], []
    with SourceTree(output.parent) as parent:
        try:
            os.mkdir(output.name, mode=0o700, dir_fd=parent.descriptor)
            directory = SourceTree._directory(parent.descriptor, output.name, handles, entries)
            for name, raw in files:
                descriptor = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
                                     0o400, dir_fd=directory)
                try:
                    offset = 0
                    while offset < len(raw):
                        written = os.write(descriptor, raw[offset:])
                        require(written > 0, 'source capture publication did not progress')
                        offset += written
                    os.fsync(descriptor)
                    info = os.fstat(descriptor)
                    require(stat.S_ISREG(info.st_mode) and info.st_uid == os.geteuid()
                            and info.st_nlink == 1 and info.st_size == len(raw),
                            'source capture publication identity differs')
                finally:
                    os.close(descriptor)
            SourceTree._verify_entries(entries)
            parent.verify()
        finally:
            for descriptor in reversed(handles):
                os.close(descriptor)
    with SourceTree(output) as reader:
        for name, raw in files:
            require(reader.read(name)[0] == raw, 'source capture publication bytes differ')


def capture(source, expected_head, expected_tree, output):
    require(not sys.flags.optimize, 'source capture requires enabled assertions')
    source, output = Path(source), Path(output)
    require(re.fullmatch('[0-9a-f]{40}', expected_head) is not None
            and re.fullmatch('[0-9a-f]{40}', expected_tree) is not None, 'invalid exact Git identity')
    def git(*args):
        return subprocess.check_output(['/usr/bin/git', '--no-replace-objects', *args],
                                       cwd=source, timeout=30)
    def identity():
        value = {'head': git('rev-parse', 'HEAD').decode().strip(),
                 'tree': git('rev-parse', 'HEAD^{tree}').decode().strip(),
                 'tracked_status': git('status', '--porcelain=v1', '--untracked-files=no').decode()}
        require(value == {'head': expected_head, 'tree': expected_tree, 'tracked_status': ''},
                'source does not have the clean selected Git identity')
        return value
    before = identity()
    tracked = {}
    for record in git('ls-tree', '-r', '-z', expected_head).split(b'\0'):
        if record:
            metadata, name = record.split(b'\t', 1)
            mode, kind, blob = metadata.decode().split()
            require(name.decode() not in tracked, 'duplicate Git source path')
            tracked[name.decode()] = (mode, kind, blob)
    captured, framed = [], []
    with SourceTree(source) as reader:
        authority_name = 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json'
        authority_raw, _ = reader.read(authority_name, 1048576)
        require(authority_raw == git('show', expected_head + ':' + authority_name),
                'source authority differs from selected Git content')
        authority = json.loads(authority_raw, object_pairs_hook=unique)
        require(type(authority) is dict and set(authority) == {'schema', 'paths'}
                and authority['schema'] == 'hepta.hia.native-source-authority.v1', 'source authority schema differs')
        paths = authority['paths']
        validate_source_paths(paths)
        for name in paths:
            raw, info = reader.read(name)
            mode, kind, blob = tracked[name]
            require(kind == 'blob' and mode in ('100644', '100755')
                    and bool(info.st_mode & 0o111) == (mode == '100755'), 'source Git mode differs')
            require(sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() == blob,
                    'source file bytes differ from selected Git blob')
            digest, encoded = sha256(raw).digest(), name.encode('ascii')
            framed.append(struct.pack('<2Q', len(encoded), len(raw)) + digest + encoded)
            captured.append({'path': name, 'git_mode': mode, 'git_blob': blob, **pin(raw)})
        reader.verify()
        after = identity()
    manifest = b'HIASXM01' + struct.pack('<3Q', len(captured), 1, 0) + b''.join(framed)
    report = {'schema': 'hepta.hia.committed-native-input-manifest.v1', 'source_before': before,
              'source_after': after, 'authority': pin(authority_raw), 'manifest': pin(manifest),
              'all_git_blob_and_descriptor_bytes_verified': True, 'files': captured,
              'whole_cold_qualified': False, 'production_authority_granted': False}
    publish_new(output, [('source-manifest.hiasxm', manifest),
                         ('report.json', (json.dumps(report, indent=2) + '\n').encode())])
    require(identity() == after, 'source identity changed during capture publication')
    print(json.dumps({'source': after, 'source_count': len(captured), 'manifest': pin(manifest),
                      'whole_cold_qualified': False}), flush=True)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--expected-head', required=True)
    parser.add_argument('--expected-tree', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    capture(args.source, args.expected_head, args.expected_tree, args.output)


if __name__ == '__main__':
    main()
