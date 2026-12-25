"""Exercise hia_inspect through a fresh isolated M3 Worker state."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(data):
    return sha256(data).hexdigest()


def main():
    os.umask(0o077)
    root = Path.cwd().resolve()
    base, pin, out = Path(sys.argv[1]).resolve(strict=True), sys.argv[2], Path(sys.argv[3]).resolve()
    require(sys.flags.isolated and sys.dont_write_bytecode and root not in out.parents and out != root,
            "isolated external observer required")
    require(subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
            == "cb9167f7ccb31016b0b93e3b73fe09821dc56a27"
            and not subprocess.check_output(["git", "status", "--porcelain"]), "source drift")
    out.mkdir(mode=0o700, exist_ok=False)
    inputs = out / "inputs"
    inputs.mkdir(mode=0o700)
    sys.path.insert(0, str(root))
    from hepta.hia_agent_store import wire
    from hepta.hia_module_compiler_v9_generation_producer import WORKER_PROFILE
    from tools.hia_agent_native_qualification import ToolClient, Session
    from tools.hia_selfhost_process_owner import run_owned
    from tools.hia_word_memory_cases import owned_program, expected

    script = root / "experiments/hia_compiler_modules_v9_worker/run_worker_qualification.py"
    catalog = root / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json"
    require(digest(base.read_bytes()) == pin, "M3 manifest")
    argv = [sys.executable, "-B", "-E", "-s", "-m", "hepta.hia_agent_worker",
            "--artifact-root", str(inputs), "--selfhost-module-profile", WORKER_PROFILE,
            "--selfhost-compiler-manifest", str(base), "--selfhost-compiler-sha256", pin]
    calls = []

    def invoke(flags, raw):
        child = out / ("worker-%03d" % len(calls))
        child.mkdir(mode=0o700)
        config = wire({"harness_sha256": digest(script.read_bytes()), "working_directory": str(root),
                       "argv": argv + flags})
        (child / "config.json").write_bytes(config)
        (child / "stdin.bin").write_bytes(raw)
        receipt = run_owned([sys.executable, "-I", "-B", str(script), "--worker-child",
                             str(child / "config.json"), "--config-sha256", digest(config),
                             "--input", str(child / "stdin.bin"), "--input-sha256", digest(raw)],
                            cwd=root, env={"PATH": os.defpath}, stdout_path=child / "stdout.raw",
                            stderr_path=child / "stderr.raw", receipt_path=child / "owner.json",
                            qualification_seconds=45, cleanup_seconds=3)
        cleanup = receipt["cleanup"]
        require(receipt["returncode"] == 0 and not receipt["timed_out"]
                and receipt["exit_observed_before_deadline"] and cleanup["complete"]
                and cleanup["observed_echild"] and cleanup["leader_reaped"]
                and cleanup["remaining_direct_children"] == [] and cleanup["errors"] == [],
                "Worker ownership failure " + child.name)
        response = (child / "stdout.raw").read_bytes()
        calls.append({"input": digest(raw), "output": digest(response),
                      "owner": digest((child / "owner.json").read_bytes())})
        return json.loads(response)

    ids = invoke(["--installation-manifest"], b"")
    require(ids["catalog_sha256"] == digest(catalog.read_bytes()), "catalog")
    state = str(out / "agent-state")
    profile = {"schema": "hepta.audit.local-owned-module-worker-profile.v1", "installation": ids,
               "module_manifest_sha256": pin, "state_root": state, "profile": WORKER_PROFILE}
    options = ["--state-root", state, "--request-json-stdin"]
    for key in ("worker", "backend", "catalog"):
        options.extend(["--expected-" + key + "-sha256", ids[key + "_sha256"]])

    def call(name, arguments):
        body = {"schema": "hia-agent-worker-request-v1", "tool": name, "arguments": arguments,
                "profile_sha256": digest(wire(profile)), "catalog_sha256": ids["catalog_sha256"]}
        request = {**body, "request_sha256": digest(wire(body))}
        r = invoke(options, wire(request))
        require(all(r[k] == request[k] for k in ("tool", "request_sha256", "profile_sha256", "catalog_sha256"))
                and r["schema"] == "hia-agent-worker-report-v1" and r["complete"] is True
                and all(r[k] == ids[k] for k in ("worker_sha256", "backend_sha256")), name)
        return r["response"]

    client = ToolClient(call, catalog_path=catalog)
    session = Session(client, prefix="M3-inspection")
    session.freeze({"schema": "hepta.hia.agent.workload.v1", "warmup_iterations": 0, "repetitions": 1,
                    "cases": [{"function": mode + "_" + order, "arguments": [17, 1, 0x12345678, 8],
                               "expected": {"status": "returned", "values": [
                                   expected(mode, order, 17, 1, 0x12345678, 8)]}}
                              for mode in ("load", "store") for order in ("le", "be")]})
    candidate = session.import_program(owned_program())
    reply = client.result("hia_inspect", session.arguments(mutable=False, program=candidate, view="summary"))
    summary = session.read_json(reply["view_artifact"])
    require(reply["program"] == candidate and isinstance(summary, dict) and len(summary) > 0,
            "summary readback")
    require(digest(base.read_bytes()) == pin and not subprocess.check_output(
        ["git", "status", "--porcelain"]), "input changed")
    report = {"profile": WORKER_PROFILE, "manifest_sha256": pin, "installation": ids,
              "driver_sha256": digest(Path(__file__).read_bytes()), "processes": calls,
              "tool_calls": client.records, "readback": reply["view_artifact"]["sha256"],
              "status": "M3_INSPECT_READBACK_PASS"}
    (out / "inspection.json").write_bytes(wire(report))
    print(report["status"], len(calls), len(client.records), digest(wire(report)))


if __name__ == "__main__":
    main()
