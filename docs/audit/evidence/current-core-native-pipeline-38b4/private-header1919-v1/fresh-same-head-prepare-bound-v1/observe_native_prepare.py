"""Observe fresh native preseed and exact same-HEAD 1919 normal preparation.

The fixed package output source is a new physical checkout. The original
61 native preseed calls and 11 normal preparation calls retain their owners
and limits. All source bytes must remain unchanged. This does not grant
cold, publication, installation or prior-execution qualification.
"""
from pathlib import Path
from copy import deepcopy
import argparse, binascii, gzip, hashlib, importlib.metadata, io, json, os, platform, re, signal
import stat, subprocess, sys, time, traceback, urllib.parse, urllib.request, zipfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--source', required=True, type=Path)
parser.add_argument('--audit-root', required=True, type=Path)
parser.add_argument('--evidence', required=True, type=Path)
args = parser.parse_args()
SOURCE = args.source.absolute()
AUDIT = args.audit_root.absolute()
OUT = args.evidence.absolute()
TMP = OUT.parent / 'tmp'
SUPPLIER = OUT / 'inputs'
PRESEED = OUT / 'fresh-preseed'
CORE_COMPONENT_PROFILE = 'current-budgeted-core-components-v1'
CORE_PIPELINE_PROFILE = 'current-core-native-pipeline-v1'
PRIVATE_HEADER_PROFILE = 'private-header-core-native-pipeline-v1'
BOUND_INPUTS = {'root_transport': {'commit': 'a9796f70e97bf96363186886ad62233e89bb18bf', 'path': 'docs/audit/evidence/current1913-short-arguments-preseed-inputs-38b4/v1/preseed-inputs-v1/original-seven-roots-transport.zip', 'bytes': 325975, 'sha256': '4404c61a68198f65cfa3dbb43ac2fe9803a6ae912f8da635275b473e7ca4f37f', 'git_blob': '6ccdbcba26b6527c4e5d707437167e86371ee3dd'}}
ROOT_RECEIPT_PIN = {'bytes': 2059, 'sha256': 'be2029ae3dc8301a852db910ba4ef02b0424951941fc6f2a8464c4ecb321258e', 'git_blob': '2254b7c3c626ee9773fbf4d17011c5b9e41787d5'}
PREPARATION = OUT / 'preparation'
# Bind these four literals only to the final actual three-output package child.
HEAD = '352d4edc034859c31fc18eb33c47b36e7d79ee65'
SOURCE_COUNT = 11465
SOURCE_BYTES = 727659582
TREE = '6af70ab8737fd0326fb34ca4b0a5728c84902939'
PROFILE = 'current-base-ndu-v1'
SOURCE_PHASE_PROFILE = 'current-source-length-frame-v1'
FACTORY_PROFILE = 'current-word-factory-v1'
REFERENCE_VM_PROFILE = 'current-guarded-word-v1'

NATIVE_AUTHORITY_PIN = {'bytes': 115403, 'sha256': '8f6c00e4c2db454dce8c5a1ecc8a1d536cdfa6689e589b97c09e53f511dd9c35'}
NATIVE_AUTHORITY_COUNT = 1919
# These three real normal writers rewrite pre-existing identical bytes.
# Only mtime/ctime may differ; content, inode, mode, links and all other source
# identity remain required. This does not change the earlier 1918 FAIL result.
NORMAL_SAME_BYTES_WRITES = frozenset((
    'docs/HIA_ARTIFACT_PAGE_MANIFEST_RECORDS.json',
    'examples/hia_bootstrap/cold_plans/base.json',
    'examples/hia_bootstrap/cold_plans/reference-names.json'))
SAME_BYTES_WRITE_AUTHOR_PINS = {
    "tools/generate_hia_private_header_core_worker_sources.py": {"bytes": 3524, "sha256": "dcec3be3b24c7461332ffc6c53b5fa566ff53f6fccbd5f20f42215a4aa599c47"},
    "tools/generate_hia_artifact_page_manifest.py": {"bytes": 11241, "sha256": "befc2e35842d9dde75b47b19889674902714422345fe855f887a17b8d33a2617"},
    "tools/generate_hia_cold_source_phase_plans.py": {"bytes": 24643, "sha256": "3ae19f0411932047956eb5b1e6948a0917e8f96fe389353de0c407535fd11ba6"},
}
RUNNER_BRANCH = 'audit/hia-private-header-core-pipeline-fresh61-normal-38b4-v1'
RUNNER_FILES = ('.github/workflows/hia-private-header-core-pipeline-fresh61-normal.yml', 'observe_native_prepare.py')
PREPARATION_OWNER_PIN = {'bytes': 1347, 'sha256': '70e628ef528db97d34ef7b41c9d2a94870e9ac14a1b4fc31f129e6481e01a259'}







EXPECTED_CALL_LABELS = (
    'release-source-dependencies', 'release-stage-recipes', 'worker-native-authority',
    'source-qualification-phases', 'native-contract-producer', 'worker-native-authority-check',
    'source_release_cold_admit-check', 'cold_report_admit-check',
    'release-stage-recipes-check', 'source-qualification-phases-check', 'release-contract-check')

ROOT_ROWS = [{'name': 'hia-seed-assembly', 'bytes': 2253647, 'sha256': '671a968198e651e79e87a17a1ca3cf2fddcfaaf37572666479b9057ff670968c'}, {'name': 'hia-seed-projector', 'bytes': 418284, 'sha256': 'bded06c364aa15811da6f3d005b31e06342df6261705db636692d73f41e37369'}, {'name': 'hia-seed-backend', 'bytes': 150975, 'sha256': 'd7d02d3dcd889c18e95645857df2b36871319ed11734df2ab4d9a8f42a1b66fb'}, {'name': 'hia-seed-filter-pack', 'bytes': 14373, 'sha256': 'bd9f7c5d09a044737c549f860a581bb44e9d5e007fd9dd1ce15524cafff918f0'}, {'name': 'hia-cold-qualification-driver', 'bytes': 515477, 'sha256': 'a741e4a0bc27f7f5bd4820080913f80a999957e4fa51b49df1655c26977693de'}, {'name': 'hia-independent-subprocess', 'bytes': 155730, 'sha256': '85d1e1a6b05351a4bc35ec210b69fa86d32ea7f63dfb629c477d93af606ee99b'}, {'name': 'hia-cold-process-owner', 'bytes': 169691, 'sha256': 'c1afe45376530e8a59b40164b85ee54a129d158fccf33fc45d0f7f91818d49c6'}]
EXPECTED_SEED_SOURCES = {'examples/hia_bootstrap/cold_build_entry.hepta': {'bytes': 427812, 'sha256': '8384e2d9a88958b33b4e30be36de58d81562a4843023d26a62ae65a790f3c71d'}, 'examples/hia_bootstrap/cold_build_entry_packer.hepta': {'bytes': 26815, 'sha256': '13fbecda8df44d6baa0524e7cf200ad9d3da9c481f48cbc86c6e26834d428326'}, 'examples/hia_bootstrap/cold_qualification_driver.hepta': {'bytes': 376461, 'sha256': 'cf190d253431fac254f92354d4f3389edd0a93bab93b2bf7d6105c86b7f9b40c'}, 'examples/hia_bootstrap/cold_qualification_driver_packer.hepta': {'bytes': 21675, 'sha256': 'ef03ea3c8ba5d4f2beb9140f5363b8d2f2afe94f0d943ba4eab527c4a33e741a'}, 'examples/hia_bootstrap/cold_replay_owner.hepta': {'bytes': 142391, 'sha256': '20f77455c9890c377da01ab215b11b8bfaf9e11c5f5cbacb42184f70d62ea3c4'}, 'examples/hia_bootstrap/cold_replay_owner_packer.hepta': {'bytes': 18767, 'sha256': '38042b0e5789148bd36155d59e986d6a09c5a0821b80755639b968fcb84ab4fc'}, 'examples/hia_bootstrap/cold_sha256_alias_packer.hepta': {'bytes': 9032, 'sha256': '71e4d062e30c03d436ed1b7651652331b3dc5030929d02c69caeb485623274f7'}, 'examples/hia_bootstrap/cold_sha256_nonalias_rolling.hepta': {'bytes': 57761, 'sha256': '4f357a9d36c14aad381b9b35440fae48f7f656251954d576ad4487660f0fa6a0'}, 'examples/hia_bootstrap/cold_sha256_stream.hepta': {'bytes': 73499, 'sha256': 'd2edf6e888abc06ae9dae60ee36f84772d5f9b49b52a40d0dc510265acbf955f'}, 'examples/hia_bootstrap/cold_source_bootstrap_entry.hepta': {'bytes': 433463, 'sha256': '93f60d8015e92b3b7ace51c0d3a7354b236daa77af4c54ccc8d75a0d71e00fb7'}, 'examples/hia_bootstrap/cold_source_bootstrap_entry_packer.hepta': {'bytes': 26826, 'sha256': '9f81a2b07e0aa89c9725e70eb967c7171ab26ea6e9e4d64a7882b321ec77b2a1'}, 'examples/hia_bootstrap/seed_backend_filter_packer.hepta': {'bytes': 14278, 'sha256': 'f41a8c261e8e0fee158b7c932745249f64a9190cba8f00eb2266ace0259c2633'}, 'examples/hia_bootstrap/seed_cold_bulk_word_backend.hepta': {'bytes': 177218, 'sha256': '33732eea6047b6a6289dc9d9f8cd4844036fc18206c9ae85967b50eab6e6b4f5'}, 'examples/hia_bootstrap/seed_cold_endian_shift_backend.hepta': {'bytes': 178161, 'sha256': '3779169e35d69f5a4bb081fd95b0fa9a7b539ed4e2fd850f644940cbdd46b166'}, 'examples/hia_bootstrap/seed_word_backend.hepta': {'bytes': 122554, 'sha256': 'dd4f080c48475fa10ac069b94991bf43b265a658a335039240db692c51d85329'}, 'examples/hia_bootstrap/source_contract_generate.hepta': {'bytes': 107617, 'sha256': '3e5d2eac075e0ab85ac22fa8cd1bde0c34ca9635d0cc520affe8db81504561ff'}}
EXPECTED_SEED_CALLS = ('source_contract_generate-core', 'source_contract_generate-project', 'seed_cold_bulk_word_backend-core', 'seed_cold_bulk_word_backend-project', 'seed_cold_bulk_word_backend-flat-v1', 'seed_backend_filter_packer-core', 'seed_backend_filter_packer-project', 'seed_backend_filter_packer-flat-v1', 'seed_backend_filter_packer-v1-filter', 'seed-cold-bulk-word-transport', 'source_contract_generate-flat-cold-bulk-word', 'source_contract_generate-cold-bulk-word-filter', 'cold_sha256_stream-core', 'cold_sha256_stream-project', 'seed_word_backend-core', 'seed_word_backend-project', 'seed_word_backend-flat-v1', 'seed-word-transport', 'cold_sha256_stream-flat-word', 'cold_sha256_nonalias_rolling-core', 'cold_sha256_nonalias_rolling-project', 'seed_cold_endian_shift_backend-core', 'seed_cold_endian_shift_backend-project', 'seed_cold_endian_shift_backend-flat-v1', 'seed-cold-endian-shift-transport', 'cold_sha256_nonalias_rolling-flat-cold-endian-shift', 'cold_sha256_alias_packer-core', 'cold_sha256_alias_packer-project', 'cold_sha256_alias_packer-flat-word', 'cold_sha256_alias_packer-word-filter', 'cold-sha-dispatch', 'cold_qualification_driver-core', 'cold_qualification_driver-project', 'cold_qualification_driver-flat-cold-bulk-word', 'cold_qualification_driver_packer-core', 'cold_qualification_driver_packer-project', 'cold_qualification_driver_packer-flat-v1', 'cold_qualification_driver_packer-v1-filter', 'current-qualification-driver', 'cold_replay_owner-core', 'cold_replay_owner-project', 'cold_replay_owner-flat-v1', 'cold_replay_owner_packer-core', 'cold_replay_owner_packer-project', 'cold_replay_owner_packer-flat-v1', 'cold_replay_owner_packer-v1-filter', 'current-process-owner', 'cold_build_entry-core', 'cold_build_entry-project', 'cold_build_entry-flat-cold-bulk-word', 'cold_build_entry_packer-core', 'cold_build_entry_packer-project', 'cold_build_entry_packer-flat-v1', 'cold_build_entry_packer-v1-filter', 'cold_source_bootstrap_entry-core', 'cold_source_bootstrap_entry-project', 'cold_source_bootstrap_entry-flat-cold-bulk-word', 'cold_source_bootstrap_entry_packer-core', 'cold_source_bootstrap_entry_packer-project', 'cold_source_bootstrap_entry_packer-flat-v1', 'cold_source_bootstrap_entry_packer-v1-filter')
EXPECTED_PRODUCTS = ('hia-source-contract', 'tmp-build-entry-packer', 'tmp-build-entry-policy', 'tmp-cold-sha256-flat', 'tmp-source-bootstrap-entry-packer', 'tmp-source-bootstrap-entry-policy')
if not (type(HEAD) is str and re.fullmatch('[0-9a-f]{40}', HEAD)
        and type(TREE) is str and re.fullmatch('[0-9a-f]{40}', TREE)
        and type(SOURCE_COUNT) is int and SOURCE_COUNT > 0
        and type(SOURCE_BYTES) is int and SOURCE_BYTES > 0):
    raise ValueError('final exact joint 1919 source is unbound; no product may run')
if OUT.exists() or TMP.exists():
    raise ValueError('unique preparation evidence and temporary directories must be absent')
os.umask(0o022)
OUT.mkdir(mode=0o700, parents=True)
TMP.mkdir(mode=0o700)
SUPPLIER.mkdir(mode=0o700)
os.environ['TMPDIR'] = str(TMP)
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
os.environ['PYTHONNOUSERSITE'] = '1'
sys.dont_write_bytecode = True
(OUT / 'DRIVER.py').write_bytes(Path(__file__).read_bytes())
started = time.monotonic()
env = dict(os.environ)
env.pop('HIA_ARTIFACT_TOKEN', None)
env.pop('GITHUB_TOKEN', None)
env.pop('GH_TOKEN', None)
for key in ('PYTHONPATH', 'PYTHONHOME', 'GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE',
            'GIT_OBJECT_DIRECTORY', 'GIT_ALTERNATE_OBJECT_DIRECTORIES'):
    env.pop(key, None)
env.update(PYTHONDONTWRITEBYTECODE='1', GIT_OPTIONAL_LOCKS='0', GIT_NO_LAZY_FETCH='1',
           GIT_TERMINAL_PROMPT='0', GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL='/dev/null',
           TMPDIR=str(TMP))


report = {'schema': 'hepta.audit.private-header-core-pipeline-fresh-preseed-normal.v1',
    'status': 'RUNNING', 'source': str(SOURCE), 'source_head': HEAD, 'before_source_tree': TREE,
    'ndu_construction_profile': PROFILE, 'source_phase_recipe_profile': SOURCE_PHASE_PROFILE,
    'qualification_factory_profile': FACTORY_PROFILE, 'reference_vm_profile': REFERENCE_VM_PROFILE,
    'source_control_tests_reexecuted': False,
    'fresh_preseed_attempted': False, 'fresh_preseed_passed': False,
    'native_preparation_attempted': False, 'prior_preseed_execution_reused': False,
    'core_component_profile': CORE_COMPONENT_PROFILE, 'core_pipeline_profile': CORE_PIPELINE_PROFILE,
    'private_header_profile': PRIVATE_HEADER_PROFILE,
    'old_physical_identity_reused': False,
    'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
    'prior_qualification_transferred': False, 'calls': [],
    'limits': {'original_native_preseed_invocation_seconds': 30, 'original_module_seconds': 120,
               'original_contract_producer_seconds': 30, 'outer_preseed_seconds': 600,
               'outer_preparation_seconds': 600, 'term_wait_seconds': 3, 'kill_wait_seconds': 3}}
before = None
runner_before = None
captured = {}
source_physical_before = {}
allowed = set()
authority_raw = None
fresh_seed = None

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def git_at(directory, *args, data=None, timeout=30):
    result = subprocess.run(['/usr/bin/git', '--no-replace-objects', '-C', str(directory), *args],
        input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, timeout=timeout)
    assert result.returncode == 0, (args, result.stderr.decode(errors='replace'))
    return result.stdout


def git(*args, **kwargs):
    return git_at(SOURCE, *args, **kwargs)


def save():
    (OUT / 'RESULT.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')


def state(directory):
    return {'head': git_at(directory, 'rev-parse', 'HEAD').decode().strip(),
            'head_tree': git_at(directory, 'rev-parse', 'HEAD^{tree}').decode().strip(),
            'index': pin(git_at(directory, 'ls-files', '--stage', '-z')),
            'status': git_at(directory, 'status', '--porcelain=v1').decode()}


def stamp(value):
    return (value.st_dev, value.st_ino, value.st_size, value.st_mtime_ns,
            value.st_ctime_ns, value.st_mode, value.st_nlink)


def ordinary(path):
    path = Path(path)
    assert path.is_absolute() and not any(p.is_symlink() for p in (path, *path.parents)), path
    first = path.lstat()
    assert stat.S_ISREG(first.st_mode) and first.st_nlink == 1, path
    raw = path.read_bytes()
    last = path.lstat()
    assert stamp(first) == stamp(last) and len(raw) == last.st_size, path
    return raw, last


def capture(label, original):
    rows, errors, physical = [], [], {}
    for entry in git('ls-tree', '-r', '-z', '--full-tree', TREE).split(b'\0'):
        if not entry:
            continue
        metadata, name = entry.split(b'\t', 1)
        mode, kind, expected = metadata.decode().split()
        relative = Path(name.decode())
        assert kind == 'blob' and mode in ('100644', '100755')
        assert not relative.is_absolute() and '..' not in relative.parts
        row = {'path': relative.as_posix(), 'mode': mode}
        try:
            raw, info = ordinary(SOURCE / relative)
            assert stat.S_IMODE(info.st_mode) == (0o755 if mode == '100755' else 0o644), relative
            actual = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
            assert not original or actual == expected, relative
            if not original and row['path'] in NORMAL_SAME_BYTES_WRITES:
                assert actual == expected, ('normal same-bytes writer changed content', relative)
            row.update(git_blob=actual, **pin(raw))
            physical[row['path']] = stamp(info)
        except BaseException as error:
            row['error'] = type(error).__name__ + ': ' + str(error)
            errors.append({'path': relative.as_posix(), 'error': row['error']})
        rows.append(row)
    rows.sort(key=lambda row: row['path'])
    assert len(rows) == SOURCE_COUNT
    unknown = [raw.decode() for raw in git('ls-files', '--others', '-z').split(b'\0') if raw]
    raw = (json.dumps(rows, sort_keys=True, indent=2) + '\n').encode()
    (OUT / (label + '.json.gz')).write_bytes(gzip.compress(raw, mtime=0))
    physical_raw = canonical(physical)
    physical_packed = gzip.compress(physical_raw, mtime=0)
    physical_name = label + '_PHYSICAL.json.gz'
    with (OUT / physical_name).open('xb') as stream:
        stream.write(physical_packed)
    physical_changes = []
    if original:
        assert not source_physical_before
        source_physical_before.update(physical)
    else:
        if set(physical) != set(source_physical_before):
            errors.append({'path': None, 'error': 'complete physical source inventory differs'})
        for name, actual in sorted(physical.items()):
            previous = source_physical_before.get(name)
            if actual != previous:
                same_bytes_rewrite = (name in NORMAL_SAME_BYTES_WRITES and previous is not None
                    and all(actual[i] == previous[i] for i in (0, 1, 2, 5, 6)))
                physical_changes.append({'path': name, 'before': previous, 'after': actual,
                    'declared_output_domain': name in allowed,
                    'declared_same_bytes_write_domain': name in NORMAL_SAME_BYTES_WRITES,
                    'same_bytes_metadata_change_admitted': same_bytes_rewrite})
                if name not in allowed and not same_bytes_rewrite:
                    errors.append({'path': name, 'error': 'source physical identity changed outside normal output domain'})
    record = {'path': label + '.json.gz', 'files': len(rows), 'errors': errors,
              'unknown': unknown, 'source_bytes': sum(row.get('bytes', 0) for row in rows), **pin(raw),
              'physical_source': {'path': physical_name, 'files': len(physical), **pin(physical_raw),
                                  'compressed': pin(physical_packed), 'changes': physical_changes,
                                  'fields': ['dev', 'ino', 'bytes', 'mtime_ns', 'ctime_ns', 'mode', 'nlink']}}
    if original:
        assert not errors and not unknown and record['source_bytes'] == SOURCE_BYTES
    return rows, record


def retain(path, expected=None, *, identity=True):
    raw, info = ordinary(path)
    if expected is not None:
        assert pin(raw) == {key: expected[key] for key in ('bytes', 'sha256')}, path
    value = {'pin': pin(raw), 'stamp': stamp(info), 'physical_identity_required': identity}
    if str(path) in captured:
        assert value == captured[str(path)], path
    captured[str(path)] = value
    return raw


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def blob(raw, kind='blob'):
    return hashlib.sha1(kind.encode() + b' ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def runner_snapshot(label):
    head = git_at(AUDIT, "rev-parse", "HEAD").decode().strip()
    require(re.fullmatch(r"[0-9a-f]{40}", head) is not None
            and head == os.environ.get("GITHUB_SHA"), "runner HEAD differs from the triggering commit")
    commit = git_at(AUDIT, "cat-file", "commit", head)
    require(blob(commit, "commit") == head, "runner commit bytes differ")
    rows = {}
    for entry in git_at(AUDIT, "ls-tree", "-r", "-z", "--full-tree", "HEAD").split(b"\0"):
        if not entry:
            continue
        metadata, path = entry.split(b"\t", 1)
        mode, kind, expected = metadata.decode().split()
        name = path.decode()
        require(name in RUNNER_FILES and mode == "100644" and kind == "blob",
                "runner tree has an extra workflow or source file")
        raw, info = ordinary(AUDIT / name)
        require(stat.S_IMODE(info.st_mode) == 0o644 and blob(raw) == expected,
                "runner file mode or complete Git bytes differ")
        rows[name] = {**pin(raw), "git_blob": expected, "git_mode": mode}
        if label == "RUNNER_BEFORE":
            target = OUT / "runner" / name
            target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            target.write_bytes(raw)
    require(set(rows) == set(RUNNER_FILES), "runner tree is not the exact two-file runner")
    require(git_at(AUDIT, "status", "--porcelain=v1") == b""
            and git_at(AUDIT, "ls-files", "--others", "-z") == b"", "runner checkout is dirty")
    value = {"head": head, "tree": git_at(AUDIT, "rev-parse", "HEAD^{tree}").decode().strip(),
             "commit": pin(commit), "files": rows,
             "index": pin(git_at(AUDIT, "ls-files", "--stage", "-z"))}
    (OUT / (label + ".json")).write_bytes(canonical(value))
    return value


def setup_runner():
    require(sys.platform == "linux" and sys.version_info[:2] == (3, 12) and platform.machine() == "x86_64",
            "this source observation requires the declared Linux CPython 3.12 runner")
    require(os.environ.get("GITHUB_ACTIONS") == "true"
            and os.environ.get("GITHUB_EVENT_NAME") == "push"
            and os.environ.get("GITHUB_REF") == "refs/heads/" + RUNNER_BRANCH
            and os.environ.get("GITHUB_RUN_ATTEMPT") == "1",
            "not the first push attempt on the dedicated runner branch")
    require(not SOURCE.is_relative_to(AUDIT) and not AUDIT.is_relative_to(SOURCE)
            and not OUT.is_relative_to(SOURCE) and not TMP.is_relative_to(SOURCE)
            and not OUT.is_relative_to(AUDIT) and not TMP.is_relative_to(AUDIT),
            "runner, product and writable evidence must be separate")
    require(Path(__file__).absolute() == AUDIT / "observe_native_prepare.py",
            "observer was not loaded from the runner checkout")
    available = sorted(os.sched_getaffinity(0))
    require(bool(available), "runner has no allowed CPU")
    selected_cpu = available[0]
    os.sched_setaffinity(0, {selected_cpu})
    require(os.sched_getaffinity(0) == {selected_cpu}, "actual single-CPU affinity was not applied")
    original_nice = os.getpriority(os.PRIO_PROCESS, 0)
    if original_nice < 10:
        os.nice(10 - original_nice)
    report["environment"] = {
        "provider": "GitHub Actions",
        "runner_os": os.environ.get("RUNNER_OS"),
        "runner_arch": os.environ.get("RUNNER_ARCH"),
        "image_os": os.environ.get("ImageOS"),
        "image_version": os.environ.get("ImageVersion"),
        "run_id": os.environ.get("GITHUB_RUN_ID"),
        "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
        "repository": os.environ.get("GITHUB_REPOSITORY"),
        "trigger_head": os.environ.get("GITHUB_SHA"),
        "python": sys.version,
        "executable": sys.executable,
        "platform": platform.platform(),
        "cpu_affinity_before": available,
        "cpu_affinity_actual": sorted(os.sched_getaffinity(0)),
        "selected_cpu": selected_cpu,
        "logical_cpus": os.cpu_count(),
        "nice_before": original_nice,
        "nice_actual": os.getpriority(os.PRIO_PROCESS, 0),
        "cpu_quota_changed": False,
        "new_memory_limit": None,
        "dependencies": sorted(
            ({"name": item.metadata["Name"], "version": item.version}
             for item in importlib.metadata.distributions()),
            key=lambda item: (item["name"].lower(), item["version"])),
    }
    for name, version in (("jsonschema", "4.26.0"), ("setuptools", "78.1.1"),
                          ("z3-solver", "4.15.4.0")):
        require(importlib.metadata.version(name) == version, "declared dependency version differs: " + name)









def physical_source_snapshot(label, source_rows):
    physical = {}
    for row in source_rows:
        raw, info = ordinary(SOURCE / row['path'])
        require(pin(raw) == {key: row[key] for key in ('bytes', 'sha256')}
                and blob(raw) == row['git_blob'], 'source changed before preseed: ' + row['path'])
        physical[row['path']] = stamp(info)
    data = canonical(physical)
    packed = gzip.compress(data, mtime=0)
    target = OUT / (label + '.json.gz')
    with target.open('xb') as stream:
        stream.write(packed)
    return {'path': str(target), 'files': len(physical), **pin(data),
            'compressed': pin(packed)}

def download_bound_zip(label, declaration, names):
    require(type(declaration) is dict and set(declaration) == {
        'commit', 'path', 'bytes', 'sha256', 'git_blob'}, label + ' transport is UNBOUND')
    require(re.fullmatch(r'[0-9a-f]{40}', declaration['commit']) is not None,
            label + ' transport commit is not fixed')
    path = declaration['path']
    require(type(path) is str and not Path(path).is_absolute()
            and all(part not in ('', '.', '..') for part in path.split('/')),
            label + ' public path is unsafe')
    require(type(declaration['bytes']) is int and 0 < declaration['bytes'] <= 16 * 1024 * 1024,
            label + ' ZIP is outside its bound')
    url = ('https://raw.githubusercontent.com/TrillionniumFoundation/Hepta/' +
           declaration['commit'] + '/' + path)
    with urllib.request.urlopen(urllib.request.Request(url, headers={
            'User-Agent': 'Hepta-fixed-preseed-input-reader'}), timeout=30) as response:
        raw = response.read(declaration['bytes'] + 1)
    require(pin(raw) == {key: declaration[key] for key in ('bytes', 'sha256')}
            and blob(raw) == declaration['git_blob'], label + ' transport bytes differ')
    archive_path = SUPPLIER / (label + '.zip')
    with archive_path.open('xb') as stream:
        stream.write(raw)
    retain(archive_path, declaration)
    root = SUPPLIER / label
    root.mkdir(mode=0o700)
    members = {}
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        infos = archive.infolist()
        require(len(infos) == len(names) and {item.filename for item in infos} == set(names),
                label + ' transport member inventory differs')
        require(sum(item.file_size for item in infos) <= 32 * 1024 * 1024,
                label + ' expanded transport exceeds its bound')
        for item in infos:
            name = item.filename
            require(not item.is_dir() and not item.flag_bits & 1
                    and ((item.external_attr >> 16) & 0o170000) in (0, stat.S_IFREG),
                    label + ' transport contains a nonregular member')
            value = archive.read(item)
            require(len(value) == item.file_size
                    and binascii.crc32(value) & 0xffffffff == item.CRC,
                    label + ' member CRC or length differs')
            target = root / name
            target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with target.open('xb') as stream:
                stream.write(value)
            os.chmod(target, 0o500 if label == 'original-roots' and name != 'original-roots.json' else 0o400)
            retain(target, pin(value))
            members[name] = {**pin(value), 'git_blob': blob(value)}
    report.setdefault('transport_inputs', {})[label] = {
        'archive': dict(declaration), 'members': members,
        'old_execution_reused': False, 'new_physical_custody': True}
    return root

def project_original_roots():
    names = tuple(row['name'] for row in ROOT_ROWS) + ('original-roots.json',)
    root = download_bound_zip('original-roots', BOUND_INPUTS['root_transport'], names)
    raw = ordinary(root / 'original-roots.json')[0]
    require(pin(raw) == {key: ROOT_RECEIPT_PIN[key] for key in ('bytes', 'sha256')}
            and blob(raw) == ROOT_RECEIPT_PIN['git_blob'], 'complete original root receipt differs')
    original = json.loads(raw)
    require(original['schema'] == 'hepta.hia.native-cold-bootstrap-inputs.v1'
            and original['historical_qualification_reused'] is False
            and [{key: row[key] for key in ('name', 'bytes', 'sha256')}
                 for row in original['bootstrap']] == ROOT_ROWS,
            'fixed original seven root declarations differ')
    require(canonical(original) == raw, 'original root receipt serialization differs')
    selected = deepcopy(original)
    for actual, wanted in zip(selected['bootstrap'], ROOT_ROWS):
        target = root / wanted['name']
        retain(target, wanted)
        actual['path'] = str(target)
    inverse = deepcopy(selected)
    for actual, prior in zip(inverse['bootstrap'], original['bootstrap']):
        actual['path'] = prior['path']
    require(canonical(inverse) == raw, 'seven root locator projection is not completely reversible')
    projected_raw = canonical(selected)
    target = SUPPLIER / 'root-transport-locators.json'
    with target.open('xb') as stream:
        stream.write(projected_raw)
    os.chmod(target, 0o400)
    retain(target, pin(projected_raw))
    report['initial_root_transport'] = {
        'original': {'path': str(root / 'original-roots.json'), **ROOT_RECEIPT_PIN},
        'projected': {'path': str(target), **pin(projected_raw), 'git_blob': blob(projected_raw)},
        'path_fields_changed': 7, 'all_non_path_fields_unchanged': True,
        'complete_inverse_matches_original': True, 'old_qualification_reused': False}
    return target

def validate_fresh_preseed():
    raw = ordinary(PRESEED / 'report.json')[0]
    value = json.loads(raw)
    require(value['schema'] == 'hepta.hia.current-independent-entry-tools.v1'
            and value['passed'] is True and value['source'] == str(SOURCE)
            and value['current_source_pins_preserved'] is True,
            'fresh original preseed did not complete')
    require(all(value[name] is False for name in (
        'whole_cold_qualified', 'whole_native_delivery_qualified',
        'target_or_successor_compiler_used', 'historical_qualification_reused')),
        'fresh preseed has an expanded qualification claim')
    require(value['sources'] == EXPECTED_SEED_SOURCES, 'fresh preseed complete 16 input sources differ')
    require(tuple(row['label'] for row in value['invocations']) == EXPECTED_SEED_CALLS,
            'fresh original 61 invocation inventory differs')
    require(tuple(sorted(value['products'])) == EXPECTED_PRODUCTS,
            'fresh original six inventory products differ')
    require(value['driver']['path'] == str(SOURCE / 'tools/hia_native_cold_preseed.py')
            and pin(ordinary(SOURCE / 'tools/hia_native_cold_preseed.py')[0])
            == {key: value['driver'][key] for key in ('bytes', 'sha256')},
            'fresh preseed author does not belong to actual source')
    require(value['initial_root_receipt']['path'] == str(SUPPLIER / 'root-transport-locators.json')
            and pin(ordinary(SUPPLIER / 'root-transport-locators.json')[0])
            == {key: value['initial_root_receipt'][key] for key in ('bytes', 'sha256')},
            'fresh preseed did not consume the original-root locator manifest')
    require([{key: row[key] for key in ('name', 'bytes', 'sha256')}
             for row in value['historical_bootstrap_inputs']] == ROOT_ROWS,
            'fresh preseed replaced an original root')
    require([row['name'] for row in value['initial_roots']] == [row['name'] for row in ROOT_ROWS],
            'fresh current-root inventory or order differs')
    current_roots = {row['name']: row for row in value['initial_roots']}
    for original in ROOT_ROWS:
        if original['name'] not in ('hia-cold-qualification-driver', 'hia-cold-process-owner'):
            require({key: current_roots[original['name']][key] for key in ('name', 'bytes', 'sha256')}
                    == original, 'one of the five unchanged roots differs')
    for name, expected in value['sources'].items():
        retain(SOURCE / name, expected, identity=False)
    for number, call in enumerate(value['invocations']):
        require(call['returncode'] == 0, 'fresh native preseed invocation failed')
        prefix = PRESEED / 'calls' / ('%03d-' % number + call['label'])
        for suffix, field in (('.stdin.bin', 'input'), ('.stdout.bin', 'stdout'), ('.stderr.bin', 'stderr')):
            retain(prefix.with_suffix(suffix), call[field])
        require(call['stderr'] == pin(b''), 'fresh native preseed emitted stderr')
        executable = Path(call['executable'])
        require(executable.is_relative_to(PRESEED), 'fresh preseed invoked an external executable')
        retain(executable, call['executable_pin'])
    for row in value['historical_bootstrap_inputs'] + value['initial_roots']:
        path = Path(row['path'])
        require(path.is_relative_to(PRESEED), 'fresh preseed root escaped its output')
        retain(path, row)
    for name, row in value['products'].items():
        path = Path(row['path'])
        require(path == PRESEED / 'products' / name, 'fresh preseed product locator differs')
        retain(path, row)
    derivation = value['current_root_derivations']['hia-cold-qualification-driver']
    require(derivation['source_path'] == 'examples/hia_bootstrap/cold_qualification_driver.hepta'
            and derivation['source'] == EXPECTED_SEED_SOURCES[derivation['source_path']]
            and derivation['independent_complete_byte_comparison'] is True
            and derivation['whole_cold_qualification_claimed'] is False,
            'fresh qualification driver construction or full comparison differs')
    require(derivation['product'] == {key: current_roots['hia-cold-qualification-driver'][key]
                                    for key in ('bytes', 'sha256')},
            'fresh driver derivation does not bind the actual current root')
    require(pin(ordinary(SOURCE / 'tools/generate_hia_cold_qualification_driver.py')[0])
            == {key: derivation['independent_reference_author'][key] for key in ('bytes', 'sha256')},
            'fresh driver comparison used a different current author')
    owner_derivation = value['current_root_derivations']['hia-cold-process-owner']
    require(owner_derivation['schema'] == 'hepta.hia.current-owner-root-derivation.v1'
            and owner_derivation['helper_source_head'] == HEAD
            and owner_derivation['native_profile'] == 'v1'
            and owner_derivation['whole_cold_qualification_claimed'] is False
            and all(owner_derivation[name] is True for name in (
                'historical_complete_byte_comparison', 'independent_complete_byte_comparison',
                'native_stdout_selected', 'policy_source_generation_equal', 'unchanged_packer_source'))
            and owner_derivation['product'] == {key: current_roots['hia-cold-process-owner'][key]
                                               for key in ('bytes', 'sha256')},
            'fresh owner construction or complete comparison differs')
    for name, expected in owner_derivation['authoring_inputs'].items():
        retain(SOURCE / name, expected, identity=False)
    retain(PRESEED / 'report.json', pin(raw))
    report['fresh_preseed'] = {'path': str(PRESEED / 'report.json'), **pin(raw),
        'invocations': 61, 'sources': 16, 'inventory_products': 6,
        'initial_roots': 7, 'current_root_derivations': value['current_root_derivations'],
        'whole_cold_qualified': False, 'prior_execution_reused': False}
    report['fresh_preseed_passed'] = True
    return value

def run_fresh_preseed(root_receipt):
    OUT = globals()['OUT'] / 'preseed-owner'
    OUT.mkdir(mode=0o700)
    report['fresh_preseed_attempted'] = True
    save()
    argv = [sys.executable, '-B', '-m', 'tools.hia_native_cold_preseed',
            '--source', str(SOURCE), '--output', str(PRESEED),
            '--root-receipt', str(root_receipt)]
    begin, timed = time.monotonic(), False
    with (OUT / 'stdout').open('xb') as stdout, (OUT / 'stderr').open('xb') as stderr:
        child = subprocess.Popen(argv, cwd=SOURCE, env=env, stdin=subprocess.DEVNULL,
            stdout=stdout, stderr=stderr, start_new_session=True)
        try:
            code = child.wait(timeout=600)
        except subprocess.TimeoutExpired:
            timed = True
            os.killpg(child.pid, signal.SIGTERM)
            try:
                code = child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                os.killpg(child.pid, signal.SIGKILL)
                code = child.wait(timeout=3)
    try:
        os.killpg(child.pid, 0)
        absent = False
    except ProcessLookupError:
        absent = True
    try:
        waitpid = os.waitpid(-1, os.WNOHANG)
        echild = False
    except ChildProcessError:
        waitpid, echild = None, True
    report['calls'].append({'argv': argv, 'returncode': code, 'timed_out': timed,
        'wall_seconds': time.monotonic() - begin, 'leader_reaped': child.returncode is not None,
        'process_group_absent': absent, 'echild': echild, 'waitpid': waitpid,
        'stdout': pin((OUT / 'stdout').read_bytes()), 'stderr': pin((OUT / 'stderr').read_bytes())})
    save()
    assert code == 0 and not timed and absent and echild


try:
    setup_runner()
    runner_before = runner_snapshot('RUNNER_BEFORE')
    report['runner_before'] = runner_before
    own_raw = ordinary(AUDIT / 'observe_native_prepare.py')[0]
    marker = b'    begin, timed = time.monotonic(), False\n'
    starts = [match.start() for match in re.finditer(re.escape(marker), own_raw)]
    require(len(starts) == 2 and all(pin(own_raw[at:at + 1347]) == {
        key: PREPARATION_OWNER_PIN[key] for key in ('bytes', 'sha256')} for at in starts),
        'the original two 600+3+3 process owner blocks differ')
    report['original_preseed_and_preparation_owner'] = PREPARATION_OWNER_PIN
    report['state_before'] = state(SOURCE)
    require(report['state_before']['head'] == HEAD and report['state_before']['head_tree'] == TREE
            and report['state_before']['status'] == '', 'actual source Git state differs')
    before, report['source_before'] = capture('SOURCE_BEFORE', True)
    authority_raw = ordinary(SOURCE / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json')[0]
    require(pin(authority_raw) == NATIVE_AUTHORITY_PIN,
        'actual normal-author authority bytes differ')
    authority = json.loads(authority_raw)
    require(set(authority) == {'paths', 'schema'} and len(authority['paths']) == NATIVE_AUTHORITY_COUNT
            and authority['paths'] == sorted(set(authority['paths'])), 'authority domain differs')
    allowed = set(authority['paths']) | {
        'examples/hia_bootstrap/cold_build_plans/build-plan.json',
        'examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json',
        'examples/hia_bootstrap/cold_plans/reference-core.json',
        'examples/hia_bootstrap/cold_plans/reference-exports.json',
        'examples/hia_bootstrap/cold_plans/original-exports.json',
        'examples/hia_bootstrap/cold_plans/modified-exports.json',
        'examples/hia_bootstrap/cold_report_admit.hepta'}
    require(not NORMAL_SAME_BYTES_WRITES.intersection(allowed),
            'same-bytes writers must remain outside the content-output domain')
    for name, expected in SAME_BYTES_WRITE_AUTHOR_PINS.items():
        retain(SOURCE / name, expected)
    report['same_bytes_writer_domain'] = {
        'paths': sorted(NORMAL_SAME_BYTES_WRITES), 'authors': SAME_BYTES_WRITE_AUTHOR_PINS,
        'allowed_changed_stat_fields': ['mtime_ns', 'ctime_ns'],
        'whole_current_bytes_required_unchanged': True,
        'previous_1918_outer_failure_reclassified': False}
    report['authority_before'] = {'path': 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json',
                                  'paths': NATIVE_AUTHORITY_COUNT, **pin(authority_raw)}
    root_receipt = project_original_roots()
    report['preseed_source_physical_before'] = physical_source_snapshot('PRESEED_PHYSICAL_BEFORE', before)
    first_error = None
    preseed_after_error = None
    try:
        run_fresh_preseed(root_receipt)
        fresh_seed = validate_fresh_preseed()
    except BaseException:
        first_error = sys.exc_info()
    finally:
        try:
            if (PRESEED / 'report.json').is_file():
                partial_raw = ordinary(PRESEED / 'report.json')[0]
                report['original_preseed_terminal_report'] = {
                    'path': str(PRESEED / 'report.json'), **pin(partial_raw)}
        except BaseException:
            preseed_after_error = sys.exc_info()
            report['preseed_report_read_error'] = traceback.format_exc()
        try:
            preseed_after, report['preseed_source_after'] = capture('PRESEED_SOURCE_AFTER', False)
            require(preseed_after == before and state(SOURCE) == report['state_before'],
                    'preseed changed current source bytes or Git state')
            report['preseed_source_physical_after'] = physical_source_snapshot(
                'PRESEED_PHYSICAL_AFTER', preseed_after)
            first_physical = report['preseed_source_physical_before']
            final_physical = report['preseed_source_physical_after']
            require({k: v for k, v in first_physical.items() if k != 'path'} ==
                    {k: v for k, v in final_physical.items() if k != 'path'},
                    'preseed changed actual source physical identity')
            report['preseed_source_unchanged'] = True
        except BaseException:
            if preseed_after_error is None:
                preseed_after_error = sys.exc_info()
            report['preseed_source_after_error'] = traceback.format_exc()
            report['preseed_source_unchanged'] = False
    if first_error is not None:
        raise first_error[1].with_traceback(first_error[2])
    if preseed_after_error is not None:
        raise preseed_after_error[1].with_traceback(preseed_after_error[2])
    report['native_preparation_attempted'] = True
    save()
    argv = [sys.executable, '-B', '-m', 'tools.hia_private_header_core_pipeline_native_prepare',
        '--source', str(SOURCE), '--base', HEAD, '--preseed', str(PRESEED),
        '--output', str(PREPARATION), '--ndu-profile', PROFILE,
        '--source-phase-profile', SOURCE_PHASE_PROFILE,
        '--qualification-factory-profile', FACTORY_PROFILE,
        '--reference-vm-profile', REFERENCE_VM_PROFILE,
        '--core-components-profile', CORE_COMPONENT_PROFILE,
        '--core-pipeline-profile', CORE_PIPELINE_PROFILE,
        '--private-header-profile', PRIVATE_HEADER_PROFILE]
    begin, timed = time.monotonic(), False
    with (OUT / 'stdout').open('xb') as stdout, (OUT / 'stderr').open('xb') as stderr:
        child = subprocess.Popen(argv, cwd=SOURCE, env=env, stdin=subprocess.DEVNULL,
            stdout=stdout, stderr=stderr, start_new_session=True)
        try:
            code = child.wait(timeout=600)
        except subprocess.TimeoutExpired:
            timed = True
            os.killpg(child.pid, signal.SIGTERM)
            try:
                code = child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                os.killpg(child.pid, signal.SIGKILL)
                code = child.wait(timeout=3)
    try:
        os.killpg(child.pid, 0)
        absent = False
    except ProcessLookupError:
        absent = True
    try:
        waitpid = os.waitpid(-1, os.WNOHANG)
        echild = False
    except ChildProcessError:
        waitpid, echild = None, True
    report['calls'].append({'argv': argv, 'returncode': code, 'timed_out': timed,
        'wall_seconds': time.monotonic() - begin, 'leader_reaped': child.returncode is not None,
        'process_group_absent': absent, 'echild': echild, 'waitpid': waitpid,
        'stdout': pin((OUT / 'stdout').read_bytes()), 'stderr': pin((OUT / 'stderr').read_bytes())})
    save()
    assert code == 0 and not timed and absent and echild
    raw = (PREPARATION / 'report.json').read_bytes()
    body = json.loads(raw)
    assert body['passed'] and body['source'] == str(SOURCE) and body['base_commit'] == HEAD
    assert body['ndu_construction_profile'] == PROFILE
    assert body['source_phase_recipe_profile'] == SOURCE_PHASE_PROFILE
    assert body['qualification_factory_profile'] == FACTORY_PROFILE
    assert body['reference_vm_profile'] == REFERENCE_VM_PROFILE
    assert body['core_component_profile'] == CORE_COMPONENT_PROFILE
    assert body['core_pipeline_profile'] == CORE_PIPELINE_PROFILE
    assert body['private_header_profile'] == PRIVATE_HEADER_PROFILE
    assert tuple(row['label'] for row in body['calls']) == EXPECTED_CALL_LABELS
    assert body['native_producer'] == fresh_seed['products']['hia-source-contract']
    assert body['source_count'] == NATIVE_AUTHORITY_COUNT and body['phase_count'] == 60 and body['plan_regeneration_twice_exact']
    require(body['changed_sources'] == [] and body['changed_development_artifacts'] == [],
            'same-HEAD construction preparation changed a native or development input')
    assert not body['whole_cold_qualified'] and not body['whole_native_delivery_qualified']
    assert not body['target_or_successor_compiler_used']
    assert all(row['returncode'] == 0 and row['process_ownership']['preparation_completed']
        and not row['process_ownership'].get('timed_out', False) for row in body['calls'])
    assert pin((SOURCE / 'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()) == body['native_contract']
    report['preparation_report'] = {'path': str(PREPARATION / 'report.json'), **pin(raw)}
    report['native_contract'] = body['native_contract']
    report['native_source_count'] = body['source_count']
    report['normal_preparation_calls'] = len(body['calls'])
    report['native_contract_generated'] = True
    report['status'] = 'PASS'
except BaseException:
    report['status'] = 'FAIL'
    report['error'] = traceback.format_exc()
    traceback.print_exc()
finally:
    post_errors = []
    report['source_modified'] = None
    changes = []
    if before is not None:
        try:
            after, report['source_after'] = capture('SOURCE_AFTER', False)
            assert [row['path'] for row in before] == [row['path'] for row in after]
            changes = [{'path': a['path'], 'before': b, 'after': a}
                       for b, a in zip(before, after) if 'error' not in a and a != b]
            report['changed_sources'] = changes
            for change in changes:
                value = change['after']
                raw = ordinary(SOURCE / value['path'])[0]
                assert pin(raw) == {key: value[key] for key in ('bytes', 'sha256')}
                target = OUT / 'generated' / value['path']
                target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                with target.open('xb') as stream:
                    stream.write(raw)
                os.chmod(target, 0o755 if value['mode'] == '100755' else 0o644)
            report['changed_source_bytes_preserved'] = len(changes)
            after_errors = report['source_after']['errors']
            unknown = report['source_after']['unknown']
            if changes or unknown:
                report['source_modified'] = True
            report['state_after'] = state(SOURCE)
            report['head_index_unchanged'] = all(report['state_before'][key] == report['state_after'][key]
                                                for key in ('head', 'head_tree', 'index'))
            report['source_modified'] = (True if changes or unknown or not report['head_index_unchanged']
                                          else None if after_errors else False)
            report['all_changes_within_original_native_prepare_outputs'] = all(
                row['path'] in allowed for row in changes)
            report['authority_unchanged'] = ordinary(SOURCE / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json')[0] == authority_raw
            assert not after_errors and not unknown
            assert report['all_changes_within_original_native_prepare_outputs']
            assert report['head_index_unchanged'] and report['authority_unchanged']
        except BaseException as error:
            post_errors.append({'phase': 'complete-source-after', 'error': repr(error)})
    captured_after = {}
    for path, expected in captured.items():
        try:
            raw, info = ordinary(Path(path))
            actual = {'pin': pin(raw), 'stamp': stamp(info),
                      'physical_identity_required': expected['physical_identity_required']}
            captured_after[path] = actual
            assert actual['pin'] == expected['pin'], path
            assert not expected['physical_identity_required'] or actual['stamp'] == expected['stamp'], path
        except BaseException as error:
            post_errors.append({'phase': 'captured-input-after', 'path': path, 'error': repr(error)})
    report['captured_inputs_before'] = captured
    report['captured_inputs_after'] = captured_after
    report['all_captured_inputs_attempted'] = True
    report['preseed_unchanged'] = (None if str(PRESEED / 'report.json') not in captured else
        not any(row['phase'] == 'captured-input-after' for row in post_errors))
    if runner_before is not None:
        try:
            report['runner_after'] = runner_snapshot('RUNNER_AFTER')
            report['runner_unchanged'] = report['runner_after'] == runner_before
            assert report['runner_unchanged']
        except BaseException as error:
            post_errors.append({'phase': 'runner-after', 'error': repr(error)})
    if (PREPARATION / 'report.json').is_file():
        try:
            raw = ordinary(PREPARATION / 'report.json')[0]
            report['preparation_report'] = {'path': str(PREPARATION / 'report.json'), **pin(raw)}
            report['inner_preparation_passed'] = json.loads(raw)['passed']
        except BaseException as error:
            post_errors.append({'phase': 'original-inner-report', 'error': repr(error)})
    if report['status'] == 'PASS' and not post_errors:
        try:
            env['GIT_INDEX_FILE'] = str(OUT / 'prepared.index')
            git('read-tree', TREE)
            for row in changes:
                value = row['after']
                actual_blob = git('hash-object', '-w', '--', value['path']).decode().strip()
                assert actual_blob == value['git_blob']
                git('update-index', '--add', '--cacheinfo', value['mode'], actual_blob, value['path'])
            report['prepared_tree'] = git('write-tree').decode().strip()
        except BaseException as error:
            post_errors.append({'phase': 'prepared-tree', 'error': repr(error)})
        finally:
            env.pop('GIT_INDEX_FILE', None)
    if post_errors:
        report['status'] = 'FAIL'
    report['postflight_errors'] = post_errors
    report['wall_seconds'] = time.monotonic() - started
    save()
    print(json.dumps({key: report.get(key) for key in (
        'status', 'source_head', 'before_source_tree', 'prepared_tree', 'native_source_count',
        'normal_preparation_calls', 'wall_seconds', 'whole_cold_qualified')}, sort_keys=True), flush=True)
if report['status'] == 'PASS':
    try:
        require(report['source_modified'] is False and report['changed_sources'] == []
                and report['prepared_tree'] == TREE and report['state_after'] == report['state_before']
                and report['fresh_preseed_passed'] is True and report['preseed_source_unchanged'] is True
                and report['prior_preseed_execution_reused'] is False,
                'final same-HEAD complete source, Git or fresh-input postcondition differs')
        report['same_head_preseed_and_preparation'] = True
    except BaseException:
        report['status'] = 'FAIL'
        report['postflight_errors'].append({'phase': 'same-head-complete-source', 'error': traceback.format_exc()})
    save()
    print('FRESH_SAME_HEAD_FINAL', report['status'], flush=True)
raise SystemExit(0 if report['status'] == 'PASS' else 1)
