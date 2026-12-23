"""Derive a separate v8/v9 workspace without changing complete target bodies.

Only the explicit schema admission and the independent module imports differ
from the existing bool pipeline. Every original capacity, whole-Core check,
native graph/packet/product comparison and physical custody check is retained.
"""
from __future__ import annotations
import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
BASE = "experiments/hia_compiler_owners_modular/"
BASELINES = {
    "bool_workspace_protocol.py": "0844c43759a08b00fc44879f205e1d12fafbb22f0b007adb99c5e84c1fafa430",
    "bool_pipeline.py": "8072a48a3ebeb5827991a5b77c5fc05857b8a7972ba12ecfbacd98d72ce14e1f",
    "bool_consumer_partition.py": "7a6f65fbd1ca3057aff8f110c01fc074c05ca7a29ea1619c83516447f6a0cb4c",
    "bool_products.py": "0052425a4e0ce018664f396af90317f88711f64ed65c3adcc397d7929ec8161c",
    "run_consumer.py": "1618c33e8b2639b6492d50f9cec2dfca6d043ac81c4d11eda30e2907babbce02",
}
HEADER = "# Derived by generate_word64_workspace.py; complete original checks retained.\n"
PACKAGE_PROTOCOL_PATH = 'hepta/hia_word64_workspace_protocol.py'
PROTOCOL_FACADE = '''"""Legacy experiment path for the package-owned word64 protocol.

All original names refer to the same package objects. This module selects no
native owner and grants no installed or MCP admission. Function and class
__module__ names the package; this adapter keeps the experiment __file__.
"""
from __future__ import annotations

from hepta.hia_word64_workspace_protocol import (
    deepcopy, dataclass, sha256, json,
    re, struct, encode_workspace, RESULT,
    NONE, verify_program, PROFILE, INPUT_SCHEMA,
    CORE_SCHEMAS, MAX_WORKSPACE_BYTES, MAX_MODULES, MAX_FUNCTION_RECORDS,
    MAX_IMPORTS, MAX_EXPORTS, MAX_BLOCKS, MAX_OPERATIONS,
    MAX_FUNCTION_BLOCKS, MAX_PARAMETERS, MAX_FUNCTION_SSA, TYPES,
    EFFECTS, IDENT, PUBLIC_IDENT, WorkspaceRejected,
    require, wire, digest, name,
    parameters, function_budget, WorkspaceCapture, ModuleInput,
    WorkspacePlan, capture_workspace, bind_graph_result,
)
'''


def exact(source, before, after):
    if source.count(before) != 1:
        raise ValueError("explicit word64 adapter anchor changed: " + before[:100])
    return source.replace(before, after, 1)


def baseline(name):
    raw = (ROOT / BASE / name).read_bytes()
    if sha256(raw).hexdigest() != BASELINES[name]:
        raise ValueError("original complete bool workspace source changed: " + name)
    return raw.decode()


def package_protocol_source():
    protocol = baseline("bool_workspace_protocol.py")
    protocol = exact(protocol, 'PROFILE = "hia.explicit-recursive-bool-workspace.v1-linux-x86_64-development"',
        'PROFILE = "hia.explicit-recursive-bool-word64-workspace.v1-linux-x86_64-development"')
    protocol = exact(protocol, 'CORE_SCHEMA = "hepta.hia.program.v8"',
        'CORE_SCHEMAS = frozenset({"hepta.hia.program.v8", "hepta.hia.program.v9"})')
    protocol = exact(protocol,
        'require(core["schema"] == CORE_SCHEMA and type(core["schema"]) is str, "explicit primitive Core v8 required")',
        'require(type(core["schema"]) is str and core["schema"] in CORE_SCHEMAS\n'
        '                and core["schema"] == modules[0]["core"]["schema"],\n'
        '                "one explicit primitive Core v8 or v9 schema required")')
    protocol = exact(protocol, 'verify_program({"schema": CORE_SCHEMA, "module": "module_workspace_v5",',
        'verify_program({"schema": doc["modules"][0]["core"]["schema"], "module": "module_workspace_v5",')
    protocol = exact(protocol, '"hepta.audit.explicit-recursive-bool-workspace-binding.v1"',
        '"hepta.audit.explicit-recursive-bool-word64-workspace-binding.v1"')
    return (HEADER + protocol).encode()


def documents():
    protocol = package_protocol_source()
    pipeline = exact(baseline("bool_pipeline.py"), "from .bool_workspace_protocol import ",
                     "from .word64_workspace_protocol import ")
    partition = exact(baseline("bool_consumer_partition.py"),
        "from experiments.hia_compiler_owners_modular.bool_workspace_protocol import capture_workspace, wire",
        "from .word64_workspace_protocol import capture_workspace, wire")
    partition = exact(partition,
        'require(document["schema"] == "hepta.hia.program.v8", "complete Core v8 required")',
        'require(document["schema"] in {"hepta.hia.program.v8", "hepta.hia.program.v9"},\n'
        '            "complete Core v8 or v9 required")')
    products = exact(baseline("bool_products.py"),
        "from experiments.hia_compiler_owners_modular.bool_workspace_protocol import (",
        "from .word64_workspace_protocol import (")
    products = exact(products,
        "from experiments.hia_compiler_owners_modular.bool_pipeline import expected_packet",
        "from .word64_pipeline import expected_packet")
    consumer = baseline("run_consumer.py")
    node = next(node for node in ast.parse(consumer).body
                if isinstance(node, ast.FunctionDef) and node.name == "bind_partition")
    binding = ast.get_source_segment(consumer, node) + "\n"
    binding = exact(binding,
        "from experiments.hia_compiler_modules_v5_workspace.workspace_protocol import wire",
        "from .word64_workspace_protocol import wire")
    binding = exact(binding, 'require(module["core"]["schema"] == "hepta.hia.program.v8"',
        'require(module["core"]["schema"] in {"hepta.hia.program.v8", "hepta.hia.program.v9"}\n'
        '                and module["core"]["schema"] == workspace["modules"][0]["core"]["schema"]')
    binding = '"""Complete immutable source partition binding for the word64 profile."""\nimport json\n\n' + binding
    binding += '''\n\ndef partition(raw, namespace, parts):
    from hepta.hia_agent_assembly import assemble_program
    from .word64_consumer_partition import partition_document
    from .word64_workspace_protocol import wire
    core = assemble_program(raw).as_dict()
    workspace, facts = partition_document(core, namespace=namespace, parts=parts)
    return wire(workspace), wire(facts)
'''
    result = {"word64_workspace_protocol.py": HEADER + PROTOCOL_FACADE,
        "word64_pipeline.py": HEADER + pipeline, "word64_consumer_partition.py": HEADER + partition,
        "word64_products.py": HEADER + products, "word64_partition_binding.py": HEADER + binding}
    for name, source in result.items():
        ast.parse(source, filename=name)
    report = {"schema": "hepta.audit.explicit-word64-workspace-source.v1",
        "original_sources_sha256": {BASE + name: value for name, value in BASELINES.items()},
        "derived_sources": {name: {"bytes": len(source.encode()), "sha256": sha256(source.encode()).hexdigest()}
                            for name, source in result.items()},
        "package_protocol": {"path": PACKAGE_PROTOCOL_PATH, "bytes": len(protocol),
                             "sha256": sha256(protocol).hexdigest()},
        "accepted_uniform_Core_schemas": ["hepta.hia.program.v8", "hepta.hia.program.v9"],
        "schema_promotions": False, "function_CFG_operation_changes": False,
        "whole_Core_admission_retained": True, "native_graph_binding_changed": False,
        "native_packet_and_product_byte_binding_changed": False, "physical_custody_checks_changed": False,
        "original_capacities_and_owner_budgets_changed": False, "default_profile_changed": False,
        "native_calls": 0}
    result["word64_workspace_sources.json"] = json.dumps(report, sort_keys=True, indent=2) + "\n"
    return {name: value.encode() for name, value in result.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    values = documents()
    package_raw = package_protocol_source()
    outputs = [(ROOT / PACKAGE_PROTOCOL_PATH, package_raw)]
    outputs.extend((HERE / name, raw) for name, raw in values.items())
    for path, raw in outputs:
        if args.check:
            if path.read_bytes() != raw:
                raise ValueError("derived word64 source differs: " + str(path.relative_to(ROOT)))
        else:
            path.write_bytes(raw)
    print(json.dumps({"status": "WORD64_WORKSPACE_SOURCE_CHECKED" if args.check else "WORD64_WORKSPACE_SOURCE_GENERATED",
                     "files": {**{name: sha256(raw).hexdigest() for name, raw in values.items()},
                               PACKAGE_PROTOCOL_PATH: sha256(package_raw).hexdigest()}}, sort_keys=True))


if __name__ == "__main__":
    main()
