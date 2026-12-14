"""Observe 164 normal authors and native preparation on exact 28ec in an isolated checkout.

Original preseed report bytes and images are retained as inputs. A single
product locator is projected reversibly; no original execution is replayed.
The original prepare module, its eleven calls, and all stage budgets remain.
"""
from pathlib import Path
from copy import deepcopy
import argparse, ast, gzip, hashlib, importlib.metadata, json, os, platform, re, signal
import stat, subprocess, sys, time, traceback, urllib.request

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
PREPARATION = OUT / 'preparation'
PRESEED = OUT / 'locator-preseed'
PRESEED_OBSERVATION = SUPPLIER / 'preseed-original-observation.json'
PRESEED_SOURCE = Path('/home/qq/hia-audit-38b4-20261213/hepta-full-composition-38b4-v1/native-keyword-current-616618-contract-source-v1')
HEAD = '28ec0d98e8337b22062c7bf6184d5e352e3c9fae'
TREE = '0523829962b17947e18a486cf0cf501cc886d010'
PROFILE = 'current-composition-ndu-v1'
SOURCE_PHASE_PROFILE = 'current-source-length-frame-v1'
RUNNER_BRANCH = 'audit/hia-unified-28ec-generation-actions-38b4-v2'
RUNNER_FILES = ('.github/workflows/hia-unified-generation-28ec.yml', 'observe_native_prepare.py', 'normal-plan.json')
SUPPLIER_COMMIT = '9dd7c6befa3f82e305783497b6093e68259e0da9'
SUPPLIER_PREFIX = 'docs/audit/evidence/native-060-actions-preseed-inputs-38b4/'
SUPPLIER_FILES = json.loads("{\"CUSTODY.json\":{\"bytes\":5069,\"sha256\":\"0e62983995892b3ad7a2251a1a796ace2342e07ff0e2833426923f05e57f7f8b\",\"git_blob\":\"e22fa78b0cea9339c768b1d984ee787fdacc15df\"},\"preseed-original-report.json\":{\"bytes\":67621,\"sha256\":\"5f5fd895c51e4497f5ac167ddeaece3ec8a0089ff8b8361446703df657884d13\",\"git_blob\":\"0368f01e716bc52143d41fd834cd7324ca268125\"},\"preseed-original-observation.json\":{\"bytes\":14196,\"sha256\":\"261247e0a63dcfda0b4e2544beeb3b3138f1330178f96cae2085ab0d862a5104\",\"git_blob\":\"604f4a94e033cf8e7848662fb912a9c4e6e3565b\"},\"source-controls/RESULT.json\":{\"bytes\":7319,\"sha256\":\"8fd975c9a1f41c1461c3a8bce33a83e30e952de8928a8bfb28bc2711d7bc9aa1\",\"git_blob\":\"48627c0dcfc2898ea8e6d147deb40643dc9d3eb1\"},\"source-controls/stderr.bin\":{\"bytes\":1828,\"sha256\":\"f3ded08e02fb82314d50696abe8692b8986c67a7e5e56039f2f4415edae52858\",\"git_blob\":\"4808519333c6ebb221c67ca1818e44e9ecea1830\"},\"source-controls/ARTIFACT_READBACK.json\":{\"bytes\":6006,\"sha256\":\"652ba198c92cbbebdbb9bd55309488ee4d63b31161df148a78093a258b254733\",\"git_blob\":\"3b51110914c884a1723d57a0f36f8afdb9c919e6\"},\"products/hia-source-contract\":{\"bytes\":59728,\"sha256\":\"8d695b0ce40adde9ead0c35c7e4e2fc989d6e0c651899a107080ef8c695ed81f\",\"git_blob\":\"f35963df6fc356368deff19d3e566325f8e8f67e\"},\"products/tmp-build-entry-packer\":{\"bytes\":27828,\"sha256\":\"7052ce4a8a44cf84ac2b5b722b12a34600771d47fe893e193866d9ddd428882e\",\"git_blob\":\"689d904b499d30e1099ca12b77a2c4fc46a20c2d\"},\"products/tmp-build-entry-policy\":{\"bytes\":289224,\"sha256\":\"366ae951604b03cbf7ac27b96326e46607c69c664f2bdbd818c7f4760d3a64d1\",\"git_blob\":\"fce56788eea167714cb262eb5802f4072d8030bb\"},\"products/tmp-cold-sha256-flat\":{\"bytes\":97423,\"sha256\":\"78fbaa063ef5b054e2888332242cb2538a93d4af6daa43b080bbe6ada1b3cc80\",\"git_blob\":\"ec50cb1ccd42a653e638453fe2d9c0b227e26351\"},\"products/tmp-source-bootstrap-entry-packer\":{\"bytes\":27828,\"sha256\":\"87c88553a5c93b67504d4005911dcd3b28d49b5d4265fedaa2528f211af8db62\",\"git_blob\":\"75ac3e5bd25efe7712df7be797c1e648348ca1ef\"},\"products/tmp-source-bootstrap-entry-policy\":{\"bytes\":294473,\"sha256\":\"885901388a9f636691e20989061cc30ffaf4cba2ca4f06820a17b6f349cca2cb\",\"git_blob\":\"b8aca7800fcf38280eabce316bf6fe3782782715\"}}")
PREPARATION_OWNER_PIN = {"bytes":1347,"sha256":"70e628ef528db97d34ef7b41c9d2a94870e9ac14a1b4fc31f129e6481e01a259","git_blob":"6061d10797997cf847d533a15c8b0ace67f4cc4d"}
EXPECTED_CALL_LABELS = (
    'release-source-dependencies', 'release-stage-recipes', 'worker-native-authority',
    'source-qualification-phases', 'native-contract-producer', 'worker-native-authority-check',
    'source_release_cold_admit-check', 'cold_report_admit-check',
    'release-stage-recipes-check', 'source-qualification-phases-check', 'release-contract-check',
)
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
for key in ('PYTHONPATH', 'PYTHONHOME', 'GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE',
            'GIT_OBJECT_DIRECTORY', 'GIT_ALTERNATE_OBJECT_DIRECTORIES'):
    env.pop(key, None)
env.update(PYTHONDONTWRITEBYTECODE='1', GIT_OPTIONAL_LOCKS='0', GIT_NO_LAZY_FETCH='1',
           GIT_TERMINAL_PROMPT='0', GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL='/dev/null',
           TMPDIR=str(TMP))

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
    assert len(rows) == 11228
    unknown = [raw.decode() for raw in git('ls-files', '--others', '-z').split(b'\0') if raw]
    raw = (json.dumps(rows, sort_keys=True, indent=2) + '\n').encode()
    (OUT / (label + '.json.gz')).write_bytes(gzip.compress(raw, mtime=0))
    record = {'path': label + '.json.gz', 'files': len(rows), 'errors': errors,
              'unknown': unknown, 'source_bytes': sum(row.get('bytes', 0) for row in rows), **pin(raw)}
    if original:
        assert not errors and not unknown and record['source_bytes'] == 703762754
    return rows, record

report = {'schema': 'hepta.audit.unified-normal-generation-actions.v1',
    'status': 'RUNNING', 'source': str(SOURCE), 'source_head': HEAD, 'before_source_tree': TREE,
    'ndu_construction_profile': PROFILE, 'source_phase_recipe_profile': SOURCE_PHASE_PROFILE,
    'source_control_tests_reexecuted': False, 'preseed_reexecuted': False,
    'whole_cold_qualified': False,
    'whole_native_delivery_qualified': False, 'prior_qualification_transferred': False,
    'calls': [], 'limits': {'original_module_seconds': 120, 'original_contract_producer_seconds': 30,
    'outer_preparation_seconds': 600, 'term_wait_seconds': 3, 'kill_wait_seconds': 3,
    'author_seconds': 180, 'all_authors_and_source_checks_seconds': 2700, 'automatic_retries': 0},
    'normal_authoring_passed': False, 'normal_author_calls': [], 'old_060_controls_qualified_here': False}
before = None
runner_before = None
captured = {}
allowed = set()
authority_raw = None
normal_after = None
native_allowed = set()
normal_changed_paths = set()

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

def download_inputs():
    records = {}
    for name, expected in sorted(SUPPLIER_FILES.items()):
        assert not Path(name).is_absolute() and '..' not in Path(name).parts
        url = ('https://raw.githubusercontent.com/TrillionniumFoundation/Hepta/' +
               SUPPLIER_COMMIT + '/' + SUPPLIER_PREFIX + name)
        request = urllib.request.Request(url, headers={'User-Agent': 'Hepta-pinned-source-observer'})
        with urllib.request.urlopen(request, timeout=30) as response:
            raw = response.read(expected['bytes'] + 1)
        assert pin(raw) == {key: expected[key] for key in ('bytes', 'sha256')}, name
        assert blob(raw) == expected['git_blob'], name
        path = SUPPLIER / name
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(raw)
        os.chmod(path, 0o755 if name == 'products/hia-source-contract' else 0o644)
        retain(path, expected)
        records[name] = {'public_commit': SUPPLIER_COMMIT, 'public_path': SUPPLIER_PREFIX + name,
                         'local_path': str(path), **expected}
    custody = json.loads(ordinary(SUPPLIER / 'CUSTODY.json')[0])
    assert custody['scope'] == 'INPUT_PROVENANCE_ONLY' and custody['original_invocations'] == 61
    assert not custody['new_preseed_run'] and not custody['normal_prepare_run']
    assert not custody['whole_cold_qualified'] and not custody['whole_native_delivery_qualified']
    assert set(custody['products']) == {p.removeprefix('products/')
                                      for p in SUPPLIER_FILES if p.startswith('products/')}
    for name, row in custody['products'].items():
        assert {key: row[key] for key in ('bytes', 'sha256', 'git_blob')} == SUPPLIER_FILES['products/' + name]
    report['retained_input_custody'] = records
    report['retained_images_consumed_by_normal_prepare'] = ['hia-source-contract']
    report['other_five_images'] = 'Full byte custody only; no execution claim in this preparation.'
    report['retained_input_locations_are_new_physical_custody'] = True

def project_preseed_locator(original_raw):
    original = json.loads(original_raw)
    selected = deepcopy(original)
    product = selected['products']['hia-source-contract']
    old_path = product['path']
    new_path = str(SUPPLIER / 'products/hia-source-contract')
    assert old_path != new_path
    assert pin(ordinary(Path(new_path))[0]) == {key: product[key] for key in ('bytes', 'sha256')}
    product['path'] = new_path
    inverse = deepcopy(selected)
    inverse['products']['hia-source-contract']['path'] = old_path
    assert inverse == original
    def product_field(value):
        return ('"products": ' + json.dumps(value['products'], sort_keys=True, indent=2).replace('\n', '\n  ')).encode()
    old_field, new_field = product_field(original), product_field(selected)
    assert original_raw.count(old_field) == 1
    selected_raw = original_raw.replace(old_field, new_field)
    assert selected_raw.count(new_field) == 1 and selected_raw.replace(new_field, old_field) == original_raw
    assert json.loads(selected_raw) == selected
    PRESEED.mkdir(mode=0o700)
    with (PRESEED / 'report.json').open('xb') as stream:
        stream.write(selected_raw)
    os.chmod(PRESEED / 'report.json', 0o644)
    return selected_raw, {
        'schema': 'hepta.audit.retained-preseed-single-locator-projection.v1',
        'scope': 'INPUT_LOCATION_ONLY_NOT_A_NEW_PRESEED_RESULT',
        'original_report': pin(original_raw), 'derived_locator_input': pin(selected_raw),
        'exact_changed_field': 'products.hia-source-contract.path',
        'original_path': old_path, 'new_path': new_path,
        'complete_parsed_inverse_equal': True, 'complete_original_bytes_inverse_equal': True,
        'all_nonpath_fields_unchanged': True, 'original_report_rewritten': False,
        'original_invocations_reexecuted': False, 'new_preseed_qualified': False,
        'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
    }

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
    require(set(rows) == set(RUNNER_FILES), "runner tree is not the exact three-file runner")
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


# Existing tracked outputs are admitted by exact initial source and declarations.
# This is separate from the historical v4 missing-output initial state.
KEYWORD_PATHS = tuple("examples/hia_bootstrap/selfhost_keyword_" + suffix + ".hepta"
                     for suffix in ("table", "core", "bundle_packer",
                                    "v2_table", "v2_core", "v2_bundle_packer"))
REGISTRATION_PATHS = ("tools/hia_selfhost_contract.py",
                      "docs/HIA_NATIVE_SOURCE_AUTHORITY.json", "MANIFEST.in")
PLAN_PIN = {"git_blob":"aea6195a0ffe23712ade2d07bb71ad77bd05a170","bytes":68901,"sha256":"4d3560d037380dd474104eb4d071ef9c6bedbe9b273ec62632db94bf297afa6e"}

def tracked_keyword_registration(initial):
    names = {row["path"]: row for row in initial}
    resources = {name: ordinary(SOURCE / name)[0] for name in REGISTRATION_PATHS}
    assignments = {}
    for node in ast.parse(resources[REGISTRATION_PATHS[0]]).body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    assignments.setdefault(target.id, []).append(node.value)
    def paths(name, active=()):
        require(name not in active and len(assignments.get(name, ())) == 1,
                "source tuple missing, cyclic, or redefined")
        node = assignments[name][0]
        require(isinstance(node, ast.Tuple), "source tuple is not literal")
        values = []
        for item in node.elts:
            if isinstance(item, ast.Constant) and type(item.value) is str:
                values.append(item.value)
            elif isinstance(item, ast.Starred) and isinstance(item.value, ast.Name):
                values.extend(paths(item.value.id, active + (name,)))
            else:
                raise ValueError("source tuple contains executable syntax")
        return tuple(values)
    hosted = paths("SOURCE_FILES")
    native = json.loads(resources[REGISTRATION_PATHS[1]])
    require(set(native) == {"schema", "paths"} and
            native["schema"] == "hepta.hia.native-source-authority.v1" and
            len(native["paths"]) == 1913 and
            native["paths"] == sorted(set(native["paths"])), "native authority differs")
    manifest = resources["MANIFEST.in"].decode().splitlines()
    for name in KEYWORD_PATHS:
        require(name in names and names[name]["mode"] == "100644",
                "expected tracked keyword output is missing or has wrong mode")
        raw, info = ordinary(SOURCE / name)
        require(blob(raw) == names[name]["git_blob"] and stat.S_IMODE(info.st_mode) == 0o644,
                "tracked keyword output differs from initial public source")
        require(name in hosted and native["paths"].count(name) == 1,
                "keyword output lacks source/native registration: " + name)
        count = manifest.count("include " + name)
        if name in KEYWORD_PATHS[3:]:
            require(count == 1, "v2 keyword output lacks its original explicit manifest entry: " + name)
        else:
            # The original v4 three-registration predicate covered only new v2 outputs.
            # Legacy outputs remain exact tracked inputs in SOURCE_FILES and native authority.
            require(count == 0, "fixed legacy explicit-manifest state changed: " + name)
    report["keyword_registration_domains"] = {
        "legacy": {name: {"tracked": True, "source_files": True, "native_authority_count": 1,
                         "explicit_manifest_count": 0, "v4_manifest_requirement": False}
                   for name in KEYWORD_PATHS[:3]},
        "v2": {name: {"tracked": True, "source_files": True, "native_authority_count": 1,
                     "explicit_manifest_count": 1, "v4_manifest_requirement": True}
               for name in KEYWORD_PATHS[3:]},
        "complete_registration_bytes_must_match_before_and_after": True,
        "complete_sdist_qualification_claimed": False}
    return resources

def author_call(label, argv):
    left = 2700 - (time.monotonic() - started)
    require(left > 0, "original 2700-second author preparation budget exhausted")
    limit = min(180, left)
    root = OUT / "authors"
    root.mkdir(mode=0o700, exist_ok=True)
    number = len(report["normal_author_calls"])
    stdout_path = root / ("%03d-%s.stdout" % (number, label))
    stderr_path = root / ("%03d-%s.stderr" % (number, label))
    begin = time.monotonic()
    timed = False
    with stdout_path.open("xb") as stdout, stderr_path.open("xb") as stderr:
        child = subprocess.Popen(argv, cwd=SOURCE, env=env, stdin=subprocess.DEVNULL,
                                 stdout=stdout, stderr=stderr, start_new_session=True)
        try:
            code = child.wait(timeout=limit)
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
    row = {"label": label, "argv": argv, "cwd": str(SOURCE), "returncode": code,
           "timed_out": timed, "deadline_seconds": limit,
           "wall_seconds": time.monotonic() - begin,
           "leader_reaped": child.returncode is not None,
           "process_group_absent": absent, "echild": echild, "waitpid": waitpid,
           "stdout": {"path": str(stdout_path.relative_to(OUT)), **pin(stdout_path.read_bytes())},
           "stderr": {"path": str(stderr_path.relative_to(OUT)), **pin(stderr_path.read_bytes())}}
    report["normal_author_calls"].append(row)
    save()
    print(json.dumps(row, sort_keys=True), flush=True)
    require(code == 0 and not timed and absent and echild,
            "original normal author or source control did not complete: " + label)
    return stdout_path.read_bytes(), stderr_path.read_bytes()

def fixed_contract_bytes():
    paths = ("docs/HIA_AGENT_NATIVE_CONTRACT_PROFILE.json",
             "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json",
             "docs/HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json")
    result = {name: ordinary(SOURCE / name)[0] for name in paths}
    expected = {"schema": "hepta.hia.agent.installed-contract-profile.v1",
                "profile": "native-c703-v1",
                "catalog_sha256": "5fa3f5dd168df0eb4c3017df5326d916da0983ccc70c9ad2f4d862bb9913ca68"}
    require(result[paths[0]] == (json.dumps(expected, sort_keys=True,
            separators=(",", ":")) + "\n").encode(), "fixed native profile differs")
    require(pin(result[paths[1]]) == {"bytes": 237692, "sha256": expected["catalog_sha256"]},
            "fixed native catalogue differs")
    return result

def source_changes(first, second):
    require([r["path"] for r in first] == [r["path"] for r in second],
            "complete source inventory paths changed")
    require(all("error" not in r for r in second), "source capture contains an error")
    return [a for b, a in zip(first, second) if a != b]


def run_normal_authors(initial):
    global normal_after, normal_changed_paths
    plan_raw = retain(AUDIT / "normal-plan.json", PLAN_PIN)
    require(blob(plan_raw) == PLAN_PIN["git_blob"], "complete normal plan Git identity differs")
    plan = json.loads(plan_raw)
    require(plan["source_commit"] == HEAD and plan["source_tree"] == TREE and
            plan["fixed_profile"] == "native-c703-v1", "plan belongs to another source")
    require(plan["budgets"] == {"author_seconds": 180, "cleanup_seconds": [3, 3],
            "normal_preparation_seconds": 2700, "automatic_retries": 0}, "normal budgets differ")
    names = {row["path"]: row for row in initial}
    original_144 = plan["normal_authors_144"]
    supplemental = plan["supplemental_authors_20"]
    require(len(original_144) == 144 and len(supplemental) == 20,
            "complete original author counts differ")
    workflow = ordinary(SOURCE / ".github/workflows/hia-core.yml")[0].decode()
    sequences = [value.strip().split() for value in
                 re.findall(r"for component in ([^\n]+); do", workflow)]
    components = [row["argv"][-1].removeprefix("tools.generate_hia_")
                  for row in original_144]
    require(len(sequences) == 2 and sequences[0] == sequences[1] == components and
            len(set(components)) == 144 and components[48] == "selfhost_keyword_modules",
            "original two workflow sequences or author 49 differ")
    require(all(re.fullmatch("[a-z0-9_]+", name) for name in components),
            "author name is outside the closed module syntax")
    for ordinal, row in enumerate(original_144, 1):
        require(row["ordinal"] == ordinal and row["argv"] ==
                ["<fixed-python>", "-B", "-m", "tools.generate_hia_" + components[ordinal - 1]],
                "normal author order or arguments differ")
    require(not set(row["argv"][3] for row in original_144).intersection(
                row["argv"][3] for row in supplemental), "supplement repeats an original author")
    supplemental_paths = [name for row in supplemental for name in row["outputs"]]
    require(len(supplemental_paths) == len(set(supplemental_paths)) == 50,
            "supplemental output domain differs")
    for row in (*original_144, *supplemental):
        expected = row["source"]
        require(expected["path"] in names and expected["mode"] == names[expected["path"]]["mode"] and
                expected["git_blob"] == names[expected["path"]]["git_blob"] and
                expected["bytes"] == names[expected["path"]]["bytes"],
                "normal author does not match exact initial source")
        require(row["argv"][:3] == ["<fixed-python>", "-B", "-m"], "unexpected author argv")
    registration = tracked_keyword_registration(initial)
    fixed = fixed_contract_bytes()
    contract_path = SOURCE / "docs/HIA_SELFHOST_CORE_SUPPORT.json"
    original_contract = ordinary(contract_path)[0]
    require("authoring_authority" in json.loads(original_contract)["source_identity"]["roles"],
            "native initial contract lacks its declared source domain")
    report["normal_plan"] = PLAN_PIN
    report["keyword_initial_state"] = {
        "mode": "existing-tracked-exact-source", "paths": list(KEYWORD_PATHS),
        "deleted_or_recreated_to_emulate_absence": False,
        "registration": {name: pin(value) for name, value in registration.items()},
        "initial": {name: {key: names[name][key] for key in
                    ("mode", "git_blob", "bytes", "sha256")} for name in KEYWORD_PATHS}}
    author_call("fixed-native-catalog", [sys.executable, "-B", "-m",
                "tools.generate_hia_agent_native_contract", "--contract-profile", "native-c703-v1"])
    require(fixed_contract_bytes() == fixed, "catalog author changed the fixed native profile")
    keyword_bytes = None
    for row in original_144:
        module = row["argv"][3]
        author_raw = ordinary(SOURCE / row["source"]["path"])[0]
        require(blob(author_raw) == row["source"]["git_blob"], "author changed before its invocation")
        author_call("author-%03d-%s" % (row["ordinal"], components[row["ordinal"] - 1]),
                    [sys.executable, *row["argv"][1:]])
        if row["ordinal"] == 49:
            require(git("ls-files", "--others", "-z") == b"", "author 49 created an undeclared file")
            keyword_bytes = {name: ordinary(SOURCE / name)[0] for name in KEYWORD_PATHS}
            output = OUT / "author-049"
            output.mkdir(mode=0o700)
            for name, raw in keyword_bytes.items():
                (output / Path(name).name).write_bytes(raw)
            report["keyword_after_author49"] = {
                name: {"git_blob": blob(raw), **pin(raw)} for name, raw in keyword_bytes.items()}
            require({name: ordinary(SOURCE / name)[0] for name in registration} == registration,
                    "author 49 changed its source registrations")
            save()
    base_supplement, supplement_map = capture("SOURCE_AFTER_144", False)
    require(not supplement_map["errors"] and not supplement_map["unknown"],
            "144-author source capture is incomplete")
    report["source_after_144"] = supplement_map
    report["supplemental_outputs"] = []
    for ordinal, row in enumerate(supplemental, 1):
        require(row["ordinal"] == ordinal, "supplemental original order differs")
        require(blob(ordinary(SOURCE / row["source"]["path"])[0]) == row["source"]["git_blob"],
                "supplemental author source changed")
        preceding = {name: pin(ordinary(SOURCE / name)[0]) for name in row["outputs"]}
        author_call("supplement-%02d-%s" % (ordinal, row["argv"][3].split(".")[-1]),
                    [sys.executable, *row["argv"][1:]])
        output_bytes = {name: ordinary(SOURCE / name)[0] for name in row["outputs"]}
        actual = {name: {"git_blob": blob(raw), **pin(raw)}
                  for name, raw in output_bytes.items()}
        report["supplemental_outputs"].append(
            {"ordinal": ordinal, "module": row["argv"][3], "before": preceding, "after": actual})
        save()
    after_supplement, supplement_record = capture("SOURCE_AFTER_SUPPLEMENT", False)
    require(not supplement_record["errors"] and not supplement_record["unknown"],
            "supplemental source capture is incomplete")
    require(all(row["path"] in set(supplemental_paths)
                for row in source_changes(base_supplement, after_supplement)),
            "supplemental producer changed an undeclared output")
    report["source_after_supplement"] = supplement_record
    author_call("language-inventory", [sys.executable, "-B",
                "tests/test_hia_selfhost_language_coverage.py", "--generate-inventory"])
    normal_after, record = capture("SOURCE_AFTER_AUTHORS", False)
    require(not record["errors"] and not record["unknown"], "normal author source capture is incomplete")
    changes = source_changes(initial, normal_after)
    # Preserve the original v4 complete implementation-input predicate.
    require(not any(row["path"].endswith((".py", ".rs", ".toml", ".yml", ".yaml", ".S", ".c", ".h"))
                    or row["path"] == "MANIFEST.in" for row in changes),
            "normal authors changed implementation or workflow input")
    require({name: ordinary(SOURCE / name)[0] for name in registration} == registration,
            "normal authors changed registration inputs")
    require(fixed_contract_bytes() == fixed and ordinary(contract_path)[0] == original_contract,
            "normal authors changed fixed profile or source contract before its producer")
    require(keyword_bytes is not None and
            {name: ordinary(SOURCE / name)[0] for name in KEYWORD_PATHS} == keyword_bytes,
            "later normal author changed author 49's complete keyword output bytes")
    normal_changed_paths = {row["path"] for row in changes}
    report["normal_changed_sources"] = changes
    report["source_after_authors"] = record
    controls = plan["consistency_controls"]["argv"]
    stdout, stderr = author_call("complete-generated-source-consistency",
                                [sys.executable, *controls[1:]])
    require(re.search(rb"Ran 2 tests? in [0-9.]+s\s+OK\s*$", stderr) is not None,
            "both original complete source-consistency controls did not pass")
    after_controls, control_record = capture("SOURCE_AFTER_SOURCE_CONTROLS", False)
    require(not control_record["errors"] and not control_record["unknown"] and
            after_controls == normal_after, "source controls mutated generated source")
    current = state(SOURCE)
    require(all(current[key] == report["state_before"][key] for key in ("head", "head_tree", "index")),
            "normal authoring changed source HEAD or index")
    report["normal_authoring_passed"] = True
    report["normal_authors_completed"] = 164
    report["normal_source_controls"] = {"run": 2, "skipped": 0, "errors": 0,
                                      "source_unchanged": True, "map": control_record}
    report["fixed_profile_after_authors"] = {name: pin(value) for name, value in fixed.items()}
    allowed.update(normal_changed_paths)
    save()


try:
    setup_runner()
    runner_before = runner_snapshot('RUNNER_BEFORE')
    report['runner_before'] = runner_before
    own_raw = ordinary(AUDIT / 'observe_native_prepare.py')[0]
    start = own_raw.index(b'    begin, timed = time.monotonic(), False\n')
    end = own_raw.index(b"    raw = (PREPARATION / 'report.json').read_bytes()\n", start)
    assert pin(own_raw[start:end]) == {k: PREPARATION_OWNER_PIN[k] for k in ('bytes', 'sha256')}
    report['original_preparation_owner'] = PREPARATION_OWNER_PIN
    download_inputs()
    control_raw = retain(SUPPLIER / 'source-controls/RESULT.json', SUPPLIER_FILES['source-controls/RESULT.json'])
    control = json.loads(control_raw)
    assert control['passed'] and control['source_unchanged'] and control['runner_unchanged']
    assert control['source_head'] == '06036791342031bb2bc0b408b6a64eb19ef942b9'
    assert control['source_tree'] == '577edcb99c2bcfeab69e067f615065dd21fca446'
    assert control['source_count'] == 11227 and control['source_bytes'] == 703586322
    assert control['test']['tests'] == 8 and control['test']['skipped'] == 0
    assert control['test']['returncode'] == 0 and not control['test']['timeout']
    assert control['test']['group_terminal'] and control['test']['echild']
    assert pin(ordinary(SUPPLIER / 'source-controls/stderr.bin')[0]) == control['test']['stderr']
    assert control['test_seconds'] == 180 and control['cleanup_seconds'] == control['cleanup_escalation_seconds'] == 3
    assert not control['native_executed'] and not control['native_construct_qualified']
    assert not control['whole_cold_qualified'] and not control['whole_native_delivery_qualified']
    report['source_control_input'] = {'original_run_id': '49407720339',
        'original_job_id': '152074319719', 'path': str(SUPPLIER / 'source-controls/RESULT.json'),
        **pin(control_raw), 'source_only': True, 'reexecuted': False,
        'belongs_to_current_source': False, 'qualification_transferred': False}
    report['state_before'] = state(SOURCE)
    assert report['state_before']['head'] == HEAD and report['state_before']['head_tree'] == TREE
    assert report['state_before']['status'] == ''
    before, report['source_before'] = capture('SOURCE_BEFORE', True)
    commit_raw = git('cat-file', 'commit', HEAD)
    assert blob(commit_raw, 'commit') == HEAD
    tree_raw = git('cat-file', 'tree', TREE)
    assert blob(tree_raw, 'tree') == TREE
    report['current_public_source_identity'] = {
        'commit': pin(commit_raw), 'tree': pin(tree_raw),
        'complete_initial_files_match_public_git': True,
        'prior_060_map_qualification_transferred': False}
    authority_raw = ordinary(SOURCE / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json')[0]
    assert pin(authority_raw) == {'bytes': 114992, 'sha256':
        '0e59205db3c29c552a864f2bc171876eb2fe572facb01a803c74d2f594732924'}
    authority = json.loads(authority_raw)
    assert set(authority) == {'paths', 'schema'} and len(authority['paths']) == 1913
    assert authority['paths'] == sorted(set(authority['paths']))
    allowed = set(authority['paths']) | {
        'examples/hia_bootstrap/cold_build_plans/build-plan.json',
        'examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json',
        'examples/hia_bootstrap/cold_plans/reference-core.json',
        'examples/hia_bootstrap/cold_report_admit.hepta'}
    native_allowed = set(allowed)
    report['authority_before'] = {'path': 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json',
                                  'paths': 1913, **pin(authority_raw)}
    run_normal_authors(before)
    obs_raw = retain(PRESEED_OBSERVATION, {'bytes': 14196, 'sha256':
        '261247e0a63dcfda0b4e2544beeb3b3138f1330178f96cae2085ab0d862a5104'})
    obs = json.loads(obs_raw)
    assert obs['status'] == 'PASS' and obs['actual_source_tree'] == '547eaafc43bc24a1d99281d97731f046a213bfee'
    assert obs['source'] == str(PRESEED_SOURCE) and obs['source_head'] == '61661862e03f15134015ff290151863175bccc62'
    assert obs['source_bytes_unchanged'] and obs['source_state_unchanged'] and obs['invocations'] == 61
    assert not obs['whole_cold_qualified'] and not obs['whole_native_delivery_qualified']
    seed_raw = retain(SUPPLIER / 'preseed-original-report.json', {'bytes': 67621, 'sha256':
        '5f5fd895c51e4497f5ac167ddeaece3ec8a0089ff8b8361446703df657884d13'})
    seed = json.loads(seed_raw)
    assert pin(seed_raw) == {key: obs['preseed_report'][key] for key in ('bytes', 'sha256')}
    assert seed['passed'] and seed['source'] == str(PRESEED_SOURCE)
    assert not seed['historical_qualification_reused'] and not seed['target_or_successor_compiler_used']
    assert not seed['whole_cold_qualified'] and not seed['whole_native_delivery_qualified']
    assert len(seed['products']) == 6 and len(seed['sources']) == 16
    for name, row in seed['products'].items():
        retain(SUPPLIER / 'products' / name, row)
    assert set(seed['products']) == {name.removeprefix('products/')
                                   for name in SUPPLIER_FILES if name.startswith('products/')}
    assert len(seed['invocations']) == 61 and all(row['returncode'] == 0 for row in seed['invocations'])
    for name, expected in seed['sources'].items():
        retain(SOURCE / name, expected, identity=False)
    assert pin(ordinary(SOURCE / 'tools/hia_native_cold_preseed.py')[0]) == {
        key: seed['driver'][key] for key in ('bytes', 'sha256')}
    owner_inputs = seed['current_root_derivations']['hia-cold-process-owner']['authoring_inputs']
    for name, expected in owner_inputs.items():
        assert pin(ordinary(SOURCE / name)[0]) == {key: expected[key] for key in ('bytes', 'sha256')}
    qualification_author = seed['current_root_derivations']['hia-cold-qualification-driver']['independent_reference_author']
    relative_author = Path(qualification_author['path']).relative_to(PRESEED_SOURCE)
    assert pin(ordinary(SOURCE / relative_author)[0]) == {
        key: qualification_author[key] for key in ('bytes', 'sha256')}
    report['original_preseed_observation'] = {'path': str(PRESEED_OBSERVATION), **pin(obs_raw)}
    report['original_preseed'] = {'path': str(SUPPLIER / 'preseed-original-report.json'), **pin(seed_raw)}
    locator_raw, locator_record = project_preseed_locator(seed_raw)
    retain(PRESEED / 'report.json', pin(locator_raw))
    report['preseed'] = {'path': str(PRESEED / 'report.json'), **pin(locator_raw)}
    report['preseed_locator_projection'] = locator_record
    report['retained_preseed_source'] = str(PRESEED_SOURCE)
    report['preseed_reuse'] = {'actual_product_count': 6, 'matching_consumed_sources': 16,
        'matching_preseed_driver': True, 'matching_direct_root_authors': len(owner_inputs) + 1,
        'preseed_reexecuted': False, 'new_source_qualification_claimed': False}
    argv = [sys.executable, '-B', '-m', 'tools.hia_native_cold_prepare',
        '--source', str(SOURCE), '--base', HEAD, '--preseed', str(PRESEED),
        '--output', str(PREPARATION), '--ndu-profile', PROFILE,
        '--source-phase-profile', SOURCE_PHASE_PROFILE]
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
    assert tuple(row['label'] for row in body['calls']) == EXPECTED_CALL_LABELS
    assert body['native_producer'] == json.loads(locator_raw)['products']['hia-source-contract']
    assert body['source_count'] == 1913 and body['phase_count'] == 60 and body['plan_regeneration_twice_exact']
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
    assert report['normal_authoring_passed'] and report['normal_authors_completed'] == 164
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
            report['all_changes_within_observed_normal_and_original_native_outputs'] = all(
                row['path'] in allowed for row in changes)
            if normal_after is not None:
                native_delta = source_changes(normal_after, after)
                report['native_preparation_changed_sources'] = native_delta
                report['native_changes_within_original_prepare_outputs'] = all(
                    row['path'] in native_allowed for row in native_delta)
                assert report['native_changes_within_original_prepare_outputs']
            if report['normal_authoring_passed']:
                report['fixed_profile_after_prepare'] = {
                    name: pin(raw) for name, raw in fixed_contract_bytes().items()}
                assert report['fixed_profile_after_prepare'] == report['fixed_profile_after_authors']
            report['authority_unchanged'] = ordinary(SOURCE / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json')[0] == authority_raw
            assert not after_errors and not unknown
            assert report['all_changes_within_observed_normal_and_original_native_outputs']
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
        'normal_authors_completed', 'normal_preparation_calls', 'wall_seconds', 'whole_cold_qualified')}, sort_keys=True), flush=True)
raise SystemExit(0 if report['status'] == 'PASS' else 1)
