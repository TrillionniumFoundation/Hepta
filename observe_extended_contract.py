"""Rebind one actual Extended source to the reviewed cold-observer source relation.

Run only the original 23 source controls, two complete generated-source controls,
and the normal hosted contract writer/check. Preserve the actual 164-author
outputs as inputs. No native preparation, cold replay, or Worker execution.
"""
from pathlib import Path
import argparse, base64, copy, gzip, hashlib, importlib.metadata, json, os, platform, re, signal
import stat, subprocess, sys, time, traceback

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--source", required=True, type=Path)
parser.add_argument("--audit-root", required=True, type=Path)
parser.add_argument("--evidence", required=True, type=Path)
args = parser.parse_args()
SOURCE, AUDIT, OUT = args.source.absolute(), args.audit_root.absolute(), args.evidence.absolute()
TMP = OUT / "tmp"
HEAD = "d6615c289d26c4cda5938a7c3e31f56018b8ec9d"
TREE = "e04f77cf298b581701c749118085b77b5035ab4e"
COMPOSITION_PARENT = "257f9665bbd2eb1db3ea2ad0680ced891455d351"
FILES, SOURCE_BYTES = 11228, 704472110
RUNNER_BRANCH = "audit/hia-extended-d661-contract-controls-38b4-v1"
RUNNER_FILES = (".github/workflows/hia-extended-contract-controls.yml",
                "observe_extended_contract.py", "source-plan.json")
HOSTED_CONTRACT = "docs/HIA_SELFHOST_CORE_SUPPORT.json"
TRANSPORT_SOURCE = "tools/hia_cold_native_transport_evidence.py"
TRANSPORT_TEST = "tests/test_hia_cold_native_transport_control_sources.py"
if OUT.exists():
    raise ValueError("unique evidence directory must be absent")
os.umask(0o022)
OUT.mkdir(mode=0o700, parents=True)
TMP.mkdir(mode=0o700)
os.environ.update(TMPDIR=str(TMP), PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1")
sys.dont_write_bytecode = True
(OUT / "DRIVER.py").write_bytes(Path(__file__).read_bytes())
started = time.monotonic()
env = dict(os.environ)
for key in ("PYTHONPATH", "PYTHONHOME", "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE",
            "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES"):
    env.pop(key, None)
env.update(PYTHONDONTWRITEBYTECODE="1", GIT_OPTIONAL_LOCKS="0", GIT_NO_LAZY_FETCH="1",
           GIT_TERMINAL_PROMPT="0", GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null",
           TMPDIR=str(TMP))
physical_maps = {}
before = after_write = None
runner_before = None
initial_state = None
fixed = authority_raw = None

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
            row.update(git_blob=actual, **pin(raw))
            physical[relative.as_posix()] = stamp(info)
        except BaseException as error:
            row['error'] = type(error).__name__ + ': ' + str(error)
            errors.append({'path': relative.as_posix(), 'error': row['error']})
        rows.append(row)
    rows.sort(key=lambda row: row['path'])
    assert len(rows) == FILES
    unknown = [raw.decode() for raw in git('ls-files', '--others', '-z').split(b'\0') if raw]
    raw = (json.dumps(rows, sort_keys=True, indent=2) + '\n').encode()
    (OUT / (label + '.json.gz')).write_bytes(gzip.compress(raw, mtime=0))
    record = {'path': label + '.json.gz', 'files': len(rows), 'errors': errors,
              'unknown': unknown, 'source_bytes': sum(row.get('bytes', 0) for row in rows), **pin(raw)}
    physical_maps[label] = physical
    physical_raw = canonical(physical)
    (OUT / (label + '.physical.json.gz')).write_bytes(gzip.compress(physical_raw, mtime=0))
    record['physical_map'] = pin(physical_raw)
    if original:
        assert not errors and not unknown and record['source_bytes'] == SOURCE_BYTES
    return rows, record


def require(condition, message):
    if not condition:
        raise ValueError(message)

def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()

def blob(raw, kind="blob"):
    return hashlib.sha1(kind.encode() + b" " + str(len(raw)).encode() + b"\0" + raw).hexdigest()

report = {"schema": "hepta.hia.extended-contract-source-observation.v1",
    "status": "RUNNING", "source_head": HEAD, "before_source_tree": TREE,
    "composition_parent": COMPOSITION_PARENT, "fixed_profile": "agent-extended-v1",
    "source_domain": "hosted", "normal_author_calls": [], "controls": [],
    "normal_164_authors_reexecuted": False, "native_preseed_executed": False,
    "native_preparation_executed": False, "cold_executed": False,
    "worker_executed": False, "prior_qualification_transferred": False,
    "whole_cold_qualified": False, "whole_worker_qualified": False,
    "limits": {"call_seconds": 180, "term_seconds": 3, "kill_reap_seconds": 3,
               "whole_seconds": 2700, "automatic_retries": 0}}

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
    require(sys.platform == "linux" and sys.version_info[:3] == (3, 12, 12) and platform.machine() == "x86_64",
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
    require(Path(__file__).absolute() == AUDIT / "observe_extended_contract.py",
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


PLAN_PIN = {"bytes":4379,"git_blob":"df8a31f63f2387c88da8ca8575a1f36ca7006cd7","sha256":"f4073e047adcfa0bf3191de59771154c2fbf328937484ccfa3a0387615e663d6"}
OWNER_PIN = {"bytes":2211,"sha256":"9b84d6d87fee681f2a76cb6ea40c961cfd416874336a705253553ffffcd13a5c"}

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



def require_capture(record):
    require(not record["errors"] and not record["unknown"], "complete source custody failed")

def require_control(stderr, count):
    matches = re.findall(rb"\nRan ([0-9]+) tests? in ([0-9.]+)s\n", stderr)
    require(len(matches) == 1 and int(matches[0][0]) == count
            and re.search(rb"\nOK\s*$", stderr) is not None,
            "original source test count, no-skip result, or completion differs")

try:
    setup_runner()
    runner_before = runner_snapshot("RUNNER_BEFORE")
    report["runner_before"] = runner_before
    own_raw = ordinary(AUDIT / "observe_extended_contract.py")[0]
    owner_start = own_raw.index(b"def author_call(label, argv):\n")
    owner_end = own_raw.index(b"def fixed_contract_bytes():\n", owner_start)
    require(pin(own_raw[owner_start:owner_end]) == OWNER_PIN, "original complete process owner differs")
    plan_raw = ordinary(AUDIT / "source-plan.json")[0]
    require(pin(plan_raw) == {k: PLAN_PIN[k] for k in ("bytes", "sha256")}
            and blob(plan_raw) == PLAN_PIN["git_blob"], "fixed plan bytes differ")
    plan = json.loads(plan_raw)
    require(plan["source_commit"] == HEAD and plan["source_tree"] == TREE
            and plan["composition_parent"] == COMPOSITION_PARENT
            and plan["source_files"] == FILES and plan["source_bytes"] == SOURCE_BYTES,
            "plan source identity differs")
    report["plan"] = PLAN_PIN
    report["original_owner"] = OWNER_PIN
    initial_state = state(SOURCE)
    require(initial_state["head"] == HEAD and initial_state["head_tree"] == TREE
            and initial_state["status"] == "", "initial source identity differs")
    report["state_before"] = initial_state
    commit_raw, tree_raw = git("cat-file", "commit", HEAD), git("cat-file", "tree", TREE)
    require(blob(commit_raw, "commit") == HEAD and blob(tree_raw, "tree") == TREE,
            "source raw commit/tree hash differs")
    parents = [line[7:].decode("ascii") for line in commit_raw.split(b"\n\n", 1)[0].splitlines()
               if line.startswith(b"parent ")]
    require(parents == plan["exact_parents"] and COMPOSITION_PARENT in parents,
            "actual source direct parents differ")
    report["actual_source_objects"] = {"commit": pin(commit_raw), "tree": pin(tree_raw), "parents": parents}
    before, report["source_before"] = capture("SOURCE_BEFORE", True)
    require_capture(report["source_before"])
    before_by_path = {row["path"]: row for row in before}
    fixed = fixed_contract_bytes()
    authority_raw = ordinary(SOURCE / "docs/HIA_NATIVE_SOURCE_AUTHORITY.json")[0]
    authority = json.loads(authority_raw)
    require(authority["schema"] == "hepta.hia.native-source-authority.v1"
            and len(authority["paths"]) == 1913
            and authority["paths"] == sorted(set(authority["paths"])), "original authority differs")
    report["fixed_inputs_before"] = {name: pin(raw) for name, raw in fixed.items()}
    report["authority_before"] = {**pin(authority_raw), "paths": 1913}
    original_contract_raw = ordinary(SOURCE / HOSTED_CONTRACT)[0]
    old_pin = plan["old_contract"]
    require(pin(original_contract_raw) == {k: old_pin[k] for k in ("bytes", "sha256")}
            and blob(original_contract_raw) == old_pin["git_blob"], "original observed contract differs")
    original_contract = json.loads(original_contract_raw)
    old_declared = original_contract["source_identity"]["files"]
    require(len(old_declared) == 5308 and TRANSPORT_SOURCE in old_declared
            and TRANSPORT_TEST not in old_declared and HOSTED_CONTRACT not in old_declared,
            "fixed hosted contract input domain differs")
    stale = sorted(name for name, digest in old_declared.items()
                   if name not in before_by_path or before_by_path[name]["sha256"] != digest)
    require(stale == [TRANSPORT_SOURCE], "initial declaration is stale outside the one reviewed input")
    report["stale_prior_contract_inputs"] = stale
    for change in plan["changes"]:
        actual = before_by_path[change["path"]]
        expected = change["after"]
        require(actual["mode"] == expected["mode"] and actual["bytes"] == expected["size"]
                and actual["git_blob"] == expected["sha"] and actual["sha256"] == change["sha256"],
                "reviewed source selection differs")
    for group in plan["controls"]:
        argv = [sys.executable, "-B", "tools/run_hia_unittest_gate.py", *group["selectors"]]
        _, stderr = author_call(group["name"], argv)
        require_control(stderr, group["expected_tests"])
        report["controls"].append({"name": group["name"], "run": group["expected_tests"],
                                   "skipped": 0, "errors": 0})
    after_controls, report["source_after_controls"] = capture("SOURCE_AFTER_CONTROLS", True)
    require_capture(report["source_after_controls"])
    require(after_controls == before and physical_maps["SOURCE_AFTER_CONTROLS"] ==
            physical_maps["SOURCE_BEFORE"], "read-only controls changed source bytes or physical identity")
    require(state(SOURCE) == initial_state, "source controls changed Git identity")
    writer = plan["writer"]
    writer_raw = ordinary(SOURCE / writer["path"])[0]
    require(pin(writer_raw) == {k: writer[k] for k in ("bytes", "sha256")}
            and blob(writer_raw) == writer["git_blob"], "normal hosted writer source differs")
    require(writer["argv"] == ["<fixed-python>", "-B", "-m", "tools.generate_hia_selfhost_contract"]
            and writer["check_argv"] ==
                ["<fixed-python>", "-B", "-m", "tools.generate_hia_selfhost_contract", "--check"],
            "normal hosted writer argv differs")
    write_stdout, _ = author_call("hosted-contract-write", [sys.executable, *writer["argv"][1:]])
    after_write, report["source_after_hosted_write"] = capture("SOURCE_AFTER_HOSTED_WRITE", False)
    require_capture(report["source_after_hosted_write"])
    delta = source_changes(before, after_write)
    require([row["path"] for row in delta] == [HOSTED_CONTRACT], "writer changed an unowned output")
    require(all(physical_maps["SOURCE_AFTER_HOSTED_WRITE"][name] == value
                for name, value in physical_maps["SOURCE_BEFORE"].items() if name != HOSTED_CONTRACT),
            "writer changed another physical source input")
    contract_raw = ordinary(SOURCE / HOSTED_CONTRACT)[0]
    contract = json.loads(contract_raw)
    roles = contract["source_identity"]["roles"]
    declared = contract["source_identity"]["files"]
    require("authoring_authority" not in roles
            and roles.get("seed_entry") == "tools/qualify_hia_selfhost.py:build_seed",
            "contract source domain changed")
    expected_contract = copy.deepcopy(original_contract)
    expected_contract["source_identity"]["files"][TRANSPORT_SOURCE] = before_by_path[TRANSPORT_SOURCE]["sha256"]
    require(contract == expected_contract, "normal contract changed beyond the exact reviewed source digest")
    final_by_path = {row["path"]: row for row in after_write}
    require(type(declared) is dict and len(declared) == 5308 and HOSTED_CONTRACT not in declared,
            "normal complete hosted input domain differs")
    for name, digest in declared.items():
        require(name in final_by_path and final_by_path[name]["sha256"] == digest,
                "declared current source hash differs: " + name)
    written = json.loads(write_stdout)
    require(written["source_domain"] == "hosted" and written["mode"] == "written"
            and written["source_files"] == len(declared), "normal writer receipt differs")
    check_stdout, _ = author_call("hosted-contract-check", [sys.executable, *writer["check_argv"][1:]])
    checked = json.loads(check_stdout)
    require(checked["source_domain"] == "hosted" and checked["mode"] == "checked"
            and checked["source_files"] == len(declared), "normal check receipt differs")
    report["hosted_contract"] = {"path": HOSTED_CONTRACT, **pin(contract_raw),
                                "git_blob": blob(contract_raw), "declared_source_files": len(declared)}
    require(len(report["normal_author_calls"]) == 4 and len(report["controls"]) == 2,
            "unexpected command count")
    report["status"] = "PASS"
except BaseException:
    report["exception"] = traceback.format_exc()
    report["status"] = "FAIL"
finally:
    errors = []
    try:
        if before is not None:
            final, report["source_after"] = capture("SOURCE_AFTER", False)
            require_capture(report["source_after"])
            delta = source_changes(before, final)
            require(all(row["path"] == HOSTED_CONTRACT for row in delta), "final mutation outside hosted output")
            report["changed_sources"] = [{"path": row["path"], "before": before_by_path[row["path"]],
                                         "after": row} for row in delta]
            if report["status"] == "PASS":
                require(final == after_write and physical_maps["SOURCE_AFTER"] ==
                        physical_maps["SOURCE_AFTER_HOSTED_WRITE"], "normal --check changed source")
            require(all(physical_maps["SOURCE_AFTER"][name] == value
                        for name, value in physical_maps["SOURCE_BEFORE"].items() if name != HOSTED_CONTRACT),
                    "non-output source physical identity changed")
            require(fixed_contract_bytes() == fixed
                    and ordinary(SOURCE / "docs/HIA_NATIVE_SOURCE_AUTHORITY.json")[0] == authority_raw,
                    "fixed profile or authority changed")
            current = state(SOURCE)
            require(all(current[k] == initial_state[k] for k in ("head", "head_tree", "index")),
                    "source HEAD/tree/index changed")
            report["state_after"] = current
            report["fixed_profile_unchanged"] = report["authority_unchanged"] = True
            for row in delta:
                target = OUT / "generated" / row["path"]
                target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                raw = ordinary(SOURCE / row["path"])[0]
                require(blob(raw) == row["git_blob"], "changed output capture differs")
                target.write_bytes(raw)
                os.chmod(target, 0o644)
            manifest = (json.dumps(final, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()
            (OUT / "VARIANT_SOURCE_MANIFEST.json").write_bytes(manifest)
            report["variant_source_manifest"] = {**pin(manifest), "git_blob": blob(manifest)}
            report["registration_not_yet_written"] = True
    except BaseException:
        errors.append({"phase": "source-after", "exception": traceback.format_exc()})
    if runner_before is not None:
        try:
            report["runner_after"] = runner_snapshot("RUNNER_AFTER")
            require(report["runner_after"] == runner_before, "runner identity changed")
            report["runner_unchanged"] = True
        except BaseException:
            errors.append({"phase": "runner-after", "exception": traceback.format_exc()})
    if report["status"] == "PASS" and not errors:
        try:
            env["GIT_INDEX_FILE"] = str(OUT / "prepared.index")
            git("read-tree", TREE)
            for row in delta:
                actual = git("hash-object", "-w", "--", row["path"]).decode().strip()
                require(actual == row["git_blob"], "actual output Git object differs")
                git("update-index", "--add", "--cacheinfo", row["mode"], actual, row["path"])
            report["prepared_tree"] = git("write-tree").decode().strip()
        except BaseException:
            errors.append({"phase": "prepared-tree", "exception": traceback.format_exc()})
        finally:
            env.pop("GIT_INDEX_FILE", None)
    if errors:
        report["status"] = "FAIL"
    report["postflight_errors"] = errors
    report["wall_seconds"] = time.monotonic() - started
    save()
    print(json.dumps(report, sort_keys=True), flush=True)
    for call in report["normal_author_calls"]:
        for channel in ("stdout", "stderr"):
            raw = (OUT / call[channel]["path"]).read_bytes()
            if len(raw) <= 262144:
                print("HIA_ORIGINAL_STREAM " + json.dumps({"label": call["label"], "channel": channel,
                    **pin(raw), "base64": base64.b64encode(raw).decode("ascii")}, sort_keys=True), flush=True)
            else:
                print("HIA_ORIGINAL_STREAM_IN_ARTIFACT " + json.dumps({
                    "label": call["label"], "channel": channel, **pin(raw)}, sort_keys=True), flush=True)
raise SystemExit(0 if report["status"] == "PASS" else 1)
