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
PACKAGE_PIPELINE_PATH = 'hepta/hia_word64_workspace_pipeline.py'
PACKAGE_TRANSPORT_PATH = 'hepta/hia_word64_workspace_transport.py'
TRANSPORT_BASELINES = {
    'experiments/hia_compiler_modules_v5/native_transport_v5.py':
        '080fde963ac0cb2f4ebae71557d88e1c7602c39e464998c2ecbbdbdaa2bb72ad',
    'experiments/hia_compiler_modules_v5/generate_compiler_module_v5.py':
        '39a87e9c7ba94251cb8bc9ecb3fe95791ba79746bd56448d9dcd7fac283ba9d0',
    'experiments/hia_compiler_modules_v5/generate_compiler_module_v5_transport.py':
        '5a5d4cfa3753792262404503b5eaf5767496d0baf30c46ce79f0ac2da9c90483',
}
TRANSPORT_FUNCTIONS = (
    'digest', 'packet_assembly', 'public_entry_symbol', '_object_entry', 'unpack_linked',
)
TRANSPORT_BINDINGS = (
    ('MAGIC', 'generate_compiler_module_v5.py'),
    ('ELF_FLAGS', 'generate_compiler_module_v5.py'),
    ('PUBLIC_PREFIX', 'generate_compiler_module_v5.py'),
    ('LINK_MAGIC', 'generate_compiler_module_v5_transport.py'),
    ('ABI_MAGIC', 'generate_compiler_module_v5_transport.py'),
    ('LIMIT', 'native_transport_v5.py'),
    ('LINK_LIMIT', 'native_transport_v5.py'),
    ('LINK_WORKSPACE', 'native_transport_v5.py'),
    ('ABI_BYTES', 'native_transport_v5.py'),
    ('BASE_ADDRESS', 'native_transport_v5.py'),
    ('PROFILE', 'native_transport_v5.py'),
    ('MEMORY_AUTHORITY', 'native_transport_v5.py'),
)
TRANSPORT_HEADER = '''"""Pure byte transport for the existing word64 workspace composition.

Derived from the five byte-only v5 transport functions and their original
literal ABI constants. This module does not select or load native images,
create a process owner, grant pointer ownership, or authorize target execution.
The original v5 transport and its owner selection remain unchanged.
"""
from __future__ import annotations

from hashlib import sha256
import re
import struct

'''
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
    protocol = exact(protocol, "from hepta.hia_core_module_graph_native import encode_workspace, RESULT, NONE\n",
        "from hepta.hia_core_module_graph_native import (\n    encode_workspace, encode_workspace_reference, RESULT, NONE,\n)\n")
    protocol = exact(protocol, "def capture_workspace(raw, *, entry):\n",
        "def capture_workspace(raw, *, entry, reference_json=False):\n    require(type(reference_json) is bool, \"reference_json must be an explicit bool\")\n")
    protocol = exact(protocol, "    facts, document, definitions, _callsites, frozen_raw = encode_workspace(raw)\n",
        "    encoder = encode_workspace_reference if reference_json else encode_workspace\n    facts, document, definitions, _callsites, frozen_raw = encoder(raw)\n")
    return (HEADER + protocol).encode()


def package_transport_source():
    """Derive only the fixed pure byte functions; never import an owner source."""
    sources = {}
    trees = {}
    for name, expected in TRANSPORT_BASELINES.items():
        raw = (ROOT / name).read_bytes()
        if sha256(raw).hexdigest() != expected:
            raise ValueError('original compiler byte transport source changed: ' + name)
        short = Path(name).name
        if short in sources:
            raise ValueError('duplicate compiler byte transport source name')
        sources[short] = raw.decode('utf-8')
        trees[short] = ast.parse(sources[short], filename=name)

    def bindings(tree, name):
        found = []
        for node in ast.walk(tree):
            if (isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del))
                    and node.id == name):
                found.append(node)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name == name:
                found.append(node)
            elif isinstance(node, ast.arg) and node.arg == name:
                found.append(node)
            elif isinstance(node, ast.alias) and (node.asname or node.name.split('.')[0]) == name:
                found.append(node)
            elif isinstance(node, ast.ExceptHandler) and node.name == name:
                found.append(node)
            elif isinstance(node, (ast.MatchAs, ast.MatchStar)) and node.name == name:
                found.append(node)
            elif isinstance(node, ast.MatchMapping) and node.rest == name:
                found.append(node)
        return found

    def literal(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, str, bytes):
            return node.value
        if (isinstance(node, ast.BinOp) and isinstance(node.op, ast.LShift)
                and isinstance(node.left, ast.Constant) and type(node.left.value) is int
                and isinstance(node.right, ast.Constant) and type(node.right.value) is int
                and 0 <= node.left.value < 1 << 64 and 0 <= node.right.value <= 63):
            return node.left.value << node.right.value
        if (isinstance(node, ast.Call) and not node.keywords and len(node.args) == 2
                and isinstance(node.func, ast.Attribute) and node.func.attr == 'from_bytes'
                and isinstance(node.func.value, ast.Name) and node.func.value.id == 'int'
                and isinstance(node.args[0], ast.Constant) and type(node.args[0].value) is bytes
                and 1 <= len(node.args[0].value) <= 8
                and isinstance(node.args[1], ast.Constant) and node.args[1].value == 'little'):
            return int.from_bytes(node.args[0].value, 'little')
        raise ValueError('compiler byte transport constant is not a closed literal')

    def constant(name, source):
        tree = trees[source]
        rows = [node for node in tree.body if isinstance(node, ast.Assign)
                and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == name]
        if len(rows) != 1 or bindings(tree, name) != [rows[0].targets[0]]:
            raise ValueError('compiler byte transport constant is missing or shadowed: ' + name)
        return literal(rows[0].value)

    constants = {name: constant(name, source) for name, source in TRANSPORT_BINDINGS}
    if constants['PROFILE'] != constant('PROFILE', 'generate_compiler_module_v5.py'):
        raise ValueError('compiler byte transport profile literals differ')
    tree = trees['native_transport_v5.py']
    functions = []
    for name in TRANSPORT_FUNCTIONS:
        rows = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == name]
        if len(rows) != 1 or bindings(tree, name) != rows or rows[0].decorator_list:
            raise ValueError('compiler byte transport function is missing or shadowed: ' + name)
        functions.append(ast.get_source_segment(sources['native_transport_v5.py'], rows[0]))
    result = (TRANSPORT_HEADER
              + '\n'.join(name + ' = ' + repr(constants[name]) for name, _source in TRANSPORT_BINDINGS)
              + '\n\n\n' + '\n\n\n'.join(functions) + '\n')
    ast.parse(result, filename=PACKAGE_TRANSPORT_PATH)
    return result.encode('utf-8')


def package_outputs():
    """The package bytes used by metadata, writes and the public source receipt."""
    return {
        PACKAGE_PROTOCOL_PATH: package_protocol_source(),
        PACKAGE_TRANSPORT_PATH: package_transport_source(),
        PACKAGE_PIPELINE_PATH: package_pipeline_source(),
    }


PIPELINE_FACADE = '''"""Legacy experiment path for the package-owned word64 composition.

The original ordinary entry still constructs only its original pinned V5
owners. Shared functions/classes name the package in __module__; the legacy
module path and __file__ remain here. No installed admission is granted.
"""
from __future__ import annotations

from hepta.hia_word64_workspace_pipeline import (
    json, Path, struct, time,
    _render_assembly_document, ERRORS, arena_sizes, MAX_NODES,
    MAX_DEPTH, HIAProgramRejected, capture_workspace, bind_graph_result,
    digest, wire, WorkspaceRejected, LIMIT,
    LINK_LIMIT, LINK_WORKSPACE, TYPES, EFFECTS,
    CompilationRefused, save, expected_packet, _compile_with_owner_factory,
)
from experiments.hia_compiler_modules_v5_workspace.owned_native import OwnedFlatCompiler


def compile_in_owner(raw, entry, images, folder, transport, observations, events):
    """Called only inside the dedicated bounded owner, after source/owner admission."""
    return _compile_with_owner_factory(raw, entry, folder, transport, observations, events,
        lambda: {role: OwnedFlatCompiler(folder, role, image, observations) for role, image in images})
'''


def _installed_graph_admission_source(pipeline):
    """Copy the original graph prefix; keep full composition and its old defaults."""
    signature = "def _compile_with_owner_factory(raw, entry, folder, transport, observations, events, owner_factory):"
    if pipeline.count(signature) != 1 or pipeline.count("    objects, rows = [], []\n") != 1:
        raise ValueError("fixed package composition anchors differ")
    start = pipeline.index("    started = time.monotonic_ns()", pipeline.index(signature))
    stop = pipeline.index("    objects, rows = [], []\n", start)
    graph_body = pipeline[start:stop]
    graph_body = exact(graph_body,
        '    if set(native) != {"graph", "frontend", "object", "linker"}:\n        raise ValueError("four distinct selected owners required")',
        '    if set(native) != {"graph"}:\n        raise ValueError("the independently selected graph owner is required")')
    graph = "def _admit_graph_with_owner_factory(raw, entry, folder, observations, events, owner_factory):\n    \"\"\"Run only the original graph phase and whole-Core admission, without object or linker.\"\"\"\n" + graph_body + "    return {\"schema\": \"hepta.audit.explicit-workspace-graph-result.v1\",\n        \"status\": \"NATIVE_GRAPH_CORE_ADMITTED_UNEXECUTED\",\n        \"workspace_sha256\": digest(raw), \"graph_sequence\": graph_sequence,\n        \"graph\": json.loads(plan.binding_json), \"canonical_core_sha256\": digest(plan.canonical_core),\n        \"module_count\": len(plan.modules), \"started_ns\": started, \"completed_ns\": time.monotonic_ns(),\n        \"frontend_object_linker_called\": False, \"target_image_loaded\": False,\n        \"target_image_executed\": False, \"all_input_machine_refinement_proved\": False}\n\n\n"
    pipeline = exact(pipeline, signature, graph + "def _compile_with_owner_factory(raw, entry, folder, transport, observations, events, owner_factory, *, expected_canonical_core=None):")
    return exact(pipeline, "    objects, rows = [], []\n", "    if expected_canonical_core is not None:\n        if type(expected_canonical_core) is not bytes or plan.canonical_core != expected_canonical_core:\n            raise CompilationRefused(\"issued_core_binding\", \"fresh graph Core differs from the issued exact Core\")\n    objects, rows = [], []\n")


def package_pipeline_source():
    """Derive package composition without importing legacy owner constructors."""
    pipeline = HEADER + exact(baseline("bool_pipeline.py"), "from .bool_workspace_protocol import ",
                              "from .word64_workspace_protocol import ")
    pipeline = exact(pipeline, '"""Actual graph/front-end/object/linker composition for one explicit workspace.\n\nThe host still supplies JSON framing, whole-Core admission, provenance and\nprocess ownership. This module never loads or invokes its resulting target.\n"""',
        '"""Package composition of the existing graph/frontend/object/linker pipeline.\n\nThis private composition requires a separately admitted four-owner factory.\nIt retains the original workspace capture, native graph, whole-Core admission,\nindependent frontend frame, object, linker and byte checks in their original\norder. It selects no owner, starts no process, and never runs its linked target.\nThe legacy experiment keeps its original pinned constructor and entry point.\n"""')
    pipeline = exact(pipeline, 'from .word64_workspace_protocol import capture_workspace, bind_graph_result, digest, wire, WorkspaceRejected',
        'from .hia_word64_workspace_protocol import capture_workspace, bind_graph_result, digest, wire, WorkspaceRejected')
    pipeline = exact(pipeline, 'from experiments.hia_compiler_modules_v5_workspace.owned_native import OwnedFlatCompiler\n',
        '')
    pipeline = exact(pipeline, 'def compile_in_owner(raw, entry, images, folder, transport, observations, events):\n    """Called only inside the dedicated bounded owner, after source/owner admission."""\n    return _compile_with_owner_factory(raw, entry, folder, transport, observations, events,\n        lambda: {role: OwnedFlatCompiler(folder, role, image, observations) for role, image in images})\n\n\n',
        '')
    pipeline = exact(pipeline, '"""Private composition for already-admitted fixed experimental owner lineages.\n\n    The ordinary entry above still constructs only the four original pinned owners.\n    The separate owner-selfhosting experiment supplies its own closed source and\n    original-output admission before this helper may construct successor owners.\n    """',
        '"""Private composition for an independently admitted fixed owner lineage.\n\n    The caller must bind the four selected source/image roles and their original\n    records before supplying this factory, and reconcile each owned process and\n    its original mutable outputs before accepting a successful result. This\n    helper itself grants no installation, process or target-execution authority.\n    """')
    return _installed_graph_admission_source(pipeline).encode()



def documents():
    return _documents(package_outputs())


def _documents(package_sources):
    protocol = package_sources[PACKAGE_PROTOCOL_PATH]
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
        "word64_pipeline.py": HEADER + PIPELINE_FACADE, "word64_consumer_partition.py": HEADER + partition,
        "word64_products.py": HEADER + products, "word64_partition_binding.py": HEADER + binding}
    for name, source in result.items():
        ast.parse(source, filename=name)
    report = {"schema": "hepta.audit.explicit-word64-workspace-source.v1",
        "original_sources_sha256": {**{BASE + name: value for name, value in BASELINES.items()},
                                    **TRANSPORT_BASELINES},
        "derived_sources": {name: {"bytes": len(source.encode()), "sha256": sha256(source.encode()).hexdigest()}
                            for name, source in result.items()},
        "package_protocol": {"path": PACKAGE_PROTOCOL_PATH, "bytes": len(protocol),
                             "sha256": sha256(protocol).hexdigest()},
        "package_outputs": {name: {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
                            for name, raw in package_sources.items()},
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
    package_sources = package_outputs()
    values = _documents(package_sources)
    outputs = [(ROOT / name, raw) for name, raw in package_sources.items()]
    outputs.extend((HERE / name, raw) for name, raw in values.items())
    for path, raw in outputs:
        if args.check:
            if path.read_bytes() != raw:
                raise ValueError("derived word64 source differs: " + str(path.relative_to(ROOT)))
        else:
            path.write_bytes(raw)
    print(json.dumps({"status": "WORD64_WORKSPACE_SOURCE_CHECKED" if args.check else "WORD64_WORKSPACE_SOURCE_GENERATED",
                     "files": {**{name: sha256(raw).hexdigest() for name, raw in values.items()},
                               **{name: sha256(raw).hexdigest()
                                  for name, raw in package_sources.items()}}}, sort_keys=True))


if __name__ == "__main__":
    main()
