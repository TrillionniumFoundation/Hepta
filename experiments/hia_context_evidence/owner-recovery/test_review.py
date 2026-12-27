"""Synthetic offline fixtures only. All scratch writes stay within this directory."""
import base64
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("owner_review", HERE / "review.py")
review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(review)


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def hash_obj(value):
    return sha256(encode(value)).hexdigest()


def put(path, data):
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_bytes(data)
    path.chmod(0o600)


def dump(path, obj):
    put(path, (json.dumps(obj, sort_keys=True) + "\n").encode())


def load(path):
    return json.loads(path.read_bytes())


def edit(path, **kwargs):
    dump(path, dict(load(path), **kwargs))


class Fixture:
    def __init__(self, path, timeout=False, core=False, binary=False):
        self.base = path
        self.run = path / "test"
        self.private = path / "test.private"
        self.job = "18e00000001-abc-1"
        self.nonce = "a"*32
        self.owner = self.private / "owner-state/jobs" / self.job
        self.record = self.private / "controller-state/jobs" / (self.job + ".json")
        self.config = self.run / "runtime-config.json"
        self.report = self.run / "report.json"
        self.tool = "hia_describe" if timeout else "hia_read"
        core = timeout or core
        self.pins = dict(worker_sha256="1"*64, backend_sha256="2"*64,
                         catalog_sha256=review.CATALOG)
        module = review.CORE if core else review.DIRECT
        profile = dict(host="loopback", python_executable="/test/python3",
                       working_directory="/test/hepta", state_root="/test/private/worker-state",
                       artifact_roots=["/test/inputs"], **self.pins, timeout_seconds=120,
                       memory_max_bytes=1073741824, selfhost_module_profile=module,
                       selfhost_compiler_manifest="/test/compiler/manifest.json",
                       selfhost_compiler_sha256="3"*64)
        if core:
            profile["selfhost_module_native_helpers_sha256"] = "4"*64
            self.pins["native_helpers_sha256"] = "4"*64
        host = dict(ssh_target="fixture", execution_mode="operator", platform="linux",
                    remote_state_dir="/test/private/owner-state", allow_execute=True, allow_write=True,
                    allow_job_network=True, allow_detached_fallback=False)
        self.cfg = dict(hia_worker=profile, hosts={"loopback":host}, state_dir="/test/private/controller-state")
        dump(self.config, self.cfg)
        self.data = (b"p"*512 + (b"\xffabcdef" if binary else "文\n章".encode()) + b"q"*560)
        ref = dict(id="a-"+"5"*32, uri="hia://artifacts/"+"6"*32, sha256=sha256(self.data).hexdigest())
        self.artifact = self.private / "worker-state/artifacts" / ref["sha256"]
        put(self.artifact, self.data)
        calls = []
        if timeout:
            args = dict(section="backend", backend_profile="hia.unissued-module-backend.v1")
        else:
            args = dict(artifact=ref, max_bytes=512, catalog_sha256=review.CATALOG)
            self.first = self.answer(args, 0, binary)
            calls.append(dict(tool=self.tool, arguments=args, response=self.first, elapsed_ns="1"))
            args = dict(args, cursor=self.first["result"]["next_cursor"])
        self.args = args
        worker = dict(schema="hia-agent-worker-request-v1", tool=self.tool, arguments=args,
                      profile_sha256=hash_obj(profile), catalog_sha256=review.CATALOG)
        self.rh = hash_obj(worker)
        worker["request_sha256"] = self.rh
        stdin = encode(worker) + b"\n"
        operation = dict(host="loopback", job_id=self.job, request_sha256=self.rh, report_artifact=None)
        code = "HIA_WORKER_TERMINATED" if timeout else "HIA_OPERATION_UNKNOWN"
        status = dict(contract_version=review.VERSION, request_id="hia_"+self.rh, operation=operation,
                      status="unknown", error=dict(code=code, retry_action="observe_original",
                       phase="runtime_observation", message="fixture", details_artifact=None))
        calls.append(dict(tool=self.tool, arguments=args, response=status, elapsed_ns="2"))
        dump(self.report, dict(schema="hepta.runtime.current-v9-module-mcp.v1", status="HOLD",
             calls=calls, installation=self.pins, scope=dict(selected_profile=module)))
        self.cli = ["--output-dir", str(self.run), "--call", str(len(calls))]
        argv = ["-B","-E","-s","-m","hepta.hia_agent_worker","--state-root",profile["state_root"],
                "--expected-worker-sha256", "1"*64, "--expected-backend-sha256", "2"*64,
                "--expected-catalog-sha256", review.CATALOG, "--artifact-root","/test/inputs",
                "--selfhost-compiler-manifest","/test/compiler/manifest.json",
                "--selfhost-compiler-sha256","3"*64,"--selfhost-module-profile",module,"--request-json-stdin"]
        env = {"HIA_TRANSPORT_ARGUMENTS_SHA256":hash_obj(args), "LC_ALL":"C.UTF-8"}
        params = dict(executable="/test/python3", args=argv, env=env, cwd="/test/hepta",
                      memory_max_bytes=2**30, nice=0, cpu_quota_percent=100, timeout_seconds=120)
        binding = hash_obj(dict(params, host="loopback", stdin=stdin.decode()))
        unit = "hepta-runtime-job-" + self.job
        remote = host["remote_state_dir"] + "/jobs/" + self.job
        ident = hash_obj(dict(tool=self.tool, readonly_request_sha256=self.rh))
        dump(self.record, dict(execution_mode="operator", system_jobctl=False, id=self.job,
             host="loopback", ssh_target="fixture", unit=unit, remote_job_dir=remote,
             executable=params["executable"], args=argv, cwd=params["cwd"], env_keys=sorted(env),
             created_unix_ms=1, idempotency_key="hia-agent-"+ident, request_digest=binding,
             request_fingerprint=int(binding[:16],16), launch_error=None, launch_state="launched"))
        self.common = dict(job_id=self.job, launch_nonce=self.nonce, terminal_publication_protocol=1)
        dump(self.owner / "request.json", dict(params, **self.common, request_digest=binding,
             request_fingerprint=binding, job_dir=remote, unit=unit, platform="linux", execution_mode="operator",
             allowed_cwd_prefixes=[], allow_job_network=True, allow_detached_fallback=False,
             default_cwd="/home/fixture", stdin_path=remote+"/stdin.bin"))
        for path in (self.owner, self.owner.parent, self.owner.parent.parent):
            path.chmod(0o700)
        put(self.owner / "stdin.bin", stdin)
        dump(self.owner / "launch.json", dict(backend="systemd", unit=unit, launcher_pid=None))
        start = dict(job_id=self.job, launch_nonce=self.nonce, supervisor_uid=os.geteuid(),
                     supervisor_pid=42, invocation_id="d"*32, at_unix_ms=2,
                     supervisor_identity=dict(kind="proc_start_ticks",
                                               value="deadbeef-dead-beef-dead-beefdeadbeef:12"))
        for name in ("started.json", "owner-intent.json"):
            dump(self.owner / name, start)
        stdout = b""
        if not timeout:
            response = self.answer(args, 512, binary)
            self.worker = dict(schema="hia-agent-worker-report-v1", tool=self.tool, complete=True,
                         request_sha256=self.rh, profile_sha256=worker["profile_sha256"],
                         response=response, **self.pins)
            stdout = encode(self.worker) + b"\n"
        self.stdout = self.owner / "stdout.log"
        put(self.stdout, stdout)
        put(self.owner / "stderr.log", b"")
        self.terminal = dict(self.common, at_unix_ms=3, exit_code=124 if timeout else 0,
             timed_out=timeout, cancelled=False, output_complete=True, output_durable=True,
             log_errors=dict(stdout=None, stderr=None), log_synced=dict(stdout=True, stderr=True),
             log_truncated=dict(stdout=False, stderr=False),
             log_bytes=dict(stdout=dict(stored=len(stdout), seen=len(stdout)), stderr=dict(stored=0, seen=0)))
        self.publish()

    def answer(self, args, offset, binary):
        payload = self.data[offset:offset+512]
        domain_key = hash_obj(dict(tool=self.tool, arguments=args, current_v9_module_backend="2"*64))
        content = base64.b64encode(payload).decode() if binary else payload.decode()
        cursor = "page-" + hash_obj(dict(artifact=args["artifact"], offset=offset+512))
        return dict(contract_version=review.VERSION, request_id="r-"+domain_key, status="completed",
                    result=dict(content=content, encoding="base64" if binary else "utf8",
                                artifact=args["artifact"], next_cursor=cursor))

    def publish(self, **changes):
        exit_file = self.owner / "exit.json"
        dump(exit_file, dict(self.terminal, **changes))
        dump(self.owner / "exit.witness.json",
             dict(self.common, exit_sha256=sha256(exit_file.read_bytes()).hexdigest()))

    def republish(self):
        data = encode(self.worker) + b"\n"
        put(self.stdout, data)
        self.terminal["log_bytes"]["stdout"] = dict(stored=len(data), seen=len(data))
        self.publish()


class Cases(unittest.TestCase):
    def fixture(self, **kwargs):
        tmp = tempfile.TemporaryDirectory(dir=HERE)
        self.addCleanup(tmp.cleanup)
        return Fixture(Path(tmp.name), **kwargs)

    def expect(self, f, status, reason=None, extra=()):
        report = review.review(review.parse_options(f.cli + list(extra)))
        self.assertEqual(report["status"], status, report)
        if reason:
            self.assertEqual(report["reason"], reason, report)
        self.assertEqual(report["mcp_qualification"], "HOLD")
        self.assertIs(report["retry_authorized"], False)
        self.assertIs(report["live_observation"], False)
        self.assertNotIn(f.job, str(report))
        self.assertNotIn(str(f.run), str(report))
        return report

    def test_direct_read_and_no_writes(self):
        f = self.fixture()
        def state():
            return {p:review.stamp(p.lstat()) for p in f.base.rglob("*")}
        before = state()
        report = self.expect(f, "success")
        self.assertEqual(state(), before)
        self.assertTrue(report["snapshot_rechecked"])
        self.assertEqual(report["page_offset"], 512)
        self.assertEqual(report["pages_checked"], 2)
        self.assertTrue(report["artifact_page_verified"])
        self.assertEqual(report["stdout_sha256"],sha256(f.stdout.read_bytes()).hexdigest())
        self.assertFalse(report["witness_covers_log_contents"])

    def test_explicit_paths_core_binary(self):
        f = self.fixture(core=True, binary=True)
        f.cli = ["--report",str(f.report),"--config",str(f.config),"--call","2",
                 "--controller",str(f.record),"--job-dir",str(f.owner)]
        self.expect(f, "unknown", "artifact_not_provided")
        self.expect(f, "success", extra=["--artifact-file",str(f.artifact)])
        self.expect(f, "success", extra=["--artifact-dir",str(f.artifact.parent)])

    def test_timeout_requires_flag_and_code(self):
        f = self.fixture(timeout=True)
        report = self.expect(f, "timed_out")
        self.assertEqual(report["stdout_bytes"],0)
        self.assertEqual(report["exit_code"],124)
        self.assertEqual(report["domain_status"],"unknown")
        f.publish(exit_code=0)
        self.expect(f, "conflict", "timeout_code")
        f.publish(timed_out=False)
        self.expect(f, "failed")
        f.publish(timed_out=False, cancelled=True, exit_code=-15)
        self.expect(f, "cancelled")

    def test_unavailable(self):
        for name in ("request.json","exit.json","owner-intent.json","started.json",
                     "exit.witness.json","stdin.bin","stdout.log","stderr.log"):
            with self.subTest(name=name):
                f = self.fixture()
                (f.owner/name).unlink()
                self.expect(f,"unknown")
        f = self.fixture()
        f.artifact.unlink()
        self.expect(f,"unknown")

    def test_owner_identity(self):
        for name, changes in [
             ("request.json",dict(request_digest="e"*64)), ("request.json",dict(nice=False)),
             ("request.json",dict(unit="different")), ("request.json",dict(env={})),
             ("request.json",dict(launch_nonce="7"*32)), ("launch.json",dict(backend="detached")),
             ("owner-intent.json",dict(supervisor_pid=43)), ("started.json",dict(job_id="wrong")),
             ("exit.witness.json",dict(exit_sha256="3"*64)),
             ("exit.witness.json",dict(terminal_publication_protocol=True))]:
            with self.subTest(name=name, field=next(iter(changes))):
                f = self.fixture()
                edit(f.owner/name,**changes)
                self.expect(f, "conflict")
        for changes in [dict(ssh_target="other"),dict(request_fingerprint=0),dict(args=["changed"]),
                        dict(request_digest="3"*64),dict(idempotency_key="other"),dict(host="other")]:
            f = self.fixture()
            edit(f.record,**changes)
            self.expect(f, "conflict","controller_binding")

    def test_contract_pins(self):
        f = self.fixture()
        edit(f.record, launch_state="launch_unknown")
        self.expect(f, "unknown")
        f = self.fixture()
        put(f.owner/"stdin.bin", (f.owner/"stdin.bin").read_bytes() + b" ")
        self.expect(f, "conflict","worker_request")
        f = self.fixture()
        report = load(f.report)
        report["calls"][-1]["response"]["operation"]["request_sha256"] = "9"*64
        dump(f.report,report)
        self.expect(f,"conflict","operation_binding")
        f = self.fixture()
        f.cfg["hia_worker"]["worker_sha256"] = "5"*64
        dump(f.config, f.cfg)
        self.expect(f,"conflict","installation_identity")

    def test_wrong_worker(self):
        for changes in [dict(native_helpers_sha256="1"*64),dict(profile_sha256="7"*64),
                        dict(worker_sha256="e"*64),dict(backend_sha256="0"*64),
                        dict(request_sha256="1"*64),dict(complete=1),dict(tool="hia_emit")]:
            f = self.fixture()
            f.worker.update(changes)
            f.republish()
            self.expect(f,"conflict","worker_report_binding")
        f = self.fixture(core=True)
        del f.worker["native_helpers_sha256"]
        f.republish()
        self.expect(f,"conflict","worker_report_binding")

    def test_changed_stdout_same_length_with_valid_exit_witness(self):
        f = self.fixture()
        original = f.stdout.read_bytes()
        changed = original.replace(b"qqqq", b"xxxx", 1)
        self.assertNotEqual(changed,original)
        self.assertEqual(len(changed),len(original))
        put(f.stdout,changed)
        self.expect(f,"conflict","artifact_page")

    def test_missing_or_changed_page(self):
        f = self.fixture()
        put(f.artifact, b"X" + f.data[1:])
        self.expect(f,"conflict","artifact_digest")
        f = self.fixture()
        f.worker["response"]["result"]["next_cursor"] = "page-"+"a"*64
        f.republish()
        self.expect(f,"conflict","artifact_page")
        f = self.fixture()
        r = load(f.report)
        r["calls"][0]["response"]["result"]["content"] = "x"*512
        dump(f.report,r)
        self.expect(f,"conflict","artifact_page")
        f = self.fixture()
        f.worker["response"]["request_id"] = "r-"+"a"*64
        f.republish()
        self.expect(f,"conflict","domain_binding")

    def test_uncertain_effect_or_truncation(self):
        for fields in [dict(effect_outcome="unknown"),dict(status_authoritative=False),
                       dict(output_durable=False),dict(log_errors=dict(stdout="error",stderr=None)),
                       dict(log_truncated=dict(stdout=True,stderr=False))]:
            f = self.fixture()
            f.publish(**fields)
            self.expect(f,"unknown")
        f = self.fixture()
        put(f.stdout,f.stdout.read_bytes()[:-1])
        self.expect(f,"conflict","retained_length")
        f = self.fixture()
        self.expect(f,"conflict","stdout_pin", ["--expected-stdout-sha256","f"*64])

    def test_no_links_duplicates_or_path_substitution(self):
        f = self.fixture()
        f.stdout.rename(f.owner/"preserved")
        f.stdout.symlink_to("preserved")
        self.expect(f,"unknown")
        f = self.fixture()
        os.link(f.stdout, f.owner/"hardlink")
        self.expect(f,"conflict","unsafe_file")
        f = self.fixture()
        p = f.owner/"exit.witness.json"
        put(p,b'{"job_id":"duplicate",'+p.read_bytes()[1:])
        self.expect(f,"conflict","duplicate_key")
        f = self.fixture()
        r = load(f.report)
        r["calls"][-1]["response"]["operation"]["job_id"] = "../x"
        dump(f.report,r)
        self.expect(f,"conflict","job_id")

    def test_changed_after_read(self):
        f = self.fixture()
        confirm = review.Snapshot.confirm
        def change_then_compare(snapshot):
            put(f.stdout, f.stdout.read_bytes().replace(b"qqqq",b"yyyy",1))
            return confirm(snapshot)
        with patch.object(review.Snapshot,"confirm", change_then_compare):
            result = self.expect(f,"conflict","snapshot_changed")
        self.assertFalse(result["artifact_page_verified"])
        self.assertEqual(result["process_state"],"unknown")


if __name__ == "__main__":
    unittest.main(verbosity=2)
