#!/usr/bin/env python3
"""Read the two original ordinary Worker Store snapshots, without native execution.

This scoped observer accepts only the two retained 37-transaction snapshots.
It does not implement a product Store, cold recovery, or runtime authority.
Full capture and source pins bind the pure decoder and all original state files.
"""
from __future__ import annotations
import argparse
import ast
import base64
import copy
from hashlib import sha256, sha1
import json
from pathlib import Path
import struct

CAPTURE = (159699, "7957e4fad0ffe94ac8c6f50d47e9f05a432692e85107a2450d74d48741bce187")
READBACK = (73095, "390bbd5ff672aec95761fc799fb823a1d3344451fde7a6f17f013cb7c5ccdc84")
SOURCE_PINS = {
    "hepta/hia_agent_store_native.py": (
        45605, "466c91da58b1df84dee618a9eb69145777ac13c3e14c7e598bbbdaae978523b1",
        "4e640dd9184da5b8c073448bb2e006ab93372ed1"),
    "hepta/hia_agent_store.py": (
        55246, "28f8eeeee9b788c36678523434663783406ae7816823be24aeebcd8b201d9367",
        "13cae0273d9eb57a43eda6a307805b859742fbe2"),
}
ORIGINAL_ROOT = "/home/qq/HeptaRuntimeTasks/hia-b0-worker-sha-ordinary-native-pair-20261204-b1359-v1"
TABLES = {1: "artifacts", 2: "profiles", 5: "costs"}
COLUMNS = {
    "artifacts": ("id", "sha256", "uri", "kind", "metadata", "content_key"),
    "profiles": ("id", "sha256", "artifact"),
    "costs": ("sequence", "context_id", "tool", "request_id", "wall_ns", "status", "details"),
}

def need(condition, message):
    if not condition:
        raise ValueError(message)

def digest(raw):
    return sha256(raw).hexdigest()

def pin(raw):
    return {"bytes": len(raw), "sha256": digest(raw)}

def no_duplicates(pairs):
    out = {}
    for key, value in pairs:
        need(key not in out, "duplicate JSON key")
        out[key] = value
    return out

def parse(raw):
    return json.loads(raw, object_pairs_hook=no_duplicates,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))

def wire(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")

def source_decoder(root):
    pins = {}
    for relative, (size, expected, blob) in SOURCE_PINS.items():
        raw = (root / relative).read_bytes()
        need((len(raw), digest(raw)) == (size, expected), "source pin changed: " + relative)
        actual_blob = sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        need(actual_blob == blob, "source Git blob changed")
        pins[relative] = {**pin(raw), "git_blob": actual_blob}
        if relative.endswith("_native.py"):
            module = ast.parse(raw)
    functions = [node for node in module.body if isinstance(node, ast.FunctionDef) and node.name == "_row"]
    need(len(functions) == 1, "exact row decoder missing")
    # Only this exact pure function is evaluated. The module, Store classes,
    # selected-image resolvers, imports and executable launchers are not run.
    namespace = {"struct": struct, "StoreProtocolError": ValueError}
    exec(compile(ast.Module(body=functions, type_ignores=[]),
                 "<source-bound-original-row-decoder>", "exec"), namespace)
    assignments = [node for node in module.body if isinstance(node, ast.Assign)
                   and any(isinstance(t, ast.Name) and t.id == "_COLUMNS" for t in node.targets)]
    need(len(assignments) == 1, "table columns missing")
    declared = ast.literal_eval(assignments[0].value)
    need(all(declared[k] == v for k, v in COLUMNS.items()), "declared table columns changed")
    return namespace["_row"], pins

def encode_row(table, values):
    offset = 32 + 24 * len(values)
    directory, bodies = [], []
    for value in values:
        if value is None:
            kind, body = 0, b""
        elif type(value) is int:
            kind, body = 1, struct.pack("<q", value)
        elif type(value) is str:
            kind, body = 3, value.encode("utf-8")
        else:
            raise ValueError("unobserved row cell type")
        directory.append(struct.pack("<3Q", kind, offset, len(body)))
        bodies.append(body)
        offset += len(body)
    return struct.pack("<8s3Q", b"HIAROW01", 1, table, len(values)) + b"".join(directory + bodies)

def capture_files(raw, original):
    need((len(raw), digest(raw)) == CAPTURE, "original capture bytes changed")
    c = parse(raw)
    need(c["schema"] == "hepta.ordinary-worker-original-store-capture.v1", "capture schema")
    need(c["native_images_executed"] == c["original_business_requests_replayed"] == 0, "capture executed work")
    need(c["complete_original_state_physical_unchanged"] is True, "original capture not stable")
    need((c["original_readback_report"]["bytes"], c["original_readback_report"]["sha256"]) == READBACK,
         "capture original readback binding")
    need(set(c["files"]) == set(c["checked_state_files"]) == {"A", "B"}, "capture cases")
    result = {}
    for case in ("A", "B"):
        inventory = original["state_inventories"][case]["files"]
        need(len(inventory) == 69 and c["checked_state_files"][case] == inventory, "full original state binding")
        expected_names = {"store/namespace.bin", "store/wal.data", "store/wal.lock", "worker.stdout",
                          "artifacts/" + original["comparison"]["manifest_sha256"][case]}
        expected_names |= {f"store/anchor.{n:016x}" for n in range(38)}
        need(set(c["files"][case]) == expected_names, "captured Store coverage")
        result[case] = {}
        for name, record in c["files"][case].items():
            need(set(record) == {"original_pin", "base64"}, "capture record shape")
            b = base64.b64decode(record["base64"], validate=True)
            p = record["original_pin"]
            need(pin(b) == {"bytes": p["bytes"], "sha256": p["sha256"]}, "captured complete bytes changed")
            expected = (original["pins"][ORIGINAL_ROOT + "/ordinary-" + case + "/worker.stdout"]
                        if name == "worker.stdout" else inventory[name])
            need(p == expected, "captured original physical binding changed")
            result[case][name] = b
    return result, c

def decode_store(files, row_decoder):
    wal = files["store/wal.data"]
    need(len(wal) == 26147 and files["store/wal.lock"] == b"", "original WAL extent or lock")
    namespace = files["store/namespace.bin"]
    need(len(namespace) == 16, "namespace extent")
    offset, records, pending, rows, commits = 0, [], None, [], []
    rowids = {table: 0 for table in TABLES}
    while offset < len(wal):
        need(len(wal) - offset >= 96, "truncated WAL frame")
        header = struct.unpack_from("<8s7Q", wal, offset)
        magic, size, tx, kind, table, key_size, row_size, count = header
        need(magic == b"HIAWAL01" and 96 <= size <= len(wal) - offset, "WAL frame extent")
        need(size == 96 + key_size + row_size, "WAL complete payload extent")
        raw = wal[offset:offset + size]
        need(sha256(raw[:-32]).digest() == raw[-32:], "WAL record digest")
        rec = {"offset": offset, "bytes": size, "transaction": tx, "kind": kind,
               "table": table, "sha256": digest(raw), "raw": raw}
        if kind == 1:
            need(pending is None and (table, key_size, row_size, count) == (0, 0, 0, 0),
                 "transaction begin shape")
            need(tx == len(records) + 1, "original transaction sequence")
            pending = {"tx": tx, "row": None}
        elif kind == 2:
            need(pending is not None and tx == pending["tx"] and pending["row"] is None,
                 "original transaction row shape")
            need(table in TABLES and key_size == 32 and count == 0, "row frame shape")
            key = raw[64:96]
            kmagic, version, key_table, rowid = struct.unpack("<8s2Qq", key)
            need((kmagic, version, key_table) == (b"HIARID01", 1, table), "row key binding")
            need(rowid == rowids[table] + 1, "original insert-only row IDs")
            rowids[table] = rowid
            name = TABLES[table]
            values = row_decoder(raw[96:-32], table, len(COLUMNS[name]))
            need(encode_row(table, values) == raw[96:-32], "complete row encoding reconstruction")
            row = {"table": name, "table_id": table, "rowid": rowid,
                   "transaction": tx, "wal_offset": offset,
                   "values": dict(zip(COLUMNS[name], values))}
            pending["row"] = row
            rec["row"] = row
        elif kind == 4:
            need(pending is not None and tx == pending["tx"] and pending["row"] is not None,
                 "transaction commit without complete row")
            need((table, key_size, row_size, count) == (0, 0, 0, 1), "commit count binding")
            rows.append(pending["row"])
            commits.append({"end": offset + size, "tx": tx})
            pending = None
        else:
            raise ValueError("unobserved original WAL operation")
        records.append(rec)
        offset += size
    need(offset == len(wal) and pending is None and len(records) == 111 and len(commits) == 37,
         "complete original WAL transaction closure")
    need(rowids == {1: 28, 2: 8, 5: 1}, "original table counts")
    anchors = []
    expected_anchors = {f"store/anchor.{n:016x}" for n in range(38)}
    need({n for n in files if n.startswith("store/anchor.")} == expected_anchors, "all original anchors")
    for generation, commit in enumerate([{"end": 0, "tx": 0}, *commits]):
        name = f"store/anchor.{generation:016x}"
        a = files[name]
        need(len(a) == 128 and a[:8] == b"HIAWAK01", "anchor extent or magic")
        need(struct.unpack_from("<7Q", a, 8) ==
             (1, generation, commit["end"], generation * 3, generation, commit["tx"], 0),
             "anchor committed transaction state")
        need(a[64:80] == namespace and a[112:] == bytes(16), "anchor namespace or reserved bytes")
        need(a[80:112] == sha256(wal[:commit["end"]]).digest(), "anchor WAL prefix digest")
        anchors.append({"generation": generation, "wal_prefix_bytes": commit["end"],
                        "committed_records": generation * 3, "transactions": generation,
                        "last_transaction_id": commit["tx"], **pin(a)})
    return {"records": records, "rows": rows, "commits": commits, "anchors": anchors}

def checked_reference(reference, artifacts, inventory):
    need(type(reference) is dict and set(reference) == {"id", "uri", "sha256"}, "reference shape")
    by_id = [row for row in artifacts if row["values"]["id"] == reference["id"]]
    by_uri = [row for row in artifacts if row["values"]["uri"] == reference["uri"]]
    need(len(by_id) == len(by_uri) == 1 and by_id[0] is by_uri[0], "id/URI unique same-row resolution")
    row = by_id[0]
    need(row["values"]["sha256"] == reference["sha256"], "registered content differs from reference")
    leaf = "artifacts/" + reference["sha256"]
    need(leaf in inventory and inventory[leaf]["sha256"] == reference["sha256"], "actual leaf content binding")
    return row

def registrations(store, manifest, response, inventory):
    artifacts = [row for row in store["rows"] if row["table"] == "artifacts"]
    profiles = [row for row in store["rows"] if row["table"] == "profiles"]
    costs = [row for row in store["rows"] if row["table"] == "costs"]
    need(len(artifacts) == 28 and len(profiles) == 8 and len(costs) == 1, "registration table counts")
    for field in ("id", "uri", "content_key", "sha256"):
        need(len({row["values"][field] for row in artifacts}) == 28, "non-unique artifact " + field)
    need(len({row["values"]["id"] for row in profiles}) == 8, "non-unique profile")
    for row in artifacts:
        value = row["values"]
        metadata = parse(value["metadata"])
        need(wire(metadata).decode() == value["metadata"], "artifact metadata encoding")
        need(digest(wire({"sha256": value["sha256"], "kind": value["kind"], "metadata": metadata}))
             == value["content_key"], "artifact content-key derivation")
        checked_reference({k: value[k] for k in ("id", "uri", "sha256")}, artifacts, inventory)
    roles = {}
    for group, expected_count in (("profile_manifests", 7), ("resources", 19)):
        need(type(manifest[group]) is dict and len(manifest[group]) == expected_count, "manifest group coverage")
        for name, ref in manifest[group].items():
            row = checked_reference(ref, artifacts, inventory)
            roles[group + "." + name] = row
    need(len({r["rowid"] for r in roles.values()}) == 26, "named manifest references alias")
    need(len(manifest["profiles"]) == 7, "manifest profiles coverage")
    for name, profile in manifest["profiles"].items():
        matching = [r for r in profiles if r["values"]["id"] == profile["id"]]
        need(len(matching) == 1 and profile == {k: matching[0]["values"][k] for k in ("id", "sha256")},
             "manifest profile registration")
        need(parse(matching[0]["values"]["artifact"]) == manifest["profile_manifests"][name],
             "profile points to a different artifact")
    need(response["complete"] is True and response["tool"] == "hia_describe"
         and response["response"]["status"] == "completed", "original completed Describe")
    result = response["response"]["result"]
    manifest_ref = result["manifest"]
    manifest_row = checked_reference(manifest_ref, artifacts, inventory)
    need(result["resources"] == [manifest_ref] and result["next_cursor"] is None, "Describe resource reference")
    roles["response.manifest"] = manifest_row
    catalogs = result["language_catalogs"]
    need(type(catalogs) is list and len(catalogs) == 1, "original language catalog count")
    catalog = catalogs[0]
    matching = [r for r in profiles if r["values"]["id"] == catalog["id"]]
    need(len(matching) == 1 and catalog == {k: matching[0]["values"][k] for k in ("id", "sha256")},
         "language catalog profile registration")
    catalog_row = checked_reference(parse(matching[0]["values"]["artifact"]), artifacts, inventory)
    roles["response.language_catalog"] = catalog_row
    need(len({row["rowid"] for row in roles.values()}) == 28, "all artifact registrations must be reachable")
    for profile in profiles:
        ref = parse(profile["values"]["artifact"])
        need(wire(ref).decode() == profile["values"]["artifact"], "profile reference encoding")
        row = checked_reference(ref, artifacts, inventory)
        need(row["values"]["kind"] == "profile" and profile["values"]["sha256"] == ref["sha256"],
             "profile type/content registration")
    for field, manifest_field in (("artifact_profiles", "artifact"), ("backend_profiles", "backend")):
        need(result[field] == [manifest["profiles"][manifest_field]], "Describe profile list")
    need({p for p in inventory if p.startswith("artifacts/")} ==
         {"artifacts/" + row["values"]["sha256"] for row in artifacts}, "complete actual leaf inventory")
    value = costs[0]["values"]
    need(value["sequence"] == 1 and value["context_id"] is None and value["tool"] == "hia_describe"
         and value["request_id"] == response["response"]["request_id"] and value["status"] == "completed",
         "Describe cost row binding")
    need(type(value["wall_ns"]) is str and value["wall_ns"].isdigit()
         and str(int(value["wall_ns"])) == value["wall_ns"] and int(value["wall_ns"]) > 0,
         "observed cost wall counter")
    need(value["details"] == '{"error":null,"replayed":false}', "Describe cost replay/error")
    return roles, value

def transform(value, relation):
    if type(value) is dict:
        return {key: transform(item, relation) for key, item in value.items()}
    if type(value) is list:
        return [transform(item, relation) for item in value]
    if type(value) is str:
        return relation.get(value, value)
    return value

def row_transform(row, relation, source_cost, target_cost):
    values = transform(row["values"], relation)
    if row["table"] == "profiles":
        values["artifact"] = wire(transform(parse(row["values"]["artifact"]), relation)).decode()
    elif row["table"] == "costs":
        need(row["values"] == source_cost, "original measured cost row changed")
        values["wall_ns"] = target_cost["wall_ns"]
    return values

def reconstruct_store(original, target, source_store, relation, source_cost, target_cost):
    records = []
    for record in source_store["records"]:
        raw = record["raw"]
        if "row" in record:
            row = record["row"]
            values = row_transform(row, relation, source_cost, target_cost)
            payload = encode_row(row["table_id"], [values[name] for name in COLUMNS[row["table"]]])
            body = raw[:96] + payload
            need(len(body) + 32 == len(raw), "original record layout changed")
            raw = body + sha256(body).digest()
        records.append(raw)
    wal = b"".join(records)
    need(wal == target["store/wal.data"], "full original Store WAL reconstruction")
    produced = {"store/namespace.bin": target["store/namespace.bin"],
                "store/wal.lock": original["store/wal.lock"], "store/wal.data": wal}
    for anchor in source_store["anchors"]:
        name = f"store/anchor.{anchor['generation']:016x}"
        raw = original[name]
        produced[name] = (raw[:64] + target["store/namespace.bin"]
                          + sha256(wal[:anchor["wal_prefix_bytes"]]).digest() + raw[112:])
    target_store = {name: raw for name, raw in target.items() if name.startswith("store/")}
    need(produced == target_store, "complete Store files reconstruction")
    return {"files": len(produced), "bytes": sum(map(len, produced.values()))}

def run_negative_controls(files, stores, manifests, responses, inventories, decoder):
    refused = []
    def reject_case(label, callback):
        try:
            callback()
        except (ValueError, struct.error, UnicodeDecodeError, KeyError):
            refused.append(label)
        else:
            raise AssertionError("negative accepted: " + label)
    original = files["A"]
    broken = dict(original)
    w = bytearray(original["store/wal.data"]); w[224] ^= 1
    broken["store/wal.data"] = bytes(w)
    reject_case("WAL changed byte without matching record seal", lambda: decode_store(broken, decoder))
    truncated = dict(original); truncated["store/wal.data"] = truncated["store/wal.data"][:-1]
    reject_case("truncated original WAL", lambda: decode_store(truncated, decoder))
    anchor = dict(original)
    a = bytearray(anchor["store/anchor.000000000000000a"]); a[80] ^= 1
    anchor["store/anchor.000000000000000a"] = bytes(a)
    reject_case("anchor prefix digest mismatch", lambda: decode_store(anchor, decoder))
    namespace = dict(original); namespace["store/namespace.bin"] = bytes(16)
    reject_case("foreign namespace", lambda: decode_store(namespace, decoder))
    def mutation(label, change):
        copied = copy.deepcopy(stores["A"])
        change(copied)
        reject_case(label, lambda: registrations(copied, manifests["A"], responses["A"], inventories["A"]))
    def different_content(s):
        arts = [row for row in s["rows"] if row["table"] == "artifacts"]
        a, b = arts[:2]
        a["values"]["sha256"] = b["values"]["sha256"]
        a["values"]["content_key"] = digest(wire({"sha256": a["values"]["sha256"],
                                                "kind": a["values"]["kind"],
                                                "metadata": parse(a["values"]["metadata"])}))
    mutation("ID resolves to another leaf even with recomputed content key", different_content)
    mutation("duplicate URI registration", lambda s: s["rows"][2]["values"].update(
        uri=s["rows"][0]["values"]["uri"]))
    mutation("different artifact content-key", lambda s: s["rows"][0]["values"].update(content_key="0" * 64))
    mutation("profile serialized reference differs", lambda s: s["rows"][1]["values"].update(
        artifact=wire({"id":"a-"+"0"*32, "uri":"hia://artifacts/"+"0"*32, "sha256":"0"*64}).decode()))
    mutation("missing artifact row", lambda s: s["rows"].pop(0))
    mutation("negative cost counter", lambda s: s["rows"][-1]["values"].update(wall_ns="-1"))
    mutation("replayed cost row", lambda s: s["rows"][-1]["values"].update(
        details='{"error":null,"replayed":true}'))
    missing = dict(inventories["A"])
    leaf = "artifacts/" + manifests["A"]["resources"]["assembly_grammar"]["sha256"]
    del missing[leaf]
    reject_case("returned reference without actual leaf",
                lambda: registrations(stores["A"], manifests["A"], responses["A"], missing))
    return refused

def inspect(capture_raw, readback_raw, source_root):
    need((len(readback_raw), digest(readback_raw)) == READBACK, "original readback bytes changed")
    original = parse(readback_raw)
    need(original["passed"] is True and original["native_products_executed"] == 0, "original readback status")
    need(original["original_owner_status"] == "QUALIFICATION_FAILED"
         and original["original_run_qualification_changed"] is False, "original failure must be retained")
    decoder, source_pins = source_decoder(source_root)
    files, capture = capture_files(capture_raw, original)
    stores, manifests, responses, roles, costs, inventories = {}, {}, {}, {}, {}, {}
    for case in ("A", "B"):
        inventories[case] = original["state_inventories"][case]["files"]
        manifest_hash = original["comparison"]["manifest_sha256"][case]
        manifest_raw = files[case]["artifacts/" + manifest_hash]
        need(digest(manifest_raw) == manifest_hash, "actual manifest content")
        manifests[case] = parse(manifest_raw)
        responses[case] = parse(files[case]["worker.stdout"])
        need(wire(manifests[case]) == manifest_raw and
             wire(responses[case]) + b"\n" == files[case]["worker.stdout"], "complete original JSON encoding")
        stores[case] = decode_store(files[case], decoder)
        roles[case], costs[case] = registrations(stores[case], manifests[case], responses[case], inventories[case])
    need(set(roles["A"]) == set(roles["B"]) and len(roles["A"]) == 28, "common role set")
    relation, reverse, relation_rows, bindings = {}, {}, [], []
    def relate(a, b, role):
        need(type(a) is type(b) is str and a != b, "expected actual generated values")
        need(a not in relation and b not in reverse, "identity relation is not bijective")
        relation[a], reverse[b] = b, a
        relation_rows.append({"role": role, "original": a, "candidate": b})
    for role in sorted(roles["A"]):
        a, b = roles["A"][role], roles["B"][role]
        need((a["table_id"], a["rowid"], a["transaction"], a["wal_offset"]) ==
             (b["table_id"], b["rowid"], b["transaction"], b["wal_offset"]), "original registration layout changed")
        av, bv = a["values"], b["values"]
        relate(av["id"], bv["id"], role + ".id")
        relate(av["uri"], bv["uri"], role + ".uri")
        need((av["kind"], av["metadata"]) == (bv["kind"], bv["metadata"]), "artifact kind or metadata changed")
        if role == "response.manifest":
            relate(av["sha256"], bv["sha256"], role + ".sha256")
            relate(av["content_key"], bv["content_key"], role + ".content_key")
        else:
            need(av["sha256"] == bv["sha256"] and av["content_key"] == bv["content_key"],
                 "actual leaf identity or content-key changed")
            need(inventories["A"]["artifacts/" + av["sha256"]]["bytes"] ==
                 inventories["B"]["artifacts/" + bv["sha256"]]["bytes"], "actual leaf length changed")
        bindings.append({"role": role, "rowid": a["rowid"], "transaction": a["transaction"],
                         "wal_offset": a["wal_offset"], "kind": av["kind"], "metadata": av["metadata"],
                         "A": {k: av[k] for k in ("id", "uri", "sha256", "content_key")},
                         "B": {k: bv[k] for k in ("id", "uri", "sha256", "content_key")},
                         "leaf_bytes": {c: inventories[c]["artifacts/" + roles[c][role]["values"]["sha256"]]["bytes"]
                                        for c in ("A", "B")}})
    need(len(relation) == len(reverse) == 58, "complete relation count")
    for row in original["comparison"]["generated_identity_relation"]:
        need(relation[row["original"]] == row["candidate"], "prior manifest/reply relation must be preserved")
    need(transform(manifests["A"], relation) == manifests["B"]
         and transform(manifests["B"], reverse) == manifests["A"], "complete manifest forward/reverse")
    need(transform(responses["A"], relation) == responses["B"]
         and transform(responses["B"], reverse) == responses["A"], "complete reply forward/reverse")
    forward = reconstruct_store(files["A"], files["B"], stores["A"], relation, costs["A"], costs["B"])
    backward = reconstruct_store(files["B"], files["A"], stores["B"], reverse, costs["B"], costs["A"])
    negatives = run_negative_controls(files, stores, manifests, responses, inventories, decoder)
    return {
        "schema": "hepta.ordinary-worker-original-store-registration-readback.v1",
        "passed": True,
        "scope": "two complete retained original ordinary Describe states; scoped read-only observer",
        "capture_job": {"host": "ai395", "job_id": "1a240382135-e37d-8908",
                        "request_digest": "b20e4d571643b26c15c28826513a817ed339b04759a4576737ef7fa7a75b1165",
                        "idempotency_key": "hia-worker-original-store-capture-20261204-b1359-v1"},
        "capture": pin(capture_raw), "original_readback": pin(readback_raw), "source_pins": source_pins,
        "original_owner_status": original["original_owner_status"],
        "original_run_qualification_changed": False,
        "original_state_files": {c: len(inventories[c]) for c in ("A", "B")},
        "original_state_bytes": {c: sum(p["bytes"] for p in inventories[c].values()) for c in ("A", "B")},
        "complete_original_state_physical_unchanged": capture["complete_original_state_physical_unchanged"],
        "store": {c: {"wal": pin(files[c]["store/wal.data"]), "record_count": len(stores[c]["records"]),
                      "transaction_count": len(stores[c]["commits"]), "anchors": stores[c]["anchors"],
                      "artifact_registrations": 28, "profile_registrations": 8, "cost_registrations": 1}
                  for c in ("A", "B")},
        "bindings": bindings, "generated_identity_relation": relation_rows,
        "complete_original_store_forward_reconstruction": forward,
        "complete_original_store_inverse_reconstruction": backward,
        "complete_manifest_and_reply_forward_inverse": True, "discarded_fields": [],
        "observed_describe_cost_rows": costs,
        "cost_scope": "retained inner Describe cost rows; both actual measurements preserved, not total Worker cost",
        "actual_worker_elapsed_ns": original["actual_worker_elapsed_ns"],
        "negative_controls": negatives,
        "native_images_executed_by_reader": 0,
        "original_business_requests_replayed_by_reader": 0,
        "whole_candidate_cold_qualified": False,
        "whole_installation_qualified": False,
        "actual_rust_mcp_qualified": False,
        "cold_recovery_qualified_by_this_observer": False,
    }

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--capture", type=Path, required=True)
    parser.add_argument("--original-readback", type=Path, required=True)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    inputs = [args.capture, args.original_readback,
              *(args.source_root / name for name in SOURCE_PINS)]
    before = {str(path): path.read_bytes() for path in inputs}
    result = inspect(before[str(args.capture)], before[str(args.original_readback)], args.source_root)
    need(all(path.read_bytes() == before[str(path)] for path in inputs), "local complete readback inputs changed")
    with args.output.open("xb") as output:
        output.write(json.dumps(result, sort_keys=True, ensure_ascii=False, indent=2).encode() + b"\n")
    print(json.dumps({"passed": result["passed"], "report": pin(args.output.read_bytes()),
                      "negative_controls": len(result["negative_controls"]),
                      "registrations_per_case": 28, "anchors_per_case": 38,
                      "original_owner_status": result["original_owner_status"],
                      "original_run_qualification_changed": False}, sort_keys=True))

if __name__ == "__main__":
    main()

