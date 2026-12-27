"""Compare the review with pinned source functions on synthetic, in-memory inputs."""
import ast
import base64
import hashlib
import importlib.util
import json
import os
from pathlib import Path
from types import SimpleNamespace
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("fixtures", HERE / "test_review.py")
f = importlib.util.module_from_spec(spec)
spec.loader.exec_module(f)


def pinned(path, expected):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("unreviewed source")
    return data.decode("utf-8")


def functions(text, names, scope, cls=None):
    nodes = ast.parse(text).body
    if cls:
        nodes = next(node.body for node in nodes if isinstance(node, ast.ClassDef) and node.name == cls)
    selected = [node for node in nodes if isinstance(node, ast.FunctionDef) and node.name in names]
    if sorted(node.name for node in selected) != sorted(names):
        raise ValueError("source selection changed")
    exec(compile(ast.Module(body=selected, type_ignores=[]), "<pinned-fixture>", "exec"), scope)
    return SimpleNamespace(**{name:scope[name] for name in names})


def runtime(root):
    source = pinned(root / "src/mcp/runtime/jobs.rs",
                    "88efa86c5edb7a96f3c57fb40944a0ac43157a71a4bd624a711fc53669d1fdf0")
    status = source.split('const STATUS_CODE: &str = r#"', 1)[1].split('"#;', 1)[0]
    memory = {}

    def read(name, limit):
        if name not in memory:
            raise FileNotFoundError
        assert len(memory[name]) <= limit
        return memory[name]

    model = functions(status, ["valid_owner", "publication_pending", "read_terminal_status", "final_status"],
                      dict(read_terminal_file=read, os=os, sys=sys, json=json))
    results = {}
    for timeout in (False, True):
        with TemporaryDirectory(dir=HERE) as path:
            row = f.Fixture(Path(path), timeout=timeout)
            request = f.load(row.owner / "request.json")
            owner = f.load(row.owner / "started.json")
            assert model.valid_owner(request, owner, systemd=True)
            assert not model.valid_owner(request, dict(owner,launch_nonce="0"*32), systemd=True)
            for name in ("exit.json", "exit.witness.json"):
                memory[name] = (row.owner / name).read_bytes()
            live = model.read_terminal_status(request)
            offline = f.review.review(f.review.parse_options(row.cli))
            assert live["terminal_publication_confirmed"] and live["automatic_retry"] is False
            assert live["state"] == offline["process_state"]
            assert live["exit_code"] == offline["exit_code"]
            label = "timeout" if timeout else "read"
            results[label] = dict(runtime=live["state"], offline=offline["status"])
            memory["exit.json"] += b" "
            assert not model.read_terminal_status(request)["terminal_publication_confirmed"]
            f.put(row.owner / "exit.json", memory["exit.json"])
            assert f.review.review(f.review.parse_options(row.cli))["status"] == "conflict"
            del memory["exit.witness.json"]
            assert not model.read_terminal_status(request)["terminal_publication_confirmed"]
            (row.owner / "exit.witness.json").unlink()
            assert f.review.review(f.review.parse_options(row.cli))["status"] == "unknown"
    results["broken_witness_never_confirms"] = True
    return results


class Store:
    def __init__(self, data):
        self.db = self
        self.data = data
        self.cursors = {}

    def get(self, ref):
        assert hashlib.sha256(self.data).hexdigest() == ref["sha256"]
        return self.data, {}

    def execute(self, sql, args):
        if sql.startswith("SELECT"):
            return SimpleNamespace(fetchone=lambda:self.cursors[args[0]])
        assert sql.startswith("INSERT OR IGNORE")
        cursor, ident, checksum, offset = args
        self.cursors[cursor] = dict(artifact_id=ident, sha256=checksum, offset=offset)


def hepta(root):
    source = pinned(root / "hepta/hia_agent_service.py",
                    "8e6bc440ebce7686db9de4ebb3d9fd5b5f7dcee6f8f81a784c4df953d7fbd412")
    model = functions(source, ["_hia_read", "_journal_request_binding", "_module_object_only"],
                      dict(base64=base64, wire=f.encode, digest=f.hash_obj), cls="HIAAgentService")
    fake = SimpleNamespace(producer=SimpleNamespace(object_only_runtime=True),
                           hosted_scalar=None,complete_pipeline_source=None, typed_workspace=None,
                           scalar_call_execution=None, identities={"backend_sha256":"2"*64})
    fake._module_object_only = lambda:model._module_object_only(fake)
    with TemporaryDirectory(dir=HERE) as path:
        row = f.Fixture(Path(path))
        identity = model._journal_request_binding(fake, row.tool, row.args)
        assert row.worker["response"]["request_id"] == "r-" + f.hash_obj(identity)
    cases = {}
    for name,data in [("long",b"x"*(65536*10+37)), ("binary", b"\xff"*65537),
                      ("unicode", "人".encode()*30000), ("escaped", b"\x00"*65536),
                      ("empty",b"")]:
        fake.store = Store(data)
        ref = dict(id="a-"+"2"*32, uri="hia://artifacts/"+"4"*32, sha256=hashlib.sha256(data).hexdigest())
        args = dict(artifact=ref, max_bytes=65536, catalog_sha256=f.review.CATALOG)
        offset = 0
        for count in range(1,25):
            expected = model._hia_read(fake, args)
            result, offset = f.review.page(data, name != "binary", ref, offset, 65536)
            assert result == expected
            if not result["next_cursor"]:
                assert offset == len(data)
                cases[name] = count
                break
            args["cursor"] = result["next_cursor"]
        else:
            raise AssertionError("unexpected paging")
    return cases


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("checks require assertions")
    he,rt = map(Path, sys.argv[1:])
    result = dict(hepta_pages=hepta(he), runtime=runtime(rt), synthetic=True,
                  mcp_qualification="HOLD", original_jobs_submitted=0)
    print(json.dumps(result, sort_keys=True, indent=2))
