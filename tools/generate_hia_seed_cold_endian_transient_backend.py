"""Author the independent cold endian/shift profile with private scalar reuse.

The retained cold-endian-shift author and every original byte-identity gate
stay unchanged. This explicit profile adds bounded block-local scalar
analysis after the complete original wire admission, using the same four
native roots and original one-MiB workspace.
"""
import ast
from hashlib import sha256
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_worker_config_json import document
from tools.generate_hia_seed_cold_endian_shift_backend import program as original_program
from tools.hia_seed_transient_scalar import transient_scalar_program


def program():
    tree = ast.parse(transient_scalar_program(original_program()))
    if tree.body[0].name != 'seed_cold_endian_shift_backend':
        raise ValueError('fixed original cold seed entry differs')
    tree.body[0].name = 'seed_cold_endian_transient_backend'
    return ast.unparse(ast.fix_missing_locations(tree)) + '\n'


def main():
    root = Path(__file__).resolve().parents[1]
    name = 'seed_cold_endian_transient_backend'
    raw = render_assembly(document(program(), name)).encode()
    path = root / 'examples/hia_bootstrap' / (name + '.hepta')
    path.write_bytes(raw)
    print('COLD_ENDIAN_TRANSIENT_SOURCE', name, len(raw), sha256(raw).hexdigest())


if __name__ == '__main__':
    main()
