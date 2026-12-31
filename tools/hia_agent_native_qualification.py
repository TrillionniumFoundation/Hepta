"""Replayable qualification client for the HIA Agent tool contract.

The client contains no compiler, optimizer, machine encoder or native loader. It
can use the in-process worker API for domain tests, or an actual hepta-runtime
stdio MCP endpoint for transport qualification. The scripted scenarios are
integration tests; they are not a claim that an unseen model learned HIA, nor a
measurement of model training exposure or end-to-end optimization economics.
"""
from __future__ import annotations

import argparse
import base64
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import time
from typing import Callable

if __package__:
    from .hia_agent_native_transport import MCPStdio, QualificationFailure
else:
    from hia_agent_native_transport import MCPStdio, QualificationFailure


ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "docs" / "HIA_AGENT_NATIVE_TOOL_CATALOG.json"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def json_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def campaign_binding(campaign_id):
    """Bind a declared campaign to both request ownership and its global slot.

    Reusing an ID is an explicit request to observe the original call sequence.
    A fresh ID isolates both keys and publication; contexts alone do not isolate
    the worker's globally named adoption slots.
    """
    if not isinstance(campaign_id, str) or not re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9_.-]{0,95}", campaign_id):
        raise ValueError("campaign id must be 1..96 ASCII letters/digits/._-, starting with a letter or digit")
    namespace = "hia-qualification/" + campaign_id
    return {"id": campaign_id, "request_prefix": namespace + "/requests",
            "target_slot": namespace + "/slot"}


def add_program(*, optimized=False, increment=7, typ="u8", module="agent_qualification",
                redundant_additions=0):
    """A small independently specified wrapping function for runtime tests."""
    params = [{"name": "x", "type": typ}]

    def const(name, value):
        return {"op": "const", "args": [], "out": [{"name": name, "type": typ}],
                "attrs": {"value": value}}

    def add(left, right, name):
        return {"op": "int.add.wrap", "args": [left, right],
                "out": [{"name": name, "type": typ}], "attrs": {}}

    if optimized:
        operations = [const("increment", increment)]
    else:
        operations = [const("left", increment - 1), const("right", 1),
                      add("left", "right", "increment")]
    operations.append(add("x", "increment", "initial_answer" if redundant_additions else "answer"))
    if redundant_additions:
        operations.append(const("zero", 0))
        previous = "initial_answer"
        for index in range(redundant_additions):
            following = "answer" if index + 1 == redundant_additions else f"same_value_{index}"
            operations.append(add(previous, "zero", following))
            previous = following
    return {"schema": "hepta.hia.program.v1", "module": module, "functions": [{
        "name": "transform", "params": params, "returns": [typ], "effects": [],
        "entry": "entry", "blocks": [{"id": "entry", "params": params,
            "ops": operations, "term": {"op": "ret", "values": ["answer"]}}]}]}


def branch_program():
    """Two distinct branch targets make a block-layout plan observable."""
    params = [{"name": "choose", "type": "bool"}]
    return {"schema": "hepta.hia.program.v1", "module": "agent_layout", "functions": [{
        "name": "select_value", "params": params, "returns": ["u8"], "effects": [],
        "entry": "entry", "blocks": [
            {"id": "entry", "params": params, "ops": [], "term": {
                "op": "branch", "cond": "choose", "then": {"target": "yes", "args": []},
                "else": {"target": "no", "args": []}}},
            {"id": "yes", "params": [], "ops": [{"op": "const", "args": [],
                "out": [{"name": "yes_value", "type": "u8"}], "attrs": {"value": 19}}],
                "term": {"op": "ret", "values": ["yes_value"]}},
            {"id": "no", "params": [], "ops": [{"op": "const", "args": [],
                "out": [{"name": "no_value", "type": "u8"}], "attrs": {"value": 83}}],
                "term": {"op": "ret", "values": ["no_value"]}},
        ]}]}


def add_assembly_v2(*, optimized=False, redundant_additions=0):
    """Author the qualification subject with explicit v2 conveniences.

    This is input authored by the client, before any HIA tool is called. The
    tool boundary still owns parsing, normalization, admission and emission.
    """
    if type(redundant_additions) is not int or not 0 <= redundant_additions <= 128:
        raise ValueError("qualification redundancy must be an integer in 0..128")
    lines = ["hia-asm.v2 hepta.hia.program.v8 agent_qualification",
             "# Explicit wrapping arithmetic, typed constants and entry parameters.",
             "fn transform(x:u8) -> (u8) effects() entry(entry)",
             "block entry(*)"]
    if optimized:
        lines.append("  increment:u8 = const 7")
    else:
        lines.extend(("  left:u8 = const 6", "  right:u8 = const 1",
                      "  increment:u8 = int.add.wrap(left,right)"))
    initial = "initial_answer" if redundant_additions else "answer"
    lines.append(f"  {initial}:u8 = int.add.wrap(x,increment)")
    if redundant_additions:
        lines.append("  zero:u8 = const 0")
        previous = initial
        for index in range(redundant_additions):
            following = "answer" if index + 1 == redundant_additions else f"same_value_{index}"
            lines.append(f"  {following}:u8 = int.add.wrap({previous},zero)")
            previous = following
    lines.extend(("  ret(answer)", "end", ""))
    return "\n".join(lines)


def exhaustive_u8_workload(increment=7):
    return {"schema": "hepta.hia.agent.workload.v1", "cases": [
        {"function": "transform", "arguments": [x],
         "expected": {"status": "returned", "values": [(x + increment) & 255]}}
        for x in range(256)], "warmup_iterations": 0, "repetitions": 1}


class ToolClient:
    """Record and schema-check the exact application request and response."""

    def __init__(self, call: Callable, *, catalog_path=CATALOG_PATH, validate=True,
                 journal: Callable | None = None):
        self._call = call
        self.records = []
        self.validate = validate
        self.journal = journal
        self._bootstrapping = False
        self._discovery_session = None
        self.compact_discovery = None
        if catalog_path is None:
            self.catalog = None
            self.tools = {}
            self._discover_compact()
        else:
            self.catalog = json.loads(Path(catalog_path).read_bytes())
            self.tools = {tool["name"]: tool for tool in self.catalog["tools"]}

    def _discover_compact(self):
        """Bootstrap from issued resources without a local/full tool catalog.

        Only describe/read are used before their exact schemas are available.
        Their retained requests and responses are then validated retrospectively
        before this constructor returns or any mutating tool can be called.
        Other response schemas are loaded on first use through the same bounded,
        digest-checked read path; no schema constraints are projected away.
        """
        from jsonschema import Draft202012Validator
        self._bootstrapping = True
        try:
            session = Session(self, prefix="compact-discovery")
            resource = session.manifest["resources"]["tool_input_catalog"]
            index = session.read_json(resource)
            if (type(index) is not dict
                    or set(index) != {"schema", "catalog_sha256", "source_catalog", "tools"}
                    or index["schema"] != "hepta.hia.agent.tool-input-catalog.v1"
                    or index["catalog_sha256"] != session.catalog_sha256
                    or index["source_catalog"] != session.manifest["resources"]["tool_catalog"]
                    or type(index["tools"]) is not list
                    or not 2 <= len(index["tools"]) <= 128):
                raise QualificationFailure("compact tool discovery identity or shape is invalid")
            for row in index["tools"]:
                if (type(row) is not dict
                        or set(row) != {"name", "description", "inputSchema", "annotations", "output_schema"}
                        or type(row["name"]) is not str
                        or not re.fullmatch(r"hia_[a-z_]{1,64}", row["name"])
                        or row["name"] in self.tools
                        or type(row["description"]) is not str
                        or type(row["inputSchema"]) is not dict
                        or type(row["annotations"]) is not dict):
                    raise QualificationFailure("compact tool discovery has an invalid or repeated tool")
                Draft202012Validator.check_schema(row["inputSchema"])
                self.tools[row["name"]] = deepcopy(row)
            if not {"hia_describe", "hia_read"} <= set(self.tools):
                raise QualificationFailure("compact discovery omits its bootstrap tools")
            self._discovery_session = session
            for name in ("hia_describe", "hia_read"):
                self._load_output_schema(name)
        finally:
            self._bootstrapping = False
        for record in self.records:
            if record["tool"] not in ("hia_describe", "hia_read"):
                raise QualificationFailure("discovery called a non-bootstrap tool")
            tool = self.tools[record["tool"]]
            self._validator(tool["inputSchema"]).validate(record["arguments"])
            self._validator(tool["outputSchema"]).validate(record["response"])
        self.compact_discovery = {
            "resource": resource, "catalog_sha256": session.catalog_sha256,
            "source_catalog": index["source_catalog"],
            "bootstrap_calls": len(self.records),
            "response_schemas_loaded": ["hia_describe", "hia_read"],
            "full_catalog_read": False, "local_catalog_read": False,
        }

    def _validator(self, schema):
        from jsonschema import Draft202012Validator
        if self._discovery_session is None:
            return Draft202012Validator(schema)
        # A discovered standalone schema cannot authorize fetching another
        # schema from the network. Local references still resolve normally.
        from referencing import Registry
        return Draft202012Validator(schema, registry=Registry())

    def _load_output_schema(self, name):
        tool = self.tools[name]
        if "outputSchema" not in tool:
            from jsonschema import Draft202012Validator
            schema = self._discovery_session.read_json(tool["output_schema"])
            if type(schema) is not dict:
                raise QualificationFailure("discovered response schema is not an object")
            Draft202012Validator.check_schema(schema)
            tool["outputSchema"] = schema

    def _journal(self, phase, sequence, record):
        if self.journal is not None:
            self.journal({"phase": phase, "sequence": sequence, **deepcopy(record)})

    def call(self, tool, arguments, *, expected_status="completed"):
        request = deepcopy(arguments)
        if self._bootstrapping:
            if tool not in ("hia_describe", "hia_read"):
                raise QualificationFailure("only describe/read are allowed during discovery")
        elif self.validate:
            self._validator(self.tools[tool]["inputSchema"]).validate(request)
            self._load_output_schema(tool)
        sequence = len(self.records) + 1
        attempt = {"tool": tool, "arguments": request}
        # A CLI journal fsyncs this exact intent before dispatch. If a response
        # is lost, recovery retains this key and body rather than making a new
        # candidate or spending a second execution budget.
        self._journal("intent", sequence, attempt)
        started = time.monotonic_ns()
        try:
            response = self._call(tool, deepcopy(request))
        except BaseException as exc:
            record = {**attempt, "elapsed_ns": str(time.monotonic_ns() - started),
                      "outcome": "unknown", "error_type": type(exc).__name__,
                      "error": str(exc)}
            self.records.append(record)
            self._journal("error", sequence, record)
            raise
        elapsed = time.monotonic_ns() - started
        self.records.append({"tool": tool, "arguments": request,
                             "response": deepcopy(response), "elapsed_ns": str(elapsed)})
        self._journal("response", sequence, self.records[-1])
        if self.validate and not self._bootstrapping:
            self._validator(self.tools[tool]["outputSchema"]).validate(response)
        if expected_status is not None and response["status"] != expected_status:
            raise QualificationFailure(f"{tool}: expected {expected_status}, got "
                                       + json.dumps(response, ensure_ascii=False))
        return response

    def result(self, tool, arguments):
        return self.call(tool, arguments)["result"]

    def verify_tool_listing(self, listing):
        """Compare the actual MCP request contracts before business calls."""
        if type(listing) is not list:
            raise QualificationFailure("runtime tools/list is not a complete tool array")
        observed = {}
        for row in listing:
            if (type(row) is not dict or type(row.get("name")) is not str
                    or not row["name"] or row["name"] in observed):
                raise QualificationFailure("runtime tools/list has an invalid or repeated tool")
            observed[row["name"]] = row
        extra = sorted(name for name in observed if name.startswith("hia_") and name not in self.tools)
        if extra:
            raise QualificationFailure("runtime tools/list exposes unadvertised HIA tools: " + ", ".join(extra))
        for name, expected in self.tools.items():
            if name not in observed:
                raise QualificationFailure("runtime tools/list is missing HIA tool: " + name)
            actual = observed[name].get("inputSchema")
            # JSON bytes preserve distinctions such as false versus 0 that
            # Python dictionary equality would otherwise conflate. Object
            # member order is immaterial; every schema constraint remains.
            try:
                matches = (type(actual) is dict
                           and json_bytes(actual) == json_bytes(expected["inputSchema"]))
            except (TypeError, ValueError, RecursionError) as exc:
                raise QualificationFailure("runtime tools/list request schema is not valid JSON: " + name) from exc
            if not matches:
                raise QualificationFailure("runtime tools/list request schema differs: " + name)
        return {"scope": "observed_tools_list_inputs", "hia_tools": sorted(self.tools),
                "total_tools": len(observed), "request_schemas_exact": True}





class Session:
    """Tool-only conveniences: no local compiler or artifact store access."""

    def __init__(self, client, *, prefix="qualification"):
        self.client = client
        self.prefix = prefix
        self.sequence = 0
        self.discovery = client.result("hia_describe", {"section": "manifest"})
        self.catalog_sha256 = self.discovery["catalog_sha256"]
        self.manifest = self.read_json(self.discovery["manifest"])
        self.profiles = self.manifest["profiles"]
        self.context = None

    def key(self, label):
        self.sequence += 1
        return f"{self.prefix}/{self.sequence}/{label}"

    def arguments(self, *, mutable=True, context=True, **fields):
        args = {"catalog_sha256": self.catalog_sha256}
        if mutable:
            args["request_key"] = self.key("call")
        if context:
            args["context"] = self.context
        args.update(fields)
        return args

    def read(self, artifact, *, max_bytes=65536):
        if type(max_bytes) is not int or not 512 <= max_bytes <= 65536:
            raise QualificationFailure("artifact page byte limit must be 512..65536")
        output = bytearray()
        cursor = None
        seen_cursors = set()
        while True:
            args = {"catalog_sha256": self.catalog_sha256, "artifact": artifact,
                    "max_bytes": max_bytes}
            if cursor is not None:
                args["cursor"] = cursor
            page = self.client.result("hia_read", args)
            if type(page) is not dict or page.get("artifact") != artifact:
                raise QualificationFailure("artifact page identity changed")
            if type(page.get("content")) is not str or "next_cursor" not in page:
                raise QualificationFailure("artifact page content or cursor is missing")
            try:
                if page.get("encoding") == "utf8":
                    chunk = page["content"].encode("utf-8")
                elif page.get("encoding") == "base64":
                    chunk = base64.b64decode(page["content"], validate=True)
                else:
                    raise QualificationFailure("artifact page encoding is not utf8 or base64")
            except (UnicodeError, ValueError) as exc:
                raise QualificationFailure("artifact page content is not valid encoded bytes") from exc
            if len(chunk) > max_bytes:
                raise QualificationFailure("artifact page exceeded its requested byte limit")
            # The final page has the same total-byte bound as every earlier
            # page. Check before allocation and before accepting completion.
            if len(output) + len(chunk) > 8 * 1024 * 1024:
                raise QualificationFailure("artifact read exceeded declared maximum")
            output.extend(chunk)
            cursor = page["next_cursor"]
            if cursor is None:
                break
            if type(cursor) is not str or cursor in seen_cursors:
                raise QualificationFailure("artifact page cursor is invalid or repeated")
            if not chunk:
                raise QualificationFailure("artifact page made no byte progress")
            seen_cursors.add(cursor)
        if sha256(output).hexdigest() != artifact["sha256"]:
            raise QualificationFailure("artifact pages do not match the issued digest")
        return bytes(output)

    def read_json(self, artifact):
        return json.loads(self.read(artifact))

    def artifact(self, content):
        text = content if isinstance(content, str) else json_bytes(content).decode("utf-8")
        return self.client.result("hia_artifact", self.arguments(context=False,
            artifact_profile=self.profiles["artifact"],
            source={"kind": "utf8", "text": text}))["artifact"]

    def freeze(self, workload, *, baseline=None, objective=None, budget=None):
        if objective is None:
            objective = {"schema": "hepta.hia.agent.objective.v1", "metric": "artifact_bytes",
                "required_claims": ["core_admission", "encoding_check"],
                "allow_unchanged": True, "min_improvement_ratio": 0.0}
        cost = {"schema": "hepta.hia.agent.cost-policy.v1", "external_costs": {
            "model_tokens": None, "model_wall_ns": None, "discovery_wall_ns": None},
            "external_costs_complete": False, "expected_invocations": "0"}
        limits = {"max_candidates": 128, "max_model_tokens": 0,
            "max_total_wall_ms": 600000, "max_native_wall_ms": 10000,
            "max_memory_bytes": "536870912", "cost_policy": self.artifact(cost)}
        if budget:
            limits.update(budget)
        result = self.client.result("hia_context", self.arguments(context=False,
            compiler_profile=self.profiles["compiler"], target_profile=self.profiles["target"],
            baseline_program=baseline, workload=self.artifact(workload),
            objective=self.artifact(objective), budget=limits))
        self.context = result["context"]
        return result

    def import_program(self, document, *, format="core-json"):
        source = self.artifact(document)
        return self.client.result("hia_candidate", self.arguments(change={
            "kind": "import", "format": format, "source": source}))["candidate"]

    @property
    def backend(self):
        return self.discovery["backend_profiles"][0]

    def verify(self, candidate, *, base=None, subject=None, claims=None):
        if subject is None:
            subject = {"kind": "core"}
        if claims is None:
            claims = ["core_admission"]
        return self.client.result("hia_verify", self.arguments(candidate=candidate,
            base_program=base, validation_profile=self.profiles["validation"],
            subject=subject, claims=claims))

    def emit(self, candidate, *, receipts=(), codegen=None, kind="shared"):
        if codegen is None:
            codegen = {"kind": "canonical", "lowering_profile": self.profiles["lowering"]}
        return self.client.result("hia_emit", self.arguments(candidate=candidate,
            backend_profile=self.backend, output_kind=kind, codegen=codegen,
            verification_receipts=list(receipts)))

    def encoding(self, candidate, build):
        return self.verify(candidate, subject={"kind": "native_artifact",
            "backend_profile": self.backend, "native_artifact": build["native_artifact"],
            "build_receipt": build["build_receipt"]}, claims=["encoding_check"])

    def evaluate(self, baseline, candidate, *, receipts):
        return self.client.result("hia_evaluate", self.arguments(
            baseline_artifact=baseline["native_artifact"],
            candidate_artifact=candidate["native_artifact"],
            build_receipt=candidate["build_receipt"], verification_receipts=list(receipts)))


def scripted_loop(session, *, target_slot="qualification", source_format="core-json"):
    """Exercise a client-selected simplification through the declared intake.

    The original Core-JSON scene is retained. The v2 scene additionally checks
    the twelfth tool's keyed slot snapshot after the same real rollback.
    """
    if not isinstance(target_slot, str) or not re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9_.:/-]{0,191}", target_slot):
        raise ValueError("a bounded HIA target slot is required")
    if source_format not in ("core-json", "hia-asm.v2"):
        raise ValueError("qualification source format must be core-json or hia-asm.v2")
    author = add_assembly_v2 if source_format == "hia-asm.v2" else add_program
    objective = {"schema": "hepta.hia.agent.objective.v1", "metric": "artifact_bytes",
        "required_claims": ["core_admission", "behavior_equivalence", "encoding_check"],
        "allow_unchanged": True, "min_improvement_ratio": 0.0}
    session.freeze(exhaustive_u8_workload())
    # GNU ld's page layout can keep the full shared-file size unchanged when a
    # few instructions disappear. This explicit synthetic redundancy crosses a
    # page boundary, so the selected artifact_bytes metric measures real file
    # savings instead of silently substituting instruction/text size.
    baseline = session.import_program(author(redundant_additions=128), format=source_format)
    session.freeze(exhaustive_u8_workload(), baseline=baseline, objective=objective)
    candidate = session.import_program(author(optimized=True), format=source_format)
    view = session.client.result("hia_inspect", session.arguments(mutable=False,
        program=baseline, view="summary"))
    session.read_json(view["view_artifact"])
    baseline_check = session.verify(baseline)
    candidate_check = session.verify(candidate, base=baseline,
        claims=["core_admission", "behavior_equivalence"])
    if any(check["status"] != "proved" for check in candidate_check["checks"]):
        raise QualificationFailure("the complete scalar-u8 transformation domain was not proved")
    baseline_build = session.emit(baseline, receipts=[baseline_check["verification_receipt"]])
    candidate_build = session.emit(candidate, receipts=[candidate_check["verification_receipt"]])
    encoded = session.encoding(candidate, candidate_build)
    receipts = [candidate_check["verification_receipt"], encoded["verification_receipt"]]
    evaluation = session.evaluate(baseline_build, candidate_build, receipts=receipts)
    if not evaluation["planned_workload_complete"]:
        raise QualificationFailure("full u8 workload did not complete")
    if evaluation["outcome"] != "improved":
        raise QualificationFailure("explicit redundant arithmetic removal did not reduce artifact size")
    adoption = session.client.result("hia_adopt", session.arguments(target_slot=target_slot,
        expected_current={"generation": "0", "epoch": "0"},
        candidate_artifact=candidate_build["native_artifact"],
        evaluation_receipt=evaluation["evaluation_receipt"], verification_receipts=receipts))
    stale = session.client.call("hia_adopt", session.arguments(target_slot=target_slot,
        expected_current={"generation": "0", "epoch": "0"},
        candidate_artifact=candidate_build["native_artifact"],
        evaluation_receipt=evaluation["evaluation_receipt"], verification_receipts=receipts),
        expected_status="rejected")
    rollback = session.client.result("hia_rollback", session.arguments(target_slot=target_slot,
        expected_current=adoption["current"], retained_generation=adoption["previous"]["generation"],
        reason="qualification restores retained baseline"))
    result = {"baseline": baseline, "candidate": candidate, "baseline_build": baseline_build,
        "candidate_build": candidate_build, "evaluation": evaluation,
        "adoption": adoption, "stale_adoption": stale, "rollback": rollback,
        "measurements": session.read_json(evaluation["measurements"]),
        "full_cost_ledger": session.read_json(evaluation["full_cost_ledger"])}
    if source_format == "hia-asm.v2":
        snapshot = session.client.result("hia_slot_status", session.arguments(
            context=False, target_slot=target_slot))
        if (snapshot.get("present") is not True
                or snapshot.get("current") != rollback["current"]
                or snapshot.get("active_artifact") != baseline_build["native_artifact"]):
            raise QualificationFailure("v2 slot snapshot did not retain the rolled-back baseline")
        result["slot_status"] = snapshot
        result["source_format"] = source_format
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-root", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--campaign-id", required=True,
        help="Explicit campaign identity, bound to request keys and the adoption slot; reuse only to observe original requests")
    parser.add_argument("--mcp-command-json", help="Administrator-provided JSON argv for actual runtime")
    parser.add_argument("--cwd", type=Path, default=ROOT)
    parser.add_argument("--source-format", choices=("core-json", "hia-asm.v2"), default="core-json")
    parser.add_argument("--contract-source", choices=("retained-catalog", "compact-discovery"),
                        default="retained-catalog",
                        help="Read the local catalog, or discover exact schemas through describe/read only")
    args = parser.parse_args(argv)
    try:
        binding = campaign_binding(args.campaign_id)
    except ValueError as exc:
        parser.error(str(exc))
    started = time.monotonic_ns()
    transport = None
    temporary = None
    service = None
    client = None
    journal_stream = None
    report_stream = None
    report = {"schema": "hepta.hia.agent.qualification.v1", "status": "started",
              "campaign": binding,
              "contract_source": args.contract_source,
              "client_source_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
              "calls": [], "formal_endpoint_qualified": False,
              "tools_list_contract": None,
              "current_agent_tool_discovery_established": False}

    def save_report():
        if report_stream is not None:
            report_stream.seek(0)
            json.dump(report, report_stream, indent=2, ensure_ascii=False)
            report_stream.write("\n")
            report_stream.truncate()
            report_stream.flush()
            os.fsync(report_stream.fileno())

    def journal(event):
        journal_stream.write(json_bytes(event) + b"\n")
        journal_stream.flush()
        os.fsync(journal_stream.fileno())

    try:
        # Refuse existing evidence before starting a transport or opening the
        # service store. A replay uses the same campaign and a new output path.
        args.output.parent.mkdir(parents=True, exist_ok=True)
        report_stream = args.output.open("x", encoding="utf-8")
        os.fchmod(report_stream.fileno(), 0o600)
        journal_path = args.output.with_name(args.output.name + ".calls.jsonl")
        journal_stream = journal_path.open("xb")
        os.fchmod(journal_stream.fileno(), 0o600)
        report["call_journal"] = str(journal_path)
        save_report()
        if args.mcp_command_json:
            command = json.loads(args.mcp_command_json)
            if not isinstance(command, list) or not command or not all(isinstance(x, str) for x in command):
                parser.error("--mcp-command-json must be a nonempty JSON array of argv strings")
            transport = MCPStdio(command, cwd=args.cwd)
            listing = transport.list_tools()
            mode = "actual_hepta_runtime_stdio_mcp"
            report["mode"] = mode
            report["tools_list"] = listing
            client = ToolClient(transport.call, journal=journal,
                catalog_path=None if args.contract_source == "compact-discovery" else CATALOG_PATH)
            report["tools_list_contract"] = client.verify_tool_listing(listing)
        else:
            from hepta.hia_agent_service import HIAAgentService
            if args.state_root is None:
                temporary = tempfile.TemporaryDirectory(prefix="hia-agent-qualification-")
                args.state_root = Path(temporary.name)
            service = HIAAgentService(args.state_root)
            client = ToolClient(service.call, journal=journal,
                catalog_path=None if args.contract_source == "compact-discovery" else CATALOG_PATH)
            listing = []
            mode = "in_process_domain_service"
        report["mode"] = mode
        session = Session(client, prefix=binding["request_prefix"])
        result = scripted_loop(session, target_slot=binding["target_slot"], source_format=args.source_format)
        report.update({"status": "passed", "mode": mode,
            "elapsed_ns": str(time.monotonic_ns() - started),
            "tool_names_observed": sorted({record["tool"] for record in client.records}),
            "tool_call_count": len(client.records), "catalog_sha256": session.catalog_sha256,
            "tools_list": listing, "scenario": result, "calls": client.records,
            "compact_discovery": client.compact_discovery,
            "claims": {"scripted_integration_observed": True,
                "fresh_model_learning_test_performed": False,
                "model_training_exposure_known": False,
                "universal_backend_refinement_proved": False,
                "net_optimization_benefit_proved": False}})
        save_report()
        print(json.dumps({"status": "passed", "mode": mode,
                          "campaign": binding, "calls": len(client.records),
                          "output": str(args.output)}))
    except BaseException as exc:
        report.update(status="failed", error_type=type(exc).__name__, error=str(exc),
                      elapsed_ns=str(time.monotonic_ns() - started))
        raise
    finally:
        if client is not None:
            report["calls"] = client.records
            report["tool_call_count"] = len(client.records)
        if transport is not None:
            report["mcp_initialize"] = transport.initialized
            report["mcp_protocol_records"] = transport.protocol_records
        try:
            save_report()
        finally:
            if journal_stream is not None:
                journal_stream.close()
            if report_stream is not None:
                report_stream.close()
            if transport is not None:
                transport.close()
            if service is not None:
                service.close()
            if temporary is not None:
                temporary.cleanup()


if __name__ == "__main__":
    main()
