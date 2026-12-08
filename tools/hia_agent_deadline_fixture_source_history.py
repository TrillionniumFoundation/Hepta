"""Exact two-edit deadline fixture successor; predecessor bytes are data only.

The current test builds its identical looping input once inside the original
three-second context. It retains the original workload, deadline and all wall
window controls. This source relation qualifies no current product execution.
The fixed seven-method additive reader remains unchanged and accepts only its
original complete input after this separately labelled inverse.
"""
from hashlib import sha256
from pathlib import Path

SELF = 'tools/hia_agent_deadline_fixture_source_history.py'
CALLER = 'tests/test_hia_agent_native_tools.py'
CURRENT = {'bytes': 57719, 'sha256': 'dc45d1f6f0ab0106b1fbcf01bd8d5165cac4be07cfaf157099f0a261105f19eb'}
PRIOR = {'bytes': 57234, 'sha256': 'fb115d1cd664cbecf0825591b487895b51ae7022e00d409fd5f5752a1c477769'}
METHOD = 'NativeLifecycleTests.test_reference_loop_cannot_restart_or_overrun_frozen_context_deadline'
HUNKS = (
    (34990, 34990,
     b'        _base, _candidate, baseline, build, receipts = self.build_pair(\n'
     b'            document=looping, candidate=looping, workload=workload,\n'
     b'            budget={"max_total_wall_ms": 3000, "max_native_wall_ms": 1000})\n'
     b'        frozen = next(row["response"]["result"] for row in reversed(self.client.records)\n'
     b'                      if row["tool"] == "hia_context")\n',
     b'        budget = {"max_total_wall_ms": 3000, "max_native_wall_ms": 1000}\n'
     b'        self.session.freeze(workload, budget=budget)\n'
     b'        program = self.session.import_program(looping)\n'
     b'        frozen = self.session.freeze(workload, baseline=program, budget=budget)\n'
     b'        # Both sides are the same loop. Build it once in the target context so\n'
     b"        # duplicate fixture work cannot consume the reference runner's budget.\n"
     b'        # Verification, emission and the independent encoding check still run\n'
     b'        # inside that original three-second context; no old receipt is reused.\n'
     b'        check = self.session.verify(program)\n'
     b'        build = self.session.emit(program, receipts=[check["verification_receipt"]])\n'
     b'        encoding = self.session.encoding(program, build)\n'
     b'        receipts = [check["verification_receipt"], encoding["verification_receipt"]]\n'),
    (38398, 38886,
     b'            evaluation = self.session.evaluate(baseline, build, receipts=receipts)\n',
     b'            evaluation = self.session.evaluate(build, build, receipts=receipts)\n'),
)
_EXECUTED_PATH = Path(__file__)
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('deadline fixture source relation requires complete immutable bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def verify_executed_source(raw):
    if (type(raw) is not bytes or raw != _EXECUTED_SOURCE
            or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE):
        raise ValueError('deadline fixture imported another complete source relation')


def predecessor(raw):
    """Restore the complete fixed D caller, then replay both edits exactly."""
    if pin(raw) != CURRENT:
        raise ValueError('deadline fixture complete current caller differs')
    prior = raw
    for old_at, new_at, before, after in reversed(HUNKS):
        if prior[new_at:new_at + len(after)] != after:
            raise ValueError('deadline fixture exact successor edit differs')
        prior = prior[:new_at] + before + prior[new_at + len(after):]
    if pin(prior) != PRIOR:
        raise ValueError('deadline fixture complete predecessor differs')
    replay = prior
    for old_at, new_at, before, after in reversed(HUNKS):
        if replay[old_at:old_at + len(before)] != before:
            raise ValueError('deadline fixture exact predecessor edit differs')
        replay = replay[:old_at] + after + replay[old_at + len(before):]
    if replay != raw:
        raise ValueError('deadline fixture complete forward replay differs')
    return prior, {
        'schema': 'hepta.hia.agent-deadline-fixture-source-relation.v1',
        'path': CALLER,
        'physical_current': dict(CURRENT),
        'complete_predecessor': dict(PRIOR),
        'changed_method': METHOD,
        'exact_edit_count': 2,
        'complete_inverse_and_forward_replay_verified': True,
        'original_test_ids_retained': True,
        'original_deadline_and_wall_controls_retained': True,
        'prior_projection_is_physical_source': False,
        'physical_capture_rewritten': False,
        'current_product_execution_qualified': False,
        'whole_native_stack_qualified': False,
    }
