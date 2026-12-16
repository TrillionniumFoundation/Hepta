"""Observe ordinary construction/export on the exact final emit64 raw32 source.

The prior same-HEAD fresh61 and normal11 originals must be completely read.
Native commands, process ownership and stage budgets remain unchanged.
This draft rejects unbound observations and grants no cold/installed status.
"""
from pathlib import Path, PurePosixPath
import argparse
import gzip
import hashlib
import importlib.metadata
import io
import json
import os
import platform
import stat
import subprocess
import sys
import time
import traceback
import zipfile

PREPARED_FROM_TREE = '7cd49d61b219eb1deb62cf366d4f8b1026594dfb'
PREPARED_FROM_BYTES = 728308734
ORIGINAL_NORMAL_RUN = 49930161119
ORIGINAL_NORMAL_JOB = 153891315299
ORIGINAL_NORMAL_RUNNER = '166fe2f81907482bfd0a729f4dcdc47cc366503b'
ORIGINAL_NORMAL_RUNNER_TREE = '19b3d44483e23efbf4977944df89d55091bfb891'
ORIGINAL_NORMAL_OBSERVER_PIN = {'bytes': 76670,
 'git_blob': '90639840b99b2955a9bef7021d5f19de2934f6b5',
 'sha256': 'd8314d4af710170ea42e5bc6ac8ad8914b9709d1e54860743dc03dc100dbdcca'}
NORMAL_ARCHIVE_MEMBER_COUNT = 333
NORMAL_ARCHIVE_PART_COUNT = 0
NORMAL_ARCHIVE_EXPANDED_BYTES = 48200161
NORMAL_OUTER_PIN = {'bytes': 413047,
 'git_blob': 'e1e894a133f4e6413903b9a46e6e8ce46e0c3f24',
 'sha256': '539e6b8eb273dedbbb99c20e663be5f81feaa6227841274f44749f8f49958dbf'}
NORMAL_CHANGED_COUNT = 0
NORMAL_CHANGED_PATHS = ()
EXPECTED_SEED_SOURCES = {'examples/hia_bootstrap/cold_build_entry.hepta': {'bytes': 427812,
                                                   'sha256': '8384e2d9a88958b33b4e30be36de58d81562a4843023d26a62ae65a790f3c71d'},
 'examples/hia_bootstrap/cold_build_entry_packer.hepta': {'bytes': 26815,
                                                          'sha256': '13fbecda8df44d6baa0524e7cf200ad9d3da9c481f48cbc86c6e26834d428326'},
 'examples/hia_bootstrap/cold_qualification_driver.hepta': {'bytes': 386764,
                                                            'sha256': 'c1b38b792e50de452ad26e34e01f6fcaeceeac9741b7bdac9563b3843bd9d058'},
 'examples/hia_bootstrap/cold_qualification_driver_packer.hepta': {'bytes': 21675,
                                                                   'sha256': 'ef03ea3c8ba5d4f2beb9140f5363b8d2f2afe94f0d943ba4eab527c4a33e741a'},
 'examples/hia_bootstrap/cold_replay_owner.hepta': {'bytes': 142391,
                                                    'sha256': '20f77455c9890c377da01ab215b11b8bfaf9e11c5f5cbacb42184f70d62ea3c4'},
 'examples/hia_bootstrap/cold_replay_owner_packer.hepta': {'bytes': 18767,
                                                           'sha256': '38042b0e5789148bd36155d59e986d6a09c5a0821b80755639b968fcb84ab4fc'},
 'examples/hia_bootstrap/cold_sha256_alias_packer.hepta': {'bytes': 9032,
                                                           'sha256': '71e4d062e30c03d436ed1b7651652331b3dc5030929d02c69caeb485623274f7'},
 'examples/hia_bootstrap/cold_sha256_nonalias_rolling.hepta': {'bytes': 57761,
                                                               'sha256': '4f357a9d36c14aad381b9b35440fae48f7f656251954d576ad4487660f0fa6a0'},
 'examples/hia_bootstrap/cold_sha256_stream.hepta': {'bytes': 73499,
                                                     'sha256': 'd2edf6e888abc06ae9dae60ee36f84772d5f9b49b52a40d0dc510265acbf955f'},
 'examples/hia_bootstrap/cold_source_bootstrap_entry.hepta': {'bytes': 433463,
                                                              'sha256': '93f60d8015e92b3b7ace51c0d3a7354b236daa77af4c54ccc8d75a0d71e00fb7'},
 'examples/hia_bootstrap/cold_source_bootstrap_entry_packer.hepta': {'bytes': 26826,
                                                                     'sha256': '9f81a2b07e0aa89c9725e70eb967c7171ab26ea6e9e4d64a7882b321ec77b2a1'},
 'examples/hia_bootstrap/seed_backend_filter_packer.hepta': {'bytes': 14278,
                                                             'sha256': 'f41a8c261e8e0fee158b7c932745249f64a9190cba8f00eb2266ace0259c2633'},
 'examples/hia_bootstrap/seed_cold_bulk_word_backend.hepta': {'bytes': 177218,
                                                              'sha256': '33732eea6047b6a6289dc9d9f8cd4844036fc18206c9ae85967b50eab6e6b4f5'},
 'examples/hia_bootstrap/seed_cold_endian_shift_backend.hepta': {'bytes': 178161,
                                                                 'sha256': '3779169e35d69f5a4bb081fd95b0fa9a7b539ed4e2fd850f644940cbdd46b166'},
 'examples/hia_bootstrap/seed_word_backend.hepta': {'bytes': 122554,
                                                    'sha256': 'dd4f080c48475fa10ac069b94991bf43b265a658a335039240db692c51d85329'},
 'examples/hia_bootstrap/source_contract_generate.hepta': {'bytes': 107617,
                                                           'sha256': '3e5d2eac075e0ab85ac22fa8cd1bde0c34ca9635d0cc520affe8db81504561ff'}}
EXPECTED_SEED_CALLS = ('source_contract_generate-core', 'source_contract_generate-project', 'seed_cold_bulk_word_backend-core', 'seed_cold_bulk_word_backend-project', 'seed_cold_bulk_word_backend-flat-v1', 'seed_backend_filter_packer-core', 'seed_backend_filter_packer-project', 'seed_backend_filter_packer-flat-v1', 'seed_backend_filter_packer-v1-filter', 'seed-cold-bulk-word-transport', 'source_contract_generate-flat-cold-bulk-word', 'source_contract_generate-cold-bulk-word-filter', 'cold_sha256_stream-core', 'cold_sha256_stream-project', 'seed_word_backend-core', 'seed_word_backend-project', 'seed_word_backend-flat-v1', 'seed-word-transport', 'cold_sha256_stream-flat-word', 'cold_sha256_nonalias_rolling-core', 'cold_sha256_nonalias_rolling-project', 'seed_cold_endian_shift_backend-core', 'seed_cold_endian_shift_backend-project', 'seed_cold_endian_shift_backend-flat-v1', 'seed-cold-endian-shift-transport', 'cold_sha256_nonalias_rolling-flat-cold-endian-shift', 'cold_sha256_alias_packer-core', 'cold_sha256_alias_packer-project', 'cold_sha256_alias_packer-flat-word', 'cold_sha256_alias_packer-word-filter', 'cold-sha-dispatch', 'cold_qualification_driver-core', 'cold_qualification_driver-project', 'cold_qualification_driver-flat-cold-bulk-word', 'cold_qualification_driver_packer-core', 'cold_qualification_driver_packer-project', 'cold_qualification_driver_packer-flat-v1', 'cold_qualification_driver_packer-v1-filter', 'current-qualification-driver', 'cold_replay_owner-core', 'cold_replay_owner-project', 'cold_replay_owner-flat-v1', 'cold_replay_owner_packer-core', 'cold_replay_owner_packer-project', 'cold_replay_owner_packer-flat-v1', 'cold_replay_owner_packer-v1-filter', 'current-process-owner', 'cold_build_entry-core', 'cold_build_entry-project', 'cold_build_entry-flat-cold-bulk-word', 'cold_build_entry_packer-core', 'cold_build_entry_packer-project', 'cold_build_entry_packer-flat-v1', 'cold_build_entry_packer-v1-filter', 'cold_source_bootstrap_entry-core', 'cold_source_bootstrap_entry-project', 'cold_source_bootstrap_entry-flat-cold-bulk-word', 'cold_source_bootstrap_entry_packer-core', 'cold_source_bootstrap_entry_packer-project', 'cold_source_bootstrap_entry_packer-flat-v1', 'cold_source_bootstrap_entry_packer-v1-filter')
EXPECTED_PRODUCTS = ('hia-source-contract', 'tmp-build-entry-packer', 'tmp-build-entry-policy', 'tmp-cold-sha256-flat', 'tmp-source-bootstrap-entry-packer', 'tmp-source-bootstrap-entry-policy')
ORIGINAL_ROOT_ROWS = [{'bytes': 2253647, 'name': 'hia-seed-assembly', 'sha256': '671a968198e651e79e87a17a1ca3cf2fddcfaaf37572666479b9057ff670968c'}, {'bytes': 418284, 'name': 'hia-seed-projector', 'sha256': 'bded06c364aa15811da6f3d005b31e06342df6261705db636692d73f41e37369'}, {'bytes': 150975, 'name': 'hia-seed-backend', 'sha256': 'd7d02d3dcd889c18e95645857df2b36871319ed11734df2ab4d9a8f42a1b66fb'}, {'bytes': 14373, 'name': 'hia-seed-filter-pack', 'sha256': 'bd9f7c5d09a044737c549f860a581bb44e9d5e007fd9dd1ce15524cafff918f0'}, {'bytes': 515477, 'name': 'hia-cold-qualification-driver', 'sha256': 'a741e4a0bc27f7f5bd4820080913f80a999957e4fa51b49df1655c26977693de'}, {'bytes': 155730, 'name': 'hia-independent-subprocess', 'sha256': '85d1e1a6b05351a4bc35ec210b69fa86d32ea7f63dfb629c477d93af606ee99b'}, {'bytes': 169691, 'name': 'hia-cold-process-owner', 'sha256': 'c1afe45376530e8a59b40164b85ee54a129d158fccf33fc45d0f7f91818d49c6'}]

HEAD = '0e39dbabec4b511d4a8a13148b266f203929b949'
TREE = '7cd49d61b219eb1deb62cf366d4f8b1026594dfb'
PREPARED_FROM = '0e39dbabec4b511d4a8a13148b266f203929b949'
COUNT = 11495
SOURCE_BYTES = 728308734
AUTHORITY_SHA256 = '4d7df54ab5947f0a41b29fc1d3198080ee245e3020aad0b48688f5e36be847d3'
PREPARATION_PIN = {'bytes': 40349,
 'git_blob': '74f3a39d60b14c50812c1e0e6fc491c8fce8aa20',
 'sha256': '4d5874f19823e5e03fd48f1d733c3207a12ec76a98884302d95274ad0f7ddeb5'}
PRESEED_PIN = {'bytes': 66439,
 'git_blob': '2bd641584e938fb9e04885a343664197a975a1af',
 'sha256': '9498ec8eab4c412c330ab9cfca003839d520d3c4c0d8f12b24b99797d4f977ab'}
ORIGINAL_EXECUTION_PIN = {'bytes': 2353, 'sha256': '32c1c8bc02a00e21dc60ad89aee1107d7c97fe052cb1a3bbcd97ac9d421f3610'}
CURRENT_EXECUTION_PIN = {'bytes': 2353, 'sha256': 'a342dbb84b6df760ba6af60d1083071702d89abfa4913d66825fad4dbefbe032'}
RUNNER_BRANCH = 'audit/hia-current-emit64-construct-export-38b4-v1'
RUNNER_FILES = ('.github/workflows/hia-current-emit64-construct-export.yml', 'INPUT_ARTIFACT.json', 'observe_native_construct_export.py', 'prepare_prior_artifact.py')
DRIVERS = {
    'tools/hia_native_cold_construct.py': '2410a14a72c62671b70ace62845b23f541eb616b',
    'tools/hia_native_cold_export.py': '416f9d96ce0ee587a76d6f78605c4a115bb04919',
    'tools/hia_native_cold_chain.py': '2a173b1f21d6c168be659f4da62b59d543ada94e',
}
EXPECTED_CALL_LABELS = (
    'release-source-dependencies', 'release-stage-recipes', 'worker-native-authority',
    'source-qualification-phases', 'native-contract-producer', 'worker-native-authority-check',
    'source_release_cold_admit-check', 'cold_report_admit-check', 'release-stage-recipes-check',
    'source-qualification-phases-check', 'release-contract-check',
)

PUBLIC_INPUTS = {'normal/ARTIFACT_MANIFEST.json': {'bytes': 111699,
                                   'git_blob': 'c28c4b35ecb3f352b82a939154e8eafce4d1c675',
                                   'sha256': '9f8c08e64edc0ef0fcac479cbd8944ed3a75a56894530f98f57712d5905b798e'},
 'normal/actions-original.zip': {'bytes': 9776254,
                                 'git_blob': '777ba33911656b13614ed2cee55212813e6b7ffd',
                                 'sha256': 'f0c858da9de2d96056eec84ec6981da4f5f094e9ab49e720285692b00f77afbc'}}
ROOTS = [{'bytes': 2253647,
  'git_blob': 'd158dc426261df61635677f0a862cd93c7cf0fc6',
  'name': 'hia-seed-assembly',
  'original_path': '/home/runner/work/_temp/hia-current-emit64-final-same-head-49930161119-1/evidence/fresh-preseed/current-bootstrap/hia-seed-assembly',
  'sha256': '671a968198e651e79e87a17a1ca3cf2fddcfaaf37572666479b9057ff670968c'},
 {'bytes': 418284,
  'git_blob': 'bb7477ab9733433b89bcb825346544abdb82e0a0',
  'name': 'hia-seed-projector',
  'original_path': '/home/runner/work/_temp/hia-current-emit64-final-same-head-49930161119-1/evidence/fresh-preseed/current-bootstrap/hia-seed-projector',
  'sha256': 'bded06c364aa15811da6f3d005b31e06342df6261705db636692d73f41e37369'},
 {'bytes': 150975,
  'git_blob': 'c48a3608c635c4e4054f6495df3e954cc4024844',
  'name': 'hia-seed-backend',
  'original_path': '/home/runner/work/_temp/hia-current-emit64-final-same-head-49930161119-1/evidence/fresh-preseed/current-bootstrap/hia-seed-backend',
  'sha256': 'd7d02d3dcd889c18e95645857df2b36871319ed11734df2ab4d9a8f42a1b66fb'},
 {'bytes': 14373,
  'git_blob': 'f6a53305dc9ff5e92cd183f23d06155104973ee8',
  'name': 'hia-seed-filter-pack',
  'original_path': '/home/runner/work/_temp/hia-current-emit64-final-same-head-49930161119-1/evidence/fresh-preseed/current-bootstrap/hia-seed-filter-pack',
  'sha256': 'bd9f7c5d09a044737c549f860a581bb44e9d5e007fd9dd1ce15524cafff918f0'},
 {'bytes': 342634,
  'git_blob': '064c275fc32383261550b181a1154d75e80613bb',
  'name': 'hia-cold-qualification-driver',
  'original_path': '/home/runner/work/_temp/hia-current-emit64-final-same-head-49930161119-1/evidence/fresh-preseed/current-bootstrap/hia-cold-qualification-driver',
  'sha256': '5ec2df9feb46a02c4ebe3b789a2665659b0fe178ee51733807dca0a403425622'},
 {'bytes': 155730,
  'git_blob': 'c6628c3cb45c245c02cfe3d529142cfed7f2c71b',
  'name': 'hia-independent-subprocess',
  'original_path': '/home/runner/work/_temp/hia-current-emit64-final-same-head-49930161119-1/evidence/fresh-preseed/current-bootstrap/hia-independent-subprocess',
  'sha256': '85d1e1a6b05351a4bc35ec210b69fa86d32ea7f63dfb629c477d93af606ee99b'},
 {'bytes': 171178,
  'git_blob': '07d5c2961e0a632056555a67c871adb161a9bb9f',
  'name': 'hia-cold-process-owner',
  'original_path': '/home/runner/work/_temp/hia-current-emit64-final-same-head-49930161119-1/evidence/fresh-preseed/current-bootstrap/hia-cold-process-owner',
  'sha256': '73760d10a5084b3cf4b87385ef3f9432c9f15fa96caab699134b484ca710bcb3'}]

# This draft cannot create evidence or invoke the product before exact actual input binding.
assert all(value is not None for value in (
    PREPARED_FROM_TREE, PREPARED_FROM_BYTES, ORIGINAL_NORMAL_RUN, ORIGINAL_NORMAL_JOB,
    ORIGINAL_NORMAL_RUNNER, ORIGINAL_NORMAL_RUNNER_TREE, ORIGINAL_NORMAL_OBSERVER_PIN, NORMAL_ARCHIVE_MEMBER_COUNT, NORMAL_ARCHIVE_PART_COUNT,
    NORMAL_ARCHIVE_EXPANDED_BYTES, NORMAL_OUTER_PIN, NORMAL_CHANGED_COUNT, NORMAL_CHANGED_PATHS,
    HEAD, TREE, PREPARED_FROM, COUNT,
    SOURCE_BYTES, PREPARATION_PIN, PRESEED_PIN, PUBLIC_INPUTS,
    ROOTS,
)), 'final same-head construction inputs are UNBOUND'

assert HEAD == PREPARED_FROM and TREE == PREPARED_FROM_TREE and SOURCE_BYTES == PREPARED_FROM_BYTES
assert NORMAL_CHANGED_COUNT == 0 and NORMAL_CHANGED_PATHS == ()

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--source', type=Path, required=True)
parser.add_argument('--audit-root', type=Path, required=True)
parser.add_argument('--evidence', type=Path, required=True)
parser.add_argument('--prior-transport', type=Path, required=True)
args = parser.parse_args()
SOURCE, AUDIT, EVIDENCE = (p.absolute() for p in (args.source, args.audit_root, args.evidence))
PRIOR_TRANSPORT = args.prior_transport.absolute()
assert PRIOR_TRANSPORT.is_dir() and not any(p.is_symlink() for p in (PRIOR_TRANSPORT, *PRIOR_TRANSPORT.parents))
assert all(not PRIOR_TRANSPORT.is_relative_to(root) and not root.is_relative_to(PRIOR_TRANSPORT) for root in (SOURCE, AUDIT, EVIDENCE))
assert SOURCE.is_dir() and AUDIT.is_dir() and not EVIDENCE.exists()
assert not any(p.is_symlink() for root in (SOURCE, AUDIT, EVIDENCE.parent) for p in (root, *root.parents))
assert not SOURCE.is_relative_to(AUDIT) and not AUDIT.is_relative_to(SOURCE)
assert not EVIDENCE.is_relative_to(SOURCE) and not EVIDENCE.is_relative_to(AUDIT)
OUT, BUILD, EXPORT = EVIDENCE / 'observation', EVIDENCE / 'build', EVIDENCE / 'export'
INPUTS, SUPPLIER = EVIDENCE / 'inputs', EVIDENCE / 'inputs' / 'public'
PREPARATION, PRESEED = INPUTS / 'preparation', INPUTS / 'preseed-locator'
BOOTSTRAP = INPUTS / 'bootstrap'
os.umask(0o022)
EVIDENCE.mkdir(mode=0o700)
OUT.mkdir(mode=0o700)
(OUT / 'tmp').mkdir(mode=0o700)
INPUTS.mkdir(mode=0o700)
SUPPLIER.mkdir(mode=0o700)
PREPARATION.mkdir(mode=0o700)
PRESEED.mkdir(mode=0o700)
BOOTSTRAP.mkdir(mode=0o700)
(OUT / 'DRIVER.py').write_bytes(Path(__file__).read_bytes())
os.chdir(SOURCE)
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
os.environ['TMPDIR'] = str(OUT / 'tmp')
env = dict(os.environ)
env.update(GIT_OPTIONAL_LOCKS='0', GIT_NO_LAZY_FETCH='1', GIT_TERMINAL_PROMPT='0',
           GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL='/dev/null')
for name in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_OBJECT_DIRECTORY',
             'GIT_ALTERNATE_OBJECT_DIRECTORIES', 'PYTHONPATH', 'PYTHONHOME'):
    env.pop(name, None)

def pin(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def git_blob(raw):
    return hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def stamp(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns,
            info.st_ctime_ns, info.st_mode, info.st_uid, info.st_nlink)


def ordinary(path, keep=True):
    path = Path(path)
    assert path.is_absolute() and not any(p.is_symlink() for p in (path, *path.parents)), path
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    try:
        before = os.fstat(fd)
        assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_uid == os.geteuid(), path
        sha = hashlib.sha256()
        blob = hashlib.sha1(b'blob ' + str(before.st_size).encode() + b'\0')
        count, parts = 0, []
        while True:
            raw = os.read(fd, 1048576)
            if not raw:
                break
            count += len(raw)
            assert count <= before.st_size, path
            sha.update(raw)
            blob.update(raw)
            if keep:
                parts.append(raw)
        after = os.fstat(fd)
        assert count == before.st_size and stamp(before) == stamp(after) == stamp(path.lstat()), path
        return b''.join(parts), dict(bytes=count, sha256=sha.hexdigest(),
            git_blob=blob.hexdigest(), mode=stat.S_IMODE(after.st_mode), physical_stamp=stamp(after))
    finally:
        os.close(fd)


def git(*arguments):
    result = subprocess.run(['/usr/bin/git', '--no-replace-objects', '-C', str(SOURCE), *arguments],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, timeout=30)
    assert result.returncode == 0, (arguments, result.stderr.decode(errors='replace'))
    return result.stdout


def state():
    return dict(head=git('rev-parse', 'HEAD').decode().strip(),
        tree=git('rev-parse', 'HEAD^{tree}').decode().strip(),
        index=pin(git('ls-files', '--stage', '-z')),
        status=git('status', '--porcelain=v1', '--untracked-files=all').decode())


source_physical_before = {}


def capture(label):
    rows, errors, physical = [], [], {}
    for entry in git('ls-tree', '-r', '-z', '--full-tree', HEAD).split(b'\0'):
        if not entry:
            continue
        meta, raw_name = entry.split(b'\t', 1)
        mode, kind, expected = meta.decode().split()
        name = raw_name.decode('utf-8')
        assert kind == 'blob' and mode in ('100644', '100755')
        relative = Path(name)
        assert not relative.is_absolute() and '..' not in relative.parts
        row = dict(path=name, mode=mode, expected_git_blob=expected)
        try:
            _, actual = ordinary(SOURCE / relative, False)
            row.update({key: actual[key] for key in ('bytes', 'sha256', 'git_blob')})
            row['actual_mode'] = actual['mode']
            physical[name] = actual['physical_stamp']
            row['matches_git'] = (actual['git_blob'] == expected and
                actual['mode'] == (0o755 if mode == '100755' else 0o644))
        except BaseException:
            row['error'] = traceback.format_exc()
            errors.append(dict(path=name, error=row['error']))
        rows.append(row)
    rows.sort(key=lambda row: row['path'])
    assert len(rows) == COUNT
    unknown = [p.decode() for p in git('ls-files', '--others', '-z').split(b'\0') if p]
    raw = encoded(rows)
    (OUT / (label + '.json.gz')).write_bytes(gzip.compress(raw, mtime=0))
    physical_raw = encoded(physical)
    physical_packed = gzip.compress(physical_raw, mtime=0)
    physical_name = label + '_PHYSICAL.json.gz'
    with (OUT / physical_name).open('xb') as stream:
        stream.write(physical_packed)
    if label == 'SOURCE_BEFORE':
        assert not source_physical_before
        source_physical_before.update(physical)
    else:
        if physical != source_physical_before:
            errors.append(dict(phase='whole-source-physical',
                changed=sorted(name for name in set(physical) | set(source_physical_before)
                    if physical.get(name) != source_physical_before.get(name))))
    summary = dict(path=label + '.json.gz', files=len(rows), errors=errors, unknown=unknown,
        source_bytes=sum(row.get('bytes', 0) for row in rows), **pin(raw),
        physical_source=dict(path=physical_name, files=len(physical), **pin(physical_raw),
            compressed=pin(physical_packed),
            fields=['dev', 'ino', 'bytes', 'mtime_ns', 'ctime_ns', 'mode', 'uid', 'nlink']))
    return rows, summary


captured = {}


def retain(path, expected=None):
    raw, actual = ordinary(path)
    if expected is not None:
        assert pin(raw) == {key: expected[key] for key in ('bytes', 'sha256')}, path
    if str(path) in captured:
        assert actual == captured[str(path)], path
    captured[str(path)] = actual
    return raw



report = dict(schema='hepta.audit.prepared-native-construct-export-actions.v1', status='RUNNING',
    source=str(SOURCE), source_head=HEAD, source_tree=TREE, calls=[],
    preparation_reexecuted=False, preseed_reexecuted=False, prior_qualification_transferred=False,
    whole_cold_qualified=False, whole_native_delivery_qualified=False,
    scope='Actual unchanged public construction and native source export; full cold and post remain separate.',
    limits=dict(original_construction_packers_seconds=30, original_construction_native_seconds=180,
        original_native_cleanup_seconds=3, original_construction_observer_seconds=360,
        original_export_each_mode_seconds=60, outer_construct_call_seconds=480, outer_export_call_seconds=180))
started = time.monotonic()
before = None
state_before = None
runner_before = None

def save():
    (OUT / 'RESULT.json').write_bytes(encoded(report))


def check_bytes(raw, expected):
    assert pin(raw) == {k: expected[k] for k in ('bytes', 'sha256')}
    if 'git_blob' in expected:
        assert git_blob(raw) == expected['git_blob']

def write_input(path, raw, expected, mode=0o400):
    check_bytes(raw, expected)
    assert path.is_relative_to(INPUTS) and not path.exists()
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)
    os.chmod(path, mode)
    retain(path, expected)

def audit_git(*arguments):
    result = subprocess.run(['/usr/bin/git', '--no-replace-objects', '-C', str(AUDIT), *arguments],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, timeout=30)
    assert result.returncode == 0, (arguments, result.stderr.decode(errors='replace'))
    return result.stdout

def runner_snapshot():
    head = audit_git('rev-parse', 'HEAD').decode().strip()
    assert head == os.environ['GITHUB_SHA']
    commit = audit_git('cat-file', 'commit', head)
    assert hashlib.sha1(b'commit ' + str(len(commit)).encode() + b'\0' + commit).hexdigest() == head
    rows = []
    for item in audit_git('ls-tree', '-r', '-z', '--full-tree', 'HEAD').split(b'\0'):
        if not item:
            continue
        meta, name = item.split(b'\t', 1)
        mode, kind, blob = meta.decode().split()
        name = name.decode()
        assert kind == 'blob' and mode == '100644' and name in RUNNER_FILES
        raw, actual = ordinary(AUDIT / name)
        assert actual['mode'] == 0o644 and actual['git_blob'] == blob
        rows.append(dict(path=name, **actual))
    assert sorted(row['path'] for row in rows) == list(RUNNER_FILES)
    assert audit_git('status', '--porcelain=v1', '--untracked-files=all') == b''
    return dict(head=head, tree=audit_git('rev-parse', 'HEAD^{tree}').decode().strip(),
        index=pin(audit_git('ls-files', '--stage', '-z')), commit=pin(commit), files=rows)

def setup_runner():
    assert sys.platform == 'linux' and sys.version_info[:2] == (3, 12)
    assert platform.machine() == 'x86_64'
    assert os.environ.get('GITHUB_ACTIONS') == 'true'
    assert os.environ.get('GITHUB_EVENT_NAME') == 'push'
    assert os.environ.get('GITHUB_REF') == 'refs/heads/' + RUNNER_BRANCH
    assert os.environ.get('GITHUB_RUN_ATTEMPT') == '1'
    assert Path(__file__).absolute() == AUDIT / 'observe_native_construct_export.py'
    available = sorted(os.sched_getaffinity(0))
    assert available
    os.sched_setaffinity(0, {available[0]})
    assert os.sched_getaffinity(0) == {available[0]}
    original_nice = os.getpriority(os.PRIO_PROCESS, 0)
    if original_nice < 10:
        os.nice(10 - original_nice)
    report['affinity'] = sorted(os.sched_getaffinity(0))
    report['environment'] = dict(provider='GitHub Actions', python=sys.version,
        executable=sys.executable, platform=platform.platform(),
        run_id=os.environ.get('GITHUB_RUN_ID'), run_attempt=os.environ.get('GITHUB_RUN_ATTEMPT'),
        runner_os=os.environ.get('RUNNER_OS'), runner_arch=os.environ.get('RUNNER_ARCH'),
        image_os=os.environ.get('ImageOS'), image_version=os.environ.get('ImageVersion'),
        cpu_affinity_before=available, cpu_affinity_actual=report['affinity'],
        nice_before=original_nice, nice_actual=os.getpriority(os.PRIO_PROCESS, 0),
        cpu_quota_changed=False, new_memory_limit=None)
    for name, version in (('jsonschema', '4.26.0'), ('setuptools', '78.1.1'), ('z3-solver', '4.15.4.0')):
        assert importlib.metadata.version(name) == version
    report['environment']['dependencies'] = sorted(
        ({'name': x.metadata['Name'], 'version': x.version} for x in importlib.metadata.distributions()),
        key=lambda x: (x['name'].lower(), x['version']))
    assert Path('/usr/bin/strace').is_file() and os.access('/usr/bin/strace', os.X_OK)
    report['strace'] = pin(Path('/usr/bin/strace').read_bytes())

def download_inputs():
    """Read a fixed official-artifact transport; preserve full original admission."""
    assert 'HIA_ARTIFACT_READ_TOKEN' not in os.environ
    assert NORMAL_ARCHIVE_PART_COUNT == 0
    assert set(PUBLIC_INPUTS) == {'normal/ARTIFACT_MANIFEST.json', 'normal/actions-original.zip'}
    receipt_raw = retain(PRIOR_TRANSPORT / 'TRANSPORT_RESULT.json')
    receipt = json.loads(receipt_raw)
    assert encoded(receipt) == receipt_raw
    assert receipt['schema'] == 'hepta.fixed-prior-artifact.transport-result.v1'
    assert receipt['status'] == 'PASS' and receipt['classification'] == 'ORIGINAL_DATA_TRANSPORT_ONLY'
    assert receipt['repository'] == 'TrillionniumFoundation/Hepta'
    assert receipt['transport_runner']['head'] == os.environ['GITHUB_SHA']
    assert receipt['transport_runner']['run_id'] == int(os.environ['GITHUB_RUN_ID'])
    assert receipt['transport_runner']['attempt'] == 1
    assert receipt['input_run_id'] == ORIGINAL_NORMAL_RUN and receipt['input_attempt'] == 1
    assert receipt['input_job_id_locator'] == ORIGINAL_NORMAL_JOB
    assert receipt['input_runner_head'] == ORIGINAL_NORMAL_RUNNER
    assert receipt['input_source_head'] == PREPARED_FROM and receipt['input_source_tree'] == PREPARED_FROM_TREE
    assert receipt['transport_sources_unchanged'] is True
    assert receipt['authorization_forwarded_to_provider'] is False
    assert receipt['signed_download_location_retained'] is False
    assert receipt['job_metadata_independently_fetched'] is False
    assert receipt['limits'] == {'data_step_seconds': 120, 'request_seconds': 60,
        'native_owner_limits_changed': False}
    assert receipt['scope'] == {'data_transport_only': True, 'original_zip_bytes_unchanged': True,
        'fixed_manifest_bytes_unchanged': True, 'project_or_target_or_native_or_tests_executed': False,
        'git_objects_or_refs_written': False, 'prior_native_admission_replaced': False,
        'normal_preparation_admitted': False, 'construction_qualified': False,
        'whole_cold_qualified': False, 'installed_rebuild_qualified': False,
        'whole_native_delivery_qualified': False}
    assert receipt['archive_readback'] == {'members': NORMAL_ARCHIVE_MEMBER_COUNT,
        'expanded_bytes': NORMAL_ARCHIVE_EXPANDED_BYTES,
        'all_member_bytes_read': True, 'members_extracted': False}
    assert set(receipt['transport_sources']) == set(RUNNER_FILES)
    for name, expected in receipt['transport_sources'].items():
        actual = retain(AUDIT / name)
        check_bytes(actual, expected)
    names = ('normal/actions-original.zip', 'normal/ARTIFACT_MANIFEST.json',
             'ORIGINAL_RUN.json', 'ORIGINAL_ARTIFACT.json')
    assert set(receipt['delivered_files']) == set(names)
    bodies = {}
    physical_fields = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid',
        'st_nlink', 'st_size', 'st_mtime_ns', 'st_ctime_ns')
    for name in names:
        path = PRIOR_TRANSPORT / name
        expected = receipt['delivered_files'][name]
        assert expected['path'] == name
        first = path.lstat()
        actual = retain(path, expected)
        last = path.lstat()
        assert [getattr(first, key) for key in physical_fields] == expected['physical_stamp']
        assert [getattr(last, key) for key in physical_fields] == expected['physical_stamp']
        assert stat.S_IMODE(first.st_mode) == 0o400
        check_bytes(actual, expected)
        bodies[name] = actual
    manifest_raw = bodies['normal/ARTIFACT_MANIFEST.json']
    check_bytes(manifest_raw, PUBLIC_INPUTS['normal/ARTIFACT_MANIFEST.json'])
    check_bytes(manifest_raw, receipt['fixed_manifest'])
    assert manifest_raw == retain(AUDIT / 'INPUT_ARTIFACT.json')
    manifest = json.loads(manifest_raw)
    assert encoded(manifest) == manifest_raw
    assert manifest['schema'] == 'hepta.actions.original-artifact-inventory.v1'
    assert manifest['run_id'] == ORIGINAL_NORMAL_RUN and manifest['job_id'] == ORIGINAL_NORMAL_JOB
    assert manifest['run_attempt'] == 1 and manifest['runner_head'] == ORIGINAL_NORMAL_RUNNER
    assert manifest['runner_tree'] == ORIGINAL_NORMAL_RUNNER_TREE
    assert manifest['source_head'] == PREPARED_FROM and manifest['source_tree'] == PREPARED_FROM_TREE
    assert manifest['artifact_id'] == receipt['input_artifact_id']
    assert manifest['transport']['binding_status'] == 'BOUND'
    assert manifest['transport']['repository'] == 'TrillionniumFoundation/Hepta'
    assert manifest['transport']['repository_id'] == 1432132756
    assert manifest['transport']['complete_members'] == NORMAL_ARCHIVE_MEMBER_COUNT
    assert manifest['transport']['expanded_member_bytes'] == NORMAL_ARCHIVE_EXPANDED_BYTES
    assert len(manifest['members']) == NORMAL_ARCHIVE_MEMBER_COUNT
    assert manifest['artifact'] == receipt['original_zip'] == PUBLIC_INPUTS['normal/actions-original.zip']
    check_bytes(bodies['normal/actions-original.zip'], manifest['artifact'])
    original_run = json.loads(bodies['ORIGINAL_RUN.json'])
    assert original_run['id'] == ORIGINAL_NORMAL_RUN and original_run['run_attempt'] == 1
    assert original_run['head_sha'] == ORIGINAL_NORMAL_RUNNER
    assert original_run['head_branch'] == manifest['transport']['runner_branch']
    assert original_run['status'] == 'completed' and original_run['conclusion'] == 'success'
    assert original_run['head_commit']['tree_id'] == ORIGINAL_NORMAL_RUNNER_TREE
    assert original_run['repository']['full_name'] == original_run['head_repository']['full_name'] == 'TrillionniumFoundation/Hepta'
    assert original_run['repository']['id'] == original_run['head_repository']['id'] == 1432132756
    original_artifact = json.loads(bodies['ORIGINAL_ARTIFACT.json'])
    assert original_artifact['id'] == manifest['artifact_id']
    assert original_artifact['name'] == manifest['transport']['artifact_name']
    assert original_artifact['expired'] is False
    assert original_artifact['size_in_bytes'] == manifest['artifact']['bytes']
    assert original_artifact['digest'] == 'sha256:' + manifest['artifact']['sha256']
    expected_download = 'https://api.github.com/repos/TrillionniumFoundation/Hepta/actions/artifacts/' + str(manifest['artifact_id']) + '/zip'
    assert original_artifact['archive_download_url'] == expected_download
    artifact_run = original_artifact['workflow_run']
    assert artifact_run['id'] == ORIGINAL_NORMAL_RUN and artifact_run['head_sha'] == ORIGINAL_NORMAL_RUNNER
    assert artifact_run['head_branch'] == manifest['transport']['runner_branch']
    assert artifact_run['repository_id'] == artifact_run['head_repository_id'] == 1432132756
    report['public_input_downloads'] = []
    for name, expected in PUBLIC_INPUTS.items():
        write_input(SUPPLIER / name, bodies[name], expected)
        report['public_input_downloads'].append(dict(name=name, classification='FIXED_ORIGINAL_LOCAL_DATA',
            complete=True, **pin(bodies[name]), git_blob=git_blob(bodies[name])))
    for name in ('ORIGINAL_RUN.json', 'ORIGINAL_ARTIFACT.json'):
        write_input(SUPPLIER / 'normal' / name, bodies[name],
            dict(**pin(bodies[name]), git_blob=git_blob(bodies[name])))
    write_input(SUPPLIER / 'normal' / 'TRANSPORT_RESULT.json', receipt_raw,
        dict(**pin(receipt_raw), git_blob=git_blob(receipt_raw)))
    report['original_artifact_transport'] = dict(classification='DATA_ONLY_NOT_NATIVE_ADMISSION',
        original_run=ORIGINAL_NORMAL_RUN, original_attempt=1,
        original_artifact=manifest['artifact_id'], receipt=pin(receipt_raw),
        complete_original_zip=pin(bodies['normal/actions-original.zip']),
        fixed_manifest=pin(manifest_raw), all_four_runner_sources_read=True,
        all_delivered_bytes_and_physical_identities_preserved=True,
        observer_network_calls=0, authorization_present_in_observer=False,
        raw_git_publication_required=False, normal_admission_replaced=False,
        historical_complete_descendant_inventory_claimed=False)
    save()

def source_tree_identity(rows):
    root = {}
    for row in rows:
        parts = row['path'].split('/')
        assert row['mode'] in ('100644', '100755') and all(part not in ('', '.', '..') for part in parts)
        node = root
        for part in parts[:-1]:
            node = node.setdefault(part, {})
            assert isinstance(node, dict)
        assert parts[-1] not in node
        node[parts[-1]] = (row['mode'], row['git_blob'])
    def encode(node):
        items = []
        for name, value in node.items():
            if isinstance(value, dict):
                items.append((name.encode() + b'/', b'40000 ' + name.encode() + b'\0' + bytes.fromhex(encode(value))))
            else:
                mode, digest = value
                assert len(digest) == 40
                items.append((name.encode(), mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(digest)))
        body = b''.join(raw for _, raw in sorted(items))
        return hashlib.sha1(b'tree ' + str(len(body)).encode() + b'\0' + body).hexdigest()
    return encode(root)

def check_original_normal_physical(members, original, before_rows, after_rows, authority):
    """Check recorded original maps, never treat them as current-host identity."""
    before = {row['path']: row for row in before_rows}
    after = {row['path']: row for row in after_rows}
    assert len(before) == len(after) == COUNT and set(before) == set(after)
    allowed = set(authority['paths']) | {
        'examples/hia_bootstrap/cold_build_plans/build-plan.json',
        'examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json',
        'examples/hia_bootstrap/cold_plans/reference-core.json',
        'examples/hia_bootstrap/cold_plans/reference-exports.json',
        'examples/hia_bootstrap/cold_plans/original-exports.json',
        'examples/hia_bootstrap/cold_plans/modified-exports.json',
        'examples/hia_bootstrap/cold_report_admit.hepta'}
    maps = []
    for label, whole in (('before', before), ('after', after)):
        declaration = original['source_' + label]['physical_source']
        assert declaration['path'] == 'SOURCE_' + label.upper() + '_PHYSICAL.json.gz'
        compressed = members[declaration['path']]
        data = gzip.decompress(compressed)
        assert pin(compressed) == declaration['compressed']
        assert pin(data) == {key: declaration[key] for key in ('bytes', 'sha256')}
        assert declaration['fields'] == ['dev', 'ino', 'bytes', 'mtime_ns', 'ctime_ns', 'mode', 'nlink']
        physical = json.loads(data)
        assert encoded(physical) == data
        assert len(physical) == declaration['files'] == COUNT and set(physical) == set(whole)
        for path, row in physical.items():
            assert type(row) is list and len(row) == 7 and all(type(value) is int for value in row)
            assert row[2] == whole[path]['bytes'] and row[6] == 1 and stat.S_ISREG(row[5])
            assert stat.S_IMODE(row[5]) == (0o755 if whole[path]['mode'] == '100755' else 0o644)
        maps.append(physical)
    first, last = maps
    assert original['source_before']['physical_source']['changes'] == []
    same_bytes_paths = {'docs/HIA_ARTIFACT_PAGE_MANIFEST_RECORDS.json',
        'examples/hia_bootstrap/cold_plans/base.json',
        'examples/hia_bootstrap/cold_plans/reference-names.json'}
    authors = {
        'tools/generate_hia_artifact_page_manifest.py': {'bytes': 11241, 'sha256': 'befc2e35842d9dde75b47b19889674902714422345fe855f887a17b8d33a2617'},
        'tools/generate_hia_cold_source_phase_plans.py': {'bytes': 24643, 'sha256': '3ae19f0411932047956eb5b1e6948a0917e8f96fe389353de0c407535fd11ba6'},
        'tools/generate_hia_native_budgeted_optimized_worker_sources.py': {'bytes': 3503, 'sha256': 'c1165405d09e2905255c4d9991084192bd1901c95c9746d424b93edf20a5cc29'}}
    assert original['same_bytes_writer_domain'] == dict(paths=sorted(same_bytes_paths), authors=authors,
        allowed_changed_stat_fields=['mtime_ns', 'ctime_ns'], whole_current_bytes_required_unchanged=True,
        previous_1918_outer_failure_reclassified=False)
    assert not same_bytes_paths.intersection(allowed)
    for name in same_bytes_paths:
        assert before[name] == after[name]
        assert all(first[name][index] == last[name][index] for index in (0, 1, 2, 5, 6))
    for name, expected in authors.items():
        assert expected == {key: before[name][key] for key in ('bytes', 'sha256')}
        assert expected == {key: after[name][key] for key in ('bytes', 'sha256')}
        assert first[name] == last[name]
        absolute = original['source'] + '/' + name
        assert original['captured_inputs_before'][absolute]['pin'] == expected
        assert original['captured_inputs_before'][absolute] == original['captured_inputs_after'][absolute]
    changes = []
    for name in sorted(first):
        if first[name] == last[name]:
            continue
        admitted = (name in same_bytes_paths and before[name] == after[name]
            and all(first[name][index] == last[name][index] for index in (0, 1, 2, 5, 6)))
        changes.append(dict(path=name, before=first[name], after=last[name],
            declared_output_domain=name in allowed,
            declared_same_bytes_write_domain=name in same_bytes_paths,
            same_bytes_metadata_change_admitted=admitted))
    assert changes == original['source_after']['physical_source']['changes']
    assert all(row['declared_output_domain'] or row['same_bytes_metadata_change_admitted'] for row in changes)
    return dict(files=COUNT, both_complete_maps_checked=True, changes=len(changes),
        recorded_source_identity_checked=True, current_host_physical_identity_inferred=False,
        old_failure_reclassified=False)


def read_original_archives():
    raw = retain(SUPPLIER / 'normal/actions-original.zip', PUBLIC_INPUTS['normal/actions-original.zip'])
    inventory = json.loads(retain(SUPPLIER / 'normal/ARTIFACT_MANIFEST.json'))
    assert inventory['run_id'] == ORIGINAL_NORMAL_RUN and inventory['job_id'] == ORIGINAL_NORMAL_JOB
    assert inventory['run_attempt'] == 1 and inventory['runner_head'] == ORIGINAL_NORMAL_RUNNER
    assert inventory['source_head'] == PREPARED_FROM and inventory['source_tree'] == PREPARED_FROM_TREE
    check_bytes(raw, inventory['artifact'])
    expected = {x['path']: x for x in inventory['members']}
    assert len(expected) == len(inventory['members']) == NORMAL_ARCHIVE_MEMBER_COUNT
    members = {}
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        infos = archive.infolist()
        assert len(infos) == len({x.filename for x in infos}) == NORMAL_ARCHIVE_MEMBER_COUNT
        assert set(x.filename for x in infos) == set(expected)
        assert sum(x.file_size for x in infos) == NORMAL_ARCHIVE_EXPANDED_BYTES
        for info in infos:
            name = info.filename
            path = PurePosixPath(name)
            assert not path.is_absolute() and path.as_posix() == name
            assert all(part not in ('', '.', '..') for part in name.split('/')) and '\\' not in name
            assert not info.is_dir() and not stat.S_ISLNK(info.external_attr >> 16)
            body = archive.read(info)
            check_bytes(body, expected[name])
            assert info.CRC == expected[name]['crc32'] and len(body) == info.file_size
            members[name] = body
        assert archive.testzip() is None
    check_bytes(members['RESULT.json'], NORMAL_OUTER_PIN)
    check_bytes(members['preparation/report.json'], PREPARATION_PIN)
    check_bytes(members['fresh-preseed/report.json'], PRESEED_PIN)
    check_bytes(members['DRIVER.py'], ORIGINAL_NORMAL_OBSERVER_PIN)
    assert members['DRIVER.py'] == members['runner/observe_native_prepare.py']
    original = json.loads(members['RESULT.json'])
    assert original['schema'] == 'hepta.audit.emit64-raw32-final-same-head-normal.v1'
    assert original['status'] == 'PASS' and original['source_head'] == PREPARED_FROM
    assert original['before_source_tree'] == PREPARED_FROM_TREE and original['prepared_tree'] == TREE
    assert original['ndu_construction_profile'] == 'current-emit64-ndu-v1'
    assert original['source_phase_recipe_profile'] == 'current-source-length-frame-v1'
    assert original['qualification_factory_profile'] == 'current-word-factory-v1'
    assert original['reference_vm_profile'] == 'current-guarded-word-v1'
    assert original['native_source_count'] == 1920 and original['normal_preparation_calls'] == 11
    assert original['core_component_profile'] == 'current-budgeted-core-components-v1'
    assert original['core_pipeline_profile'] == 'current-core-native-pipeline-v1'
    assert original['private_header_profile'] == 'private-header-core-native-pipeline-v1'
    assert original['native_budgeted_profile'] == 'native-budgeted-core-native-pipeline-v1'
    assert original['optimized_source_profile'] == 'native-budgeted-core-emit64-raw32-v1'
    assert original['same_head_preseed_and_preparation'] is True
    assert original['final_same_head_zero_delta_qualified'] is True
    assert original['source_modified'] is False and original['changed_sources'] == []
    assert all(original[key] is True for key in ('fresh_preseed_attempted', 'fresh_preseed_passed',
        'native_preparation_attempted', 'native_contract_generated', 'preseed_source_unchanged',
        'same_head_preseed_and_preparation', 'head_index_unchanged', 'authority_unchanged',
        'runner_unchanged', 'preseed_unchanged', 'all_captured_inputs_attempted',
        'all_changes_within_original_native_prepare_outputs', 'inner_preparation_passed'))
    assert not original['postflight_errors']
    assert all(original[key] is False for key in ('whole_cold_qualified', 'whole_native_delivery_qualified',
        'prior_qualification_transferred', 'source_control_tests_reexecuted', 'prior_preseed_execution_reused'))
    assert original['limits'] == dict(original_native_preseed_invocation_seconds=30,
        original_module_seconds=120, original_contract_producer_seconds=30,
        outer_preseed_seconds=600, outer_preparation_seconds=600, term_wait_seconds=3, kill_wait_seconds=3)
    assert original['environment']['run_id'] == str(ORIGINAL_NORMAL_RUN)
    assert original['environment']['run_attempt'] == '1'
    assert original['environment']['trigger_head'] == ORIGINAL_NORMAL_RUNNER
    assert original['runner_before'] == original['runner_after']
    assert original['runner_before']['head'] == ORIGINAL_NORMAL_RUNNER
    assert original['runner_before']['tree'] == ORIGINAL_NORMAL_RUNNER_TREE
    for name, row in original['runner_before']['files'].items():
        check_bytes(members['runner/' + name], row)
    assert json.loads(members['RUNNER_BEFORE.json']) == original['runner_before']
    assert members['RUNNER_BEFORE.json'] == members['RUNNER_AFTER.json']
    assert len(original['calls']) == 2
    for call, prefix in zip(original['calls'], ('preseed-owner/', '')):
        assert call['returncode'] == 0 and call['timed_out'] is False
        assert call['leader_reaped'] and call['process_group_absent'] and call['echild']
        assert call['waitpid'] is None
        for name in ('stdout', 'stderr'):
            check_bytes(members[prefix + name], call[name])
    old_source = PurePosixPath(original['source'])
    old_preseed = PurePosixPath(original['fresh_preseed']['path']).parent
    assert old_source.is_absolute() and old_preseed.is_absolute()
    assert original['calls'][0]['argv'][2:] == ['-m', 'tools.hia_native_cold_preseed',
        '--source', str(old_source), '--output', str(old_preseed), '--root-receipt',
        str(old_preseed.parent / 'inputs/root-transport-locators.json')]
    assert original['calls'][1]['argv'][2:] == ['-m', 'tools.hia_native_budgeted_core_optimized_prepare',
        '--source', str(old_source), '--base', PREPARED_FROM, '--preseed', str(old_preseed),
        '--output', str(old_preseed.parent / 'preparation'), '--ndu-profile', 'current-emit64-ndu-v1',
        '--source-phase-profile', 'current-source-length-frame-v1',
        '--qualification-factory-profile', 'current-word-factory-v1',
        '--reference-vm-profile', 'current-guarded-word-v1',
        '--core-components-profile', 'current-budgeted-core-components-v1',
        '--core-pipeline-profile', 'current-core-native-pipeline-v1',
        '--private-header-profile', 'private-header-core-native-pipeline-v1',
        '--native-budgeted-profile', 'native-budgeted-core-native-pipeline-v1',
        '--optimized-source-profile', 'native-budgeted-core-emit64-raw32-v1']
    before_raw = gzip.decompress(members['SOURCE_BEFORE.json.gz'])
    seed_after_raw = gzip.decompress(members['PRESEED_SOURCE_AFTER.json.gz'])
    after_raw = gzip.decompress(members['SOURCE_AFTER.json.gz'])
    for raw_map, key in ((before_raw, 'source_before'), (seed_after_raw, 'preseed_source_after'), (after_raw, 'source_after')):
        check_bytes(raw_map, original[key])
        assert not original[key]['errors'] and not original[key]['unknown']
    before_rows, after_rows = json.loads(before_raw), json.loads(after_raw)
    assert before_raw == seed_after_raw
    assert len(before_rows) == len(after_rows) == COUNT
    assert sum(row['bytes'] for row in before_rows) == PREPARED_FROM_BYTES
    assert source_tree_identity(before_rows) == PREPARED_FROM_TREE
    assert source_tree_identity(after_rows) == TREE
    current = [{key: row[key] for key in ('path', 'mode', 'bytes', 'sha256', 'git_blob')} for row in before]
    assert current == after_rows and sum(row['bytes'] for row in after_rows) == SOURCE_BYTES
    first_physical = gzip.decompress(members['PRESEED_PHYSICAL_BEFORE.json.gz'])
    last_physical = gzip.decompress(members['PRESEED_PHYSICAL_AFTER.json.gz'])
    check_bytes(first_physical, original['preseed_source_physical_before'])
    check_bytes(last_physical, original['preseed_source_physical_after'])
    assert first_physical == last_physical and set(json.loads(first_physical)) == set(row['path'] for row in before_rows)
    report['original_normal_physical_readback'] = check_original_normal_physical(
        members, original, before_rows, after_rows, authority)
    captured_before = original['captured_inputs_before']
    captured_after = original['captured_inputs_after']
    assert type(captured_before) is dict and type(captured_after) is dict
    assert set(captured_before) == set(captured_after)
    for name, expected_capture in captured_before.items():
        actual_capture = captured_after[name]
        assert set(expected_capture) == set(actual_capture) == {'pin', 'stamp', 'physical_identity_required'}
        required = expected_capture['physical_identity_required']
        assert type(required) is bool and actual_capture['physical_identity_required'] is required
        assert set(expected_capture['pin']) == set(actual_capture['pin']) == {'bytes', 'sha256'}
        assert expected_capture['pin'] == actual_capture['pin']
        if required:
            assert expected_capture['stamp'] == actual_capture['stamp'], name
    assert all(original['state_before'][key] == original['state_after'][key] for key in ('head', 'head_tree', 'index'))
    assert original['state_before']['head'] == PREPARED_FROM and original['state_before']['head_tree'] == PREPARED_FROM_TREE
    assert original['state_before']['status'] == ''
    actual_changes = [{'path': b['path'], 'before': a, 'after': b}
                      for a, b in zip(before_rows, after_rows) if a != b]
    assert actual_changes == original['changed_sources']
    assert len(actual_changes) == original['changed_source_bytes_preserved'] == NORMAL_CHANGED_COUNT
    assert tuple(row['path'] for row in actual_changes) == NORMAL_CHANGED_PATHS
    for row in actual_changes:
        body = members['generated/' + row['path']]
        check_bytes(body, row['after'])
        assert retain(SOURCE / row['path'], row['after']) == body
    for name in ('report.json', 'source-manifest.json', 'source-manifest.hiasxm', 'after-source-pins.json'):
        member = 'preparation/' + name
        write_input(PREPARATION / name, members[member], expected[member])
    seed_raw = members['fresh-preseed/report.json']
    seed = json.loads(seed_raw)
    check_bytes(seed_raw, original['fresh_preseed'])
    assert seed['schema'] == 'hepta.hia.current-independent-entry-tools.v1'
    assert seed['passed'] is True and seed['source'] == str(old_source) and seed['current_source_pins_preserved'] is True
    assert all(seed[key] is False for key in ('whole_cold_qualified', 'whole_native_delivery_qualified',
        'target_or_successor_compiler_used', 'historical_qualification_reused'))
    assert seed['sources'] == EXPECTED_SEED_SOURCES
    assert tuple(call['label'] for call in seed['invocations']) == EXPECTED_SEED_CALLS
    assert tuple(sorted(seed['products'])) == EXPECTED_PRODUCTS
    assert [{key: row[key] for key in ('name', 'bytes', 'sha256')}
            for row in seed['historical_bootstrap_inputs']] == ORIGINAL_ROOT_ROWS
    assert [row['name'] for row in seed['initial_roots']] == [row['name'] for row in ROOTS]
    def member_for(locator):
        path = PurePosixPath(locator)
        assert path.is_absolute() and all(part not in ('.', '..') for part in path.parts)
        relative = path.relative_to(old_preseed)
        assert relative.parts
        member = 'fresh-preseed/' + relative.as_posix()
        assert member in members
        return member
    for number, call in enumerate(seed['invocations']):
        assert call['returncode'] == 0 and call['stderr'] == pin(b'')
        stem = 'fresh-preseed/calls/%03d-%s' % (number, call['label'])
        for suffix, field in (('.stdin.bin', 'input'), ('.stdout.bin', 'stdout'), ('.stderr.bin', 'stderr')):
            check_bytes(members[stem + suffix], call[field])
        check_bytes(members[member_for(call['executable'])], call['executable_pin'])
    for row in seed['historical_bootstrap_inputs']:
        check_bytes(members[member_for(row['path'])], row)
    for expected_root, row in zip(ROOTS, seed['initial_roots']):
        assert row['name'] == expected_root['name'] and row['path'] == expected_root['original_path']
        body = members[member_for(row['path'])]
        check_bytes(body, row)
        check_bytes(body, expected_root)
        write_input(BOOTSTRAP / row['name'], body, expected_root, mode=0o500)
    for name, row in seed['products'].items():
        assert row['path'] == str(old_preseed / 'products' / name)
        body = members[member_for(row['path'])]
        check_bytes(body, row)
        write_input(SUPPLIER / 'products' / name, body, row)
    write_input(SUPPLIER / 'preseed-original-report.json', seed_raw, PRESEED_PIN)
    derivations = seed['current_root_derivations']
    assert derivations == original['fresh_preseed']['current_root_derivations']
    driver = derivations['hia-cold-qualification-driver']
    owner = derivations['hia-cold-process-owner']
    assert driver['source_path'] == 'examples/hia_bootstrap/cold_qualification_driver.hepta'
    assert driver['source'] == EXPECTED_SEED_SOURCES[driver['source_path']]
    assert driver['independent_complete_byte_comparison'] is True and driver['whole_cold_qualification_claimed'] is False
    assert owner['helper_source_head'] == PREPARED_FROM and owner['native_profile'] == 'v1'
    assert owner['whole_cold_qualification_claimed'] is False
    assert all(owner[key] is True for key in ('historical_complete_byte_comparison',
        'independent_complete_byte_comparison', 'native_stdout_selected',
        'policy_source_generation_equal', 'unchanged_packer_source'))
    for name in ('hia-cold-qualification-driver', 'hia-cold-process-owner'):
        row = next(row for row in seed['initial_roots'] if row['name'] == name)
        assert derivations[name]['product'] == {key: row[key] for key in ('bytes', 'sha256')}
    for old_root in ORIGINAL_ROOT_ROWS:
        if old_root['name'] not in ('hia-cold-qualification-driver', 'hia-cold-process-owner'):
            row = next(row for row in seed['initial_roots'] if row['name'] == old_root['name'])
            assert {key: row[key] for key in ('name', 'bytes', 'sha256')} == old_root
    report['original_normal_preparation'] = dict(run_id=ORIGINAL_NORMAL_RUN, job_id=ORIGINAL_NORMAL_JOB,
        outer=pin(members['RESULT.json']), inner=pin(members['preparation/report.json']),
        actual_source_tree=TREE, full_current_source_map_matches=True, original_outer_status='PASS',
        source_paths_are_original_provenance=True, rerun=False)
    report['fresh_preseed_original_checked'] = dict(run_id=ORIGINAL_NORMAL_RUN, job_id=ORIGINAL_NORMAL_JOB,
        original=pin(seed_raw), native_calls=61, current_sources=16, products=6,
        original_root_inputs=7, current_roots=7, current_derivations=2,
        complete_original_streams_and_executable_bytes_checked=True,
        original_source_physical_before_after_equal=True, rerun=False)
    report['bootstrap_original_custody'] = dict(archive=pin(raw), roots=7,
        bytes=sum(row['bytes'] for row in ROOTS), current_original_bytes_reused=True,
        roots_rebuilt=False, new_physical_locations=True, fresh_preseed_run=ORIGINAL_NORMAL_RUN)


def project_construction_preseed(raw):
    original = json.loads(raw)
    assert encoded(original) == raw
    selected = json.loads(raw)
    changes = []
    used_products = tuple(name for name in sorted(selected['products']) if name != 'hia-source-contract')
    assert used_products == ('tmp-build-entry-packer', 'tmp-build-entry-policy', 'tmp-cold-sha256-flat',
        'tmp-source-bootstrap-entry-packer', 'tmp-source-bootstrap-entry-policy')
    for name in used_products:
        before_path = selected['products'][name]['path']
        after_path = str(SUPPLIER / 'products' / name)
        selected['products'][name]['path'] = after_path
        changes.append(dict(field=['products', name, 'path'], before=before_path, after=after_path))
    assert len(selected['initial_roots']) == len(ROOTS) == 7
    for index, (row, root) in enumerate(zip(selected['initial_roots'], ROOTS)):
        assert row['name'] == root['name'] and row['path'] == root['original_path']
        assert {k: row[k] for k in ('bytes', 'sha256')} == {k: root[k] for k in ('bytes', 'sha256')}
        before_path = row['path']
        row['path'] = str(BOOTSTRAP / row['name'])
        changes.append(dict(field=['initial_roots', index, 'path'], before=before_path, after=row['path']))
    restored = json.loads(encoded(selected))
    for row in changes:
        target = restored
        for key in row['field'][:-1]:
            target = target[key]
        assert target[row['field'][-1]] == row['after']
        target[row['field'][-1]] = row['before']
    assert len(changes) == 12 and restored == original and encoded(restored) == raw
    assert selected['products']['hia-source-contract'] == original['products']['hia-source-contract']
    projected = encoded(selected)
    path = PRESEED / 'report.json'
    write_input(path, projected, pin(projected))
    report['preseed_locator_projection'] = dict(
        classification='INPUT_LOCATIONS_ONLY_NOT_A_NEW_PRESEED_RESULT',
        original=pin(raw), derived=pin(projected), changes=changes,
        full_raw_inverse_exact=True, all_non_path_values_unchanged=True,
        hia_source_contract_not_consumed_by_construction=True,
        original_hia_source_contract_locator_preserved=True)
    return selected


try:
    assert all(value is not None for value in (HEAD, TREE, SOURCE_BYTES, PREPARATION_PIN, PRESEED_PIN,
        PUBLIC_INPUTS, ROOTS, NORMAL_ARCHIVE_MEMBER_COUNT, NORMAL_ARCHIVE_PART_COUNT, NORMAL_ARCHIVE_EXPANDED_BYTES,
        NORMAL_OUTER_PIN, NORMAL_CHANGED_COUNT, NORMAL_CHANGED_PATHS)), 'fresh prepared source inputs are UNBOUND'
    setup_runner()
    runner_before = runner_snapshot()
    report['runner_before'] = runner_before
    own_raw = retain(AUDIT / 'observe_native_construct_export.py')
    start = own_raw.index(b'    sys.path.insert(0, str(SOURCE))\n')
    end = own_raw.index(b'\nexcept BaseException:\n    report', start)
    assert pin(own_raw[start:end]) == CURRENT_EXECUTION_PIN
    report['predecessor_execution_block'] = ORIGINAL_EXECUTION_PIN
    report['current_execution_block'] = CURRENT_EXECUTION_PIN
    report['driver'] = pin(Path(__file__).read_bytes())
    state_before = state()
    report['state_before'] = state_before
    assert state_before['head'] == HEAD and state_before['tree'] == TREE and state_before['status'] == ''
    before, report['source_before'] = capture('SOURCE_BEFORE')
    assert not report['source_before']['errors'] and not report['source_before']['unknown']
    assert report['source_before']['source_bytes'] == SOURCE_BYTES and all(r['matches_git'] for r in before)
    report['fresh_checkout_all_blobs_modes_and_bytes_match'] = True
    authority_raw = retain(SOURCE / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json')
    assert len(authority_raw) == 115470 and hashlib.sha256(authority_raw).hexdigest() == AUTHORITY_SHA256
    authority = json.loads(authority_raw)
    assert set(authority) == {'paths', 'schema'}
    assert len(authority['paths']) == 1920 and authority['paths'] == sorted(set(authority['paths']))
    download_inputs()
    read_original_archives()
    preparation_raw = retain(PREPARATION / 'report.json', PREPARATION_PIN)
    prep = json.loads(preparation_raw)
    assert prep['passed'] and prep['base_commit'] == PREPARED_FROM
    assert prep['ndu_construction_profile'] == 'current-emit64-ndu-v1'
    assert prep['source_phase_recipe_profile'] == 'current-source-length-frame-v1'
    assert prep['qualification_factory_profile'] == 'current-word-factory-v1'
    assert prep['reference_vm_profile'] == 'current-guarded-word-v1'
    assert prep['source_count'] == 1920 and prep['phase_count'] == 60
    assert prep['core_component_profile'] == 'current-budgeted-core-components-v1'
    assert prep['core_pipeline_profile'] == 'current-core-native-pipeline-v1'
    assert prep['private_header_profile'] == 'private-header-core-native-pipeline-v1'
    assert prep['native_budgeted_profile'] == 'native-budgeted-core-native-pipeline-v1'
    assert prep['optimized_source_profile'] == 'native-budgeted-core-emit64-raw32-v1'
    assert prep['changed_sources'] == [] and prep['changed_development_artifacts'] == []
    assert tuple(row['label'] for row in prep['calls']) == EXPECTED_CALL_LABELS
    assert all(row['returncode'] == 0 and row['process_ownership']['preparation_completed']
        and not row['process_ownership']['timed_out']
        and row['process_ownership']['cleanup']['complete']
        and row['process_ownership']['cleanup']['observed_echild']
        and row['process_ownership']['qualification_seconds'] == (30 if row['label'] == 'native-contract-producer' else 120)
        for row in prep['calls'])
    assert prep['plan_regeneration_twice_exact'] and not prep['whole_cold_qualified']
    assert not prep['whole_native_delivery_qualified'] and not prep['target_or_successor_compiler_used']
    retain(SOURCE / 'docs/HIA_SELFHOST_CORE_SUPPORT.json', prep['native_contract'])
    sources_raw = retain(PREPARATION / 'source-manifest.json')
    sources = json.loads(sources_raw)
    assert len(sources) == 1920 and set(sources) == set(authority['paths'])
    retain(PREPARATION / 'source-manifest.hiasxm', prep['source_manifest'])
    source_pins = json.loads(retain(PREPARATION / 'after-source-pins.json'))
    development_plans = {'examples/hia_bootstrap/cold_build_plans/build-plan.json',
        'examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json'}
    assert not set(authority['paths']).intersection(development_plans)
    assert len(source_pins) == 1922 and set(source_pins) == set(authority['paths']) | development_plans
    for name, expected in source_pins.items():
        retain(SOURCE / name, expected)
    original_seed_raw = retain(SUPPLIER / 'preseed-original-report.json', PRESEED_PIN)
    original_seed = json.loads(original_seed_raw)
    assert report['fresh_preseed_original_checked']['original'] == pin(original_seed_raw)
    assert original_seed['source'] == json.loads(retain(SUPPLIER / 'normal/ARTIFACT_MANIFEST.json'))['original_source_path']
    assert original_seed['passed'] and not original_seed['target_or_successor_compiler_used']
    assert not original_seed['historical_qualification_reused']
    assert not original_seed['whole_cold_qualified'] and not original_seed['whole_native_delivery_qualified']
    assert len(original_seed['products']) == 6 and len(original_seed['initial_roots']) == 7 and len(original_seed['sources']) == 16
    assert len(original_seed['invocations']) == 61 and all(row['returncode'] == 0 for row in original_seed['invocations'])
    for name, expected in original_seed['products'].items():
        retain(SUPPLIER / 'products' / name, expected)
    for name, expected in original_seed['sources'].items():
        retain(SOURCE / name, expected)
    assert pin(retain(SOURCE / 'tools/hia_native_cold_preseed.py')) == {
        k: original_seed['driver'][k] for k in ('bytes', 'sha256')}
    root_authors = original_seed['current_root_derivations']['hia-cold-process-owner']['authoring_inputs']
    for name, expected in root_authors.items():
        retain(SOURCE / name, expected)
    qualification_author = original_seed['current_root_derivations']['hia-cold-qualification-driver']['independent_reference_author']
    relative_author = Path(qualification_author['path']).relative_to(Path(original_seed['source']))
    retain(SOURCE / relative_author, qualification_author)
    seed = project_construction_preseed(original_seed_raw)
    for name in ('tmp-build-entry-packer', 'tmp-build-entry-policy', 'tmp-cold-sha256-flat',
                 'tmp-source-bootstrap-entry-packer', 'tmp-source-bootstrap-entry-policy'):
        retain(Path(seed['products'][name]['path']), seed['products'][name])
    for row in seed['initial_roots']:
        retain(Path(row['path']), row)
    for name, expected in DRIVERS.items():
        assert git_blob(retain(SOURCE / name)) == expected
    report['original_preparation'] = dict(path=str(PREPARATION / 'report.json'), **PREPARATION_PIN,
        original_outer_status='PASS', inner_passed=True, inner_calls=11, rerun=False)
    report['original_preseed'] = dict(path=str(SUPPLIER / 'preseed-original-report.json'), **PRESEED_PIN, rerun=False)
    report['construction_preseed'] = dict(path=str(PRESEED / 'report.json'), **pin(retain(PRESEED / 'report.json')),
        explicit_locator_changes=12, prior_qualification_transferred=False)
    sys.path.insert(0, str(SOURCE))
    from tools.hia_native_cold_chain import capture_chain_command
    commands = [
        ('construct', 480, [sys.executable, '-B', '-m', 'tools.hia_native_cold_construct',
            '--source', str(SOURCE), '--head', HEAD, '--preparation', str(PREPARATION),
            '--preseed', str(PRESEED), '--output', str(BUILD)]),
        ('export', 180, [sys.executable, '-B', '-m', 'tools.hia_native_cold_export',
            '--source', str(SOURCE), '--build', str(BUILD), '--preparation', str(PREPARATION),
            '--output', str(EXPORT)]),
    ]
    for label, limit, argv in commands:
        row = dict(label=label, argv=argv)
        report['calls'].append(row)
        save()
        process = capture_chain_command(argv, OUT, BUILD if label == 'construct' else EXPORT,
            label, row, save, timeout=limit)
        assert process.returncode == 0 and row['terminal'] and not row.get('observer_timeout', False)
        inner_path = (BUILD if label == 'construct' else EXPORT) / 'qualification.json'
        inner_raw = retain(inner_path)
        inner = json.loads(inner_raw)
        row['original_qualification'] = dict(path=str(inner_path), **pin(inner_raw))
        assert inner['passed'] and inner['source_head'] == HEAD and inner['source'] == str(SOURCE)
        assert not inner['whole_cold_qualified'] and not inner['whole_native_delivery_qualified']
        if label == 'construct':
            assert inner['source_count'] == 1920 and len(inner['stages']) == 7
            assert inner['native_qualification_limit_seconds'] == 180
            assert inner['native_cleanup_limit_seconds'] == 3 and inner['outer_observer_limit_seconds'] == 360
            assert inner['terminal'] and inner['current_source_hashes_preserved']
        else:
            assert inner['current_source_count'] == 1920 and len(inner['cases']) == 2
            assert [r['mode'] for r in inner['cases']] == [0, 1]
            assert all(r['passed'] and r['returncode'] == 0 for r in inner['cases'])
            assert inner['all_exported_files_exact'] and inner['no_legacy_language_files']
            assert inner['no_compiled_images'] and inner['construction_input_sources_unchanged']
        save()
        print('ORIGINAL_PUBLIC_ENTRY_COMPLETE', label, row['returncode'], flush=True)
    report['status'] = 'PASS'
except BaseException:
    report['status'] = 'FAIL'
    report['error'] = traceback.format_exc()
    traceback.print_exc()
finally:
    errors = []
    report['source_modified'] = None
    if before is not None:
        try:
            after, report['source_after'] = capture('SOURCE_AFTER')
            changed = [a['path'] for b, a in zip(before, after)
                if 'error' not in a and (b != a or not a.get('matches_git', False))]
            report['changed_sources'] = changed
            complete = not report['source_after']['errors']
            unknown = report['source_after']['unknown']
            if changed or unknown:
                report['source_modified'] = True
            report['state_after'] = state()
            report['source_state_unchanged'] = report['state_after'] == state_before
            report['source_modified'] = (True if changed or unknown or not report['source_state_unchanged']
                else False if complete else None)
            report['source_unchanged'] = complete and before == after and not unknown and report['source_state_unchanged']
            assert report['source_unchanged']
        except BaseException:
            errors.append(dict(phase='complete-source-after', error=traceback.format_exc()))
    captured_after = {}
    for path, expected in captured.items():
        try:
            _, actual = ordinary(Path(path), False)
            captured_after[path] = actual
            assert actual == expected, path
        except BaseException:
            errors.append(dict(phase='captured-input-after', path=path, error=traceback.format_exc()))
    report['captured_inputs_before'] = captured
    report['captured_inputs_after'] = captured_after
    report['all_captured_inputs_attempted'] = True
    if runner_before is not None:
        try:
            report['runner_after'] = runner_snapshot()
            report['runner_unchanged'] = report['runner_after'] == runner_before
            assert report['runner_unchanged']
        except BaseException:
            errors.append(dict(phase='runner-after', error=traceback.format_exc()))
    report['postflight_errors'] = errors
    if errors:
        report['status'] = 'FAIL'
    report['wall_seconds'] = time.monotonic() - started
    save()
    print(json.dumps({key: report.get(key) for key in ('status', 'source_head', 'source_tree',
        'source_unchanged', 'source_modified', 'wall_seconds', 'whole_cold_qualified')}, sort_keys=True), flush=True)
raise SystemExit(0 if report['status'] == 'PASS' else 1)
