"""Version-pinned installed Slot terminal observations; no product substitution.

The original source/assertions are recovered byte for byte by the fixed
successor authority. Only reviewed complete worker sources select an exit
contract. Observations retain integer identities, never extra exceptions
or resources, and call each real product boundary exactly once.
"""
from __future__ import annotations
from hashlib import sha256
import json
from pathlib import Path

from tests.hia_slot_operations_qualification_support import (
    canonical, regular_bytes, unique_pairs)

AUTHORITY = 'tests/fixtures/slot_worker_terminal_v2.json'
AUTHORITY_SHA256 = '1808488c0fe6c66bf9424eb64f9fe7bef4a2ce6028b1ab41b7d3cefc7b5df580'

# Fixed complete current-source relations; comparison bytes never replace physical input.
CURRENT_RELATIONS_JSON = (
    b'{\n'
    b'  "basis_commit": "11e847f5c7038b6c62ba50dba5f6ad87d6fd09c9",\n'
    b'  "files": {\n'
    b'    "tests/test_hia_slot_operations_native.py": {\n'
    b'      "current": {\n'
    b'        "bytes": 27540,\n'
    b'        "sha256": "a9041092c5862d8697c2d45dd29ea6f1052d486fd4011056c29719634e5264ab"\n'
    b'      },\n'
    b'      "original": {\n'
    b'        "bytes": 25198,\n'
    b'        "sha256": "ee119140d957fa9b2f1736265680e35c143e089cce49e7c657c70a6d77b23da2"\n'
    b'      },\n'
    b'      "splices": [\n'
    b'        {\n'
    b'          "after": "    from tools.qualify_hia_slot_public_observations_v4 import main\\n",\n'
    b'          "before": "    from tools.qualify_hia_slot_operations_observations import main\\n",\n'
    b'          "offset": 2271\n'
    b'        },\n'
    b'        {\n'
    b'          "after": "        from tests.hia_distribution_fixture import installed_wheel_path, ordinary_wheel\\n",\n'
    b'          "before": "",\n'
    b'          "offset": 15754\n'
    b'        },\n'
    b'        {\n'
    b'          "after": "            \'--wheel-dir\', self.case / \'wheels\', ordinary_wheel(staging)])\\n",\n'
    b'          "before": "            \'--wheel-dir\', self.case / \'wheels\', staging])\\n",\n'
    b'          "offset": 15849\n'
    b'        },\n'
    b'        {\n'
    b'          "after": "                    self.assertEqual(installed_wheel_path(installed, name).read_bytes(), raw, name)\\n",\n'
    b'          "before": "                    self.assertEqual((installed / name).read_bytes(), raw, name)\\n",\n'
    b'          "offset": 16846\n'
    b'        },\n'
    b'        {\n'
    b'          "after": "            raw = installed_wheel_path(installed, name).read_bytes()\\n",\n'
    b'          "before": "            raw = (installed / name).read_bytes()\\n",\n'
    b'          "offset": 17567\n'
    b'        },\n'
    b'        {\n'
    b'          "after": "class SlotOperationsCompletedActivationTests(ComponentFixture, unittest.TestCase):\\n    \\"\\"\\"Additional native regression; the original Native6 scope stays complete.\\"\\"\\"\\n    def setUp(self):\\n        self.check_sources()\\n        self.case = self.folder / self._testMethodName\\n        self.case.mkdir(mode=0o700, exist_ok=False)\\n\\n    def tearDown(self):\\n        self.check_sources()\\n\\n    def test_failed_execute_releases_completed_activation_and_sql_attempt(self):\\n        from hepta.hia_native_delivery import ForeignCall\\n        from hepta.hia_slot_ledger_native import NativeSlotLedgerStore\\n        from hepta.hia_slot_operations_native import SlotOperationsFrame\\n        from hepta.hia_slot_operations_selection import slot_operations_owner\\n\\n        class DB:\\n            @property\\n            def execute(self):\\n                raise AttributeError(\'failed execute lookup\')\\n\\n        class Store:\\n            db = DB()\\n\\n        with slot_operations_owner(self.controller):\\n            store = Store()\\n            subject = NativeSlotLedgerStore(store, None)\\n            try:\\n                subject._execute(store.db, \'SELECT 1\')\\n            except AttributeError as error:\\n                self.assertEqual(str(error), \'failed execute lookup\')\\n                trace = error.__traceback__\\n                effects = []\\n                ports = []\\n                while trace is not None:\\n                    frame = trace.tb_frame\\n                    if frame.f_code is SlotOperationsFrame._effect_once.__code__:\\n                        effects.append(frame)\\n                    if frame.f_code is SlotOperationsFrame._port_execute_call.__code__:\\n                        ports.append(frame.f_locals[\'self\'])\\n                    trace = trace.tb_next\\n                self.assertEqual(len(effects), 1)\\n                self.assertEqual(len(ports), 1)\\n                self.assertIsNone(ports[0]._pending_foreign)\\n                self.assertIsNone(ports[0]._sql_attempt)\\n                self.assertFalse(any(isinstance(value, ForeignCall)\\n                                     for value in effects[0].f_locals.values()))\\n            else:\\n                self.fail(\'the original execute lookup did not raise\')\\n\\n\\n",\n'
    b'          "before": "",\n'
    b'          "offset": 25140\n'
    b'        }\n'
    b'      ]\n'
    b'    },\n'
    b'    "tools/build_hia_slot_operations.py": {\n'
    b'      "current": {\n'
    b'        "bytes": 12212,\n'
    b'        "sha256": "30aee808d6a1ab1f09ca86fae3cbf95ddf90dfd4c133af0e662f00c7086108b0"\n'
    b'      },\n'
    b'      "original": {\n'
    b'        "bytes": 11510,\n'
    b'        "sha256": "d2b2860fbc8553fc441a6659e73efdaddb28f41d9f165de8567f3433517bf4bd"\n'
    b'      },\n'
    b'      "splices": [\n'
    b'        {\n'
    b'          "after": "from tools.hia_component_input_custody import capture_component_custody, verify_component_custody\\n",\n'
    b'          "before": "",\n'
    b'          "offset": 385\n'
    b'        },\n'
    b'        {\n'
    b'          "after": "INPUTS = (\'tools/hia_component_input_custody.py\',\\n",\n'
    b'          "before": "INPUTS = (\\n",\n'
    b'          "offset": 560\n'
    b'        },\n'
    b'        {\n'
    b'          "after": "    \'hepta/hia_native_host_support.py\',\\n",\n'
    b'          "before": "",\n'
    b'          "offset": 1048\n'
    b'        },\n'
    b'        {\n'
    b'          "after": "    \'tests/hia_independent_vm.py\',\\n    \'hepta/hia_program_runtime_dispatch.py\',\\n    \'tests/test_hia_slot_vm_oracle_independence.py\',\\n",\n'
    b'          "before": "",\n'
    b'          "offset": 1893\n'
    b'        },\n'
    b'        {\n'
    b'          "after": "    \'tests/hia_slot_observer_capture.py\',\\n",\n'
    b'          "before": "",\n'
    b'          "offset": 1938\n'
    b'        },\n'
    b'        {\n'
    b'          "after": "    \'tests/hia_slot_public_observer_v4.py\',\\n    \'tools/read_hia_slot_public_observations_v4.py\',\\n    \'tools/qualify_hia_slot_public_observations_v4.py\',\\n    \'tests/test_hia_slot_public_observations_v4.py\',\\n    \'docs/HIA_SLOT_PUBLIC_OBSERVATIONS_V4.md\',\\n",\n'
    b'          "before": "",\n'
    b'          "offset": 2262\n'
    b'        },\n'
    b'        {\n'
    b'          "after": "    custody = None if development else capture_component_custody(\\n        compiler_bytes, cold_bytes, sources, captured, root=ROOT)\\n",\n'
    b'          "before": "    if sources is not None and any(sources.get(name) != sha256(raw).hexdigest()\\n                                   for name, raw in captured.items()):\\n        raise ValueError(\'Slot operations inputs are not bound by current cold source\')\\n",\n'
    b'          "offset": 8072\n'
    b'        },\n'
    b'        {\n'
    b'          "after": "    if not development:\\n        verify_component_custody(custody, compiler_bytes, cold_bytes, sources, captured, root=ROOT)\\n",\n'
    b'          "before": "",\n'
    b'          "offset": 9062\n'
    b'        },\n'
    b'        {\n'
    b'          "after": "    if custody is not None:\\n        report[\'component_input_custody\'] = custody\\n",\n'
    b'          "before": "",\n'
    b'          "offset": 10842\n'
    b'        }\n'
    b'      ]\n'
    b'    }\n'
    b'  },\n'
    b'  "native_qualification_transferred": false,\n'
    b'  "original_source_methods_modified": false,\n'
    b'  "original_terminal_authority": {\n'
    b'    "bytes": 21548,\n'
    b'    "sha256": "1808488c0fe6c66bf9424eb64f9fe7bef4a2ce6028b1ab41b7d3cefc7b5df580"\n'
    b'  },\n'
    b'  "physical_sources_rewritten": false,\n'
    b'  "schema": "hepta.slot.worker-terminal-current-source-relations.v1"\n'
    b'}\n'
)
CURRENT_RELATIONS_SHA256 = '903fa26083c34c7c07286eebd786c409f6e16179336b43c0783b4405c7e73d16'
WORKERS = {
    1: {'bytes': 8496, 'sha256': '4e6a64b551e34805106fa1d4b888a48f9a2a138d2f82d4091b4412bf65862066'},
    2: {'bytes': 11444, 'sha256': '6352879dc0e58515a6af9b2a586a5efa27f4018fb19d49a379ab72425eebf45a'},
    3: {'bytes': 16086, 'sha256': 'd5f9f7ab7057e19c38aa263ae2acfa3494fec950f6f85299110f7522224dd172'},
}
DELIVERY_V3 = {'bytes': 50071, 'sha256': '08687e1997e8d4c7cc5f9807398f6fd765767af3b49d3b3b4b449383ce0167aa'}
DELIVERY_PATH = 'hepta/hia_native_delivery.py'
ORIGINAL_WORKER = 'tests/fixtures/worker_unknown_original_r17b/hia_agent_worker.py.txt'


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def worker_profile(raw):
    if type(raw) is not bytes:
        raise ValueError('worker source must be exact bytes')
    for version, expected in WORKERS.items():
        if pin(raw) == expected:
            return {'version': version, 'lost_ack_exit': 1 if version == 1 else 2,
                    'worker': dict(expected)}
    raise ValueError('undeclared complete Slot worker terminal source')


def inverse(raw, specification):
    if pin(raw) != specification['current']:
        raise ValueError('current Slot terminal caller differs')
    previous = -1
    delta = 0
    edits = []
    for row in specification['splices']:
        if (set(row) != {'offset', 'before', 'after'} or type(row['offset']) is not int
                or row['offset'] < 0 or type(row['before']) is not str
                or type(row['after']) is not str):
            raise ValueError('invalid typed terminal source splice')
        before, after = row['before'].encode(), row['after'].encode()
        offset = row['offset']
        if offset < previous or before == after:
            raise ValueError('overlapping/empty terminal source splice')
        at = offset + delta
        if raw[at:at + len(after)] != after:
            raise ValueError('current terminal source splice differs')
        edits.append((offset, at, before, after))
        previous = offset + len(before)
        delta += len(after) - len(before)
    old = raw
    for offset, at, before, after in reversed(edits):
        old = old[:at] + before + old[at + len(after):]
    if pin(old) != specification['original']:
        raise ValueError('complete original terminal source was not recovered')
    replay = old
    for offset, at, before, after in reversed(edits):
        if replay[offset:offset + len(before)] != before:
            raise ValueError('original terminal source splice differs')
        replay = replay[:offset] + after + replay[offset + len(before):]
    if replay != raw:
        raise ValueError('terminal successor source did not replay exactly')
    return old


class SourceAuthority:
    def __init__(self, root):
        self.root = Path(root)
        self.captured = {}
        authority_raw = self.read(AUTHORITY)
        if sha256(authority_raw).hexdigest() != AUTHORITY_SHA256:
            raise ValueError('fixed Slot terminal version authority changed')
        self.value = json.loads(authority_raw, object_pairs_hook=unique_pairs)
        if (self.value['schema'] != 'hepta.slot.worker-terminal-successor.v2'
                or self.value['legacy_lost_ack_exit'] != 1
                or self.value['current_lost_ack_exit'] != 2):
            raise ValueError('Slot terminal version contract differs')
        from tests.hia_installed_distribution_history import predecessor
        from tests.hia_branch_integration_history import predecessor as integration_predecessor

        if (type(CURRENT_RELATIONS_JSON) is not bytes
                or sha256(CURRENT_RELATIONS_JSON).hexdigest() != CURRENT_RELATIONS_SHA256):
            raise ValueError('fixed current Slot source relation changed')
        relations = json.loads(CURRENT_RELATIONS_JSON, object_pairs_hook=unique_pairs)
        if (set(relations) != {'schema', 'basis_commit', 'original_terminal_authority', 'original_source_methods_modified', 'physical_sources_rewritten', 'native_qualification_transferred', 'files'}
                or relations['schema'] != 'hepta.slot.worker-terminal-current-source-relations.v1'
                or relations['basis_commit'] != '11e847f5c7038b6c62ba50dba5f6ad87d6fd09c9'
                or relations['original_terminal_authority'] != pin(authority_raw)
                or relations['original_source_methods_modified'] is not False
                or relations['physical_sources_rewritten'] is not False
                or relations['native_qualification_transferred'] is not False
                or set(relations['files']) != {'tests/test_hia_slot_operations_native.py', 'tools/build_hia_slot_operations.py'}):
            raise ValueError('current Slot source relation scope changed')

        def captured_take(path):
            return self.read(Path(path).relative_to(self.root).as_posix())

        self.originals = {}
        for name, spec in self.value['source_successors'].items():
            if Path(name).is_absolute() or '..' in Path(name).parts:
                raise ValueError('unsafe terminal source path')
            data = self.read(name)
            data = integration_predecessor(name, data, root=self.root, take=captured_take)
            relation = relations['files'].get(name)
            if relation is not None:
                if relation['original'] != spec['current']:
                    raise ValueError('current Slot source relation has another terminal endpoint')
                if pin(data) == relation['current']:
                    data = inverse(data, relation)
            self.originals[name] = inverse(predecessor(
                name, data, inverse, root=self.root, take=captured_take), spec)
        if pin(self.read(ORIGINAL_WORKER)) != WORKERS[1]:
            raise ValueError('complete original worker authority changed')
        self.profile = worker_profile(self.read('hepta/hia_agent_worker.py'))
        for name, expected in self.value['current_dependencies'].items():
            if name == DELIVERY_PATH and self.profile['version'] == 3:
                expected = DELIVERY_V3
            if pin(self.read(name)) != expected:
                raise ValueError('terminal observation dependency changed: ' + name)

    def read(self, name):
        raw = regular_bytes(self.root / name)
        if name in self.captured and self.captured[name] != raw:
            raise ValueError('already captured terminal source changed')
        self.captured[name] = raw
        return raw

    def finish(self):
        for name, raw in self.captured.items():
            if regular_bytes(self.root / name) != raw:
                raise ValueError('terminal source changed during observations: ' + name)

    def summary(self):
        return {'schema': self.value['schema'], 'authority': pin(self.captured[AUTHORITY]),
                'worker_profile': self.profile,
                'original_sources': {name: pin(raw) for name, raw in self.originals.items()},
                'current_sources': {name: pin(self.captured[name]) for name in self.originals},
                'legacy_pass_transferred': False, 'original_Native6_replaced': False}


class TerminalObservation:
    def __init__(self, worker, service, delivery, controller):
        self.profile = worker_profile(regular_bytes(worker.__file__))
        self.injected_id = self.primary_id = self.cleanup_id = self.close_error_id = None
        self.close_attempts = self.close_returns = self.primary_notes = self.cleanup_notes = 0
        self.terminal_calls = 0
        self.facts = None
        self.originals = (worker.note_request_failure, worker._unknown_request_exit,
                          service.HIAAgentService.close) if self.profile['lost_ack_exit'] == 2 else None
        if self.originals is None:
            return
        original_note, original_terminal, original_close = self.originals

        def note(error, *, cleanup=False):
            try:
                result = original_note(error, cleanup=cleanup)
                if cleanup:
                    self.cleanup_notes += 1
                    self.cleanup_id = id(error)
                else:
                    self.primary_notes += 1
                    self.primary_id = id(error)
                return result
            finally:
                del error

        def close(instance, *arguments, **keywords):
            self.close_attempts += 1
            try:
                result = original_close(instance, *arguments, **keywords)
            except BaseException as error:
                self.close_error_id = id(error)
                raise
            finally:
                del instance, arguments, keywords
            self.close_returns += 1
            return result

        def terminal(observation, terminal_error):
            self.terminal_calls += 1
            origin = observation.origin
            primary, cleanup = observation.primary_error, observation.cleanup_error
            owner = None if origin is None else origin.owner
            def identities():
                return (id(origin), id(observation.primary_error), id(observation.cleanup_error),
                    id(primary.__cause__), id(primary.__context__), id(primary.__traceback__),
                    id(cleanup.__cause__), id(cleanup.__context__), id(cleanup.__traceback__),
                    tuple(sorted(delivery._CUSTODY)), tuple(sorted(delivery._RESOURCE_OBSERVATIONS)))
            try:
                before = identities()
                facts = {
                    'request_observer_inactive': not observation.active,
                    'origin_present': origin is not None,
                    'origin_custodied': origin is not None and delivery._CUSTODY.get(id(origin)) is origin,
                    'origin_loss_is_self': origin is not None and origin.loss is origin,
                    'origin_error_is_actual_injected': origin is not None and id(origin.error) == self.injected_id,
                    'origin_native_pending': None if origin is None else origin.native_pending,
                    'origin_retired': None if origin is None else origin.retired,
                    'slot_frame_retained': (type(owner) is controller.SlotOperationsFrame
                        and owner._delivery is origin and owner.fenced and owner.native_failed),
                    'primary_is_actual_worker_call_failure': primary is not None and id(primary) == self.primary_id,
                    'primary_is_slot_unknown': type(primary) is controller.SlotOperationsUnknown,
                    'primary_cause_is_actual_origin_error': origin is not None and primary is not None
                        and primary.__cause__ is origin.error,
                    'cleanup_is_actual_close_failure': cleanup is not None
                        and id(cleanup) == self.close_error_id == self.cleanup_id,
                    'cleanup_is_delivery_unknown': type(cleanup) is delivery.NativeDeliveryUnknown,
                    'cleanup_context_is_primary': cleanup is not None and cleanup.__context__ is primary,
                    'terminal_is_cleanup': terminal_error is cleanup,
                }
                self.facts = facts
                result = original_terminal(observation, terminal_error)
                facts['diagnostics_preserved_error_and_custody_identities'] = identities() == before
                facts['returned_status'] = result
                return result
            finally:
                del observation, terminal_error, origin, primary, cleanup, owner

        worker.note_request_failure = note
        worker._unknown_request_exit = terminal
        service.HIAAgentService.close = close

    def injected(self, error):
        self.injected_id = id(error)

    def report(self):
        return {'schema': 'hepta.slot.installed-worker-terminal.v2', 'profile': self.profile,
                'injection_observed': self.injected_id is not None,
                'close_attempts': self.close_attempts, 'close_returns': self.close_returns,
                'primary_notes': self.primary_notes, 'cleanup_notes': self.cleanup_notes,
                'terminal_calls': self.terminal_calls, 'facts': self.facts}


def assert_terminal(test, value, stderr, label, profile):
    test.assertEqual(canonical(value['profile']), canonical(profile))
    test.assertEqual(value['schema'], 'hepta.slot.installed-worker-terminal.v2')
    lost = label == 'lost-SQL-ACK'
    test.assertIs(value['injection_observed'], lost)
    if profile['version'] == 1:
        test.assertEqual(value['terminal_calls'], 0)
        test.assertIsNone(value['facts'])
        test.assertNotIn(b'HIA_WORKER_DELIVERY_UNKNOWN', stderr)
        return
    test.assertEqual(set(value), {'schema', 'profile', 'injection_observed', 'close_attempts',
        'close_returns', 'primary_notes', 'cleanup_notes', 'terminal_calls', 'facts'})
    request = label in ('normal', 'replay', 'lost-SQL-ACK', 'unknown-replay')
    expected = {'close_attempts': int(request), 'close_returns': int(request and not lost),
                'primary_notes': int(lost), 'cleanup_notes': int(lost), 'terminal_calls': int(lost)}
    for name, number in expected.items():
        test.assertIs(type(value[name]), int)
        test.assertEqual(value[name], number)
    if not lost:
        test.assertIsNone(value['facts'])
        test.assertNotIn(b'HIA_WORKER_DELIVERY_UNKNOWN', stderr)
        return
    facts = value['facts']
    true_fields = (
        'request_observer_inactive', 'origin_present', 'origin_custodied', 'origin_loss_is_self',
        'origin_error_is_actual_injected', 'origin_native_pending', 'slot_frame_retained',
        'primary_is_actual_worker_call_failure', 'primary_is_slot_unknown',
        'primary_cause_is_actual_origin_error', 'cleanup_is_actual_close_failure',
        'cleanup_is_delivery_unknown', 'cleanup_context_is_primary', 'terminal_is_cleanup',
        'diagnostics_preserved_error_and_custody_identities')
    test.assertEqual(set(facts), {*true_fields, 'origin_retired', 'returned_status'})
    for name in true_fields:
        test.assertIs(facts[name], True, name)
    test.assertIs(facts['origin_retired'], False)
    test.assertIs(type(facts['returned_status']), int)
    test.assertEqual(facts['returned_status'], 2)
    lines = stderr.splitlines()
    for marker in (b'HIA_WORKER_DELIVERY_UNKNOWN', b'REQUEST_PRIMARY_EXCEPTION', b'REQUEST_CLEANUP_EXCEPTION'):
        test.assertEqual(lines.count(marker), 1)
    test.assertNotIn(b'REQUEST_TERMINAL_EXCEPTION', lines)
    test.assertNotIn(b'diagnostic unavailable', stderr)
    test.assertIn(b'ValueError: actual SQL execute returned; controller acknowledgement withheld', stderr)
    test.assertIn(b'SlotOperationsUnknown: Slot controller delivery failed', stderr)
    test.assertIn(b'NativeDeliveryUnknown: resource has unconfirmed native delivery; it cannot be retired', stderr)
