"""Publish a fixed normal package observation as data, without project execution.

The INPUTS_PIN literal binds the complete actual INPUTS.json before use.
A successful transport never upgrades a failed or incomplete original observation.
"""
from pathlib import Path, PurePosixPath
from hashlib import sha1, sha256
import ast, base64, json, os, re, stat, sys, time
import urllib.request

INPUTS_PIN = {'bytes': 1439, 'sha256': '8a4daf4d9e849758123776349b665297eb8eb04d8b78d858006bf20e16e83c62', 'git_blob': 'be4b65928b2d8cc0f3626ce07ebedd6df2e032f4'}
REPOSITORY = "TrillionniumFoundation/Hepta"
BRANCH = "audit/hia-current53-normal-package-38b4-v1"
SOURCE = {"head": "c5ba1b963bc6c0b993c4b0ed79591526fa154d94",
          "tree": "c15c2f8884d44074892c747485dc8fc753fa0937",
          "files": 11342, "bytes": 709247002}
OBSERVER = {"bytes": 8488, "git_blob": "20d97cf91f26339b2f1568b1143ade2b08e4fd1c",
            "sha256": "008e95898125720d50ca66e58f773a819d832c90fb305afbffdcfb4eb2705246"}
PREFLIGHT = {"bytes": 2927, "git_blob": "575ec53a910b23a9e724831d12a449039ff96d4d",
             "sha256": "7777ec2ef4c7e68409a0ee61b8934ec00c1305f30e9a950b28876297348f93dd"}
RETAINED_HEAD = "d869ec9e0b24d858e50cf1d133604bcb1210e50b"
GENERATED = (
    "tools/hia_build_profile_current_package.py",
    "tests/fixtures/hia_build_profile_current_package_v1.json",
    "tests/fixtures/hia_build_profile_current_package_history_v1.json.gz",
)
MAPS = ("BEFORE.json", "AFTER_GENERATE.json", "AFTER_CHECK.json", "AFTER_CONTROLS.json")
STAGES = ("generate", "check", "controls")
ORIGINALS = (*MAPS, "RESULT.json", "TESTS.json",
             *(stage + "/" + name for stage in STAGES for name in ("stdout", "stderr", "RESULT.json")),
             *("outputs/" + name for name in GENERATED))
OPTIONAL_ORIGINALS = ("AFTER_FAILURE.json",)
SUPPORT = ("INPUT_TREE.json", "INPUT_COMMIT.bin", "RETAINED_BASE_COMMIT.bin", "PREFLIGHT.json")
MAX_FILE = 32 << 20
MAX_TOTAL = 128 << 20
DATA_TOKEN = None

def require(condition, message):
    if not condition:
        raise ValueError(message)

def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}

def blob(raw, kind="blob"):
    return sha1(kind.encode() + b" " + str(len(raw)).encode() + b"\0" + raw).hexdigest()

def full_pin(raw):
    return {**pin(raw), "git_blob": blob(raw)}

def pairs(items):
    result = {}
    for key, value in items:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result

def document(raw):
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))

def wire(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()

def physical(info):
    return [getattr(info, name) for name in (
        "st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
        "st_size", "st_mtime_ns", "st_ctime_ns")]

def ordinary(path, maximum=MAX_FILE):
    path = Path(path).absolute()
    require(all(not item.is_symlink() for item in (path, *path.parents)), "symlink in custody path")
    first = path.lstat()
    require(stat.S_ISREG(first.st_mode) and first.st_nlink == 1 and first.st_uid == os.getuid()
            and 0 <= first.st_size <= maximum, "nonordinary or oversized custody file")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        with os.fdopen(fd, "rb", closefd=False) as stream:
            raw = stream.read(maximum + 1)
        middle = os.fstat(fd)
    finally:
        os.close(fd)
    last = path.lstat()
    require(physical(first) == physical(middle) == physical(last)
            and len(raw) == first.st_size <= maximum, "custody file changed during read")
    return raw, physical(last)

def canonical(name):
    return (type(name) is str and "\0" not in name and "\\" not in name
            and not PurePosixPath(name).is_absolute() and PurePosixPath(name).as_posix() == name
            and all(part not in ("", ".", "..") for part in name.split("/")))

def save_new(root, name, raw):
    require(canonical(name), "noncanonical retained path")
    target = root / name
    target.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    with target.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    actual, stamp = ordinary(target)
    require(actual == raw, "retained file complete readback differs")
    return {"pin": full_pin(raw), "physical": stamp}

def metadata_tree(rows):
    root = {}
    for name, row in rows.items():
        require(canonical(name), "noncanonical tree path")
        cursor = root
        parts = name.split("/")
        for part in parts[:-1]:
            child = cursor.setdefault(part, {})
            require(type(child) is dict, "file-directory collision")
            cursor = child
        require(parts[-1] not in cursor, "duplicate tree leaf")
        cursor[parts[-1]] = ("100755" if row["mode"] == 0o755 else "100644", row["git_blob"])
    def digest(node):
        body = bytearray()
        for name in sorted(node, key=lambda key: (key + "/" if type(node[key]) is dict else key).encode()):
            value = node[name]
            mode, sha = ("40000", digest(value)) if type(value) is dict else value
            body.extend(mode.encode() + b" " + name.encode() + b"\0" + bytes.fromhex(sha))
        return blob(bytes(body), "tree")
    return digest(root)

def source_map(raw):
    value = document(raw)
    require(type(value) is dict and set(value) == {"files", "errors"}
            and type(value["files"]) is dict and type(value["errors"]) is dict, "source map shape differs")
    fields = {"bytes", "sha256", "git_blob", "mode", "inode", "device", "mtime_ns", "ctime_ns", "nlink"}
    for name, row in value["files"].items():
        require(canonical(name) and type(row) is dict and set(row) == fields, "source map row differs")
        require(all(type(row[key]) is int and row[key] >= 0 for key in
                    ("bytes", "mode", "inode", "device", "mtime_ns", "ctime_ns", "nlink"))
                and row["mode"] in (0o644, 0o755) and row["nlink"] == 1
                and row["inode"] > 0, "recorded source physical fields differ")
        require(type(row["sha256"]) is str and re.fullmatch("[0-9a-f]{64}", row["sha256"])
                and type(row["git_blob"]) is str and re.fullmatch("[0-9a-f]{40}", row["git_blob"]),
                "source digest shape differs")
    return value

def controls_code(observer):
    module = ast.parse(observer)
    main = [node for node in module.body if isinstance(node, ast.FunctionDef) and node.name == "main"]
    require(len(main) == 1, "original observer main differs")
    values = [node.value.value for node in ast.walk(main[0]) if isinstance(node, ast.Assign)
              and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
              and node.targets[0].id == "test_code" and isinstance(node.value, ast.Constant)
              and type(node.value.value) is str]
    require(len(values) == 1, "original controls literal differs")
    return values[0]

def inventory(root):
    found, errors = [], []
    if not root.exists():
        return found, ["original observation directory absent"]
    def walk_error(error):
        errors.append("directory read error: " + str(error))
    for directory, dirs, names in os.walk(root, followlinks=False, onerror=walk_error):
        for name in list(dirs):
            path = Path(directory) / name
            if not stat.S_ISDIR(path.lstat().st_mode):
                errors.append("nonordinary directory: " + path.relative_to(root).as_posix())
                dirs.remove(name)
        for name in names:
            found.append((Path(directory) / name).relative_to(root).as_posix())
        require(len(found) <= 256, "observation inventory exceeds data-reader bound")
    return sorted(found), errors

def validate_original(data, binding, observer, original_root, source_path, report):
    def original(name):
        return data["original/" + name]
    top = document(original("RESULT.json"))
    report["original_status_reported"] = top.get("status")
    require(top.get("schema") == "hepta.normal-package-data-author-observation.v1"
            and top.get("source_input") == SOURCE["head"] and top.get("source_tree") == SOURCE["tree"]
            and top.get("native_vm_install_or_worker_executed") is False,
            "original top-level source or scope differs")
    require(top.get("status") in ("PASS", "FAIL"), "original observer has no terminal status")
    require(type(top.get("wall_ns")) is int and top["wall_ns"] >= 0, "original elapsed field differs")
    report["original_result"] = {"pin": full_pin(original("RESULT.json")),
                                 "status": top["status"], "wall_ns": top["wall_ns"]}
    maps = {}
    for name in (*MAPS, *OPTIONAL_ORIGINALS):
        key = "original/" + name
        if key in data:
            value = source_map(data[key])
            maps[name] = value
            report["source_maps"][name] = {
                "pin": full_pin(data[key]), "files": len(value["files"]),
                "source_bytes": sum(row["bytes"] for row in value["files"].values()),
                "errors": value["errors"],
                "metadata_tree": metadata_tree(value["files"]),
                "historical_physical_fields_only": True}
    if "BEFORE.json" in maps:
        before = maps["BEFORE.json"]
        require(not before["errors"] and len(before["files"]) == SOURCE["files"]
                and sum(row["bytes"] for row in before["files"].values()) == SOURCE["bytes"]
                and metadata_tree(before["files"]) == SOURCE["tree"], "complete original input map differs")
        report["complete_input_map_verified"] = True
        if "support/INPUT_TREE.json" in data:
            entries = document(data["support/INPUT_TREE.json"])
            require(type(entries) is dict and set(entries) == {"entries"}
                    and type(entries["entries"]) is list, "preflight input index shape differs")
            index = {}
            for row in entries["entries"]:
                require(type(row) is dict and set(row) == {"path", "mode", "sha", "size"}
                        and canonical(row["path"]) and row["path"] not in index
                        and row["mode"] in ("100644", "100755"), "preflight input entry differs")
                index[row["path"]] = row
            require(set(index) == set(before["files"]), "preflight complete input names differ")
            for name, row in before["files"].items():
                expected = index[name]
                require((row["git_blob"], row["bytes"], row["mode"]) ==
                        (expected["sha"], expected["size"], int(expected["mode"][-3:], 8)),
                        "preflight input entry identity differs")
            report["input_tree_index_verified"] = True
    if "support/INPUT_COMMIT.bin" in data:
        raw = data["support/INPUT_COMMIT.bin"]
        require(blob(raw, "commit") == SOURCE["head"]
                and raw.split(b"\n", 1)[0] == ("tree " + SOURCE["tree"]).encode(),
                "actual original input commit differs")
        report["input_raw_commit_verified"] = True
    if "support/RETAINED_BASE_COMMIT.bin" in data:
        raw = data["support/RETAINED_BASE_COMMIT.bin"]
        require(blob(raw, "commit") == RETAINED_HEAD
                and binding["retained_base"]["head"] == RETAINED_HEAD
                and raw.split(b"\n", 1)[0] == ("tree " + binding["retained_base"]["tree"]).encode(),
                "actual retained base commit differs")
        report["retained_raw_commit_verified"] = True
    if "support/PREFLIGHT.json" in data:
        value = document(data["support/PREFLIGHT.json"])
        require(value == {"schema": "hepta.normal-package-preflight.v1", "source": SOURCE,
                         "retained_base": binding["retained_base"], "project_imported": False,
                         "native_vm_install_worker_executed": False}, "original preflight differs")
        report["preflight_verified"] = True

    executable = str(Path(os.environ["RUNNER_TEMP"]).absolute() / "hia-package-normal-venv/bin/python")
    command = [executable, "-m", "tools.generate_hia_build_profile_current_package",
               "--root", str(source_path), "--object-repository", str(source_path),
               "--input-commit", SOURCE["head"]]
    expected_argv = {"generate": command, "check": command + ["--check"],
                     "controls": [executable, "-c", controls_code(observer),
                                  str(original_root / "TESTS.json")]}
    stages = top.get("stages")
    require(type(stages) is dict and set(stages) <= set(STAGES), "original stages differ")
    successful_stages = {}
    for stage in STAGES:
        key = "original/" + stage + "/RESULT.json"
        if key not in data:
            require(stage not in stages, "top-level stage lacks its original sidecar")
            continue
        row = document(data[key])
        require(stage in stages and row == stages[stage], "stage sidecar and top result differ")
        require(row["argv"] == expected_argv[stage] and row["cwd"] == str(source_path)
                and type(row["timeout_seconds"]) is int and row["timeout_seconds"] == 180
                and row["cleanup_grace_seconds"] == [3, 3]
                and row["historical_descendant_inventory_complete"] is False, "original stage argv or owner limits differ")
        require(type(row["wall_ns"]) is int and row["wall_ns"] >= 0
                and type(row["timed_out"]) is bool and type(row["root_process_reaped"]) is bool
                and type(row["residual_process_group_after_root_wait"]) is bool
                and (row["returncode"] is None or type(row["returncode"]) is int)
                and type(row["cleanup_errors"]) is list and type(row["cleanup"]) is list,
                "stage result field types differ")
        for stream in ("stdout", "stderr"):
            require(full_pin(original(stage + "/" + stream)) == row[stream],
                    "original stage stream identity differs")
        accepted = (row["returncode"] == 0 and row["root_process_reaped"] is True
                    and row["timed_out"] is False and row["exception"] is None
                    and not row["cleanup_errors"]
                    and row["residual_process_group_after_root_wait"] is False
                    and row["process_group_present_after_cleanup"] is False)
        require(type(row["successful"]) is bool and row["successful"] is accepted,
                "original stage success predicate differs")
        successful_stages[stage] = accepted
        report["stages"][stage] = {"original_pin": full_pin(data[key]), "successful": accepted,
                                   "returncode": row["returncode"], "wall_ns": row["wall_ns"],
                                   "timed_out": row["timed_out"], "original_owner": row}
    if "original/TESTS.json" in data:
        value = document(original("TESTS.json"))
        require(type(value) is dict and set(value) ==
                {"tests_run", "failures", "errors", "skipped", "successful"}
                and all(type(value[key]) is int and value[key] >= 0
                        for key in ("tests_run", "failures", "errors", "skipped"))
                and type(value["successful"]) is bool, "original unittest result shape differs")
        report["tests"] = value
        if "tests" in top:
            require(top["tests"] == value, "unittest and top result differ")

    # Failed observations keep their genuine partial maps/streams; none are fabricated.
    if top["status"] == "FAIL":
        require(type(top.get("exception")) is str and bool(top["exception"]), "failed result lacks original exception")
        report["original_success_accepted"] = False
        report["failure_snapshot_present"] = "AFTER_FAILURE.json" in maps
        return

    require(all("original/" + name in data for name in ORIGINALS)
            and "original/AFTER_FAILURE.json" not in data, "successful observation lacks the exact 18 originals")
    require(all(report.get(key) is True for key in (
        "complete_input_map_verified", "input_tree_index_verified", "input_raw_commit_verified",
        "retained_raw_commit_verified", "preflight_verified")), "successful source preflight is incomplete")
    require(type(top.get("source_input_files")) is int and top["source_input_files"] == SOURCE["files"]
            and type(top.get("python")) is str and top["python"].startswith("3.12.12"),
            "original input count or Python declaration differs")
    require(set(stages) == set(STAGES) and all(successful_stages.values()), "original stages did not all succeed")
    require(all(not maps[name]["errors"] for name in MAPS), "successful maps contain original errors")
    before, generated, checked, final = [maps[name]["files"] for name in MAPS]
    changes = sorted(name for name in before.keys() | generated.keys() if before.get(name) != generated.get(name))
    require(changes == sorted(GENERATED) and top["changed_after_generation"] == changes
            and set(generated) - set(before) == set(GENERATED[1:])
            and not set(before) - set(generated), "actual normal generation write domain differs")
    require(generated == checked == final
            and original("AFTER_GENERATE.json") == original("AFTER_CHECK.json") == original("AFTER_CONTROLS.json")
            and top["check_changes"] == top["control_changes"] == [], "check or controls changed source")
    require(set(top["generated_outputs"]) == set(GENERATED), "generated output inventory differs")
    for name in GENERATED:
        identity = full_pin(original("outputs/" + name))
        require(identity == top["generated_outputs"][name]
                and identity == {key: generated[name][key] for key in ("bytes", "sha256", "git_blob")}
                and generated[name]["mode"] == 0o644 and generated[name]["nlink"] == 1,
                "complete generated output differs from original source map or top result")
        report["generated_outputs"][name] = identity
    require(report.get("tests") == {"tests_run": 8, "failures": 0, "errors": 0,
                                   "skipped": 0, "successful": True}, "original eight controls did not all pass")
    stderr = original("controls/stderr")
    require(re.findall(rb"(?m)^Ran (\d+) tests? in [0-9.]+s\r?$", stderr) == [b"8"]
            and re.search(rb"\nOK\r?\n?$", stderr) is not None,
            "complete original unittest stderr lacks Ran8/OK")
    report["original_success_accepted"] = True
    report["complete_success_protocol_verified"] = True
    report["generated_tree"] = metadata_tree(generated)
    report["generated_source_files"] = len(generated)
    report["generated_source_bytes"] = sum(row["bytes"] for row in generated.values())


def publish_blob(raw):
    """Fixed raw-data transport. Never create commits, refs, subprocesses or native execution."""
    require(isinstance(DATA_TOKEN, str) and bool(DATA_TOKEN), "fixed-data token unavailable")
    require(0 <= len(raw) <= 32 << 20, "fixed-data blob exceeds transport bound")
    expected = blob(raw)
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, request, fp, code, msg, headers, newurl):
            raise ValueError("Git blob API redirect refused")
    opener = urllib.request.build_opener(NoRedirect())
    headers = {"User-Agent": "Hepta-fixed-data-transport", "Accept": "application/vnd.github+json",
               "X-GitHub-Api-Version": "2022-11-28", "Authorization": "Bearer " + DATA_TOKEN}
    request = urllib.request.Request(
        "https://api.github.com/repos/TrillionniumFoundation/Hepta/git/blobs",
        data=json.dumps({"content": base64.b64encode(raw).decode("ascii"), "encoding": "base64"}).encode(),
        headers={**headers, "Content-Type": "application/json"}, method="POST")
    try:
        with opener.open(request, timeout=60) as response:
            response_raw = response.read(65537)
        require(len(response_raw) <= 65536 and document(response_raw)["sha"] == expected,
                "Git blob response identity differs")
        read_request = urllib.request.Request(
            "https://api.github.com/repos/TrillionniumFoundation/Hepta/git/blobs/" + expected,
            headers=headers)
        with opener.open(read_request, timeout=60) as response:
            read_raw = response.read((len(raw) * 2) + (1 << 20) + 1)
        require(len(read_raw) <= (len(raw) * 2) + (1 << 20), "Git blob readback exceeds bound")
        value = document(read_raw)
        require(value["sha"] == expected and value["size"] == len(raw) and value["encoding"] == "base64",
                "Git blob readback metadata differs")
        encoded = "".join(value["content"].split())
        actual = base64.b64decode(encoded, validate=True)
        require(base64.b64encode(actual).decode("ascii") == encoded and actual == raw,
                "Git blob full raw data readback differs")
    except Exception:
        raise ValueError("fixed Git blob transport or complete readback failed") from None
    finally:
        request.remove_header("Authorization")
        headers.clear()
    return {**pin(raw), "git_blob": expected, "complete_git_readback": True}


def main():
    global DATA_TOKEN
    started = time.monotonic_ns()
    here = Path(__file__).absolute().parent
    require(type(INPUTS_PIN) is dict, "complete actual input binding is not frozen")
    input_raw, _ = ordinary(here / "INPUTS.json")
    require(full_pin(input_raw) == INPUTS_PIN, "complete actual INPUTS.json differs")
    binding = document(input_raw)
    require(binding["schema"] == "hepta.normal-package-cloud-inputs.v1"
            and binding["branch"] == BRANCH and binding["source"] == SOURCE
            and binding["observer"] == OBSERVER and binding["preflight"] == PREFLIGHT
            and binding["retained_base"] == {
                "head": RETAINED_HEAD, "tree": "5cfd3f02d3c156686bb3c5ccee9283a1eaa1cefc"},
            "fixed input declaration differs")
    require(os.environ.get("GITHUB_ACTIONS") == "true"
            and os.environ.get("GITHUB_EVENT_NAME") == "push"
            and os.environ.get("GITHUB_RUN_ATTEMPT") == "1"
            and os.environ.get("GITHUB_REPOSITORY") == REPOSITORY
            and os.environ.get("GITHUB_REF") == "refs/heads/" + BRANCH,
            "publisher requires the sole fixed original push")
    root = Path(os.environ["HIA_PACKAGE_OBSERVATION_ROOT"]).absolute()
    source_path = Path(os.environ["HIA_PACKAGE_SOURCE"]).absolute()
    require(not root.is_relative_to(source_path) and not source_path.is_relative_to(root),
            "observation and product paths overlap")
    root.mkdir(parents=True, mode=0o700, exist_ok=True)
    require(all(not item.is_symlink() for item in (root, *root.parents)),
            "observation path contains a symlink")
    destination = root / "published-data"
    require(not destination.exists(), "unique publication output already exists")
    destination.mkdir(mode=0o700)
    original_root = root / "normal-author-001"
    DATA_TOKEN = os.environ.pop("HIA_DATA_TOKEN", None)
    require(isinstance(DATA_TOKEN, str) and bool(DATA_TOKEN), "fixed publication token is absent")
    report = {
        "schema": "hepta.normal-package-original-data-publication.v1",
        "source": SOURCE, "original_success_accepted": False,
        "data_integrity_passed": False, "publication_complete": False,
        "source_maps": {}, "stages": {}, "generated_outputs": {},
        "capture_errors": [], "validation_errors": [], "publication_errors": [],
        "retained_data_errors": [], "transport": {},
        "project_imported": False, "native_vm_install_worker_executed": False,
        "product_or_gate_reexecuted": False, "refs_modified": False,
        "source_bytes_reread": False, "executed_python_code_attested": False,
        "whole_cold_qualified": False, "whole_native_delivery_qualified": False,
        "history_endpoints_independently_verified_by_transport": False,
        "environment": {name: os.environ.get(name) for name in (
            "GITHUB_SHA", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT", "GITHUB_REF",
            "GITHUB_REPOSITORY", "RUNNER_OS", "RUNNER_ARCH", "ImageOS", "ImageVersion")},
    }
    data, captured = {}, {}
    total = 0

    def capture(label, path):
        nonlocal total
        try:
            raw, stamp = ordinary(path)
            require(total + len(raw) <= MAX_TOTAL, "complete observation exceeds original data-reader total bound")
            total += len(raw)
            data[label] = raw
            captured[label] = {"pin": full_pin(raw), "physical": stamp, "path": str(path)}
        except Exception as error:
            report["capture_errors"].append({"path": label,
                                            "error": type(error).__name__ + ": " + str(error)})

    try:
        actual, errors = inventory(original_root)
        report["original_inventory"] = actual
        report["capture_errors"].extend({"path": "original", "error": value} for value in errors)
        unexpected = sorted(set(actual) - set(ORIGINALS) - set(OPTIONAL_ORIGINALS))
        if unexpected:
            report["capture_errors"].append({"path": "original", "unexpected_members": unexpected})
        report["missing_original_members"] = sorted(set(ORIGINALS) - set(actual))
    except Exception as error:
        report["capture_errors"].append({"path": "original", "error": type(error).__name__ + ": " + str(error)})
    def capture_if_present(label, path):
        try:
            path.lstat()
        except FileNotFoundError:
            return
        except Exception as error:
            report["capture_errors"].append({"path": label,
                                            "error": type(error).__name__ + ": " + str(error)})
            return
        capture(label, path)

    for name in (*ORIGINALS, *OPTIONAL_ORIGINALS):
        capture_if_present("original/" + name, original_root / name)
    for name in SUPPORT:
        capture_if_present("support/" + name, root / name)
    reader_files = ("INPUTS.json", "observe_normal_package.py", "prepare_package_input.py",
                    "publish_normal_package_data.py", ".github/workflows/hia-normal-package.yml")
    for name in reader_files:
        capture("reader/" + name, here / name)
    try:
        require(data["reader/INPUTS.json"] == input_raw, "binding changed during capture")
        observer = data["reader/observe_normal_package.py"]
        require(full_pin(observer) == OBSERVER
                and full_pin(data["reader/prepare_package_input.py"]) == PREFLIGHT
                and full_pin(data["reader/.github/workflows/hia-normal-package.yml"]) == binding["workflow"],
                "complete fixed runner source differs")
        require(data["reader/publish_normal_package_data.py"] == ordinary(Path(__file__))[0],
                "publisher source changed during capture")
        validate_original(data, binding, observer, original_root, source_path, report)
    except Exception as error:
        report["validation_errors"].append(type(error).__name__ + ": " + str(error))
        report["original_success_accepted"] = False
    for name in reader_files:
        label = "reader/" + name
        if label in data:
            try:
                save_new(destination, label, data[label])
            except Exception as error:
                report["retained_data_errors"].append({"path": label,
                                                       "error": type(error).__name__ + ": " + str(error)})
    priority = ["original/RESULT.json", "original/TESTS.json"]
    for stage in STAGES:
        priority.extend("original/" + stage + "/" + name for name in ("RESULT.json", "stderr", "stdout"))
    for label in dict.fromkeys(priority + sorted(data)):
        if label not in data:
            continue
        try:
            report["transport"][label] = publish_blob(data[label])
        except Exception as error:
            report["publication_errors"].append({"path": label,
                                                 "error": type(error).__name__ + ": " + str(error)})
    for label, record in captured.items():
        try:
            raw, after = ordinary(record["path"])
            require(raw == data[label] and after == record["physical"],
                    "complete retained original bytes or physical identity changed")
        except Exception as error:
            report["retained_data_errors"].append({"path": label,
                                                   "error": type(error).__name__ + ": " + str(error)})
    report["captured_members"] = len(data)
    report["captured_bytes"] = total
    report["complete_original_byte_and_physical_recheck"] = not report["retained_data_errors"]
    report["data_integrity_passed"] = not (
        report["capture_errors"] or report["validation_errors"] or report["retained_data_errors"])
    report["publication_complete"] = not report["publication_errors"] and len(report["transport"]) == len(data)
    manifest = {
        "schema": "hepta.normal-package-original-data-manifest.v1", "source": SOURCE,
        "original_inventory": report.get("original_inventory", []),
        "missing_original_members": report.get("missing_original_members", list(ORIGINALS)),
        "members": {label: {"pin": record["pin"], "physical": record["physical"]}
                    for label, record in captured.items()},
        "captured_members": len(data), "captured_bytes": total,
        "original_success_accepted": report["original_success_accepted"],
        "source_bytes_reread": False, "whole_native_delivery_qualified": False,
    }
    manifest_raw = wire(manifest)
    try:
        save_new(destination, "MANIFEST.json", manifest_raw)
    except Exception as error:
        report["retained_data_errors"].append({"path": "local/MANIFEST.json",
                                               "error": type(error).__name__ + ": " + str(error)})
    try:
        report["manifest"] = publish_blob(manifest_raw)
    except Exception as error:
        report["publication_errors"].append({"path": "MANIFEST.json",
                                             "error": type(error).__name__ + ": " + str(error)})
        report["publication_complete"] = False
    report["data_integrity_passed"] = not (
        report["capture_errors"] or report["validation_errors"] or report["retained_data_errors"])
    report["status"] = (
        "ORIGINAL_NORMAL_PASS_DATA_PUBLISHED" if report["data_integrity_passed"]
        and report["publication_complete"] and report["original_success_accepted"] else
        "ORIGINAL_FAILURE_PRESERVED_AS_DATA" if report["data_integrity_passed"]
        and report["publication_complete"] and report.get("original_status_reported") == "FAIL" else
        "ORIGINAL_DATA_INCOMPLETE_OR_INCONSISTENT")
    report["wall_ns"] = time.monotonic_ns() - started
    report["readback_local_copy_complete"] = True
    readback_raw = wire(report)
    try:
        save_new(destination, "READBACK.json", readback_raw)
    except Exception as error:
        report["readback_local_copy_complete"] = False
        report["retained_data_errors"].append({"path": "local/READBACK.json",
                                               "error": type(error).__name__ + ": " + str(error)})
        report["data_integrity_passed"] = False
        report["status"] = "ORIGINAL_DATA_INCOMPLETE_OR_INCONSISTENT"
        readback_raw = wire(report)
    try:
        receipt = {"schema": "hepta.normal-package-data-publication-receipt.v1",
                   "status": report["status"], "original_success_accepted": report["original_success_accepted"],
                   "data_integrity_passed": report["data_integrity_passed"],
                   "publication_complete": report["publication_complete"],
                   "readback": publish_blob(readback_raw)}
    except Exception as error:
        failure = {"schema": "hepta.normal-package-data-publication-receipt.v1",
                   "status": "READBACK_PUBLICATION_INCOMPLETE",
                   "original_success_accepted": False, "publication_complete": False,
                   "error": type(error).__name__ + ": " + str(error)}
        try:
            save_new(destination, "RECEIPT.json", wire(failure))
        except Exception as local_error:
            failure["local_receipt_copy_error"] = type(local_error).__name__ + ": " + str(local_error)
        print(json.dumps(failure, sort_keys=True))
        DATA_TOKEN = None
        return 1
    try:
        save_new(destination, "RECEIPT.json", wire(receipt))
    except Exception as error:
        receipt["local_receipt_copy_error"] = type(error).__name__ + ": " + str(error)
    print(json.dumps(receipt, sort_keys=True))
    DATA_TOKEN = None
    return 0 if (report["data_integrity_passed"] and report["publication_complete"]
                 and "local_receipt_copy_error" not in receipt) else 1


if __name__ == "__main__":
    raise SystemExit(main())
