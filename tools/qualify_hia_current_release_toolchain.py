"""Construct current compiler, source builders and kits as native components.

This development entry keeps the original B0/ABI child and source-builder
transport.  It does not call, bypass, replace or satisfy admit_cold_build.
All release, installed-delivery and retirement acceptance remains separate.
"""
from __future__ import annotations

import argparse
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import platform
import struct
import subprocess
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_current_compiler_source_successor as relation
from tools import qualify_hia_selfhost as original
from tools import build_hia_source_build as builder
from tools.qualify_hia_selfhost_cli import inspect_executable

SELF = 'tools/qualify_hia_current_release_toolchain.py'
BOOT = 'examples/hia_bootstrap/'
SOURCE_NAMES = tuple(BOOT + name + '.hepta' for name in (
    'selfhost', 'source_build_policy', 'source_build_packer', 'source_release_kit',
    'source_native_filter_pack', 'native_filter_packer', 'native_controller_filter_packer'))
SCHEMA = 'hepta.hia.current-release-toolchain-construction.v1'


def pin(raw):
    return relation.pin(raw)


def save(path, value):
    raw = (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()
    temporary = path.with_suffix(path.suffix + '.pending')
    temporary.write_bytes(raw)
    temporary.replace(path)


def git_blob(root, commit, name):
    env = dict(os.environ, GIT_NO_REPLACE_OBJECTS='1', GIT_NO_LAZY_FETCH='1')
    selector = commit + ':' + name
    raw = subprocess.run(['git', '--no-replace-objects', '-C', str(root), 'cat-file', 'blob', selector],
                         env=env, check=True, capture_output=True, timeout=30).stdout
    oid = subprocess.run(['git', '--no-replace-objects', '-C', str(root), 'rev-parse', selector],
                         env=env, check=True, capture_output=True, timeout=30).stdout.decode().strip()
    relation.require(sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() == oid,
                     'actual retained Git blob identity differs')
    return raw, oid


def kit_objects(raw):
    """Check each real ELF call target against the native HIAKIMG1 footer."""
    relation.require(len(raw) > 240 and raw[:4] == b'\x7fELF', 'complete native kit required')
    extent, one, two, three, a, b, c, magic = struct.unpack_from('<7Q8s', raw, len(raw) - 64)
    sizes, sites = (one, two, three), (a, b, c)
    prefix = extent - sum(sizes)
    relation.require(magic == b'HIAKIMG1' and extent == len(raw) - 64 and prefix >= 176
                     and struct.unpack_from('<2Q', raw, 96) == (extent, extent)
                     and len(set(sites)) == 3 and all(0 < n <= 1 << 20 for n in sizes),
                     'native kit framing differs')
    images, at = [], prefix
    for size, site in zip(sizes, sites, strict=True):
        relation.require(176 < site <= prefix - 4 and raw[site - 1] == 0xe8
                         and site + 4 + struct.unpack_from('<i', raw, site)[0] == at,
                         'native kit call target differs')
        images.append(raw[at:at + size])
        at += size
    relation.require(at == extent, 'native kit complete section extent differs')
    return images


def construct(output):
    if not __debug__:
        raise ValueError('component construction requires enabled assertions')
    relation.require(platform.python_implementation() == 'CPython' and sys.platform == 'linux'
                     and platform.machine().lower() in ('x86_64', 'amd64'),
                     'original component profile requires CPython on Linux x86-64')
    output = Path(output).absolute()
    relation.require(not output.is_relative_to(ROOT), 'evidence must be outside the source tree')
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    captured = {name: (ROOT / name).read_bytes() for name in SOURCE_NAMES}
    current = relation.checked_current_source(captured[relation.SOURCE])
    previous, previous_blob = git_blob(ROOT, relation.PREVIOUS_HEAD, relation.SOURCE)
    observed_current, current_blob = git_blob(ROOT, relation.CURRENT_HEAD, relation.SOURCE)
    relation.require(previous == relation.source_predecessor(current) and observed_current == current,
                     'complete compiler source endpoints differ from their actual Git blobs')
    # Import every B0 compiler module before taking the execution-source capture.
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_native import emit_program_machine, compile_program_machine
    del assemble_program, emit_program_machine, compile_program_machine
    loaded = {}
    for name, module in tuple(sys.modules.items()):
        filename = getattr(module, '__file__', None)
        if filename is not None:
            path = Path(filename).resolve()
            if path.is_relative_to(ROOT) and path.is_file():
                loaded[path.relative_to(ROOT).as_posix()] = path.read_bytes()
    loaded[SELF] = (ROOT / SELF).read_bytes()
    all_inputs = dict(loaded, **captured)
    for name in ('docs/HIA_NATIVE_BORROWED_U64_RELEASE_BINDING_V1.json',
                 original.CONTRACT_PATH, 'tools/hia_selfhost_child.py'):
        all_inputs[name] = (ROOT / name).read_bytes()
    report = {
        'schema': SCHEMA, 'passed': False,
        'scope': 'NATIVE_COMPONENT_SOURCE_BUILDER_AND_KITS',
        'whole_cold_qualified': False, 'whole_release_qualified': False,
        'whole_native_delivery_qualified': False, 'whole_program_retirement': False,
        'ordinary_cold_admission_called_or_replaced': False,
        'source_pins': {name: pin(raw) for name, raw in captured.items()},
        'execution_source_pins': {name: pin(raw) for name, raw in loaded.items()},
        'git_source_endpoints': {
            'previous': {'commit': relation.PREVIOUS_HEAD, 'blob': previous_blob, **pin(previous)},
            'current': {'commit': relation.CURRENT_HEAD, 'blob': current_blob, **pin(current)}},
        'python': sys.version, 'python_executable': pin(Path(sys.executable).resolve().read_bytes()),
        'generations': [], 'abi_calls': [], 'native_calls': [], 'constructions': {},
    }
    started = time.monotonic_ns()

    def unchanged():
        relation.require(all((ROOT / name).read_bytes() == raw for name, raw in all_inputs.items()),
                         'actual component source inputs changed')

    def progress():
        report['elapsed_ns'] = time.monotonic_ns() - started
        save(output / 'report.json', report)

    def keep(name, raw):
        path = output / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        relation.require(path.read_bytes() == raw, 'component byte readback differs')
        return path

    def native(label, executable, operation, wire):
        directory = output / 'native' / label
        directory.mkdir(parents=True, exist_ok=False)
        keep('native/' + label + '/image.bin', executable)
        keep('native/' + label + '/stdin.bin', wire)
        before = time.monotonic_ns()
        run = builder._run_captured(executable, operation, wire, directory)
        keep('native/' + label + '/stdout.bin', run.stdout)
        keep('native/' + label + '/stderr.bin', run.stderr)
        row = {'label': label, 'image': pin(executable), 'operation': operation,
               'input': pin(wire), 'stdout': pin(run.stdout), 'stderr': pin(run.stderr),
               'returncode': run.returncode, 'elapsed_ns': time.monotonic_ns() - before,
               'sealed_memfd': True, 'environment': {'PATH': ''}, 'timeout_seconds': 120}
        report['native_calls'].append(row)
        save(directory / 'call.json', row)
        unchanged()
        progress()
        relation.require(run.returncode == 0 and run.stderr == b'', 'actual native command failed: ' + label)
        return run.stdout

    def compile_one(directory, label, compiler, source, *, fmt='flat-x86-64', fill=0):
        path, receipt = original.compile_stage(directory, label, compiler, source,
                                             image_format=fmt, workspace_fill=fill)
        produced = path.read_bytes()
        builder._check_compile_receipt(receipt, compiler=compiler.read_bytes(), source=source, produced=produced)
        report['abi_calls'].append({'label': label, 'receipt': receipt, 'output': pin(produced)})
        unchanged()
        progress()
        return path, produced

    def toolchain(label, compiler_path, source):
        directory = output / label
        directory.mkdir()
        compiler = compiler_path.read_bytes()
        policy_path, policy = compile_one(directory, label + '-policy', compiler_path, captured[BOOT + 'source_build_policy.hepta'])
        packer_path, packer = compile_one(directory, label + '-packer', compiler_path, captured[BOOT + 'source_build_packer.hepta'])
        frame = struct.pack('<4Q', builder.PACK_MAGIC, len(policy), len(compiler), len(packer)) + policy + compiler + packer
        receipt, output_bytes = original.invoke(directory, label + '-pack', packer_path, frame)
        executable = builder._check_pack_output(receipt, output_bytes, artifact=packer, source=frame)
        report['abi_calls'].append({'label': label + '-pack', 'receipt': receipt, 'output': pin(executable)})
        inspect_executable(executable)
        keep(label + '/hia-source-build', executable)
        unchanged()
        progress()
        relation.require(native(label + '/compiler-rebuild', executable, 'compile', source) == compiler,
                         'actual builder does not reproduce its exact compiler')
        selected = {'source_build_policy.hepta': captured[BOOT + 'source_build_policy.hepta'],
                    'selfhost.hepta': source,
                    'source_build_packer.hepta': captured[BOOT + 'source_build_packer.hepta']}
        images = dict(zip(builder.ROLE_NAMES, (policy, compiler, packer), strict=True))
        wire = builder._source_bundle(list(selected.values()))
        before_kit = None
        for generation in (1, 2):
            kit = native(label + '/self-build-' + str(generation), executable, 'build', wire)
            relation.require(builder._compiled_sources(kit, selected) == images,
                             'source builder self-rebuild section identity differs')
            relation.require(before_kit is None or before_kit == kit, 'source builder generation bytes differ')
            relation.require(native(label + '/self-pack-' + str(generation), executable, 'pack', kit) == executable,
                             'source builder self-repack bytes differ')
            before_kit = kit
        composer_sources = dict(selected)
        composer_sources['source_build_policy.hepta'] = captured[BOOT + 'source_release_kit.hepta']
        compiled = native(label + '/composer-sources', executable, 'sources', builder._named_source_request(composer_sources))
        composer_images = builder._compiled_sources(compiled, composer_sources)
        relation.require(composer_images['selfhost.hepta'] == compiler, 'kit composer compiler differs')
        composer = native(label + '/composer-pack', executable, 'pack', compiled)
        inspect_executable(composer)
        result = {'builder': pin(executable), 'sourcekit': pin(before_kit),
                  'compiler': pin(compiler), 'compiler_source': pin(source),
                  'composer': {'image': pin(composer), 'images': {name: pin(raw) for name, raw in composer_images.items()}},
                  'kits': {}, 'two_native_self_rebuilds_equal': True}
        kit_bytes = {}
        for kind, name in (('small', 'native_filter_packer'), ('wide', 'native_controller_filter_packer')):
            selected = {'source_build_policy.hepta': captured[BOOT + 'source_native_filter_pack.hepta'],
                        'selfhost.hepta': source,
                        'source_build_packer.hepta': captured[BOOT + name + '.hepta']}
            compiled = native(label + '/' + kind + '-sources', executable, 'sources', builder._named_source_request(selected))
            images = builder._compiled_sources(compiled, selected)
            relation.require(images['selfhost.hepta'] == compiler, 'filter kit compiler differs')
            direct = native(label + '/' + kind + '-direct-pack', executable, 'pack', compiled)
            inspect_executable(direct)
            wire = builder._named_source_request(selected, tag=b'HIAKOBJ1')
            first = native(label + '/' + kind + '-object-first', composer, 'build', wire)
            second = native(label + '/' + kind + '-object-second', composer, 'build', wire)
            relation.require(first == second and first[:-64] == direct,
                             'native filter body/object view reconstruction differs')
            relation.require(kit_objects(first) == list(images.values()), 'native kit physical sections differ')
            keep(label + '/' + kind + '.kit', first)
            kit_bytes[kind] = first
            result['kits'][kind] = {'body': pin(direct), 'object_view': pin(first),
                                    'footer': pin(first[-64:]), 'footer_hex': first[-64:].hex(),
                                    'images': {name: pin(raw) for name, raw in images.items()},
                                    'two_actual_object_builds_identical': True,
                                    'direct_body_equals_object_view_body': True,
                                    'all_three_sections_equal_separate_native_compilation': True}
        report['constructions'][label] = result
        progress()
        return executable, kit_bytes

    progress()
    try:
        generations = output / 'generations'
        generations.mkdir()
        compiler, seed = original.build_seed(generations, current)
        report['seed'] = seed
        unchanged()
        progress()
        for label in ('B1', 'B2', 'B3'):
            compiler, raw = compile_one(generations, label, compiler, current,
                                        fmt='seed-shared' if label == 'B1' else 'flat-x86-64',
                                        fill=0x5a if label == 'B3' else 0)
            relation.require(pin(raw) == relation.CURRENT_COMPILER, 'current native compiler generation differs')
            report['generations'].append({'label': label, **pin(raw)})
            progress()
            print(json.dumps({'generation': label, **pin(raw)}), flush=True)
        old_compiler, raw = compile_one(generations, 'previous-source-under-current-compiler', compiler, previous)
        relation.require(pin(raw) == relation.PREVIOUS_COMPILER, 'complete old compiler reconstruction differs')
        old_builder, old_kits = toolchain('previous', old_compiler, previous)
        first_builder, first_kits = toolchain('current-first', compiler, current)
        second_builder, second_kits = toolchain('current-second', compiler, current)
        relation.require(first_builder == second_builder and first_kits == second_kits,
                         'independent complete current toolchain constructions differ')
        previous_profile = json.loads(all_inputs['docs/HIA_NATIVE_BORROWED_U64_RELEASE_BINDING_V1.json'])
        relation.require(pin(old_builder) == previous_profile['current_builder'], 'complete historical builder is not reproduced')
        for kind, raw in old_kits.items():
            relation.require(pin(raw) == previous_profile['current_toolchain'][kind + '_raw']
                             and pin(raw[:-64]) == previous_profile['current_toolchain'][kind + '_body']
                             and raw[-64:].hex() == previous_profile['current_toolchain'][kind + '_footer'],
                             'complete historical native kit is not reproduced')
        unchanged()
        relation.require(len(report['generations']) == 3 and len(report['abi_calls']) == 13
                         and len(report['native_calls']) == 45, 'complete original construction call inventory differs')
        report.update(passed=True, source_inputs_unchanged=True,
                      previous_complete_toolchain_reproduced=True,
                      two_complete_current_constructions_identical=True)
        progress()
        print(json.dumps({'passed': True, 'scope': report['scope'], 'abi_calls': 13,
                          'native_calls': 45, 'builder': pin(first_builder),
                          'elapsed_ns': report['elapsed_ns']}), flush=True)
        return report
    except BaseException as error:
        report.update(error=repr(error), traceback=traceback.format_exc())
        progress()
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    construct(parser.parse_args().output)
