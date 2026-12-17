"""Qualify one explicit module-built installation through the ordinary Agent.

This is a finite development observation. The unchanged object-only producer
performs the native compilations; a separate C caller checks one emitted object.
No default selection, shared delivery, execution profile or cold gate is added.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from experiments.hia_compiler_modules_v5_install import selection as policy
from hepta.hia_agent_contract import installation_manifest
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected
from hepta.hia_program import verify_program
from hepta.hia_program_selfhost import SelfhostBuildRejected
from tools.hia_agent_native_qualification import Session, ToolClient, add_program
from tools.hia_selfhost_process_owner import run_owned


def digest(raw):
    return sha256(raw).hexdigest()


def write_json(path, value):
    with path.open('xb') as stream:
        stream.write(policy.canonical(value))


def qualify(manifest, pin, output):
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    report = {'schema': 'hepta.audit.module-classic-install-qualification.v1',
        'status': 'PENDING', 'manifest_sha256': pin, 'checks': {}, 'controls': {},
        'compiler_calls': [], 'agent_calls': [], 'generated_program_native_calls': 0,
        'qualification_source_sha256': digest(Path(__file__).read_bytes()),
        'scope': {'explicit_operator_context_api': True, 'rust_mcp_or_ssh_exercised': False,
            'default_selected': False, 'native_execution_authority_granted': False,
            'full_cold_qualification_passed': False, 'all_input_refinement_proved': False,
            'copied_state_restores_physical_custody': False,
            'arbitrary_user_module_partitioning': False}}
    def require(name, condition):
        report['checks'][name] = bool(condition)
        if not condition:
            raise AssertionError(name)
    def refused(name, action):
        try:
            action()
        except (SelfhostBuildRejected, AgentRejected) as exc:
            report['controls'][name] = {'code': exc.code, 'message': str(exc)}
        else:
            raise AssertionError('control accepted: ' + name)
    service = None
    try:
        initial_default = installation_manifest()
        initial_sources = policy.source_pins()
        document = add_program(optimized=True, increment=2, typ='u32')
        document['schema'] = 'hepta.hia.program.v8'
        checked = verify_program(document)
        write_json(output / 'candidate.core.json', checked.as_dict())
        workload = {'schema': 'hepta.hia.agent.workload.v1', 'warmup_iterations': 0,
            'repetitions': 1, 'cases': [{'function': 'transform', 'arguments': [x],
                'expected': {'status': 'returned', 'values': [(x + 2) & 0xffffffff]}}
                for x in (0, 35, 0xffffffff)]}
        require('default producer absent before explicit selection', policy.COMPILER_PRODUCER.get() is None)
        refused('wrong_outer_pin', lambda: policy.ModuleSelection(manifest, '0' * 64))
        base = manifest.with_name('compiler-manifest.json')
        refused('legacy_manifest_is_not_module_manifest', lambda: policy.ModuleSelection(base, digest(base.read_bytes())))
        with policy.module_compiler_scope(manifest, pin) as producer:
            initial_description = producer.description()
            require('module identity remains development and cold None',
                    initial_description['compiler_cold_report_sha256'] is None
                    and initial_description['module_installation']['scope']['full_cold_qualification_passed'] is False)
            service = HIAAgentService(output / 'agent-state')
            client = ToolClient(service.call)
            session = Session(client, prefix='module-built-classic-installation')
            compiler = session.read_json(session.manifest['profile_manifests']['compiler'])
            backend = session.read_json(session.manifest['profile_manifests']['backend'])
            report['discovery'] = {'compiler': compiler, 'backend': backend,
                'installation': session.manifest['installation']}
            require('actual discovery binds explicit module producer',
                    compiler['backend'] == 'hia-selfhost'
                    and compiler['producer'] == backend['producer'] == initial_description
                    and backend['core_schemas'] == ['hepta.hia.program.v8']
                    and backend['output_kinds'] == ['object']
                    and session.manifest['installation']['worker_sha256'] == initial_default['worker_sha256']
                    and session.manifest['installation']['backend_sha256'] != initial_default['backend_sha256'])
            session.freeze(workload)
            candidate = session.import_program(document)
            admitted = session.verify(candidate)
            require('whole Core admission before code generation',
                    admitted['checks'][0]['status'] == 'proved' and not report['compiler_calls'])
            arguments = session.arguments(candidate=candidate, backend_profile=session.backend,
                output_kind='object', codegen={'kind': 'canonical', 'lowering_profile': session.profiles['lowering']},
                verification_receipts=[admitted['verification_receipt']])
            build_original = producer.build
            def tracked_build(program, destination, **kwargs):
                result = build_original(program, destination, **kwargs)
                report['compiler_calls'].append(deepcopy(result))
                return result
            with (patch.object(producer, 'build', side_effect=tracked_build),
                  patch('hepta.hia_program_native._Emitter.render', side_effect=AssertionError('Python machine emitter forbidden')),
                  patch('hepta.hia_machine_elf.write_elf_object', side_effect=AssertionError('Python object emitter forbidden'))):
                emitted_response = client.call('hia_emit', arguments)
                emitted = emitted_response['result']
                encoded = session.encoding(candidate, emitted)
                require('actual native emit and encoding replay', len(report['compiler_calls']) == 2
                        and encoded['checks'][0]['status'] == 'proved')
                require('same request replays without compile', client.call('hia_emit', arguments) == emitted_response
                        and len(report['compiler_calls']) == 2)
                report['agent_calls'].extend(client.records)
                service.close()
                service = HIAAgentService(output / 'agent-state')
                client = ToolClient(service.call)
                require('fresh service replays retained producer receipt', client.call('hia_emit', arguments) == emitted_response
                        and len(report['compiler_calls']) == 2)
                resumed = Session(client, prefix='module-built-classic-resume')
                built = resumed.read_json(emitted['build_receipt'])
                data = resumed.read(emitted['native_artifact'])
                raw_receipt = built['native_build']['producer_receipt']
                producer.check_receipt(raw_receipt, checked, data)
                require('retained object belongs to exact module installation',
                        raw_receipt['module_installation'] == initial_description['module_installation']
                        and digest(data) == emitted['native_artifact']['sha256']
                        and raw_receipt['capture']['execution'] == 'sealed-memfd-exec'
                        and raw_receipt['capture']['leader_reaped'] is True)
                report['agent_calls'].extend(client.records)
            (output / 'candidate.o').write_bytes(data)
            write_json(output / 'retained-build-receipt.json', built)
            write_json(output / 'retained-encoding-receipt.json', encoded)
            for label, mutate in (
                ('cold_false_to_true', lambda x: x['module_installation']['scope'].__setitem__('full_cold_qualification_passed', True)),
                ('cold_false_to_integer_zero', lambda x: x['module_installation']['scope'].__setitem__('full_cold_qualification_passed', 0)),
                ('function_integer_to_float', lambda x: x['module_installation']['scope'].__setitem__('compiler_original_functions', 126.0)),
                ('source_identity_zeroed', lambda x: x['module_installation']['source_sha256'].__setitem__('examples/hia_bootstrap/selfhost.hepta', '0' * 64)),
                ('module_identity_missing', lambda x: x.pop('module_installation'))):
                changed = deepcopy(raw_receipt)
                mutate(changed)
                refused(label, lambda: producer.check_receipt(changed, checked, data))
                require('identity unchanged after ' + label, producer.description() == initial_description)
            raw_returned = report['compiler_calls'][0]
            raw_returned['module_installation']['scope']['full_cold_qualification_passed'] = True
            refused('actual_returned_build_identity_detached', lambda: producer.check_receipt(raw_returned, checked, data))
            require('actual returned build mutation cannot alter selection', producer.description() == initial_description)
            raw_returned['module_installation']['scope']['full_cold_qualification_passed'] = False
            returned_description = producer.description()
            returned_description['module_installation']['source_sha256']['examples/hia_bootstrap/selfhost.hepta'] = '0' * 64
            returned_description['module_installation']['scope']['compiler_original_functions'] = 0
            require('returned description is fully detached', producer.description() == initial_description)
            producer.module_selection.provenance['scope']['full_cold_qualification_passed'] = True
            refused('internal_metadata_preimage_changed', producer.module_selection.check)
            producer.module_selection.provenance['scope']['full_cold_qualification_passed'] = False
            producer.module_selection.check()
            refused('nested_operator_selection', lambda: policy.module_compiler_scope(manifest, pin).__enter__())
            refused('shared_output_not_enabled', lambda: producer.build(checked, output / 'forbidden.so', kind='shared', machine_plan=None, timeout_seconds=20))
            wrong = deepcopy(document)
            wrong['schema'] = 'hepta.hia.program.v9'
            refused('implicit_core_schema_upgrade', lambda: producer.build(verify_program(wrong), output / 'forbidden-v9.o', kind='object', machine_plan=None, timeout_seconds=20))
            require('refused outputs absent', not (output / 'forbidden.so').exists() and not (output / 'forbidden-v9.o').exists())
            files = {name: (manifest.parent / name).read_bytes() for name in policy.IMAGE_FILES + policy.RECORD_FILES}
            provenance, legacy = deepcopy(producer.module_selection.provenance), producer.selection.value
            owner = json.loads(files['native-owner.json'])
            for label, edit in (
                ('owner_bool_returncode', lambda x: x.__setitem__('returncode', False)),
                ('owner_remaining_child', lambda x: x['cleanup'].__setitem__('remaining_direct_children', [123456])),
                ('owner_cleanup_error', lambda x: x['cleanup'].__setitem__('errors', ['controlled'])),
                ('owner_float_execution_budget', lambda x: x.__setitem__('qualification_seconds', 20.0))):
                bad = deepcopy(owner)
                edit(bad)
                altered = dict(files, **{'native-owner.json': policy.canonical(bad)})
                refused(label, lambda: policy.check_layout(altered, provenance, legacy))
            for label, edit in (
                ('scope_bool_as_int', lambda x: x['scope'].__setitem__('default_selected', 0)),
                ('layout_int_as_float', lambda x: x['layout'].__setitem__('module_entry_offset', float(policy.ENTRY_OFFSET))),
                ('layout_wrong_entry', lambda x: x['layout'].__setitem__('module_entry_offset', policy.ENTRY_OFFSET + 1))):
                altered = deepcopy(provenance)
                edit(altered)
                refused(label, lambda: policy.check_layout(files, altered, legacy))
            changed = deepcopy(json.loads(files['module-observation.json']))
            changed['source_pins'] = {}
            refused('historical_source_map_removed', lambda: policy.check_layout(dict(files, **{'module-observation.json': policy.canonical(changed)}), provenance, legacy))
            require('no native compiler calls during metadata controls', len(report['compiler_calls']) == 2)
            service.close()
            service = None
        require('default selection restored', policy.COMPILER_PRODUCER.get() is None and installation_manifest() == initial_default)
        require('pinned source inputs unchanged', policy.source_pins() == initial_sources)
        caller = output / 'caller.c'
        caller.write_text('#include <stdint.h>\n#include <stdio.h>\nextern uint32_t transform(uint32_t);\n'
            'int main(void) { for (uint32_t x=0; x<256; ++x) if(transform(x)!=x+2) return 1; '
            'if(transform(UINT32_MAX)!=1 || transform(UINT32_MAX-1)!=0) return 2; '
            'puts("258 mathematical oracle cases passed"); return 0; }\n')
        cc = shutil.which('cc')
        if cc is None:
            raise RuntimeError('separate C ABI observer compiler unavailable')
        command = [cc, '-std=c11', '-Werror', str(caller), str(output / 'candidate.o'),
                   '-Wl,-z,defs,-z,noexecstack', '-o', str(output / 'caller')]
        compiled = subprocess.run(command, capture_output=True, timeout=20)
        (output / 'caller-build.stdout').write_bytes(compiled.stdout)
        (output / 'caller-build.stderr').write_bytes(compiled.stderr)
        report['observer_compile'] = {'argv': command, 'returncode': compiled.returncode,
            'stdout_sha256': digest(compiled.stdout), 'stderr_sha256': digest(compiled.stderr),
            'purpose': 'independent test caller only; does not generate HIA object bytes'}
        require('separate observer compiled', compiled.returncode == 0)
        owner = run_owned([str(output / 'caller')], cwd=output, env={'PATH': os.defpath},
            stdout_path=output / 'caller.stdout', stderr_path=output / 'caller.stderr',
            receipt_path=output / 'caller.owner.json', qualification_seconds=5)
        report['observer_owner'] = owner
        require('emitted object caller completed under owned cleanup', owner['returncode'] == 0
            and owner['timed_out'] is False and owner['exit_observed_before_deadline'] is True
            and owner['cleanup']['complete'] is True and owner['cleanup']['observed_echild'] is True
            and owner['cleanup']['leader_reaped'] is True and owner['cleanup']['errors'] == []
            and owner['cleanup']['remaining_direct_children'] == [])
        require('native result matches 258 arithmetic cases', (output / 'caller.stdout').read_bytes() == b'258 mathematical oracle cases passed\n'
                and (output / 'caller.stderr').read_bytes() == b'')
        report['generated_program_native_calls'] = 258
        report['status'] = 'EXPLICIT_MODULE_INSTALLATION_ORDINARY_AGENT_PATH_PASS'
    except BaseException as exc:
        report['status'] = 'FAIL'
        report['error'] = {'type': type(exc).__name__, 'message': str(exc)}
        raise
    finally:
        if service is not None:
            service.close()
        write_json(output / 'qualification.json', report)
        print(json.dumps({'status': report['status'], 'checks': len(report['checks']),
                          'controls': len(report['controls']), 'compiler_calls': len(report['compiler_calls'])}), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', required=True, type=Path)
    parser.add_argument('--manifest-sha256', required=True)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    qualify(args.manifest.resolve(), args.manifest_sha256, args.output.resolve())
