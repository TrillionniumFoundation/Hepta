#!/usr/bin/env python3
"""Independently recheck the complete public finite benchmark projection.

Standard-library reader only: no import of the producer, build, solver, native
benchmark, remote command, or device operation. Git blob pins below were read
from the immutable publication commit through the GitHub Contents API. The
private 8,076-member archive is not an input and is not qualified by this reader.

Usage:
  python3 public-benchmark-arithmetic.py --public-dir PATH_TO_NINE_PUBLIC_FILES

Outputs are this script's .json/.log siblings plus
public-benchmark-complete-manifest.json, unless --output-prefix is supplied.
"""
import argparse
from collections import Counter, defaultdict
from decimal import Decimal, localcontext
from fractions import Fraction
import gzip
import hashlib
import json
import math
from pathlib import Path
import sys

PUBLICATION = 'ea0ef6d3b1d8bbea6ad4da8228837b0ef3def280'
SOURCE = '7eaedf009edb171847f859cd57a4a247e9fd2661'
SOURCE_TREE = 'f196cf96a59ce126c989aae0b9f382cc07d0bc19'
PUBLIC_PATH = 'evidence/hia-kernel-compare-public-7eaedf-v2'
BASE_URL = 'https://github.com/TrillionniumFoundation/Hepta/blob/' + PUBLICATION + '/' + PUBLIC_PATH + '/'
CONTENTS_URL = ('https://api.github.com/repos/TrillionniumFoundation/Hepta/contents/'
                + PUBLIC_PATH + '?ref=' + PUBLICATION)
GIT_PINS = {
    'ADDED-V8-SAMPLES.json.gz': (667662, 'f30e6ce0078e4cd0128ce7fd55e8454242579d18'),
    'ATTEMPTS.json': (35656, '9d9e166429709ee4d592210ae180834091d1dec1'),
    'FIXED-PRIMARY-PAIRS.json.gz': (12750, '842951f72b335ac2e40f66a0f1cc2b8e3202be75'),
    'MANIFEST.json': (1708, 'eadbb8eaaa549ef7311143618ac156a07caf6658'),
    'ORIGINAL-V7-SAMPLES.json.gz': (544307, 'e25c8cbdfeac788c8177258d397078759cfa6a93'),
    'READER.json': (3859, 'c2cdfa21cc4be6c995b28c75b6a4bd6478c9bbb6'),
    'README.md': (5838, 'f0fafbafb4462e20184bfeafe3eed24daba1356a'),
    'SUMMARY.json': (36599, '37caf0c6ccc5d7d28a2e67460a07e551f9191941'),
    'project_public.py': (19890, '53cf0b9051e343ec03e551504808456ad463373b'),
}
MODES = ('scalar', 'sum', 'zero', 'copy')
REFERENCES = ('c', 'rust', 'cpp-gcc-unseq', 'cpp-clang-unseq')
EXPECTED_MODE_SCENARIOS = {'scalar': 1, 'sum': 23, 'zero': 23, 'copy': 92}


def require(ok, description):
    if not ok:
        raise ValueError(description)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pin(data):
    return {'bytes': len(data), 'sha256': sha(data)}


def pretty(value):
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + '\n').encode()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def unique_pairs(items):
    result = {}
    for key, value in items:
        require(key not in result, 'duplicate JSON key: ' + key)
        result[key] = value
    return result


def invalid_number(value):
    raise ValueError('nonfinite JSON number: ' + value)


def document(data):
    return json.loads(data, object_pairs_hook=unique_pairs, parse_constant=invalid_number)


def load_files(root):
    raw, decoded, rows = {}, {}, []
    for name, (size, expected_blob) in GIT_PINS.items():
        data = (root / name).read_bytes()
        actual_blob = hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()
        require(len(data) == size and actual_blob == expected_blob, 'publication blob differs: ' + name)
        raw[name] = data
        content = gzip.decompress(data) if name.endswith('.gz') else data
        decoded[name] = content
        rows.append({'path': name, **pin(data), 'git_blob_sha1': actual_blob,
                     'matches_publication_git_blob': True, 'uncompressed_bytes': len(content),
                     'uncompressed_sha256': sha(content), 'source_url': BASE_URL + name})
    manifest = document(raw['MANIFEST.json'])
    require(manifest['executed_source'] == SOURCE, 'manifest executed source')
    listed = manifest['files']
    require(len(listed) == 8, 'expected eight manifest-listed data/producer files')
    require({x['path'] for x in listed} == set(GIT_PINS) - {'MANIFEST.json'}, 'manifest path set')
    require(len({x['path'] for x in listed}) == len(listed), 'duplicate manifest paths')
    uncompressed_count = 0
    for row in listed:
        name = row['path']
        require(pin(raw[name]) == {k: row[k] for k in ('bytes', 'sha256')}, 'manifest pin: ' + name)
        if 'uncompressed_bytes' in row:
            require(len(decoded[name]) == row['uncompressed_bytes'], 'uncompressed length: ' + name)
            uncompressed_count += 1
    complete = {
        'schema': 'hia-audit-public-benchmark-complete-manifest.v1',
        'status': 'PASS_PUBLICATION_AND_MANIFEST_BYTES',
        'publication_commit': PUBLICATION, 'executed_source': SOURCE,
        'publication_git_pins_origin': CONTENTS_URL,
        'publication_git_pins_embedded_in_reader': True,
        'publication_files_checked': len(rows), 'manifest_listed_files_checked': len(listed),
        'declared_uncompressed_lengths_checked': uncompressed_count,
        'gzip_files_checked': sum(name.endswith('.gz') for name in raw),
        'total_public_file_bytes': sum(len(data) for data in raw.values()),
        'published_manifest': pin(raw['MANIFEST.json']),
        'files': sorted(rows, key=lambda x: x['path']),
        'private_archive_declared_only': manifest['private_archive'],
        'private_archive_obtained': False, 'private_archive_hash_verified': False,
    }
    return raw, decoded, complete


def validate_cells(data, label):
    expected_cases, expected_samples = (2281, 47901) if label == 'original_v7' else (1800, 37800)
    require(data['source_commit'] == SOURCE, label + ' source')
    rows = data['rows']
    require(len(rows) == data['cases'] == expected_cases, label + ' cell denominator')
    sample_count = 0
    medians, digest_rows = {}, []
    elapsed_sum = 0
    checksums_constant = 0
    for index, row in enumerate(rows):
        samples = row['samples']
        require(len(samples) == 21, label + ' samples per cell')
        require([s['batch'] for s in samples] == list(range(21)), label + ' recorded batch sequence')
        exact = []
        for sample in samples:
            require(type(sample['elapsed_ns']) is int and sample['elapsed_ns'] > 0, 'elapsed integer')
            require(type(sample['calls']) is int and sample['calls'] > 0, 'calls integer')
            require(type(sample['checksum']) is int, 'checksum integer')
            value = Fraction(sample['elapsed_ns'], sample['calls'])
            require(float(value) == sample['ns_per_call'], label + ' elapsed/calls mismatch')
            exact.append(value)
            elapsed_sum += sample['elapsed_ns']
        # The sample count is odd: select the middle exact rational value.
        median = sorted(exact)[10]
        maximum = max(exact)
        require(float(median) == row['median_ns_per_call'], label + ' median mismatch')
        require(float(maximum) == row['max_ns_per_call'], label + ' maximum mismatch')
        sample_count += len(samples)
        checksums_constant += len({s['checksum'] for s in samples}) == 1
        digest_rows.append({'record_index': index, 'arm': row['arm'], 'mode': row['mode'],
                            'length': row['length'], 'median': [median.numerator, median.denominator],
                            'maximum': [maximum.numerator, maximum.denominator]})
        if label == 'added_v8':
            key = (row['scenario_index'], row['arm'])
            require(key not in medians, 'duplicate v8 scenario/arm')
            medians[key] = (row, median)
    require(sample_count == data['samples'] == expected_samples, label + ' sample denominator')
    return {
        'cases': len(rows), 'samples': sample_count, 'samples_per_cell': 21,
        'elapsed_over_calls_exact_binary64_matches': sample_count,
        'exact_rational_medians_match': len(rows), 'exact_rational_maxima_match': len(rows),
        'mismatches': 0, 'sample_batch_sequences_checked': len(rows),
        'cells_with_constant_reported_checksum': checksums_constant,
        'sum_of_timed_sample_elapsed_ns': elapsed_sum,
        'derived_median_maximum_digest': sha(canonical(digest_rows)),
    }, medians


def scenario_mappings(v8):
    grouped = defaultdict(list)
    scenario_fields = {}
    arms = defaultdict(set)
    for row in v8['rows']:
        sid = row['scenario_index']
        fields = (row['mode'], row['length'], row['gap'], row['address_order'])
        require(sid not in scenario_fields or scenario_fields[sid] == fields, 'scenario metadata differs')
        scenario_fields[sid] = fields
        arms[sid].add(row['arm'])
        for s in row['samples']:
            require(s['arm'] == row['arm'], 'sample arm differs from row')
            require((s['source_mod_4096'] + s['destination_minus_source']) % 4096 == s['destination_mod_4096'],
                    'address projection modular arithmetic')
            require(abs(s['destination_minus_source']) == row['gap'], 'gap mismatch')
            require((s['destination_minus_source'] > 0) == (row['address_order'] == 'src-low'), 'address order mismatch')
            grouped[sid, s['batch']].append((row['arm'], s['calls'], s['checksum'],
                s['source_mod_4096'], s['destination_mod_4096'], s['destination_minus_source']))
    require(set(scenario_fields) == set(range(139)), 'scenario index coverage')
    require(len(set(scenario_fields.values())) == 139, 'duplicate scenario metadata')
    modes = Counter(fields[0] for fields in scenario_fields.values())
    require(dict(modes) == EXPECTED_MODE_SCENARIOS, 'scenario mode denominators')
    require(len(grouped) == 139 * 21 == 2919, 'scenario/batch mapping count')
    mapping_rows = []
    arm_counts = Counter()
    for (sid, batch), values in sorted(grouped.items()):
        expected_arms = 6 if scenario_fields[sid][0] == 'scalar' else 13
        require(len(values) == len(arms[sid]) == expected_arms, 'arms per scenario/batch')
        require({v[0] for v in values} == arms[sid], 'scenario/batch arm coverage')
        require(len({v[1:] for v in values}) == 1, 'public address/calls/checksum projections differ')
        arm_counts[expected_arms] += 1
        mapping_rows.append({'scenario_index': sid, 'batch': batch,
            'mode_length_gap_order': scenario_fields[sid], 'arms': sorted(arms[sid]),
            'calls_checksum_srcmod_dstmod_displacement': values[0][1:]})
    return {
        'scenarios': 139, 'scenarios_by_mode': dict(modes), 'scenario_batch_mappings_checked': len(grouped),
        'mappings_by_number_of_arms': {str(k): v for k, v in sorted(arm_counts.items())},
        'public_calls_checksum_alignment_displacement_agree_across_arms': True,
        'public_address_projection_arithmetic_checked_for_samples': 37800,
        'mismatches': 0, 'mapping_digest': sha(canonical(mapping_rows)),
        'absolute_live_addresses_available': False,
        'exact_physical_input_byte_identity_proved_by_this_reader': False,
        'same_absolute_allocation_proved_by_this_reader': False,
        'scope': 'Equality of disclosed calls/checksums, address residues and displacement only. These projections do not identify the original absolute allocation or all input bytes.',
    }


def compare_pairs(pair_doc, medians, summary):
    require(pair_doc['source_commit'] == SOURCE, 'pairs source')
    require(pair_doc['pairs'] == len(pair_doc['rows']) == 556, 'pair denominator')
    selection = pair_doc['selection']
    require(selection == summary['protocol']['primary_hia'], 'declared primary arm selection')
    seen = set()
    computed = []
    exact_ratios = {}
    for pair in pair_doc['rows']:
        sid, ref, mode = pair['scenario_index'], pair['reference'], pair['mode']
        require(ref in REFERENCES and mode in MODES, 'pair group')
        require(pair['hia_arm'] == selection[mode], 'fixed primary arm differs')
        require((sid, ref) not in seen, 'duplicate primary pair')
        seen.add((sid, ref))
        hrow, hm = medians[sid, selection[mode]]
        rrow, rm = medians[sid, ref]
        for key in ('scenario_index', 'mode', 'length', 'gap', 'address_order'):
            require(pair[key] == hrow[key] == rrow[key], 'pair scenario metadata binding')
        require(float(hm) == pair['hia_median_ns'], 'pair HIA median binding')
        require(float(rm) == pair['reference_median_ns'], 'pair reference median binding')
        ratio = float(hm) / float(rm)
        require(ratio == pair['hia_over_reference_ratio'], 'pair binary64 ratio')
        exact_ratios[sid, ref] = hm / rm
        computed.append(dict(pair))
    require(seen == {(sid, ref) for sid in range(139) for ref in REFERENCES}, 'fixed pair coverage')
    published_groups = {(x['mode'], x['reference']): x for x in summary['primary_groups']}
    require(len(published_groups) == len(summary['primary_groups']) == 16, 'group denominator')
    groups = []
    for mode in MODES:
        for ref in REFERENCES:
            rows = [x for x in computed if x['mode'] == mode and x['reference'] == ref]
            published = published_groups[mode, ref]
            require(len(rows) == published['scenarios'] == EXPECTED_MODE_SCENARIOS[mode], 'group scenario denominator')
            outcomes = Counter('hia_lower_median' if x['hia_median_ns'] < x['reference_median_ns'] else
                               'hia_higher_median' if x['hia_median_ns'] > x['reference_median_ns'] else
                               'equal_median' for x in rows)
            for outcome in ('hia_lower_median', 'hia_higher_median', 'equal_median'):
                require(outcomes[outcome] == published[outcome], 'group win/loss/tie mismatch')
            binary64_ratios = [x['hia_over_reference_ratio'] for x in rows]
            require(min(binary64_ratios) == published['min_ratio'], 'group minimum')
            require(max(binary64_ratios) == published['max_ratio'], 'group maximum')
            with localcontext() as ctx:
                ctx.prec = 60
                logs = []
                for row in rows:
                    rational = exact_ratios[row['scenario_index'], ref]
                    logs.append((Decimal(rational.numerator) / Decimal(rational.denominator)).ln())
                geometric = (sum(logs) / Decimal(len(logs))).exp()
            rounded = float(geometric)
            delta = abs(rounded - published['geomean_ratio'])
            ulps = delta / math.ulp(published['geomean_ratio'])
            # Exact rational input, 60-digit arithmetic, then binary64 rounding.
            # The publication starts with rounded binary64 ratios, so do not
            # require a bitwise-identical transcendental accumulation.
            require(ulps <= 2, 'geometric mean exceeds two binary64 rounding units')
            groups.append({**published, 'recomputed_geomean_decimal_60_digits': str(geometric),
                           'recomputed_geomean_binary64': rounded,
                           'absolute_difference': delta, 'difference_in_binary64_ulps': ulps,
                           'counts_minimum_maximum_match_exactly': True})
    totals = []
    for ref in REFERENCES:
        rows = [x for x in computed if x['reference'] == ref]
        totals.append({'reference': ref, 'scenarios': len(rows),
            'hia_lower_median': sum(x['hia_median_ns'] < x['reference_median_ns'] for x in rows),
            'hia_higher_median': sum(x['hia_median_ns'] > x['reference_median_ns'] for x in rows),
            'equal_median': sum(x['hia_median_ns'] == x['reference_median_ns'] for x in rows)})
    worst_losses = []
    for mode in MODES:
        for ref in REFERENCES:
            losses = [x for x in computed if x['mode'] == mode and x['reference'] == ref
                      and x['hia_median_ns'] > x['reference_median_ns']]
            if losses:
                worst = max(losses, key=lambda x: x['hia_over_reference_ratio'])
                worst_losses.append({**worst, 'hia_median_percent_higher': 100 * (worst['hia_over_reference_ratio'] - 1)})
    return {
        'pairs_checked': len(computed), 'sample_domain_used': 'ADDED-V8-SAMPLES.json.gz only',
        'original_v7_rows_used_in_primary_pairs': 0, 'declared_primary_selection': selection,
        'declaration_timing_independently_verified': False,
        'pair_median_and_binary64_ratio_mismatches': 0,
        'fixed_pair_digest': sha(canonical(computed)),
        'groups_checked': len(groups), 'geomeans_from_exact_sample_ratios_precision_digits': 60,
        'geomean_comparison_tolerance_binary64_ulps': 2,
        'maximum_observed_geomean_difference_binary64_ulps': max(x['difference_in_binary64_ulps'] for x in groups),
        'groups': groups, 'all_139_scenarios_per_reference': totals,
        'worst_retained_loss_per_mode_and_reference': worst_losses,
        'exact_ties': [x for x in computed if x['hia_median_ns'] == x['reference_median_ns']],
        'statistical_significance_inferred': False,
    }


def check_costs(summary, attempts, v8_result):
    intervals = []
    for row in attempts['attempts']:
        start, end = row['owner_started_unix_ms'], row['owner_terminal_unix_ms']
        require(end >= start and end - start == row['owner_wall_interval_ms'], 'owner interval arithmetic')
        intervals.append((start, end))
    require(len(intervals) == 26, 'owner interval count')
    total = sum(end - start for start, end in intervals)
    merged = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    union = sum(end - start for start, end in merged)
    span = max(end for _, end in intervals) - min(start for start, _ in intervals)
    scope = attempts['cost_scope']
    require(total == scope['owner_wall_interval_sum_ms'], 'owner sum')
    require(union == scope['owner_wall_interval_union_ms'], 'owner union')
    require(span == scope['first_to_last_owner_wall_span_ms'], 'owner span')
    require(summary['cost_ns']['elapsed'] + summary['independent_final_readback_ns'] == summary['main_plus_final_readback_ns'], 'main plus readback')
    require(v8_result['sum_of_timed_sample_elapsed_ns'] == summary['nested_worker_cost_ns']['timed_kernel_samples'], 'v8 timed sample cost')
    require(sum(x['elapsed_ns'] for x in summary['new_command_costs']) == summary['cost_ns']['new_commands'], 'new command elapsed sum')
    unknown = attempts['known_failed_readonly_progress_launch']
    require(unknown['state'] == 'launch_unknown' and unknown['execution_or_duration_proved'] is False,
            'retain unknown launch qualification')
    return {'owner_intervals': len(intervals), 'owner_interval_sum_ms': total,
        'owner_interval_union_ms': union, 'first_to_last_owner_span_ms': span,
        'main_measurement_ns': summary['cost_ns']['elapsed'],
        'final_reported_readback_ns': summary['independent_final_readback_ns'],
        'main_plus_final_reported_readback_ns': summary['main_plus_final_readback_ns'],
        'new_command_intervals': len(summary['new_command_costs']),
        'new_command_elapsed_sum_ns': summary['cost_ns']['new_commands'],
        'v8_timed_sample_sum_ns': v8_result['sum_of_timed_sample_elapsed_ns'],
        'nested_times_added_again_to_parent': False,
        'retained_nonzero_owner_exit_phases': [x['phase'] for x in attempts['attempts'] if x['exit_code'] != 0],
        'unknown_launch_reclassified': False, 'cpu_or_model_or_total_project_cost_inferred': False}


def review(root):
    raw, decoded, complete = load_files(root)
    original = document(decoded['ORIGINAL-V7-SAMPLES.json.gz'])
    added = document(decoded['ADDED-V8-SAMPLES.json.gz'])
    pairs = document(decoded['FIXED-PRIMARY-PAIRS.json.gz'])
    summary = document(decoded['SUMMARY.json'])
    reader = document(decoded['READER.json'])
    attempts = document(decoded['ATTEMPTS.json'])
    require(summary['executed_source'] == SOURCE and summary['source_tree'] == SOURCE_TREE, 'summary source')
    require(reader['source_commit'] == attempts['source_commit'] == SOURCE, 'other report source')
    original_result, _ = validate_cells(original, 'original_v7')
    added_result, medians = validate_cells(added, 'added_v8')
    mapping_result = scenario_mappings(added)
    pair_result = compare_pairs(pairs, medians, summary)
    costs = check_costs(summary, attempts, added_result)
    require(summary['counts']['total_cases'] == reader['total_cases'] == 4081, 'summary total cells')
    require(summary['counts']['total_samples'] == reader['total_samples'] == 85701, 'summary total samples')
    require(summary['protocol']['samples_per_case'] == 21, 'published sample protocol')
    isa_rows = [x['isa'] for x in added['rows']]
    require(all(x['same_ceiling_qualified'] is True and x['ceiling'] == 'x86-64-v4'
                and not x['outside_ceiling'] and not x['unresolved']
                and x['whole_language_semantics_proved'] is False for x in isa_rows), 'published ISA declaration consistency')
    result = {
        'schema': 'hia-audit-independent-public-benchmark-arithmetic.v1',
        'status': 'PASS_INDEPENDENT_PUBLIC_ARITHMETIC',
        'publication_commit': PUBLICATION, 'executed_source': SOURCE, 'source_tree': SOURCE_TREE,
        'input_public_manifest': pin(raw['MANIFEST.json']),
        'reader_script': pin(Path(__file__).read_bytes()),
        'input_integrity': {'publication_git_blobs_checked': 9, 'manifest_entries_checked': 8,
            'gzip_lengths_checked': 3, 'all_manifest_uncompressed_lengths_checked': 6,
            'source_of_expected_git_pins': CONTENTS_URL},
        'cell_arithmetic': {'original_v7': original_result, 'added_v8': added_result,
            'total_cases': 4081, 'total_samples': 85701, 'total_median_maximum_checks_each': 4081},
        'public_scenario_batch_mappings': mapping_result,
        'primary_comparisons': pair_result, 'cost_arithmetic': costs,
        'reported_isa_declarations_only': {'rows_checked': len(isa_rows), 'ceiling': 'x86-64-v4',
            'image_and_cfg_bytes_obtained': False, 'ISA_decoder_run': False,
            'reachable_CFG_or_loaded_image_independently_reverified': False,
            'whole_language_semantics_proved': False,
            'same_ceiling_implies_identical_instruction_subset': False},
        'scope': {'native_benchmark_rerun': False, 'new_native_calls': 0,
            'private_complete_archive_obtained': False, 'private_archive_integrity_rechecked': False,
            'private_physical_inputs_and_absolute_addresses_obtained': False,
            'physical_same_address_and_input_fairness_reproved': False,
            'warmup_and_shuffle_execution_independently_replayed': False,
            'solver_ELF_loaded_RX_import_binding_reverified': False,
            'public_reader_receipt_is_our_own_physical_observation': False,
            'full_producer_reproduction_from_private_archive': False,
            'universal_Rust_or_Cpp_performance_superiority': False,
            'Agent_NDU_effectiveness_qualified': False, 'common_installed_release_qualified': False,
            'absolute_safety_proved': False},
        'limitations': [
            'This reader verifies the published nine-file content identity and disclosed arithmetic; it does not authenticate the historic physical measurement by re-execution.',
            'The exact private inputs, absolute live addresses, original output files, proof queries, complete source inventory and final image/loaded CFG bytes are not supplied by this public projection.',
            'All 2919 scenario/batch groups agree on disclosed calls, checksums, alignment residues and displacement. Distinct absolute allocations can share those projections; equal checksums do not prove all input bytes equal.',
            'The private archive hash and 8076-member description are producer declarations. The archive was not obtained, so its hash, members and full producer replay were not verified here.',
            'Ratios describe these fixed modes, input lengths, layouts, implementations, hardware and recorded samples. Retained losses refute an unconditional claim that HIA is faster than Rust/C++.',
            'Strict median win/loss/tie counts are descriptive; near-one differences are not a statistical-significance claim.',
            'Common ISA ceiling and proof/loaded-image qualification are reported fields only in this review. They do not prove identical instruction subsets or whole-language/ISA refinement.',
        ],
    }
    return result, complete


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--public-dir', type=Path, required=True)
    parser.add_argument('--output-prefix', type=Path, default=Path(__file__).with_suffix(''))
    args = parser.parse_args()
    prefix = args.output_prefix
    prefix.parent.mkdir(parents=True, exist_ok=True)
    output_json = prefix.with_suffix('.json')
    output_log = prefix.with_suffix('.log')
    complete_path = prefix.parent / 'public-benchmark-complete-manifest.json'
    try:
        result, complete = review(args.public_dir)
        complete_path.write_bytes(pretty(complete))
        result['complete_public_manifest'] = pin(complete_path.read_bytes())
        output_json.write_bytes(pretty(result))
        lines = [
            'PASS_INDEPENDENT_PUBLIC_ARITHMETIC',
            'Publication: ' + PUBLICATION,
            'Executed source declared and consistently bound: ' + SOURCE,
            'Git publication blobs: 9/9; original manifest entries: 8/8; gzip lengths: 3/3.',
            'Original v7: 2281 cells / 47901 samples. Added v8: 1800 / 37800.',
            'All 85701 elapsed/calls values and 4081 medians/maxima match; zero mismatches.',
            'All 556 fixed pairs bind to v8 only; all 16 group counts/minima/maxima match.',
            '60-digit exact-rational geometric means differ from published binary64 by at most '
                + str(result['primary_comparisons']['maximum_observed_geomean_difference_binary64_ulps']) + ' ulp.',
            '139 scenarios x 21 batches = 2919 public mappings agree across all disclosed arms.',
        ]
        for row in result['primary_comparisons']['all_139_scenarios_per_reference']:
            lines.append(row['reference'] + ': ' + str(row['hia_lower_median']) + ' lower / '
                         + str(row['hia_higher_median']) + ' higher / ' + str(row['equal_median']) + ' equal; denominator 139.')
        lines.extend([
            '26 owner intervals: sum/union 765516 ms, span 4528198 ms. Nested intervals not double-counted.',
            'No native benchmark was run. The private complete archive and exact physical input/address/ISA bindings were not obtained or reverified.',
            'JSON SHA256: ' + sha(output_json.read_bytes()),
            'Complete public manifest SHA256: ' + sha(complete_path.read_bytes()),
            'Reader SHA256: ' + sha(Path(__file__).read_bytes()),
        ])
        log = '\n'.join(lines) + '\n'
        output_log.write_text(log)
        print(log, end='')
        return 0
    except Exception as exc:
        failure = {'schema': 'hia-audit-independent-public-benchmark-arithmetic.v1',
                   'status': 'FAIL', 'error': type(exc).__name__ + ': ' + str(exc),
                   'native_benchmark_rerun': False}
        output_json.write_bytes(pretty(failure))
        output_log.write_text(failure['error'] + '\n')
        print(failure['error'], file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
