"""Rebuild original and modified successors directly with separately selected standalone HIA tools."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parent)]
from audit import builder, pin, need, read, digest, OUTPUTS, SOURCE_PATHS, PACKER, PROGRAM, verify_frame
from hepta.hia_program_selfhost import _sealed_executable
from tools.hia_keyword_compiler_admission import KeywordCompilerAdmission
from tools.qualify_hia_selfhost import invoke
from tools.qualify_hia_selfhost_cli import inspect_executable


def main(work):
    folder = work / 'successors'
    folder.mkdir(mode=0o700)
    cold = work / 'cold1.json'
    qualification = work / 'keyword.json'
    selected = work / 'selected-flat/B1-bundle.image.bin'
    admission = KeywordCompilerAdmission(selected, cold, qualification)
    outer = read(qualification)
    nested = read(Path(outer['nested_report_path']))
    need(outer['status'] == 'KEYWORD_MODULE_QUALIFICATION_PASS' and all(outer['checks'].values())
         and nested['status'] == 'KEYWORD_MODULE_SELFHOST_PASS' and all(nested['checks'].values()), 'qualification')
    original = {name: Path(path).read_bytes() for name, path in SOURCE_PATHS.items()}
    modified = {**original, 'semantic': (qualification.with_suffix('.evidence') / 'modified-selfhost.hepta').read_bytes()}
    need(original['semantic'] != modified['semantic'], 'unchanged source control')
    exe = work / 'selected-elf-executable/hia-keyword-compile.elf'
    first = exe.read_bytes()
    command_count = 0
    results = {}

    def run(image, data, *, args=(), status=0):
        nonlocal command_count
        fd, seals = _sealed_executable(image)
        try:
            result = subprocess.run(['/proc/self/fd/'+str(fd), *args], input=data, cwd=folder, capture_output=True,
                                    pass_fds=(fd,), env={'PATH': ''}, timeout=20)
        finally:
            os.close(fd)
        command_count += 1
        need(seals & 15 == 15 and result.returncode == status and not result.stderr
             and (0 < len(result.stdout) <= 1 << 20 if not status else not result.stdout), 'sealed delivery call')
        return result.stdout

    for family, sources in (('original', original), ('modified', modified)):
        current = first
        generations = nested[family + '_generations']
        need(len(generations) == 3, 'qualification generation count')
        for i, row in enumerate(generations, 1):
            if family == 'original' and i == 1:
                need(selected.read_bytes() == Path(row['bundle']['path']).read_bytes(), 'initial identity')
                continue
            label = ('E' if family == 'original' else 'M') + str(i)
            components = {name: run(current, src) for name, src in sources.items()}
            for key, raw in components.items():
                item = row['components'][key]
                need(item['source_sha256'] == digest(sources[key]) and item['sha256'] == digest(raw)
                     and raw == Path(item['path']).read_bytes(), 'qualification component ' + label)
            framer = run(current, Path(PROGRAM).read_bytes())
            packer = run(current, Path(PACKER).read_bytes())
            inspect_executable(framer)
            inspect_executable(packer)
            initial, semantic = components['initializer'], components['semantic']
            products = {}
            for profile, (tag, path, identity) in OUTPUTS.items():
                wire = run(framer, bytes([tag]) + len(initial).to_bytes(8, 'little') + initial + semantic)
                verify_frame(wire, profile, initial, semantic)
                raw = run(packer, wire)
                if not tag:
                    builder.inspect_bundle(raw, initial, semantic)
                    need(raw == Path(row['bundle']['path']).read_bytes() and digest(raw) == row['bundle']['sha256'],
                         'flat successor ' + label)
                else:
                    builder.inspect_delivery(profile, raw, products['flat'])
                if family == 'original':
                    need(digest(raw) == identity and raw == (work / ('selected-' + profile) / path).read_bytes(),
                         'release successor ' + label)
                products[profile] = raw
                (folder / (label + '-' + path)).write_bytes(raw)
            results[label] = {key: digest(value) for key, value in products.items()}
            current = products['elf-executable']
    for name in OUTPUTS:
        need(results['E2'][name] == results['E3'][name] != results['M3'][name] == results['M2'][name]
             and results['M1'][name] != results['M2'][name], 'modified source causality')
    for data, status, args in ((b'', 2, ()), (b'bad', 2, ()), (b'\xff', 2, ()),
                               (b'', 64, ('unexpected',)), (b' ' * ((1 << 20)+1), 3, ())):
        run(first, data, args=args, status=status)

    # Exercise the independently delivered relocatable object, outside the build path.
    linked = folder / 'keyword.so'
    obj = work / 'selected-elf-object/hia-keyword-compile.o'
    linker = shutil.which('ld')
    need(linker is not None, 'GNU ld required')
    child = subprocess.run([linker, '-m', 'elf_x86_64', '-shared', '-z', 'defs', '-z', 'noexecstack',
                            '-z', 'relro', '-z', 'now', '--build-id=none', str(obj), '-o', str(linked)],
                           capture_output=True, timeout=20)
    need(child.returncode == 0, 'object link')
    observed = {}
    for name, source in original.items():
        report, raw = invoke(folder, 'linked-' + name, linked, source, image_format='linked-selfhost',
                             capacity=1 << 20)
        image = raw[:report['core_u32']]
        need(report['status'] == 'returned' and report['abi_status'] == 0 and report['source_unchanged']
             and image == (selected.parent / ('B1-' + name + '.image.bin')).read_bytes(), 'linked component')
        observed[name] = digest(image)
    admission.check()
    print(json.dumps({'schema': 'hepta.hia.native-keyword-successors.v1', 'status': 'PASS',
                      'qualification_sha256': pin(qualification), 'qualification_checks': len(nested['checks']),
                      'nested_qualification_sha256': outer['nested_report_sha256'],
                      'delivery_calls': command_count, 'successors': results, 'linked_components': observed,
                      'selected_bundle': pin(selected), 'linked_image': pin(linked), 'production_activated': False},
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
