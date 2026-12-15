"""Local stdio adapter for an installed, pinned HIA Worker.

Run from its own installed Python environment with -I. The operator supplies
the state directory and installation pins at startup. This minimal bridge is
for local integration and recovery, with no host selection or remote execution.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from hashlib import sha256

from hepta.hia_agent_contract import catalog, installation_manifest, validate
from hepta.hia_agent_store import wire
from hepta.hia_compiler_producer import compiler_producer_scope

MAX = 1024 * 1024


def object_pairs(pairs):
    value = dict(pairs)
    if len(value) != len(pairs):
        raise ValueError("duplicate field")
    return value


def parse(data):
    def reject(_):
        raise ValueError("non-finite number")
    return json.loads(data.decode("utf-8"), object_pairs_hook=object_pairs, parse_constant=reject)


class Endpoint:
    def __init__(self, root, pins, compiler=None, compiler_sha256=None, typed=None):
        self.root = str(root.absolute())
        if typed is not None:
            if compiler is not None or compiler_sha256 is not None or len(typed) != 6:
                raise ValueError("typed workspace requires an exclusive three-owner selection")
            from hepta.hia_native_helpers import native_helpers_scope
            from hepta.hia_typed_workspace_producer import PROFILE, typed_workspace_producer_scope
            fields = (PROFILE, *typed)
            names = ("graph", "object", "linker")
            options = {}
            self.producer_args = ["--typed-scalar-workspace-profile", PROFILE]
            for i, name in enumerate(names):
                path, checksum = typed[2*i:2*i+2]
                flag = f"--typed-scalar-workspace-{name}-manifest"
                options[name + "_manifest"] = path
                options[name + "_manifest_sha256"] = checksum
                self.producer_args.extend([flag, path, flag + "-sha256", checksum])
            with (native_helpers_scope(typed_workspace_owner=fields),
                  typed_workspace_producer_scope(PROFILE, **options)):
                self.ids = installation_manifest()
        else:
            with compiler_producer_scope(compiler, compiler_sha256):
                self.ids = installation_manifest()
            self.producer_args = [] if compiler is None else [
                "--selfhost-compiler-manifest", str(compiler),
                "--selfhost-compiler-sha256", compiler_sha256]
        directory, digest = catalog()
        if pins != self.ids or pins.get("catalog_sha256") != digest:
            raise ValueError("installed Worker or catalog differs from selected release")
        self.tools = {t["name"]:t for t in directory["tools"]}
        self.profile = sha256(wire({"transport":"hia.local.stdio.v1","installation":pins})).hexdigest()
        self.initialized = False
        self.ready = False

    def call(self, name, args):
        validate(args, self.tools[name]["inputSchema"])
        req = dict(schema="hia-agent-worker-request-v1", tool=name, arguments=args,
                   profile_sha256=self.profile, catalog_sha256=self.ids["catalog_sha256"])
        req["request_sha256"] = sha256(wire(req)).hexdigest()
        cmd = [sys.executable, "-I", "-B", "-m", "hepta.hia_agent_worker",
               "--state-root", self.root, "--request-json-stdin"]
        for key in ("catalog","backend","worker"):
            cmd.extend(["--expected-"+key+"-sha256", self.ids[key+"_sha256"]])
        cmd.extend(self.producer_args)
        proc = subprocess.run(cmd, input=wire(req), capture_output=True, timeout=120,
                              env={"PATH":os.defpath, "LC_ALL":"C.UTF-8"})
        if proc.returncode or len(proc.stdout) > 4 * MAX:
            raise RuntimeError("outcome unknown")
        report = parse(proc.stdout)
        if (report.get("schema") != "hia-agent-worker-report-v1" or report.get("complete") is not True
                or any(report.get(k) != v for k,v in self.ids.items())
                or any(report.get(k) != req[k] for k in ("request_sha256","profile_sha256","tool"))):
            raise RuntimeError("outcome unknown")
        response = report["response"]
        validate(response, self.tools[name]["outputSchema"])
        return {"structuredContent":response, "content":[{"type":"text","text":wire(response).decode()}],
                "isError":response["status"] == "rejected"}

    def handle(self, method, params):
        if method == "initialize" and not self.initialized:
            if params.get("protocolVersion") != "2025-03-26":
                raise ValueError("unsupported revision")
            self.initialized = True
            return {"protocolVersion":"2025-03-26","capabilities":{"tools":{}},
                    "serverInfo":{"name":"hia-installed-local","version":"1"}}
        if method == "notifications/initialized" and self.initialized:
            self.ready = True
            return {}
        if method == "ping":
            return {}
        if not self.ready:
            raise ValueError("not initialized")
        if method == "tools/list" and not params:
            return {"tools":list(self.tools.values())}
        if method == "tools/call" and set(params) == {"name","arguments"} and params["name"] in self.tools:
            return self.call(params["name"], params["arguments"])
        raise ValueError("unsupported request")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--state-root", type=Path, required=True)
    p.add_argument("--pins", type=Path, required=True)
    p.add_argument("--compiler", type=Path)
    p.add_argument("--compiler-sha256")
    p.add_argument("--typed", nargs=6)
    args = p.parse_args()
    server = Endpoint(args.state_root, parse(args.pins.read_bytes()), args.compiler, args.compiler_sha256, args.typed)
    while line := sys.stdin.buffer.readline(MAX+1):
        if len(line) > MAX or not line.endswith(b"\n"):
            return 2
        ident = None
        try:
            req = parse(line)
            if type(req) is not dict or req.get("jsonrpc") != "2.0":
                raise ValueError()
            if "id" not in req:
                if req.get("method") == "notifications/initialized":
                    server.handle(req["method"], {})
                continue
            if type(req["id"]) not in (str, int) or type(req.get("params", {})) is not dict:
                raise ValueError()
            ident = req["id"]
            reply = {"result":server.handle(req["method"],req.get("params", {}))}
        except (KeyError,ValueError,TypeError,RecursionError):
            reply = {"error":{"code":-32602,"message":"Unrecognized or invalid request"}}
        except (OSError,RuntimeError,subprocess.SubprocessError):
            reply = {"error":{"code":-32603,"message":"Worker outcome unknown. Observe the same request and key."}}
        sys.stdout.buffer.write(wire({"jsonrpc":"2.0","id":ident,**reply})+b"\n")
        sys.stdout.buffer.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
