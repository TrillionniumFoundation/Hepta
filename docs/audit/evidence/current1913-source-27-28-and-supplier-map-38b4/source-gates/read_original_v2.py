#!/usr/bin/env python3
"""Read two already-completed source-control artifacts. Never execute product code."""
import ast
import gzip
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import stat
import zipfile

BASE = Path("/workspace/scratch/38b49c2e4241/native-1913-38b4/source-27-28-readback-v1/artifacts")
OUT = Path("/workspace/scratch/38b49c2e4241/native-1913-38b4/source-27-28-readback-v1")
INPUTS = [
    dict(run=49496787730, job=152376717338, artifact=16861560561, tests=27,
         archive_bytes=2055252, archive_sha256="a8685c5b1342b0a01716031b7bf30ecff7664608fd6339ff8f7292bebd1294a1",
         head="e6b15bd24a2ba2b39a778ab4417c83c8142a0188", tree="424d584a6f5ae0bbe8d791f48902da3b5236bee0",
         source_bytes=704443176, runner="1e19ef8b27991c9b23d01be0ae937f01b3ea2a45",
         runner_tree="f3b15b6e1b9b5b2f4b44c8288bc0932a21307637"),
    dict(run=49500671192, job=152390008813, artifact=16860822398, tests=28,
         archive_bytes=2062906, archive_sha256="cd399b4a2002b7e93d4ddb7d48c29158b76771430d5456009571bbebbe4fee0e",
         head="9029e1172bee41697bb856a20b7b763e3b18bd82", tree="b0e9e921387c6ee612286a8bc518955ce2d656e0",
         source_bytes=704615744, runner="7074549e48758f4a6170fa6d4f0d71329534fb5a",
         runner_tree="9a2d2186fb690c80d237419c44dd33441a22ccf6"),
]
OWNER_SHA = "2db0eb85d2be8d70b2d601287e4e9161c32ae85381a2f8417a6d36d9c24b4437"

def git_hash(kind, raw):
    return hashlib.sha1(kind.encode() + b" " + str(len(raw)).encode() + b"\0" + raw).hexdigest()

def pin(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(), git_blob=git_hash("blob", raw))

def tree_hash(files):
    node = {}
    for name, row in files.items():
        parts = PurePosixPath(name).parts
        assert parts and not name.startswith("/") and all(p not in ("", ".", "..") for p in parts)
        here = node
        for part in parts[:-1]:
            here = here.setdefault(part, {})
            assert isinstance(here, dict)
        assert parts[-1] not in here
        here[parts[-1]] = (row["git_mode"], row["git_blob"])
    def encode(here):
        rows = []
        for name, item in here.items():
            if isinstance(item, dict):
                mode, digest, key = "40000", encode(item), name.encode() + b"/"
            else:
                mode, digest = item
                key = name.encode()
                assert mode in ("100644", "100755")
            rows.append((key, mode.encode()+b" "+name.encode()+b"\0"+bytes.fromhex(digest)))
        return git_hash("tree", b"".join(raw for _, raw in sorted(rows)))
    return encode(node)

def check_pin(raw, value):
    actual = pin(raw)
    assert actual["bytes"] == value["bytes"] and actual["sha256"] == value["sha256"]
    if "git_blob" in value:
        assert actual["git_blob"] == value["git_blob"]
    return actual

def write_exact(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        assert path.read_bytes() == raw, str(path)
    else:
        with path.open("xb") as stream:
            stream.write(raw)

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    reports = []
    for row in INPUTS:
        raw = (BASE / (str(row["run"]) + ".zip")).read_bytes()
        check_pin(raw, dict(bytes=row["archive_bytes"], sha256=row["archive_sha256"]))
        dest = OUT / str(row["run"])
        with zipfile.ZipFile(BASE / (str(row["run"]) + ".zip")) as archive:
            names = archive.namelist()
            assert len(names) == 12 and len(names) == len(set(names)) and archive.testzip() is None
            members = {}
            for item in archive.infolist():
                assert not item.is_dir() and not item.filename.startswith("/")
                assert ".." not in PurePosixPath(item.filename).parts
                data = archive.read(item)
                assert len(data) == item.file_size
                members[item.filename] = {**pin(data), "crc32": item.CRC, "zip_mode": item.external_attr >> 16}
            result_raw = archive.read("RESULT.json")
            result = json.loads(result_raw)
            assert result["schema"] == "hepta.audit.current1913-bound-actions-source-controls.v1"
            assert result["source_head"] == row["head"] and result["source_tree"] == row["tree"]
            assert result["source_count"] == 11244 and result["source_bytes"] == row["source_bytes"]
            assert result["passed"] is True and result["source_only"] is True
            assert result["source_unchanged"] is True and result["runner_unchanged"] is True
            assert result["native_executed"] is False and result["native_construct_qualified"] is False
            assert result["whole_cold_qualified"] is False and result["whole_native_delivery_qualified"] is False
            assert (result["test_seconds"], result["cleanup_seconds"], result["cleanup_escalation_seconds"]) == (180, 3, 3)
            assert result["expected_tests"] == row["tests"]
            test = result["test"]
            assert test["tests"] == row["tests"] and test["skipped"] == 0
            assert test["returncode"] == 0 and test["timeout"] is False
            assert test["group_terminal"] is True and test["echild"] is True and test["waitpid"] is None
            environment = result["environment"]
            assert environment["run_id"] == str(row["run"]) and environment["run_attempt"] == "1"
            assert environment["trigger_head"] == row["runner"]
            assert environment["cpu_affinity_actual"] == [environment["selected_cpu"]] and environment["nice_actual"] == 10
            assert environment["provider"] == "GitHub Actions" and environment["python"].startswith("3.12.12 ")
            deps = {x["name"]: x["version"] for x in environment["dependencies"]}
            for name, version in (("jsonschema","4.26.0"),("setuptools","78.1.1"),("z3-solver","4.15.4.0")):
                assert deps[name] == version
            before_gz = archive.read("SOURCE_BEFORE.json.gz")
            after_gz = archive.read("SOURCE_AFTER.json.gz")
            assert before_gz == after_gz
            before_raw = gzip.decompress(before_gz)
            after_raw = gzip.decompress(after_gz)
            assert before_raw == after_raw and result["source_before"] == result["source_after"]
            check_pin(before_gz, result["source_before"]["map_gzip"])
            check_pin(before_raw, result["source_before"]["map"])
            files = json.loads(before_raw)
            assert len(files) == 11244 and sum(x["bytes"] for x in files.values()) == row["source_bytes"]
            for name, entry in files.items():
                assert entry["git_mode"] in ("100644", "100755")
                assert entry["mode"] == int(entry["git_mode"],8) & 0o777
                assert entry["nlink"] == 1 and len(entry["physical"]) == 9
                assert stat.S_ISREG(entry["physical"][2]) and entry["physical"][5] == 1
                assert entry["physical"][6] == entry["bytes"]
                assert len(bytes.fromhex(entry["git_blob"])) == 20 and len(bytes.fromhex(entry["sha256"])) == 32
            assert tree_hash(files) == row["tree"]
            raw_commit = archive.read("SOURCE_BEFORE.commit")
            assert raw_commit == archive.read("SOURCE_AFTER.commit")
            assert git_hash("commit", raw_commit) == row["head"]
            assert raw_commit.startswith(("tree " + row["tree"] + "\n").encode())
            check_pin(raw_commit, result["source_before"]["commit"])
            authority = archive.read("HIA_NATIVE_SOURCE_AUTHORITY.json")
            check_pin(authority, result["native_authority"])
            check_pin(authority, files["docs/HIA_NATIVE_SOURCE_AUTHORITY.json"])
            assert result["native_authority"]["files"] == 1913 and result["native_authority"]["changed"] is False
            paths = json.loads(authority)["paths"]
            assert len(paths) == 1913 and len(set(paths)) == 1913 and set(paths) <= set(files)
            runner_before_raw = archive.read("RUNNER_BEFORE.json")
            assert runner_before_raw == archive.read("RUNNER_AFTER.json")
            runner = json.loads(runner_before_raw)
            assert runner == result["runner_before"] == result["runner_after"]
            assert runner["head"] == row["runner"] and runner["tree"] == row["runner_tree"]
            assert set(runner["files"]) == {".github/workflows/hia-current1913-source.yml","observe_current1913.py"}
            assert tree_hash(runner["files"]) == row["runner_tree"]
            for name, value in runner["files"].items():
                check_pin(archive.read("runner/" + name), value)
            observer = archive.read("runner/observe_current1913.py")
            start = observer.index(b'\n    argv = [sys.executable, "-B", "tools/run_hia_unittest_gate.py", INPUT["test_selector"]]') + 1
            marker = b'    report["passed"] = True\n'
            end = observer.index(marker, start) + len(marker)
            owner = observer[start:end]
            assert len(owner) == 2142 and hashlib.sha256(owner).hexdigest() == OWNER_SHA
            assert result["original_test_owner"] == dict(bytes=2142,sha256=OWNER_SHA)
            assigns = {n.targets[0].id: n.value for n in ast.parse(observer).body
                       if isinstance(n, ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0], ast.Name)}
            declared_methods = ast.literal_eval(assigns["EXPECTED_METHODS"])
            assert declared_methods == result["test_methods"] and len(set(declared_methods)) == row["tests"]
            stdout = archive.read("stdout.bin")
            stderr = archive.read("stderr.bin")
            check_pin(stdout, test["stdout"]); check_pin(stderr, test["stderr"])
            assert stdout == b""
            log = stderr.decode("utf-8")
            actual_methods = re.findall(r"^(test_\w+) \([^\n]+\) \.\.\. ok$", log, re.MULTILINE)
            assert len(actual_methods) == row["tests"] and set(actual_methods) == set(declared_methods)
            assert re.search(r"\nRan " + str(row["tests"]) + r" tests in [0-9.]+s\n\nOK\n", log)
            for name in ("RESULT.json","stderr.bin","stdout.bin"):
                write_exact(dest / name, archive.read(name))
            report = dict(
                schema="hepta.audit.current1913.original-source-gate-readback.v1",
                status="PASS", run_id=row["run"], job_id=row["job"], artifact_id=row["artifact"],
                source_head=row["head"], source_tree=row["tree"], source_files=11244,
                source_bytes=row["source_bytes"], source_capture_and_physical_before_after_exact=True,
                source_tree_independently_recomputed=True, source_commit_original_bytes_verified=True,
                runner_head=row["runner"], runner_tree=row["runner_tree"], runner_complete_bytes_unchanged=True,
                archive=pin(raw), members=members, actual_tests=row["tests"], skipped=0,
                test_owner_seconds=test["seconds"], outer_seconds=result["seconds"],
                test_wall_limit_seconds=180, cleanup_seconds=3, cleanup_escalation_seconds=3,
                process_group_terminal=True, kernel_echild=True, timeout=False,
                native_authority_files=1913, original_test_owner=dict(bytes=2142,sha256=OWNER_SHA),
                native_executed_by_reader=False, whole_cold_qualified=False, ordinary_qualified=False,
                source_bytes_reread_by_reader=False,
                source_bytes_custody="Full original GitHub runner capture, SHA256, Git blobs, mode and physical identity; reader verifies all captured rows and Merkle tree without reexecuting product.")
            write_exact(dest / "READBACK.json", (json.dumps(report,sort_keys=True,indent=2)+"\n").encode())
            reports.append(report)
    summary = dict(schema="hepta.audit.current1913.two-original-source-gates.v1",status="PASS",
                   independent_runs=reports, product_executed_by_reader=False,
                   current_1913_whole_native_qualified=False, ordinary_qualified=False)
    write_exact(OUT / "SUMMARY.json", (json.dumps(summary,sort_keys=True,indent=2)+"\n").encode())
    print(json.dumps({"status":"PASS","runs":[{"run":x["run_id"],"tests":x["actual_tests"],
          "test_seconds":x["test_owner_seconds"],"tree":x["source_tree"]} for x in reports]}))
if __name__ == "__main__":
    main()
