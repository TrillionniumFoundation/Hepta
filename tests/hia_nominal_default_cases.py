"""Ordinary valid composite inputs for default native admission controls."""
from copy import deepcopy
import json
from pathlib import Path

from tests.test_hia_program import b, c, f, i, ret
from tests.test_hia_program_composite import (
    enum_owner_program, module, record, stored_loan_program, task_program,
)
from tests.test_hia_partial_record import roundtrip_program, chain_partial_program


def returned_field_program():
    """One declared field origin, used and ended before its owning buffer."""
    view = record("View", [("bytes", "readbuf"), ("tag", "u8")])
    helper = f("read_view", [("view", "View")], ["readbuf"], [], [
        b("entry", [("view", "View")], [
            i("record.unpack", ["view"], [("parent", "readbuf"), ("tag", "u8")]),
            i("borrow.read", ["parent"], [("result", "readbuf")]),
        ], ret("result")),
    ])
    helper["return_loans"] = [{"param": "view", "fields": ["bytes"]}]
    caller = f("observe", [], ["u8"], ["alloc", "read", "write", "trap"], [
        b("entry", [], [
            c("size", "usize", 1), c("zero", "usize", 0),
            i("buffer.new", ["size"], [("owner", "buffer")]),
            i("borrow.mut", ["owner"], [("writer", "mutbuf")]),
            c("value", "u8", 73),
            i("buffer.store", ["writer", "zero", "value"]),
            i("loan.end", ["writer"]),
            i("borrow.read", ["owner"], [("parent", "readbuf")]),
            c("tag", "u8", 9),
            i("record.make", ["parent", "tag"], [("view", "View")]),
            i("call", ["view"], [("child", "readbuf")], function="read_view"),
            i("buffer.load", ["child", "zero"], [("answer", "u8")]),
            i("loan.end", ["child"]),
            i("record.unpack", ["view"], [("retained", "readbuf"), ("old_tag", "u8")]),
            i("loan.end", ["retained"]), i("owner.drop", ["owner"]),
        ], ret("answer")),
    ])
    result = module([view], helper, caller)
    result["schema"] = "hepta.hia.composite.v4"
    return result


def cases(root):
    chain = json.loads((Path(root) / "examples/hia_recursive_chain/composite_v2.hepta").read_bytes())
    return (
        ("stored-loans-v1", stored_loan_program()),
        ("generic-enum-owners-v1", enum_owner_program()),
        ("cooperative-task-v1", task_program()),
        ("recursive-chain-v2", chain),
        ("partial-roundtrip-v3", roundtrip_program()),
        ("partial-chain-v3", chain_partial_program()),
        ("returned-field-v4", returned_field_program()),
    )
