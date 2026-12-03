"""Two explicit current-source inputs to the unchanged reference QA history.

The physical installed-resource and budget tests remain their complete current
modules. Their existing, independently pinned histories supply values for the
old reference assertions. No filesystem read is replaced by historical bytes.
"""
from hashlib import sha256
import json
from pathlib import Path
import stat

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "tests/hia_reference_profile_current_bindings.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
FIXTURE = "tests/fixtures/hia_reference_profile_current_bindings_v1.json"
FIXTURE_PIN = {'bytes': 3938, 'sha256': 'a8040e6198b10d6824540d90b411dda3106c07f8e49555a40eae4a4b9611d646'}
MIGRATION = "tests/hia_reference_profile_migration.py"
MIGRATION_PIN = {"bytes": 4624, "sha256": "a6d779051ae298c5ae07ba550d1ac412e4465b7eaa9e1279d206723a263f90c2"}
HELPER = "tests/hia_reference_profile_history.py"
HELPER_PIN = {"bytes": 2472, "sha256": "afd75b65a9ebaacc2c2cef918d43445b42829b66cdbce11b2c5a16e8e982d9e3"}
PATHS = ("tests/test_hia_agent_installed_resources.py", "tests/test_hia_execution_budget_native.py")
INTEGRATION_TEST = "tests/test_hia_reference_profile_history.py"


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError("current reference binding requires complete immutable bytes")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def original_test_source(root, data, *, take=Path.read_bytes):
    """Undo only this adapter's explicit two-line test input wiring."""
    root = Path(root)
    captured = {}
    def capture(name):
        path = root / name
        if any(not stat.S_ISDIR(parent.lstat().st_mode) for parent in path.parents):
            raise ValueError("reference binding integration source is redirected")
        before = path.lstat()
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            raise ValueError("reference binding integration source is not an ordinary single-link file")
        raw = take(path)
        pin(raw)
        after = path.lstat()
        identity = lambda value: (value.st_dev, value.st_ino, value.st_mode, value.st_uid,
                                  value.st_gid, value.st_nlink, value.st_size,
                                  value.st_mtime_ns, value.st_ctime_ns)
        row = (raw, identity(after))
        if identity(before) != identity(after) or (name in captured and captured[name] != row):
            raise ValueError("reference binding integration source changed during capture")
        captured[name] = row
        return raw
    if capture(INTEGRATION_TEST) != data:
        raise ValueError("reference binding integration data is not its physical capture")
    try:
        if capture(SOURCE) != EXECUTED_SOURCE:
            raise ValueError("reference binding integration reader differs from executed bytes")
        helper, fixture = capture(HELPER), capture(FIXTURE)
        if pin(helper) != HELPER_PIN or pin(fixture) != FIXTURE_PIN:
            raise ValueError("reference binding integration authority differs")
        from tests import hia_reference_profile_history as history
        if Path(history.__file__).read_bytes() != helper:
            raise ValueError("reference binding integration imported another inverse helper")
        row = json.loads(fixture)["integration_test"]
        previous = row["previous_native_default_authority"]
        old = capture(previous["path"])
        if (row["path"] != INTEGRATION_TEST
                or pin(old) != {key: previous[key] for key in ("bytes", "sha256")}
                or row["record"]["original"] != json.loads(old)["files"][INTEGRATION_TEST]["current"]):
            raise ValueError("reference binding integration predecessor differs from the original authority")
        return history.restore(data, row["record"])
    finally:
        for name in tuple(captured):
            capture(name)


def reference_source(name, data, *, root=ROOT, take=Path.read_bytes):
    """Select two fixed predecessor domains and retain actual input custody."""
    if name not in PATHS:
        from tests import hia_reference_profile_migration as migration
        return migration.reference_source(name, data, root=root, take=take)
    root = Path(root)
    captures = {}

    def identity(value):
        return (value.st_dev, value.st_ino, value.st_mode, value.st_uid,
                value.st_gid, value.st_nlink, value.st_size,
                value.st_mtime_ns, value.st_ctime_ns)

    def capture(path):
        path = Path(path)
        relative = path.relative_to(root).as_posix()
        if any(part in ("", ".", "..") for part in relative.split("/")):
            raise ValueError("current reference binding path escaped")
        if any(not stat.S_ISDIR(parent.lstat().st_mode) for parent in path.parents):
            raise ValueError("current reference binding has a redirected ancestor")
        before = path.lstat()
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            raise ValueError("current reference binding requires an ordinary single-link input")
        raw = take(path)
        pin(raw)
        after = path.lstat()
        if identity(before) != identity(after):
            raise ValueError("current reference binding input changed during capture")
        row = (raw, identity(after))
        if relative in captures and captures[relative] != row:
            raise ValueError("current reference binding input changed between captures")
        captures[relative] = row
        return raw

    def bound(row):
        if type(row) is not dict or set(row) != {"path", "bytes", "sha256"}:
            raise ValueError("current reference binding authority shape differs")
        raw = capture(root / row["path"])
        if pin(raw) != {key: row[key] for key in ("bytes", "sha256")}:
            raise ValueError("current reference binding complete authority differs")
        return raw

    if capture(root / name) != data:
        raise ValueError("current reference binding is not its physical capture")
    caller_state = None
    try:
        if capture(root / SOURCE) != EXECUTED_SOURCE:
            raise ValueError("current reference binding helper is not its executed source")
        migration_raw = bound({"path": MIGRATION, **MIGRATION_PIN})
        helper_raw = bound({"path": HELPER, **HELPER_PIN})
        from tests import hia_reference_profile_migration as migration
        if Path(migration.__file__).read_bytes() != migration_raw:
            raise ValueError("current reference binding imported another original migration")
        from tests import hia_reference_profile_history as history
        if Path(history.__file__).read_bytes() != helper_raw:
            raise ValueError("current reference binding imported another inverse helper")
        document = json.loads(bound({"path": FIXTURE, **FIXTURE_PIN}))
        if (set(document["files"]) != set(PATHS)
                or document["schema"] != "hepta.hia.reference-profile-current-bindings.v1"
                or document["physical_source_commit"] != "ddb768c8a2bd627b8fc0fd7c25296d1bc13cd1ea"
                or document["original_migration"] != {"path": MIGRATION, **MIGRATION_PIN}
                or document["original_fixed_fixtures_modified"] is not False
                or document["historical_projection_is_physical_source"] is not False
                or document["whole_native_delivery_qualified"] is not False):
            raise ValueError("current reference binding complete two-file domain differs")
        records = json.loads(bound(document["reference_authority"]))
        original_raw = bound({"path": migration.ORIGINAL_FIXTURE, "bytes": 16021,
                              "sha256": migration.ORIGINAL_FIXTURE_SHA256})
        if (sha256(original_raw).hexdigest() != migration.ORIGINAL_FIXTURE_SHA256
                or document["reference_authority"]["path"] != migration.FIXTURE
                or records["schema"] != migration.SCHEMA):
            raise ValueError("current reference binding old reference authority differs")
        original = json.loads(original_raw)
        row = document["files"][name]
        record = records["files"][name]
        if (pin(data) != row["physical"] or row["predecessor"] != record["current"]
                or record["original"] != original["files"][name]["current"]):
            raise ValueError("current reference binding physical or predecessor domain differs")
        selected_helper = bound(row["helper"])
        for authority in row["authorities"]:
            bound(authority)
        if name == PATHS[0]:
            from tests import hia_installed_resource_history as selected
            if (row["selected_history"] != "installed-resource"
                    or row["helper"]["path"] != "tests/hia_installed_resource_history.py"
                    or Path(selected.__file__).read_bytes() != selected_helper):
                raise ValueError("current reference binding installed-resource reader differs")
            predecessor = selected.current_predecessor(name, data, root=root, take=capture)
        else:
            from tools import hia_caller_view_source_history as selected
            if (row["selected_history"] != "caller-view"
                    or row["helper"]["path"] != "tools/hia_caller_view_source_history.py"
                    or Path(selected.__file__).read_bytes() != selected_helper):
                raise ValueError("current reference binding caller-view reader differs")
            values, caller_state = selected.prepare(root, {name: data}, take=capture)
            if caller_state is None or set(values) != {name}:
                raise ValueError("current reference binding omitted its caller-view relation")
            predecessor = values[name]
        if pin(predecessor) != row["predecessor"]:
            raise ValueError("current reference binding complete predecessor differs")
        reference = history.restore(predecessor, record)
        history.restore(reference, original["files"][name])
        return reference
    finally:
        try:
            if caller_state is not None:
                selected.verify_unchanged(caller_state)
        finally:
            for relative in tuple(captures):
                capture(root / relative)
