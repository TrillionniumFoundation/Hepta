"""Select explicit generation composite inputs around the unchanged 14 graphs.

The complete background preparation and retained-input functions are recovered
by an AST inverse. Original comparisons, publications and physical captures are
preserved. The outer owner separately captures the new relation and verifies it
after the original function completes.
"""
from __future__ import annotations

import argparse
import ast
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import CodeType, FunctionType, ModuleType

from tools import hia_background_error_status as status
from tools import hia_generation_composite_successor as composite

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_generation_composite_prepare.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
STATUS_PIN = (14270, '23b5bb42a8cdac0d06243990c613d32a8eb1c523879d12c0b9f15d04e74b53d4')
require = status.require


def _runtime_custody(root, capture):
    """Bind the new core and its six explicit Python authoring dependencies.

    The original complete code-shape comparison and namespace snapshots are
    reused. This finite development boundary does not claim to authenticate an
    arbitrary Python interpreter or every transitive standard-library import.
    """
    from hepta import hia_loaded_source as loaded
    from hepta import hia_agent_assembly as assembly
    from tools import hia_native_package_cli_history as history
    from tools import hia_native_toolchain_binding as graph
    from tools import generate_hia_generation_identity_catalog as catalog
    from tools import generate_hia_artifact_publication as publication
    from tools import generate_hia_multiversion_image_packer as packer
    modules = (
        (composite.SELF, composite),
        ('tools/hia_native_toolchain_binding.py', graph),
        ('tools/generate_hia_generation_identity_catalog.py', catalog),
        ('hepta/hia_agent_assembly.py', assembly),
        ('tools/generate_hia_artifact_publication.py', publication),
        ('tools/generate_hia_multiversion_image_packer.py', packer),
    )
    # Capture the existing comparators as source inputs as well.
    for module in (loaded, history):
        name = Path(module.__file__).resolve().relative_to(root).as_posix()
        capture.read(name)
    rows = []
    for name, module in modules:
        path = root / name
        raw = capture.read(name)
        require(type(module) is ModuleType and sys.modules.get(module.__name__) is module
                and Path(module.__file__).resolve() == path,
                'generation runtime module identity differs: ' + name)
        source = ast.parse(raw)
        names = {node.name for node in source.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
        compiled = compile(raw, str(path), 'exec', dont_inherit=True, optimize=sys.flags.optimize)
        expected = {code.co_name: code for code in compiled.co_consts
                    if type(code) is CodeType and code.co_name in names}
        require(set(expected) == names, 'generation runtime function inventory differs: ' + name)
        for function_name in names:
            function = module.__dict__.get(function_name)
            require(type(function) is FunctionType and function.__globals__ is module.__dict__
                    and loaded._code_shape(function.__code__) == loaded._code_shape(expected[function_name]),
                    'generation runtime function differs from captured source: ' + name + ':' + function_name)
        rows.append((module, history._namespace(module)))
    aliases = (
        (composite, 'catalog_author', catalog),
        (composite, 'parse_graph', graph.parse_graph),
        (composite, 'encode_graph', graph.encode_graph),
        (catalog, 'render_assembly', assembly.render_assembly),
        (catalog, 'document', publication.document),
        (catalog, 'emitters', packer.emitters),
        (publication, 'render_assembly', assembly.render_assembly),
        (packer, 'render_assembly', assembly.render_assembly),
        (packer, 'document', publication.document),
    )
    require(all(getattr(owner, name) is value for owner, name, value in aliases),
            'generation runtime direct dependency alias differs')
    def verify():
        for module, namespace in rows:
            require(sys.modules.get(module.__name__) is module,
                    'generation runtime module was replaced')
            history._verify_namespace(module, namespace)
        require(all(getattr(owner, name) is value for owner, name, value in aliases),
                'generation runtime direct dependency alias changed')
    verify()
    return verify


def dump(node):
    return ast.dump(node, include_attributes=False)


def replace(tree, before, after, expected=1):
    """Replace a complete statement sequence only after its full inventory."""
    hits = []
    for parent in ast.walk(tree):
        for _, values in ast.iter_fields(parent):
            if type(values) is list:
                for index, node in enumerate(values):
                    if isinstance(node, ast.stmt) and dump(node) == dump(before[0]):
                        require([dump(x) for x in values[index:index + len(before)]]
                                == [dump(x) for x in before],
                                'complete generation selection sequence differs')
                        hits.append((values, index))
    require(len(hits) == expected, 'generation selection anchor inventory differs')
    for values, index in reversed(hits):
        values[index:index + len(before)] = deepcopy(after)


def selected_function(raw, name):
    require(type(raw) is bytes and (len(raw), sha256(raw).hexdigest()) == STATUS_PIN,
            'complete retained background preparation source differs')
    require(name in ('prepare', 'retained_graph'), 'unknown generation selection function')
    nodes = [x for x in ast.parse(raw).body if isinstance(x, ast.FunctionDef) and x.name == name]
    require(len(nodes) == 1, 'complete retained background function differs')
    original = ast.Module(body=nodes, type_ignores=[])
    selected = deepcopy(original)
    if name == 'prepare':
        edits = (
            ('selected = strict.retained_graph(raw, stage, profile=strict_profile)',
             'selected = strict.retained_graph(composite.retained_graph(raw, stage, profile=composite_profile), stage, profile=strict_profile)'),
            ('selected = strict.bind_graph(selected, stage, profile=strict_profile)',
             'selected = strict.bind_graph(selected, stage, profile=strict_profile)\n'
             'selected = composite.bind_graph(selected, stage, profile=composite_profile)'),
        )
    else:
        edits = ((
            'raw = strict.retained_graph(raw, stage, profile=strict.load_profile(root))',
            'raw = strict.retained_graph(composite.retained_graph(raw, stage, profile=composite_profile), stage, profile=strict.load_profile(root))'),)
    parsed = [(ast.parse(a).body, ast.parse(b).body) for a, b in edits]
    for before, after in parsed:
        replace(selected, before, after)
    restored = deepcopy(selected)
    for before, after in reversed(parsed):
        replace(restored, after, before)
    require(dump(restored) == dump(original), 'complete original background AST inverse differs')
    return selected


def _selected(root, name):
    from tests.hia_current_caller_input_profile import Capture
    root = Path(root).resolve(strict=True)
    capture = Capture(root)
    require(capture.read(SELF) == EXECUTED_SOURCE
            and capture.read(status.SELF) == status.EXECUTED_SOURCE
            and capture.read(composite.SELF) == composite.EXECUTED_SOURCE,
            'generation preparation imported another physical source')
    runtime_verify = _runtime_custody(root, capture)
    profile = composite.load_profile(root, read=capture.read)
    selected = selected_function(capture.read(status.SELF), name)
    scope = dict(vars(status))
    scope.update(composite=composite, composite_profile=deepcopy(profile))
    exec(compile(ast.fix_missing_locations(selected), '<generation-composite-background-selection>', 'exec'), scope)
    capture.verify()
    runtime_verify()
    return root, capture, profile, scope[name], runtime_verify


def retained_graph(stage, *, root=ROOT):
    root, capture, profile, selected, runtime_verify = _selected(root, 'retained_graph')
    try:
        return selected(stage, root=root)
    finally:
        require(composite.load_profile(root, read=capture.read) == profile,
                'generation relation changed during retained graph selection')
        capture.verify()
        runtime_verify()


def prepare(root=ROOT, *, write=False):
    root, capture, profile, selected, runtime_verify = _selected(root, 'prepare')
    try:
        result = selected(root, write=write)
        require(result['retained_graphs_replayed'] == 14
                and result['original_assertions_preserved'] is True
                and result['native_limits_changed'] is False,
                'generation selection changed the original preparation result')
        return dict(result, generation_composite_selection={
            'profile': status.pin(capture.read(composite.PROFILE)),
            'complete_original_function_inverse_verified': True,
            'physical_capture_rewritten': False,
            'native_execution_claimed': False,
            'whole_native_delivery_qualified': False})
    finally:
        require(composite.load_profile(root, read=capture.read) == profile,
                'generation relation changed during preparation')
        capture.verify()
        runtime_verify()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    print(json.dumps(prepare(args.root, write=args.write), sort_keys=True))


if __name__ == '__main__':
    main()
