"""Bind original C2 bytes to their sealed owner and two resource observations.

This reader never executes the request's Python or reconstructs a success record.
Pins are externally frozen operator evidence, not a vendor signature. Successful
parent qualification still requires the original report readers and C2 witness.
"""
from __future__ import annotations

import ast
import json
import os
from pathlib import Path
import stat

from loaded_agent_artifacts import pin, require, same, strict
from loaded_agent_io import FIELDS, absolute, metadata


FILES = {"submitted_request", "request", "resource_source", "launcher_source",
         "manifest", "stdin", "handoff", "resource_before", "resource_after"}
REQUEST_FIELDS = {"executable", "args", "cwd", "timeout_seconds", "cpu_quota_percent",
                  "memory_max_bytes", "nice", "unit", "execution_mode", "platform",
                  "allow_detached_fallback", "allow_job_network", "job_id", "job_dir",
                  "request_digest", "request_fingerprint"}
RESOURCE_FIELDS = {"scope", "qualification_granted", "pid", "supervisor_pid", "group",
                   "directory", "cpu_max", "memory_max", "values", "cgroup_procs",
                   "request", "launch_nonce", "request_digest", "observed_monotonic_ns"}
MANIFEST_FIELDS = {"schema", "scope", "python", "data_directory", "original_work_seconds",
                   "original_outer_seconds", "qualification_granted", "owner", "stdin_base64",
                   "decoded_bundle", "handoff_receipt", "prior_unknown_or_failure",
                   "data_preparation_receipt"}
HANDOFF_FIELDS = {"schema", "scope", "manifest", "source_data_directory", "source_files",
                  "owner_sealed_copy", "stdin_sealed_copy", "original_work_seconds",
                  "original_outer_seconds", "prior_unknown_or_failure", "data_preparation_receipt",
                  "started_monotonic_ns", "handoff_monotonic_ns", "elapsed_before_exec_ns",
                  "owner_gate_execution_confirmed", "qualification_granted"}


def descriptor(path):
    """Inspect the original sealed-input directory without following aliases."""
    path = absolute(str(path))
    flags = os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_DIRECTORY
    fd = os.open("/", flags)
    try:
        for part in path.parts[1:]:
            child = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = child
        before = metadata(os.fstat(fd))
        require(stat.S_ISDIR(before["st_mode"]) and before["st_uid"] == os.geteuid()
                and stat.S_IMODE(before["st_mode"]) == 0o500,
                "sealed input directory is not the original private read-only directory")
        require(sorted(os.listdir(fd)) == ["manifest.json", "owner.py", "stdin.base64"]
                and same(before, metadata(os.fstat(fd)))
                and same(before, metadata(path.lstat())) and path.resolve(strict=True) == path,
                "sealed input directory changed during original endpoint observation")
        return before
    finally:
        os.close(fd)


def configuration(raw):
    """Read the single literal CONFIG; do not evaluate or import request code."""
    tree = ast.parse(raw.decode("utf-8"), filename="original-resource-admission")
    assignments = [node for node in tree.body if isinstance(node, ast.Assign)
                   and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                   and node.targets[0].id == "CONFIG"]
    stores = [node for node in ast.walk(tree) if isinstance(node, ast.Name)
              and isinstance(node.ctx, ast.Store) and node.id == "CONFIG"]
    require(len(assignments) == len(stores) == 1, "resource CONFIG is not one literal assignment")
    value = ast.literal_eval(assignments[0].value)
    require(type(value) is dict and set(value) == {"job_id", "job_dir", "unit", "evidence_dir", "owner_argv"},
            "original resource CONFIG has different fields")
    return value


def request_digest(value):
    # Exactly the original C2 preparer/snapshot encoding, including its newline.
    intended = {key: item for key, item in value.items() if key not in
                ("launch_nonce", "terminal_publication_protocol", "default_cwd",
                 "request_digest", "request_fingerprint")}
    return pin((json.dumps(intended, sort_keys=True, separators=(",", ":"),
                           allow_nan=False) + "\n").encode("utf-8"))["sha256"]


def validate_request(role, refs, raw, identity):
    submitted, request = strict(raw["submitted_request"]), strict(raw["request"])
    require(role in ("common", "fresh"), "unknown parent role")
    work = 19800 if role == "common" else 2100
    require(type(submitted) is dict and set(submitted) == REQUEST_FIELDS
            and type(request) is dict and set(request) == REQUEST_FIELDS |
                {"default_cwd", "launch_nonce", "terminal_publication_protocol"},
            "original submitted and durable requests have different closed fields")
    require(same(submitted, {key: request[key] for key in REQUEST_FIELDS}),
            "durable C2 request differs from the originally submitted operation")
    require(type(identity) is dict and set(identity) == {"job_id", "launch_nonce"}
            and request["job_id"] == identity["job_id"]
            and request["launch_nonce"] == identity["launch_nonce"]
            and type(identity["job_id"]) is str and identity["job_id"]
            and all(c.isascii() and (c.isalnum() or c in "-_") for c in identity["job_id"])
            and type(identity["launch_nonce"]) is str and len(identity["launch_nonce"]) == 32
            and all(c in "0123456789abcdef" for c in identity["launch_nonce"])
            and type(request["terminal_publication_protocol"]) is int
            and request["terminal_publication_protocol"] == 1,
            "original durable C2 job identity is not the admitted endpoint")
    require(request["default_cwd"] == "/" or bool(absolute(request["default_cwd"])),
            "original launch default directory is ambiguous")
    expected = {"executable": "/usr/bin/python3.12", "cwd": None,
        "timeout_seconds": work + 20, "cpu_quota_percent": 400,
        "memory_max_bytes": 17179869184, "nice": 10, "unit": "hia-" + identity["job_id"],
        "execution_mode": "operator", "platform": "linux",
        "allow_detached_fallback": False, "allow_job_network": True}
    require(all(same(request.get(key), value) for key, value in expected.items()),
            "original C2 request changed its parent profile or exact resource limits")
    digest = request_digest(request)
    require(request["request_digest"] == request["request_fingerprint"] == digest,
            "original C2 request digest does not bind its full submitted content")
    require(same(request["args"], ["-I", "-B", "-c", raw["resource_source"].decode("utf-8")]),
            "original request did not execute the externally pinned resource owner")
    config = configuration(raw["resource_source"])
    require(all(config[key] == request[key] for key in ("job_id", "job_dir", "unit")),
            "original resource CONFIG names another C2 endpoint")
    job = absolute(request["job_dir"])
    require(job.name == identity["job_id"], "original job path does not name its issued identity")
    for key, leaf in (("request", "request.json"), ("exit", "exit.json"),
                      ("witness", "exit.witness.json"), ("stdout", "stdout.log"), ("stderr", "stderr.log")):
        require(absolute(refs[key]["path"]) == job / leaf,
                "original C2 record came from another job endpoint: " + key)
    resource_root = absolute(config["evidence_dir"])
    for key in ("resource_before", "resource_after"):
        require(absolute(refs[key]["path"]) == resource_root / (key.replace("_", "-") + ".json"),
                "resource observation came from another original endpoint")
    manifest_path = absolute(refs["manifest"]["path"])
    require(same(config["owner_argv"], [request["executable"], "-I", "-B", "-c",
        raw["launcher_source"].decode("utf-8"), str(manifest_path),
        pin(raw["manifest"])["sha256"], str(len(raw["manifest"]))]),
        "resource owner did not invoke the exact sealed launcher and manifest bytes")
    return request, config, work


def validate_handoff(refs, raw, identities, directory):
    manifest, handoff = strict(raw["manifest"]), strict(raw["handoff"])
    require(type(manifest) is dict and set(manifest) == MANIFEST_FIELDS
            and manifest["schema"] == "hia.audit.fd-bound-original-owner-input.v1"
            and manifest["scope"] == "DATA_ONLY_NO_QUALIFICATION"
            and manifest["qualification_granted"] is False
            and manifest["python"] == "/usr/bin/python3.12",
            "original sealed-input manifest is not the data-only closed profile")
    data_root = absolute(manifest["data_directory"])
    require(data_root.name == "sealed-input"
            and absolute(refs["manifest"]["path"]) == data_root / "manifest.json"
            and absolute(refs["owner_source"]["path"]) == data_root / "owner.py"
            and absolute(refs["stdin"]["path"]) == data_root / "stdin.base64"
            and absolute(refs["handoff"]["path"]) == data_root.parent / "transport-handoff/handoff.json"
            and manifest["handoff_receipt"] == refs["handoff"]["path"],
            "sealed-input paths do not bind the actual original owner endpoint")
    require(same(manifest["owner"], pin(raw["owner_source"]))
            and raw["stdin"] == b"" and same(manifest["stdin_base64"], pin(b""))
            and same(manifest["decoded_bundle"], pin(b"")),
            "sealed input names another original owner or nonempty transport stdin")
    require(type(handoff) is dict and set(handoff) == HANDOFF_FIELDS
            and handoff["schema"] == "hia.audit.fd-bound-owner-handoff-data-receipt.v1"
            and handoff["scope"] == "DATA_ONLY_NO_QUALIFICATION"
            and handoff["qualification_granted"] is False
            and handoff["owner_gate_execution_confirmed"] is False,
            "original handoff was not a data-only sealed-descriptor receipt")
    require(same(handoff["manifest"], {"path": refs["manifest"]["path"], **pin(raw["manifest"])}),
            "original handoff is not bound to the actual whole manifest bytes")
    for key in ("original_work_seconds", "original_outer_seconds", "prior_unknown_or_failure", "data_preparation_receipt"):
        require(same(handoff[key], manifest[key]), "original handoff changed manifest field: " + key)
    require(same(handoff["source_data_directory"], directory),
            "original sealed directory descriptor has been replaced")
    expected_files = {"owner.py": identities["owner_source"], "stdin.base64": identities["stdin"],
                      "manifest.json": identities["manifest"]}
    require(same(handoff["source_files"], expected_files),
            "original sealed source file identity differs from the original handoff")
    for value in expected_files.values():
        require(type(value) is dict and set(value) == set(FIELDS)
                and all(type(number) is int for number in value.values())
                and stat.S_ISREG(value["st_mode"]) and stat.S_IMODE(value["st_mode"]) == 0o400
                and value["st_nlink"] == 1 and value["st_uid"] == directory["st_uid"],
                "original sealed source is no longer a private single-link read-only file")
    for key, data in (("owner_sealed_copy", raw["owner_source"]), ("stdin_sealed_copy", b"")):
        require(same(handoff[key], {**pin(data), "kernel_seals": 15, "mode": 0o400}),
                "handoff does not identify the complete immutable sealed byte copy")
    times = [handoff[key] for key in ("started_monotonic_ns", "handoff_monotonic_ns", "elapsed_before_exec_ns")]
    require(all(type(number) is int for number in times) and times[0] > 0
            and 0 <= times[2] < 10_000_000_000 and times[1] - times[0] == times[2],
            "original sealed handoff exceeded or changed its bounded transfer interval")
    return manifest, handoff


def validate_resources(raw, request, owner, handoff):
    before, after = strict(raw["resource_before"]), strict(raw["resource_after"])
    require(type(before) is dict and set(before) == RESOURCE_FIELDS
            and type(after) is dict and set(after) == RESOURCE_FIELDS |
                {"owner_pid", "owner_returncode", "retained_owner_reaped", "no_other_cgroup_processes"},
            "actual before/after resource observations have different closed fields")
    require(before["scope"] == "RESOURCE_ADMISSION_ONLY"
            and after["scope"] == "RESOURCE_READBACK_AND_RETAINED_OWNER_WAIT_ONLY",
            "resource observations do not contain both original phases")
    for row in (before, after):
        require(row["qualification_granted"] is False
                and same(row["request"], pin(raw["request"]))
                and row["request_digest"] == request["request_digest"]
                and row["launch_nonce"] == request["launch_nonce"],
                "resource observation names another actual durable C2 request")
        values = row["values"]
        require(type(values) is dict and set(values) == {"cpu_period", "cpu_quota", "memory_max_bytes", "nice"}
                and all(type(number) is int for number in values.values())
                and values["cpu_period"] > 0 and values["cpu_quota"] == 4 * values["cpu_period"]
                and values["memory_max_bytes"] == 17179869184 and values["nice"] == 10
                and row["cpu_max"] == str(values["cpu_quota"]) + " " + str(values["cpu_period"]) + "\n"
                and row["memory_max"] == "17179869184\n",
                "actual kernel CPU/memory/nice differs from the original four-CPU profile")
        group = absolute(row["group"])
        require(group.name == request["unit"] + ".service",
                "actual kernel cgroup is not the original request unit")
        info = row["directory"]
        require(type(info) is dict and set(info) == set(FIELDS)
                and all(type(number) is int for number in info.values())
                and stat.S_ISDIR(info["st_mode"]) and info["st_ino"] > 0,
                "actual kernel cgroup has no complete directory descriptor")
        require(type(row["pid"]) is int and type(row["supervisor_pid"]) is int
                and 0 < row["pid"] != row["supervisor_pid"] > 0
                and type(row["cgroup_procs"]) is list and len(row["cgroup_procs"]) == 2
                and all(type(value) is int for value in row["cgroup_procs"])
                and set(row["cgroup_procs"]) == {row["pid"], row["supervisor_pid"]},
                "original cgroup does not contain exactly the resource owner and its supervisor")
    for key in ("pid", "supervisor_pid", "group", "values", "cpu_max", "memory_max", "request",
                "request_digest", "launch_nonce"):
        require(same(before[key], after[key]), "actual resource identity changed across execution: " + key)
    for key in ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid"):
        require(before["directory"][key] == after["directory"][key],
                "actual cgroup descriptor changed before original owner completion")
    require(type(after["owner_pid"]) is int and after["owner_pid"] > 0
            and after["owner_pid"] == owner["ownership_admission"]["pid"]
            and after["owner_pid"] not in after["cgroup_procs"]
            and type(after["owner_returncode"]) is int and after["owner_returncode"] == 0
            and after["retained_owner_reaped"] is True and after["no_other_cgroup_processes"] is True,
            "post-run resource observation lacks the original retained owner wait")
    times = [before["observed_monotonic_ns"], handoff["started_monotonic_ns"],
             handoff["handoff_monotonic_ns"], after["observed_monotonic_ns"]]
    require(all(type(value) is int and value > 0 for value in times) and times == sorted(times)
            and times[-1] - times[0] < request["timeout_seconds"] * 1_000_000_000,
            "actual resource observations do not enclose this bounded sealed owner run")
    return before, after


def validate_publications(refs, raw, events, phase):
    handoffs = [(index, row) for index, row in enumerate(events) if type(row) is dict
                and row.get("phase") == "sealed-owner-input-handoff-ready"]
    terminals = [(index, row) for index, row in enumerate(events) if type(row) is dict
                 and row.get("phase") == phase]
    require(len(handoffs) == len(terminals) == 1 and handoffs[0][0] < terminals[0][0],
            "original supervisor stream does not order one handoff before one owner terminal")
    handoff_event, terminal = handoffs[0][1], terminals[0][1]
    require(handoff_event.get("qualification_granted") is False
            and same(handoff_event.get("receipt"), {"path": refs["handoff"]["path"], **pin(raw["handoff"])}),
            "original supervisor stdout does not publish these exact handoff bytes")
    require(terminal.get("passed") is True
            and type(terminal.get("report")) is dict
            and terminal["report"]["path"] == refs["owner"]["path"]
            and same({key: terminal["report"][key] for key in ("bytes", "sha256")}, pin(raw["owner"])),
            "original supervisor stdout does not publish these exact owner terminal bytes")


def validate_transport(role, refs, raw, identities, directory, owner, events, phase):
    request, config, work = validate_request(role, refs, raw, refs["identity"])
    manifest, handoff = validate_handoff(refs, raw, identities, directory)
    require(type(manifest["original_work_seconds"]) is int and manifest["original_work_seconds"] == work
            and type(manifest["original_outer_seconds"]) is int and manifest["original_outer_seconds"] == work + 20,
            "original sealed owner manifest changed the parent work deadline")
    before, after = validate_resources(raw, request, owner, handoff)
    validate_publications(refs, raw, events, phase)
    return {"request": pin(raw["request"]), "request_digest": request["request_digest"],
        "endpoint": {"job_id": request["job_id"], "job_dir": request["job_dir"],
                     "launch_nonce": request["launch_nonce"], "unit": request["unit"]},
        "resource_before": before, "resource_after": after, "sealed_owner_handoff": handoff,
        "source_directory": directory, "request_code_executed_by_reader": False,
        "operator_attested_transport_not_vendor_signature": True}
