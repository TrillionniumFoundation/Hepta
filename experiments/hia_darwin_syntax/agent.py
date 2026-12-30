# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Local Apple Silicon HIA tools. Trusted sources only. No equivalence service."""
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
import importlib.util
import json
import os
import platform
import re
import struct
import subprocess
import sys


PINS = {
    "frontend": "9e5eba6db66fe18f8dc8b3d53216a1cf66271aec8d043dce56bc7905d405dbea",
    "wcheck": "fae09580bb24e3df9185749580d0512166dd4c38aff5135727ca49f4983b0530",
    "hia-cross": "27bc98c961112f070e19310fad46e0e2a70dda2fba9a7447224cfadda600224a",
    "mobile-reg": "11f3cf39269eac3dd30c2b8bc6288cdaea34fc52ff6925a75103f6c61cb4cca5",
    "mobile_check.py": "addc6977cc9f0679c1ec6b5851922b50c19381ddce781b2d7ccf4276e86cd23a",
}
X64, ARM, ANDROID, MAC, IOS, WIN = TARGETS = (
    "x86_64-unknown-linux-gnu", "aarch64-unknown-linux-gnu", "aarch64-linux-android",
    "arm64-apple-macos13", "arm64-apple-ios16.0", "x86_64-pc-windows-msvc")
MOBILE = (ANDROID, MAC, IOS)
LINE = 262144
VERSION = "2025-06-18"


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def digest(data):
    return sha256(data).hexdigest()


def unique(pairs):
    obj = dict(pairs)
    need(len(obj) == len(pairs), "duplicate key")
    return obj


def parse(data):
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique,
                      parse_constant=lambda _: need(False, "invalid number"))


def compact(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def pin(root, filename, stamp):
    path = root / filename
    need(not path.is_symlink() and path.is_file(), "file type")
    st = path.stat()
    need(st.st_uid == os.getuid() and not (st.st_mode & 0o022) and
         st.st_size <= 8 << 20 and digest(path.read_bytes()) == stamp, "tool identity")
    return path


def helper(root):
    path = pin(root, "mobile_check.py", PINS["mobile_check.py"])
    spec = importlib.util.spec_from_file_location("mobile_check", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def text_of(raw, target):
    # Only read outputs produced by pinned local tools in this process.
    need(64 <= len(raw) <= 262144, "object length")
    if target in (X64, ARM, ANDROID):
        need(raw[:7] == b"\x7fELF\2\1\1" and struct.unpack_from("<HH", raw, 16)
             == (1, 62 if target == X64 else 183), "ELF target")
        table, = struct.unpack_from("<Q", raw, 40)
        stride, count, strings = struct.unpack_from("<3H", raw, 58)
        need(stride == 64 and 1 < strings < count <= 64 and table+count*64 == len(raw),
             "ELF table")
        name_at, extent = struct.unpack_from("<QQ", raw, table+64*strings+24)
        title, tag, flags, _, start, size = struct.unpack_from("<II4Q", raw, table+64)
        need((tag, flags) == (1, 6) and name_at+extent <= table and title+6 <= extent and
             raw[name_at+title:name_at+title+6] == b".text\0", "ELF text")
        low, high, fmt = 64, table, "elf64-rel"
    elif target == WIN:
        cpu, count, stamp, syms = struct.unpack_from("<HHII", raw)
        need(cpu == 0x8664 and count in (1, 3) and not stamp and
             raw[20:28] == b".text\0\0\0", "COFF text")
        size, start = struct.unpack_from("<II", raw, 36)
        low, high, fmt = 20+40*count, syms, "coff-amd64"
    else:
        need(target in (MAC, IOS) and struct.unpack_from("<6I", raw) ==
             (0xfeedfacf, 0x100000c, 0, 1, 4, 280), "Mach-O header")
        need(raw[104:120].rstrip(b"\0") == b"__text" and
             raw[120:136].rstrip(b"\0") == b"__TEXT", "Mach-O section")
        expected = (1, 13 << 16) if target == MAC else (2, 16 << 16)
        need(struct.unpack_from("<4I", raw, 184) == (50, 24, *expected), "platform")
        size, start = struct.unpack_from("<QI", raw, 144)
        low, high, fmt = 312, len(raw), "mach-o-arm64"
    need(low <= start < start+size <= high <= len(raw), "text range")
    body = raw[start:start+size]
    return body, dict(format=fmt, bytes=len(raw), sha256=digest(raw), text_sha256=digest(body),
                      text_offset=start, text_bytes=size, base64=b64encode(raw).decode("ascii"))


def schema(name, description, **args):
    return dict(name=name, description=description, inputSchema=dict(
        type="object", properties=args, required=list(args), additionalProperties=False))


SOURCE = dict(type="string", minLength=1, maxLength=65536)
TARGET = dict(type="string", enum=TARGETS)
PROFILES = ("flow", "buffer", "mutable", "rollback")
TOOLS = [
    schema("hia_lookup", "Read help, demo, targets, spec NAME, near NAME or find PREFIX.",
           query=dict(type="string", minLength=1, maxLength=37)),
    schema("hia_core", "Parse trusted HIA v1/v2 source. Check opcode warnings. No type proof.",
           source=SOURCE),
    schema("hia_emit", "Assemble an explicit profile and target. Never runs the result.",
           source=SOURCE, target=TARGET, profile=dict(type="string", enum=PROFILES)),
    schema("hia_pair", "Build a flow baseline and explicit HIAREG01 candidate. Structural check "
           "only. Never auto-selects, proves equivalence or executes either artifact.",
           source=SOURCE, target=TARGET, plan=dict(type="string", minLength=1, maxLength=4096))
]


class Syntax:
    def __init__(self, root):
        need(platform.system() == "Darwin" and platform.machine() == "arm64", "host")
        need(root.is_absolute() and not root.is_symlink() and root.is_dir(), "tool directory")
        need(root.stat().st_uid == os.getuid() and not root.stat().st_mode & 0o077, "private kit")
        self.root = root
        for name, expected in PINS.items():
            pin(root, name, expected)
        self.mobile = helper(root)
        self.catalog = set(self.query("help")["opcodes"])
        need(len(self.catalog) == 54, "guide")

    def invoke(self, name, raw):
        tool = pin(self.root, name, PINS[name])
        p = subprocess.run([tool], input=raw, cwd=self.root, capture_output=True,
                           timeout=10, env={"LC_ALL": "C", "PATH": ""})
        need(p.returncode == 0 and not p.stderr and 0 < len(p.stdout) <= LINE, "native rejection")
        return p.stdout

    def query(self, text):
        need(re.fullmatch(r"help|targets|demo|(?:find|near|spec) [a-z0-9_.]{1,32}", text),
             "guide query")
        response = self.invoke("hia-cross", text.encode("ascii"))
        return response.decode("ascii") if text == "demo" else parse(response)

    def core(self, raw):
        data = self.invoke("frontend", raw)
        core = parse(data)
        warnings = []
        for fn in core["functions"]:
            for block in fn["blocks"]:
                for index, op in enumerate(block["ops"]):
                    name = op["op"]
                    if name not in self.catalog and len(warnings) < 8:
                        near = self.query("near "+name) if re.fullmatch(r"[a-z0-9_.]{1,32}", name) else []
                        warnings.append(dict(function=fn["name"], block=block["id"],
                                             operation_index=index, unknown=name, near=near))
        return dict(source_sha256=digest(raw), core=core, raw_sha256=digest(data),
                    sorted_json_sha256=digest(compact(core)), unknown_opcodes=warnings,
                    parsed_only=True)

    def emit(self, profile, target, source):
        name = "mobile-reg" if profile == "reg" and target in MOBILE else "hia-cross"
        return self.invoke(name, (profile+" "+target+"\n").encode("ascii")+source)

    def pair(self, source, target, plan):
        core = self.core(source)
        doc = core["core"]
        need(not core["unknown_opcodes"] and len(doc["functions"]) == 1, "single function")
        fn = doc["functions"][0]
        name, count = fn["name"], len(fn["params"])
        need(doc["exports"] == [name] and fn["effects"] == [] and fn["returns"] == ["u32"]
             and 1 <= count <= 6 and all(p["type"] == "u32" for p in fn["params"]), "ABI")
        head = f"HIAREG01 {count} {name}\n".encode("ascii")
        need(plan.startswith(head) and plan.endswith(b"ret\n"), "plan interface")
        _, base = text_of(self.emit("flow", target, source), target)
        candidate = self.emit("reg", target, plan)
        body, info = text_of(candidate, target)
        ref = ARM if target in MOBILE else target
        obj = self.emit("reg", ARM, plan) if target in MOBILE else candidate
        if target == WIN:
            receipt = self.invoke("wcheck", head+obj)
        else:
            receipt = self.emit("check", ref, head+obj)
        need(receipt[64:] == obj and struct.unpack_from("<8s4Q", receipt) ==
             (b"HIAOKR01", count, len(name), len(obj), len(body)), "receipt")
        if target in MOBILE:
            need(text_of(obj, ARM)[0] == body, "reference text")
            self.mobile.leaf(body, count)
            expected = obj if target == ANDROID else self.mobile.mach(name, body, target)
            need(candidate == expected, "mobile object")
        return dict(target=target, source_sha256=digest(source), plan_sha256=digest(plan),
                    core_sha256=core["raw_sha256"], baseline=base, candidate=info,
                    receipt_sha256=digest(receipt), checked_target=ref, checked_sha256=digest(obj),
                    text_bytes_saved=base["text_bytes"]-info["text_bytes"],
                    proof="none", selection="none", execution=False, check="structure_only")

    def call(self, name, args):
        rows = [s for s in TOOLS if s["name"] == name]
        need(len(rows) == 1 and type(args) is dict, "tool")
        fields = rows[0]["inputSchema"]["properties"]
        need(set(fields) == set(args), "parameters")
        for k, rule in fields.items():
            s = args[k]
            need(type(s) is str and 1 <= len(s.encode()) <= rule.get("maxLength", 64)
                 and "\0" not in s and ("enum" not in rule or s in rule["enum"]), "input")
        if name == "hia_lookup":
            return dict(query=args["query"], result=self.query(args["query"]))
        raw = args["source"].encode()
        if name == "hia_core":
            return self.core(raw)
        target = args["target"]
        if name == "hia_emit":
            _, result = text_of(self.emit(args["profile"], target, raw), target)
            return dict(target=target, profile=args["profile"], artifact=result,
                        source_sha256=digest(raw), execution=False)
        return self.pair(raw, target, args["plan"].encode("ascii"))


CAUGHT = (ValueError, TypeError, KeyError, OverflowError, RecursionError,
          OSError, struct.error, subprocess.SubprocessError)


def tool(session, request):
    need(type(request) is dict and set(request) == {"name", "arguments"}, "request")
    try:
        data = session.call(request["name"], request["arguments"])
        return {"isError": False, "content": [{"type": "text", "text": compact(data).decode()}]}
    except CAUGHT:
        return {"isError": True, "content": [{"type": "text", "text":
                "Request rejected. Check the ABI, source, target, lengths and native tools."}]}


def stdio(session, stream, out):
    # One client, newline-framed requests, no listener, no saved objects.
    state = "initial"
    while True:
        line = stream.readline(LINE+1)
        if not line:
            return
        tag = None
        code = -32700
        try:
            need(len(line) <= LINE and line.endswith(b"\n"), "line")
            req = parse(line)
            code = -32600
            need(type(req) is dict and req.get("jsonrpc") == "2.0" and
                 type(req.get("method")) is str, "envelope")
            method = req["method"]
            if "id" not in req:
                if state == "pending" and method == "notifications/initialized":
                    state = "ready"
                continue
            need(type(req["id"]) in (int, str), "id")
            tag = req["id"]
            params = req.get("params", {})
            code = -32602
            need(type(params) is dict, "params")
            if method == "initialize" and state == "initial":
                version = params.get("protocolVersion")
                need(type(version) is str, "protocol")
                supported = ("2024-11-05", "2025-03-26", VERSION, "2025-11-25")
                result = dict(protocolVersion=version if version in supported else VERSION,
                              serverInfo=dict(name="hia-darwin-syntax", version="1"),
                              capabilities={"tools": {}})
                state = "pending"
            elif method == "ping":
                result = {}
            elif state == "ready" and method == "tools/list":
                result = {"tools": TOOLS}
            elif state == "ready" and method == "tools/call":
                result = tool(session, {k: v for k, v in params.items() if k != "_meta"})
            else:
                code = -32601
                raise ValueError("method")
            response = dict(jsonrpc="2.0", id=tag, result=result)
        except CAUGHT:
            response = dict(jsonrpc="2.0", id=tag, error=dict(code=code, message="Request rejected"))
        out.write(compact(response)+b"\n")
        out.flush()
        if len(line) > LINE:
            return


def main():
    need(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode, "use -IBS")
    need(len(sys.argv) in (2, 3) and sys.argv[2:] in ([], ["--stdio"]), "arguments")
    session = Syntax(Path(sys.argv[1]))
    if sys.argv[2:]:
        stdio(session, sys.stdin.buffer, sys.stdout.buffer)
    else:
        data = sys.stdin.buffer.read(LINE+1)
        need(len(data) <= LINE, "request")
        req = parse(data)
        need(type(req) is dict and set(req) == {"name", "arguments"}, "request")
        result = session.call(req["name"], req["arguments"])
        sys.stdout.buffer.write(compact(result)+b"\n")


if __name__ == "__main__":
    try:
        main()
    except CAUGHT:
        print("Rejected. Use python3 -IBS agent.py ABSOLUTE_KIT_DIRECTORY [--stdio].", file=sys.stderr)
        raise SystemExit(2)
