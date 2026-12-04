"""Pure data reader for retained D30 Formal/verified evidence; executes no product.

Large artifact ZIPs are range-selected, so this reader does not certify either
complete container hash or the unselected members.  The original 560-test log
ZIP is complete.  All conclusions below preserve the original claim boundaries.
"""
from pathlib import Path
from hashlib import sha256, sha1
import collections
import json
import re
import stat
import struct
import sys
import time
import zipfile
import zlib

HEAD = 'cebadcf62caa95c50ba989751963c5edc82b42de'
TREE = 'a9d166a94f1398bee7841a74c4b65b53fece69af'
COMPILER = 'acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9'
LEAN = '92c3d35b5bfaa5e0fea413a775d504cf46cd95e1345df61c2274f76779e7e023'
OBLIGATIONS = [
    ('caller_contract_nonvacuous', 'sat'),
    ('machine_memory_access_bounds', 'unsat'),
    ('sysv_stack_alignment_and_preservation', 'unsat'),
    ('all_inputs_reach_a_terminal_model_outcome', 'unsat'),
    ('core_to_final_image_return_abort_and_caller_bytes', 'unsat'),
]

def need(value, message):
    if not value:
        raise ValueError(message)

def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def strict(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            need(key not in result, 'duplicate JSON key ' + key)
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=pairs)

def stamp(path):
    s = path.stat(follow_symlinks=False)
    need(stat.S_ISREG(s.st_mode), 'input is not a regular file ' + str(path))
    return {n: getattr(s, 'st_' + n) for n in
            ('dev', 'ino', 'mode', 'uid', 'gid', 'size', 'nlink', 'mtime_ns', 'ctime_ns')}

def main(base, api, tree_path, output):
    started = time.monotonic_ns()
    consumed = {}

    def read(path):
        path = Path(path)
        before = stamp(path)
        raw = path.read_bytes()
        after = stamp(path)
        need(before == after and len(raw) == before['size'], 'read input changed ' + str(path))
        item = {'pin': pin(raw), 'stamp': before}
        if str(path) in consumed:
            need(consumed[str(path)] == item, 'repeated input changed ' + str(path))
        consumed[str(path)] = item
        return raw

    def obj(path):
        return strict(read(path))

    files = obj(tree_path)
    need(files['truncated'] is False and files['sha'] == '84329d15a34fdbc7c39f90936e6504bb4e6e2aec',
         'whole F30 source tree')
    blobs = {r['path']: r for r in files['tree'] if r['type'] == 'blob'}
    need(len(blobs) == 8603, 'whole source file count')
    sources = {}
    for path in sorted((base / 'source').rglob('*')):
        if path.is_file():
            relative = path.relative_to(base / 'source').as_posix()
            actual = pin(read(path))
            need(actual['git_blob'] == blobs[relative]['sha'] and actual['bytes'] == blobs[relative]['size'],
                 'exact unchanged F30/D30 source ' + relative)
            sources[relative] = actual

    report = {'schema': 'hepta.d30.original-formal-final-machine-independent-readback.v1',
              'head': HEAD, 'tree': TREE, 'artifact_code_executed': False,
              'new_native_experiments': False, 'source_files': sources,
              'input_source_tree': pin(read(tree_path)), 'domains': {}}
    selections = {}
    for name, count, size, digest, artifact in (
            ('formal', 116, 410981198, '0c728a89b96c5d4274678e26be64f3c3f94dea7ea4070d36f3622cf8c3b1d6de', 15893461095),
            ('verified-cold', 30, 410583873, '074c51c101c8556b252c1c6f3b2bf666fb8995be34fbce6cbd4c614fe8283d1b', 15892697515)):
        directory = base / name / 'artifact'
        central = obj(directory / 'central-inventory.json')
        selected = obj(directory / 'selected-read.json')
        wanted = obj(directory / 'selection.json')
        by_name = {r['path']: r for r in central}
        need(len(by_name) == len(central), 'unique complete central inventory')
        need(selected['archive_size'] == size and selected['artifact_executed'] is False, 'selection scope')
        rows = selected['selected']
        need(len(rows) == count and {r['path'] for r in rows} == set(wanted), 'exact complete selection')
        for row in rows:
            raw = read(directory / 'selected' / row['path'])
            actual = pin(raw)
            need(all(actual[k] == row[k] for k in actual), 'selected full bytes ' + row['path'])
            crc = format(zlib.crc32(raw) & 0xffffffff, '08x')
            need(crc == row['crc32'] == by_name[row['path']]['crc32'] and
                 row['full_crc_verified'] is True and len(raw) == by_name[row['path']]['bytes'],
                 'selected member full CRC and central size ' + row['path'])
        selections[name] = directory / 'selected'
        report['domains'][name] = {
            'artifact_id': artifact, 'official_container_bytes': size, 'official_container_sha256': digest,
            'complete_central_inventory_members': len(central),
            'complete_central_inventory_decoded_bytes': sum(r['bytes'] for r in central),
            'selected_members': rows, 'selected_member_count': count,
            'selected_decoded_bytes': sum(r['bytes'] for r in rows),
            'complete_container_independently_read': False,
            'all_unselected_members_independently_read': False,
            'full_selected_bytes_crc_sha_git_checked': True,
        }

    jobs = {}
    for name, run, job_id, conclusion in (
            ('formal', 47429008395, 145377049042, 'success'),
            ('verified', 47429008293, 145377048038, 'cancelled')):
        data = obj(api / ('d30-' + name) / 'jobs.json')
        job, = [r for r in data['jobs'] if r['id'] == job_id]
        need(job['run_id'] == run and job['head_sha'] == HEAD and job['status'] == 'completed' and
             job['conclusion'] == conclusion, 'exact original API terminal ' + name)
        log = read(base / name / 'original-job.log')
        jobs[name] = {'job': job, 'log': pin(log)}
    need(all(s['conclusion'] == 'success' for s in jobs['formal']['job']['steps']), 'Formal all actual steps')
    verified_steps = {s['number']: s for s in jobs['verified']['job']['steps']}
    need(all(verified_steps[n]['conclusion'] == 'success' for n in (7, 8, 9, 10, 11)),
         'verified completed business steps preserved despite cancelled job')
    report['original_jobs'] = jobs

    froot = selections['formal']
    formal = obj(froot / 'hia-formal-inventory/report.json')
    loaded = obj(froot / 'hia-safe-core-loaded/report.json')
    checkout = formal['source_checkout']
    need(checkout['head'] == HEAD and checkout['tree'] == TREE and checkout['status'] == '' and
         checkout['tracked_files'] == 8603, 'Formal actual clean checkout')
    need(loaded['source_before'] == loaded['source_after'] == checkout and loaded['expected_head'] == HEAD,
         'loaded source identity before/after')
    need(formal['expected_head'] == HEAD and formal['ok'] is True and
         formal['status'] == 'kernel_checked_abstract_models' and formal['theorem_count'] == len(formal['theorems']) == 114,
         'actual 114 abstract model results')
    need(len(formal['models']) == 7 and formal['positive']['returncode'] == 0 and
         len(formal['negative_mutations']) == 1 and formal['negative_mutations'][0]['returncode'] != 0,
         'model inventory positive and actual negative')
    allowed_axioms = {'propext', 'Quot.sound', 'Classical.choice'}
    need(all(set(v) <= allowed_axioms for v in formal['theorems'].values()), 'exact abstract axiom boundary')
    need(all(formal['claims'][k] is False for k in ('python_checker_soundness_proved',
         'isa_elf_abi_implementation_refinement_proved', 'whole_language_soundness_proved',
         'serialized_receipt_authorizes_execution')), 'unproved implementation boundaries remain false')
    need(formal['lean_binary_sha256'] == LEAN, 'actual Lean executable identity')
    install = obj(froot / 'hia-proof-checker/installation.json')
    need(install['lean_binary_sha256'] == LEAN and install['installed_files'] == 809, 'pinned proof installation')
    report['abstract_models'] = formal
    report['proof_installation'] = install
    selected_reports = {}
    for name, theorems, negatives in (('selected_formal', 2, 2), ('register_safety', 14, 3), ('initialization_prefix', 16, 3)):
        data = obj(froot / ('hia-' + name) / 'qualification.json')
        negative = data.get('negative_mutations', data.get('negative_controls'))
        need(data['status'] == 'passed' and data['positive']['returncode'] == 0 and
             len(data['theorems']) == theorems and len(negative) == negatives and
             all(r['returncode'] != 0 for r in negative) and data['lean_binary_sha256'] == LEAN,
             'retained selected mathematical qualification ' + name)
        if name == 'register_safety':
            need(len(data['vm_cases']) == 272, 'actual finite register comparison count')
        selected_reports[name] = data
    report['selected_mathematical_qualifications'] = selected_reports

    helpers = {}
    for domain in ('formal', 'verified-cold'):
        root = selections[domain]
        prefix = 'formal-native' if domain == 'formal' else 'verified'
        cold_name = 'hia-formal-cold' if domain == 'formal' else 'verified-native-cold'
        raw_cold = read(root / (cold_name + '.json'))
        cold = strict(raw_cold)
        generations = obj(root / (cold_name + '.generations.json'))
        need(cold['status'] == 'NATIVE_COLD_SELFHOST_REPLAY_PASS' and cold['returncode'] == 0 and
             cold['qualification_wall_limit_seconds'] == 180 and cold['cleanup_wall_limit_seconds'] == 3 and
             len(cold['source_manifest']) == 1897 and len(cold['checks']) == 14 and all(cold['checks'].values()),
             'actual successful cold report ' + domain)
        need(len(cold['phases']) == 60 and sum(p['node_count'] for p in cold['phases']) == 479882 and
             all(p['node_count'] == p['nodes_retained'] and p['returncode'] == 0 and p['sealed'] and p['cleanup_complete']
                 for p in cold['phases']), 'original full cold catalog reported')
        need(cold['generation_sha256'] == [COMPILER] * 3 and generations['source_head'] == HEAD and
             generations['native_report']['sha256'] == sha256(raw_cold).hexdigest(), 'cold generation report binding')
        owners = {}
        for kind in ('toolchain', 'cold'):
            raw = read(root / (cold_name + '.native-cold') / kind / 'process-owner.receipt')
            need(len(raw) >= 256 and raw[:8] == b'HIACOR01', 'original owner header')
            w = struct.unpack('<32Q', raw[:256])
            need(len(raw) == 256 + w[18] * 48 + w[16] * 40, 'complete owner records')
            need(w[1] == w[9] == w[10] == w[14] == w[15] == w[17] == w[21] == w[24] == 0 and
                 w[11:14] == (1, 1, 1) and w[22] == 1, 'actual original success and cleanup')
            need(w[6:8] == (180, 3000000000) and w[5] == w[4] + 180000000000 and
                 w[19] <= w[5] and w[20] == w[19] + 3000000000 and w[19] <= w[23] <= w[20] and
                 w[25:] == (4096, 16384, 65536, 1, 0, 0, 0), 'original 180/3 bounds')
            children = [struct.unpack_from('<6Q', raw, 256 + i * 48) for i in range(w[18])]
            offset = 256 + w[18] * 48
            events = [struct.unpack_from('<5Q', raw, offset + i * 40) for i in range(w[16])]
            need(len(set(c[:2] for c in children)) == len(children), 'unique PID/start identities')
            for child in children:
                need(child[1] > 0 and child[5] & 2 and any(e[0] == 2 and e[2:4] == child[:2] for e in events) and
                     any(e[0] == 5 and e[2:4] == child[:2] for e in events), 'full terminal PID/start events')
            owners[kind] = {'pin': pin(raw), 'words': w, 'children': children, 'events': events,
                            'qualification_ns': w[19] - w[4], 'cleanup_ns': w[23] - w[19],
                            'qualification_budget_seconds': 180, 'cleanup_budget_seconds': 3}
        need(owners['cold']['qualification_ns'] == cold['nested_wall_elapsed_ns'] and
             owners['cold']['cleanup_ns'] == cold['cleanup_wall_elapsed_ns'], 'owner and cold report time equality')
        report['domains'][domain]['original_cold'] = {'report': pin(raw_cold), 'source_count': 1897,
             'source_manifest': cold['source_manifest'], 'phase_catalog': cold['phases'], 'checks': cold['checks'],
             'generation_sha256': cold['generation_sha256'], 'owners': owners,
             'all_phase_archives_independently_read_in_this_review': False}
        domain_helpers = {}
        for suffix, stem, source_path in (
                ('decoder', 'safe-core-x64-decode', 'examples/hia_bootstrap/safe_core_x64_decode.hepta'),
                ('cnf', 'cnf', 'examples/hia_bootstrap/cnf.hepta')):
            directory = root / (prefix + '-' + suffix)
            manifest = obj(directory / 'manifest.json')
            build = obj(directory / 'build.json')
            receipt = obj(directory / (stem + '.receipt.json'))
            image = read(directory / (stem + '.image.bin'))
            source = read(directory / (stem + '.input.bin'))
            output_bytes = read(directory / (stem + '.output.bin'))
            need(manifest['compiler_sha256'] == COMPILER and manifest['source_sha256'] == sha256(source).hexdigest() and
                 manifest['image_sha256'] == sha256(image).hexdigest() and
                 pin(source)['git_blob'] == blobs[source_path]['sha'], 'full source/image current helper chain')
            need(build['manifest'] == manifest and build['source_manifest'] == cold['source_manifest'] and
                 build['cold_report_sha256'] == sha256(raw_cold).hexdigest() and
                 build['native_compile_receipt'] == receipt, 'complete helper build receipt binding')
            need(receipt['abi_status'] == 0 and receipt['status'] == 'returned' and receipt['fresh_native_exec'] is True and
                 receipt['produced_bytes'] == len(image) and receipt['produced_sha256'] == manifest['image_sha256'] and
                 receipt['input_bytes'] == len(source) and receipt['input_sha256'] == manifest['source_sha256'] and
                 receipt['artifact_sha256'] == COMPILER and output_bytes[:len(image)] == image and
                 receipt['output_sha256'] == sha256(output_bytes).hexdigest(), 'actual helper full input/output/produced bytes')
            need(build['production_activated'] is False and build['all_input_equivalence_proved'] is False,
                 'helper build scope not promoted')
            domain_helpers[suffix] = {'manifest': manifest, 'image': pin(image), 'source': pin(source),
                'build_report': pin(read(directory / 'build.json')), 'receipt': receipt,
                'production_activated': False, 'all_input_equivalence_proved': False}
        helpers[domain] = domain_helpers
    need(report['domains']['formal']['original_cold']['source_manifest'] ==
         report['domains']['verified-cold']['original_cold']['source_manifest'], 'same 1897 reported source domain')
    for name in ('decoder', 'cnf'):
        need(helpers['formal'][name]['image'] == helpers['verified-cold'][name]['image'] and
             helpers['formal'][name]['source'] == helpers['verified-cold'][name]['source'],
             'same actual selected helper whole bytes across two domains')
    report['actual_helpers'] = helpers

    need(loaded['ok'] is True and loaded['status'] == 'passed' and len(loaded['cases']) == 3 and
         loaded['default_release_changed'] is False and loaded['isa_implementation_soundness_proved'] is False and
         loaded['serialized_receipt_is_authority'] is False and loaded['whole_language_soundness_proved'] is False,
         'loaded qualification original boundary')
    actual_cases = []
    for name, calls in (('scalar_add', 64), ('guarded_update', 262), ('read_byte', 65)):
        directory = froot / 'hia-safe-core-loaded' / name
        data = obj(directory / 'result.json')
        aggregate, = [c for c in loaded['cases'] if c['case'] == name]
        need(data == aggregate, 'complete per-case and aggregate equality')
        object_raw = read(directory / 'candidate.o')
        final_raw = read(directory / 'candidate.so')
        source_raw = read(directory / 'source.core.hepta')
        validation = data['validation']
        before = data['loaded_before']
        need(before == data['loaded_after'] and data['resources_closed'] is True, 'whole loaded before/after and closure')
        need(data['finite_observation'] == {'native_calls': calls, 'status': 'passed',
             'whole_domain_native_execution_claimed': False}, 'finite actual calls')
        need(data['source_sha256'] == sha256(source_raw).hexdigest() and
             validation['image_binding']['object_sha256'] == sha256(object_raw).hexdigest() and
             validation['image_binding']['final_image_sha256'] == sha256(final_raw).hexdigest() and
             before['image_binding'] == validation['image_binding'], 'actual final/object byte identities across checker and loader')
        need(validation['ok'] is True and validation['complete'] is True and
             validation['validation_mode'] == 'independent_supplied_bytes' and
             validation['checker']['producer_reemission_used'] is False, 'fresh independent final byte validation recorded')
        need(validation['claims']['python_checker_soundness_proved'] is False and
             validation['claims']['machine_checked_isa_refinement_proved'] is False and
             validation['claims']['serialized_receipt_authorizes_execution'] is False,
             'actual checker model claims not promoted')
        need(before['exact_live_executable_bytes_observed'] is True and before['exact_sealed_file_bytes_observed'] is True and
             before['loaded_mapping']['seals'] == 15 and before['loaded_mapping']['file_bytes'] == len(final_raw),
             'recorded actual sealed image equality')
        eh = struct.unpack_from('<16sHHIQQQIHHHHHH', final_raw)
        need(eh[0][:7] == b'\x7fELF\x02\x01\x01' and eh[1:4] == (3, 62, 1) and eh[9] == 56,
             'complete final ELF64 little endian x86 shared header')
        need(eh[5] + eh[9] * eh[10] <= len(final_raw), 'whole program table boundary')
        segments = [struct.unpack_from('<IIQQQQQQ', final_raw, eh[5] + i * eh[9]) for i in range(eh[10])]
        executable = [s for s in segments if s[0] == 1 and s[1] & 1]
        need(len(executable) == 1, 'single admitted executable segment')
        seg, = executable
        need(seg[1] == 5 and seg[2] + seg[5] <= len(final_raw) and seg[5] == seg[6], 'complete RX file extent')
        executable_raw = final_raw[seg[2]:seg[2] + seg[5]]
        need(before['loaded_executable_bytes'] == len(executable_raw) and
             before['loaded_executable_sha256'] == sha256(executable_raw).hexdigest(),
             'retained actual executable observation hash equals independent ELF slice')
        need(len(before['executable_ranges']) == 1 and before['executable_ranges'][0]['file_offset'] == seg[2] and
             before['executable_ranges'][0]['bytes'] == seg[5] and before['executable_ranges'][0]['permissions'] == 'r-xp',
             'actual mapping range names same complete ELF executable segment')
        entry = validation['image_binding']['entry_symbol']
        need(before['loaded_mapping']['symbols'][entry]['file_offset'] == before['entry_file_offset'] and
             seg[2] <= before['entry_file_offset'] < seg[2] + seg[5], 'resolved entry is within checked complete segment')
        need([(r['name'], r['expected']) for r in validation['obligations']] == OBLIGATIONS,
             'all five declared obligations retained')
        for obligation in validation['obligations']:
            query = read(directory / 'queries' / obligation['query_file'])
            actual_result = obj(directory / 'queries' / (obligation['query_file'] + '.result.json'))
            need(sha256(query).hexdigest() == obligation['query_sha256'] and actual_result == obligation and
                 obligation['result'] == obligation['expected'], 'whole retained obligation bytes and actual verdict')
        actual_native = validation['checker']['input_execution']['native_helpers']
        need(len(actual_native) == 2 and {h['mapped_image_sha256'] for h in actual_native} ==
             {h['image']['sha256'] for h in helpers['formal'].values()} and
             all(h['native_semantic_refinement_proved'] is False for h in actual_native),
             'actual checker helper image identity and declared semantic boundary')
        actual_cases.append({'case': name, 'object': pin(object_raw), 'final_image': pin(final_raw),
             'source': pin(source_raw), 'executable_segment': pin(executable_raw), 'result': data})
    report['actual_loaded_cases'] = actual_cases
    report['actual_loaded_finite_calls'] = sum(c['result']['finite_observation']['native_calls'] for c in actual_cases)

    zip_raw = read(base / 'verified-tests/artifact/original.zip')
    need(len(zip_raw) == 15777 and sha256(zip_raw).hexdigest() ==
         '0ea9590dea622c524b59846ee11ffcebb3adbf599456bcd11d1eb55c4d4e7b1a', 'complete test log ZIP')
    with zipfile.ZipFile(base / 'verified-tests/artifact/original.zip') as archive:
        need(archive.namelist() == ['verified-kernel-tests.log'], 'exact original test log archive inventory')
        test_log = archive.read('verified-kernel-tests.log')
    need(test_log == read(base / 'verified-tests/artifact/verified-kernel-tests.log'), 'full original test log byte equality')
    tests = re.findall(r'^([^\n]+) \(([^()]+)\) \.\.\. (ok|FAIL|ERROR|skipped[^\n]*)$', test_log.decode(), re.M)
    need(len(tests) == 560 and len({r[1] for r in tests}) == 560 and all(r[2] == 'ok' for r in tests),
         'all 560 unique actual test IDs naturally passed')
    need(re.findall(r'^Ran .*$', test_log.decode(), re.M) == ['Ran 560 tests in 299.945s'] and
         '\nOK\n' in test_log.decode(), 'original full unittest terminal')
    test_modules = sorted({r[1].rsplit('.', 2)[0] for r in tests})
    report['original_final_machine_tests'] = {'zip': pin(zip_raw), 'complete_container_independently_read': True,
         'log': pin(test_log), 'tests': [{'id': r[1], 'status': r[2]} for r in tests],
         'source_test_files': {n.replace('.', '/') + '.py': blobs[n.replace('.', '/') + '.py'] for n in test_modules},
         'original_seconds': 299.945, 'job_conclusion': 'cancelled',
         'all_test_created_candidate_images_retained_in_this_artifact': False,
         'complete_production_checker_soundness': False}
    report['remaining_obligations'] = [
        'The 114 Lean models are not a proved refinement of the Python production checker, native decoder or CNF solver.',
        'Selected mathematical exporters are hash-bound and checked but their correspondence to all current implementations is not kernel-proved.',
        'The actual final ELF and loaded bytes are connected for these three retained cases under the explicit sequential caller/loader contract.',
        'The 560-test archive retains a complete log, not every ephemeral image or a universal ISA/ELF/ABI proof.',
        'This evidence uses explicitly selected CI decoder/CNF manifests; it does not qualify an activated installed package default or Runtime worker image.',
        'The verified job remains CANCELLED even though all 560 tests and its business steps completed successfully.',
    ]
    for path, before in consumed.items():
        need(stamp(Path(path)) == before['stamp'] and pin(Path(path).read_bytes()) == before['pin'],
             'final original input custody ' + path)
    report['all_consumed_inputs'] = consumed
    report['complete_input_before_after_equal'] = True
    report['elapsed_ns'] = str(time.monotonic_ns() - started)
    report['status'] = 'PASS_READ_ONLY_EVIDENCE_BINDINGS_WITH_EXPLICIT_OPEN_PROOF_OBLIGATIONS'
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'status': report['status'], 'inputs': len(consumed), 'report': pin(output.read_bytes()),
                      'actual_loaded_cases': len(actual_cases), 'finite_calls': report['actual_loaded_finite_calls'],
                      'verified_test_count': len(tests), 'elapsed_ns': report['elapsed_ns']}, sort_keys=True))

if __name__ == '__main__':
    main(*(Path(v) for v in sys.argv[1:]))
