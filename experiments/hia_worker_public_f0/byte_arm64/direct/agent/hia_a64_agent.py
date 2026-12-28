# Copyright 2026 TrillionniumFoundation. SPDX-License-Identifier: Apache-2.0
"""Local MCP stdio service for bounded HIA byte graphs. The target is never run."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
import tempfile

PROTOCOL = "2025-06-18"
FRAME = 65536
DIRECT = Path("experiments/hia_worker_public_f0/byte_arm64/direct")
PINS = {
    "front": "54262137ce4fc7a930f950fa9bf7480a40782436bb69b57c7e624ce2efc79700",
    "reference": "6639538864b50c149aa0432b23f8c63858a1402f032ca6bbc1fcab1ab0a624ed",
    "a64proof": "6a80ac14a2577ea97af436668a6afe783710e4569c86bcf97bd8819299d535f8",
}
HEADER = """hia-asm.v2 hepta.hia.program.v9 byte_map
fn transform(x:u8) -> (u8) effects() entry(start)
block start(*)
"""
BASELINE = HEADER + """  a:u8 = const() {"value":200}
  b:u8 = int.add.wrap(x,a)
  c:u8 = const() {"value":97}
  y:u8 = int.add.wrap(b,c)
  ret(y)
end
"""
CANDIDATE = HEADER + """  k:u8 = const() {"value":41}
  y:u8 = int.add.wrap(x,k)
  ret(y)
end
"""
GRAPH = HEADER + """  square:u8 = call(x) {"function":"square"}
  choose:bool = compare.gt(square,x)
  branch choose take(square) other(x)
block take(a:u8)
  ret(a)
block other(b:u8)
  ret(b)
end
fn square(v:u8) -> (u8) effects() entry(start)
block start(*)
  p:u8 = int.mul.wrap(v,v)
  ret(p)
end
"""
LIMITS = dict(encoding="Printable ASCII and LF only, including a final LF. Use exact example spacing.",
              max_source_bytes=4096, header=HEADER, identifiers="[A-Za-z_][A-Za-z_0-9]{0,23}",
              max_functions=4, max_blocks_per_function=6, max_ops_per_function=24,
              max_calls_per_function=3, parameters="1..3 u8 or bool, one result, no effects",
              control="ret, jump, branch. Only forward edges and calls. f0 is reserved.",
              operations="const, int.{add,sub,mul}.wrap, bit.{xor,and,or,not}, "
                         "compare.{eq,ne,lt,le,gt,ge}, bool.{and,or,not}, select, call",
              domain="transform(x:u8) -> u8, all 256 scalar inputs")
SCOPE = dict(target="linux-aarch64", host="linux-x86_64", target_executed=False, target_emulated=False,
             artifact_returned=False, adopted=False, release_authority=False, benchmarked=False,
             proof="Z3 checks decoded function bodies against typed records. "
                   "The normalizer and decoder are trusted. The fixed caller and OS are outside the proof.",
             equivalence="Complete Core return values for u8. No timing or whole-language claim.")


class Refused(ValueError):
    """Only bounded, non-source diagnostics can be returned to a client."""
    def __init__(self, reason, diagnostic=None):
        super().__init__(reason)
        self.details = {}
        code = getattr(diagnostic, "code", None)
        if type(code) is str and re.fullmatch("E_HIA_[A-Z0-9_]{1,48}", code):
            self.details["code"] = code
        line = getattr(diagnostic, "line", None)
        if type(line) is int and 1 <= line <= 4096:
            self.details["line"] = line


def digest(raw):
    return sha256(raw).hexdigest()


def source_bytes(text):
    if (type(text) is not str or not len(HEADER) < len(text) <= 4096 or
            not text.startswith(HEADER) or not text.endswith("\n") or
            re.fullmatch(r"[ -~\n]+", text) is None):
        raise Refused("invalid_source_envelope")
    return text.encode("ascii")


class Compiler:
    """A host may approve only the pre-existing pinned compiler self-test."""
    def __init__(self, seed):
        self.seed = seed
        self.context = None

    def _build(self):
        if self.context is not None:
            return
        root = Path.cwd().resolve()
        direct = root / DIRECT
        if any(k.startswith("HEPTA_HIA_") for k in os.environ):
            raise Refused("ambient_helper_selection")
        for name, pin in PINS.items():
            path = direct / (name + ".py")
            if path.resolve(strict=True) != path or digest(path.read_bytes()) != pin:
                raise Refused("unapproved_driver")
        sys.path[:0] = [str(direct), str(root)]
        import front
        import reference
        import a64proof
        for module in (front, reference, a64proof):
            if Path(module.__file__) != direct / (module.__name__ + ".py"):
                raise Refused("unapproved_driver")
        with tempfile.TemporaryDirectory(prefix="hia-tool-build-") as work:
            tools, context, metadata = front.build(root, self.seed, work, controls=True)
        native, _, _, model = context
        if metadata["pack_refusals"] != 13 or {k: digest(v) for k, v in tools.items()} != front.TOOLS:
            raise Refused("compiler_identity")
        self.context = (tools, native, model, front, reference, a64proof)

    def _check(self, source):
        self._build()
        tools, native, model, front, reference, proof = self.context
        from hepta.hia_agent_assembly import assemble_program
        try:
            program = assemble_program(source)
            normalized = reference.encode(program)
        except ValueError as exc:
            raise Refused("source_outside_profile", exc) from None
        # Both compiled HIA tools receive the original bytes unchanged. Their
        # outputs remain data throughout this process.
        with tempfile.TemporaryDirectory(prefix="hia-tool-check-") as work:
            wire = front.run(tools, native, work, "wire", source)
            if wire != normalized:
                raise Refused("wire_mismatch")
            image = front.run(tools, native, work, "a64", source)
        verified = proof.verify_program(program, image)
        if (verified["wire"] != digest(wire) or verified["elf"] != digest(image)
                or verified["core"] != program.sha256 or verified["counterexamples"] != "unsat"):
            raise Refused("evidence_mismatch")
        limits = model.bounds(program)
        outputs, ticks = model.domain(program, limits)
        if len(outputs) != 256 or verified["entry_stack_bound"] != 128 * limits["max_call_depth"]:
            raise Refused("incomplete_domain_or_stack")
        result = dict(source_sha256=digest(source), core_sha256=program.sha256,
                      wire_sha256=digest(wire), elf_sha256=digest(image), outputs_sha256=digest(outputs),
                      inputs_checked=256, vm_ticks=ticks, elf_bytes=len(image),
                      function_words=verified["words"], stack_bound_bytes=verified["entry_stack_bound"],
                      records=verified["records"], instance_obligations=verified["obligations"],
                      shared_frame_lemmas=verified["shared_frame_lemmas"], solver=verified["z3"],
                      refinement_counterexamples=verified["counterexamples"])
        subjects = dict(source=source, core=program.canonical_bytes, wire=wire, elf=image, outputs=outputs)
        return result, subjects

    def call(self, method, args):
        if method == "hia_a64_examples":
            return dict(compiler_enabled=self.seed is not None, limits=LIMITS,
                        examples=dict(baseline=BASELINE, candidate=CANDIDATE, forward_call=GRAPH),
                        hint="Check the baseline first. Reuse its source_sha256 as expected_baseline_sha256. "
                             "200 + 97 wraps to 41. Compare both complete functions.")
        if self.seed is None:
            raise Refused("compiler_disabled")
        if method == "hia_a64_check":
            result, _ = self._check(source_bytes(args["source"]))
            return dict(status="verified", compilers=self.context[3].TOOLS, subject=result)
        if method != "hia_a64_compare":
            raise Refused("unknown_tool")
        original = source_bytes(args["baseline"])
        proposed = source_bytes(args["candidate"])
        if args.get("expected_baseline_sha256", digest(original)) != digest(original):
            raise Refused("stale_baseline")
        before, left = self._check(original)
        after, right = self._check(proposed)
        identity = {key: value == right[key] for key, value in left.items()}
        differences = [i for i in range(256) if left["outputs"][i] != right["outputs"][i]]
        counterexample = None
        if differences:
            x = differences[0]
            counterexample = dict(input=x, baseline=left["outputs"][x], candidate=right["outputs"][x])
        delta = {key: after[key] - before[key] for key in ("elf_bytes", "function_words", "stack_bound_bytes")}
        return dict(status="different" if differences else "equivalent", compilers=self.context[3].TOOLS,
                    baseline=before, candidate=after, identical=identity, inputs_compared=256,
                    differing_inputs=len(differences), first_counterexample=counterexample,
                    candidate_minus_baseline=delta)


def tool(name, description, required, optional=None):
    fields = {key: {"type": "string", "maxLength": 4096, "description": "Complete HIA v9 byte_map source"}
              for key in required}
    fields.update(optional or {})
    return dict(name=name, description=description,
                inputSchema=dict(type="object", required=required, properties=fields, additionalProperties=False),
                annotations=dict(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False))


TOOLS = [
    tool("hia_a64_examples", "Return the exact bounded grammar, valid examples and local approval state.", []),
    tool("hia_a64_check", "Validate a pure HIA byte function, verify its A64 image and check all 256 Core returns.",
         ["source"]),
    tool("hia_a64_compare", "Compare immutable baseline and candidate functions for exact u8 equivalence and size.",
         ["baseline", "candidate"], {"expected_baseline_sha256": {"type": "string", "pattern": "^[a-f0-9]{64}$"}}),
]


def _arguments(params):
    if set(params) - {"name", "arguments"}:
        return None
    args = params.get("arguments", {})
    if type(args) is not dict:
        return None
    for item in TOOLS:
        if item["name"] != params.get("name"):
            continue
        schema = item["inputSchema"]
        if not set(schema["required"]) <= args.keys() <= schema["properties"].keys():
            return None
        if any(type(v) is not str or len(v) > 4096 for v in args.values()):
            return None
        pin = args.get("expected_baseline_sha256")
        if pin is not None and not re.fullmatch("[a-f0-9]{64}", pin):
            return None
        return item["name"], args
    return None


def error(token, code, message):
    return dict(jsonrpc="2.0", id=token, error=dict(code=code, message=message))


def compact(value):
    return json.dumps(value, ensure_ascii=True, separators=(",", ":"), sort_keys=True, allow_nan=False)


def _pairs(fields):
    result = {}
    for key, value in fields:
        if key in result:
            raise ValueError("duplicate JSON member")
        result[key] = value
    return result


def _bad_number(_):
    raise ValueError("unsupported JSON number")


class Session:
    def __init__(self, compiler):
        self.compiler = compiler
        self.phase = "new"

    def handle(self, raw):
        try:
            doc = json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs,
                             parse_float=_bad_number, parse_constant=_bad_number)
        except (ValueError, RecursionError):
            return error(None, -32700, "Parse error")
        if (type(doc) is not dict or doc.get("jsonrpc") != "2.0" or type(doc.get("method")) is not str
                or set(doc) - {"id", "jsonrpc", "method", "params"}):
            return error(None, -32600, "Invalid Request")
        method, params = doc["method"], doc.get("params", {})
        if "id" not in doc:
            if method == "notifications/initialized" and params == {} and self.phase == "initializing":
                self.phase = "ready"
            return None
        token = doc["id"]
        if not ((type(token) is int and abs(token) < 2**53) or
                (type(token) is str and re.fullmatch(r"[-a-zA-Z0-9_:.]{1,64}", token))):
            return error(None, -32600, "Invalid Request")
        bad = error(token, -32602, "Invalid params")
        if type(params) is not dict:
            return bad
        # rmcp injects a progress token even for a one-page list request.
        # Transport metadata is never part of the checked tool arguments.
        if "_meta" in params:
            meta = params.pop("_meta")
            if type(meta) is not dict or set(meta) - {"progressToken"}:
                return bad
            if "progressToken" in meta:
                progress = meta["progressToken"]
                if not ((type(progress) is int and abs(progress) < 2**53) or
                        (type(progress) is str and len(progress) <= 256)):
                    return bad
        if method == "initialize" and self.phase == "new":
            client = params.get("clientInfo")
            if (type(params.get("protocolVersion")) is not str or type(params.get("capabilities")) is not dict
                    or type(client) is not dict or any(type(client.get(key)) is not str for key in ("name", "version"))):
                return bad
            self.phase = "initializing"
            result = dict(protocolVersion=PROTOCOL, capabilities={"tools": {"listChanged": False}},
                          serverInfo={"name": "hia-direct-a64-local", "version": "1.0"},
                          instructions="Call hia_a64_examples first. This service accepts source strings only.")
        elif method == "ping" and not params:
            result = {}
        elif self.phase != "ready":
            return error(token, -32002, "Session not ready")
        elif method == "tools/list":
            if params:
                return bad
            result = dict(tools=TOOLS)
        elif method == "tools/call":
            validated = _arguments(params)
            if validated is None:
                return bad
            try:
                data = self.compiler.call(*validated)
            except Refused as exc:
                data = dict(status="refused", reason=exc.args[0], **exc.details)
            except Exception:
                # Never echo compiler diagnostics, local paths, source, or image data.
                data = dict(status="hold", reason="qualification_incomplete")
            payload = dict(schema="hia.direct.a64-tool.v1", scope=SCOPE, **data)
            result = dict(isError="reason" in payload, structuredContent=payload,
                          content=[dict(type="text", text=compact(payload))])
        else:
            return error(token, -32601, "Method not found")
        return dict(jsonrpc="2.0", id=token, result=result)


def serve(instream, outstream, compiler):
    session = Session(compiler)
    while raw := instream.readline(FRAME + 1):
        if len(raw) > FRAME or not raw.endswith(b"\n"):
            outstream.write((compact(error(None, -32700, "Invalid frame")) + "\n").encode())
            outstream.flush()
            return 2
        response = session.handle(raw)
        if response is not None:
            outstream.write((compact(response) + "\n").encode())
            outstream.flush()
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--approve-compiler-selftest", action="store_true",
                        help="allow the pinned local compiler checks for this process")
    parser.add_argument("--seed", type=Path, help="host-supplied absolute path of the verified compiler seed")
    args = parser.parse_args()
    if not sys.flags.isolated or not sys.flags.dont_write_bytecode or sys.flags.optimize:
        parser.error("run with python -I -B")
    if args.approve_compiler_selftest != (args.seed is not None) or (args.seed and not args.seed.is_absolute()):
        parser.error("use both --approve-compiler-selftest and --seed /absolute/path, or neither")
    return serve(sys.stdin.buffer, sys.stdout.buffer, Compiler(args.seed))


if __name__ == "__main__":
    sys.exit(main())
