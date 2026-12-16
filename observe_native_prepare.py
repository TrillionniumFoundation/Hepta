"""Observe fresh native preseed and normal preparation on fixed narrow-journal source.

Both native stages execute their original modules with their original budgets.
Historical roots are transported as immutable data. Prior execution is not reused.
This observer grants no cold, ordinary release, publication or installation qualification.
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
PREPARATION = OUT / 'preparation'
# Bind these literals only to the final source and its actual source53 original.
HEAD = '1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0'
SOURCE_COUNT = 11353
SOURCE_BYTES = 722521819
TREE = 'd505ded60ec6f80c10c2bd14a02e9a897db3c640'
PROFILE = 'current-base-ndu-v1'
SOURCE_PHASE_PROFILE = 'current-source-length-frame-v1'
FACTORY_PROFILE = 'current-word-factory-v1'
REFERENCE_VM_PROFILE = 'current-guarded-word-v1'
SOURCE_CONTROL_TEST_COUNT = 72
NATIVE_AUTHORITY_PIN = {'bytes': 115076, 'sha256': 'e7f397672b56dd9a0cd5db61bad16b79954520a19ea658db20f4fdf3e77c4a38'}
NATIVE_AUTHORITY_COUNT = 1914
RUNNER_BRANCH = 'audit/hia-current-base-final-fresh-preseed-normal-38b4-v1'
RUNNER_FILES = ('.github/workflows/hia-fresh-preseed-normal.yml', 'observe_native_prepare.py')
PREPARATION_OWNER_PIN = {'bytes': 1347, 'sha256': '70e628ef528db97d34ef7b41c9d2a94870e9ac14a1b4fc31f129e6481e01a259'}
ROOT_RECEIPT_PIN = {'bytes': 2059, 'sha256': 'be2029ae3dc8301a852db910ba4ef02b0424951941fc6f2a8464c4ecb321258e',
                    'git_blob': '2254b7c3c626ee9773fbf4d17011c5b9e41787d5'}
SOURCE_CONTROL_HEAD = '2f882ba5a741d298079880c5495940ed1a1d2b58'
SOURCE_CONTROL_TREE = '50bb7ceed37bf0f0c857738dc04e3f81d9f3e18e'
SOURCE_CONTROL_RUN = 49739069073
SOURCE_CONTROL_JOB = 153223130199
SOURCE_CONTROL_FILES = (
    'RESULT.json', 'SOURCE_BEFORE.json.gz', 'SOURCE_AFTER.json.gz',
    'SOURCE_BEFORE.commit', 'SOURCE_AFTER.commit', 'RUNNER_BEFORE.json',
    'RUNNER_AFTER.json', 'HIA_NATIVE_SOURCE_AUTHORITY.json',
    'runner/observe_current1913.py', 'runner/.github/workflows/hia-current1913-source.yml',
    'stdout.bin', 'stderr.bin')
SOURCE_TEST_SELECTORS = (
    'tests.test_hia_cold_small_records', 'tests.test_hia_cold_lz_dictionary',
    'tests.test_hia_cold_journal_raw_bypass', 'tests.test_hia_cold_codec_word_reductions',
    'tests.test_hia_cold_driver_frame', 'tests.test_hia_cold_codec_loops',
    'tests.test_hia_cold_bulk_word.ColdBulkWordScopeTests.test_driver_only_put_changes_and_original_partial_trap_order_remains',
    'tests.test_hia_current_composition_ndu_profile',
    'tests.test_hia_release_build_entry_parent',
    'tests.test_hia_current_base_ndu_profile',
    'tests.test_hia_reference_word_current_cold_profile')
EXPECTED_CALL_LABELS = (
    'release-source-dependencies', 'release-stage-recipes', 'worker-native-authority',
    'source-qualification-phases', 'native-contract-producer', 'worker-native-authority-check',
    'source_release_cold_admit-check', 'cold_report_admit-check',
    'release-stage-recipes-check', 'source-qualification-phases-check', 'release-contract-check')
BOUND_INPUTS = {'root_transport': {'commit': 'a9796f70e97bf96363186886ad62233e89bb18bf', 'path': 'docs/audit/evidence/current1913-short-arguments-preseed-inputs-38b4/v1/preseed-inputs-v1/original-seven-roots-transport.zip', 'bytes': 325975, 'sha256': '4404c61a68198f65cfa3dbb43ac2fe9803a6ae912f8da635275b473e7ca4f37f', 'git_blob': '6ccdbcba26b6527c4e5d707437167e86371ee3dd'}, 'source_control': {'commit': '3c7423b5d62d972df68b04b4522d175c8d141f69', 'path': 'docs/audit/evidence/native-archive-lz-branches-38b4/final-current-source72-original-v1/ORIGINAL.zip', 'bytes': 2076134, 'sha256': 'fc16a13d33d14ceff1e3b804ede0d9f6033f022b53ccfe6cfec2bd9287c599d5', 'git_blob': 'c285cb497d9f85d8dfa0dbaea8b6e12fef174148'}}
ROOT_ROWS = [{'name': 'hia-seed-assembly', 'bytes': 2253647, 'sha256': '671a968198e651e79e87a17a1ca3cf2fddcfaaf37572666479b9057ff670968c'}, {'name': 'hia-seed-projector', 'bytes': 418284, 'sha256': 'bded06c364aa15811da6f3d005b31e06342df6261705db636692d73f41e37369'}, {'name': 'hia-seed-backend', 'bytes': 150975, 'sha256': 'd7d02d3dcd889c18e95645857df2b36871319ed11734df2ab4d9a8f42a1b66fb'}, {'name': 'hia-seed-filter-pack', 'bytes': 14373, 'sha256': 'bd9f7c5d09a044737c549f860a581bb44e9d5e007fd9dd1ce15524cafff918f0'}, {'name': 'hia-cold-qualification-driver', 'bytes': 515477, 'sha256': 'a741e4a0bc27f7f5bd4820080913f80a999957e4fa51b49df1655c26977693de'}, {'name': 'hia-independent-subprocess', 'bytes': 155730, 'sha256': '85d1e1a6b05351a4bc35ec210b69fa86d32ea7f63dfb629c477d93af606ee99b'}, {'name': 'hia-cold-process-owner', 'bytes': 169691, 'sha256': 'c1afe45376530e8a59b40164b85ee54a129d158fccf33fc45d0f7f91818d49c6'}]
EXPECTED_SEED_SOURCES = {'examples/hia_bootstrap/cold_build_entry.hepta': {'bytes': 427812, 'sha256': '8384e2d9a88958b33b4e30be36de58d81562a4843023d26a62ae65a790f3c71d'}, 'examples/hia_bootstrap/cold_build_entry_packer.hepta': {'bytes': 26815, 'sha256': '13fbecda8df44d6baa0524e7cf200ad9d3da9c481f48cbc86c6e26834d428326'}, 'examples/hia_bootstrap/cold_qualification_driver.hepta': {'bytes': 376461, 'sha256': 'cf190d253431fac254f92354d4f3389edd0a93bab93b2bf7d6105c86b7f9b40c'}, 'examples/hia_bootstrap/cold_qualification_driver_packer.hepta': {'bytes': 21675, 'sha256': 'ef03ea3c8ba5d4f2beb9140f5363b8d2f2afe94f0d943ba4eab527c4a33e741a'}, 'examples/hia_bootstrap/cold_replay_owner.hepta': {'bytes': 142391, 'sha256': '20f77455c9890c377da01ab215b11b8bfaf9e11c5f5cbacb42184f70d62ea3c4'}, 'examples/hia_bootstrap/cold_replay_owner_packer.hepta': {'bytes': 18767, 'sha256': '38042b0e5789148bd36155d59e986d6a09c5a0821b80755639b968fcb84ab4fc'}, 'examples/hia_bootstrap/cold_sha256_alias_packer.hepta': {'bytes': 9032, 'sha256': '71e4d062e30c03d436ed1b7651652331b3dc5030929d02c69caeb485623274f7'}, 'examples/hia_bootstrap/cold_sha256_nonalias_rolling.hepta': {'bytes': 57761, 'sha256': '4f357a9d36c14aad381b9b35440fae48f7f656251954d576ad4487660f0fa6a0'}, 'examples/hia_bootstrap/cold_sha256_stream.hepta': {'bytes': 73499, 'sha256': 'd2edf6e888abc06ae9dae60ee36f84772d5f9b49b52a40d0dc510265acbf955f'}, 'examples/hia_bootstrap/cold_source_bootstrap_entry.hepta': {'bytes': 433463, 'sha256': '93f60d8015e92b3b7ace51c0d3a7354b236daa77af4c54ccc8d75a0d71e00fb7'}, 'examples/hia_bootstrap/cold_source_bootstrap_entry_packer.hepta': {'bytes': 26826, 'sha256': '9f81a2b07e0aa89c9725e70eb967c7171ab26ea6e9e4d64a7882b321ec77b2a1'}, 'examples/hia_bootstrap/seed_backend_filter_packer.hepta': {'bytes': 14278, 'sha256': 'f41a8c261e8e0fee158b7c932745249f64a9190cba8f00eb2266ace0259c2633'}, 'examples/hia_bootstrap/seed_cold_bulk_word_backend.hepta': {'bytes': 177218, 'sha256': '33732eea6047b6a6289dc9d9f8cd4844036fc18206c9ae85967b50eab6e6b4f5'}, 'examples/hia_bootstrap/seed_cold_endian_shift_backend.hepta': {'bytes': 178161, 'sha256': '3779169e35d69f5a4bb081fd95b0fa9a7b539ed4e2fd850f644940cbdd46b166'}, 'examples/hia_bootstrap/seed_word_backend.hepta': {'bytes': 122554, 'sha256': 'dd4f080c48475fa10ac069b94991bf43b265a658a335039240db692c51d85329'}, 'examples/hia_bootstrap/source_contract_generate.hepta': {'bytes': 107617, 'sha256': '3e5d2eac075e0ab85ac22fa8cd1bde0c34ca9635d0cc520affe8db81504561ff'}}
EXPECTED_SEED_CALLS = ('source_contract_generate-core', 'source_contract_generate-project', 'seed_cold_bulk_word_backend-core', 'seed_cold_bulk_word_backend-project', 'seed_cold_bulk_word_backend-flat-v1', 'seed_backend_filter_packer-core', 'seed_backend_filter_packer-project', 'seed_backend_filter_packer-flat-v1', 'seed_backend_filter_packer-v1-filter', 'seed-cold-bulk-word-transport', 'source_contract_generate-flat-cold-bulk-word', 'source_contract_generate-cold-bulk-word-filter', 'cold_sha256_stream-core', 'cold_sha256_stream-project', 'seed_word_backend-core', 'seed_word_backend-project', 'seed_word_backend-flat-v1', 'seed-word-transport', 'cold_sha256_stream-flat-word', 'cold_sha256_nonalias_rolling-core', 'cold_sha256_nonalias_rolling-project', 'seed_cold_endian_shift_backend-core', 'seed_cold_endian_shift_backend-project', 'seed_cold_endian_shift_backend-flat-v1', 'seed-cold-endian-shift-transport', 'cold_sha256_nonalias_rolling-flat-cold-endian-shift', 'cold_sha256_alias_packer-core', 'cold_sha256_alias_packer-project', 'cold_sha256_alias_packer-flat-word', 'cold_sha256_alias_packer-word-filter', 'cold-sha-dispatch', 'cold_qualification_driver-core', 'cold_qualification_driver-project', 'cold_qualification_driver-flat-cold-bulk-word', 'cold_qualification_driver_packer-core', 'cold_qualification_driver_packer-project', 'cold_qualification_driver_packer-flat-v1', 'cold_qualification_driver_packer-v1-filter', 'current-qualification-driver', 'cold_replay_owner-core', 'cold_replay_owner-project', 'cold_replay_owner-flat-v1', 'cold_replay_owner_packer-core', 'cold_replay_owner_packer-project', 'cold_replay_owner_packer-flat-v1', 'cold_replay_owner_packer-v1-filter', 'current-process-owner', 'cold_build_entry-core', 'cold_build_entry-project', 'cold_build_entry-flat-cold-bulk-word', 'cold_build_entry_packer-core', 'cold_build_entry_packer-project', 'cold_build_entry_packer-flat-v1', 'cold_build_entry_packer-v1-filter', 'cold_source_bootstrap_entry-core', 'cold_source_bootstrap_entry-project', 'cold_source_bootstrap_entry-flat-cold-bulk-word', 'cold_source_bootstrap_entry_packer-core', 'cold_source_bootstrap_entry_packer-project', 'cold_source_bootstrap_entry_packer-flat-v1', 'cold_source_bootstrap_entry_packer-v1-filter')
EXPECTED_PRODUCTS = ('hia-source-contract', 'tmp-build-entry-packer', 'tmp-build-entry-policy', 'tmp-cold-sha256-flat', 'tmp-source-bootstrap-entry-packer', 'tmp-source-bootstrap-entry-policy')
if any(value is None for value in (HEAD, TREE, SOURCE_COUNT, SOURCE_BYTES,
        SOURCE_CONTROL_HEAD, SOURCE_CONTROL_TREE, SOURCE_CONTROL_RUN, SOURCE_CONTROL_JOB,
        BOUND_INPUTS['source_control'])):
    raise ValueError('final source and its actual source53 originals are unbound; no native stage may run')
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
for key in ('PYTHONPATH', 'PYTHONHOME', 'GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE',
            'GIT_OBJECT_DIRECTORY', 'GIT_ALTERNATE_OBJECT_DIRECTORIES'):
    env.pop(key, None)
env.update(PYTHONDONTWRITEBYTECODE='1', GIT_OPTIONAL_LOCKS='0', GIT_NO_LAZY_FETCH='1',
           GIT_TERMINAL_PROMPT='0', GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL='/dev/null',
           TMPDIR=str(TMP))


report = {'schema': 'hepta.audit.fresh-preseed-normal-preparation-actions.v1',
    'status': 'RUNNING', 'source': str(SOURCE), 'source_head': HEAD, 'before_source_tree': TREE,
    'ndu_construction_profile': PROFILE, 'source_phase_recipe_profile': SOURCE_PHASE_PROFILE,
    'qualification_factory_profile': FACTORY_PROFILE, 'reference_vm_profile': REFERENCE_VM_PROFILE,
    'source_control_tests_reexecuted': False,
    'fresh_preseed_attempted': False, 'fresh_preseed_passed': False,
    'native_preparation_attempted': False, 'prior_preseed_execution_reused': False,
    'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
    'prior_qualification_transferred': False, 'calls': [],
    'limits': {'original_native_preseed_invocation_seconds': 30, 'original_module_seconds': 120,
               'original_contract_producer_seconds': 30, 'outer_preseed_seconds': 600,
               'outer_preparation_seconds': 600, 'term_wait_seconds': 3, 'kill_wait_seconds': 3}}
before = None
runner_before = None
captured = {}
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
    rows, errors = [], []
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
            row.update(git_blob=actual, **pin(raw))
        except BaseException as error:
            row['error'] = type(error).__name__ + ': ' + str(error)
            errors.append({'path': relative.as_posix(), 'error': row['error']})
        rows.append(row)
    rows.sort(key=lambda row: row['path'])
    assert len(rows) == SOURCE_COUNT
    unknown = [raw.decode() for raw in git('ls-files', '--others', '-z').split(b'\0') if raw]
    raw = (json.dumps(rows, sort_keys=True, indent=2) + '\n').encode()
    (OUT / (label + '.json.gz')).write_bytes(gzip.compress(raw, mtime=0))
    record = {'path': label + '.json.gz', 'files': len(rows), 'errors': errors,
              'unknown': unknown, 'source_bytes': sum(row.get('bytes', 0) for row in rows), **pin(raw)}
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

def read_source_control():
    root = download_bound_zip('source53', BOUND_INPUTS['source_control'], SOURCE_CONTROL_FILES)
    raw = ordinary(root / 'RESULT.json')[0]
    result = json.loads(raw)
    require(result['schema'] == 'hepta.audit.current1913-authority-entry-actions-source-controls.v1'
            and result['passed'] is True and result['source_only'] is True
            and result['source_unchanged'] is True and result['runner_unchanged'] is True,
            'source53 did not complete its original gate')
    require(result['source_head'] == HEAD and result['source_tree'] == TREE
            and result['source_count'] == SOURCE_COUNT and result['source_bytes'] == SOURCE_BYTES
            and result['expected_tests'] == SOURCE_CONTROL_TEST_COUNT and result['test_seconds'] == 180
            and result['cleanup_seconds'] == result['cleanup_escalation_seconds'] == 3,
            'source53 source or budgets differ')
    require(all(result[name] is False for name in (
        'native_executed', 'native_construct_qualified', 'whole_cold_qualified',
        'whole_native_delivery_qualified')), 'source53 has an expanded qualification claim')
    require(tuple(result['all_test_selectors']) == SOURCE_TEST_SELECTORS,
            'source53 selectors differ')
    test = result['test']
    require(test['returncode'] == 0 and test['timeout'] is False and test['group_terminal'] is True
            and test['echild'] is True and test['waitpid'] is None
            and test['tests'] == SOURCE_CONTROL_TEST_COUNT and test['skipped'] == 0,
            'source53 owner or test terminal differs')
    for name in ('stdout', 'stderr'):
        require(pin(ordinary(root / (name + '.bin'))[0]) == test[name],
                'source53 original stream differs')
    stderr = ordinary(root / 'stderr.bin')[0]
    require(re.findall(rb'Ran (\d+) tests? in', stderr) == [str(SOURCE_CONTROL_TEST_COUNT).encode('ascii')]
            and re.search(rb'\nOK\n?$', stderr) is not None,
            'source gate complete original output does not record every bound passing test')
    require(result['source_before'] == result['source_after'], 'source53 original snapshots differ')
    rawmaps = []
    for label in ('SOURCE_BEFORE', 'SOURCE_AFTER'):
        zipped = ordinary(root / (label + '.json.gz'))[0]
        data = gzip.decompress(zipped)
        require(pin(zipped) == result['source_before']['map_gzip']
                and pin(data) == result['source_before']['map'], 'source53 snapshot pins differ')
        rows = json.loads(data)
        require(len(rows) == SOURCE_COUNT and sum(row['bytes'] for row in rows.values()) == SOURCE_BYTES,
                'source53 full source denominator differs')
        require(all(row['nlink'] == 1 and row['git_mode'] in ('100644', '100755')
                    and row['mode'] == (0o755 if row['git_mode'] == '100755' else 0o644)
                    and type(row['physical']) is list and len(row['physical']) == 9
                    for row in rows.values()), 'source53 physical or mode fields differ')
        commit_raw = ordinary(root / (label + '.commit'))[0]
        require(blob(commit_raw, 'commit') == HEAD
                and pin(commit_raw) == result['source_before']['commit']
                and commit_raw == git('cat-file', 'commit', HEAD),
                'source53 complete actual commit bytes differ')
        rawmaps.append(data)
    require(rawmaps[0] == rawmaps[1], 'source53 full original physical maps differ')
    for label in ('RUNNER_BEFORE', 'RUNNER_AFTER'):
        record = json.loads(ordinary(root / (label + '.json'))[0])
        require(record == result[label.lower()] and record['head'] == SOURCE_CONTROL_HEAD
                and record['tree'] == SOURCE_CONTROL_TREE, 'source53 original runner identity differs')
    require(result['runner_before'] == result['runner_after'], 'source53 original runner changed')
    environment = result['environment']
    require(environment['trigger_head'] == SOURCE_CONTROL_HEAD
            and str(environment['run_id']) == str(SOURCE_CONTROL_RUN)
            and str(environment['run_attempt']) == '1',
            'source53 original Actions run differs')
    for name, expected in result['runner_before']['files'].items():
        actual = ordinary(root / 'runner' / name)[0]
        require(pin(actual) == {key: expected[key] for key in ('bytes', 'sha256')}
                and blob(actual) == expected['git_blob'], 'source53 runner source bytes differ')
    require(ordinary(root / 'HIA_NATIVE_SOURCE_AUTHORITY.json')[0]
            == ordinary(SOURCE / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json')[0],
            'source53 actual authority is different')
    report['source_control_input'] = {'run_id': SOURCE_CONTROL_RUN, 'job_id': SOURCE_CONTROL_JOB,
        'runner_head': SOURCE_CONTROL_HEAD, 'path': str(root / 'RESULT.json'), **pin(raw),
        'tests': SOURCE_CONTROL_TEST_COUNT, 'reexecuted': False, 'native_qualification_transferred': False,
        'original_physical_fields_compared_only_within_original_gate': True}
    return rows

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
    require(type(BOUND_INPUTS['root_transport']) is dict
            and type(BOUND_INPUTS['source_control']) is dict
            and all(value is not None for value in (HEAD, TREE, SOURCE_COUNT, SOURCE_BYTES,
                SOURCE_CONTROL_HEAD, SOURCE_CONTROL_TREE, SOURCE_CONTROL_RUN, SOURCE_CONTROL_JOB,
                SOURCE_CONTROL_TEST_COUNT, NATIVE_AUTHORITY_PIN, NATIVE_AUTHORITY_COUNT)),
            'fresh native preparation inputs are UNBOUND')
    runner_before = runner_snapshot('RUNNER_BEFORE')
    report['runner_before'] = runner_before
    own_raw = ordinary(AUDIT / 'observe_native_prepare.py')[0]
    marker = b'    begin, timed = time.monotonic(), False\n'
    starts = [match.start() for match in re.finditer(re.escape(marker), own_raw)]
    require(len(starts) == 2 and all(pin(own_raw[at:at + 1347]) == {
        key: PREPARATION_OWNER_PIN[key] for key in ('bytes', 'sha256')} for at in starts),
        'the two original 600+3+3 process owner blocks differ')
    report['original_preseed_and_preparation_owner'] = PREPARATION_OWNER_PIN
    controlled = read_source_control()
    root_receipt = project_original_roots()
    report['state_before'] = state(SOURCE)
    require(report['state_before']['head'] == HEAD and report['state_before']['head_tree'] == TREE
            and report['state_before']['status'] == '', 'actual source Git state differs')
    before, report['source_before'] = capture('SOURCE_BEFORE', True)
    actual = {row['path']: {key: row[key] for key in ('bytes', 'sha256', 'git_blob')} |
              {'git_mode': row['mode']} for row in before}
    selected = {name: {key: row[key] for key in ('bytes', 'sha256', 'git_blob', 'git_mode')}
                for name, row in controlled.items()}
    require(actual == selected, 'source53 original complete content/mode map differs from actual input')
    report['source_control_actual_map_matches'] = True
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
    report['authority_before'] = {'path': 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json',
                                  'paths': NATIVE_AUTHORITY_COUNT, **pin(authority_raw)}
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
            preseed_after, report['preseed_source_after'] = capture('PRESEED_SOURCE_AFTER', True)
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
    argv = [sys.executable, '-B', '-m', 'tools.hia_native_cold_prepare',
        '--source', str(SOURCE), '--base', HEAD, '--preseed', str(PRESEED),
        '--output', str(PREPARATION), '--ndu-profile', PROFILE,
        '--source-phase-profile', SOURCE_PHASE_PROFILE,
        '--qualification-factory-profile', FACTORY_PROFILE,
        '--reference-vm-profile', REFERENCE_VM_PROFILE]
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
    assert tuple(row['label'] for row in body['calls']) == EXPECTED_CALL_LABELS
    assert body['native_producer'] == fresh_seed['products']['hia-source-contract']
    assert body['source_count'] == NATIVE_AUTHORITY_COUNT and body['phase_count'] == 60 and body['plan_regeneration_twice_exact']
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
raise SystemExit(0 if report['status'] == 'PASS' else 1)
