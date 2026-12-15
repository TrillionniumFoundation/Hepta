"""Run one bounded current public-proof observation with complete failure custody."""
from pathlib import Path
import argparse, ast, gzip, hashlib, importlib.metadata, importlib.util, io, json, os
import signal, stat, struct, subprocess, sys, time, traceback, zipfile
import binascii, urllib.parse, urllib.request
HEAD = "71c50a952343a709ffb2aab74631488ebd627a77"
TREE = "0e5e6126a885b6e8ff78e613e77e134f2af76e09"
SOURCE_FILES = 11229
SOURCE_BYTES = 703923516
OBSERVER_PATH = "tools/build_hia_current_composition_public_proof.py"
OBSERVER_SHA256 = "81420a997cb41dc3b14e31663ed9c6c755d98448c25be6a9fb81e8bec5d7adae"
OWNER_SHA256 = "36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2"
AGGREGATE_SECONDS = 540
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
          "aggregate_scope": "180 admission plus two independent original 180-second components",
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

def retain_prepared_inputs(module, inputs, original_source):
    """Read exact already-built native inputs; grant no prior qualification."""
    artifact = module.PREPARED_ARTIFACT
    token = os.environ.pop("HIA_ARTIFACT_TOKEN", None)
    require(isinstance(token, str) and bool(token), "missing read-only input-artifact access")
    class Redirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, request, fp, code, msg, headers, newurl):
            require(urllib.parse.urlsplit(newurl).scheme == "https", "input redirect is not HTTPS")
            selected = super().redirect_request(request, fp, code, msg, headers, newurl)
            if selected is not None:
                selected.remove_header("Authorization")
            return selected
    request = urllib.request.Request(
        "https://api.github.com/repos/TrillionniumFoundation/Hepta/actions/artifacts/"
        + str(artifact["id"]) + "/zip",
        headers={"User-Agent": "Hepta-fixed-prepared-inputs", "Accept": "application/vnd.github+json",
                 "X-GitHub-Api-Version": "2022-11-28", "Authorization": "Bearer " + token})
    try:
        with urllib.request.build_opener(Redirect()).open(request, timeout=60) as response:
            raw = response.read(artifact["bytes"] + 1)
    except Exception:
        raise ValueError("fixed prepared-input artifact download failed") from None
    finally:
        request.remove_header("Authorization")
        token = None
    require(pin(raw) == {key: artifact[key] for key in ("bytes", "sha256")},
            "complete prepared-input artifact differs")
    archive_path = inputs / "PREPARED_ORIGINAL_ARTIFACT.zip"
    archive_path.write_bytes(raw)
    archive_path.chmod(0o400)
    admit_input(archive_path)
    selected = {}
    member_rows = {}
    wanted = {"READBACK.json", "ORIGINAL_ARTIFACT.zip",
              "original/construction/report.json", "original/RESULT.json",
              "retained/B3.flat", "retained/hia-source-build"}
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        infos = archive.infolist()
        require(0 < len(infos) <= 64 and len({item.filename for item in infos}) == len(infos),
                "prepared artifact has duplicate or excessive members")
        require(sum(item.file_size for item in infos) <= 128 << 20,
                "prepared artifact total extent exceeds fixed transport bound")
        for item in infos:
            path = Path(item.filename)
            require(not path.is_absolute() and str(path) == item.filename and ".." not in path.parts
                    and not item.is_dir() and not (item.flag_bits & 1)
                    and item.compress_type in (0, 8)
                    and stat.S_IFMT(item.external_attr >> 16) in (0, stat.S_IFREG)
                    and 0 <= item.file_size <= 64 << 20, "prepared artifact member differs")
            data = archive.read(item)
            require(len(data) == item.file_size
                    and (binascii.crc32(data) & 0xffffffff) == item.CRC,
                    "prepared artifact complete CRC or extent differs")
            member_rows[item.filename] = {**pin(data), "crc32": item.CRC,
                "git_blob": hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()}
            if item.filename in wanted:
                selected[item.filename] = data
    require(set(selected) == wanted, "prepared artifact omits required original inputs")
    original_pin = pin(selected["ORIGINAL_ARTIFACT.zip"])
    require(original_pin == {key: module.ORIGINAL_FAILED_ARTIFACT[key] for key in ("bytes", "sha256")},
            "nested complete original failed artifact differs")
    data_readback = json.loads(selected["READBACK.json"], object_pairs_hook=module._object)
    require(data_readback["schema"] == "hepta.audit.current-public-proof-first-artifact-readback.v1"
            and data_readback["passed"] is True and data_readback["native_executed"] is False
            and data_readback["original_run"] == 49442364784
            and data_readback["original_product_qualified"] is False
            and data_readback["original_failure_reexecuted"] is False
            and data_readback["two_complete_original_frames_equal"] is True
            and data_readback["complete_source_matches_original_checkout"] is True,
            "complete prepared-input readback differs")
    require(data_readback["changed_source_paths"] == sorted(module.CURRENT_PROOF_CHANGES)
            and data_readback["changed_image_paths"] == sorted(module.CURRENT_PROOF_CHANGES),
            "actual changed proof source/image set differs")
    source_rows = {row["path"]: row for row in original_source["source"]["files"]}
    predecessor_raw = (SOURCE / "docs/HIA_PROOF_CONSTRUCTOR_SUCCESSOR.json").read_bytes()
    require(pin(predecessor_raw) == module.PROOF_PREVIOUS, "complete old proof declaration differs")
    previous = json.loads(predecessor_raw)["native_construction"]["report"]
    require(len(data_readback["proof_modules"]) == 37, "complete proof module count differs")
    for name, row in data_readback["proof_modules"].items():
        source_pin, image_pin = module.current_proof_module(name, previous)
        require(row["source"] == source_pin and row["image"] == image_pin
                and row["previous_source"] == previous["source_files"][name]
                and row["previous_image"] == previous["images"][name]
                and row["source"] == {key: source_rows[name][key] for key in ("bytes", "sha256")},
                "actual current source or admitted image differs: " + name)
    original_inner = selected["original/construction/report.json"]
    require(pin(original_inner) == {"bytes": 215265,
        "sha256": "3bf8ac029b05ac2fc46ce879e67e23318d75104e4edb9d1e09fe595e780a37ef"},
        "original failed construction report differs")
    inner = json.loads(original_inner, object_pairs_hook=module._object)
    require(inner["passed"] is False and len(inner["phases"]) == 2
            and all(row["passed"] is True for row in inner["phases"])
            and inner["source_unchanged"] is True
            and inner["error"] == data_readback["original_failure"],
            "original preparation/failure boundary differs")
    roles = {}
    for role, member in (("compiler", "retained/B3.flat"),
                         ("source_builder", "retained/hia-source-build")):
        data = selected[member]
        require(pin(data) == inner[role], "complete original prepared product differs")
        path = inputs / Path(member).name
        path.write_bytes(data)
        path.chmod(0o400)
        admit_input(path)
        roles[role] = {"path": str(path), **pin(data)}
    for name in ("READBACK.json", "original/construction/report.json", "original/RESULT.json"):
        destination = inputs / ("PREPARED_" + name.replace("/", "_"))
        destination.write_bytes(selected[name])
        destination.chmod(0o400)
        admit_input(destination)
    (OUT / "PREPARED_ARTIFACT_MEMBERS.json").write_bytes(wire(member_rows))
    value = {"schema": "hepta.audit.current-public-proof-prepared-inputs.v1",
        "source_head": HEAD, "original_source_head": module.PREPARED_SOURCE_HEAD,
        "original_source_tree": module.PREPARED_SOURCE_TREE, "original_run": 49442364784,
        "original_artifact": module.ORIGINAL_FAILED_ARTIFACT, "readback_artifact": artifact,
        "native_inputs": roles, "physical_identity_is_new": True,
        "historical_qualification_reused": False}
    receipt = inputs / "PREPARED_INPUTS.json"
    receipt.write_bytes(wire(value))
    receipt.chmod(0o400)
    admit_input(receipt)
    module.checked_prepared_products(receipt, admit_input, HEAD)
    report["prepared_inputs"] = {"original_artifact": module.ORIGINAL_FAILED_ARTIFACT,
        "readback_artifact": artifact, "members": len(member_rows),
        "original_two_prerequisite_phases": inner["phases"], "original_failure": inner["error"],
        "native_products": {key: inner[key] for key in ("compiler", "source_builder")},
        "all_transport_members_crc_sha_git_verified": True,
        "prepared_bytes_reused_without_qualification": True,
        "current_source_and_images_checked": 37,
        "prerequisite_native_execution_repeated": False, "locator": pin(receipt.read_bytes())}
    return receipt


def source_controls(module):
    controls = []
    def reject(label, function):
        try:
            function()
        except ValueError:
            controls.append({"name": label, "passed": True})
        else:
            raise ValueError("required source refusal did not occur: " + label)
    def read(name):
        return (SOURCE / name).read_bytes()
    for kind in ("scalar", "call"):
        spec = module.PROOF_ENVELOPES[kind]
        raw = read(spec["path"])
        envelope = module.proof_envelope(raw, kind)
        require(pin(bytes(envelope)) == spec["prefix"], "complete HIA envelope control differs")
        controls.append({"name": kind + "-complete-HIA-envelope", "passed": True})
        parts = tuple(bytes([index + 1]) * (index + 1) for index in range(spec["roles"]))
        packed = module.reference_proof_product(kind, parts, read)
        require(struct.unpack_from("<QQ", packed, 96) == (len(packed), len(packed)),
                "small reference ELF extents differ")
        ends = []
        for index, piece in enumerate(parts):
            offset, size = struct.unpack_from("<QQ", packed, spec["table"] + 16 * index)
            absolute = spec["table"] + offset
            require(size == len(piece) and absolute % 8 == 0
                    and packed[absolute:absolute + size] == piece,
                    "small reference role table or payload differs")
            ends.append(absolute + size)
        require(ends[-1] == len(packed), "small reference product has undeclared tail")
        controls.append({"name": kind + "-independent-role-table-readback", "passed": True})
        reject(kind + "-wrong-role-count", lambda: module.reference_proof_product(kind, parts[:-1], read))
        reject(kind + "-changed-complete-packer-source",
               lambda: module.proof_envelope(raw[:-1] + bytes([raw[-1] ^ 1]), kind))
        reject(kind + "-oversized-role", lambda: module.reference_proof_product(
            kind, (bytes(1048577),) + parts[1:], read))
    previous = json.loads(read("docs/HIA_PROOF_CONSTRUCTOR_SUCCESSOR.json"))["native_construction"]["report"]
    chosen = sorted(module.CURRENT_PROOF_CHANGES)[0]
    changed = json.loads(json.dumps(previous))
    changed["images"][chosen]["sha256"] = "0" * 64
    reject("changed-predecessor-image-refused", lambda: module.current_proof_module(chosen, changed))
    reject("undeclared-proof-module-refused", lambda: module.current_proof_module("outside.hepta", previous))
    require(len(controls) == 12 and all(row["passed"] for row in controls), "source controls incomplete")
    report["new_source_controls"] = {"passed": True, "tests": 12, "skips": 0,
                                     "native_executed": False, "controls": controls}
    (OUT / "SOURCE_CONTROLS.json").write_bytes(wire(report["new_source_controls"]))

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
    source_controls(module)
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
    prepared_locator = retain_prepared_inputs(module, inputs, before)
    original_owner = (SOURCE / "tools/hia_selfhost_process_owner.py").read_bytes()
    require(hashlib.sha256(original_owner).hexdigest() == OWNER_SHA256, "original complete owner differs")
    edits = ((b'SCHEMA = "hepta.hia.selfhost-process-owner.v1"',
              b'SCHEMA = "hepta.audit.current-public-proof-process-owner.v1"'),
             (b"QUALIFICATION_SECONDS = 180\n", b"QUALIFICATION_SECONDS = 540\n"))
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
        "--output", str(OUT / "construction"), "--expected-head", HEAD,
        "--prepared-products", str(prepared_locator)]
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
                    and len(inner["phases"]) == 2
                    and inner["prerequisite_native_phases_reexecuted"] is False
                    and inner["complete_current_scalar_call_reference_packing"] is True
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
