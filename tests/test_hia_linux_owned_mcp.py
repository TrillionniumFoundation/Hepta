"""Linux owned wire boundaries over real SQLite and the original owner API.

Wire lifecycle tests simulate only the native function body. They do not claim
a native result; the separate ordinary Runtime MCP qualification does that.
"""
from __future__ import annotations
from contextlib import contextmanager
from pathlib import Path
import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from hepta.hia_agent_contract import catalog, installation_manifest, validate
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected, wire
from hepta.hia_linux_owned_profile import MODE, TOOL, OBSERVE_TOOL, DEFAULT_TOOLS, declaration
from hepta.hia_linux_owned_scope import linux_owned_execution_scope, require_existing_namespace
from hepta.hia_owned_leases import OwnedSlotLeases, OWNERS, LEASES, CALLS

BINDING = "a" * 64


class WireFixture(HIAAgentService):
    def __init__(self, path):
        super().__init__(path)
        self.fixture_artifact = self.store.json({"simulation": "wire-owner-boundary"}, "fixture")
        self.behavior = "return"

    def _native(self, artifact):
        if artifact != self.fixture_artifact:
            raise AssertionError("fixture artifact differs")
        return b"not executable", {"output_kind": "shared", "signatures": {
            "fixture": {"params": ["u64"] * 6, "returns": ["u64"]}}}, None

    def _invoke_lease_body(self, lease, function, arguments):
        lease = self._lease(lease)
        with (self.store.root / "simulated-native-calls.jsonl").open("ab") as stream:
            stream.write(wire({"lease": lease["id"], "function": function, "arguments": arguments}) + b"\n")
        if self.behavior == "unconfirmed":
            return {"termination_confirmed": False}
        return {"status": "returned", "values": [1602885],
                "generation": lease["generation"], "artifact": lease["artifact"],
                "termination_confirmed": True}


class LinuxOwnedWireTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.state = self.root / "state"
        self.sequence = 0

    @contextmanager
    def opened(self, access="mutate", **changes):
        values = {"owner": "operator:owner", "namespace": "operator:namespace",
                  "binding_sha256": BINDING, "access": access, "state_root": self.state}
        values.update(changes)
        with linux_owned_execution_scope(MODE, **values):
            service = WireFixture(self.state)
            try:
                yield service
            finally:
                service.close()

    def request(self, service, tool, **fields):
        self.sequence += 1
        args = {"catalog_sha256": service.catalog_sha256,
                "request_key": "wire:" + str(self.sequence),
                "execution_profile": service.profiles["linux_owned"], **fields}
        response = service.call(tool, args)
        validate(service.tools[tool]["outputSchema"], response)
        return response, args

    def result(self, service, tool=TOOL, **fields):
        response, _args = self.request(service, tool, **fields)
        self.assertEqual(response["status"], "completed", response)
        return response["result"]

    def rejected(self, service, code, tool=TOOL, **fields):
        response, _args = self.request(service, tool, **fields)
        self.assertEqual(response["status"], "rejected", response)
        self.assertEqual(response["error"]["code"], code, response)
        return response

    def acquire(self, service, key="acquire:original"):
        with service.store.transaction():
            service.store.db.execute(
                "INSERT OR IGNORE INTO slots VALUES ('fixture-slot','fixture-context','1','1','fixture-abi')")
            service.store.db.execute("INSERT OR IGNORE INTO versions VALUES ('fixture-slot','1',?)",
                                     (wire(service.fixture_artifact).decode(),))
        return self.result(service, action="acquire", request_key=key, target_slot="fixture-slot",
                           expected_generation="1", expected_artifact=service.fixture_artifact)

    def invoke(self, service, key="invoke:original"):
        return self.result(service, action="invoke", request_key=key,
                           acquire_request_key="acquire:original", function="fixture",
                           arguments=["1", "2", "3", "4", "5", "6"])

    def owned_rows(self, service):
        names = {row[0] for row in service.store.db.execute("SELECT name FROM sqlite_master")}
        return {table: [tuple(row) for row in service.store.db.execute(
            "SELECT * FROM " + table + " ORDER BY 1,2")] for table in (OWNERS, LEASES, CALLS) if table in names}

    def calls(self):
        path = self.state / "simulated-native-calls.jsonl"
        return len(path.read_bytes().splitlines()) if path.exists() else 0


    def sdk(self, service, *, existing=False):
        selection = service.linux_owned
        factory = OwnedSlotLeases.open_existing if existing else (
            lambda service, owner, binding: service.owned_slot_leases(owner, binding))
        return factory(service, selection.owner, selection.session_binding())

    def sdk_unchanged(self, service, operation, code=None):
        before = tuple(service.store.db.iterdump())
        calls = self.calls()
        statements = []
        service.store.db.set_trace_callback(statements.append)
        try:
            if code is None:
                result = operation()
            else:
                with self.assertRaises(AgentRejected) as caught:
                    operation()
                self.assertEqual(caught.exception.code, code)
                result = None
        finally:
            service.store.db.set_trace_callback(None)
        self.assertEqual(tuple(service.store.db.iterdump()), before)
        self.assertEqual(self.calls(), calls)
        prefixes = ("CREATE", "INSERT", "UPDATE", "DELETE", "REPLACE", "ALTER", "DROP")
        if code is not None:
            prefixes += ("BEGIN", "COMMIT", "ROLLBACK")
        writes = [statement for statement in statements if statement.lstrip().upper().startswith(prefixes)]
        self.assertEqual(writes, [])
        return result

    def sdk_operations(self, service, owner):
        return {
            "observe_owner": owner.observe_owner,
            "observe_invocation": lambda: owner.observe_invocation("acquire:original", "invoke:original"),
            "lookup": lambda: owner.lookup("acquire:original"),
            "acquire": lambda: owner.acquire("acquire:sdk-new", "fixture-slot",
                expected_generation="1", expected_artifact=service.fixture_artifact),
            "invoke": lambda: owner.invoke("acquire:original", "invoke:sdk-new",
                "fixture", [1, 2, 3, 4, 5, 6]),
            "release": lambda: owner.release("acquire:original"),
            "close": owner.close,
        }

    def sdk_read_only_mutation(self, action, *, replay=False):
        with self.opened() as service:
            self.acquire(service)
            if replay:
                self.invoke(service)
        with self.opened("observe_only") as service:
            owner = self.sdk(service, existing=True)
            operation = self.sdk_operations(service, owner)[action]
            if replay:
                operation = lambda: owner.invoke("acquire:original", "invoke:original",
                    "fixture", [1, 2, 3, 4, 5, 6])
            self.sdk_unchanged(service, operation, "E_HIA_OWNED_READ_ONLY")

    def test_sdk_first_read_only_factory_creates_no_schema_or_owner(self):
        with self.opened() as service:
            self.assertEqual(self.owned_rows(service), {})
        with self.opened("observe_only") as service:
            self.sdk_unchanged(service, lambda: self.sdk(service), "E_HIA_OWNED_LEASE_BINDING")
            self.assertEqual(self.owned_rows(service), {})

    def test_sdk_read_only_direct_constructor_cannot_create(self):
        with self.opened():
            pass
        with self.opened("observe_only") as service:
            selection = service.linux_owned
            self.sdk_unchanged(service, lambda: OwnedSlotLeases(
                service, selection.owner, selection.session_binding()), "E_HIA_OWNED_READ_ONLY")
            self.assertEqual(self.owned_rows(service), {})

    def test_sdk_read_only_open_existing_and_factory_observe_without_sql_writes(self):
        with self.opened() as service:
            self.acquire(service)
            self.invoke(service)
        with self.opened("observe_only") as service:
            for existing in (True, False):
                with self.subTest(open_existing=existing):
                    owner = self.sdk_unchanged(service, lambda: self.sdk(service, existing=existing))
                    state = self.sdk_unchanged(service, owner.observe_owner)
                    self.assertEqual(state["owner"], service.linux_owned.owner)
                    self.assertEqual(state["active_acquisitions"], 1)
                    self.sdk_unchanged(service, lambda: owner.lookup("acquire:original"))
                    observed = self.sdk_unchanged(service, lambda: owner.observe_invocation(
                        "acquire:original", "invoke:original"))
                    self.assertEqual(observed["state"], "complete")

    def test_sdk_read_only_acquire_refused_before_sql(self):
        self.sdk_read_only_mutation("acquire")

    def test_sdk_read_only_new_invoke_refused_before_sql_or_dispatch(self):
        self.sdk_read_only_mutation("invoke")

    def test_sdk_read_only_completed_invoke_api_refused_without_redispatch(self):
        self.sdk_read_only_mutation("invoke", replay=True)

    def test_sdk_read_only_release_refused_before_sql(self):
        self.sdk_read_only_mutation("release")

    def test_sdk_read_only_close_refused_before_sql(self):
        self.sdk_read_only_mutation("close")

    def test_sdk_all_constructors_bind_operator_owner_and_session(self):
        with self.opened() as service:
            self.acquire(service)
            selection = service.linux_owned
            factories = {
                "service": lambda owner, binding: service.owned_slot_leases(owner, binding),
                "direct": lambda owner, binding: OwnedSlotLeases(service, owner, binding),
                "open_existing": lambda owner, binding: OwnedSlotLeases.open_existing(
                    service, owner, binding),
            }
            changed = dict(selection.session_binding(), binding_sha256="b" * 64)
            for name, factory in factories.items():
                for owner, binding in (("intruder:owner", selection.session_binding()),
                                       (selection.owner, changed)):
                    with self.subTest(factory=name, owner=owner, binding=binding):
                        self.sdk_unchanged(service, lambda: factory(owner, binding),
                                           "E_HIA_OWNED_LEASE_BINDING")

    def sdk_held(self):
        with linux_owned_execution_scope(MODE, owner="operator:owner",
                namespace="operator:namespace", binding_sha256=BINDING,
                access="mutate", state_root=self.state):
            service = WireFixture(self.state)
            self.addCleanup(service.close)
            self.acquire(service)
            self.invoke(service)
            owner = self.sdk(service)
        return service, owner

    def test_sdk_expired_scope_rejects_existing_object_all_public_calls(self):
        service, owner = self.sdk_held()
        for name, operation in self.sdk_operations(service, owner).items():
            with self.subTest(operation=name):
                self.sdk_unchanged(service, operation, "E_HIA_OWNED_PROFILE")

    def test_sdk_identical_new_scope_cannot_reuse_previous_object(self):
        old_service, old_owner = self.sdk_held()
        with self.opened("observe_only") as service:
            current = self.sdk(service, existing=True)
            self.sdk_unchanged(service, current.observe_owner)
            self.assertIsNot(service.linux_owned, old_service.linux_owned)
            for name, operation in self.sdk_operations(old_service, old_owner).items():
                with self.subTest(operation=name):
                    self.sdk_unchanged(old_service, operation, "E_HIA_OWNED_PROFILE")

    def test_sdk_unselected_service_cannot_enter_selected_scope(self):
        service = WireFixture(self.state)
        self.addCleanup(service.close)
        owner = service.owned_slot_leases("default:owner", {"purpose": "default-sdk"})
        with linux_owned_execution_scope(MODE, owner="operator:owner",
                namespace="operator:namespace", binding_sha256=BINDING,
                access="mutate", state_root=self.state) as selection:
            for missing_selection_attribute in (False, True):
                with self.subTest(missing_selection_attribute=missing_selection_attribute):
                    if missing_selection_attribute:
                        del service.linux_owned
                    try:
                        self.sdk_unchanged(service, owner.observe_owner, "E_HIA_OWNED_PROFILE")
                        self.sdk_unchanged(service, lambda: service.owned_slot_leases(
                            selection.owner, selection.session_binding()), "E_HIA_OWNED_PROFILE")
                    finally:
                        service.linux_owned = None

    def test_sdk_copied_context_on_another_thread_rejects_before_sql(self):
        from contextvars import copy_context
        import threading
        with self.opened() as service:
            self.acquire(service)
            owner = self.sdk(service)
            context = copy_context()
            outcomes = []
            def observe():
                for operation in (owner.observe_owner, lambda: owner.invoke(
                        "acquire:original", "invoke:thread", "fixture", [1, 2, 3, 4, 5, 6])):
                    try:
                        operation()
                    except BaseException as exc:
                        outcomes.append((type(exc), getattr(exc, "code", None)))
                    else:
                        outcomes.append(("returned", None))
            thread = threading.Thread(target=lambda: context.run(observe))
            thread.start()
            thread.join(10)
            self.assertFalse(thread.is_alive())
            self.assertEqual(outcomes, [(AgentRejected, "E_HIA_OWNED_PROFILE")] * 2)
            self.assertEqual(self.calls(), 0)

    def sdk_unmanaged_fixture(self, service):
        self.acquire(service)
        # Seed an ordinary unowned lease as an already-existing journal row.
        # No production public entrypoint is replaced by this fixture.
        lease = {"id": "unmanaged-fixture", "slot": "fixture-slot",
                 "generation": "1", "artifact": service.fixture_artifact}
        with service.store.transaction():
            service.store.db.execute("INSERT INTO leases VALUES (?,?,?,?,1)",
                (lease["id"], lease["slot"], lease["generation"], wire(lease["artifact"]).decode()))
        self.assertIsNone(service.store.db.execute(
            "SELECT 1 FROM " + LEASES + " WHERE lease_id=?", (lease["id"],)).fetchone())
        return lease

    def legacy_operations(self, service, lease):
        return {
            "acquire_slot": lambda: service.acquire_slot("fixture-slot"),
            "invoke_lease": lambda: service.invoke_lease(lease, "fixture", [1, 2, 3, 4, 5, 6]),
            "release_slot": lambda: service.release_slot(lease),
        }

    def test_sdk_selected_legacy_three_entrypoints_require_owned_api(self):
        with self.opened() as service:
            lease = self.sdk_unmanaged_fixture(service)
            for name, operation in self.legacy_operations(service, lease).items():
                with self.subTest(operation=name, access="mutate"):
                    self.sdk_unchanged(service, operation, "E_HIA_OWNED_LEASE_REQUIRED")
        with self.opened("observe_only") as service:
            for name, operation in self.legacy_operations(service, lease).items():
                with self.subTest(operation=name, access="observe_only"):
                    self.sdk_unchanged(service, operation, "E_HIA_OWNED_LEASE_REQUIRED")

    def test_sdk_expired_service_legacy_three_entrypoints_refuse(self):
        with linux_owned_execution_scope(MODE, owner="operator:owner",
                namespace="operator:namespace", binding_sha256=BINDING,
                access="mutate", state_root=self.state):
            service = WireFixture(self.state)
            self.addCleanup(service.close)
            lease = self.sdk_unmanaged_fixture(service)
        for name, operation in self.legacy_operations(service, lease).items():
            with self.subTest(operation=name):
                self.sdk_unchanged(service, operation, "E_HIA_OWNED_PROFILE")


    def test_sdk_observe_only_empty_database_is_rejected_without_initialization(self):
        self.state.mkdir(mode=0o700)
        database = self.state / "state.sqlite3"
        database.touch(mode=0o600)
        before = database.read_bytes()
        members = sorted(path.name for path in self.state.iterdir())
        with self.assertRaises(AgentRejected) as caught:
            with self.opened("observe_only"):
                pass
        self.assertEqual(caught.exception.code, "E_HIA_OWNED_NAMESPACE")
        self.assertEqual(database.read_bytes(), before)
        self.assertEqual(sorted(path.name for path in self.state.iterdir()), members)

    def test_sdk_observe_only_missing_ordinary_schema_is_not_repaired(self):
        import sqlite3
        with self.opened():
            pass
        database = self.state / "state.sqlite3"
        connection = sqlite3.connect(database)
        try:
            connection.execute("DROP TABLE cursors")
            connection.commit()
        finally:
            connection.close()
        before = database.read_bytes()
        members = sorted(path.name for path in self.state.iterdir())
        with self.assertRaises(AgentRejected) as caught:
            with self.opened("observe_only"):
                pass
        self.assertEqual(caught.exception.code, "E_HIA_OWNED_NAMESPACE")
        self.assertEqual(database.read_bytes(), before)
        self.assertEqual(sorted(path.name for path in self.state.iterdir()), members)


    def test_sdk_observe_only_does_not_populate_empty_profiles(self):
        import sqlite3
        from hashlib import sha256
        with self.opened():
            pass
        database = self.state / "state.sqlite3"
        connection = sqlite3.connect(database)
        try:
            connection.execute("DELETE FROM profiles")
            connection.commit()
        finally:
            connection.close()
        def snapshot():
            reader = sqlite3.connect(database.as_uri() + "?mode=ro&immutable=1", uri=True)
            try:
                profiles = reader.execute("SELECT COUNT(*) FROM profiles").fetchone()[0]
            finally:
                reader.close()
            return {"database_sha256": sha256(database.read_bytes()).hexdigest(),
                    "members": sorted(path.name for path in self.state.iterdir()),
                    "profiles": profiles}
        before = snapshot()
        self.assertEqual(before["profiles"], 0)
        self.assertNotIn("state.sqlite3-wal", before["members"])
        self.assertNotIn("state.sqlite3-shm", before["members"])
        code = None
        try:
            with self.opened("observe_only"):
                pass
        except AgentRejected as exc:
            code = exc.code
        self.assertEqual({"code": code, "namespace": snapshot()},
                         {"code": "E_HIA_OWNED_NAMESPACE", "namespace": before})


    def test_sdk_observe_only_reads_committed_wal_schema(self):
        import sqlite3
        with self.opened():
            pass
        database = self.state / "state.sqlite3"
        writer = sqlite3.connect(database)
        try:
            writer.execute("PRAGMA wal_autocheckpoint=0")
            writer.execute("DROP TABLE cursors")
            writer.commit()
            self.assertTrue(Path(str(database) + "-wal").is_file())
            old = sqlite3.connect(database.as_uri() + "?mode=ro&immutable=1", uri=True)
            try:
                self.assertIsNotNone(old.execute(
                    "SELECT name FROM sqlite_master WHERE name='cursors'").fetchone())
            finally:
                old.close()
            before = database.read_bytes()
            with self.assertRaises(AgentRejected) as caught:
                with self.opened("observe_only"):
                    self.fail("committed WAL schema was ignored")
            self.assertEqual(caught.exception.code, "E_HIA_OWNED_NAMESPACE")
            self.assertEqual(database.read_bytes(), before)
            self.assertIsNone(writer.execute(
                "SELECT name FROM sqlite_master WHERE name='cursors'").fetchone())
        finally:
            writer.close()

    def test_sdk_observe_only_does_not_republish_missing_manifest(self):
        import sqlite3
        with self.opened() as service:
            manifest_id = service.manifest["id"]
        database = self.state / "state.sqlite3"
        writer = sqlite3.connect(database)
        try:
            writer.execute("DELETE FROM artifacts WHERE id=?", (manifest_id,))
            writer.commit()
        finally:
            writer.close()
        before = database.read_bytes()
        members = sorted(path.name for path in self.state.iterdir())
        self.assertNotIn("state.sqlite3-wal", members)
        self.assertNotIn("state.sqlite3-shm", members)
        with self.assertRaises(AgentRejected) as caught:
            with self.opened("observe_only"):
                self.fail("missing discovery manifest was published")
        self.assertEqual(caught.exception.code, "E_HIA_OWNED_NAMESPACE")
        self.assertEqual(database.read_bytes(), before)
        self.assertEqual(sorted(path.name for path in self.state.iterdir()), members)

    def test_sdk_observe_only_refuses_incomplete_or_hot_journal_namespace(self):
        with self.opened():
            pass
        database = self.state / "state.sqlite3"
        before = database.read_bytes()
        original = sorted(path.name for path in self.state.iterdir())
        self.assertNotIn("state.sqlite3-wal", original)
        self.assertNotIn("state.sqlite3-shm", original)
        for suffix in ("-wal", "-shm", "-journal"):
            with self.subTest(suffix=suffix):
                sidecar = Path(str(database) + suffix)
                sidecar.write_bytes(b"")
                sidecar.chmod(0o600)
                members = sorted(path.name for path in self.state.iterdir())
                try:
                    with self.assertRaises(AgentRejected) as caught:
                        with self.opened("observe_only"):
                            self.fail("incomplete journal namespace was repaired")
                    self.assertEqual(caught.exception.code, "E_HIA_OWNED_NAMESPACE")
                    self.assertEqual(database.read_bytes(), before)
                    self.assertEqual(sidecar.read_bytes(), b"")
                    self.assertEqual(sorted(path.name for path in self.state.iterdir()), members)
                finally:
                    sidecar.unlink()


    def sdk_startup_race(self, statement):
        import sqlite3
        from hepta import hia_linux_owned_scope as scope
        with self.opened():
            pass
        database = self.state / "state.sqlite3"
        original = scope.existing_discovery_store
        changed = []
        @contextmanager
        def second_writer(root):
            with original(root) as view:
                yield view
            writer = sqlite3.connect(database)
            try:
                writer.execute(statement)
                writer.commit()
            finally:
                writer.close()
            changed.append((database.read_bytes(),
                            sorted(path.name for path in self.state.iterdir())))
        code = None
        with patch.object(scope, "existing_discovery_store", second_writer):
            try:
                with self.opened("observe_only"):
                    pass
            except AgentRejected as exc:
                code = exc.code
        self.assertEqual(len(changed), 1)
        self.assertEqual(code, "E_HIA_OWNED_NAMESPACE")
        self.assertEqual((database.read_bytes(),
                          sorted(path.name for path in self.state.iterdir())), changed[0])
        self.assertEqual(self.calls(), 0)

    def test_sdk_observe_only_never_repairs_profile_deleted_after_preflight(self):
        self.sdk_startup_race("DELETE FROM profiles")

    def test_sdk_observe_only_never_repairs_table_deleted_after_preflight(self):
        self.sdk_startup_race("DROP TABLE cursors")

    def test_default_twelve_and_selected_registry_catalog_are_exact(self):
        default, _sha = catalog()
        selected, _selected_sha = catalog(execution_mode=MODE)
        self.assertEqual(tuple(row["name"] for row in default["tools"]), DEFAULT_TOOLS)
        self.assertEqual(selected["tools"][:12], default["tools"])
        self.assertEqual(selected["execution_declaration"], declaration())
        self.assertEqual([row["name"] for row in selected["tools"]][12:], [TOOL, OBSERVE_TOOL])
        from hepta.hia_language_registry import ordinary_execution_modes
        self.assertEqual([row for row in ordinary_execution_modes() if row["execution_mode"] == MODE],
                         [selected["execution_declaration"]])
        service = HIAAgentService(self.root / "default")
        try:
            self.assertEqual(tuple(service.tools), DEFAULT_TOOLS)
            response = service.call(TOOL, {})
            self.assertEqual(response["error"]["code"], "E_HIA_TOOL")
        finally:
            service.close()

    def test_first_observation_creates_no_owned_tables_or_owner(self):
        with self.opened() as service:
            before = self.owned_rows(service)
            self.assertEqual(before, {})
            self.rejected(service, "E_HIA_OWNED_LEASE_BINDING", OBSERVE_TOOL, kind="owner")
            self.assertEqual(self.owned_rows(service), before)
            self.assertEqual(self.calls(), 0)

    def test_sdk_open_existing_missing_owner_is_read_only(self):
        with self.opened() as service:
            original = tuple(service.store.db.iterdump())
            with self.assertRaisesRegex(AgentRejected, "not initialized"):
                OwnedSlotLeases.open_existing(service, service.linux_owned.owner,
                                              service.linux_owned.session_binding())
            self.assertEqual(tuple(service.store.db.iterdump()), original)

    def test_missing_namespace_rejected_without_creation(self):
        with self.assertRaises(AgentRejected):
            with self.opened("observe_only"):
                self.fail("missing namespace opened")
        self.assertFalse(self.state.exists())
        with self.assertRaises(AgentRejected):
            require_existing_namespace(self.state)
        self.assertFalse(self.state.exists())

    def test_existing_namespace_missing_owner_does_not_create(self):
        with self.opened() as service:
            before = self.owned_rows(service)
        with self.opened("observe_only") as service:
            self.rejected(service, "E_HIA_OWNED_LEASE_BINDING", OBSERVE_TOOL, kind="owner")
            self.assertEqual(self.owned_rows(service), before)

    def test_restart_observe_replay_new_key_release_and_closed(self):
        with self.opened() as service:
            acquired = self.acquire(service)
            first = self.invoke(service)
            self.assertEqual(first["native_values"], ["1602885"])
            self.assertEqual(self.calls(), 1)
        with self.opened("observe_only") as service:
            before = self.owned_rows(service)
            observed = self.result(service, OBSERVE_TOOL, kind="invocation",
                acquire_request_key="acquire:original", invocation_request_key="invoke:original")
            self.assertEqual(observed["lease"]["lease_id"], acquired["lease"]["lease_id"])
            self.assertEqual(observed["invocation_state"], "complete")
            self.assertEqual(observed["native_values"], ["1602885"])
            self.assertEqual(self.owned_rows(service), before)
            self.assertEqual(self.calls(), 1)
        with self.opened() as service:
            replay = self.invoke(service)
            self.assertEqual(replay, first)
            self.assertEqual(self.calls(), 1)
            new = self.invoke(service, "invoke:after-restart")
            self.assertEqual(new["native_values"], ["1602885"])
            self.assertEqual(new["lease"]["lease_id"], acquired["lease"]["lease_id"])
            self.assertEqual(self.calls(), 2)
            self.result(service, action="release", acquire_request_key="acquire:original")
            self.result(service, action="close")
            # A completed old request remains replayable after close.
            self.assertEqual(self.invoke(service), first)
            self.rejected(service, "E_HIA_OWNED_LEASE_CLOSED", action="invoke",
                acquire_request_key="acquire:original", function="fixture",
                arguments=["1", "2", "3", "4", "5", "6"])
            self.assertEqual(self.calls(), 2)
        with self.opened() as service:
            self.rejected(service, "E_HIA_OWNED_LEASE_CLOSED", action="acquire",
                target_slot="fixture-slot", expected_generation="1", expected_artifact=service.fixture_artifact)
            self.assertEqual(self.calls(), 2)

    def test_read_only_scope_rejects_all_mutations_and_context(self):
        with self.opened() as service:
            self.acquire(service)
        with self.opened("observe_only") as service:
            before = self.owned_rows(service)
            for action in ("acquire", "invoke", "release", "close"):
                self.rejected(service, "E_HIA_OWNED_READ_ONLY", action=action)
            response = service.call("hia_context", {})
            self.assertEqual(response["error"]["code"], "E_HIA_OWNED_READ_ONLY")
            self.assertEqual(self.owned_rows(service), before)
            self.assertEqual(self.calls(), 0)

    def test_caller_cannot_supply_owner_namespace_binding_or_access(self):
        with self.opened() as service:
            for field, value in (("owner", "forged"), ("namespace", "forged"),
                                 ("binding_sha256", "b" * 64), ("access", "mutate"),
                                 ("context", {}), ("lease", {})):
                response, _args = self.request(service, OBSERVE_TOOL, kind="owner", **{field: value})
                self.assertEqual(response["status"], "rejected", response)
                self.assertEqual(self.owned_rows(service), {})
            self.assertEqual(self.calls(), 0)

    def test_changed_fixed_binding_refuses_recovery(self):
        with self.opened() as service:
            self.acquire(service)
        database = self.state / "state.sqlite3"
        before = database.read_bytes()
        members = sorted(path.name for path in self.state.iterdir())
        with self.assertRaises(AgentRejected) as caught:
            with self.opened("observe_only", binding_sha256="b" * 64):
                self.fail("read-only recovery published a different operator profile")
        self.assertEqual(caught.exception.code, "E_HIA_OWNED_NAMESPACE")
        self.assertEqual(database.read_bytes(), before)
        self.assertEqual(sorted(path.name for path in self.state.iterdir()), members)
        self.assertEqual(self.calls(), 0)
        # The unchanged mutable startup still reaches the original wire
        # binding rejection; creating discovery cannot adopt an old owner.
        with self.opened("mutate", binding_sha256="b" * 64) as service:
            self.rejected(service, "E_HIA_OWNED_LEASE_BINDING", OBSERVE_TOOL, kind="owner")
            self.assertEqual(self.calls(), 0)

    def test_unknown_old_key_blocks_new_key_release_and_close(self):
        with self.opened() as service:
            self.acquire(service)
            service.behavior = "unconfirmed"
            self.rejected(service, "E_HIA_OWNED_INVOCATION_UNKNOWN", action="invoke",
                request_key="invoke:unknown", acquire_request_key="acquire:original",
                function="fixture", arguments=["1", "2", "3", "4", "5", "6"])
            self.assertEqual(self.calls(), 1)
        with self.opened("observe_only") as service:
            before = self.owned_rows(service)
            observed = self.result(service, OBSERVE_TOOL, kind="invocation",
                acquire_request_key="acquire:original", invocation_request_key="invoke:unknown")
            self.assertEqual(observed["invocation_state"], "pending")
            self.assertIsNone(observed["native_values"])
            self.assertEqual(self.owned_rows(service), before)
        with self.opened() as service:
            for action, fields in (
                    ("invoke", {"function": "fixture", "arguments": ["1", "2", "3", "4", "5", "6"]}),
                    ("release", {})):
                self.rejected(service, "E_HIA_OWNED_INVOCATION_UNKNOWN", action=action,
                    acquire_request_key="acquire:original", **fields)
            closed = self.result(service, action="close")
            self.assertFalse(closed["closed"])
            self.assertEqual(closed["owner_state"], "closing")
            self.assertEqual(self.calls(), 1)

    def test_reused_key_changed_arguments_never_invokes(self):
        with self.opened() as service:
            self.acquire(service);self.invoke(service)
            response, _args = self.request(service, TOOL, action="invoke",
                request_key="invoke:original", acquire_request_key="acquire:original",
                function="fixture", arguments=["9", "2", "3", "4", "5", "6"])
            self.assertEqual(response["status"], "rejected")
            self.assertEqual(self.calls(), 1)

    def test_read_only_mode_cannot_change_inside_service(self):
        with self.opened() as service:
            self.acquire(service)
            with self.assertRaises(AgentRejected):
                with linux_owned_execution_scope(MODE, owner="operator:owner",
                        namespace="operator:namespace", binding_sha256=BINDING,
                        access="observe_only", state_root=self.state):
                    pass

    def test_symlink_namespace_or_database_refuses(self):
        with self.opened() as service:
            self.acquire(service)
        link = self.root / "linked"
        link.symlink_to(self.state, target_is_directory=True)
        with self.assertRaises(AgentRejected):
            require_existing_namespace(link)
        database = self.state / "state.sqlite3"
        moved = self.state / "original.sqlite3"
        database.rename(moved);database.symlink_to(moved)
        with self.assertRaises(AgentRejected):
            require_existing_namespace(self.state)

    def test_scope_identity_cannot_outlive_its_operator_context(self):
        with self.opened() as service:
            selected = service.linux_owned
        with self.assertRaises(AgentRejected):
            selected.authorize(OBSERVE_TOOL)

    def test_missing_selection_cannot_claim_selected_installation(self):
        with self.assertRaises(ValueError):
            installation_manifest(execution_mode=MODE)


# Reuse the complete original real-native SDK regression under the explicit
# selection. This is distinct from the simulated wire bodies above.

    def test_sdk_rejects_unselected_abis_before_pending_or_dispatch(self):
        from copy import deepcopy
        cases = [
            ("signed_parameter", {"params": ["i8"], "returns": ["u64"]}, [1], "shared"),
            ("signed_result", {"params": ["u64"], "returns": ["i64"]}, [1], "shared"),
            ("float_parameter", {"params": ["f64"], "returns": ["u64"]}, [1], "shared"),
            ("float_result", {"params": ["u64"], "returns": ["f32"]}, [1], "shared"),
            ("buffer_parameter", {"params": [{"buffer": "u8"}], "returns": ["u64"]}, [1], "shared"),
            ("buffer_result", {"params": ["u64"], "returns": [{"buffer": "u8"}]}, [1], "shared"),
            ("boolean_parameter", {"params": ["bool"], "returns": ["u64"]}, [1], "shared"),
            ("seven_parameters", {"params": ["u64"] * 7, "returns": ["u64"]}, [1] * 7, "shared"),
            ("no_result", {"params": ["u64"], "returns": []}, [1], "shared"),
            ("two_results", {"params": ["u64"], "returns": ["u64", "u64"]}, [1], "shared"),
            ("not_shared", {"params": ["u64"], "returns": ["u64"]}, [1], "executable"),
            ("missing_function", None, [1], "shared"),
        ]
        with self.opened() as service:
            self.acquire(service)
            owner = self.sdk(service)
            for label, signature, arguments, output_kind in cases:
                with self.subTest(abi=label):
                    metadata = {"output_kind": output_kind,
                                "signatures": {} if signature is None else {"fixture": signature}}
                    before, calls, statements = self.owned_rows(service), self.calls(), []
                    service.store.db.set_trace_callback(statements.append)
                    result, code = None, None
                    try:
                        with patch.object(service, "_native",
                                return_value=(b"not executable", deepcopy(metadata), None)):
                            try:
                                result = owner.invoke("acquire:original", "abi:" + label,
                                                      "fixture", arguments)
                            except AgentRejected as error:
                                code = error.code
                    finally:
                        service.store.db.set_trace_callback(None)
                    after = self.owned_rows(service)
                    inserts = [statement for statement in statements
                               if statement.lstrip().upper().startswith("INSERT INTO " + CALLS.upper())]
                    evidence = {"abi": label, "error_code": code, "result": result,
                                "dispatches": self.calls() - calls,
                                "intent_inserts": len(inserts), "owned_rows_equal": after == before}
                    self.assertEqual(code, "E_HIA_OWNED_ABI", evidence)
                    self.assertEqual(self.calls(), calls, evidence)
                    self.assertEqual(after, before, evidence)
                    self.assertEqual(inserts, [], evidence)

    def test_sdk_completed_replay_does_not_read_retired_image(self):
        with self.opened() as service:
            self.acquire(service)
            owner = self.sdk(service)
            first = owner.invoke("acquire:original", "invoke:sdk-replay", "fixture", [1, 2, 3, 4, 5, 6])
            owner.release("acquire:original")
            self.assertTrue(owner.close()["closed"])
            before, calls = self.owned_rows(service), self.calls()
            with patch.object(service, "_native", side_effect=AssertionError("retired image was read")):
                self.assertEqual(owner.invoke("acquire:original", "invoke:sdk-replay",
                    "fixture", [1, 2, 3, 4, 5, 6]), first)
                with self.assertRaises(AgentRejected) as caught:
                    owner.invoke("acquire:original", "invoke:sdk-replay", "fixture", [6, 5, 4, 3, 2, 1])
                self.assertEqual(caught.exception.code, "E_HIA_OWNED_LEASE_CONFLICT")
                with self.assertRaises(AgentRejected) as caught:
                    owner.invoke("acquire:original", "invoke:new-after-close", "fixture", [1, 2, 3, 4, 5, 6])
                self.assertEqual(caught.exception.code, "E_HIA_OWNED_LEASE_CLOSED")
            self.assertEqual(self.owned_rows(service), before)
            self.assertEqual(self.calls(), calls)


    def main_owner_binding(self, service):
        selected = service.linux_owned
        return selected.owner, selected.session_binding()

    def main_close_plan(self, service):
        return {"acquire:original": {"target_slot": "fixture-slot",
                "expected_generation": "1", "expected_artifact": service.fixture_artifact}}

    def test_main_observe_reads_selected_owner_and_close_existing_keeps_frozen_plan(self):
        with self.opened() as service:
            self.acquire(service)
            self.invoke(service)
            owner, binding = self.main_owner_binding(service)
            observed = self.sdk_unchanged(service, lambda:
                OwnedSlotLeases.observe(service, owner, binding))
            self.assertTrue(observed["read_only"])
            self.assertFalse(observed["native_execution_performed"])
            self.assertEqual(observed["completed_invocations"], 1)
            before, calls = self.owned_rows(service), self.calls()
            with self.assertRaises(AgentRejected) as caught:
                OwnedSlotLeases.close_existing(service, owner, binding,
                                               expected_acquisitions={})
            self.assertEqual(caught.exception.code, "E_HIA_OWNED_LEASE_BINDING")
            self.assertEqual(self.owned_rows(service), before)
            self.assertEqual(self.calls(), calls)
            closed = OwnedSlotLeases.close_existing(service, owner, binding,
                expected_acquisitions=self.main_close_plan(service))
            self.assertTrue(closed["closed"])
            self.assertEqual(self.calls(), calls)
            observed = self.sdk_unchanged(service, lambda:
                OwnedSlotLeases.observe(service, owner, binding))
            self.assertTrue(observed["closed"])
            self.assertEqual(observed["completed_invocations"], 1)

    def test_main_observe_missing_selected_owner_creates_no_owned_journal(self):
        with self.opened() as service:
            self.assertEqual(self.owned_rows(service), {})
        with self.opened("observe_only") as service:
            owner, binding = self.main_owner_binding(service)
            observed = self.sdk_unchanged(service, lambda:
                OwnedSlotLeases.observe(service, owner, binding))
            self.assertFalse(observed["exists"])
            self.assertFalse(observed["closed"])
            self.assertEqual(observed["state"], "missing")
            self.assertEqual(self.owned_rows(service), {})

    def test_main_class_close_existing_requires_mutate_before_sql(self):
        with self.opened() as service:
            self.acquire(service)
        with self.opened("observe_only") as service:
            owner, binding = self.main_owner_binding(service)
            self.sdk_unchanged(service, lambda: OwnedSlotLeases.close_existing(
                service, owner, binding, expected_acquisitions=self.main_close_plan(service)),
                "E_HIA_OWNED_READ_ONLY")

    def test_main_class_methods_bind_fixed_operator_owner_and_session(self):
        with self.opened() as service:
            self.acquire(service)
            owner, binding = self.main_owner_binding(service)
            changed = dict(binding, binding_sha256="b" * 64)
            for wrong_owner, wrong_binding in (("intruder:owner", binding), (owner, changed)):
                for operation in (
                    lambda: OwnedSlotLeases.observe(service, wrong_owner, wrong_binding),
                    lambda: OwnedSlotLeases.close_existing(service, wrong_owner, wrong_binding,
                        expected_acquisitions=self.main_close_plan(service)),
                ):
                    with self.subTest(owner=wrong_owner, binding=wrong_binding):
                        self.sdk_unchanged(service, operation, "E_HIA_OWNED_LEASE_BINDING")

    def test_main_class_methods_cannot_reuse_expired_or_replaced_scope(self):
        service, _owner = self.sdk_held()
        owner, binding = _owner.owner, json.loads(_owner.binding)["session"]
        def refused():
            for operation in (
                lambda: OwnedSlotLeases.observe(service, owner, binding),
                lambda: OwnedSlotLeases.close_existing(service, owner, binding,
                    expected_acquisitions=self.main_close_plan(service)),
            ):
                self.sdk_unchanged(service, operation, "E_HIA_OWNED_PROFILE")
        refused()
        with self.opened("observe_only"):
            refused()

import importlib.util
_native_spec = importlib.util.spec_from_file_location(
    "_linux_owned_original_native_tests", ROOT / "tests/test_hia_owned_leases.py")
_native_tests = importlib.util.module_from_spec(_native_spec)
_native_spec.loader.exec_module(_native_tests)

class LinuxOwnedActualNativeTests(_native_tests.ActualNativeOwnedSlotLeaseTests):
    def test_compile_adopt_invoke_replay_release_and_restart(self):
        with linux_owned_execution_scope(MODE, owner="actual:owner", namespace="actual:namespace",
                binding_sha256=BINDING, access="mutate", state_root=self.root.resolve() / "state"):
            from copy import deepcopy
            original = HIAAgentService._validate_native_build
            rejected = []
            def checked(service, record, *arguments, **keywords):
                changed = deepcopy(record)
                changed["native_build"]["implementation_sha256"] = "f" * 64
                with self.assertRaises(AgentRejected) as caught:
                    original(service, changed, *arguments, **keywords)
                self.assertEqual(caught.exception.code, "E_HIA_RECEIPT_BINDING")
                rejected.append(True)
                return original(service, record, *arguments, **keywords)
            original_factory = HIAAgentService.owned_slot_leases
            def operator_owner(service, owner, binding):
                # The unchanged generic SDK regression supplies a generic
                # owner. The selected fixture must use the operator identity.
                self.assertEqual(owner, "native-session")
                self.assertEqual(binding["purpose"], "actual-native-lease-test")
                with self.assertRaises(AgentRejected) as caught:
                    original_factory(service, owner, binding)
                self.assertEqual(caught.exception.code, "E_HIA_OWNED_LEASE_BINDING")
                selected = service.linux_owned
                return original_factory(service, selected.owner, selected.session_binding())
            with patch.object(HIAAgentService, "_validate_native_build", checked), \
                    patch.object(HIAAgentService, "owned_slot_leases", operator_owner):
                super().test_compile_adopt_invoke_replay_release_and_restart()
            self.assertTrue(rejected)



class LinuxOwnedAbiActualNativeTests(_native_tests.OwnedSlotLeaseTestBase):
    def signed_native(self, selected):
        from contextlib import nullcontext
        from tools.hia_agent_native_qualification import ToolClient, Session, add_program
        scope = linux_owned_execution_scope(MODE, owner="abi:owner", namespace="abi:namespace",
            binding_sha256=BINDING, access="mutate", state_root=self.root.resolve() / "state") if selected else nullcontext()
        with scope:
            service = HIAAgentService(self.root / "state", artifact_roots=(str(self.root),))
            owner = None
            try:
                client = ToolClient(service.call, validate=False)
                session = Session(client, prefix="owned-signed-abi")
                session.freeze({"schema": "hepta.hia.agent.workload.v1",
                    "cases": [{"function": "transform", "arguments": [10],
                               "expected": {"status": "returned", "values": [17]}}],
                    "warmup_iterations": 0, "repetitions": 1},
                    budget={"max_candidates": 4, "max_total_wall_ms": 60000})
                candidate = session.import_program(add_program(optimized=True, typ="i8", module="owned_signed_abi"))
                checked = session.verify(candidate)
                build = session.emit(candidate, receipts=[checked["verification_receipt"]])
                encoded = session.encoding(candidate, build)
                receipts = [checked["verification_receipt"], encoded["verification_receipt"]]
                evaluated = session.evaluate(build, build, receipts=receipts)
                self.assertIs(evaluated["planned_workload_complete"], True)
                self.assertIs(evaluated["termination_confirmed"], True)
                self.assertEqual(evaluated["outcome"], "unchanged")
                adopted = session.client.result("hia_adopt", session.arguments(
                    target_slot="owned-signed-abi/slot", expected_current={"generation": "0", "epoch": "0"},
                    candidate_artifact=build["native_artifact"], evaluation_receipt=evaluated["evaluation_receipt"],
                    verification_receipts=receipts))
                binding = service.linux_owned.session_binding() if selected else {"purpose": "legacy-signed-abi"}
                owner = service.owned_slot_leases(service.linux_owned.owner if selected else "legacy:owner", binding)
                owner.acquire("acquire:signed", adopted["target_slot"],
                    expected_generation=adopted["current"]["generation"],
                    expected_artifact=adopted["active_artifact"])
                _image, metadata, _program = service._native(adopted["active_artifact"])
                self.assertEqual(metadata["signatures"]["transform"], {"params": ["i8"], "returns": ["i8"]})
                before = tuple(service.store.db.execute("SELECT * FROM " + CALLS).fetchall())
                dispatches, statements = [], []
                original = service._invoke_lease_body
                def observed(*arguments, **keywords):
                    dispatches.append(arguments[0]["id"])
                    return original(*arguments, **keywords)
                result, code = None, None
                service.store.db.set_trace_callback(statements.append)
                try:
                    with patch.object(service, "_invoke_lease_body", observed):
                        try:
                            result = owner.invoke("acquire:signed", "invoke:signed", "transform", [10])
                        except AgentRejected as error:
                            code = error.code
                finally:
                    service.store.db.set_trace_callback(None)
                after = tuple(service.store.db.execute("SELECT * FROM " + CALLS).fetchall())
                inserts = [statement for statement in statements
                           if statement.lstrip().upper().startswith("INSERT INTO " + CALLS.upper())]
                evidence = {"selected": selected, "actual_signature": metadata["signatures"]["transform"],
                            "error_code": code, "result": result, "native_dispatches": len(dispatches),
                            "intent_inserts": len(inserts), "invocation_rows_equal": before == after}
                print(json.dumps({"actual_sdk_signed_abi": evidence}, sort_keys=True), flush=True)
                if selected:
                    self.assertEqual(code, "E_HIA_OWNED_ABI", evidence)
                    self.assertEqual(dispatches, [], evidence)
                    self.assertEqual(inserts, [], evidence)
                    self.assertEqual(after, before, evidence)
                else:
                    self.assertIsNone(code, evidence)
                    self.assertEqual(result["status"], "returned")
                    self.assertEqual(result["values"], [17])
                    self.assertIs(result["termination_confirmed"], True)
                    self.assertEqual(len(dispatches), 1)
                    self.assertEqual(len(inserts), 1)
                    self.assertEqual(len(after), len(before) + 1)
            finally:
                if owner is not None:
                    owner.close()
                service.close()

    def test_selected_sdk_rejects_signed_before_intent(self):
        self.signed_native(True)

    def test_default_sdk_still_executes_signed(self):
        self.signed_native(False)



if __name__ == "__main__":
    unittest.main()
