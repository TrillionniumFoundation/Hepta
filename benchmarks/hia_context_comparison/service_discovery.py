"""Test local MCP discovery on the package accepted by package_admission_check.

The three local service queries use new private state. No remote host is
configured for real use and no job dispatch is requested.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(data):
    return sha256(data).hexdigest()


def wire(doc):
    return json.dumps(doc, sort_keys=True, separators=(",", ":"), allow_nan=False).encode() + b"\n"


def captured(path, expected):
    raw = path.read_bytes()
    require(digest(raw) == expected, "file mismatch: " + path.name)
    return raw


def save(path, raw, mode=0o600):
    with path.open("xb") as out:
        out.write(raw)
    path.chmod(mode)
    require(path.read_bytes() == raw, "file changed")


def main():
    os.umask(0o077)
    root = Path.cwd().resolve()
    base, admission, pin, fixture, fixture_pin, folder = sys.argv[1:]
    base, admission, fixture = [Path(x).resolve(strict=True) for x in (base, admission, fixture)]
    output = Path(folder).resolve()
    require(sys.flags.isolated and sys.dont_write_bytecode and all(
        x != output and x not in output.parents for x in (root, base, fixture, admission.parent)),
        "isolated external directory required")
    facts = json.loads(captured(admission, pin))
    initial = facts.get("admission_source") == "original_packer"
    origin = "original_packer" if initial else "independent_readmission"
    report = json.loads(captured(base / "package.json", facts["package_report_sha256"]))
    require(facts["status" if initial else "original_status"] == report["status"]
            == "CURRENT_MCP_THREE_NATIVE_ELFS_ASSEMBLED_UNEXECUTED"
            and facts["manifest_sha256"] == report["manifest_sha256"]
            and set(facts["products"]) == set(report["products"]) == {"bridge", "audit", "service"}
            and all(row["sha256"] == report["products"][name]["sha256"]
                    and row["file"] == report["products"][name]["file"]
                    for name, row in facts["products"].items())
            and facts["all_62_complete_sources_admitted"] and facts["complete_native_call_count"] == 35
            and facts["hepta"] == "cb9167f7ccb31016b0b93e3b73fe09821dc56a27"
            and subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip() == facts["hepta"]
            and not subprocess.check_output(["git", "status", "--porcelain"]), "package binding")
    output.mkdir(mode=0o700, exist_ok=False)
    controls = json.loads(captured(fixture / "fixture.json", fixture_pin))
    controller = fixture / "controller"
    manifest = controller / "hia-controller.json"
    require(json.loads(captured(manifest, controls["manifest_sha256"]))["files"]
            == controls["images"] and len(controls["images"]) == 19, "controller roles")
    for name, value in controls["images"].items():
        require(Path(name).name == name, "simple controller role")
        captured(controller / name, value)
    cat = captured(root / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json",
                   controls["images"]["HIA_AGENT_NATIVE_TOOL_CATALOG.json"])
    expected = {t["name"]: t for t in json.loads(cat)["tools"]}
    local = json.loads(captured(fixture.parent / "worker-m31/report.json",
                                controls["worker_report_sha256"]))["installation"]
    require(local["catalog_sha256"] == digest(cat), "Worker catalog")
    service = facts["products"]["service"]
    require(service["file"] == "hia-mcp-service", "service file")
    data = captured(base / service["file"], service["sha256"])
    exe = output / service["file"]
    save(exe, data, 0o500)
    state = output / "state"
    state.mkdir(mode=0o700)
    host = {"ssh_target": "ssh://unused@127.0.0.1:1", "platform": "linux", "execution_mode": "isolated",
            "remote_state_dir": str(output / "unused"), "allow_execute": True, "allow_write": True,
            "allow_job_network": False, "allow_detached_fallback": False, "allow_pty": False,
            "allowed_cwd_prefixes": [str(root)], "allowed_read_path_prefixes": [
                str(root), str(Path(sys.executable).parent), str(output)],
            "allowed_write_path_prefixes": [str(output)]}
    selected = {"host": "unused", "working_directory": str(root), "state_root": str(output / "worker"),
                "python_executable": sys.executable, "artifact_roots": [],
                **{k: local[k] for k in ("worker_sha256", "backend_sha256", "catalog_sha256")}}
    config = wire({"state_dir": str(state), "hosts": {"unused": host}, "hia_worker": selected})
    cfg = output / "discovery.json"
    save(cfg, config)
    requests = [{"jsonrpc": "2.0", "id": 1, "method": "initialize",
                 "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                            "clientInfo": {"name": "hia-discovery", "version": "1.0"}}},
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 2, "method": "ping", "params": {}},
                {"jsonrpc": "2.0", "id": 3, "method": "tools/list", "params": {}}]
    queries = ["usage_stats", "request_history", "request_archive"]
    catalog_requests = list(requests)
    for idx, name in enumerate(queries, 4):
        requests.append({"jsonrpc": "2.0", "id": idx, "method": "tools/call",
                         "params": {"name": name, "arguments": {}}})
    source = b"".join(wire(row) for row in requests)
    from jsonschema import Draft202012Validator
    refusals = sorted(expected)
    for idx, name in enumerate(refusals, 7):
        require(not Draft202012Validator(expected[name]["inputSchema"]).is_valid({}), "invalid input")
        catalog_requests.append({"jsonrpc": "2.0", "id": idx, "method": "tools/call",
                                 "params": {"name": name, "arguments": {}}})
    invalid = b"".join(wire(row) for row in catalog_requests)
    results = []
    for label in ("reject-wrong-config-pin", "first", "restart", "missing-arguments"):
        malformed = label == "missing-arguments"
        negative = label.startswith("reject-")
        config_pin = digest(config) if not negative else "0" * 64
        argv = [str(exe), str(cfg), config_pin, str(manifest), controls["manifest_sha256"]]
        trace = output / (label + ".trace")
        result = subprocess.run(["/usr/bin/strace", "-f", "-qq", "-e",
                                 "trace=%network,execve,execveat,openat,openat2,exit,exit_group",
                                 "-o", str(trace), *argv], env={"PATH": "", "HOME": str(output)},
                                input=invalid if malformed else source, cwd=output, capture_output=True, timeout=30)
        save(output / (label + ".stdout"), result.stdout)
        save(output / (label + ".stderr"), result.stderr)
        calls = trace.read_text()
        print(label, result.returncode, len(result.stdout), len(result.stderr), flush=True)
        audit_count = 0 if negative else 1
        pairs = 0 if negative else (1 if malformed else 3)
        require(len(re.findall(r"\bexecve\(", calls)) == 1
                and len(re.findall(r"\bexecveat\(", calls)) == audit_count
                and len(re.findall(r'\bexecveat\(\d+, "", \["hia-mcp-request-audit"\],'
                                   r' .*?AT_EMPTY_PATH\)\s*=\s*0', calls)) == audit_count
                and calls.count("socketpair(") == pairs
                and calls.count("socketpair(AF_UNIX, SOCK_SEQPACKET") == pairs
                and not re.search(r"\b(?:socket|connect|bind|listen|accept|accept4)\(|AF_INET", calls),
                "unexpected launch or network access")
        row = {"test": label, "exit": result.returncode, "stdout_sha256": digest(result.stdout),
               "stderr_bytes": len(result.stderr), "trace_sha256": digest(trace.read_bytes()),
               "audit_execs": audit_count, "local_socket_pairs": pairs,
               "external_connections": False}
        results.append(row)
        if negative:
            require(result.returncode == 65 and not result.stdout and not result.stderr, "pin refusal")
            continue
        require(result.returncode == 0 and not result.stderr, "service discovery failed")
        replies = [json.loads(line) for line in result.stdout.splitlines()]
        if malformed:
            by_id = {r["id"]: r for r in replies}
            require(len(replies) == len(by_id) == 15 and set(by_id) == {1, 2, 3, *range(7, 19)},
                    "unique JSON-RPC IDs")
            require([by_id[i] for i in (1, 2, 3)] == discovery, "catalog changed")
            for i, name in enumerate(refusals, 7):
                reply = by_id[i]
                error = reply["error"]
                require(reply["jsonrpc"] == "2.0" and "result" not in reply
                        and error["code"] == -32602 and "required field is absent" in error["message"], name)
            row["refusals"] = refusals
            row["code"] = -32602
            continue
        discovery = replies[:3]
        require([r.get("id") for r in replies] == [1, 2, 3, 4, 5, 6] and all(
            r.get("jsonrpc") == "2.0" and "result" in r and "error" not in r for r in replies),
            "protocol responses")
        protocol = replies[0]["result"]["protocolVersion"]
        require(protocol == "2025-06-18" and replies[1]["result"] == {}, "negotiation or ping")
        listed = replies[2]["result"]["tools"]
        entries = {t["name"]: t for t in listed}
        require(len(listed) == len(entries) and set(expected) <= set(entries), "tool names")
        for name, tool in expected.items():
            require(all(entries[name].get(k) == tool[k] for k in ("inputSchema", "outputSchema")),
                    "schema drift: " + name)
        require(len(expected) == 12 and set(entries) == set(expected).union(queries), "extra tools")
        for name, reply in zip(queries, replies[3:], strict=True):
            answer = reply["result"]
            require(answer.get("isError") is False and len(answer["content"]) == 1
                    and answer["content"][0]["type"] == "text", name)
            record = json.loads(answer["content"][0]["text"])
            if name == "usage_stats":
                require(record["total_requests"] == 0 and record["tool_counts"] == {}, name)
            else:
                require(record["requests"] == [] and record["next_after_id"] is None, name)
            if name == "request_archive":
                require(record["total"] == 0 and not record["contains_parameters_or_output"], name)
        row["discovery_sha256"] = digest(b"".join(result.stdout.splitlines(keepends=True)[:3]))
        row["local_queries"] = queries
        row.update({"version": protocol, "tools": sorted(entries), "matching_hia_schemas": len(expected)})
    require(results[1]["stdout_sha256"] == results[2]["stdout_sha256"], "restart output changed")
    for name, value in controls["images"].items():
        captured(controller / name, value)
    captured(exe, service["sha256"])
    captured(manifest, controls["manifest_sha256"])
    captured(cfg, digest(config))
    summary = {"hepta": facts["hepta"], "driver_sha256": digest(Path(__file__).read_bytes()),
               "admission_source": origin, "package_admission_sha256": pin, "controller_fixture_sha256": fixture_pin,
               "service_sha256": digest(data), "catalog_sha256": digest(cat),
               "requests_sha256": digest(source), "invalid_requests_sha256": digest(invalid),
                "cases": results, "jobs_dispatched": 0,
               "local_tool_calls": 2 * len(queries), "hia_refusal_calls": len(refusals), "valid_hia_tool_calls": 0, "ssh_exercised": False, "production_activated": False,
               "full_cold_qualification_passed": False}
    receipt = output / "discovery-result.json"
    save(receipt, json.dumps(summary, indent=2, sort_keys=True).encode() + b"\n")
    print("discovery", results[1]["matching_hia_schemas"], digest(receipt.read_bytes()))


if __name__ == "__main__":
    main()
