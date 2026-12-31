"""Fixed original v95 Store inputs and complete direct-runtime inventory.

The historical byte pins remain unchanged. This inventory is not execution
evidence, compiler admission, default Store activation, or release promotion.
"""
from __future__ import annotations

import ast
import copy
import inspect
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HISTORICAL_COMMIT = "27549d17f7603646caacb91298291e1c3ff8c7e7"
IDENTITY = "docs/HIA_NATIVE_STORE_V95_SOURCE_IDENTITY.json"
PLAN = "examples/hia_bootstrap/agent_store/build-plan.json"
PLAN_SHA256 = "1c869c510ad64df0a0221a85365b942a7aaa01f71fe5aaeb80f60c82562b233d"
EXPECTED_ROOT_SHA256 = "133d2faea38dca23389eaaa3e1616c8b3231cc93f3269738a9b35bd566e2041e"
DIRECT_TESTS = (
    "test_initializer_refuses_existing_names_without_creating_a_stage",
    "test_direct_native_cli",
    "test_direct_migration_batch",
)
SOURCE_FILES = (
    "docs/HIA_NATIVE_STORE_V95_COMPILER.md",
    "examples/hia_bootstrap/agent_store_compiler_v95.hepta",
    "tools/hia_store_v95_compiler.py",
    "tests/test_hia_store_v95_compiler.py",
    "docs/HIA_NATIVE_STORE_CURRENT.md",
    "docs/HIA_NATIVE_STORE_V95_SOURCE_IDENTITY.json",
    "examples/hia_bootstrap/agent_store/artifact_capture.hepta",
    "examples/hia_bootstrap/agent_store/binding_capture.hepta",
    "examples/hia_bootstrap/agent_store/build-plan.json",
    "examples/hia_bootstrap/agent_store/bundle_packer.hepta",
    "examples/hia_bootstrap/agent_store/collector.hepta",
    "examples/hia_bootstrap/agent_store/controller.hepta",
    "examples/hia_bootstrap/agent_store/copier.hepta",
    "examples/hia_bootstrap/agent_store/current_and_cost_history.hepta",
    "examples/hia_bootstrap/agent_store/current_insert_sequence.hepta",
    "examples/hia_bootstrap/agent_store/current_update.hepta",
    "examples/hia_bootstrap/agent_store/frontend.hepta",
    "examples/hia_bootstrap/agent_store/insert.hepta",
    "examples/hia_bootstrap/agent_store/json_hub.hepta",
    "examples/hia_bootstrap/agent_store/loader.hepta",
    "examples/hia_bootstrap/agent_store/namespace_init.hepta",
    "examples/hia_bootstrap/agent_store/namespace_init_packer.hepta",
    "examples/hia_bootstrap/agent_store/namespace_opener.hepta",
    "examples/hia_bootstrap/agent_store/owner.hepta",
    "examples/hia_bootstrap/agent_store/packer.hepta",
    "examples/hia_bootstrap/agent_store/producer.hepta",
    "examples/hia_bootstrap/agent_store/query_coprocessor.hepta",
    "examples/hia_bootstrap/agent_store/rowid.hepta",
    "examples/hia_bootstrap/agent_store/rowset.hepta",
    "examples/hia_bootstrap/agent_store/sequence.hepta",
    "examples/hia_bootstrap/agent_store/stager.hepta",
    "examples/hia_bootstrap/agent_store/unique.hepta",
    "examples/hia_bootstrap/agent_store/update_format.hepta",
    "examples/hia_bootstrap/agent_store/update_math.hepta",
    "examples/hia_bootstrap/agent_store/view_builder.hepta",
    "examples/hia_bootstrap/agent_store/word_filter.hepta",
    "examples/hia_bootstrap/agent_store/writer.hepta",
    "examples/hia_bootstrap/agent_transaction_producer.hepta",
    "examples/hia_bootstrap/agent_transaction_stager.hepta",
    "examples/hia_bootstrap/agent_transaction_stager_packer.hepta",
    "examples/hia_bootstrap/agent_transaction_writer.hepta",
    "examples/hia_bootstrap/agent_transaction_writer_packer.hepta",
    "examples/hia_bootstrap/elf_embed_image.hepta",
    "examples/hia_bootstrap/sqlite_agent_cost_sequence.hepta",
    "examples/hia_bootstrap/sqlite_component_adapters.hepta",
    "examples/hia_bootstrap/store_cost_build.hepta",
    "tests/test_hia_store_cost_build.py",
    "tools/generate_hia_store_cost_build.py",
    "tools/hia_store_cost_native_build.py",
    "tests/test_hia_agent_store_runtime.py",
    "tests/test_hia_native_store_source.py",
    "tests/test_hia_native_store_ast_contract.py",
    "tools/build_hia_agent_batch_commit.py",
    "tools/build_hia_agent_store.py",
    "tools/build_hia_agent_store_cost_sequence.py",
    "tools/hia_agent_store_init_syscalls.S",
    "tools/hia_agent_store_syscalls.S",
    "tools/hia_agent_transaction_stager_syscalls.S",
    "tools/hia_agent_transaction_writer_syscalls.S",
    "tools/hia_native_adapter_binding.py",
    "tools/hia_native_store_build_support.py",
    "tools/hia_native_store_contract.py",
    "tools/hia_sqlite_component_input.S",
    "tools/hia_sqlite_component_start.S",
    "tools/qualify_hia_native_store.py",
    "tools/rebase_hia_agent_store_plan.py",
)


def digest(raw):
    return sha256(raw).hexdigest()


def original_plan(root=ROOT):
    raw = (Path(root) / PLAN).read_bytes()
    if digest(raw) != PLAN_SHA256:
        raise ValueError("original v95 Store plan bytes changed")
    plan = json.loads(raw)
    if (plan.get("schema") != "hepta.hia.agent-store-build-plan.v1"
            or len(plan.get("modules", ())) != 4
            or len(plan.get("units", {})) != 26
            or plan.get("expected_root_sha256") != EXPECTED_ROOT_SHA256):
        raise ValueError("original v95 Store plan inventory differs")
    return plan



def _original_helper_ast_dump(node):
    """Keep the historical 3.14 representation without changing parsed input.

    Older ast.dump includes empty AST sequence fields. Remove only those
    actual empty lists from a deep copy used solely for serialization.
    None, False, zero and every nonempty field remain untouched.
    """
    if "show_empty" in inspect.signature(ast.dump).parameters:
        return ast.dump(node, include_attributes=False, show_empty=False)
    copied = copy.deepcopy(node)
    for child in ast.walk(copied):
        for name, value in ast.iter_fields(child):
            if isinstance(value, list) and not value:
                delattr(child, name)
    return ast.dump(copied, include_attributes=False)

def validate_original_sources(root=ROOT):
    root = Path(root)
    identity = json.loads((root / IDENTITY).read_bytes())
    if (identity.get("schema") != "hepta.hia.native-store-v95-source-identity.v1"
            or identity.get("historical_commit") != HISTORICAL_COMMIT
            or len(identity.get("originals", {})) != 46):
        raise ValueError("original Store source inventory differs")
    if identity.get("helper_ast_runtime") != "CPython 3.14.10":
        raise ValueError("original Store helper AST serialization profile differs")
    for name, expected in identity["originals"].items():
        path = root / name
        if path.is_symlink() or not path.is_file():
            raise ValueError("original Store source is not an ordinary file: " + name)
        raw = path.read_bytes()
        if len(raw) != expected["bytes"] or digest(raw) != expected["sha256"]:
            raise ValueError("original v95 Store input bytes changed: " + name)
    for name, expected in identity["reused_helper_bodies"].items():
        nodes = {node.name: node for node in ast.parse((root / name).read_bytes()).body
                 if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
        for function, wanted in expected["functions"].items():
            if (function not in nodes
                    or digest(_original_helper_ast_dump(nodes[function]).encode()) != wanted):
                raise ValueError("original Store build helper body changed: " + name + ":" + function)
    original_plan(root)
    return identity


def require_registered_sources(admitted, root=ROOT):
    root = Path(root)
    for name in SOURCE_FILES:
        if admitted.get(name) != digest((root / name).read_bytes()):
            raise ValueError("current cold closure omits or changes Store build input: " + name)
