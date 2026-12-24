"""Observe the explicit module-v9/HIA-Core composition under original owners.

Requires the actual current-source builder output. Pure retained-byte rejection
controls precede mapping. Each native case has the existing wall20/cleanup3
owner. This is neither ordinary worker qualification nor Rust MCP/SSH evidence.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from hepta import hia_module_compiler_v9_core_producer as policy
from hepta import hia_module_compiler_v9_producer as module
from hepta.hia_program import HIAProgramRejected, verify_program
from tools.hia_word_memory_cases import owned_program
from tools.hia_selfhost_process_owner import run_owned
from tools.qualify_hia_capability_trace import checkout_identity


def save(path, raw):
    with path.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    path.chmod(0o600)


def small_program():
    return {'schema':'hepta.hia.program.v8', 'module':'core_composition_controls',
        'functions':[{'name':'f', 'params':[], 'returns':[], 'effects':[], 'entry':'entry',
            'blocks':[{'id':'entry', 'params':[], 'ops':[], 'term':{'op':'ret', 'values':[]}}]}]}


def rejected_inputs():
    result = []
    value = small_program()
    value['schema'] = 'hepta.hia.program.v99'
    result.append(('unsupported-schema', value, 'E_HIA_SCHEMA'))
    value = small_program()
    value['functions'][0]['blocks'][0]['term']['values'] = ['missing']
    result.append(('undefined-value', value, 'E_HIA_SSA'))
    value = small_program()
    value['functions'][0]['blocks'][0]['ops'] = [
        {'op':'const', 'args':[], 'out':[{'name':'number', 'type':'u32'}], 'attrs':{'value':True}}]
    result.append(('boolean-literal', value, 'E_HIA_TYPE'))
    value = owned_program()
    value['functions'][0]['effects'].remove('write')
    result.append(('missing-write-effect', value, 'E_HIA_EFFECT'))
    value = small_program()
    fn = value['functions'][0]
    fn['params'] = [{'name':'owner', 'type':'buffer'}]
    fn['effects'] = ['read']
    fn['blocks'][0]['params'] = deepcopy(fn['params'])
    fn['blocks'][0]['ops'] = [
        {'op':'borrow.read', 'args':['owner'], 'out':[{'name':'view', 'type':'readbuf'}], 'attrs':{}},
        {'op':'owner.drop', 'args':['owner'], 'out':[], 'attrs':{}}]
    result.append(('drop-with-live-loan', value, 'E_HIA_LOAN'))
    return result


def reject_observations(actual, checked, binding):
    """Mutate a real completed observation, without manufacturing a positive."""
    variants = []
    for label, key, value in (
            ('boolean-invocation', 'invocation', True),
            ('zero-invocation', 'invocation', 0),
            ('boolean-return-status', 'return_status', False),
            ('boolean-byte-count', 'canonical_bytes', True),
            ('uncompleted-entry', 'native_entry_completed', False),
            ('host-policy-claim', 'hosted_declaration_or_body_policy_used', True),
            ('execution-authority-claim', 'receipt_authorizes_execution', True),
            ('missing-original-scope', 'observation_scope', ''),
            ('wrong-subject', 'canonical_core_sha256', '0' * 64)):
        value_map = deepcopy(actual)
        value_map[key] = value
        variants.append((label, value_map))
    foreign = deepcopy(actual)
    foreign['owner_binding']['manifest_sha256'] = '0' * 64
    variants.append(('foreign-composition', foreign))
    missing = deepcopy(actual)
    del missing['owner_binding']
    variants.append(('missing-owner-binding', missing))
    extra = deepcopy(actual)
    extra['copied_receipt_restores_custody'] = True
    variants.append(('undeclared-observation-field', extra))
    observed = []
    for label, value in variants:
        try:
            policy.validate_observation(value, checked, binding)
        except policy.SelfhostBuildRejected as error:
            policy.require(error.code == 'E_HIA_MODULE_V9_CORE_INSTALLATION',
                'retained observation failed at an unrelated error')
            observed.append({'name':label, 'code':error.code, 'message':str(error)})
        else:
            raise AssertionError('changed native observation accepted: ' + label)
    return observed


def source_identity(expected_head, *, source_count_contract=policy.SOURCE_COUNT_V1):
    raw, captures = policy.capture_sources(source_count_contract=source_count_contract)
    identity = checkout_identity(expected_head,
        required_sources=module._decode(raw)['files'])
    return identity, raw, captures


def native_case(args):
    policy.require(sys.flags.isolated and sys.dont_write_bytecode,
        'native control requires the original isolated owned interpreter')
    policy.require(not any(key.startswith('HEPTA_HIA_') for key in os.environ),
        'ambient native owner refused')
    before, source_raw, _ = source_identity(args.expected_head,
        source_count_contract=args.source_count_contract)
    report = {'schema':'hepta.audit.current-v9-native-core-functional-case.v1',
        'case':args.native_case, 'head':args.expected_head, 'status':'PENDING',
        'manifest_sha256':args.manifest_sha256,
        'host_declaration_and_body_functions_forbidden':True,
        'rust_mcp_exercised':False, 'ordinary_worker_exercised':False,
        'generated_object_invocations':0}
    with policy.module_compiler_v9_core_scope(args.manifest, args.manifest_sha256) as producer:
        policy.require(policy.source_count_contract_for_manifest(producer.composition.value)
            == args.source_count_contract, 'native control source-count contract differs from its manifest')
        binding = producer.composition.identity()
        with (patch('hepta.hia_program._primitive_structure',
                    side_effect=AssertionError('host declaration policy called')),
              patch('hepta.hia_program._verify_function',
                    side_effect=AssertionError('host body policy called'))):
            if args.native_case == 'words':
                checked = verify_program(owned_program())
                observation = producer.core_admission_evidence(checked)
                policy.validate_observation(observation, checked, binding)
                old = verify_program(small_program())
                old_observation = producer.core_admission_evidence(old)
                report['positive_observations'] = [observation, old_observation]
                policy.require(observation['observation_scope'] == old_observation['observation_scope']
                    and old_observation['invocation'] == observation['invocation'] + 1,
                    'actual native observations lost their original owner sequence')
                report['retained_observation_rejections'] = reject_observations(observation, checked, binding)
                report['native_input_rejections'] = []
                for label, value, expected in rejected_inputs():
                    try:
                        verify_program(value)
                    except HIAProgramRejected as error:
                        policy.require(error.code == expected, 'native Core rejected another input boundary: ' + label)
                        report['native_input_rejections'].append({'name':label,
                            'code':error.code, 'message':str(error)})
                    else:
                        raise AssertionError('native Core accepted invalid input: ' + label)
                # A changed selector must fail before the existing image can
                # be invoked or host declaration/body policy can be reached.
                with patch.dict(os.environ, {policy.core.SELECTOR: str(producer.composition.core_manifest_path) + '.missing'}):
                    try:
                        producer.core_admission_evidence(checked)
                    except ValueError as error:
                        policy.require('selector' in str(error) or 'selection' in str(error),
                            'missing owner failed at an unrelated boundary')
                        report['missing_owner_refusal'] = {'type':type(error).__name__, 'message':str(error)}
                    else:
                        raise AssertionError('changed Core selector fell back')
                producer.check_selection()
            else:
                from hepta.hia_agent_assembly import assemble_program
                source = module._read(ROOT / 'examples/hia_bootstrap/selfhost.hepta', module.SOURCE_FILE_LIMIT).raw
                policy.require(policy.digest(source) == module.SOURCE_SHA, 'complete compiler source changed')
                checked = assemble_program(source)
                document = checked.as_dict()
                counts = (len(document['functions']), sum(len(f['blocks']) for f in document['functions']),
                    sum(len(b['ops']) for f in document['functions'] for b in f['blocks']))
                policy.require(counts == (126, 1520, 8057)
                    and len(checked.canonical_bytes) == 1170914 and 'exports' not in document
                    and checked.sha256 == '9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e',
                    'complete original v9 compiler bodies changed')
                report['complete_compiler'] = {'source_sha256':policy.digest(source),
                    'canonical_core_sha256':checked.sha256, 'canonical_core_bytes':len(checked.canonical_bytes),
                    'functions':counts[0], 'blocks':counts[1], 'operations':counts[2],
                    'all_original_function_bodies_retained':True,
                    'scratch_sizes':list(policy.core.scratch_sizes(len(checked.canonical_bytes)))}
                if args.native_case == 'complete':
                    report['positive_observations'] = [producer.core_admission_evidence(checked)]
                else:
                    borrowed = deepcopy(document)
                    borrowed['exports'] = ['f0']
                    policy.require(borrowed['functions'] == document['functions'], 'borrowed control removed a compiler body')
                    try:
                        verify_program(borrowed)
                    except HIAProgramRejected as error:
                        policy.require(error.code == 'E_HIA_TYPE'
                            and str(error) == 'E_HIA_TYPE: public exports cannot carry resource descriptors',
                            'complete borrowed export failed at another Core boundary')
                        report['borrowed_export_refusal'] = {'code':error.code, 'message':str(error)}
                    else:
                        raise AssertionError('borrowed compiler entry was accepted')
        producer.check_selection()
    after, current, _ = source_identity(args.expected_head,
        source_count_contract=args.source_count_contract)
    policy.require(after == before and current == source_raw, 'native Core functional source changed')
    report.update(status='ACTUAL_NATIVE_CORE_CASE_PASS', source_unchanged=True,
        source_map_sha256=policy.digest(source_raw))
    save(args.output / 'result.json', policy.canonical(report))
    print(json.dumps({'status':report['status'], 'case':args.native_case}, sort_keys=True), flush=True)


def replace_json(files, name, value):
    files[name] = policy.canonical(value)


def change_native(files, field, value):
    receipt = module._decode(files['core-admission.receipt.json'])
    raw = module._decode(files['core-admission.stdout.log'])
    receipt[field] = value
    if field in raw:
        raw[field] = value
    build = module._decode(files['core-admission.build.json'])
    build['native_compile_receipt'] = receipt
    replace_json(files, 'core-admission.receipt.json', receipt)
    replace_json(files, 'core-admission.stdout.log', raw)
    replace_json(files, 'core-admission.build.json', build)


def mutated_package(files, value, name):
    files, value = deepcopy(files), deepcopy(value)
    expected = 'closed current native Core composition required'
    if name == 'release-claim':
        value['qualification'] = 'release'
    elif name == 'extra-file':
        value['files']['unowned.image.bin'] = {'bytes':1, 'sha256':'0' * 64}
    elif name == 'current-source':
        source = module._decode(files['core-source-map.json'])
        source['files'][policy.CORE_SOURCE]['sha256'] = '0' * 64
        replace_json(files, 'core-source-map.json', source)
        value['source_map_sha256'] = policy.digest(files['core-source-map.json'])
        expected = 'complete Core composition source closure differs'
    elif name == 'helper-selector':
        helper = module._decode(files['core-helpers.json'])
        helper['helpers'][0]['selector'] = 'HEPTA_HIA_FUNCTION_SHAPE_MANIFEST'
        replace_json(files, 'core-helpers.json', helper)
        expected = 'composition must select exactly its single original HIA Core owner'
    elif name == 'compiler-lineage':
        manifest = module._decode(files['core-admission.manifest.json'])
        manifest['compiler_sha256'] = '0' * 64
        replace_json(files, 'core-admission.manifest.json', manifest)
        build = module._decode(files['core-admission.build.json'])
        build['manifest'] = manifest
        replace_json(files, 'core-admission.build.json', build)
        observation = module._decode(files['core-build-observation.json'])
        observation['core_manifest_sha256'] = policy.digest(files['core-admission.manifest.json'])
        replace_json(files, 'core-build-observation.json', observation)
        replace_json(files, 'core-helpers.json', policy.helper_value(observation['core_manifest_sha256']))
        expected = 'current Core owner manifest differs'
    elif name == 'boolean-native-result':
        change_native(files, 'core_u32', True)
        expected = 'Core owner lacks its exact successful native compiler observation'
    elif name == 'output-tail':
        data = files['core-admission.output.bin']
        files['core-admission.output.bin'] = data[:-1] + bytes([data[-1] ^ 1])
        change_native(files, 'output_sha256', policy.digest(files['core-admission.output.bin']))
        expected = 'Core image differs from its original native output prefix or retained tail'
    elif name in {'incomplete-owner', 'foreign-head', 'whole-worker-claim'}:
        observation = module._decode(files['core-build-observation.json'])
        if name == 'incomplete-owner':
            owner = module._decode(files['core-admission-owner.json'])
            owner['cleanup']['observed_echild'] = False
            replace_json(files, 'core-admission-owner.json', owner)
            observation['owner'] = {**owner, 'receipt_sha256':policy.digest(files['core-admission-owner.json']),
                'supervisor_returncode':observation['owner']['supervisor_returncode']}
        elif name == 'foreign-head':
            observation['head'] = '0' * 40
        else:
            observation['scope']['whole_worker_self_hosted'] = True
        replace_json(files, 'core-build-observation.json', observation)
        expected = 'Core composition lacks its original completed bounded owner'
    else:
        raise ValueError('unknown retained-byte control')
    for filename, data in files.items():
        value['files'][filename] = {'bytes':len(data), 'sha256':policy.digest(data)}
    return files, value, expected


def publish(directory, files, value):
    directory.mkdir(mode=0o700)
    for name, data in files.items():
        save(directory / name, data)
    (directory / 'hia-core-json').chmod(0o700)
    raw = policy.canonical(value)
    path = directory / 'module-core-manifest.json'
    save(path, raw)
    return path, policy.digest(raw)


def run(args):
    before, source_raw, _ = source_identity(args.expected_head,
        source_count_contract=args.source_count_contract)
    selection = policy.ModuleV9CoreSelection(args.manifest, args.manifest_sha256)
    policy.require(policy.source_count_contract_for_manifest(selection.value)
        == args.source_count_contract, 'control source-count contract differs from its manifest')
    policy.require(selection.module_selection.proof['head'] == args.expected_head,
        'composition belongs to another exact public head')
    args.output.mkdir(mode=0o700, parents=True, exist_ok=False)
    save(args.output / 'source-before.json', source_raw)
    report = {'schema':'hepta.audit.current-v9-native-core-controls.v1', 'status':'PENDING',
        'head':args.expected_head, 'manifest_sha256':args.manifest_sha256,
        'source_checkout':before, 'package_positives':[], 'package_rejections':[], 'native_cases':[],
        'scope':{'native_case_wall_seconds':20, 'cleanup_seconds':3,
            'input_bytes_limit':8388608, 'nodes_limit':262144, 'depth_limit':64,
            'functions_limit':1024, 'blocks_per_function_limit':4096,
            'host_declaration_and_body_functions_forbidden_in_native_cases':True,
            'rust_mcp_exercised':False, 'ordinary_worker_exercised':False,
            'copied_package_restores_physical_custody':False,
            'all_input_refinement_proved':False, 'generated_object_invocations':0}}
    failure = None
    try:
        files = {name:policy.read_artifact(args.manifest.parent / name,
            allow_empty=name in policy.EMPTY_FILES).raw for name in policy.FILES}
        value = deepcopy(selection.value)
        report['package_positives'].append({'name':'original-builder-package', 'identity':selection.identity()})
        copy_path, copy_pin = publish(args.output / 'same-bytes-new-directory', files, value)
        copied = policy.ModuleV9CoreSelection(copy_path, copy_pin)
        policy.require(copied.identity() == selection.identity(), 'same-byte install identity changed on relocation')
        report['package_positives'].append({'name':'same-bytes-new-directory', 'identity':copied.identity()})
        for name in ('release-claim', 'extra-file', 'current-source', 'helper-selector',
                'compiler-lineage', 'boolean-native-result', 'output-tail', 'incomplete-owner',
                'foreign-head', 'whole-worker-claim'):
            changed_files, changed_value, message = mutated_package(files, value, name)
            path, pin = publish(args.output / name, changed_files, changed_value)
            try:
                policy.ModuleV9CoreSelection(path, pin)
            except policy.SelfhostBuildRejected as error:
                policy.require(error.code == 'E_HIA_MODULE_V9_CORE_INSTALLATION' and message in str(error),
                    're-pinned package failed at an unrelated boundary: ' + name)
                report['package_rejections'].append({'name':name, 'code':error.code, 'message':str(error),
                    'repinned_outer_sha256':pin})
            else:
                raise AssertionError('invalid composition accepted: ' + name)
        for case in ('words', 'complete', 'borrowed-export'):
            directory = args.output / ('native-' + case)
            directory.mkdir(mode=0o700)
            owner = run_owned([sys.executable, '-I', '-B', str(Path(__file__).resolve()),
                '--manifest', str(args.manifest), '--manifest-sha256', args.manifest_sha256,
                '--expected-head', args.expected_head, '--output', str(directory), '--native-case', case,
                '--source-count-contract', args.source_count_contract],
                cwd=ROOT, env={'PATH':os.defpath}, stdout_path=directory / 'stdout.raw',
                stderr_path=directory / 'stderr.raw', receipt_path=directory / 'owner.json',
                qualification_seconds=20)
            row = {'case':case, 'owner':owner, 'directory':directory.name}
            report['native_cases'].append(row)
            policy.require(module.completed_owner(owner), 'native Core case missed its original owner deadline: ' + case)
            raw = module._read(directory / 'result.json', policy.LIMIT).raw
            result = module._decode(raw)
            policy.require(result.get('status') == 'ACTUAL_NATIVE_CORE_CASE_PASS'
                and result.get('head') == args.expected_head and result.get('case') == case
                and result.get('manifest_sha256') == args.manifest_sha256
                and result.get('source_map_sha256') == policy.digest(source_raw)
                and result.get('source_unchanged') is True, 'native Core case result differs')
            row.update(result_sha256=policy.digest(raw), result=result)
        selection.check()
        after, current, _ = source_identity(args.expected_head,
            source_count_contract=args.source_count_contract)
        save(args.output / 'source-after.json', current)
        policy.require(after == before and current == source_raw, 'composition control source changed')
        report.update(status='ACTUAL_CURRENT_V9_NATIVE_CORE_CONTROLS_PASS',
            source_checkout_after=after, source_unchanged=True)
    except BaseException as error:
        failure = error
        report.update(status='FAIL', error={'type':type(error).__name__, 'message':str(error)})
        raise
    finally:
        final_error = None
        if not (args.output / 'source-after.json').exists():
            try:
                after, current, _ = source_identity(args.expected_head,
                    source_count_contract=args.source_count_contract)
                save(args.output / 'source-after.json', current)
                report['source_checkout_after'] = after
                report['source_unchanged'] = after == before and current == source_raw
                policy.require(report['source_unchanged'], 'composition control source changed before completion')
            except BaseException as error:
                final_error = error
                report.update(status='FAIL', source_unchanged=False,
                    source_after_error={'type':type(error).__name__, 'message':str(error)})
                if failure is None:
                    report['error'] = report['source_after_error']
        save(args.output / 'report.json', policy.canonical(report))
        print(json.dumps({'status':report['status'], 'package_positives':len(report['package_positives']),
            'package_rejections':len(report['package_rejections']), 'native_cases':len(report['native_cases'])},
            sort_keys=True), flush=True)
        if final_error is not None and failure is None:
            raise final_error


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--manifest-sha256', required=True)
    parser.add_argument('--expected-head', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--native-case', choices=('words', 'complete', 'borrowed-export'))
    parser.add_argument('--source-count-contract',
        choices=(policy.SOURCE_COUNT_V1, policy.SOURCE_COUNT_V2, policy.SOURCE_COUNT_V3), default=policy.SOURCE_COUNT_V1)
    args = parser.parse_args()
    args.manifest = args.manifest.resolve(strict=True)
    args.output = args.output.absolute()
    if args.native_case:
        native_case(args)
    else:
        run(args)
