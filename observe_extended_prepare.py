"""Normally generate one independently frozen Extended source variant.

The original 144+20 author order, complete generated-source controls, per-author
180+3+3 deadline, and 2700-second total remain. This variant uses its declared
hosted contract writer and check; no native preseed or native preparation is run.
"""
from pathlib import Path
import argparse, ast, gzip, hashlib, importlib.metadata, json, os, platform, re, signal
import stat, subprocess, sys, time, traceback

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--source', required=True, type=Path)
parser.add_argument('--audit-root', required=True, type=Path)
parser.add_argument('--evidence', required=True, type=Path)
args = parser.parse_args()
SOURCE = args.source.absolute()
AUDIT = args.audit_root.absolute()
OUT = args.evidence.absolute()
TMP = OUT.parent / 'tmp'
HEAD = '2d54d483e3ba6cbbb554b3832aadd8e763217e77'
TREE = 'b024e4146ec271da4504c37e838ab4e000887bce'
COMPOSITION_PARENT = '4ba1ecfc91be4f227abb15c84a7cbb205c122163'
RUNNER_BRANCH = 'audit/hia-extended-2d54-normal-generation-38b4-v1'
RUNNER_FILES = ('.github/workflows/hia-extended-normal-generation.yml',
                'observe_extended_prepare.py', 'normal-plan.json')
HOSTED_CONTRACT = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
if OUT.exists() or TMP.exists():
    raise ValueError('unique generation evidence and temporary directories must be absent')
os.umask(0o022)
OUT.mkdir(mode=0o700, parents=True)
TMP.mkdir(mode=0o700)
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
        assert not errors and not unknown and record['source_bytes'] == 703776580
    return rows, record

report = {'schema': 'hepta.audit.extended-normal-generation-actions.v1',
    'status': 'RUNNING', 'source': str(SOURCE), 'source_head': HEAD, 'before_source_tree': TREE,
    'composition_parent': COMPOSITION_PARENT, 'fixed_profile': 'agent-extended-v1',
    'source_domain': 'hosted', 'whole_cold_qualified': False, 'whole_worker_qualified': False,
    'whole_native_delivery_qualified': False, 'prior_qualification_transferred': False,
    'native_preseed_executed': False, 'native_preparation_executed': False,
    'normal_authoring_passed': False, 'normal_author_calls': [],
    'limits': {'author_seconds': 180, 'all_authors_and_source_checks_seconds': 2700,
               'hosted_contract_seconds': 180, 'term_wait_seconds': 3,
               'kill_wait_seconds': 3, 'automatic_retries': 0}}
before = None
runner_before = None
captured = {}
allowed = set()
authority_raw = None
normal_after = None
normal_changed_paths = set()
hosted_allowed = {HOSTED_CONTRACT}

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
    require(Path(__file__).absolute() == AUDIT / "observe_extended_prepare.py",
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
PLAN_PIN = {"git_blob":"13b7505ecfc0a17b8a67d884aad3e8f530666461","bytes":69161,"sha256":"24ae5f4cbadac6c25a92a56429a2c47b7f15df9e35060cf6154a60063f244efc"}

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
                "profile": "agent-extended-v1",
                "catalog_sha256": "ecbaecaa9cf622ce7a0c3513a8da9861998176f55c9c45a6bb82b7ff9c22cf29"}
    require(result[paths[0]] == (json.dumps(expected, sort_keys=True,
            separators=(",", ":")) + "\n").encode(), "fixed Extended profile differs")
    require(pin(result[paths[1]]) == {"bytes": 330970, "sha256": expected["catalog_sha256"]},
            "fixed Extended catalogue differs")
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
            plan["fixed_profile"] == "agent-extended-v1", "plan belongs to another source")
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
    roles = json.loads(original_contract)["source_identity"]["roles"]
    require("authoring_authority" not in roles and
            roles.get("seed_entry") == "tools/qualify_hia_selfhost.py:build_seed",
            "initial contract lacks its explicitly hosted source domain")
    report["normal_plan"] = PLAN_PIN
    report["keyword_initial_state"] = {
        "mode": "existing-tracked-exact-source", "paths": list(KEYWORD_PATHS),
        "deleted_or_recreated_to_emulate_absence": False,
        "registration": {name: pin(value) for name, value in registration.items()},
        "initial": {name: {key: names[name][key] for key in
                    ("mode", "git_blob", "bytes", "sha256")} for name in KEYWORD_PATHS}}
    author_call("fixed-extended-catalog", [sys.executable, "-B", "-m",
                "tools.generate_hia_agent_native_contract", "--contract-profile", "agent-extended-v1"])
    require(fixed_contract_bytes() == fixed, "catalog author changed the fixed Extended profile")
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

AUTHOR_OWNER_PIN = {"bytes":2211,"sha256":"9b84d6d87fee681f2a76cb6ea40c961cfd416874336a705253553ffffcd13a5c"}

try:
    setup_runner()
    runner_before = runner_snapshot('RUNNER_BEFORE')
    report['runner_before'] = runner_before
    own_raw = ordinary(AUDIT / 'observe_extended_prepare.py')[0]
    begin = own_raw.index(b'def author_call(label, argv):\n')
    end = own_raw.index(b'def fixed_contract_bytes():\n', begin)
    require(pin(own_raw[begin:end]) == AUTHOR_OWNER_PIN,
            'the complete original author owner differs')
    report['original_author_owner'] = AUTHOR_OWNER_PIN
    report['state_before'] = state(SOURCE)
    require(report['state_before']['head'] == HEAD and report['state_before']['head_tree'] == TREE
            and report['state_before']['status'] == '', 'initial source identity differs')
    before, report['source_before'] = capture('SOURCE_BEFORE', True)
    commit_raw, tree_raw = git('cat-file', 'commit', HEAD), git('cat-file', 'tree', TREE)
    require(blob(commit_raw, 'commit') == HEAD and blob(tree_raw, 'tree') == TREE,
            'actual source commit/tree object bytes differ')
    parents = [line[7:].decode('ascii') for line in commit_raw.split(b'\n\n', 1)[0].splitlines()
               if line.startswith(b'parent ')]
    require(parents == [COMPOSITION_PARENT], 'initial variant has another composition parent')
    report['current_public_source_identity'] = {
        'commit': pin(commit_raw), 'tree': pin(tree_raw), 'parents': parents,
        'complete_initial_files_match_public_git': True}
    initial_contract = ordinary(SOURCE / HOSTED_CONTRACT)[0]
    require(pin(initial_contract) == {
        'bytes': 224212,
        'sha256': '1a57f8f5c86ae20b1d5c267101ce5c88d46a437f89bd6667ca115b1dc02a2dc5'},
        'retained hosted initial declaration differs')
    require(blob(initial_contract) == 'a35bf4e799336fa108a59a0ff80f2c8a8129d0ad',
            'initial hosted declaration Git bytes differ')
    require(len(json.loads(initial_contract)['source_identity']['files']) == 1134,
            'initial declaration provenance differs')
    report['initial_hosted_declaration'] = {
        **pin(initial_contract), 'files': 1134, 'is_current_contract': False,
        'qualification_transferred': False}
    authority_raw = ordinary(SOURCE / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json')[0]
    require(pin(authority_raw) == {
        'bytes': 114992, 'sha256': '0e59205db3c29c552a864f2bc171876eb2fe572facb01a803c74d2f594732924'},
        'the shared explicit native authority resource differs')
    report['authority_before'] = {'path': 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json',
                                 'paths': 1913, **pin(authority_raw)}
    run_normal_authors(before)
    require(report['normal_authors_completed'] == 164 and
            len(report['normal_author_calls']) == 167,
            'original 144+20 plus catalogue/inventory/complete controls differ')
    plan = json.loads(ordinary(AUDIT / 'normal-plan.json')[0])
    expected_writer = plan['hosted_contract']['source']
    writer_raw = ordinary(SOURCE / expected_writer['path'])[0]
    require(pin(writer_raw) == {key: expected_writer[key] for key in ('bytes', 'sha256')}
            and blob(writer_raw) == expected_writer['git_blob'], 'hosted writer source differs')
    require(plan['hosted_contract']['writer'] ==
            ['<fixed-python>', '-B', '-m', 'tools.generate_hia_selfhost_contract'] and
            plan['hosted_contract']['check'] ==
            ['<fixed-python>', '-B', '-m', 'tools.generate_hia_selfhost_contract', '--check'],
            'hosted writer/check argv differs')
    allowed.add(HOSTED_CONTRACT)
    write_stdout, _ = author_call('hosted-contract-write',
        [sys.executable, *plan['hosted_contract']['writer'][1:]])
    after_write, report['source_after_hosted_write'] = capture('SOURCE_AFTER_HOSTED_WRITE', False)
    write_changes = source_changes(normal_after, after_write)
    require(not report['source_after_hosted_write']['errors'] and
            not report['source_after_hosted_write']['unknown'] and
            [row['path'] for row in write_changes] == [HOSTED_CONTRACT],
            'hosted writer changed another output or did not replace its stale declaration')
    contract_raw = ordinary(SOURCE / HOSTED_CONTRACT)[0]
    contract = json.loads(contract_raw)
    roles = contract['source_identity']['roles']
    require('authoring_authority' not in roles and
            roles.get('seed_entry') == 'tools/qualify_hia_selfhost.py:build_seed',
            'normal contract is not in the explicitly hosted domain')
    declared = contract['source_identity']['files']
    require(type(declared) is dict and 'tools/qualify_hia_selfhost.py' in declared
            and HOSTED_CONTRACT not in declared, 'hosted source closure is incomplete or self-referential')
    final_rows = {row['path']: row for row in after_write}
    for name, digest in declared.items():
        require(name in final_rows and final_rows[name]['sha256'] == digest,
                'hosted declared source digest differs: ' + str(name))
    write_receipt = json.loads(write_stdout)
    require(write_receipt['source_domain'] == 'hosted' and write_receipt['mode'] == 'written'
            and write_receipt['source_files'] == len(declared), 'normal hosted writer receipt differs')
    check_stdout, _ = author_call('hosted-contract-check',
        [sys.executable, *plan['hosted_contract']['check'][1:]])
    check_receipt = json.loads(check_stdout)
    require(check_receipt['source_domain'] == 'hosted' and check_receipt['mode'] == 'checked'
            and check_receipt['source_files'] == len(declared), 'normal hosted check receipt differs')
    checked_rows, report['source_after_hosted_check'] = capture('SOURCE_AFTER_HOSTED_CHECK', False)
    require(not report['source_after_hosted_check']['errors'] and
            not report['source_after_hosted_check']['unknown'] and checked_rows == after_write,
            'hosted contract check changed complete generated source')
    report['hosted_contract'] = {'path': HOSTED_CONTRACT, 'git_blob': blob(contract_raw),
                                 **pin(contract_raw), 'declared_source_files': len(declared)}
    report['hosted_contract_calls'] = 2
    require(len(report['normal_author_calls']) == 169, 'unexpected total command count')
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
            require([row['path'] for row in before] == [row['path'] for row in after],
                    'complete final tracked path inventory differs')
            changes = [{'path': a['path'], 'before': b, 'after': a}
                       for b, a in zip(before, after) if 'error' not in a and a != b]
            report['changed_sources'] = changes
            for change in changes:
                value = change['after']
                raw = ordinary(SOURCE / value['path'])[0]
                require(pin(raw) == {key: value[key] for key in ('bytes', 'sha256')},
                        'changed output bytes differ')
                target = OUT / 'generated' / value['path']
                target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                with target.open('xb') as stream:
                    stream.write(raw)
                os.chmod(target, 0o755 if value['mode'] == '100755' else 0o644)
            report['changed_source_bytes_preserved'] = len(changes)
            after_errors = report['source_after']['errors']
            unknown = report['source_after']['unknown']
            report['state_after'] = state(SOURCE)
            report['head_index_unchanged'] = all(report['state_before'][key] == report['state_after'][key]
                                                for key in ('head', 'head_tree', 'index'))
            report['source_modified'] = (True if changes or unknown or not report['head_index_unchanged']
                                          else None if after_errors else False)
            report['all_changes_within_observed_normal_and_hosted_outputs'] = all(
                row['path'] in allowed for row in changes)
            if normal_after is not None:
                hosted_delta = source_changes(normal_after, after)
                report['hosted_contract_changed_sources'] = hosted_delta
                require(all(row['path'] in hosted_allowed for row in hosted_delta),
                        'post-author changes exceeded the sole hosted contract output')
            if report['normal_authoring_passed']:
                report['fixed_profile_after_contract'] = {
                    name: pin(raw) for name, raw in fixed_contract_bytes().items()}
                require(report['fixed_profile_after_contract'] == report['fixed_profile_after_authors'],
                        'fixed profile changed after its normal author')
            report['authority_unchanged'] = (
                ordinary(SOURCE / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json')[0] == authority_raw)
            require(not after_errors and not unknown and
                    report['all_changes_within_observed_normal_and_hosted_outputs'] and
                    report['head_index_unchanged'] and report['authority_unchanged'],
                    'complete final source custody differs')
            manifest = (json.dumps(after, ensure_ascii=False, sort_keys=True,
                                   separators=(',', ':')) + '\n').encode()
            (OUT / 'VARIANT_SOURCE_MANIFEST.json').write_bytes(manifest)
            report['variant_source_manifest'] = pin(manifest)
            report['registration_not_yet_written'] = True
        except BaseException as error:
            post_errors.append({'phase': 'complete-source-after', 'error': repr(error)})
    captured_after = {}
    for path, expected in captured.items():
        try:
            raw, info = ordinary(Path(path))
            actual = {'pin': pin(raw), 'stamp': stamp(info),
                      'physical_identity_required': expected['physical_identity_required']}
            captured_after[path] = actual
            require(actual['pin'] == expected['pin'], 'captured input bytes differ')
            require(not expected['physical_identity_required'] or actual['stamp'] == expected['stamp'],
                    'captured input physical identity differs')
        except BaseException as error:
            post_errors.append({'phase': 'captured-input-after', 'path': path, 'error': repr(error)})
    report['captured_inputs_before'] = captured
    report['captured_inputs_after'] = captured_after
    report['all_captured_inputs_attempted'] = True
    if runner_before is not None:
        try:
            report['runner_after'] = runner_snapshot('RUNNER_AFTER')
            report['runner_unchanged'] = report['runner_after'] == runner_before
            require(report['runner_unchanged'], 'runner source changed')
        except BaseException as error:
            post_errors.append({'phase': 'runner-after', 'error': repr(error)})
    if report['status'] == 'PASS' and not post_errors:
        try:
            env['GIT_INDEX_FILE'] = str(OUT / 'prepared.index')
            git('read-tree', TREE)
            for row in changes:
                value = row['after']
                actual_blob = git('hash-object', '-w', '--', value['path']).decode().strip()
                require(actual_blob == value['git_blob'], 'final output Git blob differs')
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
        'status', 'source_head', 'before_source_tree', 'prepared_tree',
        'normal_authors_completed', 'hosted_contract_calls', 'wall_seconds',
        'whole_cold_qualified')}, sort_keys=True), flush=True)
raise SystemExit(0 if report['status'] == 'PASS' else 1)
