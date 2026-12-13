"""Complete 98-token/v8 regression inputs from the actual main Git commit.

Historical code is materialized as data in a new physical tree and executes
the original tests unchanged. Its qualification never transfers to the current
106-token compiler. Only the two shared original test files must be identical
to the current checkout; current HIA behavior has its own native observations.
"""
from __future__ import annotations
import base64
from hashlib import sha1, sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
import zlib

from tools.hia_native_prepare_process import capture
from tools import hia_native_encoder_source_successor as code_identity

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_keyword_source_history.py'
CHILD = 'tools/hia_keyword_history_child.py'
CODE_IDENTITY = 'tools/hia_native_encoder_source_successor.py'
FIXTURE = 'tests/fixtures/hia_keyword_source_history_v1.json'
FIXTURE_PIN = {'bytes': 771193, 'sha256': '75a5e181725564fbf865dcc40bb836e1d22097766c21ca5fd612cfe6b8337670'}
BASE_COMMIT = 'f501602a677fc4fc85ea8344299f1e94c1e555c4'
PATHS = (
    'docs/HIA_SELFHOST_CORE_SUPPORT.json',
    'examples/hia_bootstrap/bytesum.hepta',
    'examples/hia_bootstrap/selfhost.hepta',
    'examples/hia_bootstrap/selfhost_keyword_bundle_packer.hepta',
    'examples/hia_bootstrap/selfhost_keyword_core.hepta',
    'examples/hia_bootstrap/selfhost_keyword_table.hepta',
    'hepta/__init__.py',
    'hepta/artifact_publication.py',
    'hepta/hia_agent_assembly.py',
    'hepta/hia_bounded_memory.py',
    'hepta/hia_capability_flow.py',
    'hepta/hia_core_admission_native.py',
    'hepta/hia_core_lowering_native.py',
    'hepta/hia_execution_observation_native.py',
    'hepta/hia_execution_observation_selection.py',
    'hepta/hia_function_shape_native.py',
    'hepta/hia_instruction_policy_native.py',
    'hepta/hia_json_canonical_native.py',
    'hepta/hia_json_decode.py',
    'hepta/hia_json_decode_native.py',
    'hepta/hia_json_preflight.py',
    'hepta/hia_json_preflight_native.py',
    'hepta/hia_machine_object_native.py',
    'hepta/hia_machine_x64.py',
    'hepta/hia_native_helpers.py',
    'hepta/hia_opcodes.py',
    'hepta/hia_program.py',
    'hepta/hia_program_runtime.py',
    'hepta/hia_program_shape_native.py',
    'hepta/hia_program_tools.py',
    'hepta/hia_schema.py',
    'hepta/hia_sha256_native.py',
    'tests/__init__.py',
    'tests/test_hia_selfhost_keyword_delivery.py',
    'tests/test_hia_selfhost_keyword_modules.py',
    'tools/build_hia_selfhost_keyword_bundle.py',
    'tools/generate_hia_selfhost.py',
    'tools/generate_hia_selfhost_keyword_modules.py',
    'tools/hia_selfhost_bulk.py',
    'tools/hia_selfhost_cases.py',
    'tools/hia_selfhost_cfg_worklist.py',
    'tools/hia_selfhost_chain_elf.py',
    'tools/hia_selfhost_child.py',
    'tools/hia_selfhost_cli_child.py',
    'tools/hia_selfhost_cli.py',
    'tools/hia_selfhost_contract.py',
    'tools/hia_selfhost_effects.py',
    'tools/hia_selfhost_exports.py',
    'tools/hia_selfhost_keyword_cases.py',
    'tools/hia_selfhost_keyword_delivery.py',
    'tools/hia_selfhost_keyword_delivery_cases.py',
    'tools/hia_selfhost_keyword_names.py',
    'tools/hia_selfhost_keywords.py',
    'tools/hia_selfhost_limits.py',
    'tools/hia_selfhost_loans.py',
    'tools/hia_selfhost_multi_results.py',
    'tools/hia_selfhost_names.py',
    'tools/hia_selfhost_owned_elf.py',
    'tools/hia_selfhost_process_owner.py',
    'tools/hia_selfhost_references.py',
    'tools/hia_selfhost_returned_loans.py',
    'tools/hia_selfhost_signed.py',
    'tools/hia_selfhost_tailcalls.py',
    'tools/hia_selfhost_traps.py',
    'tools/qualify_hia_selfhost.py',
    'tools/qualify_hia_selfhost_cli.py',
)
SHARED_TESTS = ('tests/test_hia_selfhost_keyword_modules.py',
                'tests/test_hia_selfhost_keyword_delivery.py')
QUALIFICATION = {'historical_qualification_transferred': False,
                 'current_native_keyword_profile_qualified': False,
                 'whole_cold_qualified': False, 'whole_native_delivery_qualified': False}
EXECUTED_SOURCE = Path(__file__).read_bytes()


def require(value, message):
    if not value:
        raise ValueError(message)


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def object_hash(kind, raw):
    return sha1(kind.encode() + b' ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()


def pairs(items):
    result = {}
    for key, value in items:
        require(key not in result, 'historical keyword JSON repeats a key')
        result[key] = value
    return result


def reader_template(raw):
    result, count = re.subn(rb'(?m)^FIXTURE_PIN = [^\n]+$', b'FIXTURE_PIN = None', raw)
    require(count == 1, 'historical keyword reader has no unique fixture binding')
    return result


def unpack(row):
    require(type(row) is dict and set(row) >= {'bytes', 'sha256', 'zlib_base64'},
            'historical keyword compressed object fields differ')
    require(type(row['zlib_base64']) is str and len(row['zlib_base64']) <= 8 << 20,
            'historical keyword compressed input is unbounded')
    decoder = zlib.decompressobj()
    raw = decoder.decompress(base64.b64decode(row['zlib_base64'], validate=True), (4 << 20) + 1)
    require(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail
            and len(raw) <= 4 << 20 and pin(raw) == {key: row[key] for key in ('bytes', 'sha256')},
            'historical keyword complete compressed bytes differ')
    return raw


def git_members(proof):
    require(type(proof) is dict and set(proof) == {'commit_base64', 'trees'},
            'historical keyword Git proof fields differ')
    raw = base64.b64decode(proof['commit_base64'], validate=True)
    require(len(raw) <= 1 << 20 and object_hash('commit', raw) == BASE_COMMIT,
            'historical keyword actual Git commit differs')
    header = raw.split(b'\n\n', 1)[0].splitlines()
    match = re.fullmatch(rb'tree ([0-9a-f]{40})', header[0])
    require(match and [line for line in header if line.startswith(b'tree ')] == [header[0]],
            'historical keyword commit has no unique tree')
    trees = proof['trees']
    require(type(trees) is dict and 0 < len(trees) <= 32, 'historical Git tree scope differs')
    used, cache = set(), {}
    def tree(identity):
        require(identity in trees, 'historical keyword Git path object is absent')
        used.add(identity)
        if identity in cache:
            return cache[identity]
        raw = unpack(trees[identity])
        require(object_hash('tree', raw) == identity, 'historical keyword Git tree hash differs')
        result, at = {}, 0
        while at < len(raw):
            space, zero = raw.find(b' ', at), raw.find(b'\0', at)
            require(at < space < zero and zero + 21 <= len(raw), 'historical Git tree entry is truncated')
            mode, name = raw[at:space].decode(), raw[space + 1:zero].decode('utf-8')
            require(mode in ('40000', '100644', '100755', '120000', '160000')
                    and name and '/' not in name and name not in ('.', '..') and name not in result,
                    'historical Git tree entry is invalid or repeated')
            result[name] = mode, raw[zero + 1:zero + 21].hex()
            at = zero + 21
        cache[identity] = result
        return result
    result = {}
    for name in PATHS:
        identity = match[1].decode()
        for index, part in enumerate(name.split('/')):
            values = tree(identity)
            require(part in values, 'historical keyword source is not in the actual Git tree')
            mode, identity = values[part]
            require(mode == ('100644' if index == len(name.split('/')) - 1 else '40000'),
                    'historical keyword source Git mode differs')
        result[name] = identity
    require(used == set(trees), 'historical keyword proof includes an unused tree')
    return result


def read(root, name):
    relative = PurePosixPath(name)
    require(str(relative) == name and not relative.is_absolute()
            and not any(part in ('..', '.git') for part in relative.parts),
            'historical keyword custody path is outside its root')
    target = Path(root) / name
    require(target.is_absolute(), 'historical keyword source path must be absolute')
    directory = os.open('/', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    leaf = None
    file_fields = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink',
                   'st_size', 'st_mtime_ns', 'st_ctime_ns')
    directory_fields = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid')
    try:
        parents = [tuple(getattr(os.fstat(directory), key) for key in directory_fields)]
        for part in target.parts[1:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory)
            os.close(directory)
            directory = child
            info = os.fstat(directory)
            parents.append(tuple(getattr(info, key) for key in directory_fields))
        leaf = os.open(target.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        before = os.fstat(leaf)
        require(stat.S_ISREG(before.st_mode) and stat.S_IMODE(before.st_mode) == 0o644
                and before.st_nlink == 1 and before.st_uid == os.getuid()
                and before.st_size <= 8 << 20, 'historical keyword input physical identity differs')
        chunks, count = [], 0
        while True:
            block = os.read(leaf, 65536)
            if not block:
                break
            count += len(block)
            require(count <= before.st_size, 'historical keyword source grew during capture')
            chunks.append(block)
        raw = b''.join(chunks)
        row = tuple(getattr(before, key) for key in file_fields)
        require(len(raw) == before.st_size
                and row == tuple(getattr(os.fstat(leaf), key) for key in file_fields),
                'historical keyword source changed during descriptor capture')
        return raw, (tuple(parents), row)
    finally:
        if leaf is not None:
            os.close(leaf)
        os.close(directory)


def inventory(root):
    result = {}
    for path in Path(root).rglob('*'):
        info = path.lstat()
        require(stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode),
                'historical physical input tree has a redirected or special member')
        result[path.relative_to(root).as_posix()] = 'directory' if stat.S_ISDIR(info.st_mode) else 'file'
    return result


class SourceHistory:
    def __init__(self, root=ROOT):
        self.root = Path(root).absolute()
        require(self.root == self.root.resolve(strict=True), 'historical keyword root is redirected')
        self._captured = {name: read(self.root, name) for name in (SELF, CHILD, CODE_IDENTITY, FIXTURE, *SHARED_TESTS)}
        require(self._captured[SELF][0] == EXECUTED_SOURCE, 'historical keyword executing reader differs')
        code_identity.loaded_functions(sys.modules[__name__], EXECUTED_SOURCE)
        code_identity.loaded_functions(code_identity, self._captured[CODE_IDENTITY][0])
        raw = self._captured[FIXTURE][0]
        require(FIXTURE_PIN is not None and pin(raw) == FIXTURE_PIN, 'complete historical keyword fixture differs')
        value = json.loads(raw, object_pairs_hook=pairs)
        require(type(value) is dict and set(value) == {'schema', 'base_commit', 'reader_template',
                'child_pin', 'code_identity_pin', 'files', 'git', 'original_ordered_ids', 'source_ordered_ids',
                'prior_table', 'qualification'}
                and value['schema'] == 'hepta.hia.keyword-source-history.v1'
                and value['base_commit'] == BASE_COMMIT and canonical(value) == raw
                and value['reader_template'] == pin(reader_template(EXECUTED_SOURCE))
                and value['child_pin'] == pin(self._captured[CHILD][0])
                and value['code_identity_pin'] == pin(self._captured[CODE_IDENTITY][0])
                and value['qualification'] == QUALIFICATION
                and set(value['files']) == set(PATHS), 'historical keyword fixture source scope differs')
        members = git_members(value['git'])
        self.inputs = {}
        for name in PATHS:
            row = value['files'][name]
            require(set(row) == {'bytes', 'sha256', 'zlib_base64', 'git_blob', 'mode'}
                    and row['mode'] == '100644', 'historical keyword source object fields differ')
            retained = unpack(row)
            require(object_hash('blob', retained) == row['git_blob'] == members[name],
                    'complete historical keyword input differs from its Git blob')
            self.inputs[name] = retained
        require(all(self._captured[name][0] == self.inputs[name] for name in SHARED_TESTS),
                'original keyword test bodies differ in the current checkout')
        require(len(value['original_ordered_ids']) == len(set(value['original_ordered_ids'])) == 17
                and len(value['source_ordered_ids']) == 13
                and set(value['source_ordered_ids']) < set(value['original_ordered_ids'])
                and value['prior_table'] == {'tokens': 98, 'bytes': 5296, 'version': 1,
                    'start': 1016592, 'end': 1021888,
                    'sha256': '834e88f4a28568bf2ef6e2b6483f69221aa68af43236d846c6154e82a1cf3672'},
                'original keyword test plan or prior table domain differs')
        self.fixture = value
        self._snapshot = canonical(value), dict(self.inputs), dict(self._captured), self.root
        self.verify()

    def verify(self):
        code_identity.loaded_functions(sys.modules[__name__], EXECUTED_SOURCE)
        code_identity.loaded_functions(code_identity, self._captured[CODE_IDENTITY][0])
        require((canonical(self.fixture), self.inputs, self._captured, self.root) == self._snapshot,
                'historical keyword decoded data or physical custody state changed')
        for name, captured in self._captured.items():
            require(read(self.root, name) == captured, 'historical keyword physical input changed')

    def run(self, output, *, compiler=None):
        self.verify()
        output = Path(output).absolute()
        output.mkdir(mode=0o700, parents=True)
        retained = output / 'retained-main'
        retained.mkdir(mode=0o700)
        for name, raw in self.inputs.items():
            path = retained / name
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(0o644)
        retained_capture = {name: read(retained, name) for name in self.inputs}
        retained_members = inventory(retained)
        ids = self.fixture['source_ordered_ids' if compiler is None else 'original_ordered_ids']
        report_path = output / 'original-tests.json'
        request = {'schema': 'hepta.hia.keyword-source-history-request.v1', 'root': str(retained),
                   'inputs': {name: pin(raw) for name, raw in self.inputs.items()},
                   'ordered_ids': ids, 'output': str(report_path)}
        if compiler is not None:
            compiler = Path(compiler).resolve(strict=True)
            request['compiler'] = {'path': str(compiler), **pin(compiler.read_bytes())}
            request['delivery_output'] = str(output / 'original-delivery')
        request_path = output / 'request.json'
        request_raw = canonical(request)
        request_path.write_bytes(request_raw)
        process, owner = capture([sys.executable, '-I', '-S', '-B', str(self.root / CHILD), str(request_path)],
            cwd=output, env={'PATH': '/usr/bin:/bin', 'LANG': 'C', 'LC_ALL': 'C'},
            output=output, label='historical-keyword-tests', timeout=120)
        require(owner['preparation_completed'] and process.returncode == 0,
                'original keyword tests did not complete within the owned deadline')
        result = json.loads(report_path.read_bytes(), object_pairs_hook=pairs)
        require(result.get('passed') is True and result.get('run') == len(ids)
                and all(result.get(key) == ids for key in ('loaded', 'started', 'stopped'))
                and all(result.get(key) == 0 for key in ('failures', 'errors', 'skipped',
                                                        'expected_failures', 'unexpected_successes')),
                'complete original keyword test execution differs')
        require(request_path.read_bytes() == request_raw
                and inventory(retained) == retained_members
                and all(read(retained, name) == row for name, row in retained_capture.items()),
                'original keyword input tree or request changed during tests')
        self.verify()
        report = {'schema': 'hepta.hia.keyword-source-history-report.v1', 'passed': True,
                  'base_commit': BASE_COMMIT, 'complete_historical_inputs': len(self.inputs),
                  'original_tests_executed': len(ids), 'original_native_delivery_tests_executed': compiler is not None,
                  'process_owner': owner, 'original_tests': result, 'qualification': QUALIFICATION}
        (output / 'report.json').write_bytes(canonical(report))
        return report


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--compiler', type=Path)
    args = parser.parse_args()
    report = SourceHistory().run(args.output, compiler=args.compiler)
    print(json.dumps({'passed': report['passed'], 'original_tests_executed': report['original_tests_executed'],
                      'whole_native_delivery_qualified': False}, sort_keys=True))


if __name__ == '__main__':
    main()
