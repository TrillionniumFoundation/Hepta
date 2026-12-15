"""Observe the exact composed native source: 65 original unit controls and seven read-only checks."""
from pathlib import Path
import argparse, gzip, hashlib, importlib.metadata, json, os, platform
import re, signal, stat, subprocess, sys, time, traceback

HEAD = "dd537b5c25501bb2215026d42e6c06ff602bc53f"
TREE = "6f9be9ed84742ac9f2709fedd94c752179414859"
GROUPS = (
    ("arm64-source", ("tests.test_hia_arm64_scalar",), 15),
    ("retained-scalar", ("tests.test_hia_scalar_leaf",
        "tests.test_hia_scalar_leaf_immediates",
        "tests.test_hia_selfhost_scalar_shared"), 35),
    ("input-identity", ("tests.test_hia_verified_input_identity",), 7),
    ("retained-discovery", ("tests.test_hia_agent_tool_discovery",), 6),
    ("generated-consistency", (
        "tests.test_hia_agent_schema_native.AgentSchemaSourceTests.test_generated_source_matches_catalog",
        "tests.test_hia_agent_schema_native.AgentSchemaSourceTests.test_transitive_catalog_derived_sources_match",
    ), 2),
)
CHECKS = (
    ("release-source-dependencies", "tools.hia_native_release_dependencies", ("--check-source-files",)),
    ("worker-native-authority-check", "tools.generate_hia_native_worker_sources",
     ("--native-source-authority", "@source@/docs/HIA_NATIVE_SOURCE_AUTHORITY.json",
      "--ndu-profile", "current-composition-ndu-v1", "--check")),
    ("source_release_cold_admit-check", "tools.generate_hia_source_release_cold_admit",
     ("--contract-root", "@source@", "--native-source-authority",
      "@source@/docs/HIA_NATIVE_SOURCE_AUTHORITY.json", "--check")),
    ("cold_report_admit-check", "tools.generate_hia_cold_report_admit",
     ("--contract-root", "@source@", "--native-source-authority",
      "@source@/docs/HIA_NATIVE_SOURCE_AUTHORITY.json", "--check")),
    ("release-stage-recipes-check", "tools.generate_hia_release_stage_recipes", ("--check",)),
    ("source-qualification-phases-check", "tools.generate_hia_cold_source_phase_plans",
     ("--source", "@source@", "--check")),
    ("release-contract-check", "tools.generate_hia_selfhost_contract", ("--check",)),
)
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--source", required=True, type=Path)
parser.add_argument("--evidence", required=True, type=Path)
args = parser.parse_args()
SOURCE, OUT = args.source.absolute(), args.evidence.absolute()
if OUT.exists():
    raise ValueError("new observation directory must be absent")
OUT.mkdir(parents=True, mode=0o700)
TMP = OUT / "tmp"
TMP.mkdir(mode=0o700)
os.environ.update(TMPDIR=str(TMP), PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1")
sys.dont_write_bytecode = True
START = time.monotonic()
report = {"schema": "hepta.hia.composed-source-controls.v1",
          "head": HEAD, "tree": TREE, "passed": False, "calls": [],
          "scope": __doc__, "platform": platform.platform(), "python": sys.version,
          "run_id": os.environ.get("GITHUB_RUN_ID"),
          "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
          "runner_head": os.environ.get("GITHUB_SHA"),
          "group_deadline_seconds": 180, "term_grace_seconds": 3,
          "kill_reap_seconds": 3, "source_unchanged": False,
          "check_deadline_seconds": 120, "expected_unit_tests": 65,
          "expected_read_only_checks": 7, "normal_authors_rerun": False,
          "whole_cold_qualified": False, "worker_qualified": False,
          "extended_qualified": False, "deployment_performed": False}
(OUT / "DRIVER.py").write_bytes(Path(__file__).read_bytes())

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def save():
    report["wall_seconds"] = time.monotonic() - START
    (OUT / "RESULT.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")

def git(*words):
    result = subprocess.run(["git", "-C", str(SOURCE), *words],
        stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
    if result.returncode:
        raise ValueError("source Git observation failed: " + result.stderr.decode(errors="replace"))
    return result.stdout

def source_map():
    if git("rev-parse", "HEAD").decode().strip() != HEAD:
        raise ValueError("product HEAD differs")
    if git("rev-parse", "HEAD^{tree}").decode().strip() != TREE:
        raise ValueError("product tree differs")
    if git("status", "--porcelain=v1", "--untracked-files=no"):
        raise ValueError("tracked product source is dirty")
    rows = []
    for record in git("ls-tree", "-r", "-z", "--full-tree", HEAD).split(b"\0"):
        if not record:
            continue
        metadata, name = record.split(b"\t", 1)
        mode, kind, expected = metadata.decode().split(" ")
        path = SOURCE / name.decode()
        if kind != "blob" or mode not in ("100644", "100755") or path.is_symlink():
            raise ValueError("unsupported source entry")
        before = path.stat()
        if not stat.S_ISREG(before.st_mode):
            raise ValueError("source entry is not ordinary")
        raw, after = path.read_bytes(), path.stat()
        physical = lambda s: [s.st_dev, s.st_ino, s.st_size,
            s.st_mtime_ns, s.st_ctime_ns, stat.S_IMODE(s.st_mode)]
        actual = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        if (physical(before) != physical(after) or len(raw) != before.st_size
                or actual != expected or bool(before.st_mode & 0o111) != (mode == "100755")):
            raise ValueError("source bytes, mode or physical identity differ: " + str(path))
        rows.append({"path": name.decode(), "mode": mode, "git_blob": actual,
                     **pin(raw), "physical": physical(before)})
    if len(rows) != 11228 or sum(x["bytes"] for x in rows) != 703815525:
        raise ValueError("complete source inventory differs")
    return rows

def retain_map(name, rows):
    raw = (json.dumps(rows, sort_keys=True, separators=(",", ":")) + "\n").encode()
    packed = gzip.compress(raw, mtime=0)
    (OUT / name).write_bytes(packed)
    return {"expanded": pin(raw), "compressed": pin(packed)}

def run_group(name, selectors, count, *, argv=None, timeout=180):
    directory = OUT / name
    directory.mkdir(mode=0o700)
    argv = ([sys.executable, "-B", "tools/run_hia_unittest_gate.py", *selectors]
            if argv is None else argv)
    record = {"name": name, "argv": argv, "expected_tests": count, "started": True,
              "kind": "unit" if count is not None else "read-only-check",
              "timeout_seconds": timeout, "term_grace_seconds": 3, "kill_reap_seconds": 3}
    report["calls"].append(record)
    save()
    begin, timed = time.monotonic(), False
    with (directory / "stdout").open("xb") as stdout, (directory / "stderr").open("xb") as stderr:
        child = subprocess.Popen(argv, cwd=SOURCE, env=os.environ.copy(),
            stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr, start_new_session=True)
        try:
            code = child.wait(timeout=timeout)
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
    out, err = (directory / "stdout").read_bytes(), (directory / "stderr").read_bytes()
    matches = re.findall(rb"\nRan ([0-9]+) tests? in ([0-9.]+)s\n", err)
    actual = int(matches[-1][0]) if len(matches) == 1 else None
    skipped = sum(int(n) for n in re.findall(rb"\bskipped=([0-9]+)\b", err))
    plain_ok = bool(re.search(rb"(?m)^OK[ \t]*$", err))
    unit_ok = (count is None or (actual == count and skipped == 0 and plain_ok))
    record.update(returncode=code, timed_out=timed, wall_seconds=time.monotonic() - begin,
        leader_reaped=child.returncode is not None, process_group_absent=absent,
        echild=echild, waitpid=waitpid, stdout=pin(out), stderr=pin(err), actual_tests=actual,
        skipped=skipped if count is not None else None,
        unittest_ok=plain_ok if count is not None else None,
        passed=code == 0 and not timed and absent and echild and unit_ok)
    (directory / "CALL.json").write_text(json.dumps(record, sort_keys=True, indent=2) + "\n")
    save()
    print(json.dumps(record, sort_keys=True), flush=True)

before = None
try:
    if sys.version_info[:3] != (3, 14, 10):
        raise ValueError("the original observed CPython version differs")
    versions = {"setuptools": "78.1.1", "wheel": "0.46.3",
                "z3-solver": "4.15.4.0", "jsonschema": "4.26.0"}
    report["dependencies"] = {k: importlib.metadata.version(k) for k in versions}
    if report["dependencies"] != versions:
        raise ValueError("pinned prerequisites differ")
    before = source_map()
    report["source_before"] = retain_map("source-before.json.gz", before)
    expected = {"schema": "hepta.hia.agent.installed-contract-profile.v1",
        "profile": "native-c703-v1",
        "catalog_sha256": "5fa3f5dd168df0eb4c3017df5326d916da0983ccc70c9ad2f4d862bb9913ca68"}
    profile = (SOURCE / "docs/HIA_AGENT_NATIVE_CONTRACT_PROFILE.json").read_bytes()
    catalog = (SOURCE / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json").read_bytes()
    if (profile != (json.dumps(expected, sort_keys=True, separators=(",", ":")) + "\n").encode()
            or len(catalog) != 237692 or hashlib.sha256(catalog).hexdigest() != expected["catalog_sha256"]):
        raise ValueError("fixed C703 profile or catalog differs")
    report["fixed_profile"] = expected
    save()
    for group in GROUPS:
        run_group(*group)
    for label, module, parameters in CHECKS:
        parameters = [x.replace("@source@", str(SOURCE)) for x in parameters]
        expression = ("import sys,runpy;sys.path.insert(0," + repr(str(SOURCE)) + ");"
                      "sys.argv=[" + repr(module) + "]+ " + repr(parameters) + ";"
                      "runpy.run_module(" + repr(module) + ",run_name='__main__')")
        run_group(label, (), None,
                  argv=[sys.executable, "-I", "-B", "-c", expression], timeout=120)
except BaseException:
    report["exception"] = traceback.format_exc()
finally:
    try:
        after = source_map()
        report["source_after"] = retain_map("source-after.json.gz", after)
        report["source_unchanged"] = before is not None and after == before
    except BaseException:
        report["source_after_exception"] = traceback.format_exc()
    report["passed"] = ("exception" not in report and report["source_unchanged"]
        and len(report["calls"]) == len(GROUPS) + len(CHECKS)
        and all(x.get("passed") for x in report["calls"]))
    save()
    print(json.dumps(report, sort_keys=True), flush=True)
raise SystemExit(0 if report["passed"] else 1)
