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
INPUT = json.loads("{\"schema\":\"hepta.audit.hosted-current-native-installation-interface.v1\",\"base_commit\":\"57f980c0b889d24fc6235350b6d7b0fdf7f6a99c\",\"base_tree\":\"1c305c2af06c0e9c057631790dc94132f3fe6643\",\"branch\":\"codex/hia-current-native-installation-public-a79e-r3\",\"expected_ids\":[\"tests.test_hia_current_native_installation_public.CurrentNativeInstallationInterfaceTests.test_actual_long_owner_receipt_and_probe_identity\",\"tests.test_hia_current_native_installation_public.CurrentNativeInstallationInterfaceTests.test_canonical_constructor_call_signatures_remain_usable\",\"tests.test_hia_current_native_installation_public.CurrentNativeInstallationInterfaceTests.test_complete_output_observation_rejects_later_byte_change\",\"tests.test_hia_current_native_installation_public.CurrentNativeInstallationInterfaceTests.test_complete_receipt_bytes_and_only_two_returned_fields\",\"tests.test_hia_current_native_installation_public.CurrentNativeInstallationInterfaceTests.test_complete_request_scope_and_deadline_cannot_be_relabelled\",\"tests.test_hia_current_native_installation_public.CurrentNativeInstallationInterfaceTests.test_complete_stage_domain_refuses_missing_helpers_unknown_imports_or_duplicates\",\"tests.test_hia_current_native_installation_public.CurrentNativeInstallationInterfaceTests.test_current_cold_projection_preserves_complete_publication_domain\",\"tests.test_hia_current_native_installation_public.CurrentNativeInstallationInterfaceTests.test_descriptor_failure_still_closes_all_open_descriptors\",\"tests.test_hia_current_native_installation_public.CurrentNativeInstallationInterfaceTests.test_frames_refuse_invalid_identity_fd_alias_and_capacity\",\"tests.test_hia_current_native_installation_public.CurrentNativeInstallationInterfaceTests.test_original_hia_offsets_select_compiler_before_cold_report\",\"tests.test_hia_current_native_installation_public.CurrentNativeInstallationInterfaceTests.test_original_package_observer_refuses_incomplete_or_legacy_container\",\"tests.test_hia_current_native_installation_public.CurrentNativeInstallationInterfaceTests.test_preflight_failure_closes_actual_captured_input_in_both_entrypoints\",\"tests.test_hia_current_native_installation_public.CurrentNativeInstallationInterfaceTests.test_real_captured_elf_executes_through_the_actual_procfd_caller\",\"tests.test_hia_current_native_installation_public.CurrentNativeInstallationInterfaceTests.test_release_frame_retains_actual_pid_and_full_five_inputs\",\"tests.test_hia_current_native_installation_public.CurrentNativeInstallationInterfaceTests.test_sealed_bytes_refuse_write_resize_and_close_every_fd\",\"tests.test_hia_current_native_installation_public.CurrentNativeInstallationInterfaceTests.test_source_directory_changes_refuse_but_output_membership_is_observed\",\"tests.test_hia_current_native_installation_public.CurrentNativeInstallationInterfaceTests.test_stage_full_bytes_and_original_modes_are_enforced\",\"tests.test_hia_current_native_installation_public.CurrentNativeInstallationInterfaceTests.test_success_is_separate_from_full_raw_receipt_relation\",\"tests.test_hia_current_native_installation_public.CurrentNativeInstallationInterfaceTests.test_worker_options_are_additional_to_original_hiawin01\"],\"expected_count\":19,\"new_sources\":[{\"path\":\"tools/hia_current_installation_inputs.py\",\"bytes\":38300,\"sha256\":\"e3f95a6b1c93878e687cf64334e1d2e48bbf1721463eba4fb56d6549c239dd99\",\"git_blob\":\"ed6523c8e0bbf7ddc8692ea36c2b04fef9588d13\"},{\"path\":\"tools/hia_current_installation_process_owner.py\",\"bytes\":21713,\"sha256\":\"8c9d684e53d12e08104318d3c7be673625ccb983d01086bc5473098c3f982962\",\"git_blob\":\"a48a8d7aa9d8693cbe1a78fa27fd66d1639a7e66\"},{\"path\":\"tools/hia_current_long_process_owner_binding.py\",\"bytes\":4059,\"sha256\":\"458556defc68cd049513f8a845eb58321ff7e254524323b5167428723f5aa8d0\",\"git_blob\":\"4630d010b1117629bf2f51ae90e1c535130f1c73\"},{\"path\":\"tools/hia_current_native_installation.py\",\"bytes\":85514,\"sha256\":\"16a353ee86b277b64e42675f553796d367897f2c6932058f6aab33f6efab35da\",\"git_blob\":\"803ffab55be3d6130889341fd0f177ddbea4b9f6\"},{\"path\":\"tools/build_hia_release_owner.py\",\"bytes\":10570,\"sha256\":\"5a142caa39bad94b184720046ddd5e8e5774b9d1a95f95d025c968b6eb0adc3d\",\"git_blob\":\"2a41bb94ef10dc3cb944e2ad74ff3a287993c1f0\"},{\"path\":\"tools/hia_release_owner_pack_child.py\",\"bytes\":7682,\"sha256\":\"d93c1b5e5c7993731d8e7df23c5e398c6c6f8d777ca5386e614433d38e71c778\",\"git_blob\":\"1b28e9fc00a82a2acbcfc13d54d2abe3344942ae\"},{\"path\":\"tests/test_hia_current_native_installation_public.py\",\"bytes\":29571,\"sha256\":\"86d18af5e6b6d5bdf2121c79990cae228e32eb80a16f1ea6a4d13caf09cec526\",\"git_blob\":\"bf76991da51135bf0b869a7aecb311553a243c5d\"}],\"trigger_projections\":[{\"path\":\".github/workflows/hia-author-tools.yml\",\"before_bytes\":2044,\"before_sha256\":\"32f98d4b401af80d038bdc324358caffcae970ef9c6968971946640d1f74e0a7\",\"after_bytes\":2128,\"after_sha256\":\"c89e3781b3868b3cdab79835d961a2671c12fa39b50fe41db93d0f73d9eada3b\",\"old\":\"  push:\\n    paths:\\n\",\"new\":\"  push:\\n    branches-ignore:\\n      - 'codex/hia-current-native-installation-public-a79e-r3'\\n    paths:\\n\"},{\"path\":\".github/workflows/hia-core.yml\",\"before_bytes\":129444,\"before_sha256\":\"c55fa0e18ff9aab14c76d8a78e42e90918616bc72938b93db7d29ebf461deb30\",\"after_bytes\":129533,\"after_sha256\":\"bd4ea0d1ae1b63aad268b45a0c71a578fb8501e1d7c0f9bcc9ee46c6e346e421\",\"old\":\"on: [push, pull_request, workflow_dispatch]\\n\",\"new\":\"on:\\n  push:\\n    branches-ignore:\\n      - 'codex/hia-current-native-installation-public-a79e-r3'\\n  pull_request:\\n  workflow_dispatch:\\n\"},{\"path\":\".github/workflows/hia-cross-host-preflight.yml\",\"before_bytes\":1803,\"before_sha256\":\"f286dd94acb394f90043dd1861d3ed5c7ded9a2bacc6047c323ff2ed8988d9c3\",\"after_bytes\":1892,\"after_sha256\":\"ed1c077f6226ed85aa04e5735a93d389529df0e62e952498816316199211c624\",\"old\":\"on: [push, pull_request, workflow_dispatch]\\n\",\"new\":\"on:\\n  push:\\n    branches-ignore:\\n      - 'codex/hia-current-native-installation-public-a79e-r3'\\n  pull_request:\\n  workflow_dispatch:\\n\"},{\"path\":\".github/workflows/hia-formal.yml\",\"before_bytes\":22771,\"before_sha256\":\"eed803773e0a1ec1f52b858388147cc1d7cd1c3602606b9bc4b7c49f15d3db66\",\"after_bytes\":22860,\"after_sha256\":\"665644c99bdfcb5b2d729ff57789c33ba19f2dc0c299216b8b48703644da6daf\",\"old\":\"on: [push, pull_request, workflow_dispatch]\\n\",\"new\":\"on:\\n  push:\\n    branches-ignore:\\n      - 'codex/hia-current-native-installation-public-a79e-r3'\\n  pull_request:\\n  workflow_dispatch:\\n\"},{\"path\":\".github/workflows/hia-module-mcp.yml\",\"before_bytes\":6605,\"before_sha256\":\"e776ce5ec12c13affad52b851f3ca4b1f6720e8c8c5593de667fcd38c570f8cb\",\"after_bytes\":6692,\"after_sha256\":\"fe1fffb270e6ad9d089893192f30382cdc9e3c3d7c9adf7e8eea009054431c22\",\"old\":\"'on':\\n- push\\n- pull_request\\n- workflow_dispatch\\n\",\"new\":\"'on':\\n  push:\\n    branches-ignore:\\n      - 'codex/hia-current-native-installation-public-a79e-r3'\\n  pull_request:\\n  workflow_dispatch:\\n\"},{\"path\":\".github/workflows/hia-native-platforms.yml\",\"before_bytes\":7381,\"before_sha256\":\"c4935510e235db2567e1aa52c4987a956e6619a7307f18c716ff88bb5cdc5f8c\",\"after_bytes\":7470,\"after_sha256\":\"7726c7081de200130e987966538ca971610de92c4cdb60c42bbee059766fa277\",\"old\":\"on: [push, pull_request, workflow_dispatch]\\n\",\"new\":\"on:\\n  push:\\n    branches-ignore:\\n      - 'codex/hia-current-native-installation-public-a79e-r3'\\n  pull_request:\\n  workflow_dispatch:\\n\"}],\"driver_path\":\".github/scripts/hia_current_native_installation_interface.py\",\"workflow_path\":\".github/workflows/hia-current-native-installation-interface.yml\",\"qualification_seconds\":180,\"cleanup_seconds\":3,\"whole_seconds\":570,\"scope\":{\"new_public_component_controls\":true,\"actual_hia_release_constructed\":false,\"complete_201_17_installation_qualified\":false,\"runtime_mcp_qualified\":false,\"final_tuple\":null,\"ordinary_procfd_elf_fixture_only\":true},\"expected_ordinary_python_probes\":1,\"expected_ordinary_elf_procfd_probes\":1}")
CHILD = "from __future__ import annotations\nimport hashlib, importlib, json, os\nfrom pathlib import Path\nimport stat, subprocess, sys, time, traceback, unittest\n\nROOT = Path(sys.argv[1]).resolve(strict=True)\nOUT = Path(sys.argv[2]).resolve(strict=True)\nsys.path.insert(0, str(ROOT))\nos.umask(0o077)\ndef require(ok, message):\n    if not ok:\n        raise ValueError(message)\ndef wire(value):\n    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + \"\\n\").encode()\ndef write(path, raw):\n    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)\n    with os.fdopen(fd, \"wb\") as stream:\n        require(stream.write(raw) == len(raw), \"short observation write\")\n        stream.flush()\n        os.fsync(stream.fileno())\ndef physical(value):\n    return tuple(getattr(value, name) for name in\n        (\"st_dev\", \"st_ino\", \"st_mode\", \"st_nlink\", \"st_uid\", \"st_gid\",\n         \"st_size\", \"st_mtime_ns\", \"st_ctime_ns\"))\ndef retain(path, destination):\n    before = path.lstat()\n    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1\n            and 0 <= before.st_size <= 4 << 20, \"ordinary bounded original required\")\n    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)\n    try:\n        require(physical(os.fstat(fd)) == physical(before), \"opened original changed\")\n        chunks, left = [], before.st_size\n        while left:\n            raw = os.read(fd, min(65536, left))\n            require(bool(raw), \"original shortened\")\n            chunks.append(raw)\n            left -= len(raw)\n        require(not os.read(fd, 1) and physical(os.fstat(fd)) == physical(before)\n                == physical(path.lstat()), \"original changed while observed\")\n    finally:\n        os.close(fd)\n    raw = b\"\".join(chunks)\n    write(destination, raw)\n    return {\"original_path\": str(path), \"retained_path\": str(destination),\n            \"bytes\": len(raw), \"sha256\": hashlib.sha256(raw).hexdigest(),\n            \"physical\": list(physical(before))}\ndef flatten(suite):\n    for test in suite:\n        if isinstance(test, unittest.TestSuite):\n            yield from flatten(test)\n        else:\n            yield test\n\nmodule = importlib.import_module(\"tests.test_hia_current_native_installation_public\")\nmodule.EVIDENCE_ROOT = OUT/\"interfaces\"\nloader = unittest.TestLoader()\nsuite = loader.loadTestsFromModule(module)\nids = [test.id() for test in flatten(suite)]\nexpected = json.loads((OUT/\"EXPECTED.json\").read_bytes())\nwrite(OUT/\"DISCOVERY.json\",wire({\"ids\":ids,\"count\":len(ids),\"loader_errors\":loader.errors}))\nrequire(not loader.errors and ids == expected[\"expected_ids\"] and len(ids) == 19,\n        \"complete natural interface discovery differs\")\nclass Result(unittest.TextTestResult):\n    def __init__(self, *args, **kwargs):\n        super().__init__(*args, **kwargs)\n        self.started_ids = []\n        self.completed_ids = []\n    def startTest(self, test):\n        self.started_ids.append(test.id())\n        super().startTest(test)\n    def stopTest(self, test):\n        self.completed_ids.append(test.id())\n        super().stopTest(test)\n\nstarted = time.monotonic_ns()\nresult = None\nfailure = None\ntry:\n    result = unittest.TextTestRunner(verbosity=2,resultclass=Result).run(suite)\nexcept BaseException as error:\n    failure={\"error\":repr(error),\"traceback\":traceback.format_exc()}\n    traceback.print_exc()\nfinally:\n    records=module.OBSERVATIONS\n    write(OUT/\"OBSERVATIONS.json\",wire(records))\n    data={\"status\":\"FAIL\",\"discovered\":ids,\"tests_run\":result.testsRun if result else 0,\n          \"started\":result.started_ids if result else [],\"completed\":result.completed_ids if result else [],\n          \"failures\":[[test.id(),detail] for test,detail in result.failures] if result else [],\n          \"errors\":[[test.id(),detail] for test,detail in result.errors] if result else [],\n          \"skipped\":[[test.id(),why] for test,why in result.skipped] if result else [],\n          \"expected_failures\":[[test.id(),detail] for test,detail in result.expectedFailures] if result else [],\n          \"unexpected_successes\":[test.id() for test in result.unexpectedSuccesses] if result else [],\n          \"actual_hia_release_constructed\":False,\"complete_201_17_installation_qualified\":False,\n          \"ordinary_python_probe_count\":sum(x[\"kind\"]==\"actual_long_owner\" for x in records),\n          \"ordinary_elf_procfd_probe_count\":sum(x[\"kind\"]==\"actual_procfd_elf\" for x in records),\n          \"elapsed_ns\":time.monotonic_ns()-started,\"uncaught\":failure}\n    kinds={x[\"kind\"] for x in records}\n    good=(result is not None and failure is None and result.wasSuccessful()\n          and data[\"tests_run\"]==19 and data[\"discovered\"]==data[\"started\"]==data[\"completed\"]\n          and all(not data[k] for k in (\"failures\",\"errors\",\"skipped\",\"expected_failures\",\"unexpected_successes\"))\n          and len(records)==5 and kinds=={\"actual_long_owner\",\"actual_procfd_elf\",\"sealed_fd\",\n                                         \"preflight_outer\",\"preflight_child\"}\n          and data[\"ordinary_python_probe_count\"]==data[\"ordinary_elf_procfd_probe_count\"]==1\n          and all(x.get(\"actual_hia_program_executed\") is False for x in records\n                  if x[\"kind\"] in (\"actual_long_owner\",\"actual_procfd_elf\")))\n    data[\"status\"]=\"PASS\" if good else \"FAIL\"\n    write(OUT/\"TEST_RESULT.json\",wire(data))\nsys.exit(0 if good else 1)\n"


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

report = {"schema": "hepta.audit.hosted-current-native-installation-interface-report.v1",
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
    require(len(changed) == len(expected) == 15 and changed == expected, "candidate changed another production leaf")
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
    for expected in INPUT["new_sources"]:
        if expected["path"].endswith(".py"):
            ast.parse(complete(ROOT/expected["path"]).decode(),filename=expected["path"])
    source_tree = ast.parse(complete(ROOT / "tests/test_hia_current_native_installation_public.py").decode())
    classes = [node for node in source_tree.body if isinstance(node, ast.ClassDef)
               and node.name == "CurrentNativeInstallationInterfaceTests"]
    require(len(classes) == 1, "original test class required")
    methods = sorted(node.name for node in classes[0].body
                     if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"))
    require(["tests.test_hia_current_native_installation_public.CurrentNativeInstallationInterfaceTests." + name for name in methods]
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
    require(discovery["loader_errors"] == [] and discovery["count"] == 19
            and discovery["ids"] == INPUT["expected_ids"], "nineteen natural controls were not discovered")
    require(result["status"] == "PASS" and result["tests_run"] == 19
            and result["discovered"] == result["started"] == result["completed"] == INPUT["expected_ids"]
            and all(result[name] == [] for name in
                    ("failures", "errors", "skipped", "expected_failures", "unexpected_successes"))
            and result["ordinary_python_probe_count"] == 1 and result["ordinary_elf_procfd_probe_count"] == 1
            and result["actual_hia_release_constructed"] is False
            and result["complete_201_17_installation_qualified"] is False,
            "finite public interface controls did not all pass")
    require(len(calls) == 5 and {row["kind"] for row in calls} ==
            {"actual_long_owner","actual_procfd_elf","sealed_fd","preflight_outer","preflight_child"},
            "complete finite interface observation domain differs")
    procfd = next(row for row in calls if row["kind"] == "actual_procfd_elf")
    require(procfd["execute_returncode"] == 0 and procfd["actual_hia_program_executed"] is False
            and procfd["installation_result_correctly_refused"] is True
            and procfd["sysctl_changed"] is False and procfd["program_is_tool_fixture"] is True,
            "ordinary sealed ELF execution observation differs")
    report["result"] = {"count": 19, "ordinary_python_probe_count": 1,"ordinary_elf_procfd_probe_count":1,
                        "test_result": pin(tests / "TEST_RESULT.json"),
                        "discovery": pin(tests / "DISCOVERY.json"),
                        "observations": pin(tests / "OBSERVATIONS.json")}
    report["status"] = "PASS_FINITE_CURRENT_NATIVE_INSTALLATION_INTERFACE"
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
print("HIA_NATIVE_INTERFACE_REPORT " + json.dumps(report, sort_keys=True), flush=True)
for relative in ("owner.json", "owner.json.request.json", "owner.json.stdout.log",
                 "owner.json.stderr.log", "stdout.bin", "stderr.bin", "OWNER_RETURNED.json",
                 "INPUT.json", "METHODS.json", "REPORT.json",
                 "tests/DISCOVERY.json", "tests/TEST_RESULT.json", "tests/OBSERVATIONS.json",
                 "tests/interfaces/actual-long-owner/owner.json",
                 "tests/interfaces/actual-long-owner/owner.json.request.json",
                 "tests/interfaces/actual-long-owner/owner.json.stdout.log",
                 "tests/interfaces/actual-long-owner/owner.json.stderr.log",
                 "tests/interfaces/actual-long-owner/stdout.bin",
                 "tests/interfaces/actual-long-owner/stderr.bin",
                 "tests/interfaces/procfd/call/NATIVE_RESULT.json",
                 "tests/interfaces/procfd/call/NATIVE_REQUEST.json",
                 "tests/interfaces/procfd/call/NATIVE_INPUT.bin",
                 "tests/interfaces/procfd/call/stdout.bin",
                 "tests/interfaces/procfd/call/stderr.bin"):
    path = OUT / relative
    if not path.is_file():
        continue
    raw = complete(path)
    encoded = base64.b64encode(raw).decode("ascii")
    blocks = [encoded[offset:offset + 4096] for offset in range(0, len(encoded), 4096)] or [""]
    print("HIA_NATIVE_INTERFACE_FILE " + json.dumps(
        {"relative_path": relative, "pin": pin(path, raw), "count": len(blocks)}, sort_keys=True), flush=True)
    for index, data in enumerate(blocks):
        print("HIA_NATIVE_INTERFACE_FILE_CHUNK " + json.dumps(
            {"relative_path": relative, "index": index, "count": len(blocks), "base64": data},
            sort_keys=True), flush=True)
if (OUT / "READBACK_EVIDENCE.zip").is_file():
    print("HIA_NATIVE_INTERFACE_ARCHIVE " + json.dumps(pin(OUT / "READBACK_EVIDENCE.zip"), sort_keys=True), flush=True)
sys.exit(0 if report["status"] == "PASS_FINITE_CURRENT_NATIVE_INSTALLATION_INTERFACE"
         and time.monotonic_ns()-START < 570_000_000_000 else 1)
