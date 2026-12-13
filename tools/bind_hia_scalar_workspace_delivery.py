"""Bind six actual current reports and project the complete thirteen products.

This is a readback/publication observer for the explicit 1884-source domain.
It reuses the original complete preseed, preparation and construction readers,
the original thirteen-member binding method, and the original portable
projector. It does not execute or represent the historical nine-stage CLI.
No compiler, native product, release, installation or cold test is run here.
"""
from __future__ import annotations

import argparse
import ast
from hashlib import sha256
import os
from pathlib import Path
import re
import stat
import sys
import time
import traceback
from types import CodeType, FunctionType, SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/bind_hia_scalar_workspace_delivery.py'
TEST = 'tests/test_hia_scalar_workspace_delivery.py'
SCHEMA = 'hepta.hia.scalar-workspace-thirteen-product-binding.v1'
PROFILE = 'native-scalar-workspace-1884-stage37-v1'
RECEIPT = 'scalar-workspace-publication-binding.json'
REPORTS = (
    ('preseed', 'preseed/report.json'),
    ('preparation', 'preparation/report.json'),
    ('authoring', 'authoring/report.json'),
    ('build', 'build/qualification.json'),
    ('export', 'bootstrap.export.json'),
    ('frontend', 'frontend/qualification.json'),
)
PINS = {
    'tools/export_hia_native_cold_bootstrap.py':
        (48009, '5774c1bd2549576790fe04a1b979dc1a57f87d2a3d8e4d2c927c2088ac7feb5d'),
    'tools/derive_hia_background_bridge_publication.py':
        (27855, 'fc646350d61a2685f653e896e69835a736cb0957920839fa1fac72b05e8f94ed'),
    'tools/project_hia_native_delivery.py':
        (21683, '9412e3d5ffce8c3bb4589a6302cfc9ca75bc1f48679a652c9d5392765cdd2859'),
    'tools/construct_hia_native_distribution_frontend.py':
        (27837, 'c67560677cd7e64b0838d3b27d6cdac80bf3438b96e78f700e57d09f9281ebaa'),
    'tools/export_hia_scalar_workspace_bootstrap.py':
        (9788, '7639b4ac2032c83ef64d8c628673d968df052235653aec44b5558785ffb05467'),
    'tools/author_hia_scalar_workspace_distribution_frontend.py':
        (12864, '1a519da32080f830ea516da6e0a0bafd201bca165c39245e623f2e219f1b167c'),
}
EXECUTED_SOURCE = Path(__file__).read_bytes()


def require(value, message):
    if not value:
        raise ValueError('scalar workspace delivery: ' + message)


def pin(raw):
    require(type(raw) is bytes, 'complete immutable bytes required')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def modules():
    from tools import derive_hia_background_bridge_publication as publication
    from tools import project_hia_native_delivery as portable
    from tools import construct_hia_native_distribution_frontend as frontend
    from tools import export_hia_scalar_workspace_bootstrap as export
    from tools import author_hia_scalar_workspace_distribution_frontend as author
    return SimpleNamespace(publication=publication, portable=portable,
                           frontend=frontend, export=export, author=author,
                           retained=export.retained)


def checked_readers(m, read):
    """Bind the full retained source and every function actually loaded from it."""
    for module in (m.publication, m.portable, m.frontend, m.export, m.author):
        name = Path(module.__file__).relative_to(ROOT).as_posix()
        raw = read(name)
        require((len(raw), sha256(raw).hexdigest()) == PINS[name],
                'complete retained source differs: ' + name)
        code = compile(raw, str(ROOT / name), 'exec', dont_inherit=True)
        codes = {item.co_name: item for item in code.co_consts if type(item) is CodeType}
        for node in ast.parse(raw).body:
            if isinstance(node, ast.FunctionDef):
                pairs = ((getattr(module, node.name), codes[node.name]),)
            elif isinstance(node, ast.ClassDef):
                methods = {item.co_name: item for item in codes[node.name].co_consts
                           if type(item) is CodeType}
                pairs = tuple((getattr(getattr(module, node.name), method.name), methods[method.name])
                              for method in node.body if isinstance(method, ast.FunctionDef))
            else:
                continue
            for actual, expected in pairs:
                require(type(actual) is FunctionType and actual.__globals__ is vars(module)
                        and m.export.preparation.loaded._code_shape(actual.__code__)
                            == m.export.preparation.loaded._code_shape(expected),
                        'loaded retained function differs: ' + name)
    m.export.checked_originals(read)
    require(tuple(name for _, name in REPORTS) == m.publication.REPORTS,
            'original six-report binding inventory differs')


def report_inputs(m, capture, derivation, digests):
    require(type(digests) is dict and set(digests) == {key for key, _ in REPORTS}
            and all(type(value) is str and re.fullmatch('[0-9a-f]{64}', value)
                    for value in digests.values()), 'six exact report digests required')
    documents, rows = {}, {}
    for key, name in REPORTS:
        path = derivation / name
        raw = capture.read(path, maximum=16777216)
        require(sha256(raw).hexdigest() == digests[key], 'actual report pin differs: ' + key)
        value = m.retained.unique(raw)
        require(type(value) is dict and value.get('passed') is True,
                'actual report did not pass: ' + key)
        documents[key] = value
        rows[key] = {'path': str(path), **pin(raw)}
    return documents, rows


def report_scopes(source, derivation, identity, documents):
    require(set(documents) == {key for key, _ in REPORTS}, 'six actual reports required')
    for key, schema in (
        ('preseed', 'hepta.hia.current-independent-entry-tools.v1'),
        ('preparation', 'hepta.hia.current-native-source-preparation.v1'),
        ('authoring', 'hepta.hia.native-distribution-current-authoring.v1'),
        ('build', 'hepta.hia.public-native-production-construction.v1'),
        ('export', 'hepta.hia.current-native-bootstrap-export-readback.v1'),
        ('frontend', 'hepta.hia.native-distribution-frontend-export.v1'),
    ):
        value = documents[key]
        require(value.get('schema') == schema and value.get('passed') is True,
                'actual report schema/outcome differs: ' + key)
        require(value.get('whole_cold_qualified') is False,
                'binding report cannot inherit whole cold qualification: ' + key)
        field = ('whole_native_distribution_qualified' if key in ('authoring', 'frontend')
                 else 'whole_native_delivery_qualified')
        require(value.get(field) is False, 'binding report cannot inherit whole delivery qualification: ' + key)
        if key != 'export':
            require(value.get('source') == str(source), 'actual report source differs: ' + key)
    for key in ('authoring', 'export', 'frontend'):
        require(documents[key].get('source_before') == identity
                and documents[key].get('source_after') == identity,
                'actual report Git identity differs: ' + key)
    seeds, prep, build = (documents[key] for key in ('preseed', 'preparation', 'build'))
    require(len(seeds['sources']) == 16 and len(seeds['invocations']) == 61
            and seeds['current_root_derivations']['hia-cold-process-owner']['helper_source_head']
                == identity['head'], 'current sixteen-source preseed belongs to another HEAD')
    require(prep['base_commit'] == identity['head'] and prep['source_count'] == 1884
            and prep['changed_sources'] == [] and prep['changed_development_artifacts'] == [],
            'current committed preparation changed source or its explicit domain')
    require(build['source_head'] == identity['head'] and build['source_count'] == 1884
            and build['installed_count'] == 51 and len(build['stages']) == 7,
            'current seven-stage construction domain differs')
    exported, front = documents['export'], documents['frontend']
    require(exported['output'] == str(derivation / 'bootstrap')
            and exported['preparation_base_commit'] == identity['head']
            and exported['source_count'] == 1884
            and exported['original_preseed_invocations'] == 61
            and exported['original_stage_count'] == 7 and exported['installed_tool_count'] == 51,
            'actual current bootstrap export domain differs')
    require(front['overlay'] is None and front['delivery'] == str(derivation / 'frontend/frontend')
            and front['independent_rebuilds'] == 2 and front['complete_product_bytes_equal'] is True
            and front['native_component_construction_passed'] is True
            and front['source_and_inputs_unchanged'] is True,
            'frontend is not the actual unchanged-source double construction')


def recapture(capture, rows, *, source=None):
    require(type(rows) is dict and rows, 'complete original descriptor capture required')
    for name, expected in rows.items():
        path = Path(name)
        if source is not None:
            require(path.is_relative_to(source), 'author capture escaped the current source')
        capture.hash(path, expected)
        require(capture.rows[str(path)] == expected,
                'original physical descriptor identity changed: ' + name)


def original_assignment(module, raw, target, scope):
    """Evaluate one complete, unmodified data expression from the pinned author."""
    name = Path(module.__file__).relative_to(ROOT).as_posix()
    require(name in PINS and (len(raw), sha256(raw).hexdigest()) == PINS[name],
            'complete original manifest producer differs')
    mains = [node for node in ast.parse(raw).body
             if isinstance(node, ast.FunctionDef) and node.name == 'main']
    require(len(mains) == 1, 'complete original main inventory differs')
    nodes = [node for node in ast.walk(mains[0]) if isinstance(node, ast.Assign)
             and any(isinstance(item, ast.Name) and item.id == target for item in node.targets)]
    require(len(nodes) == 1 and len(nodes[0].targets) == 1,
            'complete original manifest assignment inventory differs')
    namespace = dict(vars(module), **scope)
    exec(compile(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[])),
                 '<complete-original-publication-data>', 'exec'), namespace)
    return namespace[target]


def check_bootstrap(m, source, derivation, documents, rows, capture):
    retained = m.retained
    seeds, prep, build = (documents[key] for key in ('preseed', 'preparation', 'build'))
    m.export.check_executed_sources(source)
    m.export.check_preparation_selection(source, prep)
    roots, products, derivation_record, calls = retained.check_preseed(
        source, derivation / 'preseed', seeds, capture)
    # Keep the complete original preparation body. Its only selected reader is
    # the already reviewed complete COMMON metadata inverse used by the export.
    prepare = FunctionType(retained.check_preparation.__code__,
                          dict(vars(retained), reviewed_preparation_metadata=m.export.reviewed_metadata),
                          retained.check_preparation.__name__, retained.check_preparation.__defaults__)
    sources, source_raw, _, base = prepare(source, derivation / 'preparation', prep, products, capture)
    exported, owner, stages, tools = retained.check_construction(
        source, derivation / 'build', build, roots, products, sources, source_raw,
        rows['preparation'], rows['preseed'], capture)
    require(calls == 61 and base == source.head and len(sources) == 1884
            and len(stages) == 7 and len(tools) == 51
            and tuple(exported) == retained.BOOTSTRAP_NAMES,
            'complete retained construction readback domain differs')
    report = documents['export']
    require(report['original_reports'] == {
        'preseed': rows['preseed'], 'preparation': rows['preparation'], 'construction': rows['build']}
        and report['source_and_inputs_unchanged'] is True
        and report['native_executed_by_observer'] is False
        and report['all_seven_current_roots_source_rebuilt_equal'] is True
        and report['eighth_entry_source_rebuilt_equal'] is True
        and report['original_stages'] == stages and report['owner'] == owner,
        'export receipt differs from the original complete construction readback')
    for name, expected in report['source_inputs'].items():
        source.read(name, expected)
        require(source.inputs[name] == expected, 'export source Git row differs: ' + name)
    original_raw = source.read('tools/export_hia_native_cold_bootstrap.py')
    expected = original_assignment(retained, original_raw, 'publication', {
        'before': retained.git_identity(source.root), 'source_raw': source_raw,
        'exported': exported, 'derivation': derivation_record, 'seeds': seeds,
        'build_row': rows['build'], 'prep_row': rows['preparation'], 'seeds_row': rows['preseed']})
    manifest_raw = capture.read(derivation / 'bootstrap/manifest.json', report['manifest'])
    require(manifest_raw == retained.json_bytes(expected)
            and report['manifest']['path'] == str(derivation / 'bootstrap/manifest.json')
            and report['executables'] == expected['executables'],
            'complete original bootstrap manifest bytes differ')
    for name, raw in exported.items():
        path = derivation / 'bootstrap/bin' / name
        require(capture.read(path, pin(raw)) == raw and stat.S_IMODE(path.lstat().st_mode) == 0o500,
                'actual exported native root bytes or mode differ')
    recapture(capture, report['capture'])
    return manifest_raw, {name: pin(raw) for name, raw in exported.items()}


def read_iteration(m, source, directory, row, capture, bootstrap, entry_layout):
    retained = m.retained
    require(row['path'] == str(directory / 'report.json'), 'independent frontend report path differs')
    raw = capture.read(directory / 'report.json', row)
    value = retained.unique(raw)
    require(value['schema'] == 'hepta.hia.native-distribution-frontend-construction.v1'
            and value['passed'] is True and value['source'] == str(source.root)
            and value['frontend_component_only'] is True
            and value['source_inputs_preserved'] is True
            and value['bootstrap_root_count'] == 7
            and value['native_packer_and_binder_executed'] is True
            and value['native_source_build_bind_mode_executed'] is True
            and value['independent_binder_full_byte_comparison'] is True
            and all(value[key] is False for key in (
                'whole_cold_qualified', 'whole_native_delivery_qualified',
                'historical_qualification_reused', 'native_distribution_execution_claimed',
                'target_or_successor_compiler_used_for_compilation',
                'binder_compiler_and_application_packer_branches_selected')),
            'independent frontend construction scope or result differs')
    require([item['name'] for item in value['initial_roots']] == list(retained.ROOT_NAMES),
            'frontend construction changed the original seven-root inventory')
    for item in value['initial_roots']:
        path = directory / 'bootstrap' / item['name']
        require(item['path'] == str(path) and retained.content_pin(item)
                == retained.ORIGINAL_ROOT_PINS[item['name']], 'frontend added a current or successor trust root')
        retained.native_image(capture.read(path, item), item['name'])
        require(stat.S_IMODE(path.lstat().st_mode) == 0o500, 'original frontend root mode differs')
    for name, expected in value['sources'].items():
        source.read(name, expected)
    require(set(value['products']) == set(m.frontend.PRODUCT_NAMES)
            and set(row['products']) == set(m.frontend.PRODUCT_NAMES),
            'frontend product inventory differs')
    products = {}
    for name in m.frontend.PRODUCT_NAMES:
        item = value['products'][name]
        path = directory / 'products' / name
        require(item['path'] == str(path), 'independent product path differs')
        products[name] = capture.read(path, item)
        require(pin(products[name]) == row['products'][name]
                and stat.S_IMODE(path.lstat().st_mode) == 0o500,
                'actual independent product bytes or mode differ')
        retained.native_image(products[name], name)
    calls = value['invocations']
    require(type(calls) is list and len(calls) == row['invocations'] and calls,
            'complete independent native invocation inventory differs')
    bindings = []
    for index, call in enumerate(calls):
        label = call['label']
        require(type(label) is str and re.fullmatch('[A-Za-z0-9_-]+', label)
                and call['returncode'] == 0 and type(call['arguments']) is list,
                'actual frontend native call failed or changed its shape')
        executable = Path(call['executable'])
        require(executable.is_relative_to(directory), 'frontend call executable escaped its independent construction')
        capture.read(executable, call['executable_pin'])
        prefix = directory / 'calls' / ('%03d-' % index + label)
        stdin = capture.read(prefix.with_suffix('.stdin.bin'), call['input'])
        stdout = capture.read(prefix.with_suffix('.stdout.bin'), call['stdout'])
        require(stdout and capture.read(prefix.with_suffix('.stderr.bin'), call['stderr']) == b'',
                'actual frontend native stdout/stderr differs')
        if label == 'frontend-bind-nine-inputs':
            bindings.append((call, stdin, stdout))
    verify_bound_entry(m, value, products, bindings, bootstrap, entry_layout)
    return products, value


def verify_bound_entry(m, value, products, bindings, bootstrap, entry_layout):
    names = (*m.retained.BOOTSTRAP_NAMES, 'hia-subprocess-wheel')
    digests = [bootstrap[name]['sha256'] for name in m.retained.BOOTSTRAP_NAMES]
    digests.append(pin(products['hia-subprocess-wheel'])['sha256'])
    offset = entry_layout['offsets']['entry_pins']
    require(type(offset) is int and offset >= 0 and len(bindings) == 1
            and value['entry_binding'] == {'order': list(names), 'table_offset': offset, 'sha256': digests},
            'complete nine-input entry binding differs')
    call, request, answer = bindings[0]
    binding = b''.join(bytes.fromhex(digest) for digest in digests)
    require(call['arguments'] == ['build'] and request.startswith(b'HIADFBD1' + binding),
            'native binder did not receive the nine actual current inputs')
    unbound = request[8 + len(binding):]
    require(len(unbound) >= offset + 288 and unbound[offset:offset + 288] == bytes(288)
            and answer == unbound[:offset] + binding + unbound[offset + 288:]
            and answer == products['hia-native-distribution'],
            'native binder complete supplied-byte comparison differs')


def check_frontend(m, source, derivation, documents, rows, capture, bootstrap_raw, bootstrap):
    retained, frontend = m.retained, m.frontend
    author, report = documents['authoring'], documents['frontend']
    require(author['normal_source_imports'] is True and author['native_executed'] is False,
            'current normal-source author was not observed')
    names = {frontend.SOURCE_PREFIX + role + '.hepta' for role in frontend.DIRECT_ROLES}
    require(set(author['outputs']) == names, 'complete five-role author output inventory differs')
    for name, expected in author['author_inputs'].items():
        source.read(name, expected)
        require(source.inputs[name] == expected, 'author source Git row differs: ' + name)
    for name in names:
        require(author['outputs'][name]['checked_in_bytes_equal'] is True,
                'author output did not equal the committed HIA source')
        source.read(name, author['outputs'][name])
    recapture(capture, author['capture'], source=source.root)
    require(report['bootstrap_manifest'] == {'path': str(derivation / 'bootstrap/manifest.json'), **pin(bootstrap_raw)}
            and report['authoring_report'] == rows['authoring']
            and report['bootstrap_root_count'] == 7 and report['bootstrap_publication_count_unchanged'] == 8
            and report['additional_trust_roots'] == 0
            and report['runtime_bootstrap_separate_from_construction_roots'] is True
            and report['construction_initial_root_pins'] == retained.ORIGINAL_ROOT_PINS
            and report['native_distribution_executed'] is False,
            'frontend changed its actual author/bootstrap binding or original trust roots')
    require(type(report['iterations']) is list and len(report['iterations']) == 2,
            'exactly two independent frontend constructions required')
    results, records, used = [], [], {}
    for index, row in enumerate(report['iterations'], 1):
        products, record = read_iteration(m, source, derivation / 'frontend' / ('construction-' + str(index)),
                                           row, capture, bootstrap, author['entry_layout'])
        results.append(products)
        records.append(record)
        for name, expected in record['sources'].items():
            require(name not in used or used[name] == expected, 'independent native source pins differ')
            used[name] = expected
    require(results[0] == results[1] and report['native_sources'] == used,
            'complete independently constructed frontend products or sources differ')
    record = records[-1]
    for field in ('entry_binding', 'native_policy', 'native_sha', 'subprocess_policy'):
        require(records[0][field] == records[1][field], 'independent frontend binding changed: ' + field)
    delivery = derivation / 'frontend/frontend'
    products = {}
    for name, raw in results[0].items():
        path = delivery / 'bin' / name
        require(capture.read(path, pin(raw)) == raw and stat.S_IMODE(path.lstat().st_mode) == 0o500,
                'frontend published product bytes or mode differ')
        products[name] = {'path': 'bin/' + name, **pin(raw), 'mode': 0o500}
    sources_raw = frontend.source_manifest(used)
    require(capture.read(delivery / 'sources.hiasxm', pin(sources_raw)) == sources_raw,
            'complete frontend source manifest differs')
    raw = source.read('tools/construct_hia_native_distribution_frontend.py')
    expected = original_assignment(frontend, raw, 'document', {
        'products': products, 'manifest_raw': bootstrap_raw, 'bootstrap': bootstrap,
        'binding': record['entry_binding'], 'used': used, 'sources_raw': sources_raw,
        'record': record, 'report': report})
    manifest_raw = capture.read(delivery / 'manifest.json', report['frontend_manifest'])
    require(manifest_raw == frontend.json_bytes(expected)
            and report['frontend_manifest']['path'] == str(delivery / 'manifest.json'),
            'complete original frontend manifest bytes differ')
    recapture(capture, report['capture'])


def binding_observation(m, source, derivation, identity, capture, report):
    class CurrentBinding:
        # These are the actual original methods, with their original globals.
        # The historical initializer/main and their old domain are not called.
        document = m.publication.Observation.document
        bind_delivery = m.publication.Observation.bind_delivery

    value = CurrentBinding()
    value.source, value.output, value.identity = source, derivation, identity
    value.capture, value.report = capture, report
    return value


def bind(source, derivation, output, identity, digests, *, profile):
    require(sys.flags.isolated == 1 and sys.dont_write_bytecode and sys.flags.optimize == 0,
            'binding requires the isolated original import discipline')
    m = modules()
    retained = m.retained
    require(profile == PROFILE, 'explicit current source profile required')
    source, derivation = retained.physical(source, True), retained.physical(derivation, True)
    output = retained.physical(output)
    require(source == ROOT and retained.git_identity(source) == identity
            and identity['tracked_status'] == '', 'exact clean current Git source required')
    require(not derivation.is_relative_to(source) and not source.is_relative_to(derivation),
            'derivation overlaps source')
    for path in (derivation / 'delivery', derivation / 'delivery.tar',
                 derivation / 'delivery-manifest.json', derivation / RECEIPT, output):
        require(not path.exists() and not path.is_symlink(), 'publication output already exists: ' + str(path))
    for root in (source, derivation):
        require(not output.is_relative_to(root) and not root.is_relative_to(output),
                'portable output overlaps a current input root')
    capture = retained.Capture()
    selected = retained.Source(source, identity['head'], capture)
    require(selected.read(SELF) == EXECUTED_SOURCE, 'executing publication observer differs')
    selected.read(TEST)
    declarations = m.export.preparation._source_files(selected.read('tools/hia_selfhost_contract.py'))
    manifest = selected.read('MANIFEST.in').decode().splitlines()
    require(all(declarations.count(name) == 1 and manifest.count('include ' + name) == 1
                for name in (SELF, TEST)), 'publication support is not registered exactly once')
    checked_readers(m, selected.read)
    report = {'schema': SCHEMA, 'passed': False, 'status': 'reading-current-reports',
        'source': str(source), 'source_before': identity, 'source_after': None,
        'source_profile': PROFILE, 'native_source_count': 1884,
        'original_nine_stage_cli_executed': False,
        'scope': 'CURRENT_SIX_REPORT_READBACK_AND_THIRTEEN_PRODUCT_PUBLICATION_ONLY',
        'native_executed_by_observer': False, 'whole_cold_qualified': False,
        'whole_native_delivery_qualified': False, 'installed_worker_qualified': False,
        'retirement_qualified': False, 'historical_qualification_reused': False,
        'source_publication_performed': False, 'remote_references_changed': False,
        'retained_sources': {name: dict(zip(('bytes', 'sha256'), value)) for name, value in PINS.items()},
        'original_binding_method': 'Observation.bind_delivery',
        'original_portable_projector': 'project_hia_native_delivery.project',
        'capture': capture.rows, 'source_inputs': selected.inputs,
        'started_monotonic_ns': time.monotonic_ns()}
    try:
        documents, rows = report_inputs(m, capture, derivation, digests)
        report_scopes(source, derivation, identity, documents)
        report['actual_reports'] = rows
        bootstrap_raw, bootstrap = check_bootstrap(m, selected, derivation, documents, rows, capture)
        check_frontend(m, selected, derivation, documents, rows, capture, bootstrap_raw, bootstrap)
        for name, module in sorted(tuple(sys.modules.items())):
            if name in ('tools', 'hepta') or name.startswith(('tools.', 'hepta.')):
                filename = getattr(module, '__file__', None)
                if filename is not None:
                    path = Path(filename).absolute()
                    require(path.is_relative_to(source), 'publication import escaped current source')
                    selected.read(path.relative_to(source).as_posix())
        capture.verify()
        require(retained.git_identity(source) == identity, 'source changed before complete binding')
        report['status'] = 'binding-current-thirteen-products'
        observed = binding_observation(m, source, derivation, identity, capture, report)
        observed.bind_delivery()
        delivery_manifest = derivation / 'delivery-manifest.json'
        delivered = capture.read(delivery_manifest, report['delivery']['manifest'])
        report['status'] = 'projecting-original-portable-provenance'
        projection = m.portable.project(source, derivation, derivation / 'delivery',
                                         delivery_manifest, pin(delivered)['sha256'], output)
        require(projection['passed'] is True and len(projection['files']) == 13
                and projection['complete_inverse_bytes_equal'] is True
                and projection['all_eleven_other_members_bytes_modes_equal'] is True
                and projection['native_execution_performed'] is False
                and projection['qualification_transferred'] is False,
                'original complete portable projection did not pass')
        report['portable_projection'] = {
            'path': str(output / 'projection-report.private.json'),
            **pin(capture.read(output / 'projection-report.private.json'))}
        report['portable_files'] = projection['files']
        capture.verify()
        report['source_after'] = retained.git_identity(source)
        cache = derivation / 'scalar-workspace-publication.python-cache'
        require(report['source_after'] == identity and sys.pycache_prefix == str(cache)
                and cache.lstat().st_uid == os.getuid() and not any(cache.iterdir()),
                'terminal current source or private import cache changed')
        report.update(passed=True, status='CURRENT_THIRTEEN_PRODUCT_BINDING_AND_PROJECTION_PASS',
                      actual_original_readers_replayed=True, native_product_count=10,
                      complete_publication_member_count=13, source_and_inputs_unchanged=True)
    except BaseException:
        report['error'] = traceback.format_exc()
        raise
    finally:
        report['elapsed_ns'] = time.monotonic_ns() - report['started_monotonic_ns']
        retained.create(derivation / RECEIPT, retained.json_bytes(report), 0o400)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'derivation', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    for name in ('expected-head', 'expected-tree', 'source-profile'):
        parser.add_argument('--' + name, required=True)
    for name, _ in REPORTS:
        parser.add_argument('--' + name + '-sha256', required=True)
    args = parser.parse_args()
    require(sys.flags.isolated == 1 and sys.dont_write_bytecode and sys.flags.optimize == 0,
            'run with isolated Python -I -B and no optimization')
    require(sys.platform == 'linux' and os.uname().machine == 'x86_64',
            'original Linux x86-64 publication domain required')
    require(all(re.fullmatch('[0-9a-f]{40}', value)
                for value in (args.expected_head, args.expected_tree)), 'exact source identities required')
    for path in (args.source, args.derivation, args.output):
        require(path.is_absolute() and '..' not in path.parts, 'absolute physical paths required')
        for parent in path.parents:
            require(stat.S_ISDIR(parent.lstat().st_mode), 'path has a redirected ancestor')
    require(args.source == ROOT and stat.S_ISDIR(args.derivation.lstat().st_mode),
            'actual source and derivation directories required')
    cache = args.derivation / 'scalar-workspace-publication.python-cache'
    cache.mkdir(mode=0o700, exist_ok=False)
    require(cache.lstat().st_uid == os.getuid() and not any(cache.iterdir()),
            'private import cache is not newly empty')
    sys.pycache_prefix = str(cache)
    sys.path.insert(0, str(ROOT))
    result = bind(args.source, args.derivation, args.output,
        {'head': args.expected_head, 'tree': args.expected_tree, 'tracked_status': ''},
        {name: getattr(args, name + '_sha256') for name, _ in REPORTS}, profile=args.source_profile)
    require(sys.pycache_prefix == str(cache) and not any(cache.iterdir()),
            'publication changed its private import cache')
    print('SCALAR_WORKSPACE_THIRTEEN_PRODUCT_BINDING_PASS',
          result['complete_publication_member_count'], result['portable_projection']['sha256'], flush=True)


if __name__ == '__main__':
    main()
