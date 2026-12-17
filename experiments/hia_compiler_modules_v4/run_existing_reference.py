"""Reuse the repository's unchanged 50M-step module reference evaluator."""
from hashlib import sha256
import json
import time

from generate_compiler_module_v4 import HERE, REPO
from hepta.hia_program import verify_program
from tests.test_hia_scalar_modules_native import reference, object_tables


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('module', choices=('compiler_state', 'compiler_exports'))
    args = parser.parse_args()
    checked = verify_program(json.loads((HERE / 'compiler_module_v4.core.json').read_text()))
    raw = (HERE / (args.module + '.packet')).read_bytes()
    started = time.monotonic()
    result, output = reference(checked, raw, capacity=1 << 20)
    assert 64 <= result <= 1 << 20, result
    assert output[result:] == b'\xa5' * ((1 << 20) - result)
    obj = output[:result]
    object_tables(obj)
    path = HERE / (args.module + '.reference.o')
    path.write_bytes(obj)
    report = {'engine': 'tests.test_hia_scalar_modules_native.reference',
              'fixed_step_budget': 50000000, 'native_execution': False,
              'evaluator_source_sha256': sha256((REPO / 'tests/test_hia_scalar_modules_native.py').read_bytes()).hexdigest(),
              'status': 'returned', 'values': [result], 'seconds': time.monotonic() - started,
              'source_unchanged': True, 'output_tail_unchanged': True,
              'object_sha256': sha256(obj).hexdigest()}
    (HERE / (args.module + '.existing_reference.json')).write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
