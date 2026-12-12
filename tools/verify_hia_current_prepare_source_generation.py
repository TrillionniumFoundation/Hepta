"""Execute complete physical prepare/sidecar graphs for the current source epoch.

All graph operations, comparisons, native-call limits and source finalization
come from the retained complete observer. A reversible private selection uses
the earlier construction only as six native source/product references. Every
current host input is physically captured and both complete graphs run twice.
"""
from __future__ import annotations

import argparse
import ast
from pathlib import Path
import resource
import sys
from types import CodeType, FunctionType

from tools import verify_hia_current_prepare_products as retained
from tools import hia_current_prepare_source_generation as generation

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/verify_hia_current_prepare_source_generation.py"
RETAINED = generation.retained_physical.OBSERVER
RETAINED_PIN = generation.retained_physical.OBSERVER_PIN
require = generation.require


def selected_program(raw):
    """Restore the complete original byte stream and AST after six selections."""
    require(generation.pin(raw) == RETAINED_PIN, "complete retained physical observer differs")
    edits = (
        ('"hepta.hia.current-prepare-production-graph-replay.v1"',
         '"hepta.hia.current-prepare-source-generation-graph-replay.v1"'),
        ('"COMPLETE_CURRENT_PHYSICAL_COMPONENT_CONSTRUCTION"',
         '"COMPLETE_CURRENT_SOURCE_GENERATION_COMPONENT_CONSTRUCTION"'),
        ('        old, original = products.predecessors(actual_read)\n',
         '        old, original = generation.source_predecessors(actual_read)\n'
         '        generation.capture_source_generation(actual_read, report)\n'),
        ('report["construction_evidence"]', 'report["historical_construction_reference"]'),
        ('complete_source_author_inverses_verified=True,',
         'complete_native_source_author_inverses_verified=True,'),
        ('max_child_rss_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)',
         'max_child_rss_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,\n'
         '                      max_self_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)'),
    )
    original = raw.decode()
    selected = original
    for before, after in edits:
        require(selected.count(before) == 1 and after not in selected,
                "complete current observer selection span differs")
        selected = selected.replace(before, after, 1)
    restored = selected
    for before, after in reversed(edits):
        require(restored.count(after) == 1, "complete observer inverse span differs")
        restored = restored.replace(after, before, 1)
    original_ast, selected_ast = ast.parse(original), ast.parse(selected)
    require(restored.encode() == raw
            and ast.dump(ast.parse(restored), include_attributes=False) ==
                ast.dump(original_ast, include_attributes=False),
            "complete original physical observer byte/AST inverse differs")

    def guards(program):
        return [ast.dump(node, include_attributes=False) for node in ast.walk(program)
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name) and node.func.value.id == "products"
                and node.func.attr == "require"]

    require(guards(selected_ast) == guards(original_ast),
            "an original complete physical observer guard changed")
    return selected_ast


def selected_run():
    from hepta import hia_loaded_source as loaded
    path = ROOT / RETAINED
    raw = path.read_bytes()
    require(Path(retained.__file__).resolve() == path,
            "retained physical observer belongs to another checkout")
    original = compile(raw, str(path), "exec", dont_inherit=True, optimize=sys.flags.optimize)
    original_runs = [item for item in original.co_consts
                     if type(item) is CodeType and item.co_name == "run"]
    require(len(original_runs) == 1 and loaded._code_shape(original_runs[0]) ==
            loaded._code_shape(retained.run.__code__),
            "executing complete retained physical observer function differs")
    program = selected_program(raw)
    compiled = compile(program, str(ROOT / SELF), "exec", dont_inherit=True, optimize=sys.flags.optimize)
    runs = [item for item in compiled.co_consts if type(item) is CodeType and item.co_name == "run"]
    require(len(runs) == 1 and not runs[0].co_freevars,
            "complete current physical observer function is not independently bound")
    namespace = dict(vars(retained), ROOT=ROOT, SELF=SELF, generation=generation)
    return FunctionType(runs[0], namespace, "run")


def run(compiler_path, builder_path, seed_path, output):
    return selected_run()(compiler_path, builder_path, seed_path, output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--source-builder", type=Path, required=True)
    parser.add_argument("--seed-report", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    run(args.compiler, args.source_builder, args.seed_report, args.output)


if __name__ == "__main__":
    main()

