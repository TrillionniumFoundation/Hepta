"""One fixed-source I/O/source gate; no native child main or cold replay is run."""
from __future__ import annotations
import argparse
import ast
import base64
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time

SOURCE_HEAD = "5ba101d85666b650d2496230b79b891215b9546d"
SOURCE_TREE = "3751574da00c50e048830878983d0c0f02e4c019"
SOURCE_FILES = 3372
SOURCE_BYTES = 91092753
ORIGINAL_PYTHON_SHA256 = "ee456eb76dd1a7a1b86a41a8002901f24a7b7ae9ca89ea8ceae77dc5a9f94cba"
CONTRACT = "docs/HIA_SELFHOST_CORE_SUPPORT.json"
OWNER = "tools/hia_selfhost_process_owner.py"
OWNER_SHA256 = "36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2"
NORMAL_WRITER_SHA256 = "fa752ad75b91575419f6a389049f17a171abbb3647e2a4a0ad0bd334dd7ba980"
NEW_CLASSES = ("tests.test_hia_selfhost.DisposableChildIoSourceTests",)
ORIGINAL_CLASSES = (
    "tests.test_hia_selfhost.SelfhostSourceTests",
    "tests.test_hia_selfhost_contract.SelfhostContractTests",
    "tests.test_hia_selfhost_native_observer.NativeObserverFrameSourceTests",
)
CLASS_COUNTS = {
    NEW_CLASSES[0]: 5, ORIGINAL_CLASSES[0]: 34,
    ORIGINAL_CLASSES[1]: 7, ORIGINAL_CLASSES[2]: 7,
}
def require(value, message):
    if not value:
        raise AssertionError(message)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def git_blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()

def wire(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()

def pin(raw):
    return {"bytes": len(raw), "sha256": sha(raw), "git_blob": git_blob(raw)}

def create(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(raw)

def git(source, *args, env=None, data=None):
    p = subprocess.run(["git", "-C", str(source), *args], input=data,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       env=env, timeout=30, check=False)
    require(p.returncode == 0, {"git": list(args), "stderr": p.stderr.decode("utf-8", "replace")})
    return p.stdout

def snapshot(source, entries, expected_git, output, label):
    mapping, physical = {}, {}
    for entry in entries:
        path = source / entry["path"]
        before = path.lstat()
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1, "ordinary one-link source: " + entry["path"])
        mode = 0o755 if entry["mode"] == "100755" else 0o644
        require(stat.S_IMODE(before.st_mode) == mode, "source mode: " + entry["path"])
        raw = path.read_bytes()
        after = path.lstat()
        require((before.st_dev, before.st_ino, before.st_mode, before.st_size, before.st_mtime_ns, before.st_ctime_ns) ==
                (after.st_dev, after.st_ino, after.st_mode, after.st_size, after.st_mtime_ns, after.st_ctime_ns),
                "source changed during capture: " + entry["path"])
        digest = git_blob(raw)
        if expected_git is not None:
            require(digest == expected_git[entry["path"]], "source Git bytes: " + entry["path"])
        mapping[entry["path"]] = {"bytes": len(raw), "mode": entry["mode"], "git_blob": digest, "sha256": sha(raw)}
        physical[entry["path"]] = {"dev": after.st_dev, "ino": after.st_ino, "mode": after.st_mode,
                                  "nlink": after.st_nlink, "bytes": after.st_size,
                                  "mtime_ns": after.st_mtime_ns, "ctime_ns": after.st_ctime_ns}
    raw, physical_raw = wire(mapping), wire(physical)
    create(output / (label + ".source-map.json"), raw)
    create(output / (label + ".physical-map.json"), physical_raw)
    require(not git(source, "ls-files", "--others", "--exclude-standard", "-z"), "untracked source files")
    return mapping, physical, {"source": pin(raw), "physical": pin(physical_raw),
                               "files": len(mapping), "total_bytes": sum(x["bytes"] for x in mapping.values())}

def inventory(source):
    rows = []
    for raw in git(source, "ls-tree", "-r", "-z", "HEAD").split(b"\0"):
        if not raw:
            continue
        meta, name = raw.split(b"\t", 1)
        mode, kind, digest = meta.decode("ascii").split()
        relative = name.decode("utf-8")
        require(kind == "blob" and mode in ("100644", "100755"), "closed regular source tree")
        require(relative and not relative.startswith("/") and ".." not in relative.split("/"), "source path")
        rows.append({"path": relative, "mode": mode, "git_blob": digest})
    require(len(rows) == SOURCE_FILES and len({x["path"] for x in rows}) == SOURCE_FILES, "source file count")
    return rows

def class_inventory(source):
    result = {}
    for dotted, count in CLASS_COUNTS.items():
        module, name = dotted.rsplit(".", 1)
        parsed = ast.parse((source / (module.replace(".", "/") + ".py")).read_bytes())
        classes = [x for x in parsed.body if isinstance(x, ast.ClassDef) and x.name == name]
        require(len(classes) == 1, "class inventory: " + dotted)
        methods = [x.name for x in classes[0].body if isinstance(x, ast.FunctionDef) and x.name.startswith("test_")]
        require(len(methods) == count and len(set(methods)) == count and not classes[0].decorator_list,
                "unchanged non-skipped source class: " + dotted)
        result[dotted] = methods
    return result

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    source, output = Path(args.source).resolve(), Path(args.output).resolve()
    require(not output.exists() and source != output and source not in output.parents, "independent new output")
    output.mkdir(parents=True, mode=0o700)
    result = {"schema": "hepta.audit.disposable-child-io-controls.v1", "status": "HOLD",
              "source_head": SOURCE_HEAD, "source_tree": SOURCE_TREE, "calls": [],
              "qualification_seconds_per_call": 180, "cleanup_seconds_per_call": 3,
              "native_main_executed": False, "cold_executed": False, "production_activated": False,
              "scope": "5 new I/O and 48 original source/VM controls; normal support-contract writer/check",
              "observer": pin(Path(__file__).read_bytes())}
    started = time.monotonic()
    entries = None
    try:
        require(sys.version_info[:3] == (3, 14, 10), "original Python version")
        result["python"] = {"version": sys.version, "path": str(Path(sys.executable).resolve()),
                            "sha256": sha(Path(sys.executable).read_bytes())}
        require(result["python"]["sha256"] == ORIGINAL_PYTHON_SHA256, "original Python image")
        require(git(source, "rev-parse", "HEAD").decode().strip() == SOURCE_HEAD, "source HEAD")
        require(git(source, "rev-parse", "HEAD^{tree}").decode().strip() == SOURCE_TREE, "source tree")
        require(not git(source, "status", "--porcelain=v1", "--untracked-files=all"), "initial source clean")
        entries = inventory(source)
        expected = {x["path"]: x["git_blob"] for x in entries}
        before, physical_before, before_pin = snapshot(source, entries, expected, output, "before")
        require(before_pin["total_bytes"] == SOURCE_BYTES, "complete source byte count")
        result["before"] = before_pin
        result["tests"] = class_inventory(source)
        require(sha((source / OWNER).read_bytes()) == OWNER_SHA256, "original owner bytes")
        require(sha((source / "tools/generate_hia_selfhost_contract.py").read_bytes()) == NORMAL_WRITER_SHA256,
                "original normal writer bytes")
        old_contract = (source / CONTRACT).read_bytes()
        create(output / "contract.before.json", old_contract)
        spec = importlib.util.spec_from_file_location("_fixed_source_owner", source / OWNER)
        owner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(owner)
        home, tmp = output / "home", output / "tmp"
        home.mkdir(); tmp.mkdir()
        env = {"PATH": str(Path(sys.executable).parent) + ":/usr/bin:/bin",
               "HOME": str(home), "TMPDIR": str(tmp), "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "TZ": "UTC",
               "PYTHONHASHSEED": "0", "PYTHONDONTWRITEBYTECODE": "1"}
        def call(label, argv, expected_tests=None):
            directory = output / label
            directory.mkdir()
            began = time.monotonic()
            receipt = owner.run_owned(argv, cwd=source, env=env, stdout_path=directory / "stdout",
                                      stderr_path=directory / "stderr", receipt_path=directory / "owner.json",
                                      qualification_seconds=180, cleanup_seconds=3)
            row = {"label": label, "argv": argv, "elapsed_seconds": time.monotonic() - began,
                   "owner": receipt, "stdout": pin((directory / "stdout").read_bytes()),
                   "stderr": pin((directory / "stderr").read_bytes())}
            result["calls"].append(row)
            require(receipt.get("status") == "OWNED_PROCESS_COMPLETED" and receipt.get("returncode") == 0
                    and receipt.get("exit_observed_before_deadline") is True
                    and receipt.get("timed_out") is False and receipt.get("cleanup", {}).get("complete") is True,
                    {"call_failed": label, "owner": receipt})
            if expected_tests is not None:
                raw = (directory / "stderr").read_text()
                match = re.findall(r"^Ran (\d+) tests? in [0-9.]+s$", raw, re.M)
                require(match == [str(expected_tests)] and raw.rstrip().endswith("OK"),
                        {"test_count_or_result": label})
                row["tests_run"], row["skipped"] = expected_tests, 0
            return row
        gate = str(source / "tools/run_hia_unittest_gate.py")
        call("01-io", [sys.executable, "-B", gate, *NEW_CLASSES], 5)
        after_io, physical_io, io_pin = snapshot(source, entries, expected, output, "after-io")
        require(after_io == before and physical_io == physical_before, "I/O controls changed source")
        result["after_io"] = io_pin
        call("02-normal-contract", [sys.executable, "-B", str(source / "tools/generate_hia_selfhost_contract.py")])
        new_contract = (source / CONTRACT).read_bytes()
        old_doc, new_doc = json.loads(old_contract), json.loads(new_contract)
        expected_doc = json.loads(old_contract)
        for name in ("tools/hia_selfhost_child.py", "tests/test_hia_selfhost.py"):
            expected_doc["source_identity"]["files"][name] = before[name]["sha256"]
        require(new_doc == expected_doc and new_contract != old_contract, "normal contract changed outside two source pins")
        create(output / "contract.generated.json", new_contract)
        result["normal_contract"] = {"before": pin(old_contract), "after": pin(new_contract),
                                    "changed_source_pins": ["tools/hia_selfhost_child.py", "tests/test_hia_selfhost.py"],
                                    "support_and_profile_unchanged": True}
        generated_expected = dict(expected)
        generated_expected[CONTRACT] = git_blob(new_contract)
        prepared, physical_prepared, prepared_pin = snapshot(source, entries, generated_expected, output, "prepared")
        require({name for name in before if before[name] != prepared[name]} == {CONTRACT}, "normal writer output domain")
        require(all(physical_before[name] == physical_prepared[name] for name in before if name != CONTRACT),
                "normal writer touched non-output source")
        result["prepared"] = prepared_pin
        call("03-original-source", [sys.executable, "-B", gate, *ORIGINAL_CLASSES], 48)
        call("04-contract-check", [sys.executable, "-B", str(source / "tools/generate_hia_selfhost_contract.py"), "--check"])
        after, physical_after, after_pin = snapshot(source, entries, generated_expected, output, "after")
        require(after == prepared and physical_after == physical_prepared, "source controls/check changed generated source")
        result["after"] = after_pin
        require(git(source, "rev-parse", "HEAD").decode().strip() == SOURCE_HEAD, "HEAD moved")
        require(git(source, "diff", "--name-only").decode().splitlines() == [CONTRACT], "source status")
        git(source, "diff", "--check")
        git(source, "hash-object", "-w", "--stdin", data=new_contract)
        private_env = dict(os.environ, GIT_INDEX_FILE=str(output / "generated-source.index"))
        git(source, "read-tree", "HEAD", env=private_env)
        git(source, "update-index", "--cacheinfo", "100644", git_blob(new_contract), CONTRACT, env=private_env)
        generated_tree = git(source, "write-tree", env=private_env).decode().strip()
        result["generated_source_tree"] = generated_tree
        result["status"] = "PASS"
    except BaseException as error:
        result["error"] = {"type": type(error).__name__, "message": str(error)[:8192]}
    finally:
        if result["status"] != "PASS" and entries is not None:
            try:
                _, _, failure_pin = snapshot(source, entries, None, output, "failure-after")
                result["failure_after"] = failure_pin
            except BaseException as error:
                result["failure_capture_error"] = {"type": type(error).__name__, "message": str(error)[:2048]}
        result["elapsed_seconds"] = time.monotonic() - started
        raw = wire(result)
        create(output / "RESULT.json", raw)
        manifest = []
        for path in sorted(output.rglob("*")):
            if path.is_file():
                manifest.append({"path": path.relative_to(output).as_posix(), **pin(path.read_bytes())})
        create(output / "MANIFEST.json", wire({"schema": "hepta.audit.file-manifest.v1", "files": manifest}))
        # Exact small results, logs and generated declaration; no credentials or product images.
        names = ["RESULT.json", "MANIFEST.json", "contract.generated.json"]
        for row in result["calls"]:
            names.extend([row["label"] + "/stdout", row["label"] + "/stderr"])
        for name in names:
            path = output / name
            if path.is_file():
                data = path.read_bytes()
                print("HIA_IO_ORIGINAL " + json.dumps({"path": name, **pin(data),
                      "data_base64": base64.b64encode(data).decode("ascii")}, sort_keys=True), flush=True)
        print(json.dumps({"status": result["status"], "result": pin(raw),
                          "native_main_executed": False, "cold_executed": False}, sort_keys=True), flush=True)
    return 0 if result["status"] == "PASS" else 1

if __name__ == "__main__":
    raise SystemExit(main())
