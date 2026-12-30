"""Complete receipt relations for explicit, independently owned 3600/+3 stages."""
from __future__ import annotations
import os
from pathlib import Path
from tools import hia_current_release_source_view as sv
require = sv.require

def exact(value,keys,message):
    require(type(value) is dict and set(value) == set(keys),message)

def installation_owner_relation(returned,request_raw,receipt_raw,*,cwd,command,environment,paths,implementation):
    request,receipt = sv.document(request_raw),sv.document(receipt_raw)
    fields = {"schema","command","cwd","env","stdout_path","stderr_path","receipt_path",
              "parent_pid","started_ns","deadline_ns","qualification_seconds","cleanup_seconds",
              "implementation_sha256"}
    exact(request,fields,"complete installation process-owner request required")
    schema = "hepta.hia.current-installation-process-owner.v1"
    require(request["schema"] == schema and request["command"] == command and request["cwd"] == str(sv.canonical(cwd))
            and sv.same(request["env"],environment) and request["qualification_seconds"] == 3600
            and request["cleanup_seconds"] == 3 and request["implementation_sha256"] == implementation
            and all(request[k] == paths[k] for k in ("stdout_path","stderr_path","receipt_path")),
            "installation owner complete argv/environment/path/implementation/budget differs")
    require(type(request["parent_pid"]) is int and request["parent_pid"] == os.getpid()
            and type(request["started_ns"]) is int and request["started_ns"] > 0
            and request["deadline_ns"] == request["started_ns"]+3600_000_000_000,
            "installation owner actual parent or absolute deadline differs")
    require(type(receipt) is dict and type(returned) is dict
            and set(returned) == set(receipt)|{"supervisor_returncode","receipt_sha256"}
            and all(sv.same(returned[k],v) for k,v in receipt.items())
            and returned["receipt_sha256"] == sv.digest(receipt_raw),
            "entire persisted receipt differs from returned object")
    require(receipt["schema"] == schema and receipt["request_sha256"] == sv.digest(request_raw)
            and receipt["implementation_sha256"] == implementation
            and receipt["parent_pid"] == request["parent_pid"]
            and receipt["qualification_seconds"] == 3600 and receipt["cleanup_seconds"] == 3
            and type(receipt["supervisor_pid"]) is int and receipt["supervisor_pid"] > 0,
            "raw installation owner identity relation differs")
    return request,receipt

def require_completed_installation_owner(returned,receipt):
    require(returned["supervisor_returncode"] == 0 and receipt["status"] == "OWNED_PROCESS_COMPLETED"
            and receipt["returncode"] == 0 and receipt["timed_out"] is False
            and receipt["exit_observed_before_deadline"] is True
            and receipt["qualification_started"] is True and receipt["subreaper_enabled"] is True
            and receipt["event_overflow"] is False and receipt["interrupted_signals"] == []
            and "owner_error" not in receipt,
            {"installation_owner_not_successful":{"status":receipt.get("status"),
                "returncode":receipt.get("returncode"),"supervisor_returncode":returned["supervisor_returncode"],
                "timed_out":receipt.get("timed_out")}})
    closed = receipt["cleanup"]
    require(type(closed) is dict and closed["attempted"] is True and closed["complete"] is True
            and closed["observed_echild"] is True and closed["leader_reaped"] is True
            and closed["deadline_exceeded"] is False and closed["errors"] == []
            and closed["remaining_direct_children"] == []
            and type(closed["elapsed_ns"]) is int and 0 <= closed["elapsed_ns"] < 3_000_000_000,
            "complete original descendant cleanup/ECHILD relation differs")
    require(type(receipt["qualification_pid"]) is int and receipt["qualification_pid"] > 0,
            "actual installation qualification PID missing")
