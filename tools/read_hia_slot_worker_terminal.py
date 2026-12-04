"""Independent data-only readback for the exact Slot worker terminal successor.

No producer admission or product module is imported. Raw source and terminal
tags are checked again, including reverse/forward source custody, typed fields,
diagnostic markers, process-specific actual object observations, and old scope.
"""
from __future__ import annotations
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath

from tests.hia_slot_operations_qualification_support import canonical, unique_pairs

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


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def equal(left, right):
    require(canonical(left) == canonical(right), 'terminal typed value differs')


def original_source(current, specification):
    equal(digest(current), specification['current'])
    parts = []
    cursor = 0
    previous_original = 0
    movement = 0
    for row in specification['splices']:
        require(set(row) == {'offset', 'before', 'after'}
                and type(row['offset']) is int and row['offset'] >= previous_original
                and type(row['before']) is str and type(row['after']) is str,
                'terminal source splice shape/order differs')
        before, after = row['before'].encode(), row['after'].encode()
        require(before != after, 'terminal source splice is not a change')
        at = row['offset'] + movement
        require(at >= cursor and current[at:at + len(after)] == after,
                'terminal source splice does not match current bytes')
        parts.extend((current[cursor:at], before))
        cursor = at + len(after)
        previous_original = row['offset'] + len(before)
        movement += len(after) - len(before)
    parts.append(current[cursor:])
    original = b''.join(parts)
    equal(digest(original), specification['original'])
    parts, cursor = [], 0
    for row in specification['splices']:
        offset, before, after = row['offset'], row['before'].encode(), row['after'].encode()
        require(original[offset:offset + len(before)] == before,
                'terminal source forward splice does not match original')
        parts.extend((original[cursor:offset], after))
        cursor = offset + len(before)
    require(b''.join((*parts, original[cursor:])) == current,
            'complete terminal successor source did not replay')
    return original


def admit_source_authority(captured, root):
    root = Path(root)
    raw = captured.raw(root / AUTHORITY)
    require(sha256(raw).hexdigest() == AUTHORITY_SHA256, 'fixed terminal authority digest differs')
    value = json.loads(raw, object_pairs_hook=unique_pairs)
    require(value['schema'] == 'hepta.slot.worker-terminal-successor.v2'
            and type(value['legacy_lost_ack_exit']) is int and value['legacy_lost_ack_exit'] == 1
            and type(value['current_lost_ack_exit']) is int and value['current_lost_ack_exit'] == 2,
            'explicit terminal version contract differs')
    from tests.hia_installed_distribution_history import predecessor
    from tests.hia_branch_integration_history import predecessor as integration_predecessor

    require(type(CURRENT_RELATIONS_JSON) is bytes
            and sha256(CURRENT_RELATIONS_JSON).hexdigest() == CURRENT_RELATIONS_SHA256,
            'fixed current terminal source relation differs')
    relations = json.loads(CURRENT_RELATIONS_JSON, object_pairs_hook=unique_pairs)
    require(set(relations) == {'schema', 'basis_commit', 'original_terminal_authority', 'original_source_methods_modified', 'physical_sources_rewritten', 'native_qualification_transferred', 'files'}
            and relations['schema'] == 'hepta.slot.worker-terminal-current-source-relations.v1'
            and relations['basis_commit'] == '11e847f5c7038b6c62ba50dba5f6ad87d6fd09c9'
            and relations['original_source_methods_modified'] is False
            and relations['physical_sources_rewritten'] is False
            and relations['native_qualification_transferred'] is False
            and set(relations['files']) == {'tests/test_hia_slot_operations_native.py', 'tools/build_hia_slot_operations.py'},
            'current terminal source relation scope differs')
    equal(relations['original_terminal_authority'], digest(raw))

    originals, current = {}, {}
    for name, specification in value['source_successors'].items():
        path = PurePosixPath(name)
        require(not path.is_absolute() and '..' not in path.parts, 'unsafe terminal source path')
        data = captured.raw(root / name)
        prior = integration_predecessor(name, data, root=root, take=captured.raw)
        relation = relations['files'].get(name)
        if relation is not None:
            equal(relation['original'], specification['current'])
            if digest(prior) == relation['current']:
                prior = original_source(prior, relation)
        originals[name] = digest(original_source(predecessor(
            name, prior, original_source, root=root, take=captured.raw), specification))
        current[name] = digest(data)
    equal(digest(captured.raw(root / 'tests/fixtures/worker_unknown_original_r17b/hia_agent_worker.py.txt')),
          WORKERS[1])
    worker = digest(captured.raw(root / 'hepta/hia_agent_worker.py'))
    versions = [version for version, fixed in WORKERS.items() if worker == fixed]
    require(len(versions) == 1, 'undeclared complete worker terminal source')
    version, = versions
    profile = {'version': version, 'lost_ack_exit': 1 if version == 1 else 2, 'worker': worker}
    for name, expected in value['current_dependencies'].items():
        path = PurePosixPath(name)
        require(not path.is_absolute() and '..' not in path.parts, 'unsafe terminal dependency path')
        if name == DELIVERY_PATH and version == 3:
            expected = DELIVERY_V3
        equal(digest(captured.raw(root / name)), expected)
    return {'schema': value['schema'], 'authority': digest(raw), 'worker_profile': profile,
            'original_sources': originals, 'current_sources': current,
            'legacy_pass_transferred': False, 'original_Native6_replaced': False}


def verify_terminal(value, stderr, label, profile):
    equal(value['profile'], profile)
    require(value['schema'] == 'hepta.slot.installed-worker-terminal.v2',
            'explicit terminal observation schema differs')
    lost = label == 'lost-SQL-ACK'
    require(value['injection_observed'] is lost, 'actual injection presence differs')
    if profile['version'] == 1:
        require(type(value['terminal_calls']) is int and value['terminal_calls'] == 0
                and value['facts'] is None and b'HIA_WORKER_DELIVERY_UNKNOWN' not in stderr,
                'old uncaught worker contract was relabeled as terminal v2')
        return
    require(set(value) == {'schema', 'profile', 'injection_observed', 'close_attempts',
            'close_returns', 'primary_notes', 'cleanup_notes', 'terminal_calls', 'facts'},
            'terminal observation has an undeclared/missing field')
    request = label in ('normal', 'replay', 'lost-SQL-ACK', 'unknown-replay')
    for name, expected in (
            ('close_attempts', int(request)), ('close_returns', int(request and not lost)),
            ('primary_notes', int(lost)), ('cleanup_notes', int(lost)),
            ('terminal_calls', int(lost))):
        require(type(value[name]) is int and value[name] == expected,
                'terminal close/note/exit boundary count differs: ' + name)
    if not lost:
        require(value['facts'] is None and b'HIA_WORKER_DELIVERY_UNKNOWN' not in stderr,
                'healthy/refused request invented native delivery loss')
        return
    facts = value['facts']
    expected_true = {
        'request_observer_inactive', 'origin_present', 'origin_custodied', 'origin_loss_is_self',
        'origin_error_is_actual_injected', 'origin_native_pending', 'slot_frame_retained',
        'primary_is_actual_worker_call_failure', 'primary_is_slot_unknown',
        'primary_cause_is_actual_origin_error', 'cleanup_is_actual_close_failure',
        'cleanup_is_delivery_unknown', 'cleanup_context_is_primary', 'terminal_is_cleanup',
        'diagnostics_preserved_error_and_custody_identities'}
    require(set(facts) == expected_true | {'origin_retired', 'returned_status'},
            'terminal actual-identity observation fields differ')
    require(all(facts[name] is True for name in expected_true)
            and facts['origin_retired'] is False
            and type(facts['returned_status']) is int and facts['returned_status'] == 2,
            'actual primary/cleanup/origin/diagnostic identity differs')
    lines = stderr.splitlines()
    require(all(lines.count(marker) == 1 for marker in (
            b'HIA_WORKER_DELIVERY_UNKNOWN', b'REQUEST_PRIMARY_EXCEPTION', b'REQUEST_CLEANUP_EXCEPTION')),
            'complete real primary and cleanup diagnostics absent/repeated')
    require(b'REQUEST_TERMINAL_EXCEPTION' not in lines and b'diagnostic unavailable' not in stderr,
            'unexpected terminal error or unavailable diagnostic')
    for message in (
            b'ValueError: actual SQL execute returned; controller acknowledgement withheld',
            b'SlotOperationsUnknown: Slot controller delivery failed',
            b'NativeDeliveryUnknown: resource has unconfirmed native delivery; it cannot be retired'):
        require(message in stderr, 'actual causal failure diagnostic absent')
