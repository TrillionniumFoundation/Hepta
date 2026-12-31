"""Explicit administrator scope for Linux owned operations; callers cannot select it."""
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
import os
from pathlib import Path
import platform
import stat
import threading

from .hia_agent_store import canonical_digest, digest, reject
from .hia_linux_owned_profile import MODE, ACCESS, READ_ONLY_TOOLS, declaration
from .hia_owned_leases import _identifier

_SELECTED = ContextVar("hia_linux_owned_execution", default=None)


def _exclusive():
    from .hia_scalar_call_execution_scope import require_reference_selection, selected_scalar_call_execution
    from .hia_macos_scalar_scope import selected_macos_scalar_execution
    require_reference_selection()
    if selected_scalar_call_execution() is not None or selected_macos_scalar_execution() is not None:
        reject("E_HIA_OWNED_PROFILE", "Linux owned mode cannot mix another execution selection")


def _canonical_root(value):
    root = Path(value)
    if not root.is_absolute() or ".." in root.parts or root.resolve() != root:
        reject("E_HIA_OWNED_NAMESPACE", "operator state root must be an absolute canonical path")
    return root



_ORDINARY_JOURNAL_COLUMNS = {
    "artifacts": ("id", "sha256", "uri", "kind", "metadata", "content_key"),
    "profiles": ("id", "sha256", "artifact"),
    "contexts": ("id", "sha256", "artifact", "created_ns", "attempts"),
    "requests": ("key", "digest", "tool", "state", "response", "started_ns"),
    "costs": ("sequence", "context_id", "tool", "request_id", "wall_ns", "status", "details"),
    "cursors": ("id", "artifact_id", "sha256", "offset"),
    "slots": ("name", "context_id", "generation", "epoch", "abi_sha256"),
    "versions": ("slot", "generation", "artifact"),
    "leases": ("id", "slot", "generation", "artifact", "active"),
    "execution_budgets": ("context_id", "used_native_ns", "owner"),
}



@contextmanager
def _existing_journal_reader(database):
    """Read an existing snapshot without creating journal companions."""
    import sqlite3
    connection = None
    before = database.lstat()
    fields = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid",
              "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
    identity = tuple(getattr(before, field) for field in fields)
    def sidecars():
        result = {}
        for suffix in ("-wal", "-shm", "-journal"):
            path = Path(str(database) + suffix)
            try:
                info = path.lstat()
            except FileNotFoundError:
                continue
            if (suffix == "-journal" or not stat.S_ISREG(info.st_mode)
                    or info.st_uid != os.geteuid() or info.st_nlink != 1
                    or info.st_mode & 0o022):
                reject("E_HIA_OWNED_NAMESPACE", "observation cannot repair journal sidecars")
            result[suffix] = tuple(getattr(info, field) for field in fields[:6])
        if set(result) not in (set(), {"-wal", "-shm"}):
            reject("E_HIA_OWNED_NAMESPACE", "observation requires a complete WAL namespace")
        return result
    companions = sidecars()
    try:
        if before.st_size < 100:
            reject("E_HIA_OWNED_NAMESPACE", "observation requires an initialized ordinary journal")
        # A main-only file is admitted only while its complete identity and
        # absent companions remain unchanged. Existing WAL is always read.
        uri = database.as_uri() + ("?mode=ro" if companions else "?mode=ro&immutable=1")
        connection = sqlite3.connect(uri, uri=True, isolation_level=None, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA query_only=ON")
        connection.execute("BEGIN")
        yield connection
    except sqlite3.Error:
        reject("E_HIA_OWNED_NAMESPACE", "observation requires a readable ordinary journal")
    finally:
        if connection is not None:
            connection.close()
        after = database.lstat()
        if (tuple(getattr(after, field) for field in fields) != identity
                or sidecars() != companions):
            reject("E_HIA_OWNED_NAMESPACE", "ordinary journal changed during observation admission")


def _require_ordinary_schema(connection):
    for table, columns in _ORDINARY_JOURNAL_COLUMNS.items():
        row = connection.execute("SELECT type FROM sqlite_master WHERE name=?", (table,)).fetchone()
        if row is None or row[0] != "table":
            reject("E_HIA_OWNED_NAMESPACE", "ordinary journal schema is incomplete")
        actual = tuple(row[1] for row in connection.execute("PRAGMA table_info(" + table + ")"))
        if actual != columns:
            reject("E_HIA_OWNED_NAMESPACE", "ordinary journal columns differ")


def _require_ordinary_journal(database):
    """Observation cannot initialize or repair any ordinary journal table."""
    with _existing_journal_reader(database) as connection:
        _require_ordinary_schema(connection)


def require_existing_namespace(root):
    root = _canonical_root(root)
    try:
        info, database = root.lstat(), (root / "state.sqlite3").lstat()
    except OSError as exc:
        reject("E_HIA_OWNED_NAMESPACE", "observation requires an existing namespace")
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o022
            or not stat.S_ISREG(database.st_mode) or database.st_nlink != 1
            or database.st_uid != os.geteuid() or database.st_mode & 0o022):
        reject("E_HIA_OWNED_NAMESPACE", "existing namespace must retain its owned ordinary journal")
    _require_ordinary_journal(root / "state.sqlite3")
    return root


def _existing_store_view(root, connection):
    """Use the original readers with publication restricted to existing bytes."""
    from hashlib import sha256
    from .hia_agent_store import AgentStore, MAX_ARTIFACT_BYTES, decode_data
    artifacts = root / "artifacts"
    try:
        info = artifacts.lstat()
    except OSError:
        reject("E_HIA_OWNED_NAMESPACE", "observation requires the existing artifact directory")
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o022):
        reject("E_HIA_OWNED_NAMESPACE", "existing artifacts must remain an owned private directory")

    class ExistingDiscoveryStore(AgentStore):
        def put(self, data, kind, metadata=None):
            if type(data) is not bytes or len(data) > MAX_ARTIFACT_BYTES:
                reject("E_HIA_ARTIFACT_LIMIT", "artifact exceeds the 64 MiB store limit")
            metadata = {} if metadata is None else metadata
            content_key = digest({"sha256": sha256(data).hexdigest(), "kind": kind, "metadata": metadata})
            row = self.db.execute("SELECT * FROM artifacts WHERE content_key=?", (content_key,)).fetchone()
            if row is None:
                reject("E_HIA_OWNED_NAMESPACE", "observation cannot publish missing discovery artifacts")
            ref = self._ref(row)
            actual, recorded_metadata = self.get(ref, kind=kind)
            if actual != data or recorded_metadata != metadata:
                reject("E_HIA_ARTIFACT_CORRUPT", "existing discovery content differs")
            return ref

        def profile(self, identifier, value):
            ref = self.json(value, "profile")
            profile = {"id": identifier, "sha256": ref["sha256"]}
            row = self.db.execute("SELECT artifact FROM profiles WHERE id=? AND sha256=?",
                                  (identifier, ref["sha256"])).fetchone()
            if row is None or decode_data(row["artifact"]) != ref:
                reject("E_HIA_OWNED_NAMESPACE", "observation cannot initialize a missing profile")
            return profile, ref

    view = ExistingDiscoveryStore.__new__(ExistingDiscoveryStore)
    view.root, view.artifacts, view.db = root, artifacts, connection
    return view


@contextmanager
def existing_discovery_store(root):
    """Resolve startup discovery bytes without publishing missing records."""
    root = require_existing_namespace(root)
    with _existing_journal_reader(root / "state.sqlite3") as connection:
        yield _existing_store_view(root, connection)


def open_existing_observation_store(root):
    """Open the actual observation store without an initializer or DDL."""
    import sqlite3
    from .hia_execution_budget import admitted_execution_budget, execution_budget_store
    root = require_existing_namespace(root)
    if admitted_execution_budget() is not None:
        reject("E_HIA_OWNED_PROFILE", "observation cannot select a native execution-budget owner")
    database = root / "state.sqlite3"
    before = database.lstat()
    fields = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink")
    identity = tuple(getattr(before, field) for field in fields)
    connection = None
    try:
        connection = sqlite3.connect(database.as_uri() + "?mode=rw", uri=True,
            isolation_level=None, timeout=10, check_same_thread=False)
        if tuple(getattr(database.lstat(), field) for field in fields) != identity:
            reject("E_HIA_OWNED_NAMESPACE", "journal identity changed while opening observation")
        connection.row_factory = sqlite3.Row
        _require_ordinary_schema(connection)
        if connection.execute("PRAGMA journal_mode").fetchone()[0].lower() != "wal":
            reject("E_HIA_OWNED_NAMESPACE", "observation cannot change the existing journal mode")
        connection.execute("PRAGMA synchronous=FULL")
        view = _existing_store_view(root, connection)
        view.database = database
        view.database_identity = (before.st_dev, before.st_ino)
        view.database_sidecars = None
        view.lock = threading.RLock()
        view.execution_budgets = execution_budget_store(view, None)
        return view
    except sqlite3.Error:
        if connection is not None:
            connection.close()
        reject("E_HIA_OWNED_NAMESPACE", "existing observation journal is unavailable")
    except BaseException:
        if connection is not None:
            connection.close()
        raise


@dataclass(frozen=True)
class LinuxOwnedSelection:
    mode: str
    owner: str
    namespace: str
    binding_sha256: str
    access: str
    state_root: Path
    pid: int
    thread: int

    def check_selection(self):
        if (_SELECTED.get() is not self or self.pid != os.getpid()
                or self.thread != threading.get_ident()):
            reject("E_HIA_OWNED_PROFILE", "owned selection belongs to another scope, process or thread")
        _exclusive()
        if platform.system() != "Linux" or platform.machine() != "x86_64":
            reject("E_HIA_OWNED_PROFILE", "owned native mode requires Linux x86_64")
        if _canonical_root(self.state_root) != self.state_root:
            reject("E_HIA_OWNED_NAMESPACE", "operator namespace path changed")

    def session_binding(self):
        self.check_selection()
        return {"schema": "hepta.hia.linux-owned-operator-binding.v1",
                "execution_mode": self.mode, "owner": self.owner,
                "namespace": self.namespace, "binding_sha256": self.binding_sha256,
                "state_root": str(self.state_root)}

    def authorize(self, tool):
        self.check_selection()
        if self.access == "observe_only" and tool not in READ_ONLY_TOOLS:
            reject("E_HIA_OWNED_READ_ONLY", "operator scope permits observation only")

    def backend_identity(self, worker_sha256, direct_implementation_sha256):
        # Access is a restriction, not another session identity. A read-only
        # operator can inspect the same owner but can never acquire/invoke.
        return digest({"selection": self.session_binding(), "declaration": declaration(),
                       "worker_sha256": worker_sha256,
                       "direct_implementation_sha256": direct_implementation_sha256})


def selected_linux_owned_execution():
    selected = _SELECTED.get()
    if selected is not None:
        selected.check_selection()
    return selected


@contextmanager
def linux_owned_execution_scope(mode, *, owner, namespace, binding_sha256, access, state_root):
    if mode != MODE or _SELECTED.get() is not None:
        reject("E_HIA_OWNED_PROFILE", "one explicit Linux owned execution mode is required")
    _exclusive()
    _identifier(owner, "operator owner")
    _identifier(namespace, "operator namespace")
    if not canonical_digest(binding_sha256) or type(access) is not str or access not in ACCESS:
        reject("E_HIA_OWNED_PROFILE", "complete fixed operator binding and access scope are required")
    root = _canonical_root(state_root)
    if access == "observe_only":
        require_existing_namespace(root)
    selection = LinuxOwnedSelection(mode, owner, namespace, binding_sha256, access, root,
                                    os.getpid(), threading.get_ident())
    token = _SELECTED.set(selection)
    try:
        selection.check_selection()
        yield selection
    finally:
        _SELECTED.reset(token)
