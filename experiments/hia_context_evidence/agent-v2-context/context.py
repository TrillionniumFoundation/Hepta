"""Opt-in, read-only study server. Six pinned preview tools and two context tools."""
import argparse
from hashlib import sha256
from pathlib import Path
import signal
import subprocess
import sys
import time
from types import ModuleType

HERE = Path(__file__).resolve().parent
PREVIEW = "917e41f773089e14ee3b4a7a9b4a373fcca207fe8ec11e081630c77a1f540992"
TRIAL = "b244f6b4acc30ffc724d7bee2ca29a37f0008ab1dca1bf51db8c6bebfde37c7b"
PROOFS = "796f5700e7aeb08060b80340c52f8d9510b33d04f3e8023032cc5bb8df8a512c"
PLAN = "9d79d2a80d474af87b1ba77fb1087b92b7e0f5167e3ffe9e633fdcb873cd95b1"
CONTRACTS = "hia_context_contracts"
EXPAND = "hia_context_expand"


def digest(data):
    return sha256(data).hexdigest()


def module(path, pin):
    if path != path.resolve(strict=True) or not path.is_file():
        raise ValueError("ordinary file required")
    blob = path.read_bytes()
    if digest(blob) != pin:
        raise ValueError("study dependency changed")
    obj = ModuleType(path.stem)
    obj.__file__ = str(path)
    sys.modules[path.stem] = obj
    exec(compile(blob, str(path), "exec"), vars(obj))
    return obj


p = module(HERE.parent / "agent-stdio/preview.py", PREVIEW)
pin = {"type": "string", "pattern": p.PIN}
schemas = {
    CONTRACTS: p.obj({}),
    EXPAND: p.obj({
        "source": {"type": "string", "minLength": 1, "maxLength": 32768,
                   "description": "Exact inline wrap-u64 trial text. At most 32768 UTF-8 bytes."},
        "expected_source_sha256": {**pin, "description": "SHA-256 of these exact authored UTF-8 bytes."},
        "expected_core_sha256": {**pin, "description": "Previously trusted canonical Core SHA-256."},
    }),
}
descriptions = {
    CONTRACTS: "Read native machine-plan choices and the full proof contract; get a pinned wrap-u64 example. No plan acceptance or proof.",
    EXPAND: "Opt in to wrap-u64 spelling. Return exact ordinary assembly and source map after source and Core pins agree. SSA errors include rejected expansion for repair only.",
}


def context_catalog(modern):
    return [{"name": name, "description": descriptions[name], "inputSchema": schema,
             **({"outputSchema": p.outputs()} if modern else {}),
             "annotations": {"readOnlyHint": True, "destructiveHint": False,
                             "idempotentHint": True, "openWorldHint": False}}
            for name, schema in schemas.items()]


def contracts(trial):
    from hepta import hia_proof_contract as pc
    p.trusted_bytes(Path(pc.__file__), PROOFS)
    service = p.a.Service()
    if service.forms["source_sha256"] != PLAN:
        raise ValueError("machine-plan module changed")
    raw = p.example.encode()
    verified, _ = service.admit(raw)
    sample = trial.compress(raw)
    return {"machine_plan_choices": service.forms,
            "machine_plan_submission": False, "proof_contract": pc.proof_contract_description(),
            "proof_source": pc.__name__, "proof_source_sha256": PROOFS, "proof_run": False,
            "dialect": trial.LANG, "trial_sha256": TRIAL, "official_syntax_extension": False,
            "example": {"name": EXPAND, "arguments": {"source": sample.decode(),
                        "expected_source_sha256": digest(sample), "expected_core_sha256": verified.sha256}},
            "example_expanded_sha256": digest(raw)}


def expand(trial, args):
    raw = args["source"].encode()
    p.a.need(len(raw) <= p.a.SOURCE_LIMIT, "E_SOURCE_SIZE", "trial")
    p.a.need(digest(raw) == args["expected_source_sha256"], "E_AUTHORED_SOURCE", "trial")
    p.a.need(trial.MARKER.search(raw), "E_WRAP_REQUIRED", "trial")
    try:
        checked, expanded, mapping = trial.translate(raw, opt_in=True)
    except trial.CoreRefusal as failure:
        extra = {}
        if failure.details["code"] == "E_HIA_SSA":
            # Diagnostic input only. Never represented as a checked candidate.
            rejected = trial.Expansion(raw, trial.lines(raw)).output
            p.a.need(len(rejected) <= p.a.SOURCE_LIMIT, "E_EXPANDED_SIZE", "trial")
            extra = {"rejected_expansion": rejected.decode(), "rejected_sha256": digest(rejected)}
        raise p.a.Refused("E_EXPANDED_ASSEMBLY", "trial", authored=failure.details,
                          core_checked=False, **extra) from failure
    except trial.Refused as failure:
        raise p.a.Refused("E_WRAP_SYNTAX", "trial", authored=failure.details) from failure
    except trial.official.HIAProgramRejected as failure:
        result = trial.official.diagnose_assembly(raw)
        raise p.a.Refused("E_AUTHORED_SYNTAX", "trial", authored=result["diagnostic"]) from failure
    p.a.need(len(expanded) <= p.a.SOURCE_LIMIT, "E_EXPANDED_SIZE", "trial")
    p.a.need(checked.sha256 == digest(checked.canonical_bytes) ==
             mapping["core_sha256"] == args["expected_core_sha256"], "E_CORE_BINDING", "trial")
    p.a.need(digest(expanded) == mapping["expanded_sha256"] and digest(raw) == mapping["source_sha256"]
             and trial.compress(expanded) == raw, "E_SPELLING_ROUNDTRIP", "trial")
    return {"assembly": expanded.decode(), "mapping": mapping, "core_checked": True,
            "trial_sha256": TRIAL, "proof_run": False}


def worker(root):
    try:
        raw = sys.stdin.buffer.read(256 * 1024 + 1)
        verify = p.setup(root)
        trial = module(HERE.parent / "syntax-trial/trial.py", TRIAL)
        req = p.a.parse_request(raw)
        name, args = req["name"], req["arguments"]
        if set(req) != {"name", "arguments"} or not p.valid(args, schemas[name]):
            return 2
        sys.stdout.buffer.write(b"!")
        sys.stdout.buffer.flush()
        scanning = [False]
        sys.addaudithook(lambda event, data: None if scanning[0] else p.audit(event, data))
        try:
            result = contracts(trial) if name == CONTRACTS else expand(trial, args)
            output = p.a.envelope(True, result=result)
        except p.a.Refused as exc:
            output = p.a.envelope(False, diagnostic=exc.record)
        except Exception:
            output = p.refuse("E_CHECK_FAILED", "validation")
        scanning[0] = True
        verify()
        if len(p.a.wire(output)) > p.RESULT_LIMIT:
            output = p.refuse("E_RESPONSE_SIZE", "response")
        sys.stdout.buffer.write(p.a.wire(output))
        return 0
    except Exception:
        return 2


class ContextJob(p.Job):
    def __init__(self, root, raw, token):
        self.pending, self.token = memoryview(raw), token
        self.received = bytearray()
        self.deadline = time.monotonic() + p.DEADLINE
        self.p = subprocess.Popen(
            [sys.executable, "-I", "-S", "-B", str(HERE / "context.py"),
             "--worker", "--checkout", str(root)], env=p.ENV,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            bufsize=0, start_new_session=True)


class ContextServer(p.Server):
    def send(self, **data):
        result = data.get("result", {})
        if "tools" in result:
            result["tools"].extend(context_catalog(self.modern))
        if "serverInfo" in result:
            result["serverInfo"]["name"] = "hepta-context-study"
            result["instructions"] += " Use hia_context_contracts for wrap-u64, plan choices and proof scope."
        return super().send(**data)

    def message(self, req):
        # Original calls, notifications, initialization and invalid frames stay with preview.
        params = req.get("params") if type(req) is dict else None
        if (self.phase != "ready" or type(params) is not dict or req.get("method") != "tools/call"
                or type(params.get("name")) is not str or params["name"] not in schemas
                or req.get("jsonrpc") != "2.0" or set(req) != {"jsonrpc", "method", "params", "id"}
                or not p.identifier(req["id"]) or req["id"] in self.active
                or type(params.get("_meta", {})) is not dict):
            return super().message(req)
        name, args, ident = params["name"], params.get("arguments", {}), req["id"]
        token = params.get("_meta", {}).get("progressToken")
        if (set(params) - {"name", "arguments", "_meta"} or token is not None and not p.identifier(token)
                or not p.valid(args, schemas[name])):
            return self.error(ident, -32602, "Arguments do not match inputSchema")
        if len(self.active) >= p.MAX_ACTIVE:
            return self.error(ident, -32001, "Two preview workers already active")
        raw = p.a.wire({"name": name, "arguments": args})
        if len(raw) > p.a.REQUEST_LIMIT:
            return self.answer(ident, p.refuse("E_REQUEST_SIZE"))
        try:
            self.active[ident] = ContextJob(self.root, raw, token)
        except OSError:
            self.answer(ident, p.refuse("E_WORKER", "isolation"))


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--checkout", type=Path, required=True)
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        return worker(args.checkout)
    try:
        p.setup(args.checkout)
        p.trusted_bytes(HERE.parent / "syntax-trial/trial.py", TRIAL)
    except Exception:
        print("Frozen checkout or launcher rejected.", file=sys.stderr)
        return 2
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    try:
        ContextServer(args.checkout).run()
    except (BrokenPipeError, KeyboardInterrupt):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
