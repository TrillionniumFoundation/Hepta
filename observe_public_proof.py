"""Run one bounded current public-proof observation with complete failure custody."""
from pathlib import Path
import argparse, ast, gzip, hashlib, importlib.metadata, importlib.util, io, json, os
import signal, stat, subprocess, sys, time, traceback, zipfile
HEAD = "543a768696b786795446be491652a0afc5970c44"
TREE = "024ff810fb265a476aa01d1e32d284ea3a3f0dd1"
SOURCE_FILES = 11229
SOURCE_BYTES = 703909518
OBSERVER_PATH = "tools/build_hia_current_composition_public_proof.py"
OBSERVER_SHA256 = "23c10c1827652f31696cf16e5ebf4e24b65079a1ef9ea7eee4766bbcee8ea5e9"
OWNER_SHA256 = "36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2"
AGGREGATE_SECONDS = 900
ROOT_ROWS = [
  {
    "name": "hia-seed-assembly",
    "bytes": 2253647,
    "sha256": "671a968198e651e79e87a17a1ca3cf2fddcfaaf37572666479b9057ff670968c",
    "git_blob": "d158dc426261df61635677f0a862cd93c7cf0fc6"
  },
  {
    "name": "hia-seed-projector",
    "bytes": 418284,
    "sha256": "bded06c364aa15811da6f3d005b31e06342df6261705db636692d73f41e37369",
    "git_blob": "bb7477ab9733433b89bcb825346544abdb82e0a0"
  },
  {
    "name": "hia-seed-backend",
    "bytes": 150975,
    "sha256": "d7d02d3dcd889c18e95645857df2b36871319ed11734df2ab4d9a8f42a1b66fb",
    "git_blob": "c48a3608c635c4e4054f6495df3e954cc4024844"
  },
  {
    "name": "hia-seed-filter-pack",
    "bytes": 14373,
    "sha256": "bd9f7c5d09a044737c549f860a581bb44e9d5e007fd9dd1ce15524cafff918f0",
    "git_blob": "f6a53305dc9ff5e92cd183f23d06155104973ee8"
  },
  {
    "name": "hia-cold-qualification-driver",
    "bytes": 334723,
    "sha256": "fdc5fc15f0f46e91553973fa5c55fc72e2f35630639a7674d894b404996b3b97",
    "git_blob": "4aa142ff27ad22c205aa3be6420543fe767972cd"
  },
  {
    "name": "hia-independent-subprocess",
    "bytes": 155730,
    "sha256": "85d1e1a6b05351a4bc35ec210b69fa86d32ea7f63dfb629c477d93af606ee99b",
    "git_blob": "c6628c3cb45c245c02cfe3d529142cfed7f2c71b"
  },
  {
    "name": "hia-cold-process-owner",
    "bytes": 171178,
    "sha256": "73760d10a5084b3cf4b87385ef3f9432c9f15fa96caab699134b484ca710bcb3",
    "git_blob": "07d5c2961e0a632056555a67c871adb161a9bb9f"
  }
]
ARCHIVE_PIN = {"bytes": 358303, "sha256": "bc530b57dd9ed9a9dc7e42c59381af570a1e8c79bcd5796f1390222d1cc6c95c"}
CUSTODY_PIN = {"bytes": 7853, "sha256": "510122d24fd42c77a53f84e7b54f0f59b8eb75d7e935754ca4e2d61a8f50daf2"}
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--source", required=True, type=Path)
parser.add_argument("--evidence", required=True, type=Path)
args = parser.parse_args()
SOURCE, OUT = args.source.resolve(strict=True), args.evidence.absolute()
if OUT.exists() or OUT.is_relative_to(SOURCE):
    raise ValueError("new evidence directory must be absent and outside product")
OUT.mkdir(parents=True, mode=0o700)
TMP = OUT / "tmp"
TMP.mkdir(mode=0o700)
os.environ.update(TMPDIR=str(TMP), PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1")
sys.dont_write_bytecode = True
START = time.monotonic()
report = {"schema": "hepta.audit.current-public-proof-owner-observation.v1",
          "source_head": HEAD, "source_tree": TREE, "passed": False,
          "source_unchanged": False, "inputs_unchanged": False,
          "run_id": os.environ.get("GITHUB_RUN_ID"),
          "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
          "runner_head": os.environ.get("GITHUB_SHA"),
          "aggregate_seconds": AGGREGATE_SECONDS,
          "aggregate_scope": "180 admission plus four independent original 180-second components",
          "native_call_seconds": 120, "component_seconds": 180,
          "flat_observation_seconds": 20, "seed_call_seconds": 30,
          "cleanup_seconds": 3, "cold_qualification_executed": False,
          "whole_native_release_qualified": False, "worker_qualified": False,
          "historical_qualification_transferred": False}
(OUT / "DRIVER.py").write_bytes(Path(__file__).read_bytes())
def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
def wire(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
def save():
    report["wall_seconds"] = time.monotonic() - START
    (OUT / "RESULT.json").write_bytes(wire(report))
def require(ok, message):
    if not ok:
        raise ValueError(message)
def stamp(info):
    return [info.st_dev, info.st_ino, info.st_mode, info.st_nlink,
            info.st_size, info.st_mtime_ns, info.st_ctime_ns]
def load_source(name, path, expected):
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and not path.is_symlink() and before.st_nlink == 1,
            "source is not one regular file")
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == expected and stamp(before) == stamp(path.lstat()),
            "complete source bytes or physical identity changed")
    ast.parse(raw)
    module = importlib.util.module_from_spec(importlib.util.spec_from_file_location(name, path))
    sys.modules[name] = module
    exec(compile(raw, str(path), "exec", dont_inherit=True), vars(module))
    require(path.read_bytes() == raw and stamp(before) == stamp(path.lstat()),
            "source changed while loaded")
    return module
def source_view(module, original=None):
    value = module.source_snapshot(SOURCE, HEAD,
        reference_files=None if original is None else original["source"]["files"], strict=False)
    physical, errors = {}, list(value["errors"])
    for row in value["files"]:
        name = row["path"]
        try:
            raw, info = module.ordinary_read(SOURCE / name)
            physical[name] = stamp(info)
            require(pin(raw) == {key: row[key] for key in ("bytes", "sha256")},
                    "bytes changed before physical capture")
        except BaseException as error:
            errors.append({"path": name, "error": type(error).__name__ + ": " + str(error)})
    if (len(value["files"]) != SOURCE_FILES or value["state"].get("tree") != TREE
            or sum(row.get("bytes", 0) for row in value["files"]) != SOURCE_BYTES):
        errors.append({"inventory": "complete source domain or tree differs"})
    return {"source": value, "physical": physical, "errors": errors,
            "all_original_sources_attempted": True}
def retain(name, value):
    raw = wire(value)
    packed = gzip.compress(raw, compresslevel=6, mtime=0)
    (OUT / name).write_bytes(packed)
    return {"expanded": pin(raw), "compressed": pin(packed)}
input_before = {}
def admit_input(path):
    raw = path.read_bytes()
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and not path.is_symlink() and info.st_nlink == 1,
            "input is not one regular file")
    row = {**pin(raw), "physical": stamp(info)}
    require(path not in input_before or input_before[path] == row, "input changed between reads")
    input_before[path] = row
    return raw
module = None
before = None
primary = None
owner_result = None

try:
    require(sys.version_info[:3] == (3, 14, 10), "original CPython version differs")
    expected = {"setuptools": "78.1.1", "wheel": "0.46.3",
                "z3-solver": "4.15.4.0", "jsonschema": "4.26.0"}
    report["dependencies"] = {name: importlib.metadata.version(name) for name in expected}
    require(report["dependencies"] == expected, "original pinned dependencies differ")
    module = load_source("_audited_current_public_proof", SOURCE / OBSERVER_PATH, OBSERVER_SHA256)
    before = source_view(module)
    report["source_before"] = retain("SOURCE_BEFORE.json.gz", before)
    require(not before["errors"], "complete initial source observation differs")
    report["original_public_proof_body"] = module.checked_public_proof_body(
        lambda name: (SOURCE / name).read_bytes())
    inputs = OUT / "inputs"
    roots = inputs / "roots"
    roots.mkdir(parents=True, mode=0o700)
    for name, expected in (("bootstrap-originals.zip", ARCHIVE_PIN), ("CUSTODY.json", CUSTODY_PIN)):
        original = Path(__file__).resolve().parent / "roots" / name
        raw = original.read_bytes()
        require(pin(raw) == expected, "original public bootstrap input differs")
        target = inputs / name
        target.write_bytes(raw)
        target.chmod(0o400)
        admit_input(target)
    archive = inputs / "bootstrap-originals.zip"
    with zipfile.ZipFile(io.BytesIO(archive.read_bytes())) as packed:
        require(len(packed.infolist()) == 7
                and set(packed.namelist()) == {row["name"] for row in ROOT_ROWS},
                "complete original seven-member archive differs")
        for row in ROOT_ROWS:
            raw = packed.read(row["name"])
            require(pin(raw) == {key: row[key] for key in ("bytes", "sha256")}
                    and hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
                        == row["git_blob"], "complete root member bytes differ")
            target = roots / row["name"]
            target.write_bytes(raw)
            target.chmod(0o500)
            admit_input(target)
    locator = {"schema": "hepta.audit.public-proof-bootstrap-inputs.v1", "source_head": HEAD,
        "archive": ARCHIVE_PIN, "custody": CUSTODY_PIN,
        "bootstrap": [{"name": row["name"], "path": str(roots / row["name"]),
                       "bytes": row["bytes"], "sha256": row["sha256"]} for row in ROOT_ROWS],
        "physical_identity_is_new": True, "historical_qualification_reused": False,
        "whole_cold_qualified": False}
    locator_path = inputs / "ROOTS.json"
    locator_path.write_bytes(wire(locator))
    locator_path.chmod(0o400)
    admit_input(locator_path)
    module.checked_root_receipt(locator_path, admit_input, HEAD)
    original_owner = (SOURCE / "tools/hia_selfhost_process_owner.py").read_bytes()
    require(hashlib.sha256(original_owner).hexdigest() == OWNER_SHA256, "original complete owner differs")
    edits = ((b'SCHEMA = "hepta.hia.selfhost-process-owner.v1"',
              b'SCHEMA = "hepta.audit.current-public-proof-process-owner.v1"'),
             (b"QUALIFICATION_SECONDS = 180\n", b"QUALIFICATION_SECONDS = 900\n"))
    selected = original_owner
    for old, new in edits:
        require(selected.count(old) == 1 and new not in selected, "unique owner declaration required")
        selected = selected.replace(old, new, 1)
    restored = selected
    for old, new in reversed(edits):
        require(restored.count(new) == 1, "unique owner inverse required")
        restored = restored.replace(new, old, 1)
    require(restored == original_owner, "complete owner inverse differs")
    owner_path = OUT / "component-owner.py"
    owner_path.write_bytes(selected)
    owner_path.chmod(0o400)
    admit_input(owner_path)
    owner = load_source("_audited_public_proof_owner", owner_path, pin(selected)["sha256"])
    report["owner_source"] = {"original": pin(original_owner), "selected": pin(selected),
                              "complete_inverse": True, "only_schema_and_outer_aggregate_changed": True}
    command = [sys.executable, "-B", str(SOURCE / OBSERVER_PATH),
        "--source-root", str(SOURCE), "--root-receipt", str(locator_path),
        "--output", str(OUT / "construction"), "--expected-head", HEAD]
    child_env = {"PATH": str(Path(sys.executable).parent) + ":/usr/bin:/bin",
        "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "TMPDIR": str(TMP),
        "PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1",
        "GIT_CONFIG_NOSYSTEM": "1", "GIT_OPTIONAL_LOCKS": "0",
        "GIT_NO_LAZY_FETCH": "1", "GIT_TERMINAL_PROMPT": "0"}
    report["command"] = command
    save()
    owner_result = owner.run_owned(command, cwd=SOURCE, env=child_env,
        stdout_path=OUT / "construction.stdout", stderr_path=OUT / "construction.stderr",
        receipt_path=OUT / "construction-owner.json",
        qualification_seconds=AGGREGATE_SECONDS, cleanup_seconds=3)
    report["owner"] = owner_result
    save()
    require(owner_result["status"] == "OWNED_PROCESS_COMPLETED"
            and owner_result["returncode"] == 0 and owner_result["timed_out"] is False
            and owner_result["cleanup"]["complete"] is True
            and owner_result["cleanup"]["observed_echild"] is True
            and owner_result["cleanup"]["leader_reaped"] is True,
            "original component driver or owned cleanup failed")
except BaseException as error:
    primary = error
    report["exception"] = type(error).__name__ + ": " + str(error)
    report["traceback"] = traceback.format_exc()
finally:
    errors = []
    if module is not None:
        try:
            after = source_view(module, before)
            report["source_after"] = retain("SOURCE_AFTER.json.gz", after)
            report["source_unchanged"] = before is not None and after == before and not after["errors"]
            require(report["source_unchanged"], "complete terminal source or physical identity differs")
        except BaseException as error:
            errors.append({"stage": "all-source-postflight", "error": repr(error)})
    else:
        errors.append({"stage": "all-source-postflight", "error": "source helper was not admitted; driver never started"})
    observations = []
    for path, expected in input_before.items():
        row = {"path": str(path), "before": expected}
        try:
            raw = path.read_bytes()
            info = path.lstat()
            row["after"] = {**pin(raw), "physical": stamp(info)}
            require(row["after"] == expected and not path.is_symlink(), "captured input changed")
        except BaseException as error:
            row["error"] = repr(error)
            errors.append({"stage": "input-postflight", "path": str(path), "error": repr(error)})
        observations.append(row)
    report["inputs_unchanged"] = bool(input_before) and all("error" not in row for row in observations)
    report["inputs"] = observations
    report["all_captured_inputs_attempted"] = True
    inner_path = OUT / "construction" / "report.json"
    if inner_path.is_file():
        try:
            inner_raw = inner_path.read_bytes()
            report["inner_report"] = pin(inner_raw)
            inner = json.loads(inner_raw)
            report["inner_summary"] = {key: inner.get(key) for key in (
                "passed", "seconds", "native_calls", "phases", "products", "compiler",
                "source_builder", "independent_seed_invocations", "construction_completed",
                "independent_constructions", "all_four_complete_products_equal",
                "source_unchanged", "source_modified", "error", "traceback")}
            require(inner["passed"] is True and inner["source_unchanged"] is True
                    and inner["construction_completed"] is True
                    and inner["independent_constructions"] == 2
                    and inner["all_four_complete_products_equal"] is True
                    and len(inner["phases"]) == 4
                    and all(phase["passed"] is True and phase["seconds"] < 180
                            for phase in inner["phases"]), "complete current construction did not pass")
        except BaseException as error:
            errors.append({"stage": "inner-report", "error": repr(error)})
    else:
        errors.append({"stage": "inner-report", "error": "no current construction terminal report"})
    for name in ("construction.stdout", "construction.stderr", "construction-owner.json",
                 "construction-owner.json.request.json",
                 "construction-owner.json.stdout.log", "construction-owner.json.stderr.log"):
        path = OUT / name
        if path.is_file():
            try:
                report.setdefault("original_records", {})[name] = pin(path.read_bytes())
            except BaseException as error:
                errors.append({"stage": "retain-original-record", "path": name, "error": repr(error)})
    report["postflight_errors"] = errors
    report["original_error_preserved"] = primary is not None
    report["passed"] = primary is None and not errors and report["source_unchanged"] and report["inputs_unchanged"]
    save()
    print(json.dumps(report, sort_keys=True), flush=True)
    import base64
    for name in ("construction.stdout", "construction.stderr"):
        path = OUT / name
        if path.is_file():
            raw = path.read_bytes()
            if len(raw) <= 262144:
                print("HIA_ORIGINAL_STREAM " + json.dumps({"path": name, **pin(raw),
                    "base64": base64.b64encode(raw).decode("ascii")}, sort_keys=True), flush=True)
raise SystemExit(0 if report["passed"] else 1)
