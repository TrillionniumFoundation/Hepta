def verify_originals(config):
    """Reconstruct the selected finite reference from actual retained streams."""
    originals = {}
    build = Path(config['build_root'])
    for relative, expected in config['build']['selected_files'].items():
        raw, observed = capture(build / relative)
        require_pin(raw, expected)
        if observed['mode'] != expected['mode']:
            raise ValueError('original build member mode differs: ' + relative)
        originals[relative] = pin(raw)
    build_review_raw, _ = capture(Path(config['build_readback_path']))
    require_pin(build_review_raw, config['build']['independent_readback']['pin'])
    build_review = parse_json(build_review_raw)
    if (build_review['status'] != 'COMPLETE_ORIGINAL_DATA_READBACK_PASS'
            or build_review['component_result'] != originals['RESULT.json']
            or build_review['original_phases'] != 7 or build_review['original_component_calls'] != 5
            or build_review['complete_source_files'] != 155
            or build_review['image'] != config['expected_build_image']
            or build_review['native_calls_run'] != 0 or build_review['project_imported'] is not False
            or build_review['complete_object_text_with_only_real_relocations_matches_final_image'] is not True
            or build_review['normal_component_production_or_cold_qualification_claimed'] is not False):
        raise ValueError('actual isolated two-object construction data relation differs')
    reference_review_raw, _ = capture(Path(config['reference_readback_path']))
    require_pin(reference_review_raw, config['reference']['prior_data_readback']['pin'])
    reference_review = parse_json(reference_review_raw)
    source_raw, _ = capture(Path(config['source_root']) / config['actual_input']['path'])
    require_pin(source_raw, config['actual_input'])
    predecessor_source, _ = capture(Path(config['source_root']) / config['predecessor_input']['path'])
    require_pin(predecessor_source, config['predecessor_input'])
    predecessor_compiler, _ = capture(Path(config['predecessor_compiler_path']))
    require_pin(predecessor_compiler, config['reference']['predecessor_expected'])
    reference, _ = capture(Path(config['reference_path']))
    require_pin(reference, config['reference']['expected'])
    workspace, _ = capture(Path(config['reference_workspace_path']))
    require_pin(workspace, config['reference']['expected_workspace'])
    if (reference_review['passed'] is not True
            or reference_review['complete_prefix_records'] != 147
            or reference_review['new_product_calls'] != 0
            or reference_review['original_overall_cold_passed'] is not False
            or reference_review['complete_plan_or_cold_qualification_claimed'] is not False
            or reference_review['actual_full_source_and_core_equal_current_939ff'] is not True
            or reference_review['retained_B1_B2_B3_complete_bytes_equal'] is not True
            or reference_review['input_before']['source']['pin'] != pin(predecessor_source)):
        raise ValueError('retained predecessor reference source relation differs')
    for name in ('B1.flat', 'B2.flat', 'B3.flat'):
        rows = [row for row in reference_review['publications'] if row['name'] == name]
        if (len(rows) != 1 or rows[0]['actual_bytes_equal_retained_file'] is not True
                or {key: rows[0][key] for key in ('bytes', 'sha256', 'git_blob')} != pin(predecessor_compiler)):
            raise ValueError('predecessor compiler is not the original B-chain output')
    previous = {}
    for label, expected in config['monolithic_originals'].items():
        raw, observed = capture(Path(expected['path']))
        require_pin(raw, expected)
        if observed['mode'] != expected['mode']:
            raise ValueError('retained finite reference member mode differs: ' + label)
        previous[label] = raw
    phase = parse_json(previous['phase'])
    outer = parse_json(previous['outer'])
    review = parse_json(previous['readback'])
    if (phase['schema'] != 'hepta.private-header-word.ordinary-compiler-phase.v1'
            or phase['status'] != 'ORDINARY_COMPILER_SELF_SOURCE_PAIR_PASS'
            or phase['whole_cold_qualified'] is not False
            or phase['default_enabled'] is not False
            or phase['performance_claimed'] is not False
            or outer['phase_result'] != pin(previous['phase'])
            or outer['status'] != 'ORDINARY_COMPILER_SELF_SOURCE_PAIR_PASS'
            or outer['complete_input_bytes_and_physical_identity_unchanged'] is not True
            or outer['installed_entry_execution'] is not False
            or review['status'] != 'COMPLETE_ORIGINAL_READBACK_PASS'
            or review['phase'] != pin(previous['phase']) or review['outer'] != pin(previous['outer'])
            or review['native_calls_observed'] != 4 or review['reader_product_calls'] != 0
            or review['project_imports'] != 0 or review['whole_cold_qualified'] is not False):
        raise ValueError('retained monolithic finite observations differ')
    owner = outer['owner']
    if (owner['qualification_seconds'] != 180 or owner['cleanup_seconds'] != 3
            or owner['returncode'] != 0 or owner['timed_out'] is not False
            or owner['cleanup']['complete'] is not True
            or owner['cleanup']['observed_echild'] is not True
            or owner['cleanup']['remaining_direct_children'] != []):
        raise ValueError('retained finite reference owner did not complete')
    labels = ['01-reference-original', '02-reference-candidate', '03-candidate-original', '04-candidate-candidate']
    if [row['label'] for row in phase['calls']] != labels:
        raise ValueError('retained four-call finite reference sequence differs')
    cases = {'original': 0, 'candidate': 1}
    index = cases[config['case']]
    row = phase['calls'][index]
    call = parse_json(previous['call_result'])
    semantics = parse_json(previous['call_semantics'])
    if row != {**call, 'compiler_semantics': semantics}:
        raise ValueError('reference producer process and complete semantic receipt differ')
    if (call['label'] != labels[index] or call['returncode'] != 0 or call['timed_out'] is not False
            or call['timeout_seconds'] != 20 or call['term_seconds'] != 3 or call['kill_seconds'] != 3
            or call['root_reaped'] is not True or call['group_present_after_wait'] is not False
            or call['group_present_after_cleanup'] is not False or call['observation_error'] != {}
            or call['stdin'] != pin(previous['stdin']) or call['stdout'] != pin(previous['stdout'])
            or call['stderr'] != pin(previous['stderr']) or previous['stderr'] != b''):
        raise ValueError('selected original normal compiler call did not complete')
    expected_frame = (b'HIAOBS02' + struct.pack('<6Q', len(predecessor_compiler), len(source_raw),
                      1 << 20, 1 << 20, 0, (1 << 64) - 1) + predecessor_compiler + source_raw)
    if previous['stdin'] != expected_frame:
        raise ValueError('reference call did not receive this complete HIA and predecessor compiler')
    response = previous['stdout']
    if (len(response) != 24 + len(source_raw) + 2 * (1 << 20)
            or response[:8] != b'HIAOBR02'):
        raise ValueError('complete original response extent or header differs')
    returned, elapsed = struct.unpack_from('<QQ', response, 8)
    offset = 24 + len(source_raw)
    full_output = response[offset:offset + (1 << 20)]
    full_workspace = response[offset + (1 << 20):]
    if (returned != len(reference) or response[24:offset] != source_raw
            or full_output != reference + b'\0' * ((1 << 20) - len(reference))
            or full_output != previous['output']
            or full_workspace != workspace or workspace != previous['workspace']
            or len(workspace) != 1 << 20):
        raise ValueError('complete original source, output or workspace differs from bound reference')
    if (semantics['compiler'] != pin(predecessor_compiler)
            or semantics['source'] != pin(source_raw) or semantics['frame'] != pin(previous['stdin'])
            or semantics['stdout'] != pin(response) or semantics['produced_image'] != pin(reference)
            or semantics['full_output'] != pin(full_output) or semantics['full_workspace'] != pin(workspace)
            or semantics['abi_status'] != 0 or semantics['return_u64'] != returned
            or semantics['native_elapsed_ns'] != elapsed or semantics['elapsed_exact_byte_range'] != [16, 24]
            or semantics['workspace_fill'] != 0 or semantics['normal_wall_seconds'] != 20
            or semantics['shared_output'] is not False or semantics['complete_source_unchanged'] is not True
            or phase['original_compiler'] != pin(predecessor_compiler)):
        raise ValueError('reference semantic fields do not describe the complete original stream')
    if index == 0:
        if source_raw != predecessor_source or reference != predecessor_compiler:
            raise ValueError('original finite case is not the complete predecessor fixed-point input/output')
    elif (phase['candidate_compiler_producer_call'] != labels[index]
            or phase['candidate_compiler'] != pin(reference)):
        raise ValueError('candidate finite reference is not the actual retained producer output')
    return {'source': pin(source_raw), 'reference': pin(reference), 'workspace': pin(workspace),
            'predecessor_source': pin(predecessor_source), 'predecessor_compiler': pin(predecessor_compiler),
            'original_build_files': originals, 'complete_build_data_readback': pin(build_review_raw),
            'original_predecessor_data_readback': pin(reference_review_raw),
            'original_monolithic_phase': pin(previous['phase']), 'selected_reference_call': labels[index],
            'complete_HIAOBS02_request_and_HIAOBR02_reply_reconstructed': True,
            'reference_wire_selected_as_input': False, 'original_overall_cold_passed': False,
            'new_native_calls_by_this_verification': 0,
            'manifest_or_previous_readback_is_general_compiler_proof': False}
