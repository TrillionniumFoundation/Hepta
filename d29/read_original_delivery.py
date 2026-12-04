#!/usr/bin/env python3
"""Independent data-only readback of the original F29 -> D29 delivery.

This reader never imports or executes a member of either artifact. It reads the
complete ZIPs already captured by the parent and compares the original bytes
with independently fetched Git API trees and the original recorded reports.
"""
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import struct
import sys
import tarfile
import time
import zipfile

SOURCE_HEAD = 'ab64d469e4ea90e8196cc8e2c95c499dd3e90dd9'
SOURCE_TREE = '2333c1f60b154adc8512c117bd6ca19e76b72ccf'
DELIVERY_HEAD = 'e8a5be5ee8da35f89abd7205ca7da2af1e03c105'
DELIVERY_TREE = 'b013f5220880fd9b579a657f894378d23d454f06'
RUN = 47401314448
JOB = 145280169535
ORIGINAL_ROOT = '/home/runner/work/_temp/hia-native-source-derivation/'
SOURCE_ROOT = '/home/runner/work/Hepta/Hepta/'
EXPECTED_ZIPS = {
    'delivery': (514296, 'e36e557062d5f0d900166b59c8058c7a30f6a1de1c35b8df567db76bfd6d7f27', 3),
    'evidence': (55674335, 'c968a4ca42e9c3e1f0183d1c95bb0f7603767b94bd27185af07633abfc6d4dda', 1017),
}
CHANGED = {
    'native/bootstrap/linux-x86_64/manifest.json': 'cda7f30316acdc063acd11ddc6f2a76ec4cc645d',
    'native/frontend/linux-x86_64/manifest.json': 'd5b5558010b7a114514a5ba31bf48bd2292359f2',
}


def require(condition, context):
    if not condition:
        raise AssertionError(context)


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def matches(raw, expected, context):
    actual = pin(raw)
    for key in ('bytes', 'sha256', 'git_blob'):
        if key in expected:
            require(actual[key] == expected[key], (context, key, actual[key], expected[key]))
    return actual


def strict_json(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, ('duplicate JSON key', key))
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=pairs)


def minimal_pin(value):
    return {k: value[k] for k in ('bytes', 'sha256')}


def merkle(leaves):
    root = {}
    for path, row in leaves.items():
        current = root
        parts = path.split('/')
        require(all(p not in ('', '.', '..') for p in parts), path)
        for part in parts[:-1]:
            current = current.setdefault(part, {})
        require(parts[-1] not in current, path)
        current[parts[-1]] = (row['mode'], row['sha'])
    def tree(node):
        entries = []
        for name, value in node.items():
            is_dir = isinstance(value, dict)
            mode, sha = ('40000', tree(value)) if is_dir else value
            entries.append((name.encode() + (b'/' if is_dir else b''),
                            mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(sha)))
        raw = b''.join(row for _, row in sorted(entries))
        return hashlib.sha1(b'tree ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    return tree(root)


def main(base, own):
    start = time.monotonic_ns()
    source = own / 'source'
    api = {p.stem: strict_json(p.read_bytes()) for p in source.glob('*api.json')}
    original_run = strict_json((base / 'original-run.json').read_bytes())
    artifacts = strict_json((base / 'original-artifacts.json').read_bytes())['artifacts']
    source_commit, derived_commit = api['source-commit-api'], api['derived-commit-api']
    require(source_commit['sha'] == SOURCE_HEAD and source_commit['tree']['sha'] == SOURCE_TREE, 'source commit')
    require(derived_commit['sha'] == DELIVERY_HEAD and derived_commit['tree']['sha'] == DELIVERY_TREE, 'delivery commit')
    require([p['sha'] for p in derived_commit['parents']] == [SOURCE_HEAD], 'sole parent')
    require(original_run['id'] == RUN and original_run['head_sha'] == SOURCE_HEAD and
            original_run['run_attempt'] == 1 and original_run['conclusion'] == 'success' and
            original_run['path'] == '.github/workflows/hia-native-source-derivation.yml', 'original run')
    job_collection = api['original-job-api']
    require(job_collection['total_count'] == len(job_collection['jobs']) == 1, 'one exact original job')
    job = job_collection['jobs'][0]
    require(job['id'] == JOB and job['run_id'] == RUN and job['head_sha'] == SOURCE_HEAD and
            job['status'] == 'completed' and job['conclusion'] == 'success', 'actual original job')
    require(all(s['status'] == 'completed' and s['conclusion'] == 'success' for s in job['steps']), 'all original job steps')
    source_tree = api['f29-full-tree-api']
    require(source_tree['sha'] == SOURCE_TREE and source_tree['truncated'] is False, 'complete source tree')
    leaves = {e['path']: e for e in source_tree['tree'] if e['type'] == 'blob'}
    require(len(leaves) == 8603 and merkle(leaves) == SOURCE_TREE, 'all original source leaves Merkle')
    top = {e['path']: (e['mode'], e['type'], e['sha']) for e in source_tree['tree'] if '/' not in e['path']}
    dtop = api['derived-root-api']
    require(dtop['sha'] == DELIVERY_TREE and dtop['truncated'] is False, 'derived root API')
    dtop = {e['path']: (e['mode'], e['type'], e['sha']) for e in dtop['tree']}
    require(set(top) == set(dtop) and len(top) == 22, '22 roots unchanged namespace')
    require([k for k in top if top[k] != dtop[k]] == ['native'], 'only native root changes')
    native = api['derived-native-api']
    require(native['sha'] == dtop['native'][2] and native['truncated'] is False and len(native['tree']) == 26, 'full derived native subtree')
    native_leaves = {'native/' + e['path']: e for e in native['tree'] if e['type'] == 'blob'}

    blobs = {}
    inventories = {}
    for label, (size, digest, count) in EXPECTED_ZIPS.items():
        path = base / label / 'original.zip'
        whole = path.read_bytes()
        matches(whole, {'bytes': size, 'sha256': digest}, label + ' whole original ZIP')
        meta = next(a for a in artifacts if a['name'] == 'hia-native-source-derivation-' + label)
        require(meta['size_in_bytes'] == size and meta['digest'] == 'sha256:' + digest and
                meta['workflow_run']['id'] == RUN and meta['workflow_run']['head_sha'] == SOURCE_HEAD, 'artifact API linkage')
        rows = []
        data = {}
        with zipfile.ZipFile(io.BytesIO(whole)) as z:
            require(len(z.infolist()) == count, (label, 'member count'))
            for info in z.infolist():
                name = info.filename
                require(name not in data and not info.is_dir() and not PurePosixPath(name).is_absolute() and
                        all(p not in ('', '.', '..') for p in name.split('/')), ('member path', name))
                raw = z.read(info)  # reads complete decompressed member and verifies CRC
                require(len(raw) == info.file_size, ('member size', name))
                data[name] = raw
                rows.append({'path': name, **pin(raw), 'crc32': info.CRC, 'compressed_bytes': info.compress_size})
        blobs[label] = data
        inventories[label] = {'archive': pin(whole), 'artifact_id': meta['id'], 'members': rows,
                              'decoded_bytes': sum(x['bytes'] for x in rows), 'all_full_crc_verified': True}
    evidence, delivery = blobs['evidence'], blobs['delivery']
    require(inventories['evidence']['decoded_bytes'] == 225035285, 'all evidence bytes')
    require(set(delivery) == {'delivery.tar', 'delivery-manifest.json', 'ci-outcomes.json'}, 'exact three delivery members')
    manifest = strict_json(delivery['delivery-manifest.json'])
    outcomes = strict_json(delivery['ci-outcomes.json'])
    identity = {'head': SOURCE_HEAD, 'tree': SOURCE_TREE, 'tracked_status': ''}
    require(manifest['source'] == identity and manifest['github_run_id'] == str(RUN) and
            manifest['github_run_attempt'] == '1' and manifest['passed'] is True, 'delivery identity')
    require(outcomes['expected_head'] == SOURCE_HEAD and all(x == {'conclusion': 'success', 'outcome': 'success'} for x in outcomes['steps'].values()), 'all original outcomes')
    for document in (manifest, outcomes):
        require(document['source_derivation_only'] is True and document['production_authority_changed'] is False and
                document['whole_cold_qualified'] is False and document['whole_native_delivery_qualified'] is False,
                'qualification boundaries retained')
    require(evidence['delivery-manifest.json'] == delivery['delivery-manifest.json'] and
            evidence['ci-outcomes.json'] == delivery['ci-outcomes.json'], 'both ZIP report bytes')
    matches(delivery['delivery.tar'], manifest['archive'], 'whole tar')
    products, product_rows = {}, []
    with tarfile.open(fileobj=io.BytesIO(delivery['delivery.tar']), mode='r:') as t:
        members = t.getmembers()
        require(len(members) == len(manifest['files']) == 13, 'all 13 tar entries')
        for entry in members:
            require(entry.isfile() and entry.name in manifest['files'] and entry.name not in products, 'tar path/type')
            expected = manifest['files'][entry.name]
            raw = t.extractfile(entry).read()
            got = matches(raw, expected, entry.name)
            require(entry.mode == expected['mode'] and entry.size == expected['bytes'], 'exact tar mode/size')
            require(expected['git_mode'] == ('100755' if entry.mode & 0o111 else '100644'), 'separate Git executable semantics')
            actual = native_leaves[entry.name]
            require(actual['sha'] == got['git_blob'] and actual['mode'] == expected['git_mode'], 'derived Git complete product binding')
            require((base / 'product' / entry.name).read_bytes() == raw, 'physical extracted product byte equality')
            products[entry.name] = raw
            product_rows.append({'path': entry.name, **got, 'tar_mode': entry.mode, 'git_mode': expected['git_mode'],
                                 'parent_blob': leaves[entry.name]['sha'], 'unchanged_from_parent': leaves[entry.name]['sha'] == got['git_blob']})
    changes = {p: pin(raw)['git_blob'] for p, raw in products.items() if pin(raw)['git_blob'] != leaves[p]['sha']}
    require(changes == CHANGED and sum(r['unchanged_from_parent'] for r in product_rows) == 11, 'exact 11 retained / 2 manifests')
    all_changed = {p: row['sha'] for p, row in native_leaves.items() if (row['mode'], row['sha']) != (leaves[p]['mode'], leaves[p]['sha'])}
    require(all_changed == CHANGED and set(native_leaves) == {p for p in leaves if p.startswith('native/')}, 'no extra native path change')
    after = dict(leaves)
    for p, sha in CHANGED.items():
        after[p] = {**leaves[p], 'sha': sha}
    require(merkle(after) == DELIVERY_TREE, 'complete D29 Merkle')

    reports = {}
    for name, expected in manifest['reports'].items():
        raw = evidence[name]
        matches(raw, expected, name)
        require((base / 'evidence' / 'selected' / name).read_bytes() == raw, 'selected report is whole original')
        report = strict_json(raw)
        require(report['passed'] is True, ('original passed', name))
        for key, value in report.items():
            if key.startswith('whole_') or key in ('historical_qualification_reused', 'target_or_successor_compiler_used'):
                require(value is False, ('retained original scope flag', name, key))
        reports[name] = report
    require(len(reports) == 6, 'six original complete reports')
    pre, prep, author, build, export, frontend = (reports[n] for n in
        ('preseed/report.json', 'preparation/report.json', 'authoring/report.json', 'build/qualification.json', 'bootstrap.export.json', 'frontend/qualification.json'))

    def read_pin(row, context):
        path = row['path']
        require(path.startswith(ORIGINAL_ROOT), ('artifact path domain', context, path))
        rel = path[len(ORIGINAL_ROOT):]
        return matches(evidence[rel], row, context)

    def roots(rows, expected, context):
        require(len(rows) == len(expected) == 7, (context, 'exact seven'))
        actual = {row['name']: minimal_pin(row) for row in rows}
        require(actual == expected, (context, 'complete root pins'))
        for row in rows:
            read_pin(row, context + '/' + row['name'])
        return actual

    original_roots = strict_json(evidence['original-roots/original-roots.json'])
    require(original_roots['historical_qualification_reused'] is False, 'historical roots are inputs only')
    historical = {r['name']: minimal_pin(r) for r in original_roots['bootstrap']}
    roots(original_roots['bootstrap'], historical, 'original root bytes')
    custody = strict_json(evidence['original-roots/custody.json'])
    require(custody['source'] == identity and custody['historical_qualification_reused'] is False and len(custody['files']) == 7, 'original root custody source')
    for row in custody['files']:
        matches(evidence['original-roots/' + row['name']], row, 'original custody root')
    current = {r['name']: minimal_pin(r) for r in pre['initial_roots']}
    require(set(current) == set(historical), 'no extra trust root')
    require([k for k in current if current[k] != historical[k]] == ['hia-cold-qualification-driver'], 'only separately derived current driver')
    roots(pre['historical_bootstrap_inputs'], historical, 'preseed historical input')
    roots(pre['initial_roots'], current, 'preseed current roots')
    read_pin(pre['initial_root_receipt'], 'preseed root receipt')
    require(pre['current_source_pins_preserved'] is True and pre['python_orchestration_outside_production'] is True, 'preseed scope')

    invocation_rows = []
    def invocations(report, scope, expected_count):
        calls = report['invocations']
        require(len(calls) == expected_count, (scope, 'calls'))
        for ordinal, call in enumerate(calls):
            require(call['returncode'] == 0 and type(call['wall_elapsed_ns']) is int and call['wall_elapsed_ns'] >= 0, (scope, ordinal, 'result'))
            prefix = f"{scope}/calls/{ordinal:03d}-{call['label']}"
            stream_pins = {}
            for key, suffix in [('input', 'stdin'), ('stdout', 'stdout'), ('stderr', 'stderr')]:
                stream_pins[key] = matches(evidence[prefix + '.' + suffix + '.bin'], call[key], prefix + '/' + key)
            require(call['executable'].startswith(ORIGINAL_ROOT), 'executable domain')
            exe = call['executable'][len(ORIGINAL_ROOT):]
            exe_pin = matches(evidence[exe], call['executable_pin'], (prefix, 'whole executed input bytes'))
            invocation_rows.append({'scope': scope, 'ordinal': ordinal, 'label': call['label'], 'returncode': 0,
                                    'wall_elapsed_ns': call['wall_elapsed_ns'], 'streams': stream_pins, 'executable': exe_pin})
    invocations(pre, 'preseed', 53)
    require(len(pre['sources']) == 14 and len(pre['current_root_derivations']) == 1, 'preseed source/current root counts')
    for row in pre['products'].values():
        read_pin(row, 'preseed product')
    current_driver = pre['current_root_derivations']['hia-cold-qualification-driver']
    require(current_driver['independent_complete_byte_comparison'] is True and
            minimal_pin(current_driver['product']) == current['hia-cold-qualification-driver'], 'current driver derivation')

    source_input = strict_json(evidence['source-input/report.json'])
    require(source_input['source_before'] == source_input['source_after'] == identity and
            source_input['all_git_blob_and_descriptor_bytes_verified'] is True and
            source_input['production_authority_granted'] is False, 'original source capture')
    inputs = {r['path']: r for r in source_input['files']}
    require(len(inputs) == len(source_input['files']) == 1897 and sum(x['bytes'] for x in inputs.values()) == 343480703, 'native source domain')
    for path, row in inputs.items():
        require(row['git_blob'] == leaves[path]['sha'] and row['git_mode'] == leaves[path]['mode'] and
                row['bytes'] == leaves[path]['size'], ('1897 complete F29 Git binding', path))
    before = strict_json(evidence['preparation/before-source-pins.json'])
    after_pins = strict_json(evidence['preparation/after-source-pins.json'])
    manifest_pins = strict_json(evidence['preparation/source-manifest.json'])
    require(set(before) == set(after_pins) and len(before) == 1899 and set(manifest_pins) == set(inputs), '1897 + 2 domain')
    require(prep['source_count'] == 1897 and prep['source_bytes'] == 343480703 and prep['phase_count'] == 60 and
            prep['qualification_nodes'] == 479882 and prep['changed_sources'] == [] and
            prep['base_commit'] == SOURCE_HEAD and prep['plan_regeneration_twice_exact'] is True, 'original prepare domain/budget')
    for path, row in inputs.items():
        require(before[path] == after_pins[path] == minimal_pin(row) and manifest_pins[path] == row['sha256'], ('native source unchanged', path))
    require(set(prep['development_plan_artifacts']) == set(after_pins) - set(inputs), 'only original two extra plans')
    for path, row in prep['development_plan_artifacts'].items():
        read_pin(row, 'retained original development plan')
        require(minimal_pin(row) == after_pins[path], 'development bytes after-source-pins')
    require(len(prep['calls']) == 9, 'original nine prepare calls')
    for call in prep['calls']:
        require(call['returncode'] == 0, ('prepare call', call['label']))
        for stream in ('stdout', 'stderr'):
            matches(evidence['preparation/' + call['label'] + '.' + stream], call[stream], ('prepare raw stream', call['label'], stream))
        if 'input' in call:
            matches(evidence['preparation/contract-producer-input.hiascg'], call['input'], 'actual contract producer input')
    matches(evidence['preparation/native-contract-producer.stdout'], prep['native_contract'], 'actual native contract output')
    require(pin(evidence['preparation/native-contract-producer.stdout'])['git_blob'] == leaves['docs/HIA_SELFHOST_CORE_SUPPORT.json']['sha'], 'generated contract equals F29 Git')
    for row in (prep['source_manifest'], source_input['manifest'], build['source_manifest']):
        matches(evidence['preparation/source-manifest.hiasxm'], row, 'same full native manifest')
    require(evidence['preparation/source-manifest.hiasxm'] == evidence['build/toolchain/source.manifest.hiasxm'], 'manifest actual build bytes')
    require(author['source_before'] == author['source_after'] == identity and author['native_executed'] is False,
            'host authoring scoped separately')
    require(len(author['author_inputs']) == 80 and len(author['outputs']) == 5, 'original author input/output counts')
    for path, row in author['author_inputs'].items():
        require(row['git_blob'] == leaves[path]['sha'] and row['bytes'] == leaves[path]['size'], ('author input Git', path))
    for path, row in author['outputs'].items():
        require(row['checked_in_bytes_equal'] is True, 'original whole author comparison')
        got = matches(evidence['authoring/' + path], row, ('original generated source', path))
        require(got['git_blob'] == leaves[path]['sha'], 'whole generated source Git equality')
    require(export['source_before'] == export['source_after'] == identity and export['source_and_inputs_unchanged'] is True, 'export source custody')
    for path, row in export['source_inputs'].items():
        require(row['git_blob'] == leaves[path]['sha'] and row['bytes'] == leaves[path]['size'], ('export input Git', path))
        captured = export['capture'][SOURCE_ROOT + path]
        require(minimal_pin(captured) == minimal_pin(row) and len(captured['identity']) == 9, ('physical captured source', path))

    require(build['source_head'] == SOURCE_HEAD and build['returncode'] == 0 and build['source_count'] == 1897 and
            build['installed_count'] == len(build['installed']) == 47 and len(build['stages']) == 7 and
            build['total_nodes'] == sum(s['nodes'] for s in build['stages']) == 4852, 'original seven-stage construction')
    roots(build['bootstrap'], current, 'construction current roots')
    require(build['native_qualification_limit_seconds'] == 180 and build['native_cleanup_limit_seconds'] == 3 and
            build['native_nested_ns'] == 110337862870 and build['native_cleanup_ns'] == 9392392, 'exact original native budget/timing')
    for name, row in build['installed'].items():
        matches(evidence['build/toolchain/' + name], row, ('47 actual installed construction products', name))
    matches(evidence['build/toolchain/toolchain.manifest.hiasxm'], build['tool_manifest'], 'whole tool manifest')
    receipt = evidence['build/toolchain/build.receipt']
    matches(receipt, build['stdout'], 'original 128-byte construction output')
    require(receipt.hex() == build['stdout_hex'] and receipt[:8] == b'HIATBOK1' and
            struct.unpack('<7Q', receipt[8:64]) == (1, 7, 1897, 47, 189866, 3573, 0) and
            receipt[64:96].hex() == build['source_manifest']['sha256'] and
            receipt[96:128].hex() == build['tool_manifest']['sha256'], 'full construction receipt fields')
    stage_checks = []
    for ordinal, stage in enumerate(build['stages']):
        require(stage['id'] == ordinal, 'ordered seven stages')
        raw = evidence[f'build/toolchain/build-evidence/s{ordinal}/driver.receipt']
        journal = evidence[f'build/toolchain/build-evidence/s{ordinal}/evidence.hiaqj']
        matches(raw, stage['receipt'], 'whole stage receipt')
        matches(journal, stage['journal'], 'whole stage journal')
        require(raw[:8] == b'HIAQOK01' and len(raw) == 64, 'stage receipt schema')
        _, nodes, plan_bytes, journal_bytes = struct.unpack('<4Q', raw[:32])
        require(nodes == stage['nodes'] and journal_bytes == len(journal) and raw[32:].hex() == pin(journal)['sha256'], 'stage raw receipt links whole journal')
        stage_checks.append({**stage, 'plan_bytes_recorded': plan_bytes, 'full_journal_crc_sha_verified': True,
                             'plan_raw_not_in_this_artifact': True, 'journal_semantics_not_reexecuted': True})

    owner = evidence['build/toolchain/process-owner.receipt']
    matches(owner, build['owner_receipt'], 'whole original native owner')
    w = struct.unpack('<32Q', owner[:256])
    require(owner[:8] == b'HIACOR01' and len(owner) == 256 + 48 * w[18] + 40 * w[16], 'exact native owner length')
    require(w[1] == w[9] == w[10] == w[14] == w[15] == w[17] == w[21] == w[24] == 0 and
            w[11:14] == (1, 1, 1) and w[22] == 1, 'owner success/reaped/ECHILD/empty')
    require(w[6:8] == (180, 3000000000) and w[5] == w[4] + 180000000000 and
            w[20] == w[19] + 3000000000 and w[19] <= w[23] <= w[20] and
            w[19] - w[4] == build['native_nested_ns'] and w[23] - w[19] == build['native_cleanup_ns'] and
            w[25:] == (4096, 16384, 65536, 1, 0, 0, 0), 'owner original deadlines and bounds')
    children = [struct.unpack_from('<6Q', owner, 256 + i * 48) for i in range(w[18])]
    at = 256 + w[18] * 48
    events = [struct.unpack_from('<5Q', owner, at + i * 40) for i in range(w[16])]
    require(len({(c[0], c[1]) for c in children}) == len(children), 'unique PID/start identities')
    for child in children:
        require(child[1] > 0 and child[5] & 2 and any(e[0] == 2 and e[2:4] == child[:2] for e in events) and
                any(e[0] == 5 and e[2:4] == child[:2] for e in events), 'full original PID/start terminal pair')
    trace = evidence['build/execution.trace']
    matches(trace, build['execution_trace'], 'complete original exec trace')
    exec_lines = [line for line in trace.decode().splitlines() if ' execve(' in line or ' execveat(' in line]
    require(sum(' execve(' in x for x in exec_lines) == build['execve'] == 1 and
            sum(' execveat(' in x for x in exec_lines) == build['execveat'] == 887, 'complete actual exec call counts')
    require(all(not re.search(r'(?:["/])(python[\w.\-]*|gcc|cc|clang|g\+\+|rustc|as|ld|objcopy)(?:["/])', x) for x in exec_lines), 'no observed Python/host compiler exec')
    require(build['no_python_or_host_compiler_descendant'] is True, 'original trace observer claim')
    for key in ('all_seven_current_roots_source_rebuilt_equal', 'eighth_entry_source_rebuilt_equal',
                'source_bootstrap_entry_source_rebuilt_equal'):
        require(export[key] is True, ('original source rebuild comparison', key))
    require(export['additional_trust_roots'] == 0 and export['bootstrap_root_count'] == 7 and
            export['bootstrap_publication_count_unchanged'] == 8 and export['original_preseed_invocations'] == 53 and
            export['original_stages'] == build['stages'], 'bootstrap original trust/scope')
    for row in export['original_reports'].values():
        read_pin(row, 'bootstrap uses actual original reports')
    for name, row in export['executables'].items():
        raw = evidence['bootstrap/' + row['path']]
        matches(raw, row, 'original export binary')
        require(raw == products['native/bootstrap/linux-x86_64/' + row['path']] == evidence['build/toolchain/' + name], 'actual constructed/exported/delivered full bytes')
    require(evidence['bootstrap/manifest.json'] == products['native/bootstrap/linux-x86_64/manifest.json'], 'bootstrap manifest bytes')

    require(frontend['source_before'] == frontend['source_after'] == identity and frontend['source_and_inputs_unchanged'] is True and
            frontend['additional_trust_roots'] == 0 and frontend['bootstrap_root_count'] == 7 and
            frontend['bootstrap_publication_count_unchanged'] == 8 and frontend['independent_rebuilds'] == 2 and
            frontend['complete_product_bytes_equal'] is True and frontend['runtime_bootstrap_separate_from_construction_roots'] is True and
            frontend['construction_initial_root_pins'] == historical and frontend['native_distribution_executed'] is False,
            'frontend exact trust root and qualification boundary')
    read_pin(frontend['construction_initial_root_receipt'], 'frontend original seven-root receipt')
    require(len(frontend['native_sources']) == 14 and len(frontend['iterations']) == 2, 'frontend exact source/rebuild counts')
    frontend_checks = []
    first_products = None
    for ordinal, row in enumerate(frontend['iterations'], 1):
        read_pin(row, 'whole frontend original iteration report')
        scope = f'frontend/construction-{ordinal}'
        rep = strict_json(evidence[scope + '/report.json'])
        require(rep['passed'] is True and rep['bootstrap_root_count'] == 7 and rep['source_inputs_preserved'] is True and
                rep['native_distribution_execution_claimed'] is False and rep['historical_qualification_reused'] is False and
                rep['target_or_successor_compiler_used_for_compilation'] is False, 'frontend iteration original assertions')
        roots(rep['initial_roots'], historical, 'frontend historical construction inputs')
        invocations(rep, scope, 55)
        got_products = {}
        for name, product in rep['products'].items():
            read_pin(product, 'full frontend iteration product')
            raw = evidence[scope + '/products/' + name]
            matches(raw, row['products'][name], 'top report product linkage')
            require(raw == products['native/frontend/linux-x86_64/bin/' + name], 'frontend iteration equals entire delivery')
            got_products[name] = raw
        if first_products is None:
            first_products = got_products
        else:
            require(got_products == first_products, 'two complete original frontend rebuilds byte equal')
        frontend_checks.append({'ordinal': ordinal, 'report': pin(evidence[scope + '/report.json']),
                                'invocations': 55, 'products': {n: pin(b) for n, b in got_products.items()}})
    for path, raw in products.items():
        if path.startswith('native/frontend/'):
            require(raw == evidence['frontend/frontend/' + path.split('native/frontend/linux-x86_64/', 1)[1]], 'complete frontend package byte equality')

    source_pins = {str(p.relative_to(own)): pin(p.read_bytes()) for p in sorted(source.glob('*')) if p.is_file()}
    report = {
        'schema': 'hepta.d29.independent-original-delivery-review.v1', 'result': 'SOURCE_DELIVERY_GO',
        'reader': pin(Path(__file__).read_bytes()), 'source_inputs': source_pins,
        'source': identity, 'delivery_candidate': {'head': DELIVERY_HEAD, 'tree': DELIVERY_TREE, 'sole_parent': SOURCE_HEAD},
        'original_run': {'id': RUN, 'job_id': JOB, 'attempt': 1, 'conclusion': original_run['conclusion'], 'steps': job['steps'],
                         'job_api': pin((source / 'original-job-api.json').read_bytes()),
                         'full_job_log': pin((base / 'original-job.log').read_bytes()),
                         'run_api': pin((base / 'original-run.json').read_bytes())},
        'zip_inventories': inventories, 'delivery_tar': pin(delivery['delivery.tar']), 'delivery_files': product_rows,
        'complete_source_tree_leaves': len(leaves), 'complete_source_tree_recomputed': SOURCE_TREE,
        'complete_delivery_tree_recomputed': DELIVERY_TREE, 'exact_changed_paths': CHANGED,
        'original_reports': {n: pin(evidence[n]) for n in reports},
        'native_source': {'files': len(inputs), 'bytes': sum(x['bytes'] for x in inputs.values()),
                          'complete_F29_Git_bindings': True, 'original_physical_capture_report': pin(evidence['source-input/report.json']),
                          'physical_source_reobserved_by_this_reader': False},
        'prepare': {'calls': prep['calls'], 'native_source_unchanged': True,
                    'development_plan_artifacts': prep['development_plan_artifacts'],
                    'complete_actual_native_contract': pin(evidence['preparation/native-contract-producer.stdout'])},
        'historical_seven_roots': historical, 'current_seven_roots': current,
        'root_boundary': 'The 515477-byte historical construction driver and 363045-byte current runtime driver are explicitly distinct; both complete bytes were read in their recorded roles.',
        'all_163_original_invocation_streams_and_executables': invocation_rows,
        'construction': {'budget_seconds': 180, 'cleanup_budget_seconds': 3, 'actual_ns': build['native_nested_ns'],
                         'cleanup_ns': build['native_cleanup_ns'], 'installed_count': 47, 'nodes': 4852,
                         'stages': stage_checks, 'owner_pin': pin(owner), 'owner_words': w,
                         'children': children, 'events': events, 'exact_PID_starttime_terminal_pairs': True,
                         'trace': pin(trace), 'observed_execve': 1, 'observed_execveat': 887,
                         'no_observed_Python_or_host_compiler_exec': True},
        'frontend_iterations': frontend_checks, 'additional_trust_roots': 0,
        'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
        'installed_runtime_qualified': False, 'native_executed_by_this_reader': False,
        'limits': ['The original stage plans are bound by recorded hashes but are not raw members of this delivery artifact; this reader does not rerun their semantic execution.',
                   'Complete original journal bytes and receipts were read and linked; no performance, cold replay, installed runtime, or future R9 qualification is inferred.',
                   'The original physical source observations are retained reports bound to exact Git identities; this local reader does not claim to have re-observed the Actions filesystem.'],
        'elapsed_ns': time.monotonic_ns() - start,
    }
    return report


if __name__ == '__main__':
    base, own, output = map(Path, sys.argv[1:])
    result = main(base, own)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'result': result['result'], 'elapsed_ns': result['elapsed_ns'], 'report': pin(output.read_bytes()),
                      'members': {k: len(v['members']) for k, v in result['zip_inventories'].items()},
                      'delivery_candidate': result['delivery_candidate']}))
