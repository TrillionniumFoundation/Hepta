"""Inspect all five installed development Workers independent of their transports."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("checkout", "chain", "modules"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    root = args.checkout.resolve(strict=True)
    head = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    if head != "4a937257d1763cead7844c905743bd5203fd2ba9" or subprocess.check_output(
            ["git", "-C", str(root), "status", "--porcelain"]):
        raise ValueError("source identity")
    api = runpy.run_path(str(root / "tools/summarize_hia_mcp_matrix.py"))
    read, exact, require = api["read"], api["exact"], api["require"]
    result, chain_pin = read(args.chain / "chain.json")
    exact(result, status="LOCAL_M3_DEVELOPMENT_CHAIN_PASS", head=head)
    steps = {row["step"]: row for row in result["steps"]}
    require(len(steps) == len(result["steps"]), "duplicate steps")
    profiles = {}
    objects = None
    for name, (suffix, leaf, variant, _) in api["PROFILES"].items():
        src = args.modules if name in ("m0", "m0core") else args.chain
        worker = src / (name + "-worker")
        installed = (args.modules if name == "m0core" else args.chain) / name
        manifest = sha256((installed / "installation-files" / leaf).read_bytes()).hexdigest()
        install, install_pin = read(installed / "installation-result.json")
        exact(install, manifest_sha256=manifest)
        report, report_pin = read(worker / "report.json")
        exact(report, status="ACTUAL_INSTALLED_CURRENT_V9_" + variant + "_WORKER_TOOL_PATH_PASS",
              manifest_sha256=manifest)
        if name != "m0core":
            exact(steps[name], returncode=0, sha256=install_pin)
        if name not in ("m0", "m0core"):
            exact(steps[name + "-worker"], returncode=0, sha256=report_pin)
        exact(report["scope"], actual_installed_worker=True, object_only=True, generated_object_invocations=0,
              rust_mcp_exercised=False, ssh_exercised=False, frozen_context_native_wall_ms=10000,
              frozen_context_total_wall_ms=600000)
        observations = {}
        for label, file in (("word", "candidate.o"), ("complete", "complete-compiler.o")):
            raw = (worker / file).read_bytes()
            observations[label] = dict(bytes=len(raw), sha256=sha256(raw).hexdigest())
        complete = observations["complete"]
        exact(report["complete_compiler"], complete_compiler_object_emitted=True, native_target_executions=0,
              fresh_worker_request_replay_equal=True, functions=126, blocks=1520, operations=8057,
              object_sha256=complete["sha256"], object_bytes=complete["bytes"])
        require(objects is None or objects == observations, "profile objects differ")
        objects = observations
        require(report["worker_calls"], "missing Worker calls")
        for call in report["worker_calls"]:
            owner = call["owner"]
            exact(owner, timed_out=False, exit_observed_before_deadline=True, qualification_seconds=45,
                  supervisor_returncode=0)
            exact(owner["cleanup"], complete=True, deadline_exceeded=False, observed_echild=True,
                  leader_reaped=True, errors=[], remaining_direct_children=[])
        profiles[name] = dict(profile="module-built-classic-v9-" + suffix + "object-development-v1",
                              manifest_sha256=manifest, report_sha256=report_pin,
                              installation_report_sha256=install_pin, checks=api["checks"](report),
                              worker_processes=len(report["worker_calls"]))
    print(json.dumps(dict(status="PASS", hepta=head, profiles=profiles, objects=objects,
                          chain_sha256=chain_pin, rust_mcp_exercised=False, ssh_exercised=False,
                          generated_object_invocations=0), sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
