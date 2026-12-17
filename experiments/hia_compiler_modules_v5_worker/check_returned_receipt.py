"""One native build followed by mutation of its actual returned receipt object.

R3's similarly named control mutated a deepcopied log entry. This new observation
holds the real build return reference; no generated object is executed.
"""
from __future__ import annotations
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from experiments.hia_compiler_modules_v5_install.selection import ModuleProducer, canonical, digest
from hepta.hia_agent_store import AgentRejected
from hepta.hia_program import verify_program
from hepta.hia_program_selfhost import SelfhostBuildRejected
from tools.hia_agent_native_qualification import add_program


def run(manifest, pin, output):
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    report = {'schema': 'hepta.audit.module-install-actual-returned-receipt-r4.v1',
        'status': 'PENDING', 'manifest_sha256': pin, 'native_compiler_processes': 0,
        'generated_object_invocations': 0, 'controls': {},
        'source_sha256': digest(Path(__file__).read_bytes()),
        'r3_correction': 'R3 actual_returned_build_identity_detached mutated a deepcopy in the observation log, not the real return object.',
        'r3_original_results_rewritten': False}
    producer = ModuleProducer(manifest, pin)
    initial_description = canonical(producer.description())
    initial_preimage = producer.module_selection._metadata_preimage
    doc = add_program(optimized=True, increment=2, typ='u32')
    doc['schema'] = 'hepta.hia.program.v8'
    core = verify_program(doc)
    try:
        # Retain the actual returned reference. The separate copy is evidence.
        returned = producer.build(core, output / 'candidate.o', kind='object',
            machine_plan=None, timeout_seconds=20)
        report['native_compiler_processes'] += 1
        logged_before = deepcopy(returned)
        data = (output / 'candidate.o').read_bytes()
        producer.check_receipt(returned, core, data)
        mutations = [
            ('real_returned_cold_bool', ('scope', 'full_cold_qualification_passed'), True),
            ('real_returned_cold_bool_to_int', ('scope', 'full_cold_qualification_passed'), 0),
            ('real_returned_function_int_to_float', ('scope', 'compiler_original_functions'), 126.0),
            ('real_returned_source_pin', ('source_sha256', 'examples/hia_bootstrap/selfhost.hepta'), '0' * 64),
        ]
        for name, (section, field), value in mutations:
            original = returned['module_installation'][section][field]
            returned['module_installation'][section][field] = value
            try:
                producer.check_receipt(returned, core, data)
            except (SelfhostBuildRejected, AgentRejected) as exc:
                report['controls'][name] = {'code': exc.code, 'message': str(exc)}
            else:
                raise AssertionError('actual returned object accepted: ' + name)
            if (canonical(producer.description()) != initial_description
                    or producer.module_selection._metadata_preimage != initial_preimage):
                raise AssertionError('actual returned object aliased internal fixed identity')
            producer.module_selection.check()
            returned['module_installation'][section][field] = original
        producer.check_receipt(returned, core, data)
        if canonical(returned) != canonical(logged_before):
            raise AssertionError('original returned receipt not restored')
        report.update(actual_returned_object_mutated_directly=True,
            internal_canonical_preimage_unchanged=True,
            description_unchanged_after_each_mutation=True,
            original_receipt=logged_before, object_sha256=sha256(data).hexdigest(),
            status='ACTUAL_RETURNED_RECEIPT_ALIAS_AND_TYPE_CONTROLS_PASS')
    except BaseException as exc:
        report.update(status='FAIL', error={'type': type(exc).__name__, 'message': str(exc)})
        raise
    finally:
        (output / 'r4-actual-returned-receipt.json').write_bytes(canonical(report))
        print(json.dumps({'status': report['status'], 'compiler_processes': report['native_compiler_processes'],
            'controls': len(report['controls']), 'generated_object_invocations': 0}), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', required=True, type=Path)
    parser.add_argument('--manifest-sha256', required=True)
    parser.add_argument('--output', required=True, type=Path)
    a = parser.parse_args()
    run(a.manifest.resolve(), a.manifest_sha256, a.output.resolve())
