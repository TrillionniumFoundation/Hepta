"""Real ordinary Mac installation, generation and recovery controls.

Every positive path uses the public ScalarMultiversionRuntime.open_macos entry,
the actual source verifier, pinned SMT model, Apple linker and Darwin guardian.
Negative concurrency instrumentation is limited to a disclosed pre-spawn gate.
"""
from copy import copy, deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from hepta import hia_macos_scalar_execution as execution
from hepta import hia_macos_scalar_slots as slots
from hepta.clang_capture import run_bounded
from hepta.hia_agent_store import wire
from hepta.hia_multiversion import ScalarMultiversionRuntime, PublicationCancellation, MultiversionRejected
from hepta.hia_program import execute_program, verify_program
from tests.test_hia_macos_scalar_execution import document


def equivalent(program):
    candidate=deepcopy(program)
    block=candidate["functions"][0]["blocks"][0]
    old=block["term"]["values"][0]
    names={p["name"] for p in block["params"]}|{v["name"] for op in block["ops"] for v in op["out"]}
    number=0
    while "slot_zero_"+str(number) in names or "slot_return_"+str(number) in names:number+=1
    zero,result="slot_zero_"+str(number),"slot_return_"+str(number)
    typ=candidate["functions"][0]["returns"][0]
    block["ops"].extend([
        {"op":"const","args":[],"out":[{"name":zero,"type":typ}],"attrs":{"value":0}},
        {"op":"int.add.wrap","args":[old,zero],"out":[{"name":result,"type":typ}],"attrs":{}}])
    block["term"]["values"]=[result]
    return candidate


@unittest.skipUnless(sys.platform=="darwin" and os.uname().machine=="arm64",
                     "requires actual Darwin arm64")
class OrdinaryMacOSSlotTests(unittest.TestCase):
    evidence={"profile":slots.PROFILE,"native_receipts":[],"builds":[],"recoveries":[],
              "original_linux_rejections":[],"concurrency_scope":[]}

    def setUp(self):
        parent=os.environ.get("HEPTA_MACOS_SCALAR_TEST_SCRATCH")
        self.temporary=tempfile.TemporaryDirectory(prefix="hia-macos-slot-tests-",dir=parent)
        self.addCleanup(self.temporary.cleanup)
        self.parent=Path(self.temporary.name).resolve()
        self.root=self.parent/"installation"
        self.clang=os.environ["HEPTA_MACOS_SCALAR_CLANG"]
        self.sdk=os.environ["HEPTA_MACOS_SCALAR_SDK"]
        self.program=document()
        self.runtime=None

    def open(self, *, max_live_generations=8):
        self.runtime=ScalarMultiversionRuntime.open_macos(self.program,self.root,
            clang=self.clang,sdk=self.sdk,max_live_generations=max_live_generations)
        self.addCleanup(self.runtime.close)
        self.evidence["builds"].append(self.runtime._states[0].image.evidence())
        return self.runtime

    def collect(self, runtime):
        for event in runtime.snapshot()["recent_events"]:
            if event["event"]!="invoke":continue
            reference=event["receipt"]
            if any(row["reference"]==reference for row in self.evidence["native_receipts"]):continue
            raw,_=runtime._store.get(reference,kind="macos-slot-invocation")
            result=json.loads(raw)
            stdout,_=runtime._store.get(result["stdout"],kind="macos-slot-native-stdout")
            stderr,_=runtime._store.get(result["stderr"],kind="macos-slot-native-stderr")
            self.assertEqual(sha256(stdout).hexdigest(),result["outcome"]["stdout_sha256"])
            self.assertEqual(stderr,b"")
            self.assertTrue(result["outcome"]["termination_confirmed"])
            self.assertTrue(result["outcome"]["report"]["complete"])
            self.evidence["native_receipts"].append({"reference":reference,"record":result,
                "raw_stdout":stdout.decode("ascii"),"raw_stderr":stderr.decode("ascii")})

    @classmethod
    def tearDownClass(cls):
        path=Path(os.environ["HEPTA_MACOS_SCALAR_TEST_EVIDENCE"])
        with path.open("x",encoding="utf-8") as stream:
            json.dump(cls.evidence,stream,sort_keys=True,indent=2)
            stream.write("\n");stream.flush();os.fsync(stream.fileno())

    def test_original_linux_constructor_keeps_actual_mac_refusal(self):
        with self.assertRaisesRegex(MultiversionRejected,"Linux x86-64") as caught:
            ScalarMultiversionRuntime(self.program,self.parent,clang=self.clang)
        self.evidence["original_linux_rejections"].append(str(caught.exception))
        self.assertFalse(self.root.exists())

    def test_ordinary_install_real_call_and_closed_owner(self):
        runtime=self.open()
        expected=execute_program(verify_program(self.program),"scalar_u64",[1,2],max_steps=128)["values"][0]
        self.assertEqual(runtime.call("scalar_u64",[1,2]),expected)
        self.collect(runtime)
        self.assertEqual(runtime.snapshot()["current_generation"],0)
        self.assertFalse(runtime.snapshot()["claims"]["agent_catalog_adoption_enabled"])
        runtime.close()
        self.assertTrue(runtime.snapshot()["closed"])
        self.assertEqual(runtime.snapshot()["cleanup_errors"],[])
        with self.assertRaisesRegex(slots.MacOSSlotRejected,"unavailable|closed"):
            runtime.lease()

    def test_publish_keeps_old_lease_and_rolls_future_calls_back(self):
        runtime=self.open()
        old=runtime.lease();self.addCleanup(old.close)
        candidate=equivalent(self.program)
        published=runtime.publish(candidate)
        self.evidence["builds"].append(runtime._states[published.generation].image.evidence())
        self.assertNotEqual(published.artifact_sha256,old.info.artifact_sha256)
        new=runtime.lease();self.addCleanup(new.close)
        self.assertEqual(new.info.generation,1)
        candidate["functions"].clear()
        expected=execute_program(verify_program(self.program),"scalar_u64",[7,3],max_steps=128)["values"][0]
        self.assertEqual(old.call("scalar_u64",[7,3]),expected)
        self.assertEqual(new.call("scalar_u64",[7,3]),expected)
        runtime.rollback(expected_generation=1,expected_epoch=1)
        self.assertEqual(runtime.call("scalar_u64",[7,3]),expected)
        self.assertEqual(new.call("scalar_u64",[7,3]),expected)
        self.assertEqual(runtime.snapshot()["current_generation"],0)
        self.assertEqual(runtime.snapshot()["selection_epoch"],2)
        self.collect(runtime)

    def test_real_counterexample_and_abi_change_keep_selection(self):
        runtime=self.open()
        before=runtime.snapshot()
        wrong=deepcopy(self.program)
        wrong["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"]=0
        with self.assertRaisesRegex(slots.MacOSSlotRejected,"all-input Core equivalence"):
            runtime.publish(wrong)
        changed=equivalent(self.program)
        changed["functions"][0]["name"]="different_export"
        with self.assertRaisesRegex(slots.MacOSSlotRejected,"ABI differs"):
            runtime.publish(changed)
        self.assertEqual(runtime.snapshot()["current_generation"],before["current_generation"])
        self.assertEqual(runtime.snapshot()["selection_epoch"],before["selection_epoch"])
        self.assertEqual(runtime.call("scalar_u64",[0,0]),(1<<64)-1)
        self.collect(runtime)

    def test_generation_and_epoch_cas_rejects_rollback_aba(self):
        runtime=self.open()
        runtime.publish(equivalent(self.program))
        runtime.rollback()
        token=PublicationCancellation()
        with self.assertRaisesRegex(slots.MacOSSlotRejected,"stale generation"):
            runtime.publish_if_current(equivalent(self.program),0,expected_epoch=0,
                max_prepare_ns=60_000_000_000,cancellation=token)
        self.assertFalse(token.committed())
        self.assertEqual(runtime.snapshot()["selection_epoch"],2)

    def test_cancelled_and_tiny_publication_never_select(self):
        runtime=self.open()
        token=PublicationCancellation();self.assertTrue(token.cancel())
        with self.assertRaisesRegex(slots.MacOSSlotRejected,"cancelled"):
            runtime.publish_if_current(equivalent(self.program),0,expected_epoch=0,
                max_prepare_ns=60_000_000_000,cancellation=token)
        with self.assertRaisesRegex(slots.MacOSSlotRejected,"deadline|remaining budget"):
            runtime.publish_if_current(equivalent(self.program),0,expected_epoch=0,
                max_prepare_ns=1,cancellation=PublicationCancellation())
        self.assertEqual(runtime.snapshot()["current_generation"],0)
        self.assertEqual(runtime.snapshot()["selection_epoch"],0)

    def test_live_generation_budget_does_not_discard_a_lease(self):
        runtime=self.open(max_live_generations=3)
        runtime.publish(equivalent(self.program))
        held=runtime.lease();self.addCleanup(held.close)
        runtime.publish(equivalent(equivalent(self.program)))
        token=PublicationCancellation()
        with self.assertRaisesRegex(slots.MacOSSlotRejected,"live generations"):
            runtime.publish_if_current(equivalent(self.program),2,expected_epoch=2,
                max_prepare_ns=60_000_000_000,cancellation=token)
        self.assertEqual(held.call("scalar_u64",[0,0]),(1<<64)-1)
        held.close()
        self.assertEqual(runtime.publish(equivalent(self.program)).generation,3)
        self.collect(runtime)

    def test_duplicate_owner_and_foreign_lease_are_refused(self):
        runtime=self.open()
        with self.assertRaises((slots.MacOSSlotRejected,BlockingIOError)):
            ScalarMultiversionRuntime.open_macos(None,self.root,clang=self.clang,sdk=self.sdk,recover=True)
        second_root=self.parent/"other-installation"
        with ScalarMultiversionRuntime.open_macos(self.program,second_root,
                clang=self.clang,sdk=self.sdk) as second:
            with runtime.lease() as lease:
                with self.assertRaisesRegex(slots.MacOSSlotRejected,"another installation"):
                    second.invoke_lease(lease,"scalar_u64",[0,0])
                with self.assertRaises(slots.MacOSSlotRejected):copy(lease)
                with self.assertRaises(slots.MacOSSlotRejected):deepcopy(lease)
                self.assertEqual(lease.call("scalar_u64",[0,0]),(1<<64)-1)
        self.collect(runtime)

    def test_close_defers_owner_disposal_until_old_lease_finishes(self):
        runtime=self.open()
        lease=runtime.lease();self.addCleanup(lease.close)
        runtime.close()
        with self.assertRaises((slots.MacOSSlotRejected,BlockingIOError)):
            ScalarMultiversionRuntime.open_macos(None,self.root,clang=self.clang,sdk=self.sdk,recover=True)
        self.assertEqual(lease.call("scalar_u64",[0,0]),(1<<64)-1)
        self.collect(runtime)
        lease.close()
        with self.assertRaisesRegex(slots.MacOSSlotRejected,"closed"):
            lease.call("scalar_u64",[0,0])
        with ScalarMultiversionRuntime.open_macos(None,self.root,clang=self.clang,sdk=self.sdk,recover=True) as restored:
            self.assertEqual(restored.call("scalar_u64",[0,0]),(1<<64)-1)
            self.collect(restored)
            self.evidence["recoveries"].append({"scope":"fresh same-process owner after deferred close",
                "snapshot":restored.snapshot()})

    def test_fork_does_not_inherit_execution_or_release_authority(self):
        runtime=self.open()
        lease=runtime.lease();self.addCleanup(lease.close)
        read,write=os.pipe();pid=os.fork()
        if pid==0:
            os.close(read)
            try:
                rejected=0
                for operation in (lambda:lease.call("scalar_u64",[0,0]),lease.close,runtime.close):
                    try:operation()
                    except slots.MacOSSlotRejected:rejected+=1
                os.write(write,str(rejected).encode())
                os._exit(0 if rejected==3 else 1)
            finally:os._exit(2)
        os.close(write)
        try:observed=os.read(read,32)
        finally:os.close(read)
        actual,status=os.waitpid(pid,0)
        self.assertEqual((actual,status,observed),(pid,0,b"3"))
        self.assertEqual(lease.call("scalar_u64",[0,0]),(1<<64)-1)
        self.collect(runtime)

    def test_actual_call_keeps_generation_while_close_waits_at_prespawn(self):
        runtime=self.open()
        lease=runtime.lease();self.addCleanup(lease.close)
        entered,release,closed=threading.Event(),threading.Event(),threading.Event()
        actual_write=execution._write
        results=[];errors=[];worker_id=[None]
        def write(path,raw,mode=0o600):
            actual_write(path,raw,mode)
            if threading.get_ident()==worker_id[0] and Path(path).name=="program" and mode==0o500:
                entered.set()
                if not release.wait(10):raise RuntimeError("test pre-spawn gate was not released")
        def invoke():
            worker_id[0]=threading.get_ident()
            try:results.append(lease.call("scalar_u64",[1,2]))
            except BaseException as error:errors.append(error)
        def closing():
            try:lease.close();closed.set()
            except BaseException as error:errors.append(error)
        call_thread=threading.Thread(target=invoke,name="real-macos-lease-call")
        close_thread=threading.Thread(target=closing,name="real-macos-lease-close")
        try:
            with patch.object(execution,"_write",write):
                call_thread.start()
                self.assertTrue(entered.wait(10))
                runtime.publish(equivalent(self.program))
                close_thread.start()
                self.assertFalse(closed.wait(0.05))
                release.set()
                call_thread.join(20);close_thread.join(20)
        finally:
            release.set()
            if call_thread.ident is not None:call_thread.join(20)
            if close_thread.ident is not None:close_thread.join(20)
        self.assertFalse(call_thread.is_alive());self.assertFalse(close_thread.is_alive())
        self.assertEqual(errors,[])
        self.assertEqual(results,[(1<<64)-2])
        self.assertTrue(closed.is_set())
        self.assertEqual(runtime.snapshot()["current_generation"],1)
        self.collect(runtime)
        self.evidence["concurrency_scope"].append({"gate":"after actual executable copy, before original spawn",
            "native_output_mocked":False,"actual_call_completed":True,"close_waited_for_call":True,
            "selection_changed_during_call_ownership":True,"instruction_overlap_claimed":False})

    def test_fresh_process_recovery_rebuilds_exact_active_image(self):
        runtime=self.open()
        published=runtime.publish(equivalent(self.program))
        expected_sha=published.artifact_sha256
        runtime.close()
        code=r'''
import json,os,pathlib,sys
sys.path.insert(0,sys.argv[1])
from hepta.hia_multiversion import ScalarMultiversionRuntime
with ScalarMultiversionRuntime.open_macos(None,sys.argv[2],clang=sys.argv[3],sdk=sys.argv[4],
        recover=True,timeout_seconds=20) as runtime:
    value=runtime.call("scalar_u64",[1,2])
    snapshot=runtime.snapshot()
    event=next(e for e in reversed(snapshot["recent_events"]) if e["event"]=="invoke")
    raw,_=runtime._store.get(event["receipt"],kind="macos-slot-invocation")
    receipt=json.loads(raw)
    stdout,_=runtime._store.get(receipt["stdout"],kind="macos-slot-native-stdout")
    artifact=runtime._states[snapshot["current_generation"]].image.artifact_bytes
    print(json.dumps({"pid":os.getpid(),"value":value,"snapshot":snapshot,"receipt":receipt,
                      "raw_stdout":stdout.decode("ascii"),"artifact_hex":artifact.hex()},sort_keys=True))
'''
        result=run_bounded([sys.executable,"-I","-B","-c",code,str(Path(__file__).resolve().parents[1]),
                           str(self.root),self.clang,self.sdk],cwd=self.parent,timeout=30,
                           stdout_limit=2<<20,stderr_limit=1<<20,stdin_limit=0)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.raw_stderr,b"")
        recovered=json.loads(result.raw_stdout)
        self.assertNotEqual(recovered["pid"],os.getpid())
        self.assertEqual(recovered["value"],(1<<64)-2)
        self.assertEqual(recovered["snapshot"]["current_generation"],1)
        self.assertEqual(sha256(bytes.fromhex(recovered["artifact_hex"])).hexdigest(),expected_sha)
        self.assertTrue(recovered["receipt"]["outcome"]["termination_confirmed"])
        self.evidence["recoveries"].append({"scope":"actual independent Python process",
            "original_owner_seconds":30,"raw_stdout":result.raw_stdout.decode("ascii"),
            "raw_stderr":result.raw_stderr.decode("ascii"),"result":recovered})

    def test_installed_image_tamper_is_rejected_before_call(self):
        runtime=self.open()
        generation=runtime._states[0]
        path=generation.path
        original=path.read_bytes()
        os.chmod(path,0o600)
        with path.open("r+b") as stream:
            stream.seek(len(original)-1);stream.write(bytes([original[-1]^1]));stream.flush();os.fsync(stream.fileno())
        os.chmod(path,0o400)
        with self.assertRaises(ValueError):
            runtime.call("scalar_u64",[0,0])
        self.assertFalse(any(e["event"]=="invoke" for e in runtime.snapshot()["recent_events"]))

    def test_unknown_persisted_state_is_not_a_recovery_authority(self):
        import sqlite3
        runtime=self.open()
        state=deepcopy(runtime._state)
        runtime.close()
        state["unrecognized_authority"]=True
        database=sqlite3.connect(self.root/"state.sqlite3")
        try:
            database.execute("UPDATE macos_scalar_state SET document=? WHERE id=1",(wire(state).decode(),))
            database.commit()
        finally:database.close()
        with self.assertRaisesRegex(slots.MacOSSlotRejected,"schema or fields"):
            ScalarMultiversionRuntime.open_macos(None,self.root,clang=self.clang,sdk=self.sdk,recover=True)

    def test_copied_directory_cannot_reuse_original_installation_identity(self):
        runtime=self.open()
        runtime.close()
        copied=self.parent/"copied-installation"
        shutil.copytree(self.root,copied)
        with self.assertRaisesRegex(slots.MacOSSlotRejected,"another installation"):
            ScalarMultiversionRuntime.open_macos(None,copied,clang=self.clang,sdk=self.sdk,recover=True)

    def test_argument_and_export_refusals_preserve_real_owner(self):
        runtime=self.open()
        with runtime.lease() as lease:
            for arguments in ([True,0],[-1,0],[1<<64,0],[1.5,0],[0]):
                with self.subTest(arguments=arguments):
                    with self.assertRaises(ValueError):lease.call("scalar_u64",arguments)
            with self.assertRaisesRegex(slots.MacOSSlotRejected,"unknown generation"):
                lease.call("other_export",[0,0])
            self.assertEqual(lease.call("scalar_u64",[0,0]),(1<<64)-1)
        self.collect(runtime)

    def test_unclean_process_recovery_keeps_committed_generation(self):
        child_root=self.parent/"unclean-installation"
        code=r'''
import json,os,sys
sys.path.insert(0,sys.argv[1])
from hepta.hia_multiversion import ScalarMultiversionRuntime
from tests.test_hia_macos_scalar_slots import equivalent
program=json.loads(sys.argv[5])
runtime=ScalarMultiversionRuntime.open_macos(program,sys.argv[2],clang=sys.argv[3],sdk=sys.argv[4])
published=runtime.publish(equivalent(program))
lease=runtime.lease()
print(json.dumps({"pid":os.getpid(),"generation":published.generation,
                  "artifact_sha256":published.artifact_sha256,"epoch":runtime.snapshot()["selection_epoch"],
                  "open_lease_generation":lease.info.generation},sort_keys=True),flush=True)
os._exit(0)
'''
        result=run_bounded([sys.executable,"-I","-B","-c",code,str(Path(__file__).resolve().parents[1]),
                           str(child_root),self.clang,self.sdk,json.dumps(self.program)],
                           cwd=self.parent,timeout=30,stdout_limit=2<<20,stderr_limit=1<<20,stdin_limit=0)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.raw_stderr,b"")
        prior=json.loads(result.raw_stdout)
        self.assertNotEqual(prior["pid"],os.getpid())
        self.assertEqual(prior["open_lease_generation"],1)
        with ScalarMultiversionRuntime.open_macos(None,child_root,clang=self.clang,sdk=self.sdk,recover=True) as recovered:
            self.assertEqual(recovered.snapshot()["current_generation"],prior["generation"])
            self.assertEqual(recovered.snapshot()["selection_epoch"],prior["epoch"])
            self.assertEqual(recovered._states[1].info.artifact_sha256,prior["artifact_sha256"])
            self.assertEqual(recovered.call("scalar_u64",[0,0]),(1<<64)-1)
            self.collect(recovered)
            self.evidence["recoveries"].append({"scope":"actual prior process os._exit with retained lease; no active native instruction",
                "prior_raw_stdout":result.raw_stdout.decode("ascii"),"prior_raw_stderr":result.raw_stderr.decode("ascii"),
                "snapshot":recovered.snapshot(),"old_process_lease_restored":False})



    @staticmethod
    def _independent_committed_state(root):
        import sqlite3
        connection=sqlite3.connect((Path(root)/"state.sqlite3").as_uri()+"?mode=ro",
                                  uri=True,isolation_level=None,timeout=0)
        primary=None
        try:
            row=connection.execute("SELECT document FROM macos_scalar_state WHERE id=1").fetchone()
            if row is None:raise AssertionError("committed state is missing")
            return json.loads(row[0])
        except BaseException as error:primary=error;raise
        finally:
            try:connection.close()
            except BaseException as error:
                if primary is None:raise
                primary.add_note("independent SQLite observer close: "+repr(error))

    def test_serialization_tail_expiry_performs_no_update_or_commit(self):
        runtime=self.open()
        token=PublicationCancellation()
        real_wire,real_time=slots.wire,slots.time
        offset=[0.0];encoded=[];trace=[];returned=[False]
        class Clock:
            def monotonic(self):return real_time.monotonic()+offset[0]
            def monotonic_ns(self):return real_time.monotonic_ns()+int(offset[0]*1_000_000_000)
        def wire(value):
            raw=real_wire(value)
            if type(value) is dict and value.get("schema")==slots.STATE_SCHEMA and value.get("current")==1:
                encoded.append(sha256(raw).hexdigest())
                offset[0]=120.0
            return raw
        runtime._store.db.set_trace_callback(trace.append)
        try:
            with patch.object(slots,"wire",wire),patch.object(slots,"time",Clock()):
                with self.assertRaisesRegex(slots.MacOSSlotRejected,"deadline"):
                    runtime.publish_if_current(equivalent(self.program),0,expected_epoch=0,
                        max_prepare_ns=60_000_000_000,cancellation=token)
                    returned[0]=True
        finally:
            runtime._store.db.set_trace_callback(None)
            updates=[x for x in trace if x.lstrip().upper().startswith("UPDATE MACOS_SCALAR_STATE")]
            commits=[x for x in trace if x.strip().upper()=="COMMIT"]
            self.evidence.setdefault("review_boundary_observations",[]).append({
                "boundary":"serialization_tail_deadline","actual_original_wire_calls":len(encoded),
                "returned":returned[0],"sql_update_count":len(updates),"sql_commit_count":len(commits),
                "cancellation_committed":token.committed(),"sql_trace":trace,
                "clock_scope":"only slots module after actual complete state serialization",
                "native_output_mocked":False})
        self.assertEqual(len(encoded),1)
        self.assertEqual(updates,[])
        self.assertEqual(commits,[])
        self.assertFalse(token.committed())
        self.assertFalse(runtime._store.db.in_transaction)
        self.assertEqual(runtime.snapshot()["current_generation"],0)
        self.assertEqual(runtime.snapshot()["selection_epoch"],0)

    def test_sqlite_commit_denied_keeps_uncommitted_view_distinct(self):
        import sqlite3
        runtime=self.open()
        token=PublicationCancellation();attempts=[]
        def authorize(action,first,second,database,trigger):
            if action==sqlite3.SQLITE_TRANSACTION and first=="COMMIT":
                attempts.append(first)
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK
        connection=runtime._store.db
        connection.set_authorizer(authorize)
        try:
            with self.assertRaises(sqlite3.DatabaseError):
                runtime.publish_if_current(equivalent(self.program),0,expected_epoch=0,
                    max_prepare_ns=60_000_000_000,cancellation=token)
        finally:
            connection.set_authorizer(None)
        in_transaction=connection.in_transaction
        provisional=runtime._read_state()
        committed=self._independent_committed_state(self.root)
        pending=runtime._pending[1]
        held=pending.fd
        self.evidence.setdefault("review_boundary_observations",[]).append({
            "boundary":"actual_sqlite_commit_denied","commit_attempts":len(attempts),
            "in_transaction":in_transaction,"same_connection_current":provisional["current"],
            "independent_connection_current":committed["current"],"cancellation_committed":token.committed(),
            "runtime_faulted":runtime._faulted,"candidate_descriptor_retained":held is not None,
            "fault_injection":"SQLite authorizer denies COMMIT; actual original transaction and SQL execute"})
        self.assertEqual(len(attempts),1)
        self.assertTrue(in_transaction)
        self.assertEqual(provisional["current"],1)
        self.assertEqual(committed["current"],0)
        self.assertFalse(token.committed())
        self.assertTrue(runtime._faulted)
        self.assertIsNotNone(held)
        with self.assertRaisesRegex(slots.MacOSSlotRejected,"uncertain"):
            runtime.call("scalar_u64",[0,0])
        runtime.close()
        with self.assertRaises(OSError):os.fstat(held)
        self.assertEqual(self._independent_committed_state(self.root)["current"],0)
        with ScalarMultiversionRuntime.open_macos(None,self.root,clang=self.clang,sdk=self.sdk,recover=True) as restored:
            self.assertEqual(restored.snapshot()["current_generation"],0)
            self.assertEqual(restored.call("scalar_u64",[0,0]),(1<<64)-1)
            self.collect(restored)

    def test_exception_after_actual_sqlite_commit_retains_committed_generation(self):
        runtime=self.open();token=PublicationCancellation()
        connection=runtime._store.db
        failure=RuntimeError("injected after actual SQLite COMMIT completed")
        commits=[]
        class AfterActualCommit:
            def __getattr__(self,name):return getattr(connection,name)
            def execute(self,sql,*arguments,**keywords):
                result=connection.execute(sql,*arguments,**keywords)
                if sql.strip().upper()=="COMMIT":
                    commits.append({"in_transaction":connection.in_transaction})
                    raise failure
                return result
        runtime._store.db=AfterActualCommit()
        try:
            with self.assertRaises(RuntimeError) as observed:
                runtime.publish_if_current(equivalent(self.program),0,expected_epoch=0,
                    max_prepare_ns=60_000_000_000,cancellation=token)
        finally:
            runtime._store.db=connection
        self.assertIs(observed.exception,failure)
        committed=self._independent_committed_state(self.root)
        pending=runtime._pending[1];held=pending.fd
        self.evidence.setdefault("review_boundary_observations",[]).append({
            "boundary":"exception_after_actual_sqlite_commit","commit_events":commits,
            "in_transaction":connection.in_transaction,"independent_connection_current":committed["current"],
            "cancellation_committed":token.committed(),"runtime_faulted":runtime._faulted,
            "candidate_descriptor_retained":held is not None,"primary_exception_preserved":observed.exception is failure,
            "fault_injection":"delegating connection executes the actual COMMIT before raising; original AgentStore.transaction unchanged"})
        self.assertEqual(commits,[{"in_transaction":False}])
        self.assertFalse(connection.in_transaction)
        self.assertEqual(committed["current"],1)
        self.assertTrue(token.committed())
        self.assertTrue(runtime._faulted)
        self.assertIsNotNone(held)
        with self.assertRaisesRegex(slots.MacOSSlotRejected,"uncertain"):
            runtime.call("scalar_u64",[0,0])
        runtime.close()
        with self.assertRaises(OSError):os.fstat(held)
        with ScalarMultiversionRuntime.open_macos(None,self.root,clang=self.clang,sdk=self.sdk,recover=True) as restored:
            self.assertEqual(restored.snapshot()["current_generation"],1)
            self.assertEqual(restored.snapshot()["selection_epoch"],1)
            self.assertEqual(restored.call("scalar_u64",[0,0]),(1<<64)-1)
            self.collect(restored)


if __name__=="__main__":
    unittest.main()
