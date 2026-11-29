"""Build the separate ordinary SQLite connection owner and closed ABI.

The explicit development path binds a separately qualified compiler and does
not transfer its cold qualification to this new source. The v5 builder and
its executable domain remain unchanged.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))
from tools import build_hia_sqlite_store as previous
from tools.qualify_hia_selfhost import compile_stage

SCHEMA = 'hepta.hia.sqlite-connection-build.v1'
IMAGES = (
    ('driver', 'examples/hia_bootstrap/sqlite_connection.hepta'),
    ('canonical', 'examples/hia_bootstrap/json_canonical.hepta'),
    ('agent', 'examples/hia_bootstrap/sqlite_agent_transaction.hepta'),
    ('policy', 'examples/hia_bootstrap/sqlite_rollback_policy.hepta'),
    ('journal', 'examples/hia_bootstrap/agent_journal.hepta'),
    ('sha-stream', 'examples/hia_bootstrap/sha256_stream.hepta'),
    ('preflight', 'examples/hia_bootstrap/json_preflight.hepta'),
    ('data-json', 'examples/hia_bootstrap/agent_data_json.hepta'),
    ('binary64', 'examples/hia_bootstrap/agent_binary64.hepta'),
)
SOURCES = tuple(dict.fromkeys((*previous.SOURCES,
    'tools/generate_hia_sqlite_connection.py',
    'tools/hia_sqlite_connection_source.py.txt',
    'tools/generate_hia_sqlite_connection_platform.py',
    'tools/hia_sqlite_connection_platform.S',
    'tools/build_hia_sqlite_connection.py',
    'examples/hia_bootstrap/sqlite_connection.hepta',
    'docs/HIA_SQLITE_CONNECTION_CATALOG.json',
    'hepta/hia_sqlite_connection_native.py',
    'hepta/hia_agent_store_native.py',
    'hepta/hia_agent_store.py',
    'hepta/hia_execution_budget.py',
    'hepta/hia_store_lifecycle_native.py',
    'hepta/hia_execution_budget_native.py',
    'hepta/hia_sqlite_connection_selection.py',
    'tests/test_hia_sqlite_connection.py',
    'tests/test_hia_sqlite_agent_store_connection.py',
    'docs/HIA_SQLITE_CONNECTION.md',
)))


def snapshot(development):
    result = previous._source_snapshot(development=development)
    for name in SOURCES:
        result[name] = sha256((ROOT / name).read_bytes()).hexdigest()
    return dict(sorted(result.items()))


def build(output, compiler, cold_report, *, sqlite_library, development=False,
          compiler_source=None, python=Path(sys.executable), cc=Path('/usr/bin/cc'),
          readelf=Path('/usr/bin/readelf'), ldconfig=Path('/usr/sbin/ldconfig'),
          package_custody=None):
    compiler, cold_report = Path(compiler), Path(cold_report)
    compiler_raw, cold_raw = compiler.read_bytes(), cold_report.read_bytes()
    captured = {name: (ROOT / name).read_bytes() for name in SOURCES}
    if package_custody is not None and (development or compiler_source is not None):
        raise ValueError('package SQLite construction requires actual native cold custody')
    full = snapshot(development) if package_custody is None else None
    admitted, provenance = previous._cold(compiler_raw, cold_raw, development=development,
        compiler_source=compiler_source, python=python)
    if package_custody is None:
        if not development and any(admitted.get(name) != sha256(raw).hexdigest()
                                   for name, raw in captured.items()):
            raise ValueError('connection source is absent from its matching cold source')
    else:
        from tools.hia_native_package_custody import verify_package_build_inputs
        verify_package_build_inputs(package_custody, root=ROOT,
            compiler_bytes=compiler_raw, cold_bytes=cold_raw, sources=admitted, captured=captured)
        full = dict(sorted({**admitted, **package_custody.package_sources}.items()))
    catalog = json.loads(captured['docs/HIA_SQLITE_CONNECTION_CATALOG.json'])
    if (catalog.get('schema') != 'hepta.hia.sqlite-connection-catalog.v1'
            or catalog.get('ordinary_agent_statement_count') != 37
            or catalog.get('module_sha256') != sha256(captured[IMAGES[0][1]]).hexdigest()
            or any(name not in captured or sha256(captured[name]).hexdigest() != digest
                   for name, digest in catalog.get('source_manifest', {}).items())):
        raise ValueError('connection catalog source binding changed')
    dependency, sqlite_raw = previous._file(sqlite_library)
    sqlite_library = Path(dependency['path'])
    tool_files = {name: previous._file(path)[0] for name, path in
                  (('cc', cc), ('readelf', readelf), ('ldconfig', ldconfig))}
    cc, readelf, ldconfig = (Path(tool_files[k]['path']) for k in ('cc', 'readelf', 'ldconfig'))
    output = Path(output).absolute()
    output.mkdir(mode=0o700)
    images, bodies, compile_receipts, commands = {}, {}, {}, []
    for label, name in IMAGES:
        image, receipt = compile_stage(output, label, compiler, captured[name])
        raw = image.read_bytes()
        with (output / (label + '.image')).open('xb') as stream:
            stream.write(raw)
        images[label], bodies[label], compile_receipts[label] = image, raw, receipt
    assembly = output / 'bridge.S'
    assembly.write_bytes(captured['tools/hia_sqlite_connection_platform.S'])
    _, receipt = previous._run(output, 'assemble', [str(cc), '-c', '-x', 'assembler',
        '-Wa,--fatal-warnings', '-o', 'bridge.o', str(assembly)])
    commands.append(receipt)
    executable = output / 'hia-sqlite-connection'
    _, receipt = previous._run(output, 'link', [str(cc), '-nostartfiles', '-no-pie',
        '-Wl,--no-as-needed', '-Wl,-z,now', '-Wl,-z,relro', '-Wl,-z,noexecstack',
        '-Wl,--fatal-warnings', '-Wl,-e,_start', 'bridge.o', str(sqlite_library), '-lc',
        '-o', str(executable)])
    commands.append(receipt)
    executable.chmod(0o500)
    binary = executable.read_bytes()
    inspection = previous._inspect(output, executable, readelf)
    dependencies = previous._dependencies(output, executable, sqlite_library, readelf, ldconfig)
    loader, _ = previous._file(Path(inspection['interpreter']))
    dependencies[loader['path']] = loader
    if compiler.read_bytes() != compiler_raw or cold_report.read_bytes() != cold_raw:
        raise ValueError('connection compiler/cold input changed')
    again, _ = previous._cold(compiler_raw, cold_raw, development=development,
        compiler_source=compiler_source, python=python)
    if again != admitted:
        raise ValueError('connection complete source admission changed')
    if package_custody is None:
        if snapshot(development) != full:
            raise ValueError('connection complete source admission changed')
    else:
        verify_package_build_inputs(package_custody, root=ROOT,
            compiler_bytes=compiler_raw, cold_bytes=cold_raw, sources=admitted, captured=captured)
        if dict(sorted({**admitted, **package_custody.package_sources}.items())) != full:
            raise ValueError('connection native/package source admission changed')
    if any((ROOT / name).read_bytes() != raw for name, raw in captured.items()):
        raise ValueError('connection captured source changed')
    if any(images[name].read_bytes() != raw or (output / (name + '.image')).read_bytes() != raw
           for name, raw in bodies.items()):
        raise ValueError('connection compiled image changed')
    if executable.read_bytes() != binary or sqlite_library.read_bytes() != sqlite_raw:
        raise ValueError('connection binary/dependency changed')
    for item in (*dependencies.values(), *tool_files.values()):
        if previous._file(item['path'])[0] != item:
            raise ValueError('connection tool/dependency custody changed')
    value = {
        'schema': SCHEMA, 'closed_platform_effect_abi': 6,
        'status': ('DEVELOPMENT_NATIVE_SQLITE_CONNECTION_BUILT' if development else
                   'SOURCE_QUALIFIED_NATIVE_SQLITE_CONNECTION_BUILT'),
        'current_source_cold_qualified': not development,
        'current_source_contract_validated': not development,
        'compiler_source_provenance': provenance, 'compiler_source_manifest': admitted,
        'current_source_manifest': full,
        'source_manifest': {n: sha256(r).hexdigest() for n, r in captured.items()},
        'runtime_source_sha256': {name: sha256(captured[name]).hexdigest() for _, name in IMAGES},
        'compiler_sha256': sha256(compiler_raw).hexdigest(),
        'cold_report_sha256': sha256(cold_raw).hexdigest(),
        'images': {name: {'path': name + '.image', 'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}
                   for name, raw in bodies.items()},
        'compile_receipts': compile_receipts,
        'executable_path': executable.name, 'executable_bytes': len(binary),
        'executable_sha256': sha256(binary).hexdigest(),
        'inspection': inspection, 'system_dependencies': dependencies,
        'tool_files': tool_files, 'commands': commands,
        'catalog_sha256': sha256(captured['docs/HIA_SQLITE_CONNECTION_CATALOG.json']).hexdigest(),
        'ordinary_agent_statement_count': 37,
        'statement_and_transaction_owner': 'HIA',
        'row_iteration_and_projection_owner': 'HIA',
        'runtime_python_sql_decisions': False, 'system_sqlite_external_dependency': True,
        'ordinary_default_service_cutover': False, 'whole_native_delivery_qualified': False,
        'legacy_retired': False,
    }
    if package_custody is not None:
        from hepta.hia_sqlite_default import BUILD_SCHEMA, BUILD_STATUS
        value.update(schema=BUILD_SCHEMA, status=BUILD_STATUS,
            current_source_cold_qualified=False, current_source_contract_validated=False,
            native_source_cold_qualified=True, host_package_is_native_qualified=False,
            current_source_manifest_kind='NATIVE_AND_PACKAGE_SOURCE_INPUTS',
            package_input_custody=package_custody.receipt)
        verify_package_build_inputs(package_custody, root=ROOT,
            compiler_bytes=compiler_raw, cold_bytes=cold_raw, sources=admitted, captured=captured)
    path = output / 'build.json'
    with path.open('x') as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write('\n')
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('output', 'compiler', 'cold-report', 'sqlite-library'):
        parser.add_argument('--' + name, required=True, type=Path)
    parser.add_argument('--compiler-source', type=Path)
    parser.add_argument('--development', action='store_true')
    args = parser.parse_args()
    print(build(args.output, args.compiler, args.cold_report, sqlite_library=args.sqlite_library,
                compiler_source=args.compiler_source, development=args.development))


if __name__ == '__main__':
    main()
