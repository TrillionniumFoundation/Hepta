"""Select existing compiler semantics for an explicit module adapter.

This is a source-authoring utility. It parses definitions and resolves direct
calls; it neither evaluates supplied source nor emits target instructions.
Retained definitions are copied byte for byte from base.source_program().
"""
from __future__ import annotations

import ast
from dataclasses import dataclass
from hashlib import sha256


INTRINSICS = frozenset({'byte', 'choose', 'fill_range', 'length', 'store'})
SHARED_SEMANTICS = (
    'parse_params', 'parse_block', 'args', 'edge', 'check_graph',
    'loan_live', 'loan_access', 'loan_call', 'loan_incoming',
    'loan_argument', 'loan_transfer', 'loan_finish', 'resource_type',
    'copy_argument', 'function_start', 'frame', 'operation', 'select_scalar',
    'parse_effects', 'require_effects', 'define', 'variable',
)
# These are frame, profile-policy, or output-container seams. In particular,
# this list cannot replace the shared CFG, origin-join, or operation functions.
MODULE_SEAMS = frozenset({
    'compile', 'expect', 'read_type', 'instruction', 'return_results',
    'read_exports', 'validate_exports', 'export_wrapper', 'relocation',
    'fix_all',
})


@dataclass(frozen=True)
class SelectedSources:
    source: str
    definitions: tuple[tuple[str, str, str, str], ...]
    calls: tuple[tuple[str, tuple[str, ...]], ...]

    def manifest(self) -> dict:
        return {
            'schema': 'hepta.hia.module-kernel-source-selection.v1',
            'source_sha256': sha256(self.source.encode()).hexdigest(),
            'definitions': [
                {'name': name, 'origin': origin,
                 'bytes': len(text.encode()), 'sha256': digest}
                for name, origin, text, digest in self.definitions
            ],
            'calls': {name: list(callees) for name, callees in self.calls},
            'shared_semantics': list(SHARED_SEMANTICS),
        }


def _definitions(source: str, origin: str) -> dict[str, str]:
    if type(source) is not str or not source.endswith('\n'):
        raise ValueError('compiler source must be complete LF-terminated text')
    result = {}
    for node in ast.parse(source, filename=origin).body:
        if not isinstance(node, ast.FunctionDef) or node.decorator_list:
            raise ValueError('compiler source contains a non-function definition')
        if node.name in result:
            raise ValueError('duplicate compiler function: ' + node.name)
        text = ast.get_source_segment(source, node)
        if text is None:
            raise ValueError('missing complete function span')
        result[node.name] = text + '\n'
    return result


def select_sources(kernel_source: str, module_source: str,
                   adapter_source: str, *, entry: str = 'compile') -> SelectedSources:
    """Resolve the complete direct-call closure without changing function text.

    Adapter replacements are limited to explicit module seams or functions
    belonging to the module container. Shared semantic names cannot be shadowed.
    An unknown call, duplicate definition, or unconnected required semantic
    function is a build failure rather than an implicit host implementation.
    """
    layers = (
        ('kernel', _definitions(kernel_source, 'kernel')),
        ('module', _definitions(module_source, 'module')),
        ('adapter', _definitions(adapter_source, 'adapter')),
    )
    selected = {}
    for origin, definitions in layers:
        for name, text in definitions.items():
            if name in selected:
                old_origin, _ = selected[name]
                if name in SHARED_SEMANTICS:
                    raise ValueError('shared compiler semantics cannot be shadowed: ' + name)
                if old_origin == 'kernel' and name not in MODULE_SEAMS:
                    raise ValueError('undeclared kernel replacement: ' + name)
            selected[name] = (origin, text)
    if entry not in selected:
        raise ValueError('missing compiler entry')
    reachable = set()
    calls = {}
    pending = [entry]
    while pending:
        name = pending.pop()
        if name in reachable:
            continue
        reachable.add(name)
        _, text = selected[name]
        callees = set()
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, ast.Call):
                if not isinstance(node.func, ast.Name):
                    raise ValueError('indirect compiler call is unsupported')
                callee = node.func.id
                if callee in INTRINSICS:
                    continue
                if callee not in selected:
                    raise ValueError('unresolved compiler call: ' + name + ' -> ' + callee)
                callees.add(callee)
        calls[name] = tuple(sorted(callees))
        pending.extend(sorted(callees, reverse=True))
    absent = set(SHARED_SEMANTICS) - reachable
    if absent:
        raise ValueError('required shared semantics are not connected: ' + ','.join(sorted(absent)))
    # Entry first; then adapter, container and retained kernel in each original
    # source's declaration order. Hash-map traversal never assigns function IDs.
    order = [entry]
    for origin, definitions in reversed(layers):
        for name in definitions:
            if name != entry and name in reachable and selected[name][0] == origin:
                order.append(name)
    if len(order) != len(reachable) or len(order) != len(set(order)):
        raise ValueError('incomplete deterministic source ordering')
    records = tuple((name, selected[name][0], selected[name][1],
                     sha256(selected[name][1].encode()).hexdigest())
                    for name in order)
    text = '\n'.join(record[2] for record in records)
    return SelectedSources(text, records, tuple((name, calls[name]) for name in order))
