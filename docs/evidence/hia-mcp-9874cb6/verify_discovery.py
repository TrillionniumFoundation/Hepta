"""Check original process receipts for a configured Worker discovery.

Input is private. Output omits host names, paths, job IDs and artifact handles.
The check does not assert binary provenance, a controller restart or activation.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re


def require(flag, message):
    if not flag:
        raise ValueError(message)


def unique(pairs):
    row = dict(pairs)
    require(len(pairs) == len(row), "duplicate JSON field")
    return row


def decode(data):
    return json.loads(data, object_pairs_hook=unique)


def digest(raw):
    return sha256(raw).hexdigest()


def encode(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode()


def check_job(row, host, profile, catalog):
    ack, status, args = row["accepted"], row["status"], row["arguments"]
    op = ack["operation"]
    require(ack["status"] == "accepted" and op["host"] == host
            and op["job_id"] == status["job_id"] and op["job_id"], "job identity")
    require(ack["contract_version"] == "hepta.hia.agent-native.v1", "acceptance contract")
    require(status["state"] == "succeeded" and type(status["exit_code"]) is int
            and status["exit_code"] == 0 and status["terminal_publication_confirmed"] is True
            and status["output_complete"] is True and status["output_durable"] is True
            and status["timed_out"] is False and status["cancelled"] is False, "terminal status")
    raw = row["log"].encode()
    for channel, size in (("stdout", len(raw)), ("stderr", 0)):
        require(status["log_synced"][channel] is True
                and status["log_errors"][channel] is None
                and status["log_truncated"][channel] is False
                and status["log_bytes"][channel] == {"seen": size, "stored": size}, "log integrity")
    worker = decode(raw)
    require(worker["schema"] == "hia-agent-worker-report-v1" and worker["complete"] is True
            and worker["tool"] == "hia_read" and worker["profile_sha256"] == profile
            and worker["catalog_sha256"] == catalog, "worker binding")
    req = dict(schema="hia-agent-worker-request-v1", tool="hia_read", arguments=args,
               profile_sha256=profile, catalog_sha256=catalog)
    request = digest(encode(req))
    require(request == op["request_sha256"] == worker["request_sha256"]
            and ack["request_id"] == "hia_" + request, "request binding")
    response = worker["response"]
    require(response["status"] == "completed"
            and response["contract_version"] == ack["contract_version"], "domain status")
    result = response["result"]
    require(result["artifact"] == args["artifact"] and result["encoding"] == "utf8"
            and args["catalog_sha256"] == catalog, "artifact binding")
    data = result["content"].encode()
    require(type(args["max_bytes"]) is int and 0 < len(data) <= args["max_bytes"] <= 65536,
            "page length")
    return data, result["next_cursor"], worker, digest(raw)


def verify(capture, expected_catalog):
    discovery = capture["description"]
    require(discovery["contract_version"] == "hepta.hia.agent-native.v1"
            and discovery["status"] == "completed", "discovery")
    service = discovery["result"]
    catalog = digest(expected_catalog)
    require(catalog == service["catalog_sha256"], "reference catalog")
    manifest, tool_catalog = service["resources"]
    require(manifest == service["manifest"] and tool_catalog["sha256"] == catalog
            and service["next_cursor"] is None, "resource list")
    rows, config = capture["jobs"], capture["config"]
    require(len(rows) >= 2 and config["registered_contract"] == "default"
            and config["selected_profiles"]["native_helpers"] is True
            and config["selected_profiles"]["selfhost_compiler"] is False, "configured profile")
    profile = decode(rows[0]["log"])["profile_sha256"]
    require(re.fullmatch("[0-9a-f]{64}", profile), "profile ID")
    jobs, cursors, hashes = set(), set(), []
    data, next_cursor = bytearray(), None
    for i, row in enumerate(rows):
        identity = row["status"]["job_id"]
        require(identity not in jobs, "duplicate job")
        jobs.add(identity)
        args = row["arguments"]
        require(args["artifact"] == (manifest if i == 0 else tool_catalog), "resource substitution")
        if i < 2:
            require("cursor" not in args, "initial cursor")
        else:
            require(next_cursor and args["cursor"] == next_cursor
                    and next_cursor not in cursors, "cursor chain")
            cursors.add(next_cursor)
        page, next_cursor, worker, log_digest = check_job(row, config["host"], profile, catalog)
        hashes.append(log_digest)
        if i == 0:
            require(next_cursor is None and digest(page) == manifest["sha256"], "manifest digest")
            observed = decode(page)
            require(observed["catalog_sha256"] == catalog
                    and observed["resources"]["tool_catalog"] == tool_catalog, "manifest catalog")
            pins = observed["installation"]
            require(set(pins) == {"backend_sha256", "catalog_sha256", "native_helpers_sha256",
                                  "worker_sha256"}, "missing installation pins")
        else:
            data.extend(page)
        require(all(re.fullmatch("[0-9a-f]{64}", pin) and worker[k] == pin
                    for k, pin in pins.items()), "installation drift")
    require(next_cursor is None and data == expected_catalog, "incomplete or different catalog")
    tools = sorted(t["name"] for t in decode(data)["tools"])
    visible = capture["controller_tools"]
    require(len(set(tools)) == len(tools) and visible == sorted(set(visible)), "tool list")
    return dict(scope="configured-default-worker-discovery-only", profile_sha256=profile,
                installation=pins, manifest_sha256=manifest["sha256"], catalog_bytes=len(data),
                tool_count=len(tools), connector_tool_count=len(visible),
                catalog_only=sorted(set(tools) - set(visible)),
                connector_only=sorted(set(visible) - set(tools)),
                successful_worker_jobs=len(jobs), catalog_pages=len(rows)-1,
                ordered_log_sha256=hashes, selfhost_compiler_selected=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("catalog", type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(decode(args.capture.read_bytes()), args.catalog.read_bytes()),
                     sort_keys=True, indent=2))
