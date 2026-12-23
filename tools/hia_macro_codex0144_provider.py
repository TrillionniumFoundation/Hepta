
"""Explicit Codex 0.144.1 structured provider with original owned transport.

The original v2 provider and 49-feature adapter remain unchanged. Current four
usage fields are preserved as reported; missing cache-write and billing fields
stay unknown. Tool observations, unknown protocol, uncertain cleanup and
unknown charged-token totals remain terminal barriers to later attempts.
"""
from __future__ import annotations
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path

from tools.hia_agent_codex_transport import identity, run_owned, strict_json
from tools.hia_macro_codex_provider import MacroEvents, read_raw, store_raw
from tools.hia_macro_multistep_provider import (
    RESPONSE_SCHEMA, INSTRUCTION, request_document, prompt_bytes, command, encoded, require)
from tools.hia_macro_codex0144_exec_adapter import (
    adapt, restrictions, validate_config, BINDING_SCHEMA, CONFIG_SCHEMA, RECEIPT_SCHEMA,
    PROFILE, MODEL, EFFORT, RESIDUAL_CAPABILITIES)

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "hepta.hia.agent.codex-0.144.1-provider.v1"
USAGE_FIELDS = ("input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens")
USAGE_SCOPE = {
    "reported_fields": list(USAGE_FIELDS),
    "cache_write_input_tokens": None,
    "cache_write_status": "not reported by this CLI JSONL version; never synthesized as zero",
    "reasoning_and_output_overlap": "not attested; conservatively added for the original token budget",
    "provider_http_request_count": None,
    "billed_cost": None,
    "all_zero_completion": "ambiguous CLI default usage; rejected",
    "complete_billing_or_underlying_usage_attested": False,
}



SOURCE_PATHS = (
    "tools/hia_macro_codex0144_exec_adapter.py",
    "tools/hia_macro_codex0144_provider.py",
    "tools/prepare_hia_macro_codex0144.py",
    "tools/hia_macro_preproposal.py",
    "tools/hia_agent_codex_transport.py",
    "tools/hia_macro_codex_provider.py",
    "tools/hia_macro_multistep_provider.py",
    "benchmarks/hia_agent_public_tools/PROTOCOL.json",
)


def source_inventory():
    from tools.qualify_hia_macro_campaign import _read_regular
    result = {}
    for name in SOURCE_PATHS:
        raw = _read_regular(ROOT / name, maximum=1024 * 1024)
        result[name] = {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
    return result


def checked_usage(value):
    if (type(value) is not dict or set(value) != set(USAGE_FIELDS)
            or any(type(value[k]) is not int or not 0 <= value[k] <= (1 << 63) - 1 for k in USAGE_FIELDS)
            or value["cached_input_tokens"] > value["input_tokens"]
            or value["input_tokens"] == 0 or value["output_tokens"] == 0):
        raise ValueError("E_CODEX0144_UNKNOWN_OR_AMBIGUOUS_REPORTED_USAGE")
    return deepcopy(value)


def charged_tokens(usage):
    if usage is None:
        return None
    value = checked_usage(usage)
    return value["input_tokens"] + value["output_tokens"] + value["reasoning_output_tokens"]


class CurrentEvents(MacroEvents):
    def line(self, raw):
        event = strict_json(raw)
        if type(event) is dict and event.get("type") == "turn.completed":
            require(set(event) == {"type", "usage"}, "current completion fields differ")
            self.events.append(event)
            self.completed_count += 1
            require(self.thread_count == 1 and self.turn_count == 1
                and self.completed_count == 1, "current completion sequence differs")
            self.usage = checked_usage(event["usage"])
            self.unknown_usage = False
            return
        super().line(raw)


def parse_stream(raw, warnings=()):
    require(type(raw) is bytes and len(raw) <= 16 * 1024 * 1024, 'bounded original JSONL required')
    events, failure, usage_rows = CurrentEvents(list(warnings)), None, []
    lines = raw.splitlines()
    require(len(lines) <= 4096, 'registered JSONL event count bound')
    for line in lines:
        try:
            require(0 < len(line) <= 1024 * 1024, 'JSONL line bound')
            event = strict_json(line)
            if type(event) is dict and event.get('type') == 'turn.completed':
                try:
                    usage_rows.append(checked_usage(event.get('usage')))
                except ValueError:
                    usage_rows.append(None)
            if failure is None:
                events.line(line)
        except (ValueError, TypeError, UnicodeError, RecursionError) as exc:
            failure = failure or str(exc)
    usage = usage_rows[0] if len(usage_rows) == 1 else None
    answer, content_error = None, None
    if failure is None:
        try:
            complete = events.complete()
            require(complete['usage'] == usage, 'terminal usage differs')
        except (ValueError, TypeError) as exc:
            failure = str(exc)
        else:
            try:
                answer = strict_json(complete['text'])
                require(type(answer) is dict and set(answer) == {'assembly'}
                    and type(answer['assembly']) is str and 1 <= len(answer['assembly']) <= 65536,
                    'response requires exactly one bounded assembly string')
            except (ValueError, TypeError, UnicodeError, RecursionError) as exc:
                answer, content_error = None, str(exc)
    return {'usage': usage, 'charged_model_tokens': charged_tokens(usage),
        'stream_valid': failure is None, 'protocol_error': failure,
        'answer': answer, 'content_error': content_error,
        'content_rejected_with_known_usage': failure is None and content_error is not None and usage is not None,
        'actual_tool_items_allowed': False,
        'usage_scope': deepcopy(USAGE_SCOPE)}


class CurrentStructuredProvider:
    def __init__(self, binary, model, *, warnings=(), reasoning_effort=EFFORT, launcher_binding=None):
        self.binary = Path(binary)
        require(self.binary.is_absolute() and os.access(self.binary, os.X_OK), "absolute existing executable")
        require(model == MODEL and reasoning_effort == EFFORT, "current configured model and effort required")
        require(type(warnings) in {list, tuple} and len(warnings) == 0,
                "current profile registers no startup warning")
        require(type(launcher_binding) is dict, "explicit current binding required; no bare-CLI fallback")
        self.model, self.effort, self.warnings = model, reasoning_effort, []
        self.cli_identity, self.blocked_reason = identity(binary), None
        self.launcher_binding = deepcopy(launcher_binding)
        self.source_identity = source_inventory()
        config = self.launcher_binding.get("configuration")
        validate_config(config)
        require(set(self.launcher_binding) == {
            "schema", "profile", "launcher", "underlying_cli", "configuration",
            "feature_observation", "known_residual_capabilities",
            "equivalent_to_original_49_feature_policy", "complete_capability_isolation_attested"},
            "closed current launcher binding required")
        require(self.launcher_binding["schema"] == BINDING_SCHEMA
            and self.launcher_binding["profile"] == PROFILE
            and self.launcher_binding["launcher"] == self.cli_identity
            and self.launcher_binding["underlying_cli"] == identity(config["real_cli"]["path"])
            and self.launcher_binding["underlying_cli"] == config["real_cli"]
            and config["host_dependency_identity"] == identity(config["host_dependency_identity"]["path"])
            and config["model"] == model and config["reasoning_effort"] == reasoning_effort
            and config["adapter_module_sha256"] == sha256(
                (ROOT / "tools/hia_macro_codex0144_exec_adapter.py").read_bytes()).hexdigest()
            and config["response_schema_sha256"] == sha256(encoded(RESPONSE_SCHEMA) + b"\n").hexdigest()
            and self.launcher_binding["known_residual_capabilities"] == list(RESIDUAL_CAPABILITIES)
            and self.launcher_binding["equivalent_to_original_49_feature_policy"] is False
            and self.launcher_binding["complete_capability_isolation_attested"] is False,
            "actual current launcher, binary, source, model or declared capability scope differs")
        observation = self.launcher_binding["feature_observation"]
        require(type(observation) is dict and set(observation) == {
            "raw_sha256", "raw_bytes", "raw_utf8", "rows", "scope"}
            and observation["raw_sha256"] == config["feature_list_sha256"]
            and type(observation["raw_bytes"]) is int and 1 <= observation["raw_bytes"] <= 65536
            and observation["scope"] == "metadata command only; not model tool-inventory attestation",
            "original feature observation binding differs")
        from tools.hia_macro_codex0144_exec_adapter import feature_observation
        require(type(observation["raw_utf8"]) is str, "original feature bytes required")
        raw = observation["raw_utf8"].encode("utf-8")
        require(len(raw) == observation["raw_bytes"] and sha256(raw).hexdigest() == observation["raw_sha256"]
            and feature_observation(raw) == observation["rows"], "feature original bytes differ")

    def description(self):
        return {"schema": SCHEMA, "invocation_path": str(self.binary), "cli_identity": self.cli_identity,
            "requested_model": self.model, "reasoning_effort": self.effort,
            "registered_startup_warnings": [],
            "response_schema_sha256": sha256(encoded(RESPONSE_SCHEMA) + b"\n").hexdigest(),
            "prompt_instruction_sha256": sha256(INSTRUCTION.encode()).hexdigest(),
            "cost_convention": "reported input+output+reasoning; reported cached input retained, not added",
            "usage_scope": deepcopy(USAGE_SCOPE),
            "structured_output_is_a_request_not_a_success_guarantee": True,
            "requested_model_is_weight_attestation": False, "provider_http_count": None,
            "billed_cost": None, "complete_capability_isolation_attested": False,
            "known_residual_capabilities": list(RESIDUAL_CAPABILITIES),
            "equivalent_to_original_49_feature_policy": False,
            "launcher_binding": deepcopy(self.launcher_binding),
            "source_inventory": deepcopy(self.source_identity)}

    def invoke(self, request, evidence, output, *, remaining_wall_ns, remaining_tokens):
        require(type(remaining_wall_ns) is int and 0 <= remaining_wall_ns <= 180_000_000_000
            and type(remaining_tokens) is int and 0 <= remaining_tokens <= 32768,
            "original current profile budget bounds")
        receipt = {'schema': SCHEMA, 'provider': self.description(),
            'request_sha256': evidence.put(request), 'remaining_wall_ns': remaining_wall_ns,
            'remaining_tokens': remaining_tokens, 'status': 'not_attempted', 'process': None,
            'raw': None, 'usage': None, 'charged_model_tokens': 0, 'answer': None,
            'recoverable_content_rejection': False, 'model_http_request_count': None,
            'billed_cost': None, 'original_receipts_authenticated': False,
            'launch_adapter_original_sha256':None,'underlying_cli_identity_after':None,
            'host_dependency_identity_after':None,'source_inventory_after':None,
            'launcher_admitted':self.launcher_binding is None}
        if self.blocked_reason or remaining_wall_ns <= 0 or remaining_tokens <= 0:
            receipt['reason'] = self.blocked_reason or 'original_remaining_budget_exhausted'
            return receipt
        require(source_inventory() == self.source_identity, 'current provider source drift before dispatch')
        require(identity(self.binary) == self.cli_identity, 'registered executable drift')
        output = Path(output)
        output.mkdir(mode=0o700, exist_ok=False)
        for name in ('cwd', 'state', 'logs'):
            (output / name).mkdir(mode=0o700)
        schema_raw = encoded(RESPONSE_SCHEMA) + b'\n'
        (output / 'response-schema.json').write_bytes(schema_raw)
        receipt['response_schema_original_sha256'] = evidence.put(schema_raw, binary=True)
        events = CurrentEvents(self.warnings)
        invocation, prompt = command(self.binary, self.model, self.effort, output), prompt_bytes(request)
        # Once dispatch is possible, later cells must remain frozen unless the
        # original process and its retained observations qualify completely.
        # Any transport/save/parse/launcher exception propagates unchanged and
        # leaves this marker set; a fresh cell cannot conceal unknown usage.
        self.blocked_reason = 'original_provider_attempt_receipts_unsettled'
        receipt['charged_model_tokens'] = None
        process = run_owned(invocation, output / 'cwd',
            output / 'transport', input_bytes=prompt,
            wall_seconds=remaining_wall_ns / 1e9, on_line=events.line)
        originals = {name: (output / 'transport' / name).read_bytes()
                     for name in ('stdin.raw', 'stdout.raw', 'stderr.raw')}
        receipt.update(process=process, raw={name:store_raw(evidence, raw) for name,raw in originals.items()},
                       cli_identity_after=identity(self.binary))
        if self.launcher_binding is not None:
            from tools.qualify_hia_macro_campaign import _read_regular
            try:
                launch_raw = _read_regular(output/'LAUNCH-ADAPTER.json')
                receipt['launch_adapter_original_sha256'] = evidence.put(launch_raw,binary=True)
                launch = strict_json(launch_raw)
                validate_launch(launch,process,self.launcher_binding)
                after = identity(self.launcher_binding['underlying_cli']['path'])
                receipt['underlying_cli_identity_after'] = after
                receipt['host_dependency_identity_after'] = identity(
                    self.launcher_binding['configuration']['host_dependency_identity']['path'])
                receipt['launcher_admitted'] = (after == self.launcher_binding['underlying_cli']
                    and receipt['host_dependency_identity_after']
                        == self.launcher_binding['configuration']['host_dependency_identity'])
            except (ValueError,OSError,KeyError,TypeError) as exc:
                receipt['launcher_error'] = str(exc)[:512]
        receipt['source_inventory_after'] = source_inventory()
        parsed = parse_stream(originals['stdout.raw'], self.warnings)
        receipt.update(parsed)
        complete = (process['status'] == 'exited' and process.get('returncode') == 0
            and process.get('cleanup_confirmed') is True and process.get('leader_reaped') is True
            and process.get('streams_complete') is True and process['wall_ns'] <= remaining_wall_ns
            and receipt['cli_identity_after'] == self.cli_identity and parsed['usage'] is not None
            and parsed['charged_model_tokens'] <= remaining_tokens and parsed['stream_valid']
            and receipt['launcher_admitted']
            and receipt['source_inventory_after'] == self.source_identity)
        receipt['status'] = 'completed' if complete and parsed['answer'] is not None else 'failed'
        receipt['recoverable_content_rejection'] = complete and parsed['content_rejected_with_known_usage']
        receipt['stderr_delivery_policy'] = ('empty original may be publicly included' if not originals['stderr.raw']
            else 'private original; delivery includes SHA/bytes only unless separately reviewed for credentials')
        self.blocked_reason = (None if complete else
            'original_provider_process_protocol_or_budget_not_qualified')
        return receipt


def validate_launch(launch, process, binding):
    config = binding["configuration"]
    validate_config(config)
    actual, _ = adapt(process["argv"][1:], Path(process["cwd"]), config)
    require(launch["schema"] == RECEIPT_SCHEMA
        and launch["profile"] == PROFILE
        and launch["official_source_commit"] == config["official_source_commit"]
        and launch["incoming_argv"] == process["argv"] and launch["actual_exec_argv"] == actual
        and launch["cwd"] == process["cwd"] and launch["actual_cli"] == binding["underlying_cli"]
        and launch["adapter_sha256"] == binding["launcher"]["sha256"]
        and launch["adapter_path"] == binding["launcher"]["path"]
        and launch["adapter_module_sha256"] == config["adapter_module_sha256"]
        and launch["host_dependency_observation"] == config["host_dependency_identity"]
        and launch["capability_restrictions"] == restrictions(config)
        and launch["registered_feature_list_sha256"] == config["feature_list_sha256"]
        and launch["pid_before_exec"] == launch["pgid_before_exec"]
            == launch["sid_before_exec"] == process["pid"]
        and launch["network_permissions_or_auth_files_modified"] is False
        and launch["new_process_group_created_by_adapter"] is False
        and launch["complete_capability_isolation_attested"] is False
        and launch["equivalent_to_original_49_feature_policy"] is False
        and launch["known_residual_capabilities"] == list(RESIDUAL_CAPABILITIES),
        "actual current CLI invocation, ownership, restrictions or residual capability scope differs")

def verify_receipt(receipt, originals, provider):
    require(receipt['schema'] == SCHEMA and receipt['provider'] == provider, 'provider identity differs')
    require(receipt['billed_cost'] is None and receipt['model_http_request_count'] is None
        and receipt['original_receipts_authenticated'] is False, 'cost/provenance scope differs')
    request = strict_json(originals[receipt['request_sha256']])
    if receipt['process'] is None:
        require(receipt['status'] == 'not_attempted' and receipt['raw'] is None, 'missing process receipt')
        return request
    raw = {name:read_raw(item, originals) for name,item in receipt['raw'].items()}
    require(set(raw) == {'stdin.raw', 'stdout.raw', 'stderr.raw'}, 'three original streams required')
    require(raw['stdin.raw'] == prompt_bytes(request), 'original public prompt differs')
    require(originals[receipt['response_schema_original_sha256']] == encoded(RESPONSE_SCHEMA) + b'\n',
            'response schema differs')
    process = receipt['process']
    output = Path(process['cwd']).parent
    require(process['argv'] == command(provider['invocation_path'], provider['requested_model'],
        provider['reasoning_effort'], output), 'original executable/model/argv differs')
    for name, data in raw.items():
        require(process['files'][name]['bytes'] == len(data)
            and process['files'][name]['sha256'] == sha256(data).hexdigest(), 'original stream differs')
    parsed = parse_stream(raw['stdout.raw'], provider['registered_startup_warnings'])
    require(all(receipt.get(key) == value for key,value in parsed.items()), 'original response/usage differs')
    binding = provider.get('launcher_binding')
    require(type(binding) is dict and binding.get('schema') == BINDING_SCHEMA, 'current binding required')
    launch_ok = False
    if binding is not None and receipt['launch_adapter_original_sha256'] is not None:
        try:
            validate_launch(strict_json(originals[receipt['launch_adapter_original_sha256']]),process,binding)
            launch_ok = (receipt['underlying_cli_identity_after'] == binding['underlying_cli']
                and receipt['host_dependency_identity_after'] == binding['configuration']['host_dependency_identity'])
        except (ValueError,KeyError,TypeError):
            launch_ok = False
    require(receipt['launcher_admitted'] == launch_ok, 'launcher admission differs from originals')
    complete = (process['status'] == 'exited' and process.get('returncode') == 0
        and all(process.get(k) is True for k in ('cleanup_confirmed','leader_reaped','streams_complete'))
        and process['wall_ns'] <= receipt['remaining_wall_ns'] and parsed['usage'] is not None
        and parsed['charged_model_tokens'] <= receipt['remaining_tokens'] and parsed['stream_valid']
        and receipt['cli_identity_after'] == provider['cli_identity'] and launch_ok
        and receipt['source_inventory_after'] == provider['source_inventory'])
    require(receipt['status'] == ('completed' if complete and parsed['answer'] is not None else 'failed')
        and receipt['recoverable_content_rejection'] == (complete and parsed['content_rejected_with_known_usage']),
        'bounded response qualification differs')
    return request
