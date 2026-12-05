"""Maintenance provider using a single observed app-server connection.

The study runner must admit the complete source closure and the frozen, closed
normal-client state seed. State preparation is separately charged. Every copy,
hash, native request, process cleanup and readback inside invoke is charged to
that cell's original remaining allowance. A failed or unknown attempt cannot
silently fund a new proposal.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import sqlite3
import sys
import time

from tools import hia_maintenance_client_configuration as profile
from tools import hia_maintenance_app_server_driver as driver
from tools import hia_maintenance_app_server_protocol as protocol
from tools.hia_maintenance_provider import RESPONSE_SCHEMA, SCHEMA, prompt_bytes
from tools.hia_macro_codex_provider import store_raw

SEED_FILES = (
    "goals_1.sqlite", "goals_1.sqlite-wal", "logs_2.sqlite", "logs_2.sqlite-wal",
    "memories_1.sqlite", "memories_1.sqlite-wal", "queue_1.sqlite", "queue_1.sqlite-wal",
    "state_5.sqlite", "state_5.sqlite-wal",
)


def require(ok, reason):
    if not ok:
        raise ValueError("E_HIA_MAINTENANCE_APP_SERVER_PROVIDER: " + reason)


def create(path, raw, mode=0o400):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, mode)
    try:
        os.fchmod(fd, mode)
        view = memoryview(raw)
        while view:
            count = os.write(fd, view)
            require(count > 0, "short private evidence write")
            view = view[count:]
        os.fsync(fd)
    finally:
        os.close(fd)


class MaintenanceProvider:
    def __init__(self, binary, model, *, cli_identity, version_observation, state_seed,
                 original_deadline_ns, disabled_mcp_servers=()):
        self.binary = Path(binary)
        require(self.binary.is_absolute() and cli_identity.get("path") == str(self.binary),
                "absolute frozen native client")
        actual, self.binary_physical = driver.identify_fixed(self.binary, 300_000_000)
        require(actual == {key: cli_identity[key] for key in ("bytes", "sha256")},
                "actual whole native client")
        require(type(version_observation) is dict and type(version_observation.get("returncode")) is int
                and version_observation["returncode"] == 0
                and version_observation.get("stdout") == "codex-cli 0.159.2\n"
                and version_observation.get("stderr") == ""
                and version_observation.get("cli_identity") == cli_identity,
                "actual exact native client version")
        profile.configuration_command(self.binary, model, Path("/tmp/identity-only-no-execution"))
        require(type(state_seed) is dict
                and set(state_seed) == {"root", "files", "source_job", "preparation_receipt_sha256"}
                and Path(state_seed["root"]).is_absolute()
                and type(state_seed["files"]) is dict and set(state_seed["files"]) == set(SEED_FILES),
                "complete frozen closed normal-client seed manifest")
        for name, identity in state_seed["files"].items():
            require(type(identity) is dict and set(identity) == {"bytes", "sha256"}
                    and type(identity["bytes"]) is int and 0 <= identity["bytes"] <= 8 << 20
                    and type(identity["sha256"]) is str and len(identity["sha256"]) == 64,
                    "exact private state file identity")
        self.model, self.cli_identity = model, deepcopy(cli_identity)
        require(type(original_deadline_ns) is int and original_deadline_ns > time.monotonic_ns(),
                "live original absolute cell deadline supplied by the admitted owner")
        self.original_deadline_ns = original_deadline_ns
        self.disabled_mcp_servers = profile.mcp_names(disabled_mcp_servers)
        self.version_observation, self.state_seed = deepcopy(version_observation), deepcopy(state_seed)
        self.sources = {}
        for name, path in (("driver", Path(driver.__file__)), ("protocol", Path(protocol.__file__)),
                           ("profile", Path(profile.__file__)),
                           ("owner", Path(__file__).with_name("hia_selfhost_process_owner.py"))):
            raw, stamp = driver.read_fixed(path.absolute(), 1 << 20)
            compile(raw, str(path), "exec")
            self.sources[name] = {"path": str(path.absolute()), "raw": raw,
                                  "physical": stamp, "pin": driver.pin(raw)}
        require(self.sources["owner"]["pin"]["sha256"] == driver.OWNER_SHA256,
                "unchanged original 180+3 owner source")
        self.blocked_reason = None

    def description(self):
        return {
            "schema": SCHEMA, "transport": protocol.SCHEMA,
            "cli_identity": deepcopy(self.cli_identity), "model": self.model,
            "version_observation": deepcopy(self.version_observation),
            "client_profile": profile.PROFILE, "reasoning_effort": "low",
            "disabled_mcp_servers": list(self.disabled_mcp_servers),
            "original_cell_deadline_ns": self.original_deadline_ns,
            "upstream_protocol_blobs": deepcopy(protocol.UPSTREAM),
            "source_identities": {key: value["pin"] for key, value in self.sources.items()},
            "state_seed_manifest_sha256": sha256(profile.encoded(self.state_seed)).hexdigest(),
            "state_preparation_receipt_sha256": self.state_seed["preparation_receipt_sha256"],
            "token_convention": "input+output; retain six original app-server counters and project five legacy counters; never add included cache or reasoning twice",
            "token_limit_enforcement": "terminal measured budget; no claimed hard mid-turn cap",
            "same_process_configuration_and_turn_required": True,
            "requested_http_and_stream_retries": 0,
            "complete_capability_isolation_attested": False,
            "hidden_judge_host_must_differ": True,
            "provider_http_count": None, "billed_cost": None,
            "requested_model_is_weight_attestation": False,
        }

    def invoke(self, request, evidence, output, *, remaining_wall_ns, remaining_tokens):
        started = time.monotonic_ns()
        require(type(remaining_wall_ns) is int and 0 <= remaining_wall_ns <= 180_000_000_000
                and type(remaining_tokens) is int and remaining_tokens >= 0,
                "original exact remaining cell allowance")
        deadline = min(self.original_deadline_ns, started + remaining_wall_ns)
        receipt = {
            "schema": SCHEMA, "provider": self.description(), "request_sha256": evidence.put(request),
            "remaining_wall_ns": remaining_wall_ns, "remaining_tokens": remaining_tokens,
            "status": "not_attempted", "process": None, "raw": None, "usage": None,
            "charged_model_tokens": None, "answer": None, "recoverable_content_rejection": False,
            "provider_process_and_usage_settled": False, "within_original_remaining_allowance": False,
            "model_http_request_count": None, "billed_cost": None,
        }
        if self.blocked_reason or deadline - started <= 7_000_000_000 or remaining_tokens == 0:
            receipt["reason"] = self.blocked_reason or "original_allowance_exhausted"
            return receipt
        self.blocked_reason = "original_provider_attempt_unsettled"
        seed_captures = {}
        try:
            output = Path(output).absolute()
            require(output.resolve(strict=False) == output, "canonical new private attempt output")
            output.mkdir(mode=0o700, exist_ok=False)
            for name in ("cwd", "state", "logs", "native", "sources"):
                (output / name).mkdir(mode=0o700)
            for name, source in self.sources.items():
                require(driver.read_fixed(source["path"], 1 << 20) == (source["raw"], source["physical"]),
                        "admitted source changed before attempt")
                create(output / "sources" / (name + ".py"), source["raw"])
            for name in SEED_FILES:
                source = Path(self.state_seed["root"]) / name
                raw, stamp = driver.read_fixed(source, 8 << 20)
                require(driver.pin(raw) == self.state_seed["files"][name], "frozen seed differs")
                seed_captures[name] = (raw, stamp)
                create(output / "state" / name, raw, 0o600)
            connection = sqlite3.connect((output / "state/state_5.sqlite").as_uri() + "?mode=ro",
                                         uri=True, timeout=1)
            try:
                connection.execute("PRAGMA query_only=ON")
                state = connection.execute(
                    "SELECT id,status,last_success_at,updated_at FROM backfill_state ORDER BY id").fetchall()
                rows = connection.execute("SELECT count(*) FROM threads").fetchone()[0]
            finally:
                connection.close()
            require(len(state) == 1 and state[0][0] == 1 and state[0][1] == "complete"
                    and state[0][2] is not None, "normal native client has not completed reusable state")
            receipt["copied_seed"] = {"source_job": self.state_seed["source_job"],
                "manifest_sha256": sha256(profile.encoded(self.state_seed)).hexdigest(),
                "status": "complete", "thread_row_count": rows,
                "last_success_at": str(state[0][2]), "updated_at": str(state[0][3]),
                "copy_shared_memory_files": False, "edit_backfill_or_lease": False}
            cfg = {"schema": driver.SCHEMA, "binary": {"path": str(self.binary),
                       "pin": {key: self.cli_identity[key] for key in ("bytes", "sha256")}},
                   "model": self.model, "cwd": str(output / "cwd"), "output": str(output),
                   "disabled_mcp_servers": list(self.disabled_mcp_servers),
                   "prompt": prompt_bytes(request).decode(), "response_schema": deepcopy(RESPONSE_SCHEMA),
                   "driver_pin": self.sources["driver"]["pin"],
                   "invocation_started_ns": started, "invocation_deadline_ns": deadline}
            for name in ("profile", "protocol"):
                cfg[name] = {"path": str(output / "sources" / (name + ".py")),
                             "pin": self.sources[name]["pin"]}
            config_path = output / "driver-request.json"
            config_raw = profile.encoded(cfg) + b"\n"
            create(config_path, config_raw)
            config_original = driver.read_fixed(config_path, 1 << 20)
            require(config_original[0] == config_raw, "original driver request publication differs")
            owner_path = output / "sources/owner.py"
            specification = importlib.util.spec_from_file_location("_maintenance_original_owner", owner_path)
            owner = importlib.util.module_from_spec(specification)
            specification.loader.exec_module(owner)
            require(not any(key in os.environ for key in ("OPENAI_API_KEY", "CODEX_API_KEY", "CHATGPT_API_KEY")),
                    "an inherited API credential cannot be serialized into an owner request")
            environment = {key: os.environ[key] for key in (
                "PATH", "HOME", "CODEX_HOME", "LANG", "LC_ALL", "XDG_CONFIG_HOME", "TMPDIR") if key in os.environ}
            remaining = deadline - time.monotonic_ns()
            require(remaining > 7_000_000_000, "original remaining allowance consumed by admission")
            owner_receipt_path = output / "native/owner.json"
            # Leave three seconds for original cleanup and four seconds for
            # supervisor delivery and whole-source terminal readback. None reset
            # the cell clock; the measured total must fit the caller's allowance.
            qualification_seconds = (remaining - 7_000_000_000) / 1e9
            result = owner.run_owned([
                sys.executable, "-I", "-B", str(output / "sources/driver.py"), str(config_path),
                str(owner_receipt_path) + ".request.json"], cwd=output, env=environment,
                stdout_path=output / "native/stdout", stderr_path=output / "native/stderr",
                receipt_path=owner_receipt_path, qualification_seconds=qualification_seconds, cleanup_seconds=3)
            receipt["original_owner"] = result
            raw, _stamp = driver.read_fixed(output / "native/stdout", 16 << 20)
            receipt["raw"] = {"driver_report": store_raw(evidence, raw)}
            observed = profile.strict_json(raw)
            require(type(observed) is dict and observed.get("schema") == driver.SCHEMA,
                    "complete original driver report")
            require(observed.get("request_pin") == driver.pin(config_raw),
                    "driver must observe this exact original invocation request")
            receipt["driver"] = observed
            parsed = observed.get("protocol")
            require(type(parsed) is dict and parsed.get("schema") == protocol.SCHEMA,
                    "original protocol observation")
            receipt.update({key: parsed[key] for key in (
                "usage", "charged_model_tokens", "stream_valid", "protocol_error", "answer", "content_error")})
            receipt["six_cumulative_counters"] = parsed["six_cumulative_counters"]
            receipt["original_usage_records"] = parsed["original_usage_records"]
            receipt["raw"]["owner_receipt"] = store_raw(evidence, driver.read_fixed(owner_receipt_path, 4 << 20)[0])
            owner_request = driver.read_fixed(str(owner_receipt_path) + ".request.json", 1 << 20)[0]
            require(observed.get("owner_request_pin") == driver.pin(owner_request)
                    and result.get("request_sha256") == sha256(owner_request).hexdigest(),
                    "driver and original owner must bind the same complete request")
            receipt["owner_request_pin"] = driver.pin(owner_request)
            receipt["owner_request_delivery_policy"] = "private original; no environment values published"
            suffix = observed.get("private_post_configuration_wire")
            require(type(suffix) is dict
                    and suffix.get("path") == str(output / "post-configuration-wire.jsonl")
                    and suffix.get("contains_initial_configuration_response") is False
                    and suffix.get("published_raw") is False,
                    "private original post-configuration wire identity")
            suffix_raw, suffix_physical = driver.read_fixed(output / "post-configuration-wire.jsonl", 16 << 20)
            require(driver.pin(suffix_raw) == {key: suffix[key] for key in ("bytes", "sha256")},
                    "private complete original wire bytes differ")
            receipt["private_post_configuration_wire"] = {
                "path": suffix["path"], "pin": driver.pin(suffix_raw), "physical": suffix_physical,
                "raw_delivery_policy": "private original; publish only digest until reviewed"}
            for name, original in seed_captures.items():
                require(driver.read_fixed(Path(self.state_seed["root"]) / name, 8 << 20) == original,
                        "closed normal seed changed")
            for name, source in self.sources.items():
                require(driver.read_fixed(source["path"], 1 << 20) == (source["raw"], source["physical"])
                        and driver.read_fixed(output / "sources" / (name + ".py"), 1 << 20)[0] == source["raw"],
                        "complete admitted or captured source changed")
            actual, stamp = driver.identify_fixed(self.binary, 300_000_000)
            require(stamp == self.binary_physical
                    and actual == {key: self.cli_identity[key] for key in ("bytes", "sha256")},
                    "original native executable changed")
            receipt["fixed_inputs_before_after_equal"] = True
            require(driver.read_fixed(config_path, 1 << 20) == config_original,
                    "original invocation request changed between publication and terminal readback")
            cleanup = result.get("cleanup", {})
            settled = (result.get("status") == "OWNED_PROCESS_COMPLETED"
                and result.get("returncode") == 0 and result.get("supervisor_returncode") == 0
                and not result.get("timed_out", True) and cleanup.get("complete") is True
                and cleanup.get("observed_echild") is True and cleanup.get("leader_reaped") is True
                and cleanup.get("remaining_direct_children") == [] and cleanup.get("errors") == []
                and cleanup.get("deadline_exceeded") is False
                and observed.get("passed") is True and observed.get("client_launches") == 1
                and observed.get("client_returncode_observed") == 0
                and observed.get("streams_complete") is True
                and observed.get("fixed_inputs_before_after_equal") is True
                and suffix.get("complete_received_suffix") is True
                and parsed.get("stream_valid") is True and parsed.get("charged_model_tokens") is not None)
            receipt["process"] = {"status": "exited" if settled else "unsettled",
                "returncode": observed.get("client_returncode_observed"),
                "cleanup_confirmed": cleanup.get("complete") is True,
                "leader_reaped": cleanup.get("leader_reaped") is True,
                "streams_complete": observed.get("streams_complete") is True}
            receipt["provider_process_and_usage_settled"] = bool(settled)
        except BaseException as error:
            receipt["status"] = "failed"
            receipt["error"] = {"type": type(error).__name__, "message": str(error)[:2048]}
            self.blocked_reason = "original_provider_attempt_unsettled"
        receipt["original_remaining_deadline_ns"] = deadline
        receipt["stderr_delivery_policy"] = "native original hash only; no raw configuration or stderr publication"
        # One final endpoint includes source readback and receipt construction.
        # A settled but over-budget attempt keeps its known usage as a failure.
        ended = time.monotonic_ns()
        elapsed = ended - started
        receipt["total_observed_wall_ns"] = elapsed
        if receipt["process"] is not None:
            receipt["process"]["wall_ns"] = elapsed
        if "error" not in receipt:
            within = (receipt["provider_process_and_usage_settled"]
                      and ended <= deadline and elapsed <= remaining_wall_ns
                      and receipt["charged_model_tokens"] <= remaining_tokens)
            receipt["within_original_remaining_allowance"] = bool(within)
            receipt["status"] = "completed" if within and receipt["answer"] is not None else "failed"
            receipt["recoverable_content_rejection"] = bool(within and parsed["content_rejected_with_known_usage"])
            self.blocked_reason = None if within else "original_provider_protocol_or_budget_not_qualified"
        return receipt
