"""Reproduce eight retained-read business roles against exact current a9 Core.

Five complete business programs and two transport packers are produced from
captured current sources and ten explicitly retained historical authors. The
old Core7f author and its results remain independent compatibility evidence.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import tempfile
import time

from experiments.hia_native_worker_release_recovery_v1 import source_admission as admission
from experiments.hia_native_worker_read_recovery_v1 import current_profile as profile
from experiments.hia_native_worker_read_recovery_v1 import current_request_author as request
from experiments.hia_native_worker_read_recovery_v1 import current_author as business
from experiments.hia_native_worker_read_recovery_v1 import stdio_author as stdio

HERE = Path(__file__).resolve().parent
PROFILE = 'current-a9f-retained-business-author-development-v1'
PROGRAM_PINS = {
    'agent_read_page': {'bytes': 108042, 'functions': 35, 'schema': 'hepta.hia.program.v8',
        'sha256': '728bac2adc36baf8da75952b1a8e36de9cb8340cd7fe6640cb44775e1cca5e9b'},
    'agent_read_request': {'bytes': 237540, 'functions': 59, 'schema': 'hepta.hia.program.v8',
        'sha256': 'bde2e773deacb9f612c54a5ed4a8e6dfbb29783b48af41d4c921eab39cb4d822'},
    'agent_journal_transport': {'bytes': 129964, 'functions': 33, 'schema': 'hepta.hia.program.v8',
        'sha256': 'd14ae78bb654a29a2730966316032bde34e7a34da799b488806862be7c9d2a74'},
    'agent_store_transport': {'bytes': 328007, 'functions': 93, 'schema': 'hepta.hia.program.v8',
        'sha256': '141e8714639e7f20fcad2a4247012e819eede4703dbe33a24a827efe19139877'},
    'agent_journal': {'bytes': 423446, 'functions': 102, 'schema': 'hepta.hia.program.v8',
        'sha256': 'd56b80a46cd745a1f65fa59920ad8deb8d0f1ef8f56ce4ab0a56078cad38783c'},
    'retained_read_stdio_packer': {'bytes': 94336, 'functions': 11, 'schema': 'hepta.hia.program.v8',
        'sha256': '6ae295b20e7d7fcdbc262d9c47f2ec6a8ffefb2147e672c76b9ea776bee7b2d7'},
    'agent_journal_stdio_packer': {'bytes': 30832, 'functions': 4, 'schema': 'hepta.hia.program.v8',
        'sha256': '7826a7d5f9b32e5af1e5176bad0b78d1f64b8218e626a2e48aa5aa1ff313371f'},
}
DRIVERS = (
    '__init__.py', 'current_business_author.py', 'current_profile.py', 'CURRENT_CORE_PINS.json',
    'current_request_author.py', 'CURRENT_REQUEST_SOURCE_PINS.json', 'request_author.py',
    'REQUEST_SOURCE_PINS.json', 'current_author.py', 'SOURCE_PINS.json',
    'stdio_author.py', 'STDIO_SOURCE_PINS.json',
)
require, canonical = profile.require, profile.canonical


def historical_inputs():
    original_raw = admission.read_regular(HERE / 'SOURCE_PINS.json')
    stdio_raw = admission.read_regular(HERE / 'STDIO_SOURCE_PINS.json')
    original = json.loads(original_raw, object_pairs_hook=admission.unique_object)
    transport = json.loads(stdio_raw, object_pairs_hook=admission.unique_object)
    old_core = {'commit': admission.CORE_COMMIT, 'tree': admission.CORE_TREE}
    old_source = {'commit': admission.HISTORICAL_COMMIT, 'tree': admission.HISTORICAL_TREE}
    require(original.get('schema') == business.SCHEMA and original.get('core') == old_core
            and original.get('historical') == old_source
            and original.get('dependency') == business.DEPENDENCY
            and tuple(original.get('historical_files', {})) == business.HISTORICAL_FILES
            and original.get('programs') == list(business.PROGRAMS)
            and original.get('role_programs') == business.ROLE_PROGRAMS
            and original.get('journal_compatibility') == business.JOURNAL_COMPATIBILITY
            and all(original.get(key) is False for key in (
                'whole_worker_release_qualified', 'ordinary_mcp_worker_qualified',
                'subject_publication_authorized')),
            'retained business author identity differs')
    require(transport.get('schema') == stdio.SCHEMA and transport.get('core') == old_core
            and transport.get('historical') == old_source
            and transport.get('role_modes') == stdio.ROLE_MODES
            and transport.get('journal_role') == stdio.JOURNAL_ROLE
            and tuple(transport.get('historical_files', {})) == stdio.TEMPLATES
            and all(transport.get(key) is False for key in stdio.FALSE_BOUNDARIES),
            'retained transport author identity differs')
    pins = {**original['historical_files'], **transport['historical_files']}
    require(len(pins) == 10, 'closed business author source count differs')
    captured = {name: admission.capture(HERE / 'historical', name, pin)
                for name, pin in pins.items()}
    return pins, captured, {'SOURCE_PINS.json': original_raw, 'STDIO_SOURCE_PINS.json': stdio_raw}


def qualify(core_root, output):
    core_root, output = Path(core_root).absolute(), Path(output).absolute()
    manifest, manifest_raw, baseline, current, request_retained = request.load_inputs(core_root)
    pins, retained, historical_manifests = historical_inputs()
    drivers = {name: admission.read_regular(HERE / name) for name in DRIVERS}
    reader = admission.read_regular(Path(admission.__file__))
    before = profile.capture_core(core_root, baseline)
    derived, adaptation = business.derive_journal(
        retained[business.JOURNAL], current[business.JOURNAL], current[business.CATALOG])
    selected = {**current, **retained, business.JOURNAL: derived}
    scope = {'__name__': 'captured_current_business_loader',
             '__file__': str(core_root / business.CAPTURE_AUTHOR)}
    exec(compile(current[business.CAPTURE_AUTHOR], scope['__file__'], 'exec'), scope)
    output.mkdir(mode=0o700)
    prefix_dir = output / 'prefixes'
    prefix_dir.mkdir(mode=0o700)
    started = time.monotonic()
    programs, prefixes, shapes = {}, {}, {}
    template_scope, template_asts = stdio.template_namespace(retained[stdio.STDIO])
    with tempfile.TemporaryDirectory(prefix='hia-current-a9-business-authors-') as temporary:
        materialized = Path(temporary)
        for name, raw in selected.items():
            path = materialized / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as stream:
                stream.write(raw)
            path.chmod(0o644)
        guard = scope['CapturedAuthors'](materialized, selected, scope['ABSENT'])
        guard.install()
        try:
            from hepta.hia_agent_assembly import render_assembly, assemble_program
            from tools.generate_hia_agent_stdio import document, writes
            from tools.generate_hia_core_json_cli import LIMIT, source_program

            def emit(symbol, raw):
                value = assemble_program(raw).as_dict()
                require(render_assembly(value).encode() == raw,
                        'complete current business canonical roundtrip differs: ' + symbol)
                pin = {**admission.pin(raw), 'schema': value['schema'],
                       'functions': len(value['functions'])}
                require(pin == PROGRAM_PINS[symbol], 'complete current business program differs: ' + symbol)
                functions = value['functions']
                blocks = [block for function in functions for block in function['blocks']]
                shapes[symbol] = {'functions': len(functions), 'blocks': len(blocks),
                    'ops': sum(len(block['ops']) for block in blocks),
                    'max_function_blocks': max(len(function['blocks']) for function in functions)}
                with (output / (symbol + '.hepta')).open('xb') as stream:
                    stream.write(raw)
                programs[symbol] = pin

            for symbol, (name, factory) in business.PROGRAMS.items():
                module = __import__(name, fromlist=['*'])
                value = getattr(module, factory)()
                value = value if factory == 'document' else module.document(value, symbol)
                emit(symbol, render_assembly(value).encode())
            helpers = source_program()
            body, transport_prefixes = stdio.closed_packer_source(
                template_scope, writes=writes, helper_source=helpers, limit=LIMIT)
            emit('retained_read_stdio_packer', render_assembly(
                document(body, 'retained_read_stdio_packer')).encode())
            journal_raw, prefix, holes, journal_asts = stdio.journal_source(
                retained[stdio.JOURNAL], template_scope, render_assembly=render_assembly,
                document=document, writes=writes, helper_source=helpers, limit=LIMIT)
            emit('agent_journal_stdio_packer', journal_raw)
            for role, mode in stdio.ROLE_MODES.items():
                prefix_raw, call = transport_prefixes[mode]
                with (prefix_dir / (role + '.bin')).open('xb') as stream:
                    stream.write(prefix_raw)
                prefixes[role] = {'mode': mode, 'prefix': admission.pin(prefix_raw),
                    'calls': [call], 'images': [business.ROLE_PROGRAMS[role]]}
            with (prefix_dir / (stdio.JOURNAL_ROLE + '.bin')).open('xb') as stream:
                stream.write(prefix)
            prefixes[stdio.JOURNAL_ROLE] = {'mode': 'journal-two-image-v1',
                'prefix': admission.pin(prefix), 'calls': list(holes),
                'images': ['agent_journal', 'agent_journal_transport']}
            loaded = {name: admission.pin(selected[name])
                      for name in sorted(set(guard.module_paths.values()))}
            opened = sorted(guard.opened_inputs)
        finally:
            guard.active = False
            sys.meta_path.remove(guard)
        for name, raw in selected.items():
            require(admission.read_regular(materialized / name) == raw,
                    'captured business author changed: ' + name)
    for name, pin in manifest['current_files'].items():
        require(admission.capture(core_root, name, pin) == current[name], 'current business input changed')
    for name, pin in manifest['historical_files'].items():
        require(admission.capture(HERE / 'historical', name, pin) == request_retained[name],
                'current request profile dependency changed')
    for name, pin in pins.items():
        require(admission.capture(HERE / 'historical', name, pin) == retained[name],
                'retained business input changed')
    for name, raw in drivers.items():
        require(admission.read_regular(HERE / name) == raw, 'current business driver changed')
    require(profile.capture_core(core_root, baseline) == before
            and admission.read_regular(HERE / 'CURRENT_REQUEST_SOURCE_PINS.json') == manifest_raw
            and admission.read_regular(Path(admission.__file__)) == reader,
            'complete current business source boundary changed')
    report = {'schema': 'hepta.hia.current-native-read-business-author-replay.v1',
        'profile': PROFILE, 'status': 'CURRENT_BUSINESS_AUTHORS_REPRODUCED',
        'core': profile.CORE, 'catalog': profile.CATALOG, 'complete_core_source_files': len(before),
        'complete_core_snapshot': admission.pin(canonical(before)),
        'current_author_inputs': {name: admission.pin(raw) for name, raw in current.items()},
        'current_mcp_author_source_count': 219,
        'retained_author_inputs': {name: admission.pin(raw) for name, raw in retained.items()},
        'request_profile_dependencies': {name: admission.pin(raw) for name, raw in request_retained.items()},
        'historical_input_manifests': {name: admission.pin(raw) for name, raw in historical_manifests.items()},
        'driver_sources': {name: admission.pin(raw) for name, raw in drivers.items()},
        'source_reader': admission.pin(reader), 'current_input_manifest': admission.pin(manifest_raw),
        'journal_compatibility': adaptation, 'programs': programs, 'program_shapes': shapes,
        'role_programs': business.ROLE_PROGRAMS, 'role_modes': stdio.ROLE_MODES,
        'role_prefixes': prefixes, 'original_template_asts': template_asts,
        'original_journal_template_asts': journal_asts,
        'loaded_author_sources': loaded, 'opened_author_inputs': opened,
        'native_target_entries': 0, 'source_after': True, 'elapsed_seconds': time.monotonic() - started,
        **{key: False for key in profile.FALSE_BOUNDARIES}}
    with (output / 'REPORT.json').open('xb') as stream:
        stream.write(canonical(report))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--core-source-root', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    report = qualify(args.core_source_root, args.output)
    print(json.dumps({'programs': len(report['programs']), 'roles': len(report['role_programs']),
        'native_target_entries': 0, 'source_after': report['source_after']}, sort_keys=True))


if __name__ == '__main__':
    main()
