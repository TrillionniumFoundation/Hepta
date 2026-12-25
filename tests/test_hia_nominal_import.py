"""Exercise raw nominal bytes and compare only against an independent host oracle."""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import HIAProgramRejected, verify_program
from hepta.hia_safe_core_elf import _ELF
from tools.build_hia_nominal_import import BOOT, ROOT, bootstrap_pair, build, capture
from tools.generate_hia_record_import import PATH, document
from tools.qualify_hia_selfhost import build_seed, compile_stage


CASES = ROOT / "examples/hia_program"


def source(name):
    return (CASES / (name + ".hepta")).read_bytes()


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def binding(name, typ):
    return {"name": name, "type": typ}


def op(name, args, outputs, **attrs):
    return {"op": name, "args": args, "out": outputs, "attrs": attrs}


def product(width):
    # New programs with one through eight fields, a new CFG and fresh SSA names.
    fields = [binding(f"slot{i}", "usize" if i else "buffer") for i in range(width)]
    scalar = binding("amount", "usize")
    dest = [binding(f"unboxed{i}", f["type"]) for i, f in enumerate(fields)]
    ops = [
        op("buffer.try_new", ["amount"], [binding("input_buf", "buffer"), binding("ok", "bool")]),
        op("record.make", ["input_buf"] + ["amount"] * (width - 1), [binding("built", "Payload")]),
    ]
    done = [
        op("record.unpack", ["delivered"], dest),
        op("buffer.len", ["unboxed0"], [binding("size", "usize")]),
        op("owner.drop", ["unboxed0"], []),
    ]
    blocks = [
        {"id": "make", "params": [scalar], "ops": ops,
         "term": {"op": "jump", "target": "consume", "args": ["built"]}},
        {"id": "consume", "params": [binding("delivered", "Payload")], "ops": done,
         "term": {"op": "ret", "values": [f"unboxed{width-1}" if width > 1 else "size"]}},
    ]
    return {"schema": "hepta.hia.composite.v1", "module": "transport",
            "types": [{"kind": "record", "name": "Payload", "params": [], "fields": fields}],
            "functions": [{"name": "roundtrip", "params": [scalar], "returns": ["usize"],
                           "effects": ["alloc"], "entry": "make", "blocks": blocks}]}


class NominalEntry:
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory(prefix="hia-nominal-")
        cls.addClassCleanup(tmp.cleanup)
        cls.work = Path(tmp.name)
        chosen = os.environ.get("HEPTA_HIA_NOMINAL_TEST_COMPILER")
        if chosen:
            cls.compiler = Path(chosen)
        else:
            seed, _ = build_seed(cls.work)
            cls.compiler, _ = compile_stage(cls.work, "B1", seed, (BOOT / "selfhost.hepta").read_bytes(),
                                            image_format="seed-shared")
        data, _, cls.images = bootstrap_pair(cls.work, cls.compiler, capture(cls.profile),
                                             cls.profile + "_import", "packed")
        cls.backend = cls.work / "W4.image.bin"
        cls.entry = cls.work / "entry"
        cls.entry.write_bytes(data)
        cls.entry.chmod(0o500)

    def check_bytes(self, raw):
        actual = self.invoke(raw)
        self.assertEqual(actual.returncode, 0)
        _ELF(actual.stdout, 1)
        core = verify_program(raw).as_dict()
        core["schema"] = "hepta.hia.program.v8"
        expected, _ = compile_stage(self.work, "expected", self.backend, render_assembly(core).encode())
        self.assertEqual(actual.stdout, expected.read_bytes())
        return actual.stdout

    def invoke(self, raw):
        p = subprocess.run([self.entry], cwd=self.work, input=raw, capture_output=True,
                           env={"LANG": "C", "PATH": ""}, timeout=15)
        self.assertFalse(p.stderr)
        return p

    def reject(self, raw, *, invalid=True):
        if invalid:
            with self.assertRaises(HIAProgramRejected):
                verify_program(raw)
        actual = self.invoke(raw)
        self.assertIn(actual.returncode, (2, 3))
        self.assertFalse(actual.stdout)

    def test_unqualified_build(self):
        report = self.work / "missing-cold.json"
        report.write_bytes(b"{}")
        with self.assertRaises(ValueError):
            build(self.profile, self.work / "unqualified", self.compiler, report)
        self.assertFalse((self.work / "unqualified").exists())


class RecordTests(NominalEntry, unittest.TestCase):
    profile = "record"

    def test_generator(self):
        self.assertEqual(render_assembly(document()).encode(), PATH.read_bytes())

    def test_raw(self):
        for name in ("stored_loan_record", "partial_record"):
            body = source(name)
            expected = self.check_bytes(body)
            reordered = encode(json.loads(body))
            self.assertEqual(self.check_bytes(reordered), expected)

    def test_widths(self):
        for width in range(1, 9):
            with self.subTest(width=width):
                self.check_bytes(encode(product(width)))
        self.reject(encode(product(9)), invalid=False)

    def test_renamed(self):
        raw = source("partial_record").replace(b"OwnedValue", b"Parcel").replace(b"replace", b"swap")
        raw = raw.replace(b'"data"', b'"contents"').replace(b'"marker"', b'"ordinal"')
        self.check_bytes(raw)
        obj = json.loads(raw)
        ops = obj["functions"][0]["blocks"][0]["ops"]
        ops[3]["attrs"]["value"] = 223
        self.check_bytes(encode(obj))

    def test_take_from_full_then_abandon(self):
        obj = product(1)
        obj["schema"] = "hepta.hia.composite.v3"
        ops = obj["functions"][0]["blocks"][1]["ops"]
        empty = {"partial": "Payload", "initialized": []}
        ops[0:1] = [op("record.take", ["delivered"], [binding("unboxed0", "buffer"),
                                                     binding("rest", empty)], field="slot0"),
                    op("record.abandon", ["rest"], [])]
        self.check_bytes(encode(obj))

    def test_partial_states(self):
        for index, changes in enumerate((
            lambda ops: ops[0]["out"][0]["type"].update(initialized=["data"]),
            lambda ops: ops[2]["attrs"].update(field="missing"),
            lambda ops: ops[2]["out"][0]["type"].update(initialized=[]),
            lambda ops: ops[4]["out"][0]["type"].update(initialized=["marker", "data"]),
            lambda ops: ops[4]["attrs"].update(field="data"),
            lambda ops: ops[5]["out"][1]["type"].update(initialized=["data"]),
            lambda ops: ops[6].update(args=["original"]),
            lambda ops: ops[8].update(args=["initialized", "replacement"]),
            lambda ops: ops[9].update(args=["without_data"]),
            lambda ops: ops[10]["out"][1].update(type="u32"),
            lambda ops: ops[10]["out"][1].update(name="marker"),
            lambda ops: ops[10]["out"][1].update(name="__hia_hidden"),
            lambda ops: ops[10]["out"][1].update(name="h2internal_99"),
            lambda ops: ops[10]["out"][1].update(name="bad-name"),
            lambda ops: ops.insert(6, copy.deepcopy(ops[5])),
        )):
            with self.subTest(index=index):
                obj = json.loads(source("partial_record"))
                changes(obj["functions"][0]["blocks"][0]["ops"])
                self.reject(encode(obj))

    def test_loans_and_edges(self):
        for index, changes in enumerate((
            lambda d, e, u: d["fields"][0].update(name="reader"),
            lambda d, e, u: d["fields"][2].update(type="buffer"),
            lambda d, e, u: e["ops"][4].update(args=["owner", "reader", "writer"]),
            lambda d, e, u: e["term"]["then"].update(args=["owner", "writer", "reader"]),
            lambda d, e, u: e["term"]["else"].update(args=[]),
            lambda d, e, u: e["term"]["else"].update(args=["stored_value", "stored_value"]),
            lambda d, e, u: u["ops"][0]["out"][0].update(name="owner"),
            lambda d, e, u: u["ops"][0]["out"][1].update(type="readbuf"),
            lambda d, e, u: u["ops"][2].update(args=["reader", "zero"]),
            lambda d, e, u: u["ops"].pop(3),
            lambda d, e, u: u["ops"].pop(),
        )):
            with self.subTest(index=index):
                obj = json.loads(source("stored_loan_record"))
                changes(obj["types"][0], *obj["functions"][0]["blocks"])
                self.reject(encode(obj))

    def test_scope(self):
        for name in ("generic_owned_enum", "cooperative_task"):
            self.reject(source(name), invalid=False)
        data = encode(product(2))
        self.reject(data + b"{}", invalid=False)
        self.reject(b'{"module":"transport",' + data[1:], invalid=False)


def sum_program(width, selected):
    row = json.loads(source("generic_owned_enum"))
    decl = row["types"][0]
    decl["name"] = "Shipment"
    decl["params"] = [f"T{i}" for i in range(width)]
    decl["variants"] = [{"name": f"arm{i}", "fields": [binding("parcel", f"T{i}")]}
                        for i in range(width)]
    fn = row["functions"][0]
    left, right, inspect = fn["blocks"][1:4]
    typ = {"name": decl["name"], "args": ["buffer"] * width}
    for block, index in ((left, selected), (right, (selected + 1) % width)):
        block["ops"][0]["out"][0]["type"] = typ
        block["ops"][0]["attrs"]["variant"] = f"arm{index}"
    inspect["params"][0]["type"] = typ
    inspect["term"]["cases"] = [{"variant": f"arm{i}", "target": "yes" if i % 2 else "no", "args": []}
                                for i in reversed(range(width))]
    return row


class EnumTests(NominalEntry, unittest.TestCase):
    profile = "enum"

    def test_generator(self):
        from tools.generate_hia_enum_import import PATH as enum_path, document as enum_document
        self.assertEqual(render_assembly(enum_document()).encode(), enum_path.read_bytes())

    def test_raw_and_case_order(self):
        raw = source("generic_owned_enum")
        expected = self.check_bytes(raw)
        item = json.loads(raw)
        item["functions"][0]["blocks"][3]["term"]["cases"].reverse()
        self.assertEqual(self.check_bytes(encode(item)), expected)

    def test_arities(self):
        for width in (2, 3, 4):
            for index in range(width):
                with self.subTest(width=width, index=index):
                    self.check_bytes(encode(sum_program(width, index)))
        self.reject(encode(sum_program(5, 3)), invalid=False)

    def test_linear_match(self):
        for index, changes in enumerate((
            lambda d, f, m: d["params"].reverse(),
            lambda d, f, m: d["params"].__setitem__(1, "T0"),
            lambda d, f, m: d["variants"][0].update(name="arm1"),
            lambda d, f, m: d["variants"][0]["fields"][0].update(type="Unknown"),
            lambda d, f, m: d["variants"][1]["fields"][0].update(name="h2internal_1"),
            lambda d, f, m: f["blocks"][1]["ops"][0]["attrs"].update(variant="arm3"),
            lambda d, f, m: f["blocks"][2]["ops"][0].update(args=[]),
            lambda d, f, m: m["term"]["cases"].pop(),
            lambda d, f, m: m["term"]["cases"][0].update(variant="arm1"),
            lambda d, f, m: m["term"]["cases"][0].update(args=["value"]),
            lambda d, f, m: m["term"]["cases"][1].update(target="inspect"),
            lambda d, f, m: m["term"].update(value="left_value"),
            lambda d, f, m: m["params"][0]["type"].update(args=["buffer", "buffer"]),
        )):
            with self.subTest(index=index):
                row = sum_program(3, 1)
                fn = row["functions"][0]
                changes(row["types"][0], fn, fn["blocks"][3])
                # Permuted generic parameters are valid generally. The selected
                # profile admits only a positional one-to-one field mapping.
                self.reject(encode(row), invalid=(index != 0))

    def test_distinct_profiles(self):
        for name in ("partial_record", "stored_loan_record", "cooperative_task"):
            self.reject(source(name), invalid=False)


if __name__ == "__main__":
    unittest.main()
