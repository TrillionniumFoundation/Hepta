"""Finite public protocol controls; no installation or release qualification."""
from __future__ import annotations
import ast, base64, hashlib, importlib.metadata, json, os
from pathlib import Path
import stat, subprocess, sys, time, traceback, zipfile

START = time.monotonic_ns()
ROOT = Path(sys.argv[1]).resolve(strict=True)
OUT = Path(sys.argv[2]).resolve()
os.umask(0o077)
OUT.mkdir(mode=0o700, parents=True, exist_ok=False)
sys.path.insert(0, str(ROOT))
INPUT = json.loads("{\"schema\":\"hepta.audit.hosted-release-owner-pack-protocol.v1\",\"base_commit\":\"57f980c0b889d24fc6235350b6d7b0fdf7f6a99c\",\"base_tree\":\"1c305c2af06c0e9c057631790dc94132f3fe6643\",\"branch\":\"codex/hia-release-owner-pack-protocol-a79e-r1\",\"expected_ids\":[\"tests.test_hia_release_owner_build.ReleaseOwnerPackProtocolTests.test_assembly_refuses_incomplete_sources_before_any_capture_or_child\",\"tests.test_hia_release_owner_build.ReleaseOwnerPackProtocolTests.test_closed_schema_and_original_output_capacity_precede_native_mapping\",\"tests.test_hia_release_owner_build.ReleaseOwnerPackProtocolTests.test_complete_three_part_extents_are_required_before_native_mapping\",\"tests.test_hia_release_owner_build.ReleaseOwnerPackProtocolTests.test_release_and_worker_protocols_remain_disjoint\",\"tests.test_hia_release_owner_build.ReleaseOwnerPackProtocolTests.test_zero_result_native_fixture_retains_full_output_and_is_not_a_product\"],\"expected_count\":5,\"expected_native_child_invocations\":17,\"new_sources\":[{\"path\":\"tools/build_hia_release_owner.py\",\"sha256\":\"5a142caa39bad94b184720046ddd5e8e5774b9d1a95f95d025c968b6eb0adc3d\",\"bytes\":10570,\"git_blob\":\"2a41bb94ef10dc3cb944e2ad74ff3a287993c1f0\"},{\"path\":\"tools/hia_release_owner_pack_child.py\",\"sha256\":\"d93c1b5e5c7993731d8e7df23c5e398c6c6f8d777ca5386e614433d38e71c778\",\"bytes\":7682,\"git_blob\":\"1b28e9fc00a82a2acbcfc13d54d2abe3344942ae\"},{\"path\":\"tests/test_hia_release_owner_build.py\",\"sha256\":\"7534dcdabd79f66f505b02c27750f5e0b34b03d4b83770c9f1fa992ce764592a\",\"bytes\":5858,\"git_blob\":\"f3077c8967989b694ae82ad05ed849dc4e268ba3\"}],\"trigger_projections\":[{\"path\":\".github/workflows/hia-author-tools.yml\",\"before_bytes\":2044,\"before_sha256\":\"32f98d4b401af80d038bdc324358caffcae970ef9c6968971946640d1f74e0a7\",\"after_bytes\":2121,\"after_sha256\":\"d51e11117d0d136847f30ba85cad51f86d0d5e5f3d7789d15daa62e026680663\",\"old\":\"  push:\\n    paths:\\n\",\"new\":\"  push:\\n    branches-ignore:\\n      - 'codex/hia-release-owner-pack-protocol-a79e-r1'\\n    paths:\\n\"},{\"path\":\".github/workflows/hia-core.yml\",\"before_bytes\":129444,\"before_sha256\":\"c55fa0e18ff9aab14c76d8a78e42e90918616bc72938b93db7d29ebf461deb30\",\"after_bytes\":129526,\"after_sha256\":\"ad03aba7ad4b1924487fa50c94ad845efdb3ff26eb2614badc4efdab162f189c\",\"old\":\"on: [push, pull_request, workflow_dispatch]\\n\",\"new\":\"on:\\n  push:\\n    branches-ignore:\\n      - 'codex/hia-release-owner-pack-protocol-a79e-r1'\\n  pull_request:\\n  workflow_dispatch:\\n\"},{\"path\":\".github/workflows/hia-cross-host-preflight.yml\",\"before_bytes\":1803,\"before_sha256\":\"f286dd94acb394f90043dd1861d3ed5c7ded9a2bacc6047c323ff2ed8988d9c3\",\"after_bytes\":1885,\"after_sha256\":\"f2ab5f6fcd049fe061fc692f21a93ebb4906c352f79b6bd1b89a22595d8892d1\",\"old\":\"on: [push, pull_request, workflow_dispatch]\\n\",\"new\":\"on:\\n  push:\\n    branches-ignore:\\n      - 'codex/hia-release-owner-pack-protocol-a79e-r1'\\n  pull_request:\\n  workflow_dispatch:\\n\"},{\"path\":\".github/workflows/hia-formal.yml\",\"before_bytes\":22771,\"before_sha256\":\"eed803773e0a1ec1f52b858388147cc1d7cd1c3602606b9bc4b7c49f15d3db66\",\"after_bytes\":22853,\"after_sha256\":\"f2ea61ece42d03454d9b48e3315dad94dcef5a7c5c9929b9521cf11c618ee2b4\",\"old\":\"on: [push, pull_request, workflow_dispatch]\\n\",\"new\":\"on:\\n  push:\\n    branches-ignore:\\n      - 'codex/hia-release-owner-pack-protocol-a79e-r1'\\n  pull_request:\\n  workflow_dispatch:\\n\"},{\"path\":\".github/workflows/hia-module-mcp.yml\",\"before_bytes\":6605,\"before_sha256\":\"e776ce5ec12c13affad52b851f3ca4b1f6720e8c8c5593de667fcd38c570f8cb\",\"after_bytes\":6685,\"after_sha256\":\"9abe99bdbff8bf41b44a366e971cd0fa3812e3f7b7188681458465850029ce68\",\"old\":\"'on':\\n- push\\n- pull_request\\n- workflow_dispatch\\n\",\"new\":\"'on':\\n  push:\\n    branches-ignore:\\n      - 'codex/hia-release-owner-pack-protocol-a79e-r1'\\n  pull_request:\\n  workflow_dispatch:\\n\"},{\"path\":\".github/workflows/hia-native-platforms.yml\",\"before_bytes\":7381,\"before_sha256\":\"c4935510e235db2567e1aa52c4987a956e6619a7307f18c716ff88bb5cdc5f8c\",\"after_bytes\":7463,\"after_sha256\":\"bceb866a31bf309c3899aee3f41ed890bd7525183f22ce5faf402131a8c9f578\",\"old\":\"on: [push, pull_request, workflow_dispatch]\\n\",\"new\":\"on:\\n  push:\\n    branches-ignore:\\n      - 'codex/hia-release-owner-pack-protocol-a79e-r1'\\n  pull_request:\\n  workflow_dispatch:\\n\"}],\"driver_path\":\".github/scripts/hia_release_owner_pack_protocol.py\",\"workflow_path\":\".github/workflows/hia-release-owner-pack-protocol.yml\",\"qualification_seconds\":180,\"cleanup_seconds\":3,\"whole_seconds\":570,\"scope\":{\"new_public_component_controls\":true,\"actual_hia_release_constructed\":false,\"complete_201_17_installation_qualified\":false,\"runtime_mcp_qualified\":false,\"final_tuple\":null}}")
CHILD = "from __future__ import annotations\nimport hashlib, importlib, json, os\nfrom pathlib import Path\nimport stat, subprocess, sys, time, traceback, unittest\n\nROOT = Path(sys.argv[1]).resolve(strict=True)\nOUT = Path(sys.argv[2]).resolve(strict=True)\nsys.path.insert(0, str(ROOT))\nos.umask(0o077)\ndef require(ok, message):\n    if not ok:\n        raise ValueError(message)\ndef wire(value):\n    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + \"\\n\").encode()\ndef write(path, raw):\n    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)\n    with os.fdopen(fd, \"wb\") as stream:\n        require(stream.write(raw) == len(raw), \"short observation write\")\n        stream.flush()\n        os.fsync(stream.fileno())\ndef physical(value):\n    return tuple(getattr(value, name) for name in\n        (\"st_dev\", \"st_ino\", \"st_mode\", \"st_nlink\", \"st_uid\", \"st_gid\",\n         \"st_size\", \"st_mtime_ns\", \"st_ctime_ns\"))\ndef retain(path, destination):\n    before = path.lstat()\n    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1\n            and 0 <= before.st_size <= 4 << 20, \"ordinary bounded original required\")\n    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)\n    try:\n        require(physical(os.fstat(fd)) == physical(before), \"opened original changed\")\n        chunks, left = [], before.st_size\n        while left:\n            raw = os.read(fd, min(65536, left))\n            require(bool(raw), \"original shortened\")\n            chunks.append(raw)\n            left -= len(raw)\n        require(not os.read(fd, 1) and physical(os.fstat(fd)) == physical(before)\n                == physical(path.lstat()), \"original changed while observed\")\n    finally:\n        os.close(fd)\n    raw = b\"\".join(chunks)\n    write(destination, raw)\n    return {\"original_path\": str(path), \"retained_path\": str(destination),\n            \"bytes\": len(raw), \"sha256\": hashlib.sha256(raw).hexdigest(),\n            \"physical\": list(physical(before))}\ndef flatten(suite):\n    for test in suite:\n        if isinstance(test, unittest.TestSuite):\n            yield from flatten(test)\n        else:\n            yield test\n\nmodule = importlib.import_module(\"tests.test_hia_release_owner_build\")\nloader = unittest.TestLoader()\nsuite = loader.loadTestsFromModule(module)\nids = [test.id() for test in flatten(suite)]\nexpected = json.loads((OUT / \"EXPECTED.json\").read_bytes())\nwrite(OUT / \"DISCOVERY.json\", wire({\"ids\": ids, \"count\": len(ids), \"loader_errors\": loader.errors}))\nrequire(not loader.errors and ids == expected[\"expected_ids\"] and len(ids) == 5,\n        \"complete natural five-method discovery differs\")\nobservations = OUT / \"observations\"\nobservations.mkdir(mode=0o700)\nreal_run = subprocess.run\nrecords = []\nallowed = {str(ROOT / \"tools/hia_release_owner_pack_child.py\"),\n           str(ROOT / \"tools/hia_worker_install_owner_pack_child.py\")}\ndef observed_run(*args, **kwargs):\n    command = args[0] if args else kwargs.get(\"args\")\n    if not (type(command) is list and len(command) == 6 and command[3] in allowed):\n        return real_run(*args, **kwargs)\n    require(command[:3] == [sys.executable, \"-I\", \"-B\"]\n            and set(kwargs) == {\"cwd\", \"env\", \"capture_output\", \"timeout\"}\n            and kwargs[\"capture_output\"] is True and kwargs[\"timeout\"] == 20\n            and kwargs[\"env\"] == {\"PATH\": \"\", \"LANG\": \"C\", \"LC_ALL\": \"C\"},\n            \"original native child command/options changed\")\n    folder = Path(kwargs[\"cwd\"])\n    request = Path(command[4])\n    require(folder == folder.resolve(strict=True) and request == folder / \"REQUEST.json\",\n            \"original isolated test directory differs\")\n    target = observations / (\"%02d\" % (len(records) + 1))\n    target.mkdir(mode=0o700)\n    record = {\"command\": command, \"cwd\": str(folder), \"environment\": kwargs[\"env\"],\n              \"timeout_seconds\": 20, \"started_ns\": time.monotonic_ns(), \"original_files\": {}}\n    records.append(record)\n    for name in (\"REQUEST.json\", \"image.bin\", \"input.bin\"):\n        record[\"original_files\"][name] = retain(folder / name, target / (\"before-\" + name))\n    write(target / \"INVOCATION.json\", wire(record))\n    result = None\n    try:\n        result = real_run(*args, **kwargs)\n        record[\"returncode\"] = result.returncode\n        write(target / \"stdout.bin\", result.stdout)\n        write(target / \"stderr.bin\", result.stderr)\n        return result\n    except BaseException as error:\n        record[\"error\"] = repr(error)\n        if isinstance(error, subprocess.TimeoutExpired):\n            write(target / \"timeout.stdout.bin\", error.stdout or b\"\")\n            write(target / \"timeout.stderr.bin\", error.stderr or b\"\")\n        raise\n    finally:\n        record[\"elapsed_ns\"] = time.monotonic_ns() - record[\"started_ns\"]\n        try:\n            after = {}\n            for name in (\"REQUEST.json\", \"image.bin\", \"input.bin\"):\n                after[name] = retain(folder / name, target / (\"after-\" + name))\n                require(all(after[name][key] == record[\"original_files\"][name][key]\n                            for key in (\"original_path\", \"bytes\", \"sha256\", \"physical\")),\n                        \"complete original native input changed\")\n            record[\"after_files\"] = after\n            record[\"output_files\"] = {}\n            for name in (\"output.bin\", \"workspace.bin\"):\n                path = folder / name\n                if path.exists():\n                    record[\"output_files\"][name] = retain(path, target / name)\n            record[\"original_inputs_unchanged\"] = True\n        except BaseException as error:\n            record[\"observation_error\"] = repr(error)\n            raise\n        finally:\n            write(target / \"RETURNED.json\", wire(record))\n\nclass Result(unittest.TextTestResult):\n    def __init__(self, *args, **kwargs):\n        super().__init__(*args, **kwargs)\n        self.started_ids = []\n        self.completed_ids = []\n    def startTest(self, test):\n        self.started_ids.append(test.id())\n        super().startTest(test)\n    def stopTest(self, test):\n        self.completed_ids.append(test.id())\n        super().stopTest(test)\n\nstarted = time.monotonic_ns()\nresult = None\nfailure = None\nsubprocess.run = observed_run\ntry:\n    result = unittest.TextTestRunner(verbosity=2, resultclass=Result).run(suite)\nexcept BaseException as error:\n    failure = {\"error\": repr(error), \"traceback\": traceback.format_exc()}\n    traceback.print_exc()\nfinally:\n    subprocess.run = real_run\n    write(OUT / \"OBSERVATIONS.json\", wire(records))\n    data = {\"status\": \"FAIL\", \"discovered\": ids, \"tests_run\": result.testsRun if result else 0,\n            \"started\": result.started_ids if result else [], \"completed\": result.completed_ids if result else [],\n            \"failures\": [[test.id(), detail] for test, detail in result.failures] if result else [],\n            \"errors\": [[test.id(), detail] for test, detail in result.errors] if result else [],\n            \"skipped\": [[test.id(), reason] for test, reason in result.skipped] if result else [],\n            \"expected_failures\": [[test.id(), detail] for test, detail in result.expectedFailures] if result else [],\n            \"unexpected_successes\": [test.id() for test in result.unexpectedSuccesses] if result else [],\n            \"native_child_invocations\": len(records),\n            \"actual_hia_release_constructed\": False, \"native_fixture_bytes\": 6,\n            \"complete_201_17_installation_qualified\": False,\n            \"elapsed_ns\": time.monotonic_ns() - started, \"uncaught\": failure}\n    good = (result is not None and failure is None and result.wasSuccessful()\n            and data[\"tests_run\"] == 5 and data[\"discovered\"] == data[\"started\"] == data[\"completed\"]\n            and all(not data[key] for key in (\"failures\", \"errors\", \"skipped\", \"expected_failures\", \"unexpected_successes\"))\n            and len(records) == 17 and all(row.get(\"original_inputs_unchanged\") is True\n                                           and not row.get(\"error\") and not row.get(\"observation_error\") for row in records)\n            and sum(row.get(\"returncode\") == 0 for row in records) == 1)\n    data[\"status\"] = \"PASS\" if good else \"FAIL\"\n    write(OUT / \"TEST_RESULT.json\", wire(data))\nsys.exit(0 if good else 1)\n"

def require(ok, message):
    if not ok:
        raise ValueError(message)
def wire(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
def create(path, raw):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        require(stream.write(raw) == len(raw), "incomplete evidence write")
        stream.flush()
        os.fsync(stream.fileno())
def physical(value):
    return tuple(getattr(value, name) for name in
        ("st_dev", "st_ino", "st_mode", "st_nlink", "st_uid", "st_gid",
         "st_size", "st_mtime_ns", "st_ctime_ns"))
def complete(path, limit=128 << 20):
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and 0 <= before.st_size <= limit,
            "bounded ordinary captured file required: " + str(path))
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        require(physical(os.fstat(fd)) == physical(before), "captured open differs")
        chunks, remaining = [], before.st_size
        while remaining:
            part = os.read(fd, min(65536, remaining))
            require(bool(part), "captured file shortened")
            chunks.append(part)
            remaining -= len(part)
        require(not os.read(fd, 1) and physical(os.fstat(fd)) == physical(before)
                == physical(path.lstat()), "captured file changed while reading")
    finally:
        os.close(fd)
    return b"".join(chunks)
def pin(path, raw=None):
    raw = complete(path) if raw is None else raw
    return {"path": str(path), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
def budget():
    remaining = 570 - (time.monotonic_ns() - START) / 1e9
    require(remaining > 0, "finite whole570 budget elapsed")
    return remaining
def git(*args):
    result = subprocess.run(["git", *args], cwd=ROOT, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=min(30, budget()), check=False)
    require(result.returncode == 0, "read-only Git command failed: " + repr(args) +
            " " + result.stderr.decode(errors="replace"))
    return result.stdout
def snapshot(label):
    tree = git("ls-tree", "-r", "-z", "HEAD")
    rows = []
    for entry in tree.split(b"\0"):
        if not entry:
            continue
        budget()
        header, encoded_path = entry.split(b"\t", 1)
        mode, kind, oid = header.decode("ascii").split(" ")
        relative = encoded_path.decode("utf-8")
        path = ROOT / relative
        require(kind == "blob" and not Path(relative).is_absolute() and ".." not in Path(relative).parts,
                "complete tracked file relation required")
        before = path.lstat()
        if mode == "120000":
            require(stat.S_ISLNK(before.st_mode), "tracked symlink kind changed")
            raw = os.fsencode(os.readlink(path))
        else:
            require(mode in ("100644", "100755") and stat.S_ISREG(before.st_mode),
                    "tracked regular file kind changed")
            raw = complete(path)
            require(bool(before.st_mode & 0o111) == (mode == "100755"), "tracked executable mode changed")
        require(physical(before) == physical(path.lstat()), "tracked input identity changed")
        blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        require(blob == oid, "complete tracked bytes differ: " + relative)
        rows.append({"path": relative, "mode": mode, "bytes": len(raw),
                     "sha256": hashlib.sha256(raw).hexdigest(), "git_blob": blob})
    require(git("status", "--porcelain=v1", "--untracked-files=all") == b"", "checkout must remain clean")
    index = git("ls-files", "--stage", "-z")
    expected_index = b"".join((row["mode"] + " " + row["git_blob"] + " 0\t" + row["path"]).encode()
                             + b"\0" for row in rows)
    require(index == expected_index, "complete index differs from tree")
    create(OUT / (label + ".tree.z"), tree)
    create(OUT / (label + ".index.z"), index)
    create(OUT / (label + ".json"), wire(rows))
    return rows

report = {"schema": "hepta.audit.hosted-release-owner-pack-protocol-report.v1",
          "status": "FAIL", "input": INPUT, "closure_errors": [],
          "actual_qualification_started": False, **INPUT["scope"]}
before = None
python_before = None
create(OUT / "INPUT.json", wire(INPUT))
tests = OUT / "tests"
tests.mkdir(mode=0o700)
temporary = OUT / "tmp"
temporary.mkdir(mode=0o700)
child_path = OUT / "CONTROL_CHILD.py"
create(child_path, CHILD.encode())
create(tests / "EXPECTED.json", wire({"expected_ids": INPUT["expected_ids"]}))
report["child"] = pin(child_path)
try:
    require(sys.platform == "linux" and os.uname().machine == "x86_64",
            "actual Linux x86-64 native fixture required")
    require(sys.version_info[:3] == (3, 14, 10), "pinned hosted Python version differs")
    versions = {name: importlib.metadata.version(name) for name in ("jsonschema", "z3-solver")}
    require(versions == {"jsonschema": "4.26.0", "z3-solver": "4.15.4.0"}, "pinned hosted dependencies differ")
    python_before = pin(Path(sys.executable).resolve(strict=True))
    report["hosted_tools"] = {"python": python_before, "version": sys.version, "packages": versions,
                              "private_h_tool_fence_claimed": False}
    commit = git("rev-parse", "HEAD").decode().strip()
    tree = git("rev-parse", "HEAD^{tree}").decode().strip()
    require(commit == os.environ["GITHUB_SHA"] and os.environ["GITHUB_REF_NAME"] == INPUT["branch"],
            "actual independent branch/head differs")
    require(git("rev-list", "--parents", "-n", "1", "HEAD").decode().split() == [commit, INPUT["base_commit"]],
            "one exact fixed57 parent required")
    require(git("rev-parse", INPUT["base_commit"] + "^{tree}").decode().strip() == INPUT["base_tree"],
            "fixed57 base tree differs")
    raw_commit = git("cat-file", "commit", "HEAD")
    create(OUT / "CURRENT.commit", raw_commit)
    create(OUT / "BASE.commit", git("cat-file", "commit", INPUT["base_commit"]))
    require(raw_commit.startswith(("tree " + tree + "\nparent " + INPUT["base_commit"] + "\n").encode()),
            "raw commit tree/sole parent differs")
    delta = git("diff", "--no-renames", "--name-only", "-z", INPUT["base_commit"], "HEAD")
    changed = sorted(x.decode() for x in delta.split(b"\0") if x)
    expected = sorted([row["path"] for row in INPUT["new_sources"]] +
                      [row["path"] for row in INPUT["trigger_projections"]] +
                      [INPUT["driver_path"], INPUT["workflow_path"]])
    require(len(changed) == 11 and changed == expected, "candidate changed another production leaf")
    create(OUT / "EXACT_DELTA.z", delta)
    report["source_commit"] = commit
    report["source_tree"] = tree
    relations = OUT / "workflow-relations"
    relations.mkdir(mode=0o700)
    for relation in INPUT["trigger_projections"]:
        previous = git("show", INPUT["base_commit"] + ":" + relation["path"])
        current = complete(ROOT / relation["path"])
        old, new = relation["old"].encode(), relation["new"].encode()
        require(len(previous) == relation["before_bytes"] and len(current) == relation["after_bytes"]
                and hashlib.sha256(previous).hexdigest() == relation["before_sha256"]
                and hashlib.sha256(current).hexdigest() == relation["after_sha256"]
                and previous.count(old) == current.count(new) == 1
                and previous.replace(old, new) == current and current.replace(new, old) == previous,
                "exact independent branch push filter differs")
        create(relations / (Path(relation["path"]).name + ".before"), previous)
        create(relations / (Path(relation["path"]).name + ".after"), current)
    create(relations / "EXACT.json", wire(INPUT["trigger_projections"]))
    before = snapshot("SOURCE_BEFORE")
    table = {row["path"]: row for row in before}
    for expected in INPUT["new_sources"]:
        require(all(table[expected["path"]][name] == expected[name]
                    for name in ("bytes", "sha256", "git_blob")), "complete new source pin differs")
    source_tree = ast.parse(complete(ROOT / "tests/test_hia_release_owner_build.py").decode())
    classes = [node for node in source_tree.body if isinstance(node, ast.ClassDef)
               and node.name == "ReleaseOwnerPackProtocolTests"]
    require(len(classes) == 1, "original test class required")
    methods = sorted(node.name for node in classes[0].body
                     if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"))
    require(["tests.test_hia_release_owner_build.ReleaseOwnerPackProtocolTests." + name for name in methods]
            == INPUT["expected_ids"], "complete source method domain differs")
    create(OUT / "METHODS.json", wire(methods))
    from tools import hia_selfhost_process_owner as owner
    require(owner.QUALIFICATION_SECONDS == 180 and owner.CLEANUP_SECONDS == 3,
            "original owner budgets differ")
    require(budget() > 183, "insufficient whole570 time for original finite owner")
    command = [sys.executable, "-I", "-B", str(child_path), str(ROOT), str(tests)]
    environment = {"HOME": os.environ["HOME"], "PATH": os.environ["PATH"], "LANG": "C.UTF-8",
                   "LC_ALL": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0",
                   "TMPDIR": str(temporary)}
    returned = owner.run_owned(command, cwd=ROOT, env=environment,
        stdout_path=OUT / "stdout.bin", stderr_path=OUT / "stderr.bin",
        receipt_path=OUT / "owner.json", qualification_seconds=180, cleanup_seconds=3)
    create(OUT / "OWNER_RETURNED.json", wire(returned))
    report["owner"] = returned
    report["actual_qualification_started"] = returned.get("qualification_started") is True
    raw_receipt = complete(OUT / "owner.json")
    receipt = json.loads(raw_receipt)
    request_raw = complete(OUT / "owner.json.request.json")
    request = json.loads(request_raw)
    require(set(returned) == set(receipt) | {"supervisor_returncode", "receipt_sha256"}
            and all(returned[key] == value for key, value in receipt.items()),
            "complete original receipt and exact two returned fields differ")
    require(returned["receipt_sha256"] == hashlib.sha256(raw_receipt).hexdigest()
            and receipt["request_sha256"] == hashlib.sha256(request_raw).hexdigest(),
            "complete owner request/receipt pins differ")
    require(request["command"] == command and request["cwd"] == str(ROOT)
            and request["env"] == environment and request["parent_pid"] == os.getpid()
            and request["deadline_ns"] - request["started_ns"] == 180_000_000_000
            and request["qualification_seconds"] == 180 and request["cleanup_seconds"] == 3,
            "actual command, environment, identity or fixed budget differs")
    require(receipt["implementation_sha256"] ==
            hashlib.sha256(complete(ROOT / "tools/hia_selfhost_process_owner.py")).hexdigest(),
            "owner implementation differs")
    require(receipt["status"] == "OWNED_PROCESS_COMPLETED" and type(receipt["returncode"]) is int
            and receipt["returncode"] == 0 and type(returned["supervisor_returncode"]) is int
            and returned["supervisor_returncode"] == 0 and receipt["timed_out"] is False
            and receipt["exit_observed_before_deadline"] is True and receipt["interrupted_signals"] == []
            and receipt["event_overflow"] is False, "finite original owner did not complete successfully")
    cleanup = receipt["cleanup"]
    require(cleanup["complete"] is True and cleanup["observed_echild"] is True
            and cleanup["leader_reaped"] is True and cleanup["deadline_exceeded"] is False
            and cleanup["errors"] == [] and cleanup["remaining_direct_children"] == []
            and cleanup["elapsed_ns"] <= 3_000_000_000, "original cleanup/ECHILD incomplete")
    discovery = json.loads(complete(tests / "DISCOVERY.json"))
    result = json.loads(complete(tests / "TEST_RESULT.json"))
    calls = json.loads(complete(tests / "OBSERVATIONS.json"))
    require(discovery["loader_errors"] == [] and discovery["count"] == 5
            and discovery["ids"] == INPUT["expected_ids"], "five natural controls were not discovered")
    require(result["status"] == "PASS" and result["tests_run"] == 5
            and result["discovered"] == result["started"] == result["completed"] == INPUT["expected_ids"]
            and all(result[name] == [] for name in
                    ("failures", "errors", "skipped", "expected_failures", "unexpected_successes"))
            and result["native_child_invocations"] == len(calls) == 17
            and result["actual_hia_release_constructed"] is False
            and result["complete_201_17_installation_qualified"] is False,
            "finite protocol controls did not all pass")
    require(all(row.get("original_inputs_unchanged") is True and "error" not in row
                and "observation_error" not in row for row in calls),
            "native child original input closure failed")
    report["result"] = {"count": 5, "native_child_invocations": 17,
                        "test_result": pin(tests / "TEST_RESULT.json"),
                        "discovery": pin(tests / "DISCOVERY.json"),
                        "observations": pin(tests / "OBSERVATIONS.json")}
    report["status"] = "PASS_FINITE_RELEASE_OWNER_PACK_PROTOCOL"
except BaseException as error:
    report.update(status="FAIL", error=repr(error), traceback=traceback.format_exc())
    traceback.print_exc()
finally:
    if before is not None:
        try:
            after = snapshot("SOURCE_AFTER")
            require(after == before, "complete tracked source changed during finite control")
            report["source_before"] = pin(OUT / "SOURCE_BEFORE.json")
            report["source_after"] = pin(OUT / "SOURCE_AFTER.json")
            report["source_files"] = len(before)
            report["source_bytes"] = sum(row["bytes"] for row in before)
        except BaseException as error:
            report["closure_errors"].append("source: " + repr(error))
    if python_before is not None:
        try:
            require(pin(Path(sys.executable).resolve(strict=True)) == python_before, "hosted Python changed")
        except BaseException as error:
            report["closure_errors"].append("python: " + repr(error))
    report["owner_files"] = []
    for name in ("owner.json", "owner.json.request.json", "owner.json.stdout.log",
                 "owner.json.stderr.log", "stdout.bin", "stderr.bin"):
        path = OUT / name
        if path.is_file():
            report["owner_files"].append(pin(path))
    try:
        budget()
        excluded = {prefix + suffix for prefix in ("SOURCE_BEFORE", "SOURCE_AFTER")
                    for suffix in (".json", ".tree.z", ".index.z")}
        paths = sorted(path for path in OUT.rglob("*") if path.is_file())
        members = [{**pin(path), "relative_path": path.relative_to(OUT).as_posix()} for path in paths]
        create(OUT / "MEMBERS.json", wire(members))
        archive = OUT / "READBACK_EVIDENCE.zip"
        selected = [path for path in paths + [OUT / "MEMBERS.json"]
                    if path.relative_to(OUT).as_posix() not in excluded]
        with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as bundle:
            for path in selected:
                budget()
                bundle.writestr(path.relative_to(OUT).as_posix(), complete(path))
        with zipfile.ZipFile(archive, "r") as bundle:
            require(bundle.testzip() is None and bundle.namelist() ==
                    [path.relative_to(OUT).as_posix() for path in selected], "complete archive extent/CRC differs")
            for path in selected:
                budget()
                require(bundle.read(path.relative_to(OUT).as_posix()) == complete(path),
                        "complete archived original differs")
        report["archive"] = pin(archive)
        report["archive_excluded_tables"] = sorted(excluded)
        report["archive_exclusions_retained_in_uploaded_artifact"] = True
        report["members"] = pin(OUT / "MEMBERS.json")
        budget()
    except BaseException as error:
        report["closure_errors"].append("archive/whole570: " + repr(error))
    report["whole_elapsed_ns"] = time.monotonic_ns() - START
    if report["closure_errors"] or report["whole_elapsed_ns"] > 570_000_000_000:
        report["status"] = "FAIL"
    create(OUT / "REPORT.json", wire(report))

# Full raw observations and both complete source tables are also uploaded as
# ordinary files. These compact log copies preserve the original bytes.
print("HIA_RELEASE_PACK_REPORT " + json.dumps(report, sort_keys=True), flush=True)
for relative in ("owner.json", "owner.json.request.json", "owner.json.stdout.log",
                 "owner.json.stderr.log", "stdout.bin", "stderr.bin", "OWNER_RETURNED.json",
                 "INPUT.json", "METHODS.json", "REPORT.json",
                 "tests/DISCOVERY.json", "tests/TEST_RESULT.json", "tests/OBSERVATIONS.json"):
    path = OUT / relative
    if not path.is_file():
        continue
    raw = complete(path)
    encoded = base64.b64encode(raw).decode("ascii")
    blocks = [encoded[offset:offset + 4096] for offset in range(0, len(encoded), 4096)] or [""]
    print("HIA_RELEASE_PACK_FILE " + json.dumps(
        {"relative_path": relative, "pin": pin(path, raw), "count": len(blocks)}, sort_keys=True), flush=True)
    for index, data in enumerate(blocks):
        print("HIA_RELEASE_PACK_FILE_CHUNK " + json.dumps(
            {"relative_path": relative, "index": index, "count": len(blocks), "base64": data},
            sort_keys=True), flush=True)
if (OUT / "READBACK_EVIDENCE.zip").is_file():
    print("HIA_RELEASE_PACK_ARCHIVE " + json.dumps(pin(OUT / "READBACK_EVIDENCE.zip"), sort_keys=True), flush=True)
sys.exit(0 if report["status"] == "PASS_FINITE_RELEASE_OWNER_PACK_PROTOCOL" else 1)
