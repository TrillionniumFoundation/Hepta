"""Finite source controls for the exact publication policies; no native execution."""
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path
import copy
import hashlib
import json
import struct
import tempfile
import unittest

from hepta.cli import _reference_hia_main
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View

ROOT = Path(__file__).resolve().parent
PARENT_MAGIC = 3544406867423873352
PUBLISH_MAGIC = 3544406931680610632
PLAN_MAGIC = 3544409130703866184
MODE = int.from_bytes(b'HIAPDG01', 'little')
OBSERVATION = int.from_bytes(b'HIAPEX01', 'little')
U64 = (1 << 64) - 1
OBSERVATIONS = []


def put(buffer, at, value):
    struct.pack_into('<Q', buffer, at, value & U64)


def get(buffer, at):
    return struct.unpack_from('<Q', buffer, at)[0]


def call(program, function, buffers, scalars=()):
    machine = _Machine(program, 1_000_000, 0, None, 64)
    # These controls deliberately interpret the complete independently admitted
    # HIA source. Refuse an installed/native selector instead of silently using
    # a different engine or claiming native qualification.
    assert machine.scalar_reference is None
    assert machine.package_scalar_reference() is None
    params = machine.functions[function]['params']
    args = []
    for index, buffer in enumerate(buffers):
        args.append(_View(_Owner(-index - 1, buffer), params[index]['type'] == 'mutbuf'))
    args.extend(scalars)
    values = machine.invoke(machine.functions[function], args)
    assert machine.allocations == machine.frees == machine.live_bytes == 0
    return values[0]


def state(magic, phase, result, *, mode=MODE, sequence=7):
    workspace = bytearray(98304)
    for offset, value in ((0, magic), (8, phase), (16, sequence), (24, sequence),
                          (32, result), (232, mode)):
        put(workspace, offset, value)
    return workspace


def plan(output):
    result = struct.unpack_from('<12Q', output)
    assert result[0] == PLAN_MAGIC
    return result


class PublicationPolicyControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.programs = {}
        for version in ('before', 'candidate'):
            for name in ('publication_program', 'publication_policy'):
                path = ROOT / version / 'examples/hia_bootstrap/core_edit' / (name + '.hepta')
                cls.programs[version, name] = assemble_program(path.read_bytes())

    def parent(self, workspace, output=None, *, before=False):
        output = bytearray(1048576) if output is None else output
        result = call(self.programs['before' if before else 'candidate', 'publication_program'],
                      'f0', [bytearray(b'/tmp/publication-parent/target'), output, workspace])
        self.assertEqual(result, 96)
        return output, plan(output)

    def publisher(self, workspace, output=None, *, before=False):
        output = bytearray(1048576) if output is None else output
        result = call(self.programs['before' if before else 'candidate', 'publication_policy'],
                      'f0', [bytearray(b'valid payload'), output, workspace])
        self.assertEqual(result, 96)
        return output, plan(output)

    def test_full_original_functions_retained(self):
        before = self.programs['before', 'publication_program'].as_dict()
        after = self.programs['candidate', 'publication_program'].as_dict()
        old = {f['name']: f for f in before['functions']}
        new = {f['name']: f for f in after['functions']}
        self.assertEqual(set(new) - set(old), {'program_entry', 'program_parent_probe',
                                              'program_parent_observe', 'render_publication_observation'})
        for name, fn in old.items():
            if name == 'f10':
                continue
            observed = copy.deepcopy(new['program_entry' if name == 'f0' else name])
            observed['name'] = name
            self.assertEqual(fn, observed, name)
        before = self.programs['before', 'publication_policy'].as_dict()
        after = self.programs['candidate', 'publication_policy'].as_dict()
        self.assertEqual(before['functions'][1:], after['functions'][1:])

    def test_diagnostics_match_complete_saved_and_fresh_reference(self):
        with tempfile.TemporaryDirectory(prefix='nominal-policy-reference-') as temporary:
            root = Path(temporary)
            source = root / 'valid.hepta'
            source.write_bytes((ROOT / 'reference/valid.hepta').read_bytes())
            existing = root / 'exists.hepta'
            existing.write_bytes(b'existing file must remain byte-identical')
            protected = root / 'protected'
            protected.mkdir()
            alias = root / 'alias'
            alias.symlink_to(protected, target_is_directory=True)
            for name, target, status in (('existing-file', existing, 0),
                                          ('symlink-parent', alias / 'target', -4096)):
                stdout, stderr = StringIO(), StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    rc = _reference_hia_main(['normalize', str(source), '-o', str(target)])
                expected = (ROOT / 'reference' / (name + '.expected.stdout')).read_bytes()
                self.assertEqual((rc, stdout.getvalue().encode(), stderr.getvalue()), (2, expected, ''))
                workspace = bytearray(struct.pack('<QQ', OBSERVATION, status & U64))
                output = bytearray(b'\xa5' * 4096)
                extent = call(self.programs['candidate', 'publication_program'], 'f0',
                              [bytearray(), output, workspace])
                self.assertEqual(bytes(output[:extent]), expected)
                self.assertEqual(bytes(output[extent:]), b'\xa5' * (4096 - extent))
            self.assertEqual(existing.read_bytes(), b'existing file must remain byte-identical')
            self.assertEqual(list(protected.iterdir()), [])

    def test_renderer_bounds_unknown_status_and_magic(self):
        program = self.programs['candidate', 'publication_program']
        for status, required in ((0, 188), (-4096, 198)):
            for length in (0, 1, required - 1, required, required + 1):
                workspace = bytearray(struct.pack('<QQ', OBSERVATION, status & U64))
                output = bytearray(b'\xa5' * length)
                extent = call(program, 'render_publication_observation', [output, workspace])
                self.assertEqual(extent, required if length >= required else 0)
                if not extent:
                    self.assertEqual(output, bytearray(b'\xa5' * length))
        for magic, status, extent in ((0, 0, 16), (OBSERVATION ^ 1, -4096, 16),
                                      (OBSERVATION, -2, 16), (OBSERVATION, -13, 16),
                                      (OBSERVATION, -20, 16), (OBSERVATION, 1, 16),
                                      (OBSERVATION, 0, 15), (OBSERVATION, 0, 17)):
            packet = bytearray(struct.pack('<QQ', magic, status & U64))
            packet = packet[:extent] + bytearray(max(0, extent - len(packet)))
            output = bytearray(b'\xa5' * 256)
            self.assertEqual(call(program, 'render_publication_observation', [output, packet]), 0)
            self.assertEqual(output, bytearray(b'\xa5' * 256))

    def test_legacy_parent_complete_outputs_and_state_equal(self):
        for phase in range(1, 13):
            for status in (-20, -17, -13, -4, -2, 0):
                for mode in (0, MODE ^ 1):
                    original = state(PARENT_MAGIC, phase, status, mode=mode)
                    put(original, 64, 7)
                    candidate = bytearray(original)
                    old_output, old_plan = self.parent(original, before=True)
                    new_output, new_plan = self.parent(candidate)
                    self.assertEqual((new_plan, new_output, candidate),
                                     (old_plan, old_output, original), (phase, status, mode))

    def test_legacy_publisher_complete_outputs_and_state_equal(self):
        for phase in range(1, 24):
            for status in (-20, -17, -13, -4, -2, 0):
                original = state(PUBLISH_MAGIC, phase, status, mode=0)
                for offset in (56, 64, 176):
                    put(original, offset, U64)
                candidate = bytearray(original)
                old_output, old_plan = self.publisher(original, before=True)
                new_output, new_plan = self.publisher(candidate)
                self.assertEqual((new_plan, new_output, candidate),
                                 (old_plan, old_output, original), (phase, status))

    def test_parent_symlink_requires_nofollow_then_directory_observation(self):
        workspace = state(PARENT_MAGIC, 2, -20)
        put(workspace, 64, 7)
        output, first = self.parent(workspace)
        self.assertEqual(first[2:5], (1, 262, 6))
        self.assertEqual(first[5:11], (7, (2 << 48) + 4096, (3 << 48) + 1024, 256, 0, 0))
        self.assertEqual(get(workspace, 8), 10)
        put(workspace, 24, first[1])
        put(workspace, 32, 0)
        put(workspace, 1048, 0o120777)
        output, second = self.parent(workspace, output)
        self.assertEqual(second[2:5], (1, 262, 6))
        self.assertEqual(second[5:11], (7, (2 << 48) + 4096, (3 << 48) + 1024, 0, 0, 0))
        self.assertEqual(get(workspace, 8), 11)
        put(workspace, 24, second[1])
        put(workspace, 32, 0)
        put(workspace, 1048, 0o40755)
        _, terminal = self.parent(workspace, output)
        self.assertEqual(terminal[2:4], (2, 90))
        self.assertEqual(terminal[4:], (0,) * 8)
        self.assertEqual(get(workspace, 8), 999)
        OBSERVATIONS.append({'case': 'nofollow-link-then-followed-directory',
                             'plans': [list(first), list(second), list(terminal)]})

    def test_regular_and_unavailable_parents_remain_io_failures(self):
        for phase, status, mode in ((10, 0, 0o100644), (10, 0, 0o40755),
                                    (11, 0, 0o100644), (11, 0, 0o120777),
                                    (10, -2, 0), (11, -2, 0), (10, -13, 0), (11, -13, 0),
                                    (12, 0, 0o40755), (2, -13, 0), (3, -20, 0), (1, -20, 0)):
            workspace = state(PARENT_MAGIC, phase, status)
            put(workspace, 64, 7)
            put(workspace, 1048, mode)
            _, terminal = self.parent(workspace)
            self.assertEqual(terminal[2:4], (2, 4), (phase, status, mode))

    def test_parent_stat_eintr_preserves_original_request(self):
        workspace = state(PARENT_MAGIC, 2, -20)
        put(workspace, 64, 7)
        output, first = self.parent(workspace)
        put(workspace, 24, first[1])
        put(workspace, 32, -4)
        output, repeated = self.parent(workspace, output)
        self.assertEqual(repeated[2:], first[2:])
        self.assertEqual(repeated[1], first[1] + 1)
        self.assertEqual(get(workspace, 8), 10)

    def test_parent_mismatched_acknowledgement_does_not_classify(self):
        workspace = state(PARENT_MAGIC, 10, 0)
        put(workspace, 24, 6)
        put(workspace, 1048, 0o120777)
        _, result = self.parent(workspace)
        self.assertEqual(result[2:4], (2, 4))

    def test_commit_eexist_only_sets_collision_and_runs_original_cleanup(self):
        workspace = state(PUBLISH_MAGIC, 14, -17)
        for offset, value in ((56, 11), (64, 12), (176, 13), (104, 1), (96, 1),
                              (1032, 1234), (2056, 4567), (1024, 1), (2048, 1),
                              (1048, 0o100600), (2072, 0o40700)):
            put(workspace, offset, value)
        output, current = self.publisher(workspace)
        self.assertEqual(get(workspace, 120), 91)
        self.assertEqual(current[2:5], (1, 262, 6))
        self.assertEqual(get(workspace, 8), 102)
        transcript = [list(current)]
        # Feed back matching physical identity records to the unchanged
        # cleanup program. No filesystem syscall is issued by this source test.
        for _ in range(16):
            if current[2] == 2:
                break
            phase = get(workspace, 8)
            if phase == 102:
                workspace[1456:1600] = workspace[1024:1168]
            if phase == 104:
                workspace[2200:2344] = workspace[2048:2192]
            put(workspace, 24, current[1])
            put(workspace, 32, 0)
            output, current = self.publisher(workspace, output)
            transcript.append(list(current))
        self.assertEqual(current[2:4], (2, 91), transcript)
        self.assertEqual(current[4:], (0,) * 8)
        self.assertEqual(get(workspace, 8), 999)
        self.assertEqual([get(workspace, offset) for offset in (56, 64, 176)], [U64] * 3)
        self.assertEqual([get(workspace, offset) for offset in (96, 104, 112)], [0] * 3)
        syscalls = [step[3] for step in transcript if step[2] == 1]
        self.assertEqual(syscalls, [262, 263, 262, 263, 3, 3, 3])
        OBSERVATIONS.append({'case': 'collision-original-cleanup', 'plans': transcript})

    def test_commit_collision_preserves_earlier_error(self):
        workspace = state(PUBLISH_MAGIC, 14, -17)
        put(workspace, 120, 4)
        for offset in (56, 64, 176):
            put(workspace, offset, U64)
        _, result = self.publisher(workspace)
        self.assertEqual(result[2:4], (2, 4))
        self.assertEqual(get(workspace, 120), 4)

    def test_other_errno_and_phase_do_not_become_collision(self):
        for phase, status, mode in ((14, -20, MODE), (14, -13, MODE),
                                    (15, -17, MODE), (13, -17, MODE),
                                    (14, -17, 0), (14, -17, MODE ^ 1)):
            workspace = state(PUBLISH_MAGIC, phase, status, mode=mode)
            for offset in (56, 64, 176):
                put(workspace, offset, U64)
            _, result = self.publisher(workspace)
            self.assertEqual(result[2:4], (2, 4), (phase, status, mode))

    def test_malformed_commit_acknowledgement_is_original_error(self):
        workspace = state(PUBLISH_MAGIC, 14, -17)
        put(workspace, 24, 6)
        for offset in (56, 64, 176):
            put(workspace, offset, U64)
        _, result = self.publisher(workspace)
        self.assertEqual(result[2:4], (2, 4))


if __name__ == '__main__':
    result = unittest.main(verbosity=2, exit=False).result
    report = {'schema': 'hepta.hia.nominal-publication-finite-source-controls.v1',
              'tests': result.testsRun, 'failures': len(result.failures), 'errors': len(result.errors),
              'success': result.wasSuccessful(), 'native_execution': False,
              'whole_original_gate_qualified': False, 'observations': OBSERVATIONS}
    (ROOT / 'source-controls.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
    raise SystemExit(0 if result.wasSuccessful() else 1)
