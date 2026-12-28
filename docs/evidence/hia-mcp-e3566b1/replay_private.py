"""Observe successful, retained private v2 campaign after a controller restart."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def encode(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode()


def digest(b):
    return sha256(b).hexdigest()


def rpc(client, name, args):
    r = client.rpc("tools/call", {"name": name, "arguments": args})
    require(not r.get("isError"), "owner call failed")
    if isinstance(r.get("structuredContent"), dict):
        return r["structuredContent"]
    return json.loads(next(x["text"] for x in r["content"] if x["type"] == "text"))


def report_for(client, identity):
    status = rpc(client, "process_status", identity)
    require(status.get("job_id") == identity["job_id"] and status["state"] == "succeeded"
            and type(status["exit_code"]) is int and status["exit_code"] == 0
            and status["terminal_publication_confirmed"] is True and status["output_durable"] is True
            and status["output_complete"] is True and status["log_bytes"]["stderr"]["seen"] == 0
            and not status["timed_out"] and not status["cancelled"], "unfinished worker")
    size = status["log_bytes"]["stdout"]["stored"]
    require(0 < size <= 1048576 and status["log_bytes"]["stdout"]["seen"] == size,
            "missing or oversized report")
    data = bytearray()
    while len(data) < size:
        page = rpc(client, "process_read", dict(identity, stdout_offset=len(data), limit=16384))
        stream = page["stdout"]
        require(page["job_id"] == identity["job_id"] and stream["offset"] == len(data),
                "wrong job or offset")
        payload = bytes.fromhex(stream["bytes_hex"])
        require(0 < len(payload) <= 16384, "page size")
        data.extend(payload)
        require(stream["next_offset"] == len(data) and stream["size"] == size
                and stream["eof"] == (len(data) == size), "incomplete page")
    require(len(data) == size, "bad assembled length")
    return data


def main():
    a = argparse.ArgumentParser(description=__doc__)
    for name in ("client", "binary", "config", "trial", "output"):
        a.add_argument("--" + name, type=Path, required=True)
    for name in ("binary", "config", "transport", "trial"):
        a.add_argument("--" + name + "-sha256", required=True)
    args = a.parse_args()
    for path, pin in ((args.binary, args.binary_sha256), (args.config, args.config_sha256),
                      (args.trial, args.trial_sha256),
                      (args.client / "tools/hia_agent_native_transport.py", args.transport_sha256)):
        require(digest(path.read_bytes()) == pin, "changed input")
    trial = json.loads(args.trial.read_bytes())
    config = json.loads(args.config.read_bytes())
    require(trial["status"] == "passed" and trial["mode"] == "actual_hepta_runtime_stdio_mcp"
            and trial["scenario"]["source_format"] == "hia-asm.v2", "not a completed v2 trial")
    profile = config["hia_worker"]
    owners = Path(config["state_dir"]) / "jobs"

    def inventory():
        return {p.name: digest(p.read_bytes()) for p in owners.glob("*.json")}

    before = inventory()
    require(before, "empty inventory")
    by_key = {}
    for f in before:
        owner = json.loads((owners / f).read_bytes())
        key = owner["idempotency_key"]
        require(key not in by_key, "duplicate job key")
        by_key[key] = owner
    sys.path.insert(0, str(args.client / "tools"))
    from hia_agent_native_transport import MCPStdio
    command = [str(args.binary), "mcp", "--runtime-config", str(args.config)]
    selected = []
    for tool in ("hia_artifact", "hia_candidate", "hia_adopt", "hia_rollback", "hia_slot_status"):
        selected.append(next(row for row in trial["calls"] if row["tool"] == tool
                             and row["response"]["status"] == "completed"))
    observed = []
    mcp = MCPStdio(command)
    try:
        listing = mcp.list_tools()
        require(listing == trial["tools_list"], "catalog drift")
        for row in selected:
            tool, body = row["tool"], row["arguments"]
            key = "hia-agent-" + digest(encode({"tool": tool, "key": body["request_key"]}))
            owner = by_key[key]
            require(owner["host"] == profile["host"], "host drift")
            require(mcp.call(tool, body) == row["response"], "replay drift")
            require(before == inventory(), "owner inventory changed")
            raw = report_for(mcp, {"host": owner["host"], "job_id": owner["id"]})
            wr = json.loads(raw)
            req = dict(schema="hia-agent-worker-request-v1", tool=tool, arguments=body,
                       profile_sha256=digest(encode(profile)), catalog_sha256=profile["catalog_sha256"])
            require(wr["schema"] == "hia-agent-worker-report-v1" and wr["complete"] is True
                    and wr["tool"] == tool and wr["response"] == row["response"]
                    and wr["request_sha256"] == digest(encode(req))
                    and wr["profile_sha256"] == req["profile_sha256"]
                    and all(wr.get(k) == profile[k] for k in ("worker_sha256", "backend_sha256",
                                                               "catalog_sha256")),
                    "retained receipt diverged")
            observed.append({"tool": tool, "report_sha256": digest(raw)})
    finally:
        mcp.close()
    require(mcp.process.returncode == 0 and inventory() == before, "restart or inventory")
    result = {"scripted_v2_tool_count": len(trial["tool_names_observed"]),
              "scripted_v2_calls": trial["tool_call_count"], "unchanged_owner_count": len(before),
              "replayed": observed, "catalog_sha256": trial["catalog_sha256"],
              "controller_sha256": args.binary_sha256, "trial_sha256": args.trial_sha256,
              "config_sha256": args.config_sha256, "production": False}
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, sort_keys=True, indent=2)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
