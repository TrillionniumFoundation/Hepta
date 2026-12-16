def verify_generic_source_data(config):
    """Bind the actual six source/data results to the entire inline compiler."""
    if (config['schema'] != 'hepta.audit.generic-inline-compiler-inputs.v1'
            or config['source_profile'] != 'hepta.hia.generic-budgeted-complete-modules.v1'
            or config['input_kind'] != 'hia-source' or config['public_entry'] != 'f0'):
        raise ValueError('explicit whole inline-compiler configuration differs')
    files = {}
    for name, row in config['source_data'].items():
        raw, observed = capture(Path(row['path']))
        require_pin(raw, row)
        if observed['mode'] != row['mode']:
            raise ValueError('normal source/data original mode differs')
        files[name] = raw
    report, custody, peer = (parse_json(files[key]) for key in ('result', 'readback', 'peer'))
    if (report['schema'] != 'hepta.audit.private-header-inline-source-data.v1'
            or report['passed'] is not True or report['before'] != report['after']
            or len(report['before']) != 171 or report['forbidden_events'] or report['unexpected_project_files']
            or any(report[key] != 0 for key in ('native_component_calls', 'vm_calls', 'external_assembler_calls'))
            or report['elapsed_ns'] >= 180 * 10**9
            or custody['status'] != 'COMPLETE_ORIGINAL_CUSTODY_READBACK_PASS'
            or custody['observation_passed'] is not True
            or custody['original_result'] != pin(files['result']) or custody['members'] != 194
            or custody['archive'] != pin(files['capsule']) or custody['manifest'] != pin(files['manifest'])
            or custody['native_calls'] != 0 or custody['new_product_executions'] != 0
            or custody['all_original_bytes_read'] is not True
            or custody['all_zip_members_read_and_crc_checked'] is not True
            or peer['status'] != 'SOURCE_AND_COMPLETE_DATA_PEER_PASS'
            or peer['original_result'] != pin(files['result'])
            or peer['actual_source_commit'] != config['source_candidate']
            or peer['complete_forward_and_inverse_byte_equal'] is not True
            or peer['project_imports'] != 0 or peer['native_calls'] != 0
            or peer['source_data_operations_repeated'] != 0):
        raise ValueError('complete actual inline author and independent original-data receipts differ')
    names = ['generate', 'check', 'hia-requests', 'hia-requests-check',
             'core-requests', 'core-requests-check']
    if ([row['name'] for row in report['calls']] != names
            or any(row['returncode'] != 0 for row in report['calls'])
            or report['tests'] != {'new_test_methods': 0, 'complete_source_relation_checks': 179,
                                   'failures': 0, 'skips': 0}):
        raise ValueError('actual six normal source/data calls differ')
    for row in report['calls']:
        for stream in ('stdout', 'stderr'):
            raw = files[row['name'] + '.' + stream]
            if pin(raw) != row[stream] or (stream == 'stderr' and raw != b''):
                raise ValueError('normal author/request complete original stream differs')
    input_record = parse_json(files['inputs'])
    if (len(input_record['inputs']) != 169 or input_record['retained_source_files'] != 165
            or input_record['new_source_files'] != 2 or input_record['native_calls'] != 0):
        raise ValueError('complete original inline input inventory differs')
    original_source = Path(config['source_data_original_source_root'])
    current_source = Path(config['source_root'])
    input_names, external_names = set(), set()
    external = {config['source_data'][name]['path']: name for name in ('parent_core', 'relation_reader')}
    for row in input_record['inputs']:
        path = Path(row['path'])
        if report['before'][row['path']]['pin'] != row['pin']:
            raise ValueError('actual original fixed-input record differs')
        if path.is_relative_to(original_source):
            relative = path.relative_to(original_source).as_posix()
            actual = config['source_files'][relative]
            if ({key: actual[key] for key in ('bytes', 'sha256', 'git_blob')} != row['pin']
                    or actual['mode'] != row['mode'] or relative in input_names):
                raise ValueError('current source differs from the original inline author input')
            input_names.add(relative)
        else:
            label = external.get(row['path'])
            if label is None or pin(files[label]) != row['pin'] or label in external_names:
                raise ValueError('unbound non-source original author input')
            external_names.add(label)
    if len(input_names) != 167 or external_names != {'parent_core', 'relation_reader'}:
        raise ValueError('complete author source and external-input closure differs')
    for label in ('observer', 'inputs'):
        row = config['source_data'][label]
        if report['before'][row['path']]['pin'] != pin(files[label]):
            raise ValueError('actual normal observation code/config binding differs')
    targets = {'hia': config['actual_program_source'], 'partition': config['actual_partition'],
               'core': 'examples/hia_bootstrap/selfhost_private_header_inline.core.json'}
    if set(config['source_files']) != input_names | set(targets.values()):
        raise ValueError('current complete closure contains an unbound file')
    for label, relative in targets.items():
        actual, _ = capture(current_source / relative)
        if (actual != files[label] or report['products']['generated/' + Path(relative).name] != pin(actual)
                or report['generated_after'][str(original_source / relative)]['pin'] != pin(actual)):
            raise ValueError('complete generated inline compiler bytes differ')
    for label in ('projection', 'requests'):
        if report['products']['hia-requests/' + label + '.json'] != pin(files[label]):
            raise ValueError('actual whole-source request differs from original preparation')
    relation = parse_json(files['relation'])
    if (report['products']['INLINE_RELATION.json'] != pin(files['relation'])
            or relation['status'] != 'COMPLETE_INLINE_SOURCE_RELATION_PASS'
            or len(relation['edits']) != 179 or relation['whole_predecessor_restored'] is not True
            or relation['finite_budget_equivalence_claimed'] is not False
            or relation['stack_frame_equivalence_claimed'] is not False
            or peer['full_parent'] != pin(files['parent_core']) or peer['full_current'] != pin(files['core'])):
        raise ValueError('complete actual inline source relation differs')
    expected = {'functions': 128, 'ordinary_operations': 8724, 'module_operations': [4917, 3807],
                'module_definitions': [64, 64], 'module_imports': [52, 0],
                'module_function_records': [116, 64], 'cross_module_calls': 1017,
                'retained_monolithic_input_instruction_limit': 8192}
    if (config['expected_capacity'] != expected
            or [row['ordinary_operations'] for row in peer['modules']] != [4917, 3807]
            or [row['external_call_sites'] for row in peer['modules']] != [1017, 0]):
        raise ValueError('the complete frozen inline compiler capacity relation differs')
    return {'actual_source_data_result': pin(files['result']), 'complete_original_custody': pin(files['readback']),
            'independent_complete_source_peer': pin(files['peer']),
            'source': pin(files['hia']), 'core': pin(files['core']), 'partition': pin(files['partition']),
            'source_profile': config['source_profile'], 'new_author_calls': 0,
            'normal_component_production_claimed': False,
            'whole_8724_source_accepted_by_its_monolithic_entry_claimed': False}
