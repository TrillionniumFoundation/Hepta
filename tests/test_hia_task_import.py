"""Raw cooperative-task JSON -> standalone scalar ELF, with an independent oracle."""
from __future__ import annotations

import copy
import json
import struct
import subprocess
import unittest

from hepta.hia_agent_assembly import render_assembly
from tests.test_hia_nominal_import import NominalEntry, binding, encode, op, source
from tools.build_hia_nominal_import import BOOT, ROOT
from tools.generate_hia_core_json_cli import MAGIC, TASK_MAGIC, LIMIT, document as packer
from tools.generate_hia_task_import import PATH, document


BUFFER = source("cooperative_task")
CHAIN = (ROOT / "examples/hia_recursive_chain/composite_v2.hepta").read_bytes()


def function(name, params, returns, effects, ops, values):
    return {"name": name, "params": params, "returns": returns, "effects": effects,
            "entry": "first", "blocks": [{"id": "first", "params": copy.deepcopy(params),
            "ops": ops, "term": {"op": "ret", "values": values}}]}


def immediate(owner="buffer", scalar="u32"):
    """Construct fresh input programs without referring to either checked-in example."""
    job = {"name": "Box", "args": [owner, scalar]}
    step = {"name": "Reply", "args": [job, scalar]}
    types = [
        {"kind": "record", "name": "Box", "params": ["A", "B"],
         "fields": [binding("resource", "A"), binding("cost", "B")]},
        {"kind": "enum", "name": "Reply", "params": ["P", "Q"],
         "variants": [{"name": "pending", "fields": [binding("work", "P")]},
                      {"name": "ready", "fields": [binding("response", "Q")]}]},
        {"kind": "task", "name": "Job", "params": [], "state": job, "result": scalar,
         "poll": "advance", "cancel": "dispose"},
    ]
    cleanup = [
        op("record.unpack", ["arg"], [binding("asset", owner), binding("amount", scalar)]),
        op("owner.drop", ["asset"], []),
    ]
    poll = function("advance", [binding("arg", job)], [step], ["alloc"], cleanup + [
        op("enum.make", ["amount"], [binding("reply", step)], variant="ready")
    ], ["reply"])
    cancel = function("dispose", [binding("arg", job)], [], ["alloc"], copy.deepcopy(cleanup), [])
    acquire = [op("chain.empty", [], [binding("acquired", "chain")])] if owner == "chain" else [
        op("const", [], [binding("size", "usize")], value=7),
        op("buffer.try_new", ["size"], [binding("acquired", "buffer"), binding("ok", "bool")]),
    ]
    main = function("compute", [binding("value", scalar)], [scalar], ["alloc", "trap"], acquire + [
        op("record.make", ["acquired", "value"], [binding("package", job)]),
        op("task.create", ["package"], [binding("created", "Job")]),
        op("task.start", ["created"], [binding("active", "Job")]),
        op("task.poll", ["active"], [binding("completed", "Job")]),
        op("task.join", ["completed"], [binding("answer", scalar)]),
    ], ["answer"])
    return {"schema": "hepta.hia.composite.v" + ("2" if owner == "chain" else "1"),
            "module": "immediate", "types": types, "functions": [poll, cancel, main]}


class TaskTests(NominalEntry, unittest.TestCase):
    profile = "task"

    def test_checked_sources(self):
        self.assertEqual(render_assembly(document()).encode(), PATH.read_bytes())
        for task, name in ((True, "task_cli_packer"), (False, "core_json_cli_packer")):
            self.assertEqual(render_assembly(packer(task=task)).encode(),
                             (BOOT / (name + ".hepta")).read_bytes())

    def test_fixtures(self):
        for raw in (BUFFER, CHAIN):
            obj = json.loads(raw)
            object_bytes = self.check_bytes(raw)
            self.assertEqual(self.check_bytes(encode(obj)), object_bytes)
            obj["types"].reverse()
            self.assertEqual(self.check_bytes(encode(obj)), object_bytes)
            obj["functions"].reverse()
            self.check_bytes(encode(obj))

    def test_fresh_programs(self):
        for owner in ("buffer", "chain"):
            for result in ("u32", "u64", "usize"):
                with self.subTest(owner=owner, result=result):
                    self.check_bytes(encode(immediate(owner, result)))

    def test_renaming(self):
        raw = BUFFER.replace(b"Work", b"Process").replace(b"Pair", b"Couple")
        raw = raw.replace(b"poll_owned", b"advance_state").replace(b"cancel_owned", b"finish_state")
        raw = raw.replace(b"Step", b"Decision").replace(b"task_case", b"compute")
        raw = raw.replace(b'"remaining"', b'"left"').replace(b'"value":10', b'"value":29')
        self.check_bytes(raw)

    def test_transport(self):
        exe = self.work / "task-packer-exec.image.bin"
        for magic, front, compiler, profile, payload in (
            (MAGIC, 1, 1, 1, b"ab"), (TASK_MAGIC, 1, 1, 0, b"ab"),
            (TASK_MAGIC, 1, 1, 2, b"ab"), (TASK_MAGIC, 1, 1, 1, b"a"),
            (TASK_MAGIC, 1, 1, 1, b"abc"), (TASK_MAGIC, 0, 1, 1, b"a"),
            (TASK_MAGIC, LIMIT+1, 1, 1, b"a" * (LIMIT+2)),
        ):
            packet = struct.pack("<4Q", magic, front, compiler, profile) + payload
            result = subprocess.run([exe], cwd=self.work, input=packet, capture_output=True,
                                    env={"LANG": "C", "PATH": ""}, timeout=10)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual((result.stdout, result.stderr), (b"", b""))

    def test_invalid_declarations(self):
        for index, change in enumerate((
            lambda d, f: d[2].update(poll="missing"),
            lambda d, f: d[2].update(cancel="advance"),
            lambda d, f: d[2].update(result="buffer"),
            lambda d, f: d[1]["variants"][1].update(name="pending"),
            lambda d, f: d[0]["fields"][1].update(name="resource"),
            lambda d, f: d[0]["params"].__setitem__(1, "A"),
            lambda d, f: d.append(copy.deepcopy(d[0])),
            lambda d, f: f[0].update(returns=[]),
            lambda d, f: f[1].update(returns=["u32"]),
            lambda d, f: f[2].update(name="dispose"),
            lambda d, f: f[2].update(entry="elsewhere"),
            lambda d, f: f[2].update(effects=[]),
            lambda d, f: f.append(copy.deepcopy(f[2])),
        )):
            with self.subTest(index=index):
                obj = immediate()
                change(obj["types"], obj["functions"])
                self.reject(encode(obj))

    def test_binding_and_operation_contract(self):
        for index, change in enumerate((
            lambda o: o[2].update(args=["value", "acquired"]),
            lambda o: o[3].update(args=["value"]),
            lambda o: o[3].update(attrs={"kind": "task"}),
            lambda o: o[4].update(args=["package"]),
            lambda o: o[5].update(args=["created"]),
            lambda o: o[5]["out"][0].update(name="active"),
            lambda o: o[5]["out"][0].update(type="u8"),
            lambda o: o[6].update(op="task.close"),
            lambda o: o[6]["out"][0].update(type="u16"),
            lambda o: o.insert(5, op("task.state", ["active"], [binding("k", "u32")])),
            lambda o: o.insert(5, op("task.cancel", ["active"], [binding("gone", "Job")])),
            lambda o: o.insert(5, op("task.state", ["created"], [binding("k", "u8")])),
        )):
            with self.subTest(index=index):
                obj = immediate()
                change(obj["functions"][-1]["blocks"][0]["ops"])
                self.reject(encode(obj))

    def test_runtime_guards_still_emitted(self):
        # A wrong dynamic tag is a user trap in the HIA semantics. A well-typed
        # program containing it must keep its guard, including in an unused path.
        for which, new in ((4, "task.poll"), (5, "task.cancel"), (5, "task.start")):
            with self.subTest(which=which, new=new):
                obj = immediate()
                obj["functions"][-1]["blocks"][0]["ops"][which]["op"] = new
                self.check_bytes(encode(obj))

    def test_match_and_loan_contracts(self):
        for index, change in enumerate((
            lambda c, u: c[0].update(target="missing"),
            lambda c, u: c[1].update(variant="ok"),
            lambda c, u: c[0].update(args=[]),
            lambda c, u: u.pop(3),
            lambda c, u: u[0]["out"][1].update(type="readbuf"),
            lambda c, u: u[2].update(args=["undefined", "undefined"]),
        )):
            with self.subTest(index=index):
                obj = json.loads(CHAIN)
                blocks = obj["functions"][-2]["blocks"]
                match = next(b["term"] for b in blocks if b["term"]["op"] == "match")
                use = obj["functions"][-1]["blocks"][-1]["ops"]
                change(match["cases"], use)
                self.reject(encode(obj))

    def test_profile_limits(self):
        for body in (BUFFER.rstrip()[:-1], CHAIN[:83], b"{}", source("generic_owned_enum")):
            self.reject(body, invalid=False)
        obj = immediate()
        for i in range(13):
            extra = copy.deepcopy(obj["functions"][-1])
            extra["name"] += str(i)
            obj["functions"].append(extra)
        self.check_bytes(encode(obj))
        extra = copy.deepcopy(obj["functions"][-1])
        extra["name"] += "X"
        obj["functions"].append(extra)
        self.reject(encode(obj), invalid=False)


if __name__ == "__main__":
    unittest.main()
