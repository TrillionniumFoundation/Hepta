"""Derive an explicit bool workspace observer without changing the original V5 path.

Generated files preserve the existing whole-Core, native graph, exact packet,
product, slot and physical custody checks. Only the separate protocol's internal
scalar return set admits bool. Native owner qualification remains independent.
"""
from __future__ import annotations
import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
BASELINES = {
    "experiments/hia_compiler_modules_v5_workspace/workspace_protocol.py": "2758c8f1089590ea1bd34b3f325642720a7ed31e089d5be6fc75a6869cfb44e5",
    "experiments/hia_compiler_modules_v5_workspace/pipeline.py": "31cef7c93be976221b1cb0f0c95a4a64ef002eaafd8efbffd2d8b05f194b8ff6",
    "experiments/hia_compiler_owners_modular/consumer_partition.py": "af2d5ec005d42706f106317eef394ac18e07b228c1e06a8e94aed5df185de3e0",
    "experiments/hia_compiler_modules_v5_workspace/compile_workspace.py": "fe49c706c58edb35cb7f0aa0b3c290f7f76daf829a80a897513489e32bb39232"
}
HEADER = "# Derived by generate_bool_workspace.py; original V5 source remains unchanged.\n"


def exact(source, before, after):
    if source.count(before) != 1:
        raise ValueError("explicit bool observer anchor changed: " + before[:100])
    return source.replace(before, after, 1)


def baseline(relative):
    raw = (ROOT / relative).read_bytes()
    if sha256(raw).hexdigest() != BASELINES[relative]:
        raise ValueError("original workspace observer baseline changed: " + relative)
    return raw.decode()


def documents():
    protocol = baseline("experiments/hia_compiler_modules_v5_workspace/workspace_protocol.py")
    protocol = exact(protocol, 'PROFILE = "hia.explicit-resource-workspace.v5-linux-x86_64-development"',
        'PROFILE = "hia.explicit-recursive-bool-workspace.v1-linux-x86_64-development"')
    protocol = exact(protocol, 'function["returns"][0] in {"u64", "u32"}',
        'function["returns"][0] in {"u64", "u32", "bool"}')
    protocol = exact(protocol, '"v5 requires one u64 or u32 result"',
        '"explicit bool profile requires one u64, u32 or bool result"')
    protocol = exact(protocol, '"hepta.audit.explicit-v5-workspace-binding.v1"',
        '"hepta.audit.explicit-recursive-bool-workspace-binding.v1"')
    pipeline = baseline("experiments/hia_compiler_modules_v5_workspace/pipeline.py")
    pipeline = exact(pipeline, "from .workspace_protocol import ", "from .bool_workspace_protocol import ")
    pipeline = exact(pipeline, "from .owned_native import OwnedFlatCompiler",
        "from experiments.hia_compiler_modules_v5_workspace.owned_native import OwnedFlatCompiler")
    partition = baseline("experiments/hia_compiler_owners_modular/consumer_partition.py")
    partition = exact(partition,
        "from experiments.hia_compiler_modules_v5_workspace.workspace_protocol import capture_workspace, wire",
        "from experiments.hia_compiler_owners_modular.bool_workspace_protocol import capture_workspace, wire")
    observer = baseline("experiments/hia_compiler_modules_v5_workspace/compile_workspace.py")
    node = next(node for node in ast.parse(observer).body
                if isinstance(node, ast.FunctionDef) and node.name == "reconcile_compiled_result")
    product = ast.get_source_segment(observer, node) + "\n"
    product = exact(product, "from experiments.hia_compiler_modules_v5_workspace.workspace_protocol import (",
        "from experiments.hia_compiler_owners_modular.bool_workspace_protocol import (")
    product = exact(product, "from experiments.hia_compiler_modules_v5_workspace.pipeline import expected_packet",
        "from experiments.hia_compiler_owners_modular.bool_pipeline import expected_packet")
    product = ('"""Exact native product reconciliation for the explicit bool protocol."""\n'
        "import json\nimport struct\n"
        "from experiments.hia_compiler_modules_v5_workspace.compile_workspace import require, digest, canonical\n\n"
        + product)
    result = {"bool_workspace_protocol.py": HEADER + protocol, "bool_pipeline.py": HEADER + pipeline,
              "bool_consumer_partition.py": HEADER + partition, "bool_products.py": HEADER + product}
    for name, source in result.items():
        ast.parse(source, filename=name)
    report = {"schema": "hepta.audit.explicit-bool-workspace-source.v1",
        "original_sources_sha256": BASELINES,
        "derived_sources": {name: {"bytes": len(source.encode()), "sha256": sha256(source.encode()).hexdigest()}
                            for name, source in result.items()},
        "internal_return_types": ["u64", "u32", "bool"], "public_returns": ["u32"],
        "whole_Core_admission_changed": False, "native_graph_binding_changed": False,
        "native_packet_and_product_byte_binding_changed": False, "physical_custody_checks_changed": False,
        "original_capacities_and_owner_budgets_changed": False, "original_V5_sources_changed": False,
        "default_profile_changed": False, "native_calls": 0}
    result["bool_workspace_sources.json"] = json.dumps(report, sort_keys=True, indent=2) + "\n"
    return {name: value.encode() for name, value in result.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    values = documents()
    for name, raw in values.items():
        path = HERE / name
        if args.check:
            if path.read_bytes() != raw:
                raise ValueError("derived bool source differs: " + name)
        else:
            path.write_bytes(raw)
    print(json.dumps({"status": "EXPLICIT_BOOL_WORKSPACE_SOURCE_CHECKED" if args.check else
                     "EXPLICIT_BOOL_WORKSPACE_SOURCE_GENERATED",
                     "files": {name: sha256(raw).hexdigest() for name, raw in values.items()}}, sort_keys=True))


if __name__ == "__main__":
    main()
