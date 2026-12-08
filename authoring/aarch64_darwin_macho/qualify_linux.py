"""Qualify a complete current HIA Mach-O owner against the original 41 cases.

The independent reference spells the installed Apple SDK structures. Neither
the unavailable f901 HIA source nor its compiled object is used to construct a
current image. The original case inputs and full expected buffers are retained
as an additional comparison, with their original bounds and refusal results.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tarfile
import time

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools.qualify_hia_selfhost import compile_stage
from hepta.hia_agent_assembly import render_assembly
from authoring.aarch64_darwin_macho.generate import document

ORIGINAL_ARCHIVE_SHA256 = 'cc2add448fbf7ffa23e0fa929f04997e76d7a8e677c1e756998d305718fc18f1'
B3_SHA256 = '0cd520f5960a879313d4f93c760b00db5ca73988d41b30b1cc4ee8c66014dad2'
CROSS_SHA256 = 'fe563310476dafc65bf9bd878e76568186ad5cd988651ddd6d2d1724da9a11ed'
MAGIC = 3544406854488639816


def pin(path):
    raw = path.read_bytes()
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def reference(raw, capacity):
    failure = bytes([0xa5]) * capacity
    if not 32 <= len(raw) <= 4194096:
        return 0xffffffff, failure
    magic, size, entry, profile = struct.unpack_from('<4Q', raw)
    if magic != MAGIC or not 0 < size <= 4194064 or size % 4 or entry != 0 or profile != 1:
        return 0xffffffff, failure
    if len(raw) != 32 + size:
        return 0xffffffff, failure
    aligned = (size + 7) & ~7
    needed = aligned + 240
    if capacity < needed:
        return 0xfffffffe, failure
    body = struct.pack('<8I', 0xfeedfacf, 0x0100000c, 0, 1, 2, 176, 0, 0)
    body += struct.pack('<II16sQQQQiiII', 25, 152, b'', 0, size, 208, size, 7, 7, 1, 0)
    body += struct.pack('<16s16sQQ8I', b'__text', b'__TEXT', 0, size, 208, 4,
                        0, 0, 0x80000400, 0, 0, 0)
    body += struct.pack('<6I', 2, 24, 208 + aligned, 1, 224 + aligned, 16)
    assert len(body) == 208
    body += raw[32:] + bytes(aligned - size)
    body += struct.pack('<IBBHQ', 1, 15, 1, 0, 0)
    body += b'\0_hia_entry\0' + bytes(4)
    assert len(body) == needed
    return needed, body + failure[needed:]


def run(argv, *, cwd, timeout):
    result = subprocess.run([str(x) for x in argv], cwd=cwd, capture_output=True, timeout=timeout)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--compiler', required=True, type=Path)
    parser.add_argument('--cross-compiler', required=True, type=Path)
    parser.add_argument('--original-archive', required=True, type=Path)
    args = parser.parse_args()
    assert sys.platform == 'linux'
    assert pin(args.compiler)['sha256'] == B3_SHA256
    assert pin(args.cross_compiler)['sha256'] == CROSS_SHA256
    assert pin(args.original_archive) == {'bytes': 80284, 'sha256': ORIGINAL_ARCHIVE_SHA256}
    assert shutil.disk_usage(args.output.parent).free > 1 << 30
    os.umask(0o022)
    output = args.output.resolve(); output.mkdir()
    temporary = output / 'tmp'; temporary.mkdir(mode=0o700)
    os.environ['TMPDIR'] = str(temporary)
    assert shutil.disk_usage(temporary).free > 1 << 30
    started = time.monotonic()
    def identity():
        def git(*values):
            return subprocess.check_output(['/usr/bin/git', '--no-replace-objects', '-C', str(ROOT), *values],
                                           env={**os.environ, 'GIT_NO_LAZY_FETCH': '1'}, text=True, timeout=30).strip()
        return {'head': git('rev-parse', 'HEAD'), 'tree': git('rev-parse', 'HEAD^{tree}'),
                'tracked_status': git('status', '--porcelain', '--untracked-files=no')}
    source_before = identity()
    assert source_before['tracked_status'] == ''
    source_paths = ['examples/hia_bootstrap/darwin_macho_current.hepta',
                    *('authoring/aarch64_darwin_macho/' + name for name in
                      ('generate.py', 'author.json', 'darwin_observer.c', 'linux_observer.c',
                       'qualify_linux.py', 'qualify_darwin_original.py',
                       'observer_relation.json', 'origin.json', 'SDK_HEADERS.json'))]
    source_pins = {name: pin(ROOT / name) for name in source_paths}
    source = ROOT / 'examples/hia_bootstrap/darwin_macho_current.hepta'
    assert source.read_bytes() == render_assembly(document()).encode()
    original = output / 'retained-corpus-reference'; original.mkdir()
    with tarfile.open(args.original_archive, 'r:gz') as archive:
        members = archive.getmembers()
        assert len(members) == len({item.name for item in members})
        assert sum(item.size for item in members) <= 64 << 20
        for item in members:
            assert item.isfile() and Path(item.name).name == item.name
            assert 0 <= item.size <= 4 << 20
            raw = archive.extractfile(item).read()
            assert len(raw) == item.size
            (original / item.name).write_bytes(raw)
    manifest = json.loads((original / 'corpus.json').read_bytes())
    assert manifest['schema'] == 'hepta.hia.aarch64-macho-corpus.v1'
    cases = manifest['cases']; assert len(cases) == len({row['name'] for row in cases}) == 41
    assert pin(ROOT / 'authoring/aarch64_darwin_macho/darwin_observer.c') == manifest['observer']
    assert pin(ROOT / 'authoring/aarch64_darwin_macho/qualify_darwin_original.py') == {
        'bytes': 7190, 'sha256': '5eb2d1be93eb19a172566a017d3a41ddb488c205ad7986b70dffa520be5034c6'}
    for case in cases:
        raw = (original / case['input']).read_bytes()
        expected = (original / case['expected']).read_bytes()
        assert sha256(raw).hexdigest() == case['input_sha256']
        assert sha256(expected).hexdigest() == case['expected_sha256']
        code, full = reference(raw, case['capacity'])
        assert code == case['expected_return'] and full == expected, case['name']
    xdir = output / 'x86'; xdir.mkdir()
    adir = output / 'arm64'; adir.mkdir()
    ximage, xreceipt = compile_stage(xdir, 'macho', args.compiler, source.read_bytes())
    aimage, areceipt = compile_stage(adir, 'macho', args.cross_compiler, source.read_bytes())
    for label, receipt in (('x86', xreceipt), ('arm64', areceipt)):
        assert receipt['forbidden_compiler_modules_loaded'] == []
        (output / (label + '-compile-receipt.json')).write_text(json.dumps(receipt, indent=2, sort_keys=True) + '\n')
    assembly = output / 'current-owner.S'
    assembly.write_text('.section .text\n.globl hia_entry\n.type hia_entry,@function\n'
                        'hia_entry:\n.incbin "' + str(ximage) + '"\n'
                        '.size hia_entry,.-hia_entry\n.section .note.GNU-stack,"",@progbits\n')
    obj = output / 'current-owner.o'
    assemble = run(['/usr/bin/as', '--64', assembly, '-o', obj], cwd=ROOT, timeout=30)
    (output / 'assemble.stdout').write_bytes(assemble.stdout)
    (output / 'assemble.stderr').write_bytes(assemble.stderr)
    assert assemble.returncode == 0 and not assemble.stderr
    observer = output / 'linux-hia-observer'
    command = ['/usr/bin/cc', '-std=c11', '-D_POSIX_C_SOURCE=200809L', '-O2', '-Wall', '-Wextra', '-Werror',
               ROOT / 'authoring/aarch64_darwin_macho/linux_observer.c', obj, '-o', observer]
    link = run(command, cwd=ROOT, timeout=30)
    (output / 'link.stdout').write_bytes(link.stdout); (output / 'link.stderr').write_bytes(link.stderr)
    assert link.returncode == 0 and not link.stderr, link.stderr
    observer_pin = pin(observer)
    rows = []
    for case in cases:
        folder = output / case['name']; folder.mkdir()
        destination = folder / 'output.bin'
        at = time.monotonic()
        result = run([observer, original / case['input'], destination, case['capacity'],
                      case['workspace_size']], cwd=ROOT, timeout=20)
        (folder / 'stdout').write_bytes(result.stdout); (folder / 'stderr').write_bytes(result.stderr)
        assert result.returncode == 0 and not result.stderr, (case['name'], result.stderr)
        receipt = json.loads(result.stdout)
        assert receipt['return_u64'] == case['expected_return'], (case['name'], receipt)
        assert receipt['source_unchanged'] and receipt['workspace_unchanged'] and receipt['boundary_canaries_unchanged']
        assert receipt['cpu_seconds'] == 10 and receipt['descriptors'] == 32
        assert receipt['file_bytes'] == 16 << 20 and receipt['core_bytes'] == 0
        assert receipt['linux_address_limit_bytes'] == 256 << 20 and receipt['stack_bytes'] == 8 << 20
        assert receipt['dumpable'] == 0
        assert destination.read_bytes() == (original / case['expected']).read_bytes(), case['name']
        rows.append({'name': case['name'], 'elapsed_seconds': time.monotonic() - at,
                     'complete_output': pin(destination), 'receipt': receipt})
    refusal_rows = []
    for name, capacity, workspace in (('negative', '-1', '0'), ('leading-zero', '00', '0'),
                                     ('output-limit', '4194305', '0'),
                                     ('workspace-limit', '512', '1048577')):
        destination = output / (name + '.must-not-exist')
        result = run([observer, original / 'valid-4.input', destination, capacity, workspace],
                     cwd=ROOT, timeout=20)
        assert result.returncode == 2 and not destination.exists(), name
        (output / (name + '.stderr')).write_bytes(result.stderr)
        refusal_rows.append(name)
    frame = struct.pack('<4Q', MAGIC, aimage.stat().st_size, 0, 1) + aimage.read_bytes()
    frame_path = output / 'current-arm64-image.input'; frame_path.write_bytes(frame)
    capacity = ((aimage.stat().st_size + 7) & ~7) + 240
    macho_object = output / 'macho-owner.o'
    built = run([observer, frame_path, macho_object, capacity, 0], cwd=ROOT, timeout=20)
    (output / 'current-arm64-pack.stdout').write_bytes(built.stdout)
    (output / 'current-arm64-pack.stderr').write_bytes(built.stderr)
    assert built.returncode == 0 and not built.stderr
    code, expected = reference(frame, capacity)
    assert json.loads(built.stdout)['return_u64'] == code
    assert macho_object.read_bytes() == expected
    assert pin(observer) == observer_pin
    packaged = output / 'darwin-inputs'; packaged.mkdir()
    for case in cases:
        for key in ('input', 'expected'):
            (packaged / case[key]).write_bytes((original / case[key]).read_bytes())
    (packaged / 'macho-owner.o').write_bytes(macho_object.read_bytes())
    (packaged / 'darwin_observer.c').write_bytes((ROOT / 'authoring/aarch64_darwin_macho/darwin_observer.c').read_bytes())
    (packaged / 'SDK_HEADERS.json').write_bytes((original / 'SDK_HEADERS.json').read_bytes())
    new_manifest = dict(manifest, source=pin(source), aarch64_image=pin(aimage), object=pin(macho_object))
    new_manifest['current_owner'] = {'source': str(source.relative_to(ROOT)), 'unavailable_f901_hia_owner_or_image_used': False,
        'independent_sdk_layout_and_original_41_full_buffers_compared': True}
    (packaged / 'corpus.json').write_text(json.dumps(new_manifest, indent=2, sort_keys=True) + '\n')
    tar_path = output / 'current-darwin-inputs.tar.gz'
    with tarfile.open(tar_path, 'w:gz') as archive:
        for path in sorted(packaged.iterdir()):
            archive.add(path, arcname=path.name, recursive=False)
    assert identity() == source_before
    assert {name: pin(ROOT / name) for name in source_paths} == source_pins
    report = {'schema': 'hepta.hia.current-macho-linux-component.v1', 'status': 'PASS',
        'source_identity': source_before, 'complete_current_source_inputs': source_pins,
        'source': pin(source), 'current_author': pin(ROOT / 'authoring/aarch64_darwin_macho/generate.py'),
        'x86_compiler': pin(args.compiler), 'aarch64_cross_compiler': pin(args.cross_compiler),
        'x86_image': pin(ximage), 'aarch64_image': pin(aimage), 'macho_object': pin(macho_object),
        'linux_observer_source': pin(ROOT / 'authoring/aarch64_darwin_macho/linux_observer.c'),
        'original_darwin_observer_source': pin(ROOT / 'authoring/aarch64_darwin_macho/darwin_observer.c'),
        'original_corpus': pin(args.original_archive), 'darwin_archive': pin(tar_path),
        'linux_observer': observer_pin, 'link_command': [str(x) for x in command],
        'complete_buffer_cases': rows, 'observer_refusals': refusal_rows,
        'source_implementation_complete': True, 'unavailable_f901_hia_owner_or_image_used': False,
        'original_20_second_call_limits_preserved': True, 'elapsed_seconds': time.monotonic() - started,
        'darwin_native_qualified': False, 'native_compiler_fixed_point_qualified': False,
        'whole_delivery_qualified': False}
    (output / 'QUALIFICATION.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'status': 'PASS', 'cases': len(rows), 'refusals': len(refusal_rows),
        'report': pin(output / 'QUALIFICATION.json'), 'darwin_archive': pin(tar_path),
        'elapsed_seconds': report['elapsed_seconds']}))

if __name__ == '__main__':
    main()
