"""Observe the explicit 1918 preparation domain with the retained custody.

The original 1911 observer remains unchanged. Exact record, binary table and
policy endpoints are reversible; neither endpoint nor a diagnostic report
grants cold, native, Worker or production qualification.
"""
from __future__ import annotations

import ast
import copy
from pathlib import Path
import struct
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import capture_hia_native_service_preparation_products as retained
from tools import hia_front_word_c2_extended_profile as current

prior = retained.prior
DEVELOPMENT_RECORD = retained.DEVELOPMENT_RECORD
TABLE, POLICY = retained.TABLE, retained.POLICY
PRIOR_SERVICE_OBSERVER_PIN = (11683, "aa4d70ae5d4ab33936fc4aac7bc3cc610ab8603742e5e9f84d942feba49bf42f")
EXTENDED_PROFILE_PIN = (3932, "c254a60e639a378c44064d0b0e097eee705b78f1deca8359345e799b6b00f058")
PREVIOUS = {
    "record": (317252, "23454054245e6f305c46ef48d6b5ec6888b7514c93dd0c3ef16d58f319778200"),
    "table": (383102, "53c5eba5f21ad12ab10da0412df58cbb2b2cfce25042485a3498a93d1bb13d19"),
    "policy": (120142, "77713df93b2fa961c6b7cec42de6532b4313f6d9582a4e4940d7d91600364d22"),
}
CURRENT = {
    "record": (318078, "9bc0bb5d0ae1e93420603b3b25c45033a06d5caa0860174c1a78011399c92277"),
    "table": (384138, "81a7c8be37b65652ea675f12f33c1ccadca91cb839c2f41a8ac62df1dfceec9e"),
    "policy": (120143, "64be869f15bb38384f4ea2eeb173311776e9a7c23169773793b555eff6e81f68"),
}

# These are exact full-byte splice witnesses, not a new binary interpreter.
# Offsets refer to the complete retained 383102-byte HIAWMT02 table.
TABLE_PATCHES = (
    (24, bytes.fromhex('7ed8050000000000'), bytes.fromhex('8adc050000000000')),
    (102972, bytes.fromhex('7f0d000000000000'), bytes.fromhex('8d0d000000000000')),
    (102988, bytes.fromhex('2228040000000000'), bytes.fromhex('2e2c040000000000')),
    (181400, bytes.fromhex(''), bytes.fromhex('3d00000000000000222c0a20202020226578616d706c65732f6869615f626f6f7473747261702f636f72655f74797065645f776f726b73706163652e6865707461223a20220400000000000000390000000000000006000000000000006578616d706c65732f6869615f626f6f7473747261702f636f72655f74797065645f776f726b73706163652e686570746100000000000000004200000000000000222c0a20202020226578616d706c65732f6869615f626f6f7473747261702f636f72655f74797065645f776f726b73706163655f6a736f6e2e6865707461223a202204000000000000003e0000000000000006000000000000006578616d706c65732f6869615f626f6f7473747261702f636f72655f74797065645f776f726b73706163655f6a736f6e2e686570746100000000000000004a00000000000000222c0a20202020226578616d706c65732f6869615f626f6f7473747261702f636f72655f74797065645f776f726b73706163655f6d6174657269616c697a65722e6865707461223a20220400000000000000460000000000000006000000000000006578616d706c65732f6869615f626f6f7473747261702f636f72655f74797065645f776f726b73706163655f6d6174657269616c697a65722e686570746100000000000000004700000000000000222c0a20202020226578616d706c65732f6869615f626f6f7473747261702f636f72655f74797065645f776f726b73706163655f70726f6a6563746f722e6865707461223a20220400000000000000430000000000000006000000000000006578616d706c65732f6869615f626f6f7473747261702f636f72655f74797065645f776f726b73706163655f70726f6a6563746f722e68657074610000000000000000')),
    (350376, bytes.fromhex(''), bytes.fromhex('3200000000000000222c0a202020202268657074612f6e61746976652f636172726965725f63656c6c5f64697370617463682e696e63223a202204000000000000002e00000000000000060000000000000068657074612f6e61746976652f636172726965725f63656c6c5f64697370617463682e696e6300000000000000003300000000000000222c0a202020202268657074612f6e61746976652f636172726965725f696d6167655f64697370617463682e696e63223a202204000000000000002f00000000000000060000000000000068657074612f6e61746976652f636172726965725f696d6167655f64697370617463682e696e630000000000000000')),
    (358378, bytes.fromhex(''), bytes.fromhex('2f00000000000000222c0a2020202022746f6f6c732f6869615f636f72655f756e7061636b5f7472616e73616374696f6e2e53223a202204000000000000002b000000000000000600000000000000746f6f6c732f6869615f636f72655f756e7061636b5f7472616e73616374696f6e2e530000000000000000')),
)


def _retained_inputs():
    current.require(current.pin(Path(retained.__file__).read_bytes()) == PRIOR_SERVICE_OBSERVER_PIN,
                    "complete retained service product observer changed")
    current.require(current.pin(Path(current.__file__).read_bytes()) == EXTENDED_PROFILE_PIN,
                    "complete extended source profile changed")
    current.require(retained.CURRENT == PREVIOUS,
                    "complete retained Worker product endpoints differ")


def _record_transition(raw, before, after):
    current.require(type(raw) is bytes and current.pin(raw) == before["record"],
                    "unreviewed complete extended Worker record")
    value = prior._json(raw)
    current.require(prior._encoded(value) == raw and value["table_path"] == TABLE
                    and value["source_path"] == POLICY
                    and (value["table_bytes"], value["table_sha256"]) == before["table"]
                    and value["source_sha256"] == before["policy"][1],
                    "extended Worker development record relation differs")
    adding = before == PREVIOUS and after == CURRENT
    current.require(adding or (before == CURRENT and after == PREVIOUS),
                    "unregistered extended Worker record transition")
    successor = copy.deepcopy(value)
    paths = successor["sources"]["native_source_authority"]["paths"]
    runtime = successor["sources"]["runtime_files"]
    for domain, count in ((paths, 1911), (runtime, 1721)):
        current.require(type(domain) is list and all(type(name) is str for name in domain)
                        and domain == sorted(set(domain))
                        and len(domain) == count + (0 if adding else 7)
                        and all(domain.count(name) == int(not adding) for name in current.ADDITIONS),
                        "extended Worker record exact source path domain differs")
        if adding:
            domain.extend(current.ADDITIONS)
            domain.sort()
        else:
            for name in current.ADDITIONS:
                domain.remove(name)
    embedded = successor["sources"]["native_source_authority"]
    current.require(set(embedded) == {"schema", "paths", "backend_domain_hex", "binding"},
                    "extended Worker record authority shape differs")
    authority = current.encoded({"schema": embedded["schema"], "paths": embedded["paths"]})
    current.require(current.pin(authority) == (current.AUTHORITY_PIN if adding
                                              else current.PRIOR_AUTHORITY_PIN),
                    "extended Worker record complete authority differs")
    successor["table_bytes"], successor["table_sha256"] = after["table"]
    successor["source_sha256"] = after["policy"][1]
    result = prior._encoded(successor)
    current.require(current.pin(result) == after["record"],
                    "whole extended Worker record endpoint differs")
    return result


def record_predecessor(raw):
    _retained_inputs()
    result = _record_transition(raw, CURRENT, PREVIOUS)
    current.require(retained.record_current(result) == result,
                    "retained complete 1911 Worker record relation differs")
    current.require(_record_transition(result, PREVIOUS, CURRENT) == raw,
                    "complete extended Worker record forward replay differs")
    return result


def record_current(raw):
    if type(raw) is bytes and current.pin(raw) == CURRENT["record"]:
        record_predecessor(raw)
        return raw
    result = _record_transition(raw, PREVIOUS, CURRENT)
    current.require(record_predecessor(result) == raw, "complete extended Worker record inverse differs")
    return result


def _table_transition(raw, before, after):
    current.require(type(raw) is bytes and current.pin(raw) == before["table"],
                    "unreviewed complete extended Worker binary table")
    adding = before == PREVIOUS and after == CURRENT
    current.require(adding or (before == CURRENT and after == PREVIOUS),
                    "unregistered extended Worker table transition")
    operations = []
    shift = 0
    for position, old, new in TABLE_PATCHES:
        operations.append((position, old, new) if adding else (position + shift, new, old))
        shift += len(new) - len(old)
    current.require(shift == CURRENT["table"][0] - PREVIOUS["table"][0]
                    and [row[0] for row in operations] == sorted({row[0] for row in operations}),
                    "extended Worker table splice domain differs")
    result = raw
    for position, old, new in reversed(operations):
        current.require(0 <= position <= len(result) and result[position:position + len(old)] == old,
                        "extended Worker table complete splice input differs")
        result = result[:position] + new + result[position + len(old):]
    current.require(current.pin(result) == after["table"],
                    "whole extended Worker table endpoint differs")
    return result


def table_current(raw):
    if type(raw) is bytes and current.pin(raw) == CURRENT["table"]:
        previous = _table_transition(raw, CURRENT, PREVIOUS)
        current.require(_table_transition(previous, PREVIOUS, CURRENT) == raw,
                        "complete extended Worker table forward replay differs")
        return raw
    result = _table_transition(raw, PREVIOUS, CURRENT)
    current.require(_table_transition(result, CURRENT, PREVIOUS) == raw,
                    "complete extended Worker table inverse differs")
    return result


def _policy_transition(raw, before, after):
    current.require(type(raw) is bytes and current.pin(raw) == before["policy"],
                    "unreviewed complete extended Worker policy")
    current.require((before == PREVIOUS and after == CURRENT)
                    or (before == CURRENT and after == PREVIOUS),
                    "unregistered extended Worker policy transition")
    result = raw
    for old, new in zip(struct.unpack("<4Q", bytes.fromhex(before["table"][1])),
                        struct.unpack("<4Q", bytes.fromhex(after["table"][1]))):
        first, replacement = ('{"value":%d}' % old).encode(), ('{"value":%d}' % new).encode()
        current.require(result.count(first) == 1 and result.count(replacement) == 0,
                        "extended Worker policy digest constant inventory differs")
        result = result.replace(first, replacement)
    current.require(current.pin(result) == after["policy"],
                    "whole extended Worker policy endpoint differs")
    return result


def policy_current(raw):
    if type(raw) is bytes and current.pin(raw) == CURRENT["policy"]:
        previous = _policy_transition(raw, CURRENT, PREVIOUS)
        current.require(_policy_transition(previous, PREVIOUS, CURRENT) == raw,
                        "complete extended Worker policy forward replay differs")
        return raw
    result = _policy_transition(raw, PREVIOUS, CURRENT)
    current.require(_policy_transition(result, CURRENT, PREVIOUS) == raw,
                    "complete extended Worker policy inverse differs")
    return result


def _capture_record(source, reader, tracked, complete, observed, states, payloads, result):
    _retained_inputs()
    capture_record = current.retained_function(retained, "_capture_record", PRIOR_SERVICE_OBSERVER_PIN, {
        "current": current, "prior": prior, "PREVIOUS": PREVIOUS, "CURRENT": CURRENT,
        "record_current": record_current,
    })
    captured = capture_record(source, reader, tracked, complete, observed, states, payloads, result)
    relations = {}
    for name, role, check in ((TABLE, "table", table_current), (POLICY, "policy", policy_current)):
        actual, info = reader.read(name)
        current.require(prior.pin(actual) == observed[name]
                        and prior.file_identity(info) == states[name],
                        "extended Worker native relation changed during capture")
        known = current.pin(actual) in (PREVIOUS[role], CURRENT[role])
        if known:
            check(actual)
        # Retain the original incomplete diagnostic behavior. Unreviewed
        # partial products are observed, never labelled an admitted endpoint.
        current.require(not complete or known, "complete extended Worker endpoint is not reviewed")
        relations[name] = {"complete_endpoint_relation_verified": known,
                           "native_or_cold_qualification": False}
    result["extended_worker_endpoint_relations"] = relations
    return captured


def _verify_record(reader, captured):
    return current.retained_function(retained, "_verify_record", PRIOR_SERVICE_OBSERVER_PIN)(reader, captured)


def selected_scope(namespace=None):
    _retained_inputs()
    old = retained.current
    raw = Path(prior.__file__).read_bytes()
    current.require(current.pin(raw) == old.PRIOR_PRODUCTS_PIN,
                    "complete retained preparation observer changed")
    # First select the exact already-retained 1911 observer; then select only
    # this profile's metadata. Both operations prove the complete AST inverse.
    selected = old.replace_constants(ast.parse(raw), (
        (115086, old.AUTHORITY_PIN[0], 1),
        (old.PRIOR_AUTHORITY_PIN[1], old.AUTHORITY_PIN[1], 1),
        ("inline-read-guarded-word-c2-1910", old.AUTHORITY_PROFILE, 1),
        (1910, 1911, 3),
        ("inline-read-guarded-word-c2-v1", old.PROFILE, 1),
    ))
    selected = current.replace_constants(selected, (
        (current.PRIOR_AUTHORITY_PIN[0], current.AUTHORITY_PIN[0], 1),
        (current.PRIOR_AUTHORITY_PIN[1], current.AUTHORITY_PIN[1], 1),
        (old.AUTHORITY_PROFILE, current.AUTHORITY_PROFILE, 1),
        (1911, 1918, 3),
        (old.PROFILE, current.PROFILE, 1),
    ))
    selected = current.retained_function(retained, "_record_scope", PRIOR_SERVICE_OBSERVER_PIN)(selected)
    if namespace is None:
        namespace = {}
    namespace.update(__name__="tools._extended_preparation_products", __file__=prior.__file__,
                     __package__="tools", _SERVICE_RECORD=DEVELOPMENT_RECORD,
                     _service_record_capture=_capture_record, _service_record_verify=_verify_record)
    exec(compile(ast.fix_missing_locations(selected), "<extended-preparation-products>", "exec"), namespace)
    return namespace


def capture(source, preparation, source_input, expected_head, output):
    return selected_scope()["capture"](source, preparation, source_input, expected_head, output)


def main():
    return selected_scope()["main"]()


if __name__ == "__main__":
    main()
