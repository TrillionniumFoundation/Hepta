"""Compile the two v4 transport owners through the unchanged 1 MiB child.

The resulting frontend/linker images are not invoked here. Their call protocols
need caller-set JSON limits or the linker's existing 16 MiB scratch profile,
which the ordinary compiler child intentionally does not provide.
"""
from hashlib import sha256
import json

from generate_compiler_module_v4 import HERE, REPO
from pathlib import Path
from tools.qualify_hia_selfhost import compile_stage, CHILD, CAPACITY, NATIVE_OBSERVER


def main():
    earlier = json.loads((HERE / 'native-compiler-experiment/experiment.json').read_text())
    compiler = Path(earlier['compiler_path'])
    compiler_sha = earlier['compiler']['B3']['image_sha256']
    if (earlier['status'] != 'SCRATCH_NATIVE_OBJECT_BYTE_AGREEMENT_PASS'
            or sha256(compiler.read_bytes()).hexdigest() != compiler_sha
            or earlier['runner_sha256'] != sha256(CHILD.read_bytes()).hexdigest()
            or CAPACITY != 1 << 20 or NATIVE_OBSERVER is not None):
        raise ValueError('unchanged ordinary experiment prerequisites required')
    output = HERE / 'native-transport-compile'
    output.mkdir()
    report = {'status': 'RUNNING', 'compiler_sha256': compiler_sha,
              'compiler_source_sha256': earlier['compiler_source_sha256'],
              'full_cold_qualification_passed': earlier['full_cold_qualification_passed'],
              'experiment_source_admitted_by_cold_contract': False,
              'existing_call_wall_timeout_seconds': 20,
              'compiler_capacity': CAPACITY, 'compiler_workspace': CAPACITY,
              'new_native_loader_or_ffi': False, 'output_images_invoked': False,
              'production_activated': False, 'stages': []}
    for name in ('compiler_module_v4_frontend', 'compiler_module_v4_linker'):
        source = (HERE / (name + '.hepta')).read_bytes()
        _image, receipt = compile_stage(output, name, compiler, source)
        if (source != (HERE / (name + '.hepta')).read_bytes()
                or receipt['input_sha256'] != earlier['source_inputs'][name + '.hepta']):
            raise ValueError('transport source differs from frozen experiment')
        report['stages'].append(receipt)
    report['status'] = 'SCRATCH_NATIVE_TRANSPORT_COMPILE_PASS'
    (output / 'experiment.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'status': report['status'], 'stages': [
        {'case': stage['case'], 'bytes': stage['produced_bytes'], 'sha256': stage['produced_sha256']}
        for stage in report['stages']]}, indent=2))


if __name__ == '__main__':
    main()
