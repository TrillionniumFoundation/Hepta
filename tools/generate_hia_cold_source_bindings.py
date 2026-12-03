"""Bind the original sixty-phase plans to an explicitly authored compiler source.

Development-only serialization. This does not execute a target, shorten a plan,
or certify cold qualification. Only ten source-data literals may differ; the
complete inverse must recover the original catalog and four original plans.
"""
from __future__ import annotations

import argparse
import ast
import copy
from hashlib import sha256
import importlib
import json
from pathlib import Path
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
COMPILER = "examples/hia_bootstrap/selfhost.hepta"
CATALOG = "docs/HIA_COLD_PLAN_CATALOG.json"
METADATA = "docs/HIA_NATIVE_SELFHOST_METADATA.json"
AUTHORITY = "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"
RECIPE = "examples/hia_bootstrap/cold_bundle_recipe.hiadat"
PLAN_DIR = "examples/hia_bootstrap/cold_plans"
PROFILE_KEY = "native_cold_compiler_source_bindings"
PROFILE_SCHEMA = "hepta.hia.cold-compiler-source-bindings.v1"
ORIGINAL_CATALOG_SHA256 = "abf532203c96ad87dcd8ec417dea85fd15147c4785c520bbf7317c0068e73a13"
ORIGINAL_AUTHORITY_SHA256 = "06a75099cc1e4da9394696304474b41220c7943987e894bd682b78caabc32228"
ORIGINAL_RECIPE_SHA256 = "3ba3cf9771d59eb0df6d17bb899572b9ecf4dfbde9431be09a8284b7cc86e421"
ORIGINAL_COMPILER_SHA256 = "4280fe2c1b14ee1345e92dd55927b5f4dc2cca35f34da02cca85832151a61359"
ORIGINAL_SOURCE_BYTES = 474960
ORIGINAL_NAME_TABLE_SHA256 = "b07d7043862c8bbfeef3727046aa90ed736768d0439c952aa95cf2e26f421aef"
ORIGINAL_NAMES = ["compile","parse_function","parse_params","parse_block","args","edge","instruction","operation","define","variable","read_type","check_graph","tail_self_call","wrapper","function_start","frame","copy_argument","load_var","store_var","normalize","mem","relocation","fix_all","emit8","emit4","emit","write4","expect","adjacent","separated","next_token","decimal","is_word","keyword","match","fail","put","get","state_put32","state_get32","elf_begin","elf_finish","align8","elf_section","account_nodes","emit_bytes","checked_integer","select_scalar","bulk_range_guard","bulk_buffer","operation_dispatch","loan_live","loan_access","loan_ancestor","loan_operation","loan_produce","loan_borrow","loan_finish","loan_call","loan_incoming","loan_argument","loan_transfer","owner_free","owner_produce","owner_consume","owner_call_consume","resource_type","owner_type","owned_read_outputs","owned_define_outputs","owned_branch","owned_patch","owned_immediate","owned_import","owned_allocate_libc","owned_drop_libc","owned_move_buffer","owned_instruction","owned_elf_relocations","owned_elf_finish","chain_drop_call","chain_drop_helper","chain_store_transfer","chain_instruction","chain_bytes_push","chain_bytes_pop","chain_bytes_drop","chain_bytes_head","chain_bytes_is_empty","cast_integer","parse_effects","require_effects","instruction_effects","read_result_types","return_results","call_results","integer_type","signed_type","scalar_type","integer_width","scalar_literal","signed_integer","explicit_trap","read_return_loans","returned_loan","returned_consume","call_loan","cli_begin","cli_to","cli_finish","guard_failure","identifier","same_identifier","lookup_identifier","read_function_name","reserved_function","read_value_name","instruction_ahead","read_block_name","discover_blocks","read_exports","validate_exports","export_wrapper","exports_finish","export_loader_hook","word_memory","result_offset"]
SPECS = {
    "reference-names": {
        "original_sha256": "0d9a2dce8365a026cec0c6c492174d95882e70b87995e292619915e6b138cf13",
        "description_sha256": "e295b58c77bf353cdbfdd0f3df54ad206477e8dd238f82f706ddd03050c1cf62",
        "mutation": [
            0
        ],
        "alpha": [
            8161,
            8194
        ]
    },
    "base": {
        "original_sha256": "c4bf8874508ff2e8a6d9da90275912c133693102f6c2fbda7cf7adf76ef9645c",
        "description_sha256": "54204897984d45b7c07a961e39d68c8bdf8e22960b1dc9c6630e5ac4cdc580b1",
        "mutation": [
            147
        ],
        "alpha": []
    },
    "modified-names": {
        "original_sha256": "07ab4e94a555973137aa672c6e7b6b401fa4b735b95ba0a1c7b7db2c981cecb8",
        "description_sha256": "8e01513cd2b6458e86099b5a11b76df751de6e75aa5bf70bd1f3bbd402745e20",
        "mutation": [],
        "alpha": [
            19040
        ]
    },
    "original-names": {
        "original_sha256": "d7e56b71e3407265ba3ea05becec65bd4941d465ae551bd6dd6b0969df25b42c",
        "description_sha256": "4d655e79ce1107f338427f22ffadfb6bb7b2fec456f33e6393406127ae5f9433",
        "mutation": [],
        "alpha": [
            19040
        ]
    }
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def object_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON field: " + key)
        result[key] = value
    return result


def decode_json(raw):
    return json.loads(raw, object_pairs_hook=object_pairs)


def json_bytes(value, *, compact=False, sorted_keys=False):
    if compact:
        return (json.dumps(value, separators=(",", ":"), sort_keys=sorted_keys) + "\n").encode()
    return (json.dumps(value, indent=2, sort_keys=sorted_keys) + "\n").encode()


def read_regular(root, name):
    path = root / name
    require(path.is_file() and not path.is_symlink()
            and path.resolve(strict=True).is_relative_to(root),
            "source input must be a regular in-root file: " + name)
    return path.read_bytes()


def name_table(names):
    require(type(names) is list and 1 <= len(names) <= 128,
            "complete function-name count outside original 1..128 domain")
    require(len(set(names)) == len(names), "duplicate function name")
    for name in names:
        require(type(name) is str and re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]{0,127}", name),
                "function name outside original ASCII identifier domain")
    return b"".join(struct.pack("<Q", len(name)) + name.encode("ascii") for name in names)


def current_identity(root):
    """Use the actual authoring definitions and the actual canonical assembly.

    The name table is not a claim that a host author proved compiler semantics.
    The unchanged native plans still independently admit both assemblies,
    alpha-rename them, and rebuild and compare both compiler generations.
    """
    from tools import generate_hia_selfhost as author
    require(Path(author.__file__).resolve().parent.parent == root,
            "compiler author imported from a different source root")
    author_raw = read_regular(root, "tools/generate_hia_selfhost.py")
    program = author.source_program().encode("ascii")
    definitions = ast.parse(program).body
    require(all(isinstance(node, ast.FunctionDef) for node in definitions),
            "name-table authoring source has a non-function top-level node")
    names = [node.name for node in definitions]
    symbols = ["f" + str(i) for i in range(len(names))]
    require(author.function_names() == dict(zip(names, symbols, strict=True)),
            "actual function_names() differs from source definition order")
    raw = read_regular(root, COMPILER)
    actual_symbols = re.findall(rb"^fn ([A-Za-z_][A-Za-z_0-9]*)\(", raw, re.M)
    require(actual_symbols == [s.encode("ascii") for s in symbols],
            "actual assembly function inventory/order differs from author")
    table = name_table(names)
    # These are the actual local source fragments imported by the author.
    # The rendered source_program pin also binds their complete composed result.
    modules = {"tools.generate_hia_selfhost"}
    pending = list(modules)
    while pending:
        module_name = pending.pop()
        module = importlib.import_module(module_name)
        path = Path(module.__file__).resolve()
        require(path.is_relative_to(root) and path.suffix == ".py",
                "name-table fragment imported from outside this source")
        text = read_regular(root, path.relative_to(root).as_posix()).decode()
        for node in ast.parse(text).body:
            if (isinstance(node, ast.ImportFrom) and node.level == 0
                    and node.module and node.module.startswith("tools.hia_selfhost_")
                    and node.module not in modules):
                modules.add(node.module)
                pending.append(node.module)
    inputs = {}
    for module_name in sorted(modules):
        path = Path(importlib.import_module(module_name).__file__).resolve()
        relative = path.relative_to(root).as_posix()
        inputs[relative] = pin(read_regular(root, relative))
    producer = "tools/generate_hia_cold_source_bindings.py"
    return {
        "compiler_source": {"path": COMPILER, **pin(raw)},
        "function_names": names,
        "canonical_function_symbols": symbols,
        "function_name_table": pin(table),
        "name_table_origin": {
            "module": "tools.generate_hia_selfhost",
            "function": "function_names",
            "order": "actual source_program() function definitions",
            "composed_authoring_source": pin(program),
            "author_inputs": inputs,
            "assembly_order_checked": True,
        },
        "binding_author": {"path": producer, **pin(read_regular(root, producer))},
    }


def decode_plan(raw):
    require(32 <= len(raw) <= 64 << 20 and raw[:8] == b"HIAQPL01",
            "qualification plan magic or original extent")
    count, zero1, zero2 = struct.unpack_from("<3Q", raw, 8)
    require(1 <= count <= 65536 and zero1 == zero2 == 0,
            "qualification plan header outside original domain")
    at = 32
    nodes = []
    for ordinal in range(count):
        require(len(raw) - at >= 32, "truncated qualification node")
        op, identifier, argc, size = struct.unpack_from("<4Q", raw, at)
        at += 32
        require(1 <= op <= 17 and identifier <= 4096 and argc <= 128
                and size <= 1 << 20 and argc * 8 + size <= len(raw) - at,
                "qualification node outside original domain")
        args = struct.unpack_from("<" + "Q" * argc, raw, at)
        at += argc * 8
        data = raw[at:at + size]
        at += size
        nodes.append((op, identifier, args, data))
    require(at == len(raw), "qualification plan trailing bytes")
    return nodes


def encode_plan(nodes):
    raw = b"HIAQPL01" + struct.pack("<3Q", len(nodes), 0, 0)
    return raw + b"".join(
        struct.pack("<4Q", op, identifier, len(args), len(data))
        + struct.pack("<" + "Q" * len(args), *args) + data
        for op, identifier, args, data in nodes)


def replacements(phase, identity):
    spec = SPECS[phase]
    old_table = name_table(ORIGINAL_NAMES)
    require(sha256(old_table).hexdigest() == ORIGINAL_NAME_TABLE_SHA256,
            "frozen original name table changed")
    table = name_table(identity["function_names"])
    old_mutation = b"HIAQMU01" + struct.pack("<2Q", 3, ORIGINAL_SOURCE_BYTES) + b"f13"
    mutation = b"HIAQMU01" + struct.pack("<2Q", 3, identity["compiler_source"]["bytes"]) + b"f13"
    result = {}
    for ordinal in spec["mutation"]:
        result[ordinal] = ("compiler_source_length", old_mutation, mutation)
    for ordinal in spec["alpha"]:
        result[ordinal] = (
            "complete_function_count",
            b"HIAQAL01" + struct.pack("<Q", len(ORIGINAL_NAMES)),
            b"HIAQAL01" + struct.pack("<Q", len(identity["function_names"])))
        result[ordinal + 3] = ("complete_function_names", old_table, table)
    return result


def rebind_plan(phase, raw, identity):
    """Admit an exact original, or an exactly bound current plan; no hybrids."""
    nodes = decode_plan(raw)
    spec = SPECS[phase]
    is_original = sha256(raw).hexdigest() == spec["original_sha256"]
    changed = replacements(phase, identity)
    inverse = list(nodes)
    current = list(nodes)
    records = []
    for ordinal, (kind, old, new) in changed.items():
        require(ordinal < len(nodes), "source binding ordinal absent")
        op, identifier, args, data = nodes[ordinal]
        require(op == 2 and args == (), "source binding is not an original literal")
        require(data == (old if is_original else new),
                "source binding payload mismatch: " + phase + ":" + str(ordinal))
        inverse[ordinal] = (op, identifier, args, old)
        current[ordinal] = (op, identifier, args, new)
        records.append({"ordinal": ordinal, "kind": kind,
                        "original": pin(old), "current": pin(new)})
    # Entire original headers, ids, opcodes, dependency arguments, all other
    # data, call budgets and EOF must be recovered, not just a recipe hash.
    inverse_raw = encode_plan(inverse)
    require(sha256(inverse_raw).hexdigest() == spec["original_sha256"],
            "complete original qualification plan inverse differs: " + phase)
    for ordinal in spec["alpha"]:
        count_node, length_node, reserved, table_node, concat = nodes[ordinal:ordinal + 5]
        require(length_node[0] == 10 and len(length_node[2]) == 1
                and reserved[0] == 2 and reserved[2] == ()
                and reserved[3] == bytes(8)
                and concat[0] == 4
                and concat[2] == (
                    count_node[1], length_node[1], reserved[1], table_node[1],
                    length_node[2][0]),
                "alpha source size/table/concat topology differs")
    result = encode_plan(current)
    if not is_original:
        require(result == raw, "current plan has a non-canonical wire representation")
    return result, {
        "id": phase, "node_count": len(nodes),
        "original_plan_sha256": spec["original_sha256"],
        "current_plan": pin(result),
        "inverse_complete_bytes_verified": True,
        "literal_bindings": records,
    }


def rebind_description(phase, raw, original_plan, current_plan):
    rows = decode_json(raw)
    before = decode_plan(original_plan)
    after = decode_plan(current_plan)
    require(type(rows) is list and len(rows) == len(before),
            "complete plan description node inventory differs")
    require(json_bytes(rows, compact=True) == raw,
            "plan description serialization changed")
    for row, node in zip(rows, before, strict=True):
        op, identifier, args, data = node
        require(set(row) == {"operation", "id", "args", "payload_bytes", "label"}
                and row["operation"] == op and row["id"] == identifier
                and row["args"] == list(args) and row["payload_bytes"] == len(data)
                and type(row["label"]) is str,
                "plan description does not match actual complete plan")
    inverse = copy.deepcopy(rows)
    updated = copy.deepcopy(rows)
    for ordinal, (_, old, _) in replacements(phase, {
            "function_names": ORIGINAL_NAMES,
            "compiler_source": {"bytes": ORIGINAL_SOURCE_BYTES}}).items():
        inverse[ordinal]["payload_bytes"] = len(old)
        updated[ordinal]["payload_bytes"] = len(after[ordinal][3])
    require(sha256(json_bytes(inverse, compact=True)).hexdigest()
            == SPECS[phase]["description_sha256"],
            "complete original plan description inverse differs")
    return json_bytes(updated, compact=True)


def validate_profile(actual, expected):
    require(actual == expected,
            "compiler source binding profile differs from actual source, names or plans")


def prepare(root=ROOT, *, check=False):
    root = Path(root).resolve(strict=True)
    authority_raw = read_regular(root, AUTHORITY)
    authority = decode_json(authority_raw)
    require(sha256(authority_raw).hexdigest() == ORIGINAL_AUTHORITY_SHA256
            and len(authority["paths"]) == 1882,
            "original native source authority changed")
    recipe = read_regular(root, RECIPE)
    require(sha256(recipe).hexdigest() == ORIGINAL_RECIPE_SHA256,
            "original qualification recipe changed")
    from tools.generate_hia_cold_toolchain_build import original_qualification_recipe
    original_qualification_recipe(recipe)  # existing 53/60/907 full inverse gate
    identity = current_identity(root)
    catalog_raw = read_regular(root, CATALOG)
    catalog = decode_json(catalog_raw)
    require(type(catalog) is list and len(catalog) == 60
            and sum(row["node_count"] for row in catalog) == 479882,
            "complete original sixty-phase/node inventory differs")
    inverse_catalog = copy.deepcopy(catalog)
    for row in inverse_catalog:
        if row["id"] in SPECS:
            row["plan_sha256"] = SPECS[row["id"]]["original_sha256"]
    require(sha256(json_bytes(inverse_catalog)).hexdigest() == ORIGINAL_CATALOG_SHA256,
            "complete original catalog inverse differs")
    metadata_raw = read_regular(root, METADATA)
    metadata = decode_json(metadata_raw)
    require(metadata["native_cold_qualification"]["phase_plan_catalog"] == catalog,
            "metadata/catalog input mismatch")
    outputs = {}
    new_catalog = copy.deepcopy(catalog)
    plan_records = []
    for old_row, new_row in zip(catalog, new_catalog, strict=True):
        phase = old_row["id"]
        path = PLAN_DIR + "/" + phase + ".hiacases"
        raw = read_regular(root, path)
        require(sha256(raw).hexdigest() == old_row["plan_sha256"],
                "catalog differs from actual plan: " + phase)
        if phase in SPECS:
            changed, record = rebind_plan(phase, raw, identity)
            require(record["node_count"] == old_row["node_count"],
                    "changed plan node count")
            new_row["plan_sha256"] = sha256(changed).hexdigest()
            outputs[path] = changed
            description = PLAN_DIR + "/" + phase + ".json"
            outputs[description] = rebind_description(
                phase, read_regular(root, description), raw, changed)
            plan_records.append(record)
        else:
            nodes = decode_plan(raw)
            require(len(nodes) == old_row["node_count"], "unchanged plan node count")
    require(len(plan_records) == 4
            and sum(len(p["literal_bindings"]) for p in plan_records) == 10,
            "source binding change inventory differs")
    expected_profile = {
        "schema": PROFILE_SCHEMA,
        **identity,
        "original_inputs": {
            "compiler_source": {
                "commit": "c981ee2e9a51406803735c230177321c5cdf59b4",
                "path": COMPILER, "bytes": ORIGINAL_SOURCE_BYTES,
                "sha256": ORIGINAL_COMPILER_SHA256},
            "name_table": {"count": len(ORIGINAL_NAMES), **pin(name_table(ORIGINAL_NAMES))},
            "plan_catalog_sha256": ORIGINAL_CATALOG_SHA256,
            "qualification_recipe_sha256": ORIGINAL_RECIPE_SHA256,
            "native_source_authority_sha256": ORIGINAL_AUTHORITY_SHA256,
        },
        "plans": plan_records,
        "preserved": {
            "phase_count": 60, "node_count": 479882,
            "native_source_count": 1882,
            "operations_handles_dependencies_budgets": "complete original plan inverse",
            "unaffected_plans_byte_identical": 56,
            "qualification_recipe_byte_identical": True,
            "qualification_wall_limit_seconds": 180,
            "cleanup_wall_limit_seconds": 3,
        },
        "development_authoring_only": True,
        "whole_cold_qualified": False,
        "all_input_correctness_proved": False,
    }
    if check or PROFILE_KEY in metadata:
        validate_profile(metadata.get(PROFILE_KEY), expected_profile)
    metadata[PROFILE_KEY] = expected_profile
    metadata["native_cold_qualification"]["phase_plan_catalog"] = new_catalog
    outputs[CATALOG] = json_bytes(new_catalog)
    outputs[METADATA] = json_bytes(metadata, sorted_keys=True)
    # Reopen the input that supplies the length and source identity.
    require(pin(read_regular(root, COMPILER)) == {
        key: identity["compiler_source"][key] for key in ("bytes", "sha256")},
        "compiler source changed during binding serialization")
    changes = [name for name, raw in outputs.items() if read_regular(root, name) != raw]
    if check:
        require(not changes, "stale compiler source bindings: " + ", ".join(changes))
    return outputs, expected_profile, changes


def validate(root=ROOT):
    _, profile, _ = prepare(root, check=True)
    return profile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    outputs, profile, changes = prepare(check=args.check)
    if args.write:
        for name in changes:
            (ROOT / name).write_bytes(outputs[name])
        validate()
    print(json.dumps({
        "schema": PROFILE_SCHEMA, "passed": True, "check": args.check,
        "changed_files": changes, "native_calls": 0,
        "phase_count": 60, "node_count": 479882, "native_source_count": 1882,
        "plans": profile["plans"], "compiler_source": profile["compiler_source"],
        "function_count": len(profile["function_names"]),
        "whole_cold_qualified": False}, sort_keys=True))


if __name__ == "__main__":
    main()
