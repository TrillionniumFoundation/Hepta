"""Prove pinned multi-input HIA builds before observing their sealed Linux mappings."""
import _ctypes
import argparse
import ctypes
from itertools import product
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from examples.hia_assembler.prove import (FLAGS, PIN, MAX_OBJECT_BYTES, digest, read, require,
                                          _explicit_selection, _inspect_executable, _run, _sealed_executable)
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_native_differential import _pin_native_artifact
from hepta.hia_safe_core import (ARTIFACT_OBLIGATIONS, SELFHOST_MULTI_U8_ARTIFACT_PROFILE,
                                 SafeCoreRejected, validate_safe_core_artifact)
from hepta.hia_safe_core_loaded import bind_loaded_safe_core_artifact, _loaded_checker_source_identity
from hepta.hia_safe_core_selfhost_elf import SELFHOST_MULTI_U8_LAYOUT, SELFHOST_SCALAR_LAYOUT

DEVICE_OBJECT = 'e8257ed268cdb067a4ba2b2ef21d8773efc581164320361478fc7303c60aecce'


def source(n):
    if n == 2:
        return read(HERE / 'sum.hepta')
    args = 'abcdefg'[:n]
    signature = ','.join(arg+':u8' for arg in args)
    lines = ['hia-asm.v2 hepta.hia.program.v8 cross_input', 'exports(combine)',
             f'fn combine({signature}) -> (u8) effects() entry(begin)', 'block begin(*)']
    previous = 'a'
    for index, arg in enumerate(args[1:]):
        # Interleave subtraction and addition to distinguish argument positions.
        op = 'add' if index % 2 == 0 else 'sub'
        lines.append(f'  x{index}:u8 = int.{op}.wrap({previous},{arg})')
        previous = f'x{index}'
    return ('\n'.join([*lines, f'  ret({previous})', 'end', ''])).encode('ascii')


def observe(obj, path, elf, proof, n):
    captured, _, fd = _pin_native_artifact(path)
    library = None
    try:
        require(captured == elf, 'sealed image mismatch')
        library = ctypes.CDLL(f'/proc/self/fd/{fd}', mode=os.RTLD_LOCAL | os.RTLD_NOW)
        function = library.combine
        function.argtypes, function.restype = [ctypes.c_uint64]*n, ctypes.c_uint64

        def binding():
            record = bind_loaded_safe_core_artifact(obj, elf, 'combine', fd, function,
                                                    artifact_layout=SELFHOST_MULTI_U8_LAYOUT)
            require(record['image_binding'] == proof['image_binding'] and
                    record['exact_live_executable_bytes_observed'] and record['exact_sealed_file_bytes_observed'],
                    'loaded binding differs from validated subject')
            return record

        initial = binding()
        count = 0
        for args in product(range(256) if n == 2 else (0, 1, 127, 128, 255), repeat=n):
            expected = (args[0] + sum(args[1::2]) - sum(args[2::2])) & 255
            for high in (0, 0xffffffffffffff00):
                actual = function(*(value | high for value in args))
                require(actual == expected, 'full RAX mismatch')
                count += 1
        require(binding() == initial, 'mapping changed')
        return dict(calls=count, before_after_equal=True, rx_sha256=initial['loaded_executable_sha256'],
                    rx_bytes=initial['loaded_executable_bytes'])
    finally:
        try:
            if library is not None:
                _ctypes.dlclose(library._handle)
        finally:
            os.close(fd)


def verify(assembler, phone):
    _explicit_selection()
    code = read(assembler)
    require(digest(code) == PIN, 'unrecognized assembler')
    _inspect_executable(code)
    ld = Path(shutil.which('ld') or '').resolve(strict=True)
    linker = digest(ld.read_bytes())
    version = subprocess.check_output([ld, '--version'], timeout=5).splitlines()[0].decode()
    require(version.startswith('GNU ld '), 'GNU ld required')
    snapshot = _loaded_checker_source_identity()
    rows = []
    for n in range(2, 7):
        with TemporaryDirectory() as directory:
            tmp = Path(directory)
            raw = source(n)
            core = assemble_program(raw)
            fd, _ = _sealed_executable(code)
            try:
                obj, receipt = _run(fd, raw, 30, tmp)
            finally:
                os.close(fd)
            require(0 < len(obj) <= MAX_OBJECT_BYTES and receipt['leader_reaped'] and
                    receipt['stdin_sha256'] == digest(raw) and receipt['stdout_sha256'] == digest(obj),
                    'unexpected assembler capture')
            if n == 2:
                require(digest(obj) == DEVICE_OBJECT, 'different cross-host object')
                if phone is not None:
                    observed = read(phone)
                    require(observed == obj, 'phone and Linux output differ')
                    obj = observed
            (tmp/'program.o').write_bytes(obj)
            path = tmp/'program.so'
            subprocess.run([ld, *FLAGS, 'program.o', '-o', path.name], cwd=tmp, check=True,
                           timeout=30, env={'PATH':'', 'LC_ALL':'C'}, stdin=subprocess.DEVNULL)
            elf = read(path)
            proof = validate_safe_core_artifact(core, obj, elf, query_directory=tmp/'queries',
                                                artifact_layout=SELFHOST_MULTI_U8_LAYOUT)
            result = proof['obligations']
            require(proof['ok'] and proof['complete'] and proof['profile'] == SELFHOST_MULTI_U8_ARTIFACT_PROFILE
                    and proof['subject']['u8_argument_count'] == n and
                    tuple((r['name'], r['result']) for r in result) == ARTIFACT_OBLIGATIONS and
                    all(digest((tmp/'queries'/r['query_file']).read_bytes()) == r['query_sha256'] for r in result)
                    and not proof['checker']['producer_reemission_used'], 'incomplete proof')
            try:
                validate_safe_core_artifact(core, obj, elf, artifact_layout=SELFHOST_SCALAR_LAYOUT)
            except SafeCoreRejected as exc:
                require('one pure u8 parameter' in str(exc), 'unrelated unary refusal')
            else:
                raise ValueError('unary profile widened')
            mismatch = assemble_program(raw.replace(b'int.add.wrap', b'int.sub.wrap', 1))
            try:
                validate_safe_core_artifact(mismatch, obj, elf, artifact_layout=SELFHOST_MULTI_U8_LAYOUT)
            except SafeCoreRejected as exc:
                require(exc.validation and exc.validation['status'] == 'refuted' and
                        exc.validation['obligations'][-1]['result'] == 'sat' and
                        (2 * exc.counterexample['abi_words'][1]) & 255, 'no real arithmetic counterexample')
            else:
                raise ValueError('different source certified')
            live = observe(obj, path, elf, proof, n)
            require(path.read_bytes() == elf and (tmp/'program.o').read_bytes() == obj, 'files changed')
            rows.append(dict(source=digest(raw), subject=proof['subject'], model=proof['model_counts'],
                             queries=[dict(name=r['name'], result=r['result'], sha256=r['query_sha256'])
                                      for r in result], live=live, unary_refused=True, subtraction_refuted=True))
    require(read(assembler) == code and digest(ld.read_bytes()) == linker and snapshot == _loaded_checker_source_identity(),
            'tool identity changed')
    return dict(schema='hia.experimental.loaded-multi-u8.v1', driver=digest(Path(__file__).read_bytes()),
                assembler=PIN, layout=SELFHOST_MULTI_U8_LAYOUT, profile=proof['profile'],
                linker=dict(version=version, sha256=linker, flags=FLAGS), loaded_checker=snapshot,
                checker=proof['checker'], compared_device_copy=phone is not None, rows=rows,
                calls=sum(row['live']['calls'] for row in rows), production_adopted=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('assembler', type=Path)
    parser.add_argument('--device-object', type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.assembler, args.device_object), indent=2, sort_keys=True))
