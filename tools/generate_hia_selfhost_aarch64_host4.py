"""Declare the new AArch64-host output envelope without changing old profiles.

The retained A64 author is checked first. This author changes exactly its
compile-entry output-capacity check from one to four MiB. Core input, workspace,
semantic admission and the 8192 / 1536 / 128 resource ceilings stay unchanged.
It is not a successful qualification of the original one-MiB host profile.
"""
from __future__ import annotations

import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_selfhost_aarch64 as original
from tools.hia_aarch64_host_child import IMAGE_BYTES, profile_value


def source_program():
    old, old_proof = original.source_program()
    before = '    if length(o) > 1048576:\n        return 4294967294'
    after = '    if length(o) > ' + str(IMAGE_BYTES) + ':\n        return 4294967294'
    if old.count(before) != 1:
        raise ValueError('original A64 output boundary changed')
    new = old.replace(before, after)
    if new.replace(after, before) != old:
        raise ValueError('new output envelope is not an exact one-site change')
    old_functions, new_functions = original._functions(old), original._functions(new)
    changed = [name for name in old_functions if old_functions[name] != new_functions[name]]
    if changed != ['compile']:
        raise ValueError('unexpected A64 semantic-owner changes')
    proof = {
        'schema': 'hepta.hia.selfhost-aarch64-host4-author.v1',
        'profile': profile_value(),
        'original_author_proof': old_proof,
        'original_expanded_sha256': sha256(old.encode()).hexdigest(),
        'expanded_sha256': sha256(new.encode()).hexdigest(),
        'only_original_output_capacity_check_changed': True,
        'input_workspace_semantic_limits_unchanged': True,
        'original_one_mib_host_qualified': False,
        'unchanged_function_count': len(old_functions) - 1,
    }
    return new, proof


def document():
    text, proof = source_program()
    retained = original.retained
    nodes = ast.parse(text).body
    retained.strip_redundant_store_masks(nodes)
    retained.fold_authoring_literals(nodes)
    original._fold_a64_literal_shifts(nodes, set(proof['original_author_proof']['modified_functions']))
    retained.fold_authoring_literals(nodes)
    names = retained._source_function_names(nodes)
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id)
                  for node in nodes}
    total_calls = retained.total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = retained.Builder(node, names, signatures, total_calls)
        builder.statements(node.body)
        functions.append({'name': names[node.name], 'params': [builder.param(value) for value in builder.params],
                          'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
                          'entry': 'b0', 'blocks': builder.blocks})
    result = {'schema': 'hepta.hia.program.v9', 'module': 'selfhost_aarch64_host4', 'functions': functions}
    result = retained.fold_single_use_authoring_casts(result)
    result = retained.compact_authoring_cfg(result)
    proof.update(functions=names, operations=sum(len(block['ops']) for fn in result['functions'] for block in fn['blocks']),
                 blocks=sum(len(fn['blocks']) for fn in result['functions']))
    if len(functions) > 128 or proof['operations'] > 8192 or proof['blocks'] > 1536:
        raise ValueError('original compiler resource ceiling exceeded')
    return result, proof


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'examples/hia_bootstrap/selfhost_aarch64_host4.hepta')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    result, proof = document()
    raw = render_assembly(result).encode()
    with args.output.open('xb') as stream:
        stream.write(raw)
    proof.update(assembly_bytes=len(raw), assembly_sha256=sha256(raw).hexdigest())
    if args.report:
        with args.report.open('x') as stream:
            stream.write(json.dumps(proof, sort_keys=True, indent=2) + '\n')
    print(json.dumps(proof, sort_keys=True))


if __name__ == '__main__':
    main()
