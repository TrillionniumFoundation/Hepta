"""Explicit private discovery for a fully re-admitted current MCP package.

Only the historical stdio discovery/restart and three local read-only tools
are exercised. No HIA Worker tool, adoption, deployment or remote job is issued.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
_name = "_hia_mcp_current_readmission_v1"
_path = HERE / "readmit_current.py"
if _name not in sys.modules:
    _spec = importlib.util.spec_from_file_location(_name, _path)
    _module = importlib.util.module_from_spec(_spec)
    sys.modules[_name] = _module
    _spec.loader.exec_module(_module)
r = sys.modules[_name]
if Path(r.__file__).resolve() != _path:
    raise ValueError("current readmission import origin differs")
c = r.c
need, sha, encode = c.require, c.digest, c.canonical


def digest(path):
    return c.capture_file(path, maximum=64 << 20).sha256


def capture_qualifier_sources():
    """Bind these new entrypoints separately from the source being admitted."""
    paths = {
        "discovery": Path(__file__).resolve(),
        "readmission": Path(r.__file__).resolve(),
        "contract": Path(c.__file__).resolve(),
    }
    return {name: c.capture_file(path, maximum=1 << 20, keep=False)
            for name, path in paths.items()}


def recheck_qualifier_sources(captures):
    for item in captures.values():
        item.recheck()


@dataclass
class Controller:
    folder: Path
    package_id: str
    directory: dict
    manifest: object
    catalog: object
    files: tuple

    def recheck(self):
        need(c.directory_identity(self.folder.stat()) == self.directory, "controller directory custody changed")
        for item in (self.manifest, self.catalog, *self.files):
            item.recheck()


def controller_binding(folder, package_id, manifest_sha, catalog_sha, source):
    need(c.hex_digest(package_id) and c.hex_digest(manifest_sha) and c.hex_digest(catalog_sha),
         "explicit complete controller package/manifest/catalog pins required")
    folder = c.original_path(folder, directory=True)
    need(folder.name == package_id, "original explicit controller package directory required")
    manifest = c.pinned_file(folder / "hia-controller.json", manifest_sha, 4 << 20)
    catalog = c.pinned_file(folder / "HIA_AGENT_NATIVE_TOOL_CATALOG.json", catalog_sha, 1 << 20)
    current_catalog = source.entries.get("docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json")
    need(current_catalog is not None and current_catalog["sha256"] == catalog_sha,
         "controller catalog does not match the full current source")
    doc = c.document(manifest.raw)
    pins = doc.get("files") if type(doc) is dict else None
    need(type(pins) is dict and len(pins) == 19, "original complete 19-file controller manifest required")
    files = []
    for name, expected in sorted(pins.items()):
        need(type(name) is str and c.hex_digest(expected), "explicit controller member/digest required")
        relative = PurePosixPath(name)
        need(not relative.is_absolute() and relative.as_posix() == name
             and all(part not in ("", ".", "..") for part in relative.parts),
             "controller member escapes original directory")
        files.append(c.pinned_file(folder / name, expected, 64 << 20))
    need({"hia-job-entry", "hia-job-submit", "hia-job-observation", "hia-job-cancel", "hia-job-launch"}
         <= set(pins), "original private controller roles are not all pinned")
    value = Controller(folder, package_id, c.directory_identity(folder.stat()), manifest, catalog, tuple(files))
    value.recheck()
    return value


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
        target = controller.folder / ("hia-job-" + suffix)
        jobs[name] = {"executable": str(target), "sha256": digest(target)}
    python = str(Path(sys.executable).resolve())
    host = {"platform": "linux", "execution_mode": "isolated", "ssh_target": "127.0.0.1",
            "remote_state_dir": str(base), "allow_execute": True, "allow_write": True,
            "allow_job_network": False, "allow_detached_fallback": False, "allow_pty": False,
            "allowed_cwd_prefixes": [str(root)], "native_jobs": jobs,
            "allowed_read_path_prefixes": [str(root), str(work), str(controller.folder), str(Path(python).parent)],
            "allowed_write_path_prefixes": [str(work)]}
    profile = {"host": "loopback", "python_executable": python, "working_directory": str(root),
               "state_root": str(state), "artifact_roots": [], "catalog_sha256": controller.catalog.sha256,
               "worker_sha256": digest(root / "hepta/hia_agent_worker.py"),
               "backend_sha256": digest(root / "hepta/hia_program_native.py"),
               "timeout_seconds": 120, "memory_max_bytes": 1073741824}
    config = work / "config.json"
    c.create_file(config, encode({"state_dir": str(service), "hia_worker": profile, "hosts": {"loopback": host}}))
    return config


def exercise(work, config, controller, exe, service, rcpt):
    """Original payloads, 55-second calls, trace observations and refusals."""
    manifest = controller.manifest.path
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
    settings = [config, digest(config), manifest, controller.manifest.sha256]
    for name, args in (("no-args", []), ("config-pin", [config, "0" * 64, manifest, controller.manifest.sha256]),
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
    catalog = json.loads(controller.catalog.raw)["tools"]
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
    need(digest(config) == settings[1] and digest(manifest) == controller.manifest.sha256
         and sha(service) == digest(exe), "input drift")
    controller.recheck()
    print("CURRENT_SOURCE_DISCOVERY_PASS", flush=True)
    return {"observations": rcpt, "tools": [t["name"] for t in tools], "version": version}


def replay(root, build, expected, admission, admission_sha, controller_path, package_id,
           controller_sha, catalog_sha, output, *, allow_private_local_discovery):
    need(allow_private_local_discovery is True, "explicit private local discovery selection required")
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,
         "python -I -B without optimization required")
    need(sys.platform == "linux" and os.uname().machine == "x86_64" and shutil.which("strace") is not None,
         "original Linux x86-64 strace discovery profile required")
    qualifier = capture_qualifier_sources()
    prepared = r.preflight(root, build, expected)
    admission = c.original_path(admission)
    controller = controller_binding(controller_path, package_id, controller_sha, catalog_sha, prepared.source)
    # The new output is not inserted into any closed original evidence inventory.
    work = c.fresh_directory(output, (*prepared.forbidden, admission.parent, controller.folder))
    validation = work / "readmission-check"
    validation.mkdir(mode=0o700)
    admitted = r.admit(prepared, validation)
    _doc, retained_admission = r.verify_receipt(admitted, admission, admission_sha)
    controller.recheck()
    config = private_config(prepared.source.root, work, controller)
    service = admitted.images["service"]
    exe = work / "hia-mcp-service"
    c.create_file(exe, service)
    exe.chmod(0o500)
    executable = c.capture_file(exe, maximum=64 << 20)
    frozen_config = c.capture_file(config, maximum=4 << 20)
    records = []
    result = {
        "schema": "hepta.audit.current-mcp-private-discovery.v1", "status": "HOLD",
        "expected": expected.record(), "admission_sha256": admission_sha,
        "qualifier_sources": {name: item.public() for name, item in qualifier.items()},
        "qualifier_scope": "These entrypoints are recorded separately; expected head/tree identify the admitted product source.",
        "controller_package_id": package_id, "controller_manifest_sha256": controller_sha,
        "catalog_sha256": catalog_sha, "service_sha256": c.digest(service),
        "read_only_local_tools": ["request_history", "request_archive", "usage_stats"],
        "HIA_Worker_tools_requested": False, "remote_jobs_requested": False,
        "adoption_or_deployment_requested": False, "per_sample_timeout_seconds": 55,
        "observations": records, "whole_Worker_lifecycle_qualified": False,
        "scope": "Explicit private stdio discovery/restart and empty-state local readbacks only.",
    }
    try:
        recheck_qualifier_sources(qualifier)
        observed = exercise(work, config, controller, exe, service, records)
        for item in (*retained_admission, frozen_config, executable):
            item.recheck()
        controller.recheck()
        admitted.recheck()
        recheck_qualifier_sources(qualifier)
        result.update(observed)
        result["status"] = "CURRENT_SOURCE_PRIVATE_DISCOVERY_PASS"
    except BaseException as error:
        result["error"] = {"type": type(error).__name__, "message": str(error)}
        result["cleanup_confirmed_on_failure"] = False
        # A timeout/transport failure is not a claim that no service or child ran.
        # The original tracer/stdio records and outer process owner remain authoritative.
        raise
    finally:
        c.create_file(work / "result.json", encode(result))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "build", "admission", "controller", "output"):
        parser.add_argument("--" + name, required=True, type=Path)
    c.add_expected_arguments(parser)
    parser.add_argument("--admission-sha256", required=True)
    parser.add_argument("--controller-package-id", required=True)
    parser.add_argument("--controller-manifest-sha256", required=True)
    parser.add_argument("--catalog-sha256", required=True)
    parser.add_argument("--allow-private-local-discovery", action="store_true", required=True)
    args = parser.parse_args()
    replay(args.root, args.build, c.expected_arguments(args), args.admission, args.admission_sha256,
           args.controller, args.controller_package_id, args.controller_manifest_sha256,
           args.catalog_sha256, args.output, allow_private_local_discovery=args.allow_private_local_discovery)


if __name__ == "__main__":
    main()
