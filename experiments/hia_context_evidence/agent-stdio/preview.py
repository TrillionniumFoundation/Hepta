"""Offline, process-isolated MCP adapter for the frozen read-only Agent contract."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import select
import signal
import subprocess
import sys
import time
from types import ModuleType

HERE = Path(__file__).resolve().parent
SIBLING = HERE.parent / "agent-contract"
HEAD = "9628db1b819d5b7c1d2ea5fdb2836c347795802a"
TREE = "3ebe6be0cb2ca01acc51ec17948ee789435dc85d"
INVENTORY = "93c696233fdc50e50dbf1175f5b469d5bea9e2203e77cc5f1770144a4038b6cc"
CONTRACT = "fe729756ce8882173ac86501f5f4ba22bc04620135a3b3bcffbbb0bdf0583e63"
EXAMPLE = "91086f9ade3e59a722b2a5f08ef6140d9689fc18c023fb518303a6a91bf95670"
VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26")
MAX_ACTIVE, DEADLINE, RESULT_LIMIT = 2, 45, 512 * 1024
PREFIX = "hepta_preview_"
ENV = {"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C", "HOME": "/dev/null",
       "GIT_OPTIONAL_LOCKS": "0", "GIT_ALLOW_PROTOCOL": "", "GIT_NO_LAZY_FETCH": "1",
       "GIT_NO_REPLACE_OBJECTS": "1", "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1",
       "GIT_CONFIG_COUNT": "2", "GIT_CONFIG_KEY_0": "core.fsmonitor", "GIT_CONFIG_VALUE_0": "false",
       "GIT_CONFIG_KEY_1": "core.hooksPath", "GIT_CONFIG_VALUE_1": "/dev/null",
       "GIT_TERMINAL_PROMPT": "0"}


def trusted_bytes(path, pin):
    if path != path.resolve(strict=True) or not path.is_file():
        raise ValueError("ordinary pinned source required")
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError("source pin mismatch")
    return raw


def trusted_module(path, pin):
    # Compile only the captured, hash-checked Python dependencies, never request data.
    module = ModuleType(path.stem)
    module.__file__ = str(path)
    source = trusted_bytes(path, pin)
    exec(compile(source, str(path), "exec"), vars(module))
    return module


def setup(root):
    global a, example
    if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and __debug__):
        raise ValueError("use -I -S -B")
    if any(k.startswith(("HEPTA_", "HIA_")) and v for k, v in os.environ.items()):
        raise ValueError("ambient selector")
    if not root.is_absolute() or root.resolve(strict=True) != root or root in HERE.parents or root == HERE:
        raise ValueError("external absolute checkout required")
    os.environ.clear()
    os.environ.update(ENV)
    sys.pycache_prefix = os.devnull
    a = trusted_module(SIBLING / "agent_contract.py", CONTRACT)
    example = trusted_bytes(SIBLING / "weighted.hepta", EXAMPLE).decode("utf-8")
    # Isolate this migration in the process-local module. Leave the original CLI intact.
    a.HEAD, a.TREE, a.INVENTORY = HEAD, TREE, INVENTORY
    helper = trusted_module(root / "tools/hia_core_source_identity.py", a.IDENTITY)

    def verify():
        info = helper._source_state()
        a.need((info["head"], info["tree"], info["status"]) == (HEAD, TREE, "")
               and len(info["files"]) == 4604 and a.digest(a.wire(info["files"])) == INVENTORY,
               "E_CHECKOUT", "checkout")

    verify()
    sys.path.insert(0, str(root))
    return verify


def refuse(code, phase="request"):
    return a.envelope(False, diagnostic={"code": code, "phase": phase})


def audit(event, args):
    if event == "open" and args[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND):
        raise PermissionError("write denied")
    if event.startswith(("socket.", "ctypes.", "subprocess.")) or event in {
        "os.system", "os.exec", "os.posix_spawn", "os.fork", "os.spawn", "os.remove",
        "os.rename", "os.mkdir", "os.rmdir", "os.chmod", "os.link", "os.symlink", "os.truncate",
        "mmap.__new__"
    }:
        raise PermissionError("effect denied")


def worker(root):
    # One input, one fresh source capture on either side, no reusable worker state.
    raw = sys.stdin.buffer.read(256 * 1024 + 1)
    try:
        verify = setup(root)
        service = a.Service()
        req = a.parse_request(raw)
        sys.stdout.buffer.write(b"!")  # internal marker after real admission
        sys.stdout.buffer.flush()
        scanning = [False]
        sys.addaudithook(lambda event, args: None if scanning[0] else audit(event, args))
        try:
            output = service.answer(req)
        except Exception:
            output = refuse("E_CHECK_FAILED", "validation")
        scanning[0] = True
        verify()
        if len(a.wire(output)) > RESULT_LIMIT:
            output = refuse("E_RESPONSE_SIZE", "response")
        sys.stdout.buffer.write(a.wire(output))
        sys.stdout.buffer.flush()
        return 0
    except Exception:
        return 2


PAIRS = {"native": "x86_64-unknown-linux-gnu", "aarch64-direct": "aarch64-unknown-linux-gnu",
         "macos-arm64-scalar-object-hosted": "arm64-apple-macos13",
         "android-arm64-scalar-object-hosted": "aarch64-linux-android"}
DESCRIPTIONS = {
    "catalog": "Start here. Discover HIA targets, ABI and opcode declarations. Returns a runnable tool request example. A profile is not admission.",
    "inspect": "Verify inline HIA, recheck canonical Core, emit an object in memory and return hashes. Supply core_path for a source span and, on native x86-64, object offsets.",
    "repair": "Propose one adjacent-letter opcode or SSA use repair against an independently trusted Core digest. SSA requires the original reference source.",
    "apply": "Recompute the repair and compare the entire proposal. Returns candidate_source in memory only. Never writes a file.",
    "package": "Prepare an in-memory single-module interface and package snapshot for Linux x86-64. Supply declared exports.",
    "validate_package": "Recompute and check the entire returned bundle, including source and interface digests. Does not link or run the package.",
}
CORE_PATH = r"^/functions/[0-9]+(?:/(?:[a-z_]+|[0-9]+))*$"
PIN = r"^[0-9a-f]{64}$"
OPCODE = r"^[A-Za-z_][A-Za-z_0-9.]{0,127}$"


def obj(props, required=None):
    return {"type": "object", "properties": props,
            "required": list(props) if required is None else list(required), "additionalProperties": False}


def inputs(action):
    required, optional = a.ACTIONS[action]
    backends = list(PAIRS)
    if action == "catalog":
        backends += ["selfhost", "complete-pipeline-source-object"]
    if action in ("package", "validate_package"):
        backends = ["native"]
    text = {"type": "string", "minLength": 1, "maxLength": a.SOURCE_LIMIT,
            "description": "Inline HIA assembly, UTF-8, at most 32768 bytes."}
    pin = {"type": "string", "pattern": PIN}
    fields = {
        "source": text, "reference": text,
        "backend": {"type": "string", "enum": backends},
        "target": {"type": "string", "enum": sorted({PAIRS.get(k, PAIRS["native"]) for k in backends})},
        "opcode": {"type": "string", "pattern": OPCODE},
        "core_path": {"type": "string", "pattern": CORE_PATH, "maxLength": 512,
                      "description": "Core node identifier, e.g. /functions/0/blocks/0/ops/1."},
        "expected_core_sha256": {**pin, "description": "Trusted SHA-256 of the intended canonical Core."},
        "exports": {"type": "array", "items": {"type": "string", "minLength": 1},
                    "minItems": 1, "uniqueItems": True},
        "proposal": {"type": "object", "description": "Exact result.proposal returned by repair.",
                     "required": ["expected_source_sha256", "expected_core_sha256", "candidate"]},
        "bundle": {"type": "object", "description": "Exact result.bundle returned by package.",
                   "required": ["manifest", "snapshot", "core_sha256", "interface_sha256"]},
    }
    return obj({key: fields[key] for key in (*required, *optional)}, required)


def outputs():
    constants = {"schema": {"const": a.SCHEMA}, "hepta": {"const": HEAD},
                 "executed": {"const": False}, "published": {"const": False},
                 "deployment_authority": {"const": False}}
    properties = {**constants, "ok": {"type": "boolean"}, "result": {"type": "object"},
                  "diagnostic": {"type": "object", "required": ["code", "phase"],
                                 "properties": {"code": {"type": "string"}, "phase": {"type": "string"}}}}
    return {**obj(properties, [*constants, "ok"]),
            "oneOf": [{"properties": {"ok": {"const": True}}, "required": ["result"], "not": {"required": ["diagnostic"]}},
                      {"properties": {"ok": {"const": False}}, "required": ["diagnostic"], "not": {"required": ["result"]}}]}


def catalog(modern):
    return [{"name": PREFIX + action, "description": description, "inputSchema": inputs(action),
             **({"outputSchema": outputs()} if modern else {}),
             "annotations": {"readOnlyHint": True, "destructiveHint": False,
                             "idempotentHint": True, "openWorldHint": False}}
            for action, description in DESCRIPTIONS.items()]


def valid(value, schema):
    if "enum" in schema and value not in schema["enum"]:
        return False
    if schema["type"] == "string":
        return (type(value) is str and schema.get("minLength", 0) <= len(value) <= schema.get("maxLength", 262144)
                and re.fullmatch(schema.get("pattern", r"[\s\S]*"), value) is not None)
    if schema["type"] == "array":
        return (type(value) is list and len(value) >= schema["minItems"]
                and all(valid(item, schema["items"]) for item in value) and len(set(value)) == len(value))
    return (type(value) is dict and set(schema["required"]) <= value.keys()
            and ("properties" not in schema or all(key in schema["properties"] and
                  valid(part, schema["properties"][key]) for key, part in value.items())))


def identifier(v):
    return type(v) is int and abs(v) < 2**53 or type(v) is str and 0 < len(v) <= 128


class Job:
    def __init__(self, root, raw, token):
        self.pending, self.token = memoryview(raw), token
        self.received = bytearray()
        self.deadline = time.monotonic() + DEADLINE
        self.p = subprocess.Popen([sys.executable, "-I", "-S", "-B", str(HERE / "preview.py"),
                                   "--worker", "--checkout", str(root)], env=ENV,
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                  bufsize=0, start_new_session=True)

    def stop(self):
        # Each process has its own session. Reap this exact worker before returning.
        if self.p.returncode is None:
            try:
                os.killpg(self.p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            self.p.wait()
        self.p.stdin.close()
        self.p.stdout.close()

    def feed(self):
        try:
            self.pending = self.pending[os.write(self.p.stdin.fileno(), self.pending[:4096]):]
        except BrokenPipeError:
            self.pending = memoryview(b"")
        if not self.pending:
            self.p.stdin.close()


class Server:
    def __init__(self, root):
        self.root, self.phase, self.modern = root, "fresh", False
        self.active = {}
        self.frame = bytearray()
        self.dropping = False
        self.outbox = bytearray()

    def send(self, **data):
        self.outbox.extend(a.wire({"jsonrpc": "2.0", **data}) + b"\n")
        if len(self.outbox) > 8 * 1024 * 1024:
            raise BrokenPipeError("client backpressure")

    def error(self, ident, code, message):
        self.send(id=ident, error={"code": code, "message": message})

    def answer(self, ident, output):
        if output["ok"] and "profiles" in output["result"]:
            output["result"]["mcp_example"] = {
                "name": PREFIX + "inspect", "arguments": {"backend": "native", "target": PAIRS["native"],
                "source": example, "core_path": "/functions/0/blocks/0/ops/1"}}
            output["result"]["mcp_usage"] = "Use hepta_preview_<action>. Omit action from arguments."
        result = {"isError": not output["ok"], "content": [{"type": "text", "text": a.wire(output).decode()}]}
        if self.modern:
            result["structuredContent"] = output
        self.send(id=ident, result=result)

    def message(self, req):
        if type(req) is not dict or req.get("jsonrpc") != "2.0" or type(req.get("method")) is not str:
            return self.error(None, -32600, "Invalid request")
        method, params, ident = req["method"], req.get("params", {}), req.get("id")
        if "id" not in req:
            if type(params) is dict and set(req) <= {"jsonrpc", "method", "params"}:
                if method == "notifications/initialized" and self.phase == "initializing":
                    self.phase = "ready"
                if method == "notifications/cancelled" and identifier(params.get("requestId")):
                    job = self.active.pop(params["requestId"], None)
                    if job:
                        job.stop()
            return
        if not identifier(ident) or ident in self.active or set(req) - {"jsonrpc", "method", "params", "id"}:
            return self.error(None, -32600, "Invalid or duplicate request ID")
        if type(params) is not dict or type(params.get("_meta", {})) is not dict:
            return self.error(ident, -32602, "Invalid parameters")
        meta = params.pop("_meta", {})
        if method == "ping":
            if params:
                return self.error(ident, -32602, "Ping accepts no arguments")
            return self.send(id=ident, result={})
        if method == "initialize" and self.phase == "fresh":
            version = params.get("protocolVersion")
            client = params.get("clientInfo")
            if (type(version) is not str or type(client) is not dict
                    or not all(type(client.get(k)) is str for k in ("name", "version"))
                    or type(params.get("capabilities")) is not dict):
                return self.error(ident, -32602, "Invalid initialization")
            protocol = version if version in VERSIONS else VERSIONS[0]
            self.modern, self.phase = protocol != "2025-03-26", "initializing"
            return self.send(id=ident, result={"protocolVersion": protocol, "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "hepta-readonly-preview", "version": "1.0.0"},
                "instructions": "Start with hepta_preview_catalog. Inline HIA only. Two calls at once. No execution, writes or deployment."})
        if self.phase != "ready" or method == "initialize":
            return self.error(ident, -32600, "Expected initialize then notifications/initialized")
        if method == "tools/list":
            if params:
                return self.error(ident, -32602, "This catalog has no cursor")
            return self.send(id=ident, result={"tools": catalog(self.modern)})
        if method != "tools/call":
            return self.error(ident, -32601, "Unknown method")
        name, args = params.get("name"), params.get("arguments", {})
        if type(name) is not str or not name.startswith(PREFIX) or name[len(PREFIX):] not in DESCRIPTIONS:
            return self.error(ident, -32602, "Unknown tool")
        action = name[len(PREFIX):]
        token = meta.get("progressToken")
        if (set(params) - {"name", "arguments"} or token is not None and not identifier(token)
                or not valid(args, inputs(action))):
            return self.error(ident, -32602, "Arguments do not match inputSchema")
        if len(self.active) >= MAX_ACTIVE:
            return self.error(ident, -32001, "Two preview workers already active")
        raw = a.wire({"action": action, **args})
        if len(raw) > a.REQUEST_LIMIT:
            return self.answer(ident, refuse("E_REQUEST_SIZE"))
        try:
            self.active[ident] = Job(self.root, raw, token)
        except OSError:
            self.answer(ident, refuse("E_WORKER", "isolation"))

    def accept(self, data):
        chunks = data.split(b"\n")
        for i, part in enumerate(chunks):
            if not self.dropping and len(self.frame) + len(part) <= a.REQUEST_LIMIT:
                self.frame.extend(part)
            else:
                self.dropping = True
            if i == len(chunks) - 1:
                break
            if self.dropping:
                self.error(None, -32600, "Frame exceeds 256 KiB")
            else:
                try:
                    req = a.parse_request(bytes(self.frame))
                    # Reject non-finite exponent forms and lone Unicode surrogates.
                    json.dumps(req, ensure_ascii=False, allow_nan=False).encode()
                except (ValueError, TypeError, OverflowError, RecursionError):
                    self.error(None, -32700, "Invalid JSON or duplicate key")
                else:
                    self.message(req)
            self.frame.clear()
            self.dropping = False

    def receive(self, ident, job):
        piece = os.read(job.p.stdout.fileno(), 65536)
        if piece:
            if not job.received and piece.startswith(b"!") and job.token is not None:
                self.send(method="notifications/progress", params={"progressToken": job.token,
                    "progress": 1, "total": 2, "message": "Worker verified the checkout."})
            job.received.extend(piece)
            if len(job.received) <= RESULT_LIMIT + 1:
                return
        try:
            if piece or job.p.wait(timeout=2) or not job.received.startswith(b"!"):
                raise ValueError
            output = json.loads(job.received[1:])
            if (output.get("hepta") != HEAD or output.get("schema") != a.SCHEMA
                    or any(output.get(k) is not False for k in ("executed", "published", "deployment_authority"))):
                raise ValueError
        except (ValueError, TypeError, subprocess.SubprocessError):
            output = refuse("E_CHECKOUT_OR_WORKER", "isolation")
        job.stop()
        del self.active[ident]
        self.answer(ident, output)

    def run(self):
        incoming, outgoing = sys.stdin.fileno(), sys.stdout.fileno()
        reading = True
        try:
            while reading or self.active or self.outbox:
                readers = [incoming] if reading else []
                writers = [outgoing] if self.outbox else []
                for job in self.active.values():
                    readers.append(job.p.stdout.fileno())
                    if job.pending:
                        writers.append(job.p.stdin.fileno())
                deadline = min((x.deadline for x in self.active.values()), default=None)
                timeout = None if deadline is None else max(0, deadline-time.monotonic())
                rd, wr, _ = select.select(readers, writers, [], timeout)
                if outgoing in wr:
                    del self.outbox[:os.write(outgoing, self.outbox[:4096])]
                ready = list(self.active.items())
                # Process incoming cancellations before committing ready results.
                # A new call may reuse a closed pipe descriptor in the same turn.
                if incoming in rd:
                    data = os.read(incoming, 65536)
                    if data:
                        self.accept(data)
                    else:
                        reading = False
                for ident, job in ready:
                    if self.active.get(ident) is not job:
                        continue
                    if time.monotonic() >= job.deadline:
                        job.stop()
                        del self.active[ident]
                        self.answer(ident, refuse("E_DEADLINE", "isolation"))
                    elif job.p.stdout.fileno() in rd:
                        self.receive(ident, job)
                    elif job.pending and job.p.stdin.fileno() in wr:
                        job.feed()
        finally:
            for job in self.active.values():
                job.stop()


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--checkout", type=Path, required=True)
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        return worker(args.checkout)
    try:
        setup(args.checkout)
    except Exception:
        print("Frozen checkout or isolated launcher rejected.", file=sys.stderr)
        return 2
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    try:
        Server(args.checkout).run()
    except (BrokenPipeError, KeyboardInterrupt):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
