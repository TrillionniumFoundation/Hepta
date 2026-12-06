"""Observe exact 1911-source preparation products with the original custody."""
import ast
import copy
from hashlib import sha1
import json
from pathlib import Path
import stat
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import capture_hia_native_preparation_products as prior
from tools import hia_front_word_c2_service_profile as current

DEVELOPMENT_RECORD = "docs/HIA_WORKER_MANIFEST_CURRENT_RECORDS.json"
TABLE = "examples/hia_bootstrap/worker_manifest_current_tables.hiastd"
POLICY = "examples/hia_bootstrap/source_worker_manifest_current.hepta"
PREVIOUS = {
    "record": (317128, "36f6ca125e8dda838b4d704ecb89ca1f8ab456e236f6099b25694b1f65189925"),
    "table": (382948, "18a3a7a329c0e4e1bcfe54a5091a207aaa0417b0fb4c3a409d4472f2bbae6987"),
    "policy": (120142, "d67770e52e3e440f227c0af0ecc344971e659bf2d4a9ed095063de1587851ff0"),
}
CURRENT = {
    "record": (317252, "23454054245e6f305c46ef48d6b5ec6888b7514c93dd0c3ef16d58f319778200"),
    "table": (383102, "53c5eba5f21ad12ab10da0412df58cbb2b2cfce25042485a3498a93d1bb13d19"),
    "policy": (120142, "77713df93b2fa961c6b7cec42de6532b4313f6d9582a4e4940d7d91600364d22"),
}


def _record_transition(raw, before, after):
    """Authenticate the full records and the exact five-field relation."""
    current.require(type(raw) is bytes and current.pin(raw) == before["record"],
                    "unreviewed complete Worker development record")
    value = prior._json(raw)
    current.require(prior._encoded(value) == raw and value["table_path"] == TABLE
                    and value["source_path"] == POLICY
                    and (value["table_bytes"], value["table_sha256"]) == before["table"]
                    and value["source_sha256"] == before["policy"][1],
                    "Worker development record relation differs")
    successor = copy.deepcopy(value)
    paths = successor["sources"]["native_source_authority"]["paths"]
    runtime = successor["sources"]["runtime_files"]
    adding = before == PREVIOUS and after == CURRENT
    current.require(adding or (before == CURRENT and after == PREVIOUS),
                    "unregistered Worker development record transition")
    for domain, count in ((paths, 1910), (runtime, 1720)):
        current.require(type(domain) is list and all(type(name) is str for name in domain)
                        and domain == sorted(set(domain))
                        and len(domain) == count + (not adding)
                        and domain.count(current.SERVICE) == int(not adding),
                        "Worker record source path domain differs")
        if adding:
            domain.append(current.SERVICE)
            domain.sort()
        else:
            domain.remove(current.SERVICE)
    embedded = successor["sources"]["native_source_authority"]
    current.require(set(embedded) == {"schema", "paths", "backend_domain_hex", "binding"},
                    "Worker record authority shape differs")
    authority = current.encoded({"schema": embedded["schema"], "paths": embedded["paths"]})
    current.require(current.pin(authority) == (current.AUTHORITY_PIN if adding
                                              else current.PRIOR_AUTHORITY_PIN),
                    "Worker record complete authority relation differs")
    successor["table_bytes"], successor["table_sha256"] = after["table"]
    successor["source_sha256"] = after["policy"][1]
    result = prior._encoded(successor)
    current.require(current.pin(result) == after["record"],
                    "whole Worker development record endpoint differs")
    return result


def record_predecessor(raw):
    result = _record_transition(raw, CURRENT, PREVIOUS)
    current.require(_record_transition(result, PREVIOUS, CURRENT) == raw,
                    "complete Worker record forward replay differs")
    return result


def record_current(raw):
    if type(raw) is bytes and current.pin(raw) == CURRENT["record"]:
        record_predecessor(raw)
        return raw
    result = _record_transition(raw, PREVIOUS, CURRENT)
    current.require(record_predecessor(result) == raw, "complete Worker record inverse differs")
    return result


def _capture_record(source, reader, tracked, complete, observed, states, payloads, result):
    """Observe the one hosted record without adding it to native pin maps."""
    row = tracked.get(DEVELOPMENT_RECORD)
    current.require(row is not None and row[0] in ("100644", "100755") and row[1] == "blob",
                    "Worker development record must be a committed regular file")
    size = int(prior._git(source, "cat-file", "-s", row[2]))
    current.require(0 <= size <= prior.MAXIMUM_SOURCE_BYTES, "Worker record Git input exceeds bounds")
    original = prior._git(source, "cat-file", "blob", row[2])
    current.require(len(original) == size and sha1(b"blob " + str(size).encode() + b"\0" + original).hexdigest() == row[2],
                    "Worker development record Git bytes differ")
    record_current(original)
    raw, info = reader.read(DEVELOPMENT_RECORD)
    selected = CURRENT if current.pin(raw) == CURRENT["record"] else PREVIOUS
    record_current(raw)
    relation = {}
    for name, role in ((TABLE, "table"), (POLICY, "policy")):
        actual, native_info = reader.read(name)
        current.require(prior.pin(actual) == observed[name]
                        and prior.file_identity(native_info) == states[name],
                        "Worker record native source changed during capture")
        relation[name] = {"actual": observed[name],
                          "recorded": dict(zip(("bytes", "sha256"), selected[role]))}
    matches = all(value["actual"] == value["recorded"] for value in relation.values())
    current.require(not complete or (selected == CURRENT and matches),
                    "complete Worker development record differs from actual native table or policy")
    mode = "100755" if info.st_mode & 0o100 else "100644"
    before = prior.pin(original)
    observed_record = prior.pin(raw)
    record = {"path": DEVELOPMENT_RECORD, "kind": "development_record", "before": before,
              "git_before": {"path": DEVELOPMENT_RECORD, "git_mode": row[0], "git_blob": row[2], **before},
              **observed_record, "mode": stat.S_IMODE(info.st_mode), "git_mode": mode,
              "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest(),
              "changed": raw != original, "mode_changed": mode != row[0],
              "native_relation": relation, "matches_native_bytes": matches,
              "native_authority_member": False, "producer_rerun": False}
    if record["changed"] or record["mode_changed"]:
        member = f"product-{len(payloads):06d}.bin"
        payloads[DEVELOPMENT_RECORD] = (member, raw)
        record["member"] = member
        result["files"].append(record)
    result["development_records"] = [record]
    return raw, info


def _verify_record(reader, captured):
    current.require(prior._same_capture(captured, reader.read(DEVELOPMENT_RECORD)),
                    "Worker development record changed during preparation-product capture")


def _record_scope(selected):
    """Three explicit statement selections, with the entire observer inverse."""
    original = copy.deepcopy(selected)
    selected = copy.deepcopy(selected)
    dump = lambda node: ast.dump(node, include_attributes=False)
    changes = (
        ('require(set(tracked_changes) <= set(names) | {DEVELOPMENT_ALIAS}, '
         '"unreviewed tracked source change outside author output domain: " '
         '+ repr(sorted(set(tracked_changes) - set(names) - {DEVELOPMENT_ALIAS})))',
         'require(set(tracked_changes) <= set(names) | {DEVELOPMENT_ALIAS, _SERVICE_RECORD}, '
         '"unreviewed tracked source change outside author output domain: " '
         '+ repr(sorted(set(tracked_changes) - set(names) - {DEVELOPMENT_ALIAS, _SERVICE_RECORD})))'),
        ('require(after is None or observed == after, "actual preparation bytes differ from after-source pins")',
         'require(after is None or observed == after, "actual preparation bytes differ from after-source pins")\n'
         'service_record_capture = _service_record_capture(source, reader, tracked, complete, observed, states, payloads, result)'),
        ('require(_same_capture((authority_raw, authority_info), reader.read(AUTHORITY, 1048576)), '
         '"native authority changed during product capture")',
         'require(_same_capture((authority_raw, authority_info), reader.read(AUTHORITY, 1048576)), '
         '"native authority changed during product capture")\n'
         '_service_record_verify(reader, service_record_capture)'),
    )
    for before, after in changes:
        first, replacement = ast.parse(before).body, ast.parse(after).body
        found = []
        for owner in ast.walk(selected):
            for _, values in ast.iter_fields(owner):
                if isinstance(values, list):
                    found.extend((values, index) for index, node in enumerate(values)
                                 if isinstance(node, ast.AST) and dump(node) == dump(first[0]))
        current.require(len(found) == 1, "Worker record observer selection inventory differs")
        values, index = found[0]
        values[index:index + 1] = replacement
    restored = copy.deepcopy(selected)
    for before, after in reversed(changes):
        first, replacement = ast.parse(before).body, ast.parse(after).body
        found = []
        for owner in ast.walk(restored):
            for _, values in ast.iter_fields(owner):
                if isinstance(values, list):
                    for index in range(len(values) - len(replacement) + 1):
                        fragment = values[index:index + len(replacement)]
                        if all(isinstance(node, ast.AST) for node in fragment) and all(
                                dump(a) == dump(b) for a, b in zip(fragment, replacement)):
                            found.append((values, index))
        current.require(len(found) == 1, "Worker record observer inverse inventory differs")
        values, index = found[0]
        values[index:index + len(replacement)] = first
    current.require(dump(restored) == dump(original), "complete preparation observer AST inverse differs")
    return selected


def selected_scope(namespace=None):
    raw = Path(prior.__file__).read_bytes()
    current.require(current.pin(raw) == current.PRIOR_PRODUCTS_PIN,
                    "complete retained preparation observer changed")
    selected = current.replace_constants(ast.parse(raw), (
        (115086, current.AUTHORITY_PIN[0], 1),
        (current.PRIOR_AUTHORITY_PIN[1], current.AUTHORITY_PIN[1], 1),
        ("inline-read-guarded-word-c2-1910", current.AUTHORITY_PROFILE, 1),
        (1910, 1911, 3),
        ("inline-read-guarded-word-c2-v1", current.PROFILE, 1),
    ))
    selected = _record_scope(selected)
    if namespace is None:
        namespace = {}
    namespace.update(__name__="tools._service_preparation_products", __file__=prior.__file__,
                     __package__="tools", _SERVICE_RECORD=DEVELOPMENT_RECORD,
                     _service_record_capture=_capture_record, _service_record_verify=_verify_record)
    exec(compile(ast.fix_missing_locations(selected), "<service-preparation-products>", "exec"), namespace)
    return namespace


def capture(source, preparation, source_input, expected_head, output):
    return selected_scope()["capture"](source, preparation, source_input, expected_head, output)


def main():
    return selected_scope()["main"]()


if __name__ == "__main__":
    main()
