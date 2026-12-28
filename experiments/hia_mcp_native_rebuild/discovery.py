"""Linux x86-64 private discovery replay for the re-admitted f94386a package."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

PACKAGE = "7b34d31bd1bf5a5d769843ec3902bed94d7ac6a77111e8bbf8dc5c3bddcc247b"
MANIFEST = "b0d17b125aa3a97e6439e3ea994d52fc2ceb5a55263ff58353e335726423be7f"
CATALOG = "e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9"


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return sha256(raw).hexdigest()


def digest(path):
    return sha(path.read_bytes())


def encode(obj):
    return (json.dumps(obj, separators=(",", ":"), sort_keys=True) + "\n").encode()


def private_config(root, work, controller):
    state = work / "worker"
    state.mkdir(mode=0o700)
    base = work / "owner"
    base.mkdir(mode=0o700)
    service = work / "state"
    service.mkdir(mode=0o700)
    roles = {"entry": "entry", "submit": "submit", "observation": "observation", "cancel": "cancel",
             "launcher": "launch"}
    jobs = {}
    for name, suffix in roles.items():
        target = controller / ("hia-job-" + suffix)
        jobs[name] = {"executable": str(target), "sha256": digest(target)}
    python = str(Path(sys.executable).resolve())
    host = {"platform": "linux", "execution_mode": "isolated", "ssh_target": "127.0.0.1",
            "remote_state_dir": str(base), "allow_execute": True, "allow_write": True,
            "allow_job_network": False, "allow_detached_fallback": False, "allow_pty": False,
            "allowed_cwd_prefixes": [str(root)], "native_jobs": jobs,
            "allowed_read_path_prefixes": [str(root), str(work), str(controller), str(Path(python).parent)],
            "allowed_write_path_prefixes": [str(work)]}
    profile = {"host": "loopback", "python_executable": python, "working_directory": str(root),
               "state_root": str(state), "artifact_roots": [], "catalog_sha256": CATALOG,
               "worker_sha256": digest(root / "hepta/hia_agent_worker.py"),
               "backend_sha256": digest(root / "hepta/hia_program_native.py"),
               "timeout_seconds": 120, "memory_max_bytes": 1073741824}
    config = work / "config.json"
    config.write_bytes(encode({"state_dir": str(service), "hia_worker": profile, "hosts": {"loopback": host}}))
    config.chmod(0o600)
    return config


def replay(root, build, report, expected, folder, work):
    need(digest(report) == expected, "readmission identity")
    need(expected == "bc4ce2574a3ffd38cf70c7e7082f54b9a0e10ee50cd68443c7e3ebf2546f2d45",
         "wrong f94386a readmission")
    d = json.loads(report.read_bytes())
    git = lambda *args: subprocess.check_output(["git", "--no-replace-objects", *args], cwd=root, text=True).strip()
    need(git("rev-parse", "HEAD") == d["source_commit"] and git("rev-parse", "HEAD^{tree}") == d["source_tree"]
         and not git("status", "--porcelain"), "source revision or tree mismatch")
    need(d["admission"]["all_62_complete_sources_admitted"] is True
         and d["admission"]["complete_native_call_count"] == 35
         and digest(build / "build.json") == d["build_sha256"]
         and digest(build / "products/package.json") == d["admission"]["package_report_sha256"],
         "native package identity")
    manifest = folder / "hia-controller.json"
    need(folder.name == PACKAGE and digest(manifest) == MANIFEST
         and digest(folder / "HIA_AGENT_NATIVE_TOOL_CATALOG.json") == CATALOG,
         "wrong private controller")
    pins = json.loads(manifest.read_bytes())["files"]
    need(len(pins) == 19 and all(digest(folder / k) == v for k, v in pins.items()), "controller roles")
    work.mkdir(mode=0o700)
    config = private_config(root, work, folder)
    exe = work / "hia-mcp-service"
    service = (build / "products/hia-mcp-service").read_bytes()
    need(sha(service) == d["admission"]["products"]["service"]["sha256"], "changed service ELF")
    exe.write_bytes(service)
    exe.chmod(0o500)
    rcpt = []
    version = "2025-06-18"
    def request(method, ident=None, **params):
        raw = {"jsonrpc": "2.0", "method": method, "params": params}
        if ident is not None:
            raw["id"] = ident
        return encode(raw)
    payload = (request("initialize", 1, protocolVersion=version, capabilities={},
                       clientInfo={"name": "private-check", "version": "1"})
               + request("notifications/initialized") + request("ping", 2)
               + request("tools/list", 3) + request("resources/list", 4))
    def sample(label, args, data):
        trace = work / (label + ".trace")
        run = subprocess.run([shutil.which("strace"), "-f", "-qq", "-s", "72", "-o", trace,
                              "-e", "trace=execve,execveat,connect,openat,exit,exit_group,read,write,memfd_create",
                              exe, *args], cwd=work, input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             timeout=55, env={"HOME": str(work), "TMPDIR": str(work)})
        raw = trace.read_text()
        (work / (label + ".stdout")).write_bytes(run.stdout)
        (work / (label + ".stderr")).write_bytes(run.stderr)
        row = {"case": label, "returncode": run.returncode, "request_sha256": sha(data),
               "bytes": len(run.stdout), "sha256": sha(run.stdout), "stderr_bytes": len(run.stderr),
               "execs": raw.count("execve(") + raw.count("execveat("), "connects": raw.count("connect(")}
        rcpt.append(row)
        print(label, run.returncode, len(run.stdout), len(run.stderr), row["execs"], row["connects"], flush=True)
        children = [line for line in raw.splitlines() if "execveat(" in line]
        valid = label in ("discover", "restart", "readbacks", "reopen")
        audit = [line for line in children if re.search(
            r'execveat\([0-9]+, "", \["hia-mcp-request-audit"\], .*AT_EMPTY_PATH\)\s*= 0$', line)]
        row["native_audit"] = len(audit)
        need(not run.stderr and row["execs"] == 1 + int(valid) and row["connects"] == 0
             and children == audit and len(audit) == int(valid), "unexpected launch or connection")
        return run
    settings = [config, digest(config), manifest, MANIFEST]
    for name, args in (("no-args", []), ("config-pin", [config, "0" * 64, manifest, MANIFEST]),
                       ("manifest-pin", [config, digest(config), manifest, "0" * 64])):
        result = sample(name, args, payload)
        need(result.returncode == 65 and not result.stdout, "invalid inputs accepted")
    result = sample("discover", settings, payload)
    need(result.returncode == 0, "discovery failed")
    replies = [json.loads(line) for line in result.stdout.splitlines()]
    print([(r.get("id"), list(r.get("result", {})), r.get("error", {}).get("code")) for r in replies])
    need([r.get("id") for r in replies] == [1, 2, 3, 4] and all(r["jsonrpc"] == "2.0" for r in replies),
         "response envelope")
    need(replies[0]["result"]["protocolVersion"] == version and replies[1]["result"] == {}, "negotiation")
    tools = replies[2]["result"]["tools"]
    names = [t["name"] for t in tools]
    catalog = json.loads((folder / "HIA_AGENT_NATIVE_TOOL_CATALOG.json").read_bytes())["tools"]
    need(names == [item["name"] for item in catalog] + ["request_history", "request_archive", "usage_stats"]
         and len(set(names)) == 15 and all(t["inputSchema"]["type"] == "object" for t in tools)
         and all(item == {k: tool[k] for k in item}
                 for item, tool in zip(catalog, tools[:12], strict=True)),
         "controller and service tool sets")
    need(isinstance(replies[3]["result"]["resources"], list), "resource list")
    again = sample("restart", settings, payload)
    need(again.returncode == 0 and again.stdout == result.stdout, "restart drift")
    calls = payload + b"".join(request("tools/call", i+5, name=tool, arguments={})
                               for i, tool in enumerate(names[-3:]))
    prior = None
    for case in ("readbacks", "reopen"):
        response = sample(case, settings, calls)
        lines = [json.loads(v) for v in response.stdout.splitlines()]
        need(response.returncode == 0 and lines[:4] == replies and [v["id"] for v in lines[4:]] == [5, 6, 7]
             and all("result" in v and not v["result"].get("isError", False)
                     for v in lines[4:]), "local tools")
        history, archive, usage = [json.loads(v["result"]["content"][0]["text"]) for v in lines[4:]]
        need(history["requests"] == archive["requests"] == [] and history["history_is_live"] is True
             and archive["total"] == 0 and archive["contains_parameters_or_output"] is False
             and usage["schema"] == "hepta-private-usage-v1" and usage["tool_counts"] == {}
             and all(usage[k] == 0 for k in ("active", "completed", "failed", "unknown", "total_requests")),
             "empty local state")
        need(prior is None or prior == response.stdout, "changed readbacks")
        prior = response.stdout
    need(digest(config) == settings[1] and digest(manifest) == MANIFEST and sha(service) == digest(exe)
         and all(digest(folder / k) == v for k, v in pins.items()), "input drift")
    print("DISCOVERY_PASS", flush=True)
    (work / "result.json").write_bytes(encode({"controller_manifest": MANIFEST, "service": sha(service),
        "admission_sha256": expected, "catalog": CATALOG, "driver": digest(Path(__file__)),
        "observations": rcpt, "tools": [t["name"] for t in tools], "version": version}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "build", "admission", "controller", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    parser.add_argument("--admission-sha256", required=True)
    args = parser.parse_args()
    replay(args.root, args.build, args.admission, args.admission_sha256, args.controller, args.output)
