"""Build the native tools consumed by the nineteen-role controller installer.

By default the HIA compiler is bootstrapped explicitly with B0 -> B1/B2.
Selecting a cold compiler and a v3 source builder together uses a freshly
emitted HIA observer for both generations, all components and packers. Actual
payload compilation and ELF packing are HIA operations. Each source, compiler
receipt and output is retained, with the unchanged functional compiler limits.
This component builder grants no complete cold-chain or production qualification.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import importlib
import json
import os
from pathlib import Path
import struct
import sys
import time
import traceback
ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def capture(path):
    before = path.lstat()
    require(path.is_file() and not path.is_symlink() and before.st_nlink == 1,
            'expected one regular file: ' + str(path))
    raw = path.read_bytes()
    after = path.lstat()
    keys = ('st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_size', 'st_mtime_ns', 'st_ctime_ns')
    identity = tuple(getattr(before, k) for k in keys)
    require(identity == tuple(getattr(after, k) for k in keys) and len(raw) == before.st_size,
            'file changed during capture: ' + str(path))
    return raw, identity

def build(output: Path, *, compiler=None, cold_report=None,
          source_builder_manifest=None, source_builder_manifest_sha256=None):
    selected = (compiler, cold_report, source_builder_manifest, source_builder_manifest_sha256)
    if all(value is None for value in selected):
        return _build(output)
    if any(value is None for value in selected):
        raise ValueError('native controller construction needs compiler, cold report, v3 manifest and SHA256')
    from tools.hia_controller_tools_native_build import ControllerBuild
    native = ControllerBuild(*selected, capture)
    output.mkdir(mode=0o700)
    try:
        return _build(output, native)
    except BaseException as exc:
        with (output / 'FAILURE.json').open('x') as stream:
            json.dump({'complete': False, 'phase': native.phase, 'type': type(exc).__name__,
                       'message': str(exc), 'traceback': traceback.format_exc()}, stream, indent=2)
            stream.write('\n')
        raise


def _build(output, native=None):
    started = time.monotonic()
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    from tools.build_hia_agent_batch_commit import adapter_layout
    from tools.hia_native_adapter_binding import bind_adapter, elf_header, read_adapter_binding, verify_adapter
    from tools.hia_controller_source_compat import document as packer_document
    from tools.hia_selfhost_limits import MAX_FUNCTIONS, MAX_BLOCKS, MAX_INSTRUCTIONS
    from tools.qualify_hia_selfhost import build_seed, compile_stage, invoke
    from tools.qualify_hia_selfhost_cli import inspect_executable
    from tools.generate_hia_artifact_publication import document
    process_author = importlib.import_module('tools.generate_hia_subprocess')
    release_author = importlib.import_module('tools.generate_hia_release_install')
    if native is None:
        output.mkdir(mode=0o700)
    author_work = output / 'author'
    author_work.mkdir()
    adapter_source = (ROOT / process_author.ADAPTER_PATH).read_bytes()
    adapter, holes, _ = adapter_layout(author_work, process_author.ADAPTER_PATH,
        adapter_source, {'policy': 'subprocess_policy_call_hole'})
    subprocess_packer = bind_adapter(packer_document(magic=process_author.PACKER_MAGIC,
        module='subprocess_packer', image_template=(elf_header() + adapter, (len(elf_header()) + holes['policy'],))),
        adapter_source, adapter, (holes['policy'],))
    authored = {
        'subprocess': render_assembly(process_author.document()).encode(),
        'subprocess_packer': render_assembly(subprocess_packer).encode(),
        'release_install_policy': render_assembly(document(release_author.policy_source(), 'release_install_policy')).encode(),
        'release_install_packer': render_assembly(document(release_author.packer_source(), 'release_install_packer')).encode(),
        'release_directory_packer': render_assembly(document(release_author.packer_source('hia_release_directory_syscalls.S'),
                                                            'release_directory_packer')).encode(),
    }
    author_join = []
    for name, raw in authored.items():
        path = ROOT / 'examples/hia_bootstrap' / (name + '.hepta')
        original = path.read_bytes()
        require(raw == original, 'current HIA author replay differs from its checked-in source: ' + name)
        author_join.append({'source': str(path.relative_to(ROOT)), **pin(raw), 'checked_in_hia_source_equal': True})
    # The directory policy is a complete checked-in HIA source. Its public
    # package domain is the same 64 MiB / 256-member HIAREL01 contract.
    names = ('subprocess', 'subprocess_packer', 'release_install_policy', 'release_install_packer',
             'release_directory_policy', 'release_directory_packer', 'sha256_stream')
    captures = {}
    for package in ('hepta', 'tools'):
        for path in sorted((ROOT / package).rglob('*')):
            if path.is_file() and path.suffix in ('.py', '.S'):
                captures[path] = capture(path)
    sources, counts = {}, {}
    for name in ('selfhost', *names):
        path = ROOT / 'examples/hia_bootstrap' / (name + '.hepta')
        captures[path] = capture(path)
        raw = captures[path][0]
        sources[name] = raw
        d = assemble_program(raw).as_dict()
        counts[name] = {'functions': len(d['functions']),
            'blocks': sum(len(f['blocks']) for f in d['functions']),
            'max_blocks_per_function': max(len(f['blocks']) for f in d['functions']),
            'instructions': sum(len(b['ops']) for f in d['functions'] for b in f['blocks'])}
        require(counts[name]['functions'] <= MAX_FUNCTIONS and counts[name]['blocks'] <= MAX_BLOCKS
                and counts[name]['max_blocks_per_function'] <= 256 and counts[name]['instructions'] <= MAX_INSTRUCTIONS,
                'source exceeds original functional producer limits: ' + name)
    compiled = output / 'compiled'
    compiled.mkdir()
    if native is None:
        seed, seed_receipt = build_seed(compiled)
        first, first_receipt = compile_stage(compiled, 'B1', seed, sources['selfhost'], image_format='seed-shared')
        second, second_receipt = compile_stage(compiled, 'B2', first, sources['selfhost'])
    else:
        seed_receipt = native.start(output, sources)
        first, first_receipt = native.compile('B1', native.seed, sources['selfhost'])
        second, second_receipt = native.compile('B2', first, sources['selfhost'])
    require(first.read_bytes() == second.read_bytes(), 'functional B1/B2 fixed point differs')
    images, receipts = {}, {}
    for name in names:
        if native is None:
            image, receipt = compile_stage(compiled, name, second, sources[name])
        else:
            image, receipt = native.compile(name, second, sources[name])
        images[name], receipts[name] = image, receipt
        print(json.dumps({'compiled': name, **pin(image.read_bytes())}), flush=True)
    packed = output / 'packed'
    packed.mkdir()
    products = {}
    for role, packer, components in (
        ('hia-subprocess', 'subprocess_packer', ('subprocess',)),
        ('hia-release', 'release_install_packer', ('release_install_policy', 'sha256_stream')),
        ('hia-directory-package-build', 'release_directory_packer', ('release_directory_policy', 'sha256_stream'))):
        payloads = [images[n].read_bytes() for n in components]
        require(all(pin(raw)['sha256'] == receipts[n]['produced_sha256'] for n, raw in zip(components, payloads)),
                'compiled image identity changed: ' + role)
        if role == 'hia-subprocess':
            magic = process_author.PACKER_MAGIC
            prefix = elf_header() + adapter
            offsets = (len(elf_header()) + holes['policy'],)
            targets = (len(prefix),)
        else:
            magic = release_author.MAGIC
            adapter_name = 'hia_release_directory_syscalls.S' if role == 'hia-directory-package-build' else 'hia_release_install_syscalls.S'
            prefix, release_holes = release_author.template(adapter_name)
            offsets = tuple(release_holes.values())
            targets = tuple(len(prefix) + (len(payloads[0]) if name == 'sha_hole' else 0) for name in release_holes)
        if native is None:
            wire = struct.pack('<' + 'Q' * (1 + len(payloads)), magic, *map(len, payloads)) + b''.join(payloads)
        else:
            wire = native.frame(output, role, magic, payloads)
        require(len(wire) <= 1 << 20 and len(prefix) + sum(map(len, payloads)) <= 1 << 20,
                'tool exceeds original observer arena: ' + role)
        if native is None:
            receipt, raw = invoke(packed, 'pack-' + role, images[packer], wire, capacity=1 << 20, workspace_size=0)
        else:
            receipt, raw = native.pack_tool(role, images[packer], wire)
        size = receipt.get('core_u32')
        require(receipt.get('status') == 'returned' and receipt.get('abi_status') == 0
                and receipt.get('source_unchanged') is True and receipt.get('forbidden_compiler_modules_loaded') == []
                and type(size) is int and 0 < size <= 1 << 20, 'native HIA packer did not return: ' + role)
        expected = bytearray(prefix + b''.join(payloads))
        struct.pack_into('<2Q', expected, 96, len(expected), len(expected))
        for offset, target in zip(offsets, targets):
            struct.pack_into('<i', expected, offset, target - offset - 4)
        require(size == len(expected) and raw[:size] == expected, 'packed tool differs from complete original adapter placement: ' + role)
        if role == 'hia-subprocess':
            binding = read_adapter_binding(sources[packer], adapter_source, calls=1)
            verify_adapter(raw[:size], payloads[0], binding, entries=(0,))
        path = packed / role
        if native is None:
            with path.open('xb') as stream:
                stream.write(raw[:size])
            path.chmod(0o500)
        products[role] = {'path': str(path), **pin(raw[:size]), 'source_components': list(components),
            'packer_source': packer, 'packing_receipt': receipt, 'elf_inventory': inspect_executable(raw[:size])}
        print(json.dumps({'packed': role, **pin(raw[:size])}), flush=True)
    for path, original in captures.items():
        require(capture(path) == original, 'source changed while building: ' + str(path))
    for value in products.values():
        path = Path(value['path'])
        raw = path.read_bytes() if native is None else native.files['packed/' + path.name]
        require(pin(raw) == {k: value[k] for k in ('bytes', 'sha256')}, 'product changed')
    for name, module in tuple(sys.modules.items()):
        if name.startswith(('hepta.', 'tools.')) and getattr(module, '__file__', None):
            path = Path(module.__file__).resolve()
            if path.is_relative_to(ROOT):
                require(path in captures, 'loaded source absent from captured input closure: ' + str(path))
    result = {'schema': 'hepta.hia.controller-install-tools-components.v1', 'complete': True,
        'scope': 'current source component construction; native subprocess, directory packager and release installer',
        'ordinary_release_contract': {'wire_bytes': 67108864, 'members': 256, 'format': 'HIAREL01'},
        'author_source_join': author_join,
        'source_inputs': {str(p.relative_to(ROOT)): pin(v[0]) for p, v in captures.items()},
        'source_counts': counts, 'compiler_generations': [seed_receipt, first_receipt, second_receipt],
        'compilation_receipts': receipts, 'products': products, 'python': sys.version,
        'private_tmpdir': os.environ.get('TMPDIR'),
        'seconds': time.monotonic() - started,
        'budgets': {'compiler_wall_seconds': 20, 'compiler_cpu_seconds': 10, 'cleanup_seconds': 3,
                    'observer_output_bytes': 1 << 20, 'compiler_workspace_bytes': 1 << 20},
        'installer_positive_gate_run': False, 'installer_refusal_gate_run': False,
        'full_cold_chain_qualified': False, 'whole_controller_qualified': False,
        'production_activated': False, 'legacy_removal_allowed': False}
    if native is None:
        (output / 'REPORT.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    else:
        native.publish_tools(output, result, captures)
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--compiler', type=Path, help='admitted cold flat compiler for native construction')
    parser.add_argument('--cold-report', type=Path)
    parser.add_argument('--source-builder-manifest', type=Path, help='explicit native v3 build, all four options required')
    parser.add_argument('--source-builder-manifest-sha256')
    args = parser.parse_args()
    output = args.output.resolve()
    try:
        result = build(output, compiler=args.compiler, cold_report=args.cold_report,
                       source_builder_manifest=args.source_builder_manifest,
                       source_builder_manifest_sha256=args.source_builder_manifest_sha256)
    except BaseException as exc:
        if (output.is_dir() and args.compiler is None and args.cold_report is None
                and args.source_builder_manifest is None and args.source_builder_manifest_sha256 is None):
            (output / 'FAILURE.json').write_text(json.dumps({'complete': False,
                'type': type(exc).__name__, 'message': str(exc),
                'traceback': traceback.format_exc()}, indent=2) + '\n')
        raise
    print(json.dumps({'complete': result['complete'], 'products': len(result['products']),
                      'seconds': result['seconds']}), flush=True)

if __name__ == '__main__':
    main()
