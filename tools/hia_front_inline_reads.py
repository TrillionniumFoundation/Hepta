"""Separate frontend profile that inlines authenticated fixed-eight-byte reads.

The complete original frontend sources and helper bodies remain unchanged.
Each selected helper already takes a checked word-load fast path on every
returning input. On every other input its read-only byte fallback traps before
eight reads complete: a wrapping index cannot reach zero without first reading
the out-of-range index UINT64_MAX. No stores, variable-width reads, arithmetic
shifts, admission limits, or diagnostic branches are changed.

Inlining preserves argument evaluation order and the checked load itself. The
inverse verifies every new operation and restores the entire parent program,
including retained helper functions and all unrelated metadata.
"""
from __future__ import annotations

import copy
from hashlib import sha256
import json
from pathlib import Path

from hepta.hia_agent_assembly import assemble_program, render_assembly
from tools.generate_hia_seed_front_bulk import fingerprint, getter_fast

ROOT = Path(__file__).resolve().parents[1]
AUTHOR_PINS = {
    "tools/generate_hia_seed_front_bulk.py": "3b1508a996d5ba81e8f25ae0639d8743dfa2c206a8419ff96cd7e0e01e56c8c0",
    "tools/hia_seed_front_hot.py": "b6061166cb8e3ee061a1b9fb86a4adf85b7af48a9e6f6a454761ba1730dfef91",
}
PARENTS = {'seed_front_bulk/core_cli/assembly_syntax_diagnostics': {'bytes': 195928,
                                                          'sha256': '36b285949cac641241bc53896cadb8c98a01a796a3c0e2e95525536af7fa455a',
                                                          'functions': 57,
                                                          'targets': {'f25': 'mutbuf'},
                                                          'calls': 136},
 'seed_front_bulk/core_admission': {'bytes': 464026,
                                    'sha256': '68ea794f201e19ca118536085fe4261323fce1fd79783bd3a71a4eed39b1018c',
                                    'functions': 96,
                                    'targets': {'f40': 'mutbuf'},
                                    'calls': 169},
 'seed_front_bulk/json_canonical': {'bytes': 113768,
                                    'sha256': '531e090f776f9b39a722fe64269e947672f334c0a20efeff217ae3b4fa83439d',
                                    'functions': 22,
                                    'targets': {'f20': 'mutbuf'},
                                    'calls': 62},
 'seed_front_bulk/core_cli/assembly_diagnostic_report': {'bytes': 469826,
                                                         'sha256': '8da5bc03bd12734a0f8ac7ff8f848d799671583ad5ee36e6f5853dd15edbd053',
                                                         'functions': 52,
                                                         'targets': {'f11': 'mutbuf'},
                                                         'calls': 54},
 'seed_front_bulk/core_cli/assembly_pretty': {'bytes': 31483,
                                              'sha256': '18b740c1ea8c6ffd116a910cc34cf835b952047072c3229249c8b491e668c87c',
                                              'functions': 4,
                                              'targets': {'f2': 'mutbuf'},
                                              'calls': 29},
 'core_cli/assembly_driver': {'bytes': 16408,
                              'sha256': '675de3ce41fe43831729967028dd038e9a786e40fbb29010f12930bb25336d37',
                              'functions': 8,
                              'targets': {},
                              'calls': 0},
 'seed_front_bulk/core_edit/publication_frontend': {'bytes': 396575,
                                                    'sha256': 'bac4519e226b30d4fee07cbfc41a8aa7664e08274274b34fc91d8463892bfd22',
                                                    'functions': 77,
                                                    'targets': {'f69': 'mutbuf', 'f73': 'readbuf'},
                                                    'calls': 110},
 'seed_front_bulk/core_edit/publication_import': {'bytes': 284529,
                                                  'sha256': '0db797f4762aaebce6bac0f47b1d36e0a4584f2b5a7959a0026ad101da7d7e05',
                                                  'functions': 70,
                                                  'targets': {'f2': 'readbuf', 'f28': 'mutbuf'},
                                                  'calls': 104},
 'core_edit/publication_policy': {'bytes': 90735,
                                  'sha256': 'bbe10409699e464d715a34fa72dacbfdad17a197ce252aa1c700ae5818a6e97a',
                                  'functions': 25,
                                  'targets': {},
                                  'calls': 0},
 'seed_front_bulk/evaluate_reference_wire': {'bytes': 339632,
                                             'sha256': '65fb1fb024c670a3c9ace9d00bc384f0fa9427f71c61851fd1a28a93405cd8d8',
                                             'functions': 82,
                                             'targets': {'f78': 'mutbuf'},
                                             'calls': 212}}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def selected_role(role):
    require(role in PARENTS, "unknown frontend parent")
    if not PARENTS[role]["calls"]:
        return role
    require(role.startswith("seed_front_bulk/"), "selected parent namespace differs")
    return "seed_front_inline_reads/" + role.removeprefix("seed_front_bulk/")


def helper_shapes():
    return {fingerprint(getter_fast(kind)): kind for kind in ("readbuf", "mutbuf")}


def helper_inventory(parent):
    shapes = helper_shapes()
    return {fn["name"]: shapes[fingerprint(fn)] for fn in parent["functions"]
            if fingerprint(fn) in shapes}


def inline_calls(parent):
    """Rewrite only calls to complete canonical authenticated pure getters."""
    targets = helper_inventory(parent)
    current = copy.deepcopy(parent)
    edits = []
    for fi, fn in enumerate(current["functions"]):
        used = set()

        def visit(value):
            if isinstance(value, str):
                used.add(value)
            elif isinstance(value, list):
                for child in value:
                    visit(child)
            elif isinstance(value, dict):
                for child in value.values():
                    visit(child)

        visit(fn)
        for bi, block in enumerate(fn["blocks"]):
            rewritten = []
            for oi, op in enumerate(block["ops"]):
                if op["op"] != "call" or op["attrs"].get("function") not in targets:
                    rewritten.append(op)
                    continue
                require(set(op) == {"op", "args", "attrs", "out"}
                        and set(op["attrs"]) == {"function"}
                        and len(op["args"]) == 2 and len(op["out"]) == 1
                        and op["out"][0]["type"] == "u64",
                        "authenticated read call interface differs")
                offset = "frontend_inline_read_offset_" + str(len(edits))
                require(offset not in used, "inline read temporary collides")
                used.add(offset)
                replacement = [
                    {"op": "int.cast", "args": [op["args"][1]],
                     "attrs": {"mode": "wrap"}, "out": [{"name": offset, "type": "usize"}]},
                    {"op": "buffer.load.u64.le", "args": [op["args"][0], offset],
                     "attrs": {}, "out": copy.deepcopy(op["out"])},
                ]
                edits.append({"function_index": fi, "block_index": bi,
                              "original_op_index": oi, "current_op_index": len(rewritten),
                              "original": copy.deepcopy(op), "replacement": replacement})
                rewritten.extend(copy.deepcopy(replacement))
            block["ops"] = rewritten
    return current, edits


def inverse_calls(current, parent):
    expected, edits = inline_calls(parent)
    require(current == expected, "complete inline frontend differs")
    restored = copy.deepcopy(current)
    for edit in reversed(edits):
        ops = restored["functions"][edit["function_index"]]["blocks"][edit["block_index"]]["ops"]
        at = edit["current_op_index"]
        require(ops[at:at + 2] == edit["replacement"], "inline read inverse span differs")
        ops[at:at + 2] = [copy.deepcopy(edit["original"])]
    require(restored == parent, "complete frontend read inverse differs")
    return restored


def parent_document(role, *, root=ROOT):
    require(role in PARENTS, "unknown frontend parent")
    root = Path(root)
    for path, expected in AUTHOR_PINS.items():
        raw = (root / path).read_bytes()
        require(sha256(raw).hexdigest() == expected, "complete original frontend author differs")
    path = root / "examples/hia_bootstrap" / (role + ".hepta")
    require(path.is_file() and not path.is_symlink(), "frontend parent is not regular")
    raw = path.read_bytes()
    spec = PARENTS[role]
    require(pin(raw) == {key: spec[key] for key in ("bytes", "sha256")},
            "complete fixed frontend source differs")
    parent = json.loads(assemble_program(raw).canonical_bytes)
    require(len(parent["functions"]) == spec["functions"]
            and helper_inventory(parent) == spec["targets"],
            "complete frontend helper inventory differs")
    return parent


def compose(role, *, root=ROOT):
    parent = parent_document(role, root=root)
    current, edits = inline_calls(parent)
    require(len(edits) == PARENTS[role]["calls"], "fixed frontend read call count differs")
    # The module label is retained too. The independent source path and future
    # publication role distinguish this profile; they do not alter Core metadata.
    raw = render_assembly(current).encode()
    require(json.loads(assemble_program(raw).canonical_bytes) == current,
            "complete inline frontend is not canonical")
    require(inverse_calls(current, parent) == parent, "full frontend inverse differs")
    return current


def restore(current, role, *, root=ROOT):
    parent = parent_document(role, root=root)
    return inverse_calls(current, parent)


def rendered(role, *, root=ROOT):
    if not PARENTS[role]["calls"]:
        parent_document(role, root=root)
        return (Path(root) / "examples/hia_bootstrap" / (role + ".hepta")).read_bytes()
    return render_assembly(compose(role, root=root)).encode()
