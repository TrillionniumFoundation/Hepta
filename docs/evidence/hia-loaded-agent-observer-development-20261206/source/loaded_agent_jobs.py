"""Authenticate new read jobs before observation or owned cancellation.

The two hashes mirror exact R3 hia_provider::prepare_reference and
runtime::jobs::RequestBinding. No namespace difference grants stop authority.
Unknown jobs without an admitted original operation reply remain unknown.
"""
from __future__ import annotations

import re

from loaded_agent_artifacts import canonical, pin, require, same, strict
from loaded_agent_io import absolute


def read_job_binding(record, request_raw, stdin_raw, attempts, installation):
    request, worker = strict(request_raw), strict(stdin_raw)
    require(type(worker) is dict and set(worker) == {"schema", "tool", "arguments", "request_sha256",
                "profile_sha256", "catalog_sha256"}
            and worker["schema"] == "hia-agent-worker-request-v1" and worker["tool"] == "hia_read"
            and all(type(worker[key]) is str and re.fullmatch("[0-9a-f]{64}", worker[key])
                    for key in ("request_sha256", "profile_sha256", "catalog_sha256"))
            and worker["catalog_sha256"] == installation["catalog_sha256"]
            and stdin_raw == canonical(worker) + b"\n",
            "new job is not an exact original read-only Worker request")
    digest = pin(canonical({key: value for key, value in worker.items() if key != "request_sha256"}))["sha256"]
    require(worker["request_sha256"] == digest, "new read job changed its original Worker input digest")
    key = "hia-agent-" + pin(canonical({"tool": "hia_read", "readonly_request_sha256": digest}))["sha256"]
    require(record["idempotency_key"] == key,
            "new read job is not the original content-addressed read operation")
    matches = [(index, row) for index, row in enumerate(attempts)
               if row.get("tool") == "hia_read" and same(row.get("arguments"), worker["arguments"])]
    require(matches, "new job did not originate from any actual readonly extractor request")
    expected_query = {"job_id": record["id"], "job_dir": record["remote_job_dir"],
                      "unit": record["unit"], "request_digest": record["request_digest"]}
    require(type(request) is dict and all(same(request.get(key), value) for key, value in expected_query.items())
            and request.get("request_fingerprint") == record["request_digest"]
            and all(same(request.get(key), record[key]) for key in ("executable", "args", "cwd"))
            and request.get("stdin_path") == str(absolute(record["remote_job_dir"]) / "stdin.bin"),
            "new read job request is not the retained original local/remote identity")
    expected_env = {"LC_ALL": "C.UTF-8",
                    "HIA_TRANSPORT_ARGUMENTS_SHA256": pin(canonical(worker["arguments"]))["sha256"]}
    require(same(request.get("env"), expected_env)
            and same(record.get("env_keys"), sorted(expected_env)),
            "new read job changed the original complete transport arguments/environment binding")
    fields = ("args", "cpu_quota_percent", "cwd", "env", "executable", "memory_max_bytes", "nice", "timeout_seconds")
    binding = {key: request[key] for key in fields}
    binding.update(host=record["host"], stdin=stdin_raw.decode("utf-8"))
    require(pin(canonical(binding))["sha256"] == record["request_digest"],
            "new read job's full original ProcessStart input digest changed")
    replies = []
    for index, attempt in matches:
        for response in attempt["responses"]:
            operation = response.get("operation")
            if response.get("status") not in ("accepted", "unknown"):
                continue
            require(type(operation) is dict
                    and set(operation) == {"host", "job_id", "request_sha256", "report_artifact"}
                    and operation["host"] == record["host"] and operation["job_id"] == record["id"]
                    and operation["request_sha256"] == digest,
                    "actual read reply named a different original native operation")
            replies.append({"attempt": index, "operation": operation})
    return {"tool": "hia_read", "job_id": record["id"], "worker_request_sha256": digest,
        "worker_profile_sha256": worker["profile_sha256"], "catalog_sha256": worker["catalog_sha256"],
        "full_process_request_sha256": record["request_digest"], "stdin": pin(stdin_raw),
        "idempotency_key": key, "matching_attempts": [index for index, _ in matches],
        "original_operation_replies": replies, "cancel_authorized_by_original_reply": bool(replies),
        "namespace_difference_alone_grants_cancellation": False}


def read_report_binding(raw, authority, attempts, installation):
    value = strict(raw)
    require(type(value) is dict and set(value) == {"schema", "complete", "tool", "request_sha256", "profile_sha256",
                "catalog_sha256", "worker_sha256", "backend_sha256", "native_helpers_sha256", "response"}
            and value["schema"] == "hia-agent-worker-report-v1" and value["complete"] is True
            and value["tool"] == "hia_read"
            and value["request_sha256"] == authority["worker_request_sha256"]
            and value["profile_sha256"] == authority["worker_profile_sha256"]
            and all(value.get(key) == installation[key] for key in
                    ("catalog_sha256", "worker_sha256", "backend_sha256", "native_helpers_sha256")),
            "completed read job did not report its exact original request and installed Worker")
    response = value["response"]
    require(type(response) is dict and response.get("status") == "completed"
            and any(same(response, observed) for index in authority["matching_attempts"]
                    for observed in attempts[index]["responses"]),
            "completed native read report was not the actual readonly extractor response")
    return {"report": pin(raw), "exact_actual_reply_matched": True}
