"""Actual canonical Agent/Worker calls for the explicit ordinary Mac mode."""
from copy import deepcopy
from hashlib import sha256
import contextvars
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

from hepta.hia_agent_contract import catalog, installation_manifest, validate
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import wire, digest
from hepta.hia_macos_scalar_profile import MODE, TOOL, declaration, tool_shapes
from hepta.hia_macos_scalar_scope import macos_scalar_execution_scope, selected_macos_scalar_execution
from hepta.hia_program import verify_program, execute_program
from hepta.clang_capture import run_bounded
from tests.test_hia_macos_scalar_execution import document
from tests.test_hia_macos_scalar_slots import equivalent


@unittest.skipUnless(sys.platform == "darwin" and os.uname().machine == "arm64",
                     "requires actual Darwin arm64")
class MacOSScalarAgentTests(unittest.TestCase):
    evidence = {"calls": [], "native": [], "worker": [], "atomic": [], "capabilities": []}

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="hia-macos-agent-tests-",
            dir=os.environ.get("HEPTA_MACOS_SCALAR_TEST_SCRATCH"))
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve() / "state"
        self.clang = os.environ["HEPTA_MACOS_SCALAR_CLANG"]
        self.sdk = os.environ["HEPTA_MACOS_SCALAR_SDK"]
        self.scope = macos_scalar_execution_scope(MODE, clang=self.clang, sdk=self.sdk)
        self.selected = self.scope.__enter__()
        self.addCleanup(lambda: self.scope.__exit__(None, None, None))
        self.program = document()
        self.sequence = 0
        self.services = []

    def service(self):
        obj = HIAAgentService(self.root)
        self.services.append(obj)
        self.addCleanup(obj.close)
        return obj

    def request(self, service, tool, args):
        response = service.call(tool, args)
        self.evidence["calls"].append({"test": self.id(), "tool": tool,
                                      "arguments": deepcopy(args), "response": deepcopy(response)})
        return response

    def source(self, service, program, *, text=None):
        self.sequence += 1
        args = {"catalog_sha256": service.catalog_sha256, "request_key": "source-" + str(self.sequence),
                "artifact_profile": service.profiles["artifact"],
                "source": {"kind": "utf8", "text": wire(program).decode() if text is None else text}}
        result = self.request(service, "hia_artifact", args)
        self.assertEqual(result["status"], "completed", result)
        return result["result"]["artifact"]

    def args(self, service, action, **fields):
        self.sequence += 1
        return {"catalog_sha256": service.catalog_sha256, "request_key": "operation-" + str(self.sequence),
                "execution_profile": service.profiles["backend"], "action": action, **fields}

    def op(self, service, action, **fields):
        args = self.args(service, action, **fields)
        return args, self.request(service, TOOL, args)

    def install(self, service, program=None, *, format="core-json", text=None):
        program = self.program if program is None else program
        ref = self.source(service, program, text=text)
        args, result = self.op(service, "install", program=ref, format=format,
                              max_prepare_ms=60000, max_live_generations=8)
        self.assertEqual(result["status"], "completed", result)
        self.assertEqual(result["result"]["core_sha256"], verify_program(program).sha256)
        self.assertIs(service._macos.runtime._store, service.store)
        return result["result"]["current"]

    def collect(self, service):
        runtime = service._macos.runtime
        if runtime is None:
            return
        for event in runtime._events:
            if event["event"] != "invoke":
                continue
            record, _ = service.store.get_json(event["receipt"], kind="macos-slot-invocation")
            stdout, _ = service.store.get(record["stdout"], kind="macos-slot-native-stdout")
            stderr, _ = service.store.get(record["stderr"], kind="macos-slot-native-stderr")
            self.assertEqual(sha256(stdout).hexdigest(), record["outcome"]["stdout_sha256"])
            self.assertEqual(stderr, b"")
            self.assertTrue(record["outcome"]["termination_confirmed"])
            self.evidence["native"].append({"test": self.id(), "receipt": event["receipt"],
                "record": record, "stdout": stdout.decode("ascii"), "stderr": stderr.decode("ascii")})

    def reader(self):
        db = sqlite3.connect("file:" + str(self.root / "state.sqlite3") + "?mode=ro", uri=True)
        self.addCleanup(db.close)
        return db

    @classmethod
    def tearDownClass(cls):
        destination = Path(os.environ["HEPTA_MACOS_SCALAR_AGENT_EVIDENCE"])
        with destination.open("x", encoding="utf-8") as stream:
            json.dump(cls.evidence, stream, sort_keys=True, indent=2)
            stream.write("\n"); stream.flush(); os.fsync(stream.fileno())

    def test_registry_cli_catalog_and_sdk_share_one_declaration(self):
        from hepta.hia_language_registry import language_registry, mcp_schema_projection, ordinary_execution_modes
        from hepta.cli import agent_capabilities
        cap = declaration()
        modes = language_registry()["ordinary_execution_modes"]
        self.assertEqual(ordinary_execution_modes(), modes)
        self.assertEqual(agent_capabilities()["language_registry"]["ordinary_execution_modes"], modes)
        self.assertIn(cap, modes)
        service = self.service()
        self.assertEqual(service._macos.capability, cap)
        projection = mcp_schema_projection(execution_mode=MODE)
        original, selected_digest = catalog(execution_mode=MODE)
        self.assertEqual(projection["tools"], original["tools"])
        self.assertEqual(projection["catalog_sha256"], selected_digest)
        self.assertEqual(service.catalog_sha256, selected_digest)
        self.assertEqual([row["name"] for row in original["tools"]], cap["agent"]["catalog_tools"])
        self.assertEqual(len(catalog()[0]["tools"]), 12)
        self.assertNotIn(TOOL, [row["name"] for row in catalog()[0]["tools"]])
        tool = next(row for row in original["tools"] if row["name"] == TOOL)
        self.assertEqual([row["properties"]["action"]["const"] for row in tool["inputSchema"]["oneOf"]],
                         cap["agent"]["actions"])
        self.assertIsNone(cap["limits"]["address_space_bytes"])
        self.assertEqual(cap["semantics"]["effects"], [])
        self.assertFalse(cap["proof"]["whole_isa_proved"])
        self.evidence["capabilities"].append(cap)

    def test_actual_install_invoke_exact_replay_and_shared_journal(self):
        service = self.service()
        current = self.install(service)
        args, result = self.op(service, "invoke", expected_current=current, max_prepare_ms=60000,
                              function="scalar_u64", arguments=["7", "3"], timeout_ms=20000)
        self.assertEqual(result["status"], "completed", result)
        expected = execute_program(verify_program(self.program), "scalar_u64", [7, 3], max_steps=128)["values"][0]
        self.assertEqual(int(result["result"]["native_result"]), expected)
        self.assertTrue(result["result"]["native_termination_confirmed"])
        self.collect(service)
        before = len(service._macos.runtime._events)
        from hepta import hia_macos_scalar_execution as execution
        with patch.object(execution, "run_bounded", side_effect=AssertionError("replay spawned a new owner")):
            replay = self.request(service, TOOL, args)
        self.assertEqual(replay, result)
        self.assertEqual(len(service._macos.runtime._events), before)
        self.assertFalse(service.store.db.in_transaction)
        row = self.reader().execute("SELECT document FROM macos_scalar_state").fetchone()
        self.assertEqual(json.loads(row[0])["current"], 0)

    def test_canonical_assembly_and_core_select_identical_program(self):
        from hepta.hia_agent_assembly import render_assembly, declared_assembly_header
        source = render_assembly(self.program)
        service = self.service()
        current = self.install(service, format=declared_assembly_header(source), text=source)
        args, result = self.op(service, "invoke", expected_current=current, max_prepare_ms=60000,
                              function="scalar_u64", arguments=["2", "4"], timeout_ms=20000)
        self.assertEqual(result["status"], "completed", result)
        self.collect(service)
        self.assertEqual(service._macos.runtime._states[0].image.core_bytes,
                         verify_program(self.program).canonical_bytes)

    def test_selection_commit_denied_is_not_a_durable_success(self):
        service = self.service(); current = self.install(service)
        ref = self.source(service, equivalent(self.program))
        db = service.store.db; observed = {"state_update": False, "denied": 0}
        def authorizer(action, arg1, arg2, database, origin):
            if action == sqlite3.SQLITE_TRANSACTION and arg1 == "COMMIT":
                observed["denied"] += 1
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK
        class DenySelectionCommit:
            def __getattr__(self, name):
                return getattr(db, name)
            def execute(self, sql, parameters=()):
                result = db.execute(sql, parameters)
                if sql.startswith("UPDATE macos_scalar_state"):
                    observed["state_update"] = True
                    # Set the policy after the actual selection UPDATE. The
                    # earlier intent COMMIT must not reuse a cached permissive
                    # statement for this real SQLite rejection boundary.
                    db.set_authorizer(authorizer)
                return result
        service.store.db = DenySelectionCommit()
        try:
            args, result = self.op(service, "publish", program=ref, format="core-json",
                                  max_prepare_ms=60000, expected_current=current)
        finally:
            db.set_authorizer(None)
            service.store.db = db
        self.assertEqual(result["status"], "rejected", result)
        self.assertEqual(result["error"]["code"], "E_HIA_REQUEST_UNKNOWN")
        self.assertTrue(db.in_transaction)
        self.assertEqual(json.loads(db.execute("SELECT document FROM macos_scalar_state").fetchone()[0])["current"], 1)
        other = self.reader()
        self.assertEqual(json.loads(other.execute("SELECT document FROM macos_scalar_state").fetchone()[0])["current"], 0)
        key = digest({"tool": TOOL, "request_key": args["request_key"]})
        self.assertEqual(other.execute("SELECT state FROM requests WHERE key=?", (key,)).fetchone()[0], "running")
        self.assertGreater(observed["denied"], 0)
        self.evidence["atomic"].append({"case": "commit_denied", "external_generation": 0,
                                        "same_connection_generation": 1, "original_intent": "running",
                                        "actual_sqlite_denial_count": observed["denied"]})
        service.close()
        fresh = self.service()
        _, status = self.op(fresh, "status")
        self.assertEqual(status["result"]["current"], current)

    def test_exception_after_actual_commit_keeps_one_completed_terminal(self):
        service = self.service(); current = self.install(service)
        ref = self.source(service, equivalent(self.program))
        raw_db = service.store.db
        class AfterCommit:
            armed = False
            raised = False
            def __getattr__(self, name):
                return getattr(raw_db, name)
            def execute(self, sql, parameters=()):
                result = raw_db.execute(sql, parameters)
                if sql.startswith("UPDATE macos_scalar_state"):
                    self.armed = True
                if sql == "COMMIT" and self.armed and not self.raised:
                    self.raised = True
                    raise OSError("actual selection COMMIT completed; transport observer failed")
                return result
        proxy = AfterCommit()
        service.store.db = proxy
        try:
            args, response = self.op(service, "publish", program=ref, format="core-json",
                                    max_prepare_ms=60000, expected_current=current)
        finally:
            service.store.db = raw_db
        self.assertTrue(proxy.raised)
        self.assertEqual(response["error"]["code"], "E_HIA_REQUEST_UNKNOWN", response)
        self.assertFalse(raw_db.in_transaction)
        other = self.reader()
        self.assertEqual(json.loads(other.execute("SELECT document FROM macos_scalar_state").fetchone()[0])["current"], 1)
        key = digest({"tool": TOOL, "request_key": args["request_key"]})
        row = other.execute("SELECT state,response FROM requests WHERE key=?", (key,)).fetchone()
        self.assertEqual(row[0], "completed")
        committed = json.loads(row[1])
        self.assertEqual(committed["result"]["current"], {"generation": "1", "epoch": "1"})
        service.close()
        fresh = self.service()
        from hepta import hia_macos_scalar_execution as execution
        with patch.object(execution, "prepare_macos_scalar_image", side_effect=AssertionError("replay rebuilt")):
            replay = self.request(fresh, TOOL, args)
        self.assertEqual(replay, committed)
        self.evidence["atomic"].append({"case": "exception_after_commit",
            "independent_generation": 1, "journal": row[0], "returned_first": response["error"]["code"]})

    def test_journal_denial_rolls_back_selection_in_the_same_transaction(self):
        service = self.service(); current = self.install(service)
        ref = self.source(service, equivalent(self.program))
        counts = {"journal_denied": 0, "selection_updates": 0}
        def authorizer(action, table, column, database, origin):
            if action == sqlite3.SQLITE_UPDATE and table == "requests" and column == "response":
                counts["journal_denied"] += 1
                return sqlite3.SQLITE_DENY
            if action == sqlite3.SQLITE_UPDATE and table == "macos_scalar_state":
                counts["selection_updates"] += 1
            return sqlite3.SQLITE_OK
        service.store.db.set_authorizer(authorizer)
        try:
            args, response = self.op(service, "publish", program=ref, format="core-json",
                                    max_prepare_ms=60000, expected_current=current)
        finally:
            service.store.db.set_authorizer(None)
        self.assertEqual(response["error"]["code"], "E_HIA_REQUEST_UNKNOWN", response)
        self.assertEqual(counts["selection_updates"], 0)
        self.assertGreater(counts["journal_denied"], 0)
        other = self.reader()
        self.assertEqual(json.loads(other.execute("SELECT document FROM macos_scalar_state").fetchone()[0])["current"], 0)
        key = digest({"tool": TOOL, "request_key": args["request_key"]})
        self.assertEqual(other.execute("SELECT state FROM requests WHERE key=?", (key,)).fetchone()[0], "running")
        self.evidence["atomic"].append({"case": "journal_denied", **counts, "independent_generation": 0})

    def test_agent_absolute_deadline_is_checked_before_selection_update(self):
        import types
        from hepta import hia_macos_scalar_agent as agent
        service = self.service(); current = self.install(service)
        ref = self.source(service, equivalent(self.program))
        real_time = agent.time
        offset = [0.0]; journal = service._macos._journal
        trace = []
        service.store.db.set_trace_callback(trace.append)
        def journal_then_expire(response):
            journal(response)
            offset[0] = 120.0
        clock = types.SimpleNamespace(
            monotonic=lambda: real_time.monotonic() + offset[0],
            monotonic_ns=real_time.monotonic_ns, time_ns=real_time.time_ns)
        with patch.object(agent, "time", clock), patch.object(service._macos, "_journal", journal_then_expire):
            args, response = self.op(service, "publish", program=ref, format="core-json",
                                    max_prepare_ms=60000, expected_current=current)
        service.store.db.set_trace_callback(None)
        self.assertEqual(response["error"]["code"], "E_HIA_REQUEST_UNKNOWN", response)
        selection_updates = [sql for sql in trace if sql.startswith("UPDATE macos_scalar_state")]
        self.assertEqual(selection_updates, [])
        other = self.reader()
        self.assertEqual(json.loads(other.execute("SELECT document FROM macos_scalar_state").fetchone()[0])["current"], 0)
        key = digest({"tool": TOOL, "request_key": args["request_key"]})
        self.assertEqual(other.execute("SELECT state FROM requests WHERE key=?", (key,)).fetchone()[0], "running")
        self.evidence["atomic"].append({"case": "agent_absolute_deadline", "selection_updates": 0,
                                        "journal_rolled_back": True, "independent_generation": 0})

    def test_post_commit_scope_failure_preserves_the_original_terminal(self):
        service = self.service()
        args = self.args(service, "status")
        original = service._macos._check
        checked = [0]
        def fail_after_commit():
            checked[0] += 1
            if checked[0] == 2:
                raise OSError("original post-commit scope rejection")
            return original()
        with patch.object(service._macos, "_check", fail_after_commit):
            response = self.request(service, TOOL, args)
        self.assertEqual(response["error"]["code"], "E_HIA_REQUEST_UNKNOWN", response)
        key = digest({"tool": TOOL, "request_key": args["request_key"]})
        row = self.reader().execute("SELECT state,response FROM requests WHERE key=?", (key,)).fetchone()
        self.assertEqual(row[0], "completed")
        terminal = json.loads(row[1])
        self.assertEqual(terminal["status"], "completed")
        self.assertEqual(terminal["result"]["state"], "uninstalled")
        service.close()
        fresh = self.service()
        self.assertEqual(self.request(fresh, TOOL, args), terminal)
        self.evidence["atomic"].append({"case": "post_commit_rejection", "terminal_preserved": True,
                                        "first_response": response["error"]["code"]})

    def test_sdk_leases_hold_actual_generations_after_agent_close(self):
        service = self.service(); current = self.install(service)
        old = service.acquire_slot("ordinary-scalar"); self.addCleanup(old.close)
        ref = self.source(service, equivalent(self.program))
        _, published = self.op(service, "publish", program=ref, format="core-json",
                               max_prepare_ms=60000, expected_current=current)
        self.assertEqual(published["status"], "completed", published)
        new = service.acquire_slot("ordinary-scalar"); self.addCleanup(new.close)
        self.assertEqual((old.info.generation, new.info.generation), (0, 1))
        service.close()
        self.assertFalse(service._macos.store_closed)
        expected = execute_program(verify_program(self.program), "scalar_u64", [9, 2], max_steps=128)["values"][0]
        self.assertEqual(old.call("scalar_u64", [9, 2]), expected)
        self.assertEqual(new.call("scalar_u64", [9, 2]), expected)
        self.collect(service)
        old.close(); self.assertFalse(service._macos.store_closed)
        new.close(); self.assertTrue(service._macos.store_closed)
        with self.assertRaises(sqlite3.ProgrammingError):
            service.store.db.execute("SELECT 1")

    def test_close_preserves_primary_after_real_owner_and_store_cleanup(self):
        service = self.service(); self.install(service)
        lease = service.acquire_slot("ordinary-scalar")
        self.addCleanup(lease.close)
        service.close()
        actual_release = lease._lease.close
        actual_finish = service._macos._finish_close
        primary = OSError("original lease release diagnostic")
        secondary = OSError("store close diagnostic")
        def release_then_fail():
            actual_release()
            raise primary
        def finish_then_fail():
            actual_finish()
            raise secondary
        with patch.object(lease._lease, "close", release_then_fail), patch.object(service._macos, "_finish_close", finish_then_fail):
            with self.assertRaises(OSError) as caught:
                lease.close()
        self.assertIs(caught.exception, primary)
        self.assertTrue(service._macos.runtime._disposed)
        self.assertTrue(service._macos.store_closed)
        self.assertTrue(any("store close diagnostic" in note for note in primary.__notes__))

    def test_rollback_and_stale_cas_keep_original_baseline(self):
        service = self.service(); current = self.install(service)
        ref = self.source(service, equivalent(self.program))
        _, published = self.op(service, "publish", program=ref, format="core-json",
                               max_prepare_ms=60000, expected_current=current)
        self.assertEqual(published["status"], "completed", published)
        _, stale = self.op(service, "rollback", expected_current=current)
        self.assertEqual(stale["error"]["code"], "E_HIA_MACOS_CAS")
        _, rolled = self.op(service, "rollback", expected_current=published["result"]["current"])
        self.assertEqual(rolled["status"], "completed", rolled)
        self.assertEqual(rolled["result"]["current"], {"generation": "0", "epoch": "2"})
        _, value = self.op(service, "invoke", expected_current=rolled["result"]["current"],
                          max_prepare_ms=60000, function="scalar_u64", arguments=["1", "8"], timeout_ms=20000)
        self.assertEqual(value["status"], "completed", value)
        self.collect(service)

    def test_fresh_status_does_not_restore_a_lease_and_explicit_recovery_does(self):
        service = self.service(); current = self.install(service); service.close()
        fresh = self.service()
        from hepta import hia_macos_scalar_execution as execution
        with patch.object(execution, "prepare_macos_scalar_image", side_effect=AssertionError("status rebuilt")):
            _, status = self.op(fresh, "status")
        self.assertEqual(status["result"]["current"], current)
        self.assertIsNone(fresh._macos.runtime)
        _, recovered = self.op(fresh, "recover", max_prepare_ms=60000)
        self.assertEqual(recovered["status"], "completed", recovered)
        self.assertIs(fresh._macos.runtime._store, fresh.store)
        _, invoked = self.op(fresh, "invoke", expected_current=current, max_prepare_ms=60000,
                             function="scalar_u64", arguments=["5", "6"], timeout_ms=20000)
        self.assertEqual(invoked["status"], "completed", invoked)
        self.collect(fresh)

    def test_unknown_intent_is_never_reexecuted_or_rebound(self):
        service = self.service()
        args = self.args(service, "status")
        key = digest({"tool": TOOL, "request_key": args["request_key"]})
        request_digest = digest({"tool": TOOL, "arguments": args,
            "macos_execution_backend": service.identities["backend_sha256"]})
        with service.store.transaction():
            service.store.db.execute("INSERT INTO requests VALUES (?,?,?,?,?,?)",
                (key, request_digest, TOOL, "running", None, "1"))
        with patch.object(service._macos, "_status", side_effect=AssertionError("unknown intent executed")):
            response = self.request(service, TOOL, args)
        self.assertEqual(response["error"]["code"], "E_HIA_REQUEST_UNKNOWN")
        changed = deepcopy(args); changed["action"] = "recover"; changed["max_prepare_ms"] = 60000
        response = self.request(service, TOOL, changed)
        self.assertEqual(response["error"]["code"], "E_HIA_REQUEST_CONFLICT")

    def test_schema_scope_and_original_unsupported_domains_fail_closed(self):
        service = self.service()
        for extra in ({"memory_bytes": 268435456}, {"lease": {"generation": "0"}}, {"path": "/tmp/image"}):
            with self.subTest(extra=extra):
                args = self.args(service, "status", **extra)
                result = self.request(service, TOOL, args)
                self.assertEqual(result["status"], "rejected", result)
        args = self.args(service, "status")
        args["action"] = "adopt"
        self.assertEqual(self.request(service, TOOL, args)["status"], "rejected")
        with self.assertRaises(ValueError):
            with macos_scalar_execution_scope(MODE, clang=self.clang, sdk=self.sdk):
                pass
        observed = []
        copied = contextvars.copy_context()
        def other_thread():
            try:
                copied.run(selected_macos_scalar_execution)
            except BaseException as error:
                observed.append(error)
        thread = threading.Thread(target=other_thread)
        thread.start(); thread.join(5)
        self.assertFalse(thread.is_alive())
        self.assertEqual(len(observed), 1)
        self.assertIsInstance(observed[0], ValueError)
        from hepta.hia_module_interface import TARGETS
        self.assertNotIn("aarch64-macos", TARGETS)
        self.assertNotIn("arm64-macos", TARGETS)

    def worker(self, arguments, *, envelope=None, expected_returncode=0):
        core = Path(__file__).resolve().parents[1]
        bootstrap = ("import sys;sys.path.insert(0," + repr(str(core)) +
                     ");from hepta.hia_agent_worker import main;raise SystemExit(main())")
        argv = [sys.executable, "-I", "-B", "-c", bootstrap,
                "--execution-mode", MODE, "--macos-clang", self.clang, "--macos-sdk", self.sdk,
                *arguments]
        captured = run_bounded(argv, cwd=core, timeout=30,
            input_text=None if envelope is None else wire(envelope).decode(),
            stdout_limit=4 << 20, stderr_limit=2 << 20, stdin_limit=8 << 20)
        self.evidence["worker"].append({"test": self.id(), "argv": argv,
            "returncode": captured.returncode, "stdout": captured.raw_stdout.decode("utf-8"),
            "stderr": captured.raw_stderr.decode("utf-8"), "owner_seconds": 30,
            "stdin": None if envelope is None else deepcopy(envelope)})
        self.assertEqual(captured.returncode, expected_returncode, captured.stderr)
        return captured

    def envelope(self, service, tool, arguments):
        result = {"schema": "hia-agent-worker-request-v1", "tool": tool,
            "arguments": arguments, "profile_sha256": service.profiles["backend"]["sha256"],
            "catalog_sha256": service.catalog_sha256}
        result["request_sha256"] = sha256(wire(result)).hexdigest()
        return result

    def test_real_worker_cli_selects_the_same_mode_and_runs_one_owned_invocation(self):
        service = self.service()
        ref = self.source(service, self.program)
        identities = deepcopy(service.identities)
        manifest = self.worker(["--installation-manifest"])
        self.assertEqual(manifest.raw_stderr, b"")
        self.assertEqual(json.loads(manifest.raw_stdout), identities)
        args = self.args(service, "install", program=ref, format="core-json",
                         max_prepare_ms=60000, max_live_generations=8)
        envelope = self.envelope(service, TOOL, args)
        service.close()
        admission = ["--state-root", str(self.root), "--request-json-stdin",
                     "--expected-worker-sha256", identities["worker_sha256"],
                     "--expected-backend-sha256", identities["backend_sha256"],
                     "--expected-catalog-sha256", identities["catalog_sha256"]]
        installed_raw = self.worker(admission, envelope=envelope)
        installed = json.loads(installed_raw.raw_stdout)
        self.assertEqual(installed["schema"], "hia-agent-worker-report-v1")
        self.assertTrue(installed["complete"])
        self.assertEqual(installed["request_sha256"], envelope["request_sha256"])
        self.assertEqual(installed["response"]["status"], "completed", installed)
        current = installed["response"]["result"]["current"]
        args = self.args(service, "invoke", expected_current=current, max_prepare_ms=60000,
                         function="scalar_u64", arguments=["11", "4"], timeout_ms=20000)
        envelope = self.envelope(service, TOOL, args)
        observed_raw = self.worker(admission, envelope=envelope)
        observed = json.loads(observed_raw.raw_stdout)
        self.assertTrue(observed["complete"])
        self.assertEqual(observed["response"]["status"], "completed", observed)
        result = observed["response"]["result"]
        self.assertEqual(int(result["native_result"]),
            execute_program(verify_program(self.program), "scalar_u64", [11, 4], max_steps=128)["values"][0])
        self.assertTrue(result["native_termination_confirmed"])
        self.assertFalse(result["external_lease_serialized"])
        fresh = self.service()
        record, _ = fresh.store.get_json(result["receipt"], kind="macos-slot-invocation")
        stdout, _ = fresh.store.get(record["stdout"], kind="macos-slot-native-stdout")
        stderr, _ = fresh.store.get(record["stderr"], kind="macos-slot-native-stderr")
        self.assertEqual(stderr, b"")
        self.evidence["native"].append({"test": self.id(), "receipt": result["receipt"], "record": record,
                                        "stdout": stdout.decode("ascii"), "stderr": ""})
        before = fresh.store.db.execute("SELECT count(*) FROM requests").fetchone()[0]
        replay = self.worker(admission, envelope=envelope)
        self.assertEqual(json.loads(replay.raw_stdout), observed)
        self.assertEqual(fresh.store.db.execute("SELECT count(*) FROM requests").fetchone()[0], before)

    def test_worker_administrator_pin_refuses_before_creating_state(self):
        service = self.service()
        args = self.args(service, "status")
        envelope = self.envelope(service, TOOL, args)
        target = Path(self.tmp.name) / "unentered-worker-root"
        failed = self.worker(["--state-root", str(target), "--request-json-stdin",
                              "--expected-backend-sha256", "0" * 64],
                             envelope=envelope, expected_returncode=2)
        self.assertIn(b"administrator source pin", failed.raw_stderr)
        self.assertEqual(failed.raw_stdout, b"")
        self.assertFalse(target.exists())

    def test_construction_and_agent_close_preserve_primary_cleanup_errors(self):
        from hepta.hia_agent_store import AgentStore
        original_close = AgentStore.close
        primary = OSError("original profile admission failure")
        secondary = OSError("secondary constructor close failure")
        def fail_profile(*unused, **kw):
            raise primary
        def close_then_fail(store):
            original_close(store)
            raise secondary
        with patch.object(AgentStore, "profile", fail_profile), patch.object(AgentStore, "close", close_then_fail):
            with self.assertRaises(OSError) as caught:
                HIAAgentService(self.root)
        self.assertIs(caught.exception, primary)
        self.assertTrue(any("secondary constructor close failure" in note for note in primary.__notes__))
        service = self.service(); self.install(service)
        actual_runtime_close = service._macos.runtime.close
        actual_finish = service._macos._finish_close
        second_primary = OSError("original runtime close diagnostic")
        def runtime_then_fail():
            actual_runtime_close()
            raise second_primary
        def finish_then_fail():
            actual_finish()
            raise OSError("secondary Agent store close diagnostic")
        with patch.object(service._macos.runtime, "close", runtime_then_fail), patch.object(service._macos, "_finish_close", finish_then_fail):
            with self.assertRaises(OSError) as caught:
                service.close()
        self.assertIs(caught.exception, second_primary)
        self.assertTrue(service._macos.runtime._disposed)
        self.assertTrue(service._macos.store_closed)
        self.assertTrue(any("secondary Agent store close diagnostic" in note for note in second_primary.__notes__))


    def test_actual_core_leading_underscore_function_installs_and_invokes(self):
        program = document()
        program["functions"][0]["name"] = "_f"
        checked = verify_program(program)
        self.assertEqual(checked.scalar_entrypoints, frozenset({"_f"}))
        service = self.service()
        current = self.install(service, program)
        image = service._macos.runtime._states[0].image
        self.assertEqual(image.export, "_f")
        self.assertEqual(image.core_bytes, checked.canonical_bytes)
        _, result = self.op(service, "invoke", expected_current=current,
                            max_prepare_ms=60000, function="_f",
                            arguments=["7", "3"], timeout_ms=20000)
        self.assertEqual(result["status"], "completed", result)
        expected = execute_program(checked, "_f", [7, 3], max_steps=128)["values"][0]
        self.assertEqual(int(result["result"]["native_result"]), expected)
        self.assertTrue(result["result"]["native_termination_confirmed"])
        self.collect(service)



if __name__ == "__main__":
    unittest.main()
