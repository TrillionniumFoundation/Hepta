"""Exercise opt-in, original-job-only readback following a fresh four-controller discovery trial."""
import argparse
import json
import os
from pathlib import Path
import runpy
import sys
import traceback


HERE = Path(__file__).resolve().parent
review = runpy.run_path(str(HERE / "reconcile.py"))
require = review["require"]


class ExistingOnly:
    """Bound the support adapter to one recorded owner and the official read limits."""

    def __init__(self, controller, job):
        self.controller = controller
        self.job = job
        self.calls = []

    def rpc(self, method, params):
        require(method == "tools/call" and type(params) is dict and set(params) == {"name", "arguments"},
                "readback only accepts owner queries")
        tool, args = params["name"], params["arguments"]
        require(type(args) is dict, "invalid query")
        expected = {"host": "loopback"}
        if tool in ("process_status", "process_read"):
            expected["job_id"] = self.job
        if tool == "process_read":
            expected["limit"] = 16384
            for name in ("stdout_offset", "stderr_offset"):
                value = args.get(name)
                require(type(value) is int and 0 <= value <= 512 * 1024, "bad read cursor")
                expected[name] = value
        require(tool in ("process_list", "process_status", "process_read")
                and review["canonical"](args) == review["canonical"](expected), "unapproved owner query")
        self.calls.append(tool)
        return self.controller.rpc(method, params)


def readback(support, args, ssh, configs, journal, report):
    from tools.hia_agent_native_transport import MCPStdio
    output = args.output
    profile = review["pin"](configs[0]["hia_worker"])
    rows, _, _ = review["correlate"](report, profile)
    audit = {"status": "PASS", "lanes": []}
    for lane, (job, _, receipt) in enumerate(rows):
        ssh.check_selection()
        path = output / f"runtime-config-{lane}.json"
        require(json.loads(path.read_bytes()) == configs[lane], "controller configuration changed")
        require(support.digest(args.runtime) == report["runtime_binary_sha256"], "controller executable changed")
        controller = MCPStdio([str(args.runtime), "mcp", "--path", str(output), "--runtime-config", str(path)],
                              cwd=args.runtime_source, env=ssh.env, timeout=180)
        try:
            guard = ExistingOnly(controller, job)
            before = support.job_ids(guard, journal)
            expected = sorted({item["owner"]["id"] for item in report["receipts"] if item["lane"] == lane})
            require(before == expected, "controller inventory does not contain the expected owners")
            status = support.generic_call(guard, "process_status", {"host": "loopback", "job_id": job}, journal)
            require(status == receipt["status"], "terminal owner record changed")
            capture = support.retain_failed_worker_output(
                guard, job, output, journal, directory_name=f"readback-{lane}")
            after = support.job_ids(guard, journal)
            require(before == after and capture == receipt["capture"], "different inventory or output")
            audit["lanes"].append(dict(lane=lane, pid=controller.process.pid, before=before, after=after,
                                       status=status, capture=capture, calls=guard.calls,
                                       protocol=controller.protocol_records))
        finally:
            controller.close()
    support.write_json(output / "readback.json", audit, compact=True)
    report["readback"] = review["check_live"](output, report, rows)
    ssh.check_selection()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parallel", type=Path, default=HERE.parent / "hia_mcp_parallel")
    for key in ("runtime", "runtime-source", "hepta", "cold-report", "private-local-root", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    parser.add_argument("--allow-private-local-sshd", action="store_true", required=True)
    parser.add_argument("--expected-binary-sha256", required=True)
    args = parser.parse_args()
    require(sys.flags.isolated and sys.dont_write_bytecode and sys.platform == "linux"
            and os.uname().machine == "x86_64", "use isolated Python -I -B on Linux x86-64")
    for path in (args.runtime, args.runtime_source, args.hepta, args.cold_report):
        require(path.resolve(strict=True) == path, "absolute canonical paths required")
    os.umask(0o077)
    app = review["read_base"](args.parallel)["app"]
    support = app["read_support"](args.runtime_source)
    args.environment_profile = support.PRIVATE_LOCAL_ENVIRONMENT
    args.expected_runtime_source = app["RUNTIME"]
    args.allow_disposable_sshd = False
    workspace = support.environment_workspace(args, os.environ)
    output = args.output
    require(output.parent == workspace and output.resolve() == output, "select a fresh child of the private root")
    binary = support.digest(args.runtime)
    require(binary == args.expected_binary_sha256, "Runtime binary digest changed")
    output.mkdir(mode=0o700)
    private = output.with_name(output.name + ".private")
    private.mkdir(mode=0o700)
    report = dict(status="STARTED", schema="hepta.hia.concurrent-discovery.v1", sessions=[], rounds=[],
                  installation={}, receipts=[], refusals=[], admissions=[], runtime_binary_sha256=binary,
                  profile=args.environment_profile, script_sha256=support.digest(args.parallel / "qualify.py"),
                  observer_sha256=support.digest(__file__), cleanup_errors=[])

    def sources():
        return {"hepta": support.source_identity(args.hepta, app["HEPTA"]),
                "runtime": support.source_identity(args.runtime_source, app["RUNTIME"])}

    def save():
        support.write_json(output / "report.json", report, compact=True)

    env = support.clean_environment()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    ssh = None
    with (output / "calls.jsonl").open("xb") as journal:
        try:
            report["sources"] = sources()
            save()
            bundle, pins = app["build_fixture"](support, args, output, private, env, report)
            ssh = support.environment_ssh(args, runtime_source=args.runtime_source, private=private,
                                          output=output, environment=env)
            report["ssh_fixture_sha256"] = ssh.source_sha256
            ssh.start()
            configs = [app["configuration"](args, ssh, output, private, bundle, pins, i)
                       for i in range(app["CLIENTS"])]
            save()
            app["run_cases"](support, args, ssh, output, configs, journal, report)
            readback(support, args, ssh, configs, journal, report)
            report["sources_after"] = sources()
            require(report["sources"] == report["sources_after"], "source drift")
            report["status"] = "PASS"
        except BaseException as exc:
            report.update(status="HOLD", error={"type": type(exc).__name__, "traceback": traceback.format_exc()})
            if ssh is not None and "owner_count" not in report:
                for path in output.glob("runtime-config-*.json"):
                    try:
                        app["reconcile"](support, args, ssh, output, journal, path)
                    except Exception as failure:
                        report["cleanup_errors"].append(str(failure))
        finally:
            if ssh is not None:
                try:
                    report["cleanup_errors"].extend(ssh.close())
                except Exception as exc:
                    report["cleanup_errors"].append(str(exc))
            if report["cleanup_errors"]:
                report["status"] = "HOLD"
            save()
    print(json.dumps({"status": report["status"], "rounds": len(report["rounds"]),
                      "owners": report.get("owner_count"), "observations": report.get("contending_observations"),
                      "readback": report.get("readback"), "cleanup_errors": len(report["cleanup_errors"])},
                     sort_keys=True))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
