#!/usr/bin/env python3
"""Reproduce the explicit public whitelist for the 7eaedf component run.

The input archive is PRIVATE. This script emits only selected fields and sample
values; no owner capability, local home path, absolute live address or raw log
is copied into the output. It performs no compilation, native call or sampling.
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import tarfile

SOURCE = '7eaedf009edb171847f859cd57a4a247e9fd2661'
TREE = 'f196cf96a59ce126c989aae0b9f382cc07d0bc19'
PARENT = '8d722678bec9c7d55c5b30b2e94015191ef65204'
ARCHIVE_SHA = 'eb73436bd13cfa55567df4a74ea324202f442b2f0a729c663dca062e1beb973c'
ARCHIVE_BYTES = 5025404
PREFIX = 'campaign-public-7eaedf009edb-v2'

def sha(b):
    return hashlib.sha256(b).hexdigest()

def pin(b):
    return {'bytes': len(b), 'sha256': sha(b)}

def unique(pairs):
    result = {}
    for k, v in pairs:
        assert k not in result, 'duplicate key'
        result[k] = v
    return result

def document(raw):
    return json.loads(raw, object_pairs_hook=unique,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))

def keep(row, names):
    return {k: row[k] for k in names}

def sample(row):
    assert set(row) <= {'arm', 'batch', 'calls', 'checksum', 'elapsed_ns',
                        'ns_per_call', 'source_base', 'destination_base'}
    result = keep(row, ['batch', 'calls', 'checksum', 'elapsed_ns', 'ns_per_call'])
    if 'arm' in row:
        result['arm'] = row['arm']
    if 'source_base' in row:
        source, destination = row['source_base'], row['destination_base']
        result.update(source_mod_4096=source % 4096,
                      destination_mod_4096=destination % 4096,
                      destination_minus_source=destination - source)
    return result

def projected_rows(rows, added):
    output = []
    for row in rows:
        selected = ['arm', 'length', 'mode', 'median_ns_per_call', 'max_ns_per_call']
        selected += ['scenario_index', 'gap', 'address_order'] if added else ['phase', 'layout', 'symbol']
        item = keep(row, selected)
        assert len(row['samples']) == 21
        assert {s['batch'] for s in row['samples']} == set(range(21))
        item['samples'] = [sample(s) for s in row['samples']]
        if added:
            isa = row['isa']
            item['isa'] = keep(isa, ['ceiling', 'decoder', 'entry_symbol', 'features',
                'instruction_count', 'same_ceiling_qualified', 'scope',
                'whole_language_semantics_proved', 'outside_ceiling', 'unresolved',
                'image', 'full_closure'])
            item['isa']['declared_fatal_tails_excluded'] = len(isa['error_edges_excluded'])
            item['isa']['actual_imported_implementation_count'] = len(isa['imported_implementations'])
            item['isa']['bound_fatal_implementation_count'] = len(isa['fatal_imported_implementations'])
            assert isa['same_ceiling_qualified'] is True and not isa['outside_ceiling'] and not isa['unresolved']
            assert isa['whole_language_semantics_proved'] is False
        output.append(item)
    return output

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--raw-archive', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    raw_archive = args.raw_archive.read_bytes()
    assert len(raw_archive) == ARCHIVE_BYTES and sha(raw_archive) == ARCHIVE_SHA
    with tarfile.open(args.raw_archive) as tar:
        all_names = tar.getnames()
        manifest = document(tar.extractfile('CAMPAIGN-ARCHIVE-MANIFEST.json').read())
    members = {r['path']: r for r in manifest['members']}
    assert len(members) == len(manifest['members'])
    assert len(all_names) == len(set(all_names)) == 8076
    assert set(all_names) == set(members) | {'CAMPAIGN-ARCHIVE-MANIFEST.json'}
    selected_names = {PREFIX+'/RESULT.json', PREFIX+'/original-v7/RESULT.json',
        PREFIX+'/original-v7/original-v6/RESULT.json',
        PREFIX+'-ANALYSIS.json', PREFIX+'-readback-RESULT.json',
        PREFIX+'-readback.stdout', 'CAMPAIGN-ATTEMPT-LEDGER.json',
        'PUBLIC-FULL-PHYSICAL-SOURCE-7eaedf009edb.json'}
    data = {}
    with tarfile.open(args.raw_archive, 'r|xz') as tar:
        for item in tar:
            assert item.isfile() and not item.name.startswith('/')
            assert '..' not in PurePosixPath(item.name).parts
            raw = tar.extractfile(item).read()
            if item.name in members:
                assert pin(raw) == keep(members[item.name], ['bytes', 'sha256'])
            if item.name in selected_names:
                data[item.name] = raw
    assert set(data) == selected_names
    result = document(data[PREFIX+'/RESULT.json'])
    original = document(data[PREFIX+'/original-v7/RESULT.json'])
    analysis = document(data[PREFIX+'-ANALYSIS.json'])
    reader = document(data[PREFIX+'-readback.stdout'])
    readback = document(data[PREFIX+'-readback-RESULT.json'])
    ledger = document(data['CAMPAIGN-ATTEMPT-LEDGER.json'])
    assert result['source_commit'] == original['source_commit'] == analysis['source_commit'] == reader['source_commit'] == SOURCE
    assert result['ok'] is True and result['status'] == 'completed'
    assert reader['status'] == 'PASS_CURRENT_HOST_COMPLETE_RECORDS'
    assert (len(original['rows']), len(result['added_rows'])) == (2281, 1800)
    assert len(analysis['all_fixed_primary_pairs']) == 556
    assert reader['same_isa_primary_complete'] is True
    assert reader['agent_ndu_or_common_installation_qualified'] is False
    args.output.mkdir(parents=True, exist_ok=False)
    generated = []
    def emit(name, value, compressed=False):
        raw = (json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False)+'\n').encode()
        assert b'/home/' not in raw and b'/Users/' not in raw
        for key in ('launch_nonce', 'key_hex', 'serial', 'source_base', 'destination_base'):
            assert ('"'+key+'":').encode() not in raw
        payload = gzip.compress(raw, mtime=0) if compressed else raw
        (args.output/name).write_bytes(payload)
        if compressed:
            assert gzip.decompress(payload) == raw
        generated.append({'path': name, **pin(payload), 'uncompressed_bytes': len(raw)})

    original_rows = projected_rows(original['rows'], False)
    added_rows = projected_rows(result['added_rows'], True)
    assert sum(len(r['samples']) for r in original_rows) == 47901
    assert sum(len(r['samples']) for r in added_rows) == 37800
    emit('ORIGINAL-V7-SAMPLES.json.gz', {'source_commit': SOURCE,
        'scope': 'complete original v7 rows in recorded order; absolute live addresses projected to alignment and relative displacement',
        'cases': 2281, 'samples': 47901, 'rows': original_rows}, True)
    emit('ADDED-V8-SAMPLES.json.gz', {'source_commit': SOURCE,
        'scope': 'complete v8 rows in recorded order; actual same arena checked independently in private raw record',
        'cases': 1800, 'samples': 37800, 'rows': added_rows}, True)
    emit('FIXED-PRIMARY-PAIRS.json.gz', {'source_commit': SOURCE, 'pairs': 556,
        'selection': result['protocol']['primary_hia'],
        'ratio': 'HIA median ns / reference median ns; lower is faster',
        'rows': analysis['all_fixed_primary_pairs']}, True)

    attempts = []
    for item in ledger['attempts']:
        projected = keep(item, ['job_id', 'phase', 'created_unix_ms',
            'owner_started_unix_ms', 'owner_terminal_unix_ms', 'owner_wall_interval_ms',
            'exit_code', 'timed_out', 'cancelled', 'output_complete', 'output_durable',
            'terminal_receipt_witness_bound'])
        projected['raw_file_pins'] = {k: keep(v, ['bytes', 'sha256']) for k,v in item['raw_files'].items()}
        attempts.append(projected)
    emit('ATTEMPTS.json', {'schema': 'hia.kernel-compare-public-attempts.v1',
        'source_commit': SOURCE, 'source_tree': TREE, 'scope': '26 retained actual owner intervals through deterministic analysis; not CPU, publication or model cost',
        'cost_scope': ledger['cost_scope'], 'complete_campaign_attempts': ledger['complete_campaign_attempts'],
        'attempts': attempts, 'private_raw_ledger': pin(data['CAMPAIGN-ATTEMPT-LEDGER.json']),
        'known_failed_readonly_progress_launch': {'job_id': '1a24d40ecbc-e37d-14f85',
            'state': 'launch_unknown', 'remote_owner_directory_observed': False,
            'measurement_attempt': False, 'execution_or_duration_proved': False}})

    r6 = reader['original_v7_readback']['original_v6_readback']
    r7 = reader['original_v7_readback']
    r6_selected = keep(r6, ['ok', 'cases', 'commands', 'binaries', 'samples_checked',
        'wide_builds', 'wide_queries', 'source_files_compared', 'previous_case_bindings_preserved',
        'old_wide_objects_preserved', 'native_benchmark_observed',
        'original_command_output_binary_and_query_bytes_checked',
        'solver_original_source_library_files_checked',
        'solver_executed_python_and_native_mapping_receipt_checked',
        'solver_original_four_identity_fields_match_previous_campaign',
        'compiler_and_runtime_identities_match_previous_campaign',
        'historical_ai395_identity_qualified', 'historical_final_image_identity_qualified',
        'native_components_or_installation_qualified', 'result_sha256', 'scope'])
    r7_selected = keep(r7, ['ok', 'cases', 'samples', 'controlled_cases', 'controlled_commands',
        'controlled_samples', 'total_binaries', 'total_commands', 'same_build_libraries_reused',
        'complete_original_763_rows_preserved', 'phase_coverage',
        'all_alignments_or_physical_placements_covered', 'historical_ai395_identity_qualified',
        'native_components_or_installation_qualified', 'result_sha256', 'scope'])
    r7_selected['original_v6_readback'] = r6_selected
    r = keep(reader, ['status', 'source_commit', 'original_cases', 'original_samples',
        'added_cases', 'added_samples', 'total_cases', 'total_samples', 'primary_pairs',
        'same_isa_primary_complete', 'new_native_calls_performed',
        'historical_ai395_identity_qualified', 'agent_ndu_or_common_installation_qualified', 'raw_result'])
    r.update(original_v7_readback=r7_selected, raw_stdout=pin(data[PREFIX+'-readback.stdout']),
             owner=next(a for a in attempts if a['phase']=='public_v2_independent_readback'),
             readback=keep(readback, ['elapsed_ns', 'status', 'returncode', 'timeout_seconds', 'stdout', 'stderr', 'within_original_campaign_outer_5400s']))
    emit('READER.json', r)

    command_costs = [keep(c, ['label', 'elapsed_ns', 'returncode', 'timeout_seconds',
                            'failure', 'automatic_retry', 'bounded_original_owner_returned']) for c in result['commands']]
    assert len(command_costs) == 153
    emit('SUMMARY.json', {'schema': 'hia.kernel-compare-public-summary.v1',
        'executed_source': SOURCE, 'source_tree': TREE, 'source_parent': PARENT,
        'host': {'name': 'pocket4', 'cpu': 'AMD Ryzen AI 9 HX 370', 'architecture': 'x86_64',
                 'os': 'Linux 7.0.14-p4cred1', 'cpu_affinity': [0], 'exclusive_cpu_ownership': False},
        'status': reader['status'], 'counts': {**analysis['counts'], 'total_cases': 4081, 'total_samples': 85701},
        'protocol': result['protocol'], 'toolchains': analysis['toolchains'],
        'raw_result': pin(data[PREFIX+'/RESULT.json']),
        'original_v7_result': pin(data[PREFIX+'/original-v7/RESULT.json']),
        'original_v6_result': pin(data[PREFIX+'/original-v7/original-v6/RESULT.json']),
        'analysis': pin(data[PREFIX+'-ANALYSIS.json']),
        'source_physical_inventory': {'paths': 9000, 'bytes': 591826935, 'symlinks': 0,
            **{'receipt': pin(data['PUBLIC-FULL-PHYSICAL-SOURCE-7eaedf009edb.json'])}},
        'main_owner': next(a for a in attempts if a['phase']=='public_complete_attempt_v2'),
        'cost_ns': analysis['cost_ns'], 'nested_worker_cost_ns': analysis['nested_worker_cost_ns'],
        'independent_final_readback_ns': readback['elapsed_ns'],
        'main_plus_final_readback_ns': analysis['cost_ns']['elapsed']+readback['elapsed_ns'],
        'new_command_costs': command_costs, 'model_accounting': analysis['model_accounting'],
        'primary_groups': analysis['primary_groups'], 'qualified_added_cells': analysis['qualified_added_cells'],
        'unqualified_added_cells': analysis['unqualified_added_cells'],
        'private_full_archive': {'bytes': ARCHIVE_BYTES, 'sha256': ARCHIVE_SHA, 'members': 8076},
        'claims': {'finite_same_arena_kernel_measurements': True, 'all_fixed_primary_pairs_same_ceiling': True,
            'whole_language_semantics_proved': False, 'agent_or_ndu_comparison': False,
            'common_installed_package_qualified': False, 'historical_ai395_reader_qualified': False,
            'authoring_model_cost_measured': False, 'orchestration_model_cost_measured': False,
            'production_deployment_cost_measured': False,
            'same_ceiling_means_identical_instruction_subsets': False}})

    table = ['| Mode | C | Rust | GCC C++ | Clang C++ |', '| --- | ---: | ---: | ---: | ---: |']
    for mode in ('scalar', 'sum', 'zero', 'copy'):
        groups = {g['reference']: g for g in analysis['primary_groups'] if g['mode']==mode}
        table.append('| '+mode+' | '+' | '.join(f"{groups[ref]['geomean_ratio']:.6f}" for ref in ('c','rust','cpp-gcc-unseq','cpp-clang-unseq'))+' |')
    readme = f'''# Public source 7eaedf: complete finite kernel comparison

Executed source: `{SOURCE}`, tree `{TREE}`, sole parent `{PARENT}`.
This evidence-only delivery does not change the executed source.

The original, unchanged v7 runner completed all 2,281 cells / 47,901 samples.
The added v8 completed all 1,800 cells / 37,800 samples: 4,081 / 85,701 total.
The frozen independent current-host reader then checked the complete records,
raw output files, proof queries, compiler identities, final ELFs, loaded RX
sections, imported implementations and reconstructed reachable CFGs. All 556
predeclared primary pairs met the x86-64-v4 common ceiling; all 1,800 added cells
qualified. No cell was selected for retry or removed from these files.

## Method and scope

The named host was pocket4, AMD Ryzen AI 9 HX 370, Linux x86_64, CPU affinity 0.
Affinity is not exclusive CPU ownership. The new comparisons reuse the exact
same allocated source/destination addresses within each scenario for HIA, C,
Rust, GCC C++ and Clang C++. Input reset, prefault and controls are outside the
timed kernel interval. Three warmup batches precede 21 measured batches;
scenario and per-batch arm order use frozen shuffle seeds. The original v7
domain remains independently visible and is not relabelled as this new arena.

Both C++ implementations use actual standard algorithms and `-O3 -march=native
-std=c++20 -fopenmp-simd -fPIC -shared -fno-exceptions -fno-rtti`.
GCC is 15.2.0; Clang is 21.1.8. Final binary, compiler, assembler and linker hashes
are in SUMMARY.json. The source and proof budgets remain 120 seconds per ordinary
command and 60,000 ms per proof. All original query and command files are retained.

The ISA claim is a verified common ceiling for the declared reachable CFG with
explicit fatal-error tails excluded and measured input behavior checked. Actual
memcpy/memmove IFUNC and fatal-import GOT targets were bound to same-process
dlsym and loaded images. Whole language semantics are not proved. A common
x86-64-v4 ceiling does not mean that each HIA SSE2/AVX2/AVX512 arm and every native
compiler use identical instruction subsets.

The historical ai395-specific reader is not qualified on pocket4. Its source,
protocol and runner were preserved; the separately frozen current-host reader
checks all applicable original source, query, object, input and result bindings.
This is component evidence. It does not qualify Agent/NDU behavior, a common
installed package, production deployment or all programs in any language.

## Fixed comparison results

Each number is the geometric mean of HIA median time divided by the named
reference median time across that mode's fixed scenarios. Lower is faster.
Scalar has 1 scenario, sum 23, zero 23 and copy 92. All 556 individual pairs,
including losses, are in FIXED-PRIMARY-PAIRS.json.gz. Near-one differences are
not statistical significance claims.

{chr(10).join(table)}

HIA has higher medians than Clang C++ in 6/23 sum, 5/23 zero and 10/92 copy
scenarios; against GCC C++ it has higher medians in 4/23 zero and 11/92 copy
scenarios. The scalar median is about 19.2% higher than Rust. These outcomes
remain in the complete sample files.

## Cost and retained failures

Successful full measurement: 675.399893585 seconds. Final independent readback:
24.985940076 seconds. Their sum is 700.385833661 seconds. Nested command and
worker times are components of those parent intervals and must not be added a
second time. The 26 recorded setup/control/source/measurement/readback/analysis
owner intervals sum to 765.516 seconds; they span 4,528.198 seconds from first
start to last terminal. These are wall-clock observations, not CPU or model cost.
Authoring, orchestration model cost, publication idle time and production
deployment cost remain unmeasured. Zero deterministic campaign model requests
does not imply zero authoring or orchestration cost.

The ledger retains both component failures (an unclassified multibyte NOP,
then a Rust fatal thunk followed into padding), their fixes and the final 17
passing component controls. Public checkout first missed a sparse docs path;
an attempted sparse-add option was rejected; the first actual full campaign
then failed before any native sample because a tracked ABI file was absent.
Standard sparse-checkout disable and byte/blob/mode verification of all 9,000
physical files preceded the separate complete v2. No failed report was changed.
A readonly progress launch also remained launch_unknown; it is not a measured
campaign or a proven execution and is recorded separately in ATTEMPTS.json.

## Files and reproducibility

ORIGINAL-V7-SAMPLES.json.gz and ADDED-V8-SAMPLES.json.gz contain every sample in
recorded order. Public live addresses are projected to modulo-4096 alignment
and source/destination displacement; the original exact addresses and byte
captures remain in the private archive. READER.json holds the independent
reader outcome; ATTEMPTS.json holds sanitized owner receipts and failures;
SUMMARY.json contains costs, fixed groups, source and final-image pins.

The private archive is 5,025,404 bytes, SHA256 `{ARCHIVE_SHA}`, with 8,076 members.
project_public.py checks its full hash and every manifest member before emitting
this whitelist. Reproduction consumes private evidence and makes no native call:

```text
python3 project_public.py --raw-archive PRIVATE.tar.xz --output fresh-public-dir
```
'''
    (args.output/'README.md').write_text(readme)
    generated.append({'path': 'README.md', **pin(readme.encode())})
    shutil.copyfile(__file__, args.output/'project_public.py')
    generated.append({'path': 'project_public.py', **pin((args.output/'project_public.py').read_bytes())})
    manifest_out = {'schema': 'hia.kernel-compare-public-files.v1', 'executed_source': SOURCE,
        'private_archive': {'bytes': ARCHIVE_BYTES, 'sha256': ARCHIVE_SHA}, 'files': generated}
    (args.output/'MANIFEST.json').write_text(json.dumps(manifest_out, sort_keys=True, indent=2)+'\n')
    print(json.dumps({'status': 'PASS_PUBLIC_WHITELIST_COMPLETE', 'files': len(generated)+1,
        'cases': 4081, 'samples': 85701, 'primary_pairs': 556,
        'bytes': sum(p.stat().st_size for p in args.output.iterdir())}, sort_keys=True))

if __name__ == '__main__':
    main()
