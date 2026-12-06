"""Read actual parent owners and witnessed C2 exits; never infer their success.

All paths and whole-byte pins come from the one externally frozen input. The
input is operator-provided transport evidence, not a new signed authority.
The completed original common and fresh reports are independently re-read by
their original R3 consumers after these terminal checks.
"""
from __future__ import annotations

from loaded_agent_artifacts import pin, require, same, strict
from loaded_agent_io import HEPTA, RUNTIME, absolute
from loaded_agent_transport import FILES, descriptor, validate_transport

SOURCE = {"runtime": RUNTIME, "runtime_tree": "408d4743361fe42f22a296b9a19e25b1e7493c95",
          "hepta": HEPTA, "hepta_tree": "b1fc58ed414737109340bd1595a925f2dcdec637"}
CLEANUP = {"observed_echild": True, "remaining": [], "signals": [], "reaped": [], "error": None}


def content(value):
    return {name: value[name] for name in ("bytes", "sha256")}


def pinned(capture, item, maximum=64 << 20, *, empty=False):
    require(type(item) is dict and set(item) == {"path", "bytes", "sha256"},
            "parent transport input must have a complete closed pin")
    return capture.keep(absolute(item["path"]), maximum, expected=content(item), empty=empty)


def command_succeeded(row):
    require(type(row) is dict and row.get("passed") is True
            and type(row.get("returncode")) is int and row["returncode"] == 0
            and row.get("error") is None and row.get("timed_out") is False
            and row.get("log_limit") is False and row.get("cleanup_complete") is True
            and row.get("observed_echild") is True and row.get("leader_wait_completed") is True
            and row.get("original_process_group_absent") is True
            and row.get("unexpected_children_after_leader") is False,
            "original parent child has no complete successful custody terminal")


def witnessed_exit(exit_raw, witness, identity, stdout, stderr):
    value = strict(exit_raw)
    require(type(identity) is dict and set(identity) == {"job_id", "launch_nonce"}
            and all(type(item) is str and item for item in identity.values()),
            "original C2 job identity is required")
    require(type(value) is dict and all(value.get(key) == item for key, item in identity.items())
            and type(value.get("terminal_publication_protocol")) is int
            and value["terminal_publication_protocol"] == 1
            and type(value.get("exit_code")) is int and value["exit_code"] == 0
            and value.get("cancelled") is False and value.get("timed_out") is False
            and value.get("output_complete") is True and value.get("output_durable") is True,
            "original C2 supervisor is not a durable successful terminal")
    require(same(witness, {**identity, "terminal_publication_protocol": 1,
                          "exit_sha256": pin(exit_raw)["sha256"]}),
            "original C2 witness is not bound to this exact exit record")
    for label, raw in (("stdout", stdout), ("stderr", stderr)):
        require(same(value["log_bytes"][label], {"seen": len(raw), "stored": len(raw)})
                and value["log_errors"][label] is None and value["log_synced"][label] is True
                and value["log_truncated"][label] is False,
                "original complete supervisor output is missing, truncated or unsynced")
    return value


def validate_owner(role, owner, report_pin):
    require(role in ("common", "fresh") and type(owner) is dict
            and owner.get("passed") is True and owner.get("host") == "rog"
            and same(owner.get("source"), SOURCE) and same(owner.get("final_cleanup"), CLEANUP),
            "parent owner did not close its exact current-source operation")
    commands = owner.get("commands")
    require(type(commands) is list and len(commands) == 1, "parent owner command set changed")
    command_succeeded(commands[0])
    if role == "common":
        require(owner.get("schema") == "hia.audit.current-R2-D-original-common-installed-owner.v1"
                and owner.get("installation_qualified") is True
                and owner.get("original_inner_native_budgets_unchanged") is True
                and owner.get("original_consumers_revalidated_same_installation") is True
                and owner.get("source_artifact_and_control_receipts_unchanged") is True
                and type(owner.get("work_seconds")) is int and owner["work_seconds"] == 19800
                and type(owner.get("outer_seconds")) is int and owner["outer_seconds"] == 19820
                and type(owner.get("total_owner_wall_ns")) is int
                and 0 < owner["total_owner_wall_ns"] < 19800 * 1_000_000_000
                and type(owner.get("qualification_work_finished_monotonic_ns")) is int
                and type(owner.get("qualification_deadline_monotonic_ns")) is int
                and owner["qualification_work_finished_monotonic_ns"] < owner["qualification_deadline_monotonic_ns"],
                "original complete common owner did not pass within its unchanged budget")
        actual = owner["parent_acceptance"]
        phase = "original-common-installed-terminal"
    else:
        require(owner.get("schema") == "hia.audit.platform-fresh-agent-external-owner.v1"
                and owner.get("scope") == "SEPARATE_PLATFORM_FUNCTIONAL_AGENT_EXERCISE"
                and owner.get("same_qualified_parent_and_physical_sources_unchanged") is True
                and type(owner.get("work_seconds")) is int and owner["work_seconds"] == 2100
                and type(owner.get("outer_seconds")) is int and owner["outer_seconds"] == 2120
                and type(owner.get("wall_seconds")) in (int, float)
                and 0 < owner["wall_seconds"] < 2100
                and owner.get("original_model_wall_seconds") == 1800
                and owner.get("original_maximum_tool_calls") == 192
                and owner.get("original_cold_reexecution_seconds") == 180,
                "platform fresh Agent owner is incomplete or exceeded its original bounds")
        actual = owner["external_observer_result"]
        phase = "platform-fresh-agent-terminal"
    require(actual["path"] == report_pin["path"] and same(content(actual), content(report_pin)),
            "parent owner names a different actual report")
    return phase


def admit_parent_terminals(capture, evidence, common_report_pin, fresh_report_pin):
    require(type(evidence) is dict and set(evidence) == {"common", "fresh"},
            "both original completed parent terminal bundles are required")
    result = {}
    for role, report_pin in (("common", common_report_pin), ("fresh", fresh_report_pin)):
        item = evidence[role]
        require(type(item) is dict and set(item) == FILES | {"owner", "owner_source", "identity", "exit",
                "witness", "stdout", "stderr"}, "parent terminal transport bundle is unbound")
        owner_raw = pinned(capture, item["owner"])
        owner = strict(owner_raw)
        phase = validate_owner(role, owner, report_pin)
        raw = {"owner": owner_raw, "owner_source": pinned(capture, item["owner_source"], 4 << 20)}
        for key in sorted(FILES):
            raw[key] = pinned(capture, item[key], 4 << 20, empty=key == "stdin")
        identities = {key: capture.rows[item[key]["path"]]["identity"]
                      for key in ("owner_source", "manifest", "stdin")}
        directory = descriptor(absolute(item["manifest"]["path"]).parent)
        exit_raw = pinned(capture, item["exit"], 1 << 20)
        witness = strict(pinned(capture, item["witness"], 1 << 20))
        stdout = pinned(capture, item["stdout"], empty=True)
        stderr = pinned(capture, item["stderr"], empty=True)
        terminal = witnessed_exit(exit_raw, witness, item["identity"], stdout, stderr)
        require(not stderr, "original parent supervisor stderr is not empty")
        events = [strict(line) for line in stdout.splitlines() if line.strip()]
        chain = validate_transport(role, item, raw, identities, directory, owner, events, phase)
        result[role] = {"transport": item, "owner": owner, "exit": terminal,
                        "c2_transport_chain": chain, "resource_after": chain["resource_after"],
                        "operator_attested_transport_not_vendor_signature": True}
    common_owner = result["common"]["owner"]
    fresh_owner = result["fresh"]["owner"]
    parent = fresh_owner["original_complete_common_owner"]
    require(same(parent["report"], content(evidence["common"]["owner"]))
            and same(parent["source"], content(evidence["common"]["owner_source"]))
            and same(parent["parent"], content(common_report_pin)),
            "fresh owner did not consume this exact complete common gate")
    require(same(common_owner["source_after"], fresh_owner["source_before"]),
            "fresh owner selected different completed current-source identities")
    return result
