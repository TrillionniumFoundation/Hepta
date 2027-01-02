#!/usr/bin/env python3
"""Read original generation evidence; never import or execute project code."""
import hashlib
import json
import pathlib
import re
import stat
import time
import zipfile

BASE = pathlib.Path('/tmp/hia-52ab-first-generation-originals-recovered-a79e-r1')
OUT = pathlib.Path(__file__).resolve().parent
ARCHIVE = BASE / 'HIA_Core_52ab_Cloud143_53283274736_Original.zip'
SEED = '52abf18337fa6650d2d9303e1ed0f7a3b9aab21d'
SEED_TREE = '24ef9b042f918571ae814a56b1b8a9fe68b13e7c'
CHILD = '1337716066e554d695eae8027691028d0b4f8ddf'
CHILD_TREE = '787057c02a72c3534f6d97626b0cac57fcfd595c'

def sha(data):
    return hashlib.sha256(data).hexdigest()

def git_hash(kind, data):
    return hashlib.sha1(kind.encode() + b' ' + str(len(data)).encode() + b'\0' + data).hexdigest()

def pin(data):
    return {'bytes': len(data), 'sha256': sha(data), 'git_blob': git_hash('blob', data)}

def require(value, message):
    if not value:
        raise AssertionError(message)

def verify_pin(data, expected, name):
    actual = pin(data)
    require(all(actual[key] == expected[key] for key in actual), 'raw pin differs: ' + name)
    return actual

def tree_hash(rows):
    root = {}
    for row in rows:
        parts = row['path'].split('/')
        require(parts and all(x not in ('', '.', '..') for x in parts), 'invalid source path')
        here = root
        for part in parts[:-1]:
            here = here.setdefault(part, {})
            require(isinstance(here, dict), 'tree/file path collision')
        require(parts[-1] not in here, 'duplicate source path')
        here[parts[-1]] = (row['mode'], row['git_blob'])

    def digest(node):
        entries = []
        for name, value in node.items():
            mode, oid = ('40000', digest(value)) if isinstance(value, dict) else value
            order = name.encode() + (b'/' if isinstance(value, dict) else b'')
            entries.append((order, mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(oid)))
        return git_hash('tree', b''.join(value for _, value in sorted(entries)))
    return digest(root)

def main():
    started = time.monotonic()
    archive_bytes = ARCHIVE.read_bytes()
    require(len(archive_bytes) == 14406441 and sha(archive_bytes) == 'fb3a560b441f64d63633e8b9efc8558a4da836006e22c26af021ecc32cee83da', 'archive differs')
    manifest_raw = (BASE / 'GIT_ORIGINALS_MANIFEST.json').read_bytes()
    require(len(manifest_raw) == 312191 and sha(manifest_raw) == '0720fec801e86cf25253eb08abb1d71ad7db3159dd2d97f29a4ad70935ad2200', 'manifest differs')
    manifest = json.loads(manifest_raw)
    frozen = json.loads((BASE / 'FROZEN_INPUT.json').read_bytes())
    expected_seed = json.loads((BASE / 'EXPECTED_SEED_ROWS.json').read_bytes())
    require(manifest['source_seed'] == SEED and manifest['source_seed_tree'] == SEED_TREE, 'manifest seed binding')
    require(manifest['generated_source_tree'] == CHILD_TREE, 'manifest generated binding')
    require(manifest['refs_updated'] is False, 'unexpected generation ref mutation')
    require(len(manifest['files']) == manifest['original_file_count'] == 113, 'original file domain')
    require(sum(x['bytes'] for x in manifest['files']) == manifest['original_bytes'] == 61378310, 'original byte domain')
    require(manifest['publication_bookends']['equal'] is True, 'publication bookends')
    checks = []
    with zipfile.ZipFile(ARCHIVE) as z:
        info = z.infolist()
        names = [x.filename for x in info]
        require(len(names) == len(set(names)) == 117, 'archive member domain')
        require(sum(x.file_size for x in info) == 86939149, 'archive expanded size')
        require(z.testzip() is None, 'archive CRC')
        original_rows = {x['path']: x for x in manifest['files']}
        require(len(original_rows) == 113 and set(original_rows).issubset(names), 'manifest member domain')
        extras = set(names) - set(original_rows)
        require(extras == {'git-object-publication/FULL_GENERATED_GIT_TREE_READBACK.json', 'git-object-publication/RESULT.json', 'git-object-publication/SOURCE_TOOLS_AFTER.json', 'git-object-publication/SOURCE_TOOLS_BEFORE.json'}, 'unexpected publisher members')
        member_pins = []
        for item in info:
            data = z.read(item)
            actual = pin(data)
            if item.filename in original_rows:
                verify_pin(data, original_rows[item.filename], item.filename)
                n9 = original_rows[item.filename]['native9']
                require(all(type(v) is int for v in n9.values()) and n9['st_size'] == len(data), 'native9 raw integer/size domain')
                require(stat.S_ISREG(n9['st_mode']), 'original regular file domain')
            member_pins.append({'path': item.filename, **actual})

        def read(name):
            return json.loads(z.read(name))

        index = read('ARTIFACT_INDEX.json')
        require(len(index['files']) == 111, 'artifact index domain')
        for row in index['files']:
            verify_pin(z.read(row['path']), row, row['path'])
        prep = read('prepare/REPORT.json')
        maintenance = read('maintenance/REPORT.json')
        final = read('FINAL.json')
        result = read('git-object-publication/RESULT.json')
        for label, report in [('prepare', prep), ('maintenance', maintenance), ('final', final), ('publication', result)]:
            require(report['status'] == 'PASS' and report['closure_failures'] == [], label + ' failure')
        require(prep['head'] == SEED and prep['tree'] == SEED_TREE, 'preparation binding')
        require(result['seed'] == SEED and result['source_commit'] == CHILD and result['source_tree'] == CHILD_TREE, 'actual publication binding')
        require(result['refs_updated'] is False and result['source_qualification_inherited'] is False, 'publication qualification boundary')
        require(prep['budget_seconds'] == 180 and prep['elapsed_seconds'] < 180, 'prepare budget')
        require(maintenance['budget_seconds'] == 1800 and maintenance['elapsed_seconds'] < 1800, 'maintenance budget')
        require(final['whole_budget_seconds'] == 2040 and final['cleanup_seconds'] == 3 and final['elapsed_seconds'] < 2040, 'whole budget')
        require(result['metadata_budget_seconds'] == 600 and result['elapsed_seconds'] < 600, 'publisher budget')
        for flag in ['native_execution_qualified', 'formal_qualified', 'release_qualified', 'source_ref_moved', 'historical_job_replayed', 'optimized_direct_module_tests_executed', 'optimized_direct_native_execution_qualified']:
            require(final[flag] is False, 'unexpected qualification: ' + flag)
        require(final['optimized_direct_module_discovery_complete'] is True, 'optimized discovery incomplete')
        require(final['optimized_direct_module_natural_count'] == 44 and final['optimized_direct_native_discovered_count'] == 31 and final['optimized_direct_source_discovered_count'] == 13, 'optimized module natural domain')

        command_rows = []
        for section, report, count in [('prepare', prep, 13), ('maintenance', maintenance, 15)]:
            require(len(report['commands']) == count, 'command count: ' + section)
            for record in report['commands']:
                require(type(record['returncode']) is int and record['returncode'] == 0, 'command return: ' + record['label'])
                require(0 <= record['elapsed_seconds'] < record['budget_seconds'], 'command budget: ' + record['label'])
                for stream in ['stdout', 'stderr']:
                    name = section + '/' + record['label'] + '.' + stream
                    verify_pin(z.read(name), record[stream], name)
                command_rows.append({'section': section, 'label': record['label'], 'returncode': record['returncode'], 'elapsed_seconds': record['elapsed_seconds'], 'budget_seconds': record['budget_seconds']})
        labels = [x['label'] for x in maintenance['commands']]
        require(labels == ['refresh', 'related-discovery', 'related-full', 'cli-source-discovery', 'cli-source-full', 'cli-module-discovery', 'proof-source-discovery', 'proof-source-full', 'source-map-source-discovery', 'source-map-source-full', 'source-map-module-discovery', 'json-spans-source-discovery', 'json-spans-source-full', 'json-spans-module-discovery', 'optimized-direct-module-discovery'], 'command order')
        refresh = read('maintenance/REFRESH_REPORT.json')
        require(refresh['status'] == 'CURRENT' and refresh['mode'] == 'write', 'refresh result')
        authors = refresh['author_records']
        require(len(authors) == len(frozen['expected_commands']) == 143, 'author domain')
        require(read('maintenance/ORIGINAL_COMMANDS.json') == frozen['expected_commands'], 'frozen author argv')
        for author, expected in zip(authors, frozen['expected_commands'], strict=True):
            require([author['stage'], author['arguments']] == expected and type(author['returncode']) is int and author['returncode'] == 0, 'author command/result')
            require(isinstance(author['stdout'], str) and isinstance(author['stderr'], str), 'full author streams')

        source_groups = []
        for prefix, key, expected_count in [('related', 'related', 144), ('cli-source', 'cli_source', 28), ('proof-source', 'proof_source', 24), ('source-map-source', 'source_map_source', 69), ('json-spans-source', 'json_spans_source', 11)]:
            discovery = read('maintenance/' + prefix + '-discovery.stdout')
            ids = discovery['ids']
            require(len(ids) == len(set(ids)) == discovery['count'] == expected_count, 'source discovery: ' + prefix)
            verify_pin(z.read('maintenance/' + prefix + '-discovery.stdout'), maintenance[key + '_natural_ids'], 'source IDs/report: ' + prefix)
            log = z.read('maintenance/' + prefix + '-full.stderr').decode('utf-8')
            headers = list(re.finditer(r'^\w+ \((tests\.[^\n]+)\) \.\.\. ', log, re.MULTILINE))
            executed = [header.group(1) for header in headers]
            require(executed == ids, 'actual natural IDs/order: ' + prefix)
            for index, header in enumerate(headers):
                end = headers[index + 1].start() if index + 1 < len(headers) else log.index('\n----------------------------------------------------------------------', header.end())
                require(log[header.end():end].strip().endswith('ok'), 'non-passing natural test status: ' + header.group(1))
            require(re.search(r'\nRan ' + str(expected_count) + r' tests in [0-9.]+s\n\nOK\n?$', log) is not None, 'complete strict gate result: ' + prefix)
            require(not re.search(r'\.\.\. (?:skipped|ERROR|FAIL|expected failure|unexpected success)', log), 'non-passing source test')
            source_groups.append({'label': prefix, 'count': expected_count, 'ids': ids, 'all_executed': True, 'all_passed': True})
        for prefix, expected_key, count in [('cli-module', 'cli_expected_module_ids', 69), ('source-map-module', 'source_map_expected_module_ids', 91), ('json-spans-module', 'json_spans_expected_module_ids', 14), ('optimized-direct-module', 'optimized_direct_expected_module_ids', 44)]:
            discovery = read('maintenance/' + prefix + '-discovery.stdout')
            require(discovery['ids'] == frozen[expected_key] and discovery['count'] == count and len(set(discovery['ids'])) == count, 'module discovery: ' + prefix)

        bookends = []
        for section in ['prepare', 'maintenance']:
            for domain in ['INPUTS', 'MAPPINGS', 'python_base', 'python_prefix', 'source']:
                before = read(section + '/' + domain + '_BEFORE.json')
                after = read(section + '/' + domain + '_AFTER.json')
                if section == 'maintenance' and domain == 'source':
                    bm = {x['path']: x for x in before}
                    am = {x['path']: x for x in after}
                    require(len(bm) == len(before) and len(am) == len(after) and set(bm) == set(am), 'source bookend domain')
                    changes = sorted(k for k in bm if bm[k] != am[k])
                    require(changes == ['docs', 'docs/HIA_SELFHOST_CORE_SUPPORT.json'], 'source bookend unauthorized change')
                    bookends.append({'section': section, 'domain': domain, 'count': len(before), 'authorized_changes': changes})
                else:
                    require(before == after, 'bookend change: ' + section + '/' + domain)
                    bookends.append({'section': section, 'domain': domain, 'count': len(before), 'equal': True})
            report = prep if section == 'prepare' else maintenance
            for when in ['before', 'after']:
                for domain, expected in report[when].items():
                    name = section + '/' + domain + '_' + when.upper() + '.json'
                    verify_pin(z.read(name), expected, name)

        owners = []
        for section, budget in [('prepare', 180), ('maintenance', 1800)]:
            owner = read(section + '/owner.json')
            require(owner['status'] == 'OWNED_PROCESS_COMPLETED' and type(owner['returncode']) is int and owner['returncode'] == 0, 'owner result')
            require(owner['timed_out'] is False and owner['exit_observed_before_deadline'] is True, 'owner deadline')
            require(owner['qualification_seconds'] == budget and owner['cleanup_seconds'] == 3, 'owner budget')
            cleanup = owner['cleanup']
            require(cleanup['attempted'] is True and cleanup['complete'] is True and cleanup['observed_echild'] is True and cleanup['leader_reaped'] is True, 'owner closure')
            require(cleanup['deadline_exceeded'] is False and cleanup['errors'] == [] and cleanup['remaining_direct_children'] == [], 'owner cleanup error')
            require(owner['event_overflow'] is False, 'owner event overflow')
            owners.append({'section': section, 'status': owner['status'], 'qualification_seconds': budget, 'cleanup_seconds': 3, 'observed_echild': True, 'observed_children': len(owner['direct_and_adopted_children']), 'historical_descendant_inventory_complete': owner['historical_descendant_inventory_complete']})

        generated = read('maintenance/GENERATED_SOURCE_ROWS.json')
        normal = read('prepare/NORMAL_SOURCE_ROWS.json')
        require(normal == expected_seed, 'full seed rows differ')
        require(len(normal) == len(generated) == 7511, 'source domain')
        require(sum(x['bytes'] for x in generated) == 303897985, 'generated byte domain')
        require(tree_hash(normal) == SEED_TREE and tree_hash(generated) == CHILD_TREE, 'complete Git tree reconstruction')
        api_tree = read('git-object-publication/FULL_GENERATED_GIT_TREE_READBACK.json')
        require(api_tree['sha'] == CHILD_TREE and api_tree['truncated'] is False, 'actual full tree readback')
        api_rows = sorted((x['path'], x['mode'], x['sha'], x['size']) for x in api_tree['tree'] if x['type'] == 'blob')
        require(api_rows == sorted((x['path'], x['mode'], x['git_blob'], x['bytes']) for x in generated), 'full 7511 actual Git tree binding')
        before_map = {x['path']: x for x in normal}
        after_map = {x['path']: x for x in generated}
        changes = [p for p in before_map if before_map[p] != after_map[p]]
        require(changes == ['docs/HIA_SELFHOST_CORE_SUPPORT.json'], 'generated content change domain')
        files = read('maintenance/GENERATED_FILES.json')
        require(len(files) == 1 and files[0]['path'] == changes[0], 'generated complete bodies')
        for when, rows in [('before', before_map), ('after', after_map)]:
            data = files[0][when + '_utf8'].encode('utf-8')
            verify_pin(data, files[0][when], 'support ' + when)
            verify_pin(data, rows[changes[0]], 'support row ' + when)
        require(read('git-object-publication/SOURCE_TOOLS_BEFORE.json') == read('git-object-publication/SOURCE_TOOLS_AFTER.json'), 'publication tool/source bookends')
        raw_commit = z.read('prepare/RAW_COMMIT.bin')
        require(git_hash('commit', raw_commit) == SEED, 'raw seed commit')
        parent_raw = z.read('prepare/06b-source-parent-raw.stdout')
        require(git_hash('commit', parent_raw) == '3bb407c9c2f12f5ba7fb60af5e763fde2d7c491c', 'raw parent commit')
        report = {
            'schema': 'hia.root.original-generation-review.v1',
            'status': 'PASS', 'seed': SEED, 'seed_tree': SEED_TREE, 'actual_child': CHILD, 'actual_child_tree': CHILD_TREE,
            'archive': pin(archive_bytes), 'manifest': pin(manifest_raw), 'members': member_pins,
            'original_count': 113, 'archive_members': 117, 'all_crc_and_original_raw_pins_passed': True,
            'source_files': 7511, 'source_bytes': 303897985, 'complete_git_tree_reconstructed': True,
            'generated_paths': changes, 'source_groups': source_groups, 'author_count': 143,
            'commands': command_rows, 'bookends': bookends, 'owners': owners,
            'prepare_elapsed_seconds': prep['elapsed_seconds'], 'maintenance_elapsed_seconds': maintenance['elapsed_seconds'],
            'whole_elapsed_seconds': final['elapsed_seconds'], 'publisher_elapsed_seconds': result['elapsed_seconds'],
            'optimized_module': {'discovered': 44, 'source_discovered': 13, 'native_discovered': 31, 'tests_executed': False},
            'qualification': 'source maintenance and listed source controls only',
            'native_qualified': False, 'formal_qualified': False, 'release_qualified': False,
            'reader_project_executions': 0, 'reader_smt_executions': 0, 'reader_native_executions': 0,
            'reader_corrections': ['R1 treated the natural-ID artifact pin as an ID array; R2 validates its complete original raw bytes. The related group includes five original progress-interleaved statuses, so R2 checks each full test segment and its final ok together with the exact original order and strict 144-test OK. Two intermediate shape probes also failed before mutation; project evidence was unchanged.'],
            'reader_elapsed_seconds': time.monotonic() - started,
        }
    target = OUT / 'REVIEW.json'
    require(not target.exists(), 'review output already exists')
    target.write_text(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + '\n')
    print(json.dumps({'status': report['status'], 'review': str(target), 'pin': pin(target.read_bytes()), 'source_files': 7511, 'originals': 113, 'members': 117, 'authors': 143, 'source_group_counts': [x['count'] for x in source_groups], 'reader_elapsed_seconds': report['reader_elapsed_seconds'], 'project_executions': 0}))

if __name__ == '__main__':
    main()
