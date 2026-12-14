"""Author the native immutable selected-compiler installation configuration.

This pure component consumes explicit operator source-root/selection bytes,
the retained 128-byte Worker identity record, and the actual retained native
subprocess product. It binds the Worker source slot and hashes the supervisor
in HIA. The existing full selected-file admission still runs in the bound owner.
Constructing this configuration grants no public Emit or execution authority.
"""
from __future__ import annotations

import argparse
import ast
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_worker_compiler_capture as capture
from tools import generate_hia_worker_compiler_selection as selection
from tools.generate_hia_worker_compiler_product_bind import namespace
from tools.generate_hia_worker_config_json import document

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'examples/hia_bootstrap/worker_compiler_install_config.hepta'
INPUT_MAGIC = b'HIAWCIF1'
OUTPUT_MAGIC = b'HIAWCB01'
INPUT_HEADER_BYTES = 160
OUTPUT_BYTES = 262144
WORKSPACE_BYTES = selection.WORKSPACE_BYTES
REFUSALS = {'frame': 0xffffffe0, 'root': 0xffffffe1,
            'selection': 0xffffffe2, 'supervisor': 0xffffffe3}


def source_program():
    c = selection.C
    longest_source = max(map(len, selection.SOURCE_FILES))
    source = f'''def bind(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(o) != {OUTPUT_BYTES} or length(w) != {WORKSPACE_BYTES}:
        return {REFUSALS['frame']}
    if length(s) < 339 or length(s) > {OUTPUT_BYTES + 32} or word_load(s, 0) != {int.from_bytes(INPUT_MAGIC, 'little')}:
        return {REFUSALS['frame']}
    root = word_load(s, 8)
    choice = word_load(s, 16)
    runner = word_load(s, 24)
    if root == 0 or root > 4095 or choice == 0 or choice > 16384 or runner < 176 or runner > {OUTPUT_BYTES}:
        return {REFUSALS['frame']}
    if length(s) != 160 + root + choice + runner or 128 + root + choice + runner > {OUTPUT_BYTES}:
        return {REFUSALS['frame']}
    selected_copy_input(s, w, 160, {c['PATH']}, root)
    if path_normal_path(w, {c['PATH']}, root, True) == False or path_valid_utf8(w, {c['PATH']}, root) == 0:
        return {REFUSALS['root']}
    if root + choose(root == 1, 0, 1) + {longest_source} > 4095:
        return {REFUSALS['root']}
    selected_put(w, {c['SPANS']}, 160 + root)
    selected_put(w, {c['SPANS'] + 8}, choice)
    selected_put(w, {c['META'] + 24}, 0)
    selected_put(w, {c['META'] + 32}, 0)
    selected_put(w, {c['META'] + 40}, 0)
    selected_put(w, {c['META'] + 48}, 0)
    selected_put(w, {c['META'] + 56}, 0)
    if selected_parse_piece(s, o, w, 0) == False or selected_selection(o, w) == False:
        return {REFUSALS['selection']}
    if selected_widen(selected_hash_piece(s, o, w, 160 + root + choice, runner, 64)) != 32:
        return {REFUSALS['supervisor']}
    selected_put(o, 0, {int.from_bytes(OUTPUT_MAGIC, 'little')})
    selected_put(o, 8, root)
    selected_put(o, 16, choice)
    selected_put(o, 24, runner)
    selected_copy_input(s, o, 96, 32, 32)
    i = 96
    while i < 128:
        store(o, i, 0)
        i = i + 1
    selected_copy_input(s, o, 160, 128, root + choice + runner)
    return 128 + root + choice + runner
'''
    source += namespace(selection.source_program(), 'selected_')
    paths = capture.source_program()
    source += namespace(paths, 'path_', entry='normal_path')
    source += namespace(paths, 'path_', entry='valid_utf8')
    # Keep the complete existing selection grammar and SHA operations that are
    # reachable here. Manifest/object admission belongs to the bound owner.
    functions = {node.name: node for node in ast.parse(source).body}
    needed, pending = {'bind'}, ['bind']
    while pending:
        for node in ast.walk(functions[pending.pop()]):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                name = node.func.id
                if name in functions and name not in needed:
                    needed.add(name)
                    pending.append(name)
    return '\n\n'.join(ast.unparse(node) for name, node in functions.items()
                       if name in needed) + '\n'


def render():
    return render_assembly(document(source_program(), 'worker_compiler_install_config'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    expected = render().encode()
    path = args.root / SOURCE
    if args.check:
        if path.read_bytes() != expected:
            raise SystemExit('selected compiler installation configuration source differs')
    else:
        path.write_bytes(expected)
