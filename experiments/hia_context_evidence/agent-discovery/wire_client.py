"""Use the repository's actual one-request Python Worker, with no Runtime or MCP emulation."""
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


def wire(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",",":"),
                      allow_nan=False).encode()


def digest(value):
    return sha256(wire(value)).hexdigest()


def require(ok, what):
    if not ok:
        raise RuntimeError(what)


class Worker:
    def __init__(self, checkout, scratch):
        self.checkout = checkout
        self.scratch = scratch
        self.env = dict(LC_ALL="C.UTF-8", PATH=str(Path(sys.executable).parent)+":/usr/bin:/bin",
                        TMPDIR=str(scratch), HOME=str(scratch))
        self.cmd = [sys.executable, "-B", "-E", "-s", "-m", "hepta.hia_agent_worker"]
        self.pins = self.run(["--installation-manifest"], b"")
        require(set(self.pins)=={"worker_sha256","backend_sha256","catalog_sha256"}, "unexpected installed profile")
        self.profile = dict(host="offline", python_executable=sys.executable,
                working_directory=str(checkout), state_root=str(scratch/"state"), artifact_roots=[],
                timeout_seconds=120, memory_max_bytes=1073741824, **self.pins)
        self.flags = ["--state-root",self.profile["state_root"]]
        for name in ("worker","backend","catalog"):
            self.flags += [f"--expected-{name}-sha256", self.pins[name+"_sha256"]]
        self.flags.append("--request-json-stdin")
        self.calls = []
        self.resources = {}

    def run(self, flags, data):
        result = subprocess.run(self.cmd+flags,cwd=self.checkout,env=self.env,
            input=data,capture_output=True,timeout=120)
        require(result.returncode==0 and not result.stderr, "worker error "+result.stderr[:240].decode(errors="replace"))
        require(len(result.stdout)<=524288, "worker report too large")
        report = json.loads(result.stdout)
        require(wire(report)+b"\n"==result.stdout, "noncanonical report")
        return report

    def call(self, tool, args, status="completed"):
        require(tool in {"hia_describe","hia_read","hia_context","hia_artifact","hia_inspect",
                         "hia_candidate","hia_verify","hia_emit"}, "disallowed capability")
        if tool=="hia_emit":
            require(args["output_kind"] in ("object","shared"),"only static object or ELF analysis allowed")
        body = dict(schema="hia-agent-worker-request-v1", tool=tool, arguments=args,
            profile_sha256=digest(self.profile),catalog_sha256=self.pins["catalog_sha256"])
        body["request_sha256"] = digest(body)
        data = wire(body)+b"\n"
        require(len(data)<=524288, "request too large")
        report = self.run(self.flags,data)
        response = report["response"]
        require(wire(report)==wire(dict(schema="hia-agent-worker-report-v1",tool=tool,
            profile_sha256=body["profile_sha256"], request_sha256=body["request_sha256"],
            complete=True, response=response, **self.pins)), "report or installation drift")
        require(response["contract_version"]=="hepta.hia.agent-native.v1","unsupported contract")
        self.calls.append(dict(request=body,report=report))
        print(len(self.calls),tool,response["status"],response.get("error",{}).get("code"),flush=True)
        require(response["status"]==status, "unexpected "+tool+" status "+json.dumps(response.get("error",{}))[:320])
        return response["result" if status=="completed" else "error"]

    def read(self, ref):
        args = dict(catalog_sha256=self.pins["catalog_sha256"], artifact=ref, max_bytes=65536)
        data = bytearray()
        seen = set()
        while True:
            page = self.call("hia_read",args)
            require(page["artifact"]==ref and page["encoding"] in ("base64","utf8"), "changed page identity")
            value = page["content"]
            piece = b64decode(value,validate=True) if page["encoding"]=="base64" else value.encode()
            require(len(piece)<=65536 and len(data)+len(piece)<=8*2**20,"page budget")
            data.extend(piece)
            token = page["next_cursor"]
            if token is None:
                break
            require(piece and token not in seen and len(seen)<256, "page failed to progress")
            seen.add(token)
            args = dict(args,cursor=token)
        require(sha256(data).hexdigest()==ref["sha256"], "artifact digest mismatch")
        return bytes(data)

    def resource(self, name):
        payload = self.read(self.manifest["resources"][name])
        self.resources[name] = (payload.decode("utf-8") if name in ("assembly_grammar","core_language","machine_plan_guide") else json.loads(payload))
        return self.resources[name]

    def discover(self):
        result = self.call("hia_describe",{"section":"manifest"})
        self.manifest = json.loads(self.read(result["manifest"]))
        require(self.manifest["installation"]==self.pins and
                self.manifest["catalog_sha256"]==self.pins["catalog_sha256"],"discovery changed")
        self.profiles = self.manifest["profiles"]
        return result
