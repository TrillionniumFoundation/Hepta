"""Read one fixed actual source53 artifact as data; never execute repository code.

Successful data custody preserves the actual gate result and grants no native qualification.
"""
from pathlib import Path, PurePosixPath
from hashlib import sha1, sha256
import base64, binascii, gzip, io, json, os, re, stat, time, traceback
import urllib.parse, urllib.request, zipfile

INPUTS_PIN = {'bytes': 4071, 'sha256': '69aebe99e43fa2a54b804afa3a2ef991bcded187cae737c5da77bd02d3d81922', 'git_blob': 'c3f5738c8a68931042cefcba9b168548d2ae4095'}
READER_BRANCH = "audit/hia-final-source53-original-data-38b4-v1"
HERE = Path(__file__).absolute().parent
OUT = Path(os.environ["HIA_READBACK_OUTPUT"]).absolute()
DATA_TOKEN = os.environ.pop("HIA_DATA_TOKEN", None)
START = time.monotonic()
BINDING = None
retained, published, transport = {}, {}, {}
report = {
    "schema": "hepta.audit.fixed-source53-original-data-readback.v1",
    "data_integrity_passed": False, "original_source_gate_accepted": None,
    "original_source_gate_reexecuted": False, "project_code_imported": False,
    "native_executed": False, "vm_executed": False, "worker_executed": False,
    "native_construct_qualified": False, "whole_cold_qualified": False,
    "whole_native_delivery_qualified": False, "source_bytes_reread": False,
    "historical_physical_stamps_reused_as_current": False, "refs_modified": False,
    "errors": [],
}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}

def blob(raw, kind="blob"):
    return sha1(kind.encode("ascii") + b" " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()

def full_pin(raw):
    return {**pin(raw), "git_blob": blob(raw)}

def object_pairs(pairs):
    result = {}
    for name, value in pairs:
        require(name not in result, "duplicate JSON field")
        result[name] = value
    return result

def document(raw):
    return json.loads(raw, object_pairs_hook=object_pairs,
        parse_constant=lambda name: (_ for _ in ()).throw(ValueError(name)))

def wire(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()

def physical(info):
    return [getattr(info, key) for key in (
        "st_dev", "st_ino", "st_mode", "st_uid", "st_gid",
        "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")]

def ordinary(path, maximum=64 << 20):
    path = Path(path).absolute()
    require(all(not item.is_symlink() for item in (path, *path.parents)),
            "symlink in data-custody path")
    first = path.lstat()
    require(stat.S_ISREG(first.st_mode) and first.st_nlink == 1
            and first.st_uid == os.getuid() and 0 <= first.st_size <= maximum,
            "nonordinary or oversized data-custody file")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        with os.fdopen(fd, "rb", closefd=False) as stream:
            raw = stream.read(maximum + 1)
        middle = os.fstat(fd)
    finally:
        os.close(fd)
    last = path.lstat()
    require(physical(first) == physical(middle) == physical(last)
            and len(raw) == first.st_size <= maximum, "changed data-custody file")
    return raw, physical(last)

def save(name, raw):
    relative = PurePosixPath(name)
    require(not relative.is_absolute() and str(relative) == name
            and all(part not in ("", ".", "..") for part in name.split("/")),
            "unsafe fixed output path")
    target = OUT / name
    target.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    with target.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    actual, stamp = ordinary(target)
    require(actual == raw, "complete saved data readback differs")
    retained[name] = {"pin": full_pin(raw), "physical": stamp}
    return full_pin(raw)

def reader_snapshot():
    rows, errors = {}, []
    for name in ("read_source53_original.py", "INPUTS.json",
                 ".github/workflows/hia-source53-original-data.yml"):
        try:
            raw, stamp = ordinary(HERE / name)
            rows[name] = {"pin": full_pin(raw), "physical": stamp}
        except BaseException as error:
            errors.append({"path": name, "error": type(error).__name__ + ": " + str(error)})
    return {"files": rows, "errors": errors}

def uncompress(raw, maximum):
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
        result = stream.read(maximum + 1)
        require(len(result) <= maximum and stream.read(1) == b"", "gzip extent differs")
        return result

def canonical_path(name):
    return (type(name) is str and "\0" not in name and "\\" not in name
            and not PurePosixPath(name).is_absolute()
            and PurePosixPath(name).as_posix() == name
            and all(part not in ("", ".", "..") for part in name.split("/")))

def metadata_tree(rows):
    root = {}
    for name, row in rows.items():
        require(canonical_path(name), "noncanonical source-map name")
        cursor = root
        parts = name.split("/")
        for part in parts[:-1]:
            child = cursor.setdefault(part, {})
            require(type(child) is dict, "source-map file/directory collision")
            cursor = child
        require(parts[-1] not in cursor, "duplicate source-map leaf")
        cursor[parts[-1]] = (row["git_mode"], row["git_blob"])
    def digest(node):
        body = bytearray()
        ordered = sorted(node, key=lambda name: (name + "/" if type(node[name]) is dict else name).encode())
        for name in ordered:
            value = node[name]
            mode, sha = ("40000", digest(value)) if type(value) is dict else value
            body.extend(mode.encode() + b" " + name.encode() + b"\0" + bytes.fromhex(sha))
        return blob(bytes(body), "tree")
    return digest(root)

def download():
    token = DATA_TOKEN
    require(isinstance(token, str) and bool(token), "missing fixed-data transport access")
    selected = BINDING["artifact"]
    require(type(selected["bytes"]) is int and 0 < selected["bytes"] <= 16 << 20,
            "original ZIP exceeds the retained consumer transport bound")
    class Redirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, request, fp, code, msg, headers, newurl):
            require(urllib.parse.urlsplit(newurl).scheme == "https", "non-HTTPS redirect")
            result = super().redirect_request(request, fp, code, msg, headers, newurl)
            if result is not None:
                result.remove_header("Authorization")
            return result
    request = urllib.request.Request(
        "https://api.github.com/repos/TrillionniumFoundation/Hepta/actions/artifacts/"
        + str(selected["id"]) + "/zip",
        headers={"User-Agent": "Hepta-fixed-data-reader", "Accept": "application/vnd.github+json",
                 "X-GitHub-Api-Version": "2022-11-28", "Authorization": "Bearer " + token})
    try:
        with urllib.request.build_opener(Redirect()).open(request, timeout=60) as response:
            raw = response.read(selected["bytes"] + 1)
    except Exception:
        raise ValueError("fixed original artifact download failed") from None
    finally:
        request.remove_header("Authorization")
        token = None
    report["received_archive"] = save("ORIGINAL_ARTIFACT.zip", raw)
    require(pin(raw) == {key: selected[key] for key in ("bytes", "sha256")},
            "complete original artifact SHA differs")
    return raw

def read_members(original):
    members, inventory, errors = {}, [], []
    expected = BINDING["protocol"]["files"]
    with zipfile.ZipFile(io.BytesIO(original)) as archive:
        infos = archive.infolist()
        require(0 < len(infos) <= 4096, "ZIP inventory outside data-reader bound")
        require(sum(item.file_size for item in infos) <= 32 << 20,
                "ZIP expanded members exceed the retained consumer bound")
        for ordinal, item in enumerate(infos):
            row = {"ordinal": ordinal, "path": item.filename, "bytes": item.file_size,
                   "compressed_bytes": item.compress_size, "crc32": item.CRC,
                   "zip_mode": item.external_attr >> 16, "zip_method": item.compress_type,
                   "zip_flags": item.flag_bits, "complete": False}
            try:
                require(not item.is_dir() and not (item.flag_bits & 1)
                        and item.compress_type in (0, 8)
                        and stat.S_IFMT(item.external_attr >> 16) in (0, stat.S_IFREG)
                        and 0 <= item.file_size <= 32 << 20, "ZIP member kind or extent differs")
                raw = archive.read(item)
                require(len(raw) == item.file_size
                        and (binascii.crc32(raw) & 0xffffffff) == item.CRC,
                        "ZIP CRC or length differs")
                valid_name = canonical_path(item.filename) and item.orig_filename == item.filename
                chosen = item.filename in expected and item.filename not in members and valid_name
                destination = ("original/" + item.filename) if chosen else ("additional-members/%04d.bin" % ordinal)
                row.update(save(destination, raw), saved_path=destination, complete=True)
                require(chosen, "unexpected, duplicate or noncanonical original member")
                members[item.filename] = raw
            except BaseException as error:
                row["error"] = type(error).__name__ + ": " + str(error)
                errors.append({"ordinal": ordinal, "path": item.filename, "error": row["error"]})
            inventory.append(row)
    value = {"archive": full_pin(original), "members": inventory,
             "expected_names": expected, "missing_names": sorted(set(expected) - set(members)),
             "errors": errors}
    report["manifest"] = save("MANIFEST.json", wire(value))
    report["member_count"] = len(inventory)
    report["expanded_bytes"] = sum(row["bytes"] for row in inventory)
    require(len(inventory) == len(expected) and set(members) == set(expected) and not errors,
            "complete original closed twelve-member inventory differs")
    return members

def diagnose(members):
    stderr = members["stderr.bin"]
    headers = list(re.finditer(rb"^(ERROR|FAIL): ([^\r\n]+)\r?$", stderr, re.MULTILINE))
    endings = list(re.finditer(rb"^Ran [0-9]+ tests? in", stderr, re.MULTILINE))
    final_start = endings[-1].start() if endings else len(stderr)
    blocks = []
    for index, match in enumerate(headers):
        stop = headers[index + 1].start() if index + 1 < len(headers) else final_start
        raw = stderr[match.start():stop]
        blocks.append({"kind": match.group(1).decode("ascii"),
                      "test": match.group(2).decode("utf-8", errors="replace"),
                      "start": match.start(), "end": stop, **full_pin(raw),
                      "text": raw.decode("utf-8", errors="replace")})
    value = {"stderr": full_pin(stderr), "failure_headers": blocks,
             "ran_records": [int(value) for value in re.findall(rb"Ran (\d+) tests? in", stderr)],
             "terminal_lines": [value.decode("utf-8", errors="replace")
                                for value in re.findall(rb"^(?:OK|FAILED)[^\r\n]*", stderr, re.MULTILINE)],
             "original_gate_reexecuted": False}
    report["diagnostics"] = save("DIAGNOSTICS.json", wire(value))
    report["failing_test_ids"] = [{"kind": row["kind"], "test": row["test"]} for row in blocks]

def read_source_control(members):
    """Data projection of the retained read_source_control protocol.

    Integrity checks run even when the original gate rejected.
    Original success predicates remain explicit in the separate gate_checks.
    """
    raw = members["RESULT.json"]
    result = document(raw)
    source, original, protocol = (BINDING[key] for key in ("source", "original", "protocol"))
    require(result["schema"] == "hepta.audit.current1913-authority-entry-actions-source-controls.v1"
            and result["source_only"] is True, "original result schema or source-only scope differs")
    require(result["source_head"] == source["head"] and result["source_tree"] == source["tree"]
            and result["source_count"] == source["files"] and result["source_bytes"] == source["bytes"]
            and result["expected_tests"] == 53 and result["test_seconds"] == 180
            and result["cleanup_seconds"] == result["cleanup_escalation_seconds"] == 3,
            "source53 source or original budgets differ")
    require(all(result[name] is False for name in (
        "native_executed", "native_construct_qualified", "whole_cold_qualified",
        "whole_native_delivery_qualified")), "source53 has an expanded qualification claim")
    require(tuple(result["all_test_selectors"]) == tuple(protocol["selectors"]),
            "source53 selectors differ")
    test = result["test"]
    require(result["passed"] is BINDING["original_terminal"]["passed"]
            and all(test[name] == value and type(test[name]) is type(value)
                    for name, value in BINDING["original_terminal"].items() if name != "passed"),
            "this fixed actual original has a different terminal record")
    for name in ("stdout", "stderr"):
        require(pin(members[name + ".bin"]) == test[name], "source53 original stream differs")
    require(pin(members["stderr.bin"]) == BINDING["stderr"], "fixed original stderr differs")
    require(result["source_before"] == result["source_after"], "source53 original snapshot records differ")
    maps = []
    for label in ("SOURCE_BEFORE", "SOURCE_AFTER"):
        zipped = members[label + ".json.gz"]
        data = uncompress(zipped, protocol["max_map_expanded_bytes"])
        summary = result[label.lower()]
        require(pin(zipped) == summary["map_gzip"] and pin(data) == summary["map"],
                "source53 snapshot pins differ")
        rows = document(data)
        require(type(rows) is dict and len(rows) == source["files"]
                and sum(row["bytes"] for row in rows.values()) == source["bytes"],
                "source53 full source denominator differs")
        for name, row in rows.items():
            require(canonical_path(name) and type(row) is dict
                    and set(row) == {"bytes", "sha256", "git_blob", "git_mode", "mode", "nlink", "physical"}
                    and type(row["bytes"]) is int and row["bytes"] >= 0
                    and re.fullmatch(r"[0-9a-f]{64}", row["sha256"]) is not None
                    and re.fullmatch(r"[0-9a-f]{40}", row["git_blob"]) is not None
                    and row["nlink"] == 1 and row["git_mode"] in ("100644", "100755")
                    and row["mode"] == (0o755 if row["git_mode"] == "100755" else 0o644)
                    and type(row["physical"]) is list and len(row["physical"]) == 9
                    and all(type(value) is int for value in row["physical"]),
                    "source53 complete row or physical/mode fields differ")
            observed = row["physical"]
            require(stat.S_ISREG(observed[2]) and stat.S_IMODE(observed[2]) == row["mode"]
                    and observed[5] == row["nlink"] and observed[6] == row["bytes"],
                    "source53 recorded physical fields are internally inconsistent")
        require(metadata_tree(rows) == source["tree"], "source53 full source metadata Merkle root differs")
        ordered = sorted(rows, key=lambda name: name.encode())
        listing = b"".join((rows[name]["git_mode"] + " blob " + rows[name]["git_blob"]
                            + "\t" + name).encode() + b"\0" for name in ordered)
        index = b"".join((rows[name]["git_mode"] + " " + rows[name]["git_blob"]
                          + " 0\t" + name).encode() + b"\0" for name in ordered)
        require(pin(listing) == summary["tree_listing"] and pin(index) == summary["index"],
                "source53 recorded tree listing or clean index differs")
        require(summary["head"] == source["head"] and summary["tree"] == source["tree"]
                and summary["files"] == source["files"] and summary["source_bytes"] == source["bytes"],
                "source53 snapshot identity differs")
        commit_raw = members[label + ".commit"]
        require(blob(commit_raw, "commit") == source["head"]
                and pin(commit_raw) == summary["commit"]
                and commit_raw.split(b"\n", 1)[0] == ("tree " + source["tree"]).encode(),
                "source53 complete actual commit bytes differ")
        maps.append((data, rows))
    require(maps[0][0] == maps[1][0]
            and members["SOURCE_BEFORE.commit"] == members["SOURCE_AFTER.commit"],
            "source53 full original physical maps or raw commits differ")
    rows = maps[0][1]
    for label in ("RUNNER_BEFORE", "RUNNER_AFTER"):
        record = document(members[label + ".json"])
        require(record == result[label.lower()] and record["head"] == original["runner_head"]
                and record["tree"] == original["runner_tree"], "source53 original runner identity differs")
        require(set(record["files"]) == set(BINDING["runner_files"]),
                "source53 runner file inventory differs")
        for name, expected in BINDING["runner_files"].items():
            actual = members["runner/" + name]
            require(full_pin(actual) == expected
                    and record["files"][name] == {**expected, "git_mode": "100644"},
                    "source53 complete runner bytes differ")
        require(metadata_tree(record["files"]) == original["runner_tree"],
                "source53 runner metadata Merkle root differs")
        ordered = sorted(record["files"], key=lambda name: name.encode())
        index = b"".join(("100644 " + record["files"][name]["git_blob"]
                          + " 0\t" + name).encode() + b"\0" for name in ordered)
        require(pin(index) == record["index"], "source53 runner index differs")
    require(result["runner_before"] == result["runner_after"], "source53 original runner changed")
    environment = result["environment"]
    require(environment["trigger_head"] == original["runner_head"]
            and str(environment["run_id"]) == str(original["run_id"])
            and str(environment["run_attempt"]) == str(original["run_attempt"])
            and environment["repository"] == BINDING["repository"],
            "source53 original Actions run differs")
    actual_owner = members["runner/observe_current1913.py"]
    start = actual_owner.index(b'\n    argv = [sys.executable, "-B", "tools/run_hia_unittest_gate.py", *INPUT["test_selectors"]]') + 1
    marker = b'    report["passed"] = True\n'
    stop = actual_owner.index(marker, start) + len(marker)
    require(pin(actual_owner[start:stop]) == BINDING["owner"]
            and result["original_test_owner"] == BINDING["owner"],
            "source53 original process owner bytes differ")
    require(result["command"] == [environment["executable"], "-B", "tools/run_hia_unittest_gate.py",
                                 *protocol["selectors"]], "source53 original argv differs")
    authority_raw = members["HIA_NATIVE_SOURCE_AUTHORITY.json"]
    authority = document(authority_raw)
    require(full_pin(authority_raw) == BINDING["authority"]
            and result["native_authority"] == {**pin(authority_raw), "files": 1913, "changed": False},
            "source53 actual authority bytes or report differ")
    names = authority["paths"]
    require(type(names) is list and len(names) == len(set(names)) == 1913
            and all(name in rows for name in names), "source53 native authority inventory differs")
    actual_authority_row = rows["docs/HIA_NATIVE_SOURCE_AUTHORITY.json"]
    require({key: actual_authority_row[key] for key in ("bytes", "sha256", "git_blob")}
            == BINDING["authority"], "source53 authority is not the recorded source file")
    actual_contract_row = rows["docs/HIA_SELFHOST_CORE_SUPPORT.json"]
    require({key: actual_contract_row[key] for key in ("bytes", "sha256", "git_blob")}
            == BINDING["contract"], "source53 pending contract source identity differs")
    require(result["pending_native_contract"] == {
        "old_contract": {key: BINDING["contract"][key] for key in ("bytes", "sha256")},
        "source_inputs": 1912, "changed_actual_inputs": BINDING["pending"],
        "actual_native_producer_executed": False, "new_preseed_required": True,
        "normal_native_prepare_required": True, "source_gate_grants_native_construction": False},
        "source53 pending native contract admission differs")
    stderr = members["stderr.bin"]
    gate_checks = {
        "original_passed": result["passed"] is True,
        "source_unchanged": result["source_unchanged"] is True,
        "runner_unchanged": result["runner_unchanged"] is True,
        "returncode_zero": test["returncode"] == 0,
        "no_timeout": test["timeout"] is False,
        "process_group_terminal": test["group_terminal"] is True,
        "echild": test["echild"] is True,
        "waitpid_none": test["waitpid"] is None,
        "exact_53": test["tests"] == 53 and re.findall(rb"Ran (\d+) tests? in", stderr) == [b"53"],
        "zero_skips": test["skipped"] == 0 and not re.search(rb"skipped=[1-9][0-9]*", stderr),
        "complete_success_output": re.search(rb"\nOK\n?$", stderr) is not None,
    }
    report["original_gate_checks"] = gate_checks
    report["original_source_gate_accepted"] = all(gate_checks.values())
    report["original_result"] = {**full_pin(raw), "passed": result["passed"],
                                 "test": test, "error": result.get("error"),
                                 "after_error": result.get("after_error"),
                                 "runner_after_error": result.get("runner_after_error")}
    report["source_control_input"] = {
        "run_id": original["run_id"], "job_id": original["job_id"],
        "runner_head": original["runner_head"], "tests": test["tests"],
        "reexecuted": False, "native_qualification_transferred": False,
        "original_physical_fields_compared_only_within_original_gate": True}
    report["source_metadata"] = {
        **source, "complete_maps_byte_equal": True, "complete_rows_checked": len(rows),
        "complete_merkle_verified": True, "physical_source_files_reread": False}
    report["pending_native_contract"] = result["pending_native_contract"]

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


def publish_one(name):
    raw, stamp = ordinary(OUT / name)
    require(name in retained and full_pin(raw) == retained[name]["pin"]
            and stamp == retained[name]["physical"], "retained original changed before publication")
    identity = blob(raw)
    if identity not in published:
        published[identity] = publish_blob(raw)
    else:
        require({key: published[identity][key] for key in ("bytes", "sha256", "git_blob")}
                == full_pin(raw), "duplicate content identity differs")
    return dict(published[identity])

os.umask(0o077)
require(not OUT.is_relative_to(HERE) and not OUT.exists(),
        "fresh data output must be outside the reader checkout")
OUT.mkdir(parents=True, mode=0o700, exist_ok=False)
reader_before = None
try:
    reader_before = reader_snapshot()
    report["reader_before"] = reader_before
    require(not reader_before["errors"], "reader input capture failed")
    inputs_raw, _ = ordinary(HERE / "INPUTS.json")
    require(full_pin(inputs_raw) == INPUTS_PIN, "fixed data-reader input declaration differs")
    BINDING = document(inputs_raw)
    require(BINDING["schema"] == "hepta.audit.fixed-source53-original-data-inputs.v1"
            and BINDING["repository"] == "TrillionniumFoundation/Hepta",
            "fixed data-reader input schema differs")
    require(os.environ.get("GITHUB_ACTIONS") == "true"
            and os.environ.get("GITHUB_EVENT_NAME") == "push"
            and os.environ.get("GITHUB_REF") == "refs/heads/" + READER_BRANCH
            and os.environ.get("GITHUB_RUN_ATTEMPT") == "1"
            and os.environ.get("GITHUB_REPOSITORY") == BINDING["repository"],
            "not the single original data-reader push attempt")
    report["binding"] = BINDING
    report["reader_environment"] = {
        name: os.environ.get(name) for name in (
            "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT", "GITHUB_SHA", "GITHUB_REF",
            "RUNNER_OS", "RUNNER_ARCH", "ImageOS", "ImageVersion")}
    original = download()
    members = read_members(original)
    diagnose(members)
    read_source_control(members)
    require(report["original_source_gate_accepted"] is BINDING["original_terminal"]["passed"],
            "the complete gate checks disagree with this fixed actual original terminal")
    report["data_integrity_passed"] = True
except BaseException as error:
    report["errors"].append({"stage": "data_readback", "error": type(error).__name__ + ": " + str(error),
                             "traceback": traceback.format_exc()})
finally:
    reader_after = reader_snapshot()
    report["reader_after"] = reader_after
    report["reader_unchanged"] = reader_before is not None and reader_before == reader_after
    if not report["reader_unchanged"]:
        report["data_integrity_passed"] = False
        report["errors"].append({"stage": "reader_after", "error": "complete reader inputs differ"})
    after_errors = []
    for name, expected in list(retained.items()):
        try:
            raw, stamp = ordinary(OUT / name)
            require(full_pin(raw) == expected["pin"] and stamp == expected["physical"],
                    "complete retained data or new custody identity differs")
        except BaseException as error:
            after_errors.append({"path": name, "error": type(error).__name__ + ": " + str(error)})
    report["retained_data_after"] = {"checked": len(retained), "errors": after_errors,
                                    "new_host_physical_observation": True}
    if after_errors:
        report["data_integrity_passed"] = False
    # Failed source gates and data failures are preserved. Publication never depends on PASS.
    priority = ["original/stderr.bin", "original/RESULT.json", "DIAGNOSTICS.json"]
    names = [name for name in priority if name in retained]
    names += sorted(set(retained) - set(names))
    publication_errors = []
    for name in names:
        try:
            transport[name] = publish_one(name)
            if name == "original/stderr.bin":
                print("HIA_ORIGINAL_STDERR_PUBLIC " + json.dumps(transport[name], sort_keys=True), flush=True)
        except BaseException as error:
            publication_errors.append({"path": name, "error": type(error).__name__ + ": " + str(error)})
    report["transport"] = transport
    report["publication_errors"] = publication_errors
    report["seconds"] = time.monotonic() - START
    report["status"] = (("DATA_READBACK_PASS_WITH_ORIGINAL_SOURCE_GATE_PASS"
                         if report["original_source_gate_accepted"] else
                         "DATA_READBACK_PASS_WITH_ORIGINAL_SOURCE_GATE_FAIL")
                        if report["data_integrity_passed"] and not publication_errors
                        else "DATA_READBACK_INCOMPLETE_OR_FAILED")
    save("READBACK.json", wire(report))
    final_publication = {"records": transport, "errors": list(publication_errors), "readback": None}
    try:
        final_publication["readback"] = publish_one("READBACK.json")
    except BaseException as error:
        final_publication["errors"].append(
            {"path": "READBACK.json", "error": type(error).__name__ + ": " + str(error)})
    save("PUBLICATION.json", wire(final_publication))
    print("HIA_SOURCE53_DATA_READBACK " + json.dumps({
        "status": report["status"], "data_integrity_passed": report["data_integrity_passed"],
        "original_source_gate_accepted": report["original_source_gate_accepted"],
        "failing_test_ids": report.get("failing_test_ids"), **final_publication}, sort_keys=True), flush=True)
    DATA_TOKEN = None
raise SystemExit(0 if report["data_integrity_passed"] and not final_publication["errors"]
                 and final_publication["readback"] is not None else 1)
