"""Bind the extended component reader to its complete retained source relation.

The current reader remains the executed implementation. Recovered older bytes
are comparison data only; this receipt grants no caller or native qualification.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

SOURCE = 'tools/hia_component_reader_source.py'
COMPONENT = 'tests/hia_component_authoring_history.py'
HISTORY = 'tests/hia_installed_resource_history.py'
FIXTURE = 'tests/fixtures/hia_installed_resource_component_history_v1.json'
ORIGINAL = {'bytes': 8216, 'sha256': '123e60ae86247238f758979f0022aefbbe584835afad19a43e9410f9c7b371f3'}
CURRENT = {'bytes': 10831, 'sha256': 'e4703b2a97603421dfbd1f4e4a7c95f92e1b60d3b4665dfcae78edddb06b460b'}
HISTORY_PIN = {'bytes': 20746, 'sha256': '3b2b829b58f206a74ba1aa010c5349c3d7610a3d63a8b8473a277a91a652be3e'}
FIXTURE_PIN = {'bytes': 3454, 'sha256': 'f52cf21fb923e7f19ba71fa4a0f41a0783e3d69c18eb2cbc438081872bd65c83'}


# The original source relations below keep their fixed endpoints.
CLOSURE_SOURCE_SUCCESSORS = {'tests/hia_component_authoring_history.py': {'current': {'bytes': 12682,
                                                          'sha256': 'e0651abfe42ecb7ace1279e05fe9e02462dc0a6ae38c792bfd7d5028da13ff73'},
                                              'original': {'bytes': 10831,
                                                           'sha256': 'e4703b2a97603421dfbd1f4e4a7c95f92e1b60d3b4665dfcae78edddb06b460b'},
                                              'splices': [{'after': 'PROOF_SOURCE_READER_PIN = '
                                                                    "{'bytes': 4000, 'sha256': "
                                                                    "'96cbd4f82fd93212e7dd726aaecb575c0390b4223b2a86e8cefc9b6ede5f92b7'}\n"
                                                                    'SUPPORT_SOURCE_READER_PIN = '
                                                                    "{'bytes': 4598, 'sha256': "
                                                                    "'6a7d5dab2faeba880fc4be117f16526007c36f44cbb832ac8c430eebfadd803f'}\n"
                                                                    '\n'
                                                                    '\n',
                                                           'before': '',
                                                           'offset': 4914},
                                                          {'after': '    # These additive current '
                                                                    'layers retain the complete '
                                                                    'older authorities.\n'
                                                                    '    # The outer capture still '
                                                                    'holds physical bytes; only '
                                                                    'this named view is old.\n'
                                                                    '    if name == '
                                                                    "'tests/test_hia_agent_native_proof_contract.py':\n"
                                                                    '        from tools import '
                                                                    'hia_agent_proof_source_history '
                                                                    'as proof\n'
                                                                    '        if _pin(raw) == '
                                                                    'proof.CURRENT:\n'
                                                                    '            helper = '
                                                                    'take(root / proof.SELF)\n'
                                                                    '            if _pin(helper) '
                                                                    '!= PROOF_SOURCE_READER_PIN:\n'
                                                                    '                raise '
                                                                    "ValueError('proof caller "
                                                                    'source-history reader '
                                                                    "differs')\n"
                                                                    '            '
                                                                    'proof.verify_executed_source(helper)\n'
                                                                    '            if take(root / '
                                                                    'name) != raw:\n'
                                                                    '                raise '
                                                                    "ValueError('proof caller "
                                                                    'argument differs from its '
                                                                    "captured source')\n"
                                                                    '            raw, _ = '
                                                                    'proof.predecessor(raw)\n'
                                                                    '    if name == '
                                                                    "'tests/test_hia_agent_installed_resources.py':\n"
                                                                    '        from tools import '
                                                                    'hia_source_support_history as '
                                                                    'support\n'
                                                                    '        if _pin(raw) == '
                                                                    "support.RELATION['current']:\n"
                                                                    '            helper = '
                                                                    'take(root / support.SELF)\n'
                                                                    '            if _pin(helper) '
                                                                    '!= '
                                                                    'SUPPORT_SOURCE_READER_PIN:\n'
                                                                    '                raise '
                                                                    "ValueError('support "
                                                                    'registration source-history '
                                                                    "reader differs')\n"
                                                                    '            '
                                                                    'support.verify_executed_source(helper)\n'
                                                                    '            physical, prior = '
                                                                    'raw, '
                                                                    'support.predecessor(raw)\n'
                                                                    '            outer_take = '
                                                                    'take\n'
                                                                    '            def '
                                                                    'prior_take(path):\n'
                                                                    '                observed = '
                                                                    'outer_take(path)\n'
                                                                    '                if Path(path) '
                                                                    '== root / name:\n'
                                                                    '                    if '
                                                                    'observed != physical:\n'
                                                                    '                        raise '
                                                                    "ValueError('support "
                                                                    'registration physical source '
                                                                    "changed')\n"
                                                                    '                    return '
                                                                    'prior\n'
                                                                    '                return '
                                                                    'observed\n'
                                                                    '            raw, take = '
                                                                    'prior, prior_take\n',
                                                           'before': '',
                                                           'offset': 5049}]},
 'tests/hia_installed_resource_history.py': {'current': {'bytes': 26140,
                                                         'sha256': 'd0f7c891c9b813a1cb741e3c0b826943ab1cd2d16ad2e129f2ecbb7b34a90686'},
                                             'original': {'bytes': 20746,
                                                          'sha256': '3b2b829b58f206a74ba1aa010c5349c3d7610a3d63a8b8473a277a91a652be3e'},
                                             'splices': [{'after': '\n'
                                                                   '# A separate current source '
                                                                   'layer; the v1/v2 fixtures '
                                                                   'above stay immutable.\n'
                                                                   'SUPPORT_SOURCE_READER = '
                                                                   "'tools/hia_source_support_history.py'\n"
                                                                   'SUPPORT_SOURCE_READER_PIN = '
                                                                   "{'bytes': 4598, 'sha256': "
                                                                   "'6a7d5dab2faeba880fc4be117f16526007c36f44cbb832ac8c430eebfadd803f'}\n"
                                                                   'COMPONENT_SOURCE_SUCCESSOR = '
                                                                   "{'current': {'bytes': 12682,\n"
                                                                   "             'sha256': "
                                                                   "'e0651abfe42ecb7ace1279e05fe9e02462dc0a6ae38c792bfd7d5028da13ff73'},\n"
                                                                   " 'original': {'bytes': 10831,\n"
                                                                   "              'sha256': "
                                                                   "'e4703b2a97603421dfbd1f4e4a7c95f92e1b60d3b4665dfcae78edddb06b460b'},\n"
                                                                   " 'splices': [{'after': "
                                                                   '"PROOF_SOURCE_READER_PIN = '
                                                                   "{'bytes': 4000, 'sha256': "
                                                                   '"\n'
                                                                   '                       '
                                                                   '"\'96cbd4f82fd93212e7dd726aaecb575c0390b4223b2a86e8cefc9b6ede5f92b7\'}\\n"\n'
                                                                   '                       '
                                                                   '"SUPPORT_SOURCE_READER_PIN = '
                                                                   "{'bytes': 4598, 'sha256': "
                                                                   '"\n'
                                                                   '                       '
                                                                   '"\'6a7d5dab2faeba880fc4be117f16526007c36f44cbb832ac8c430eebfadd803f\'}\\n"\n'
                                                                   "                       '\\n'\n"
                                                                   "                       '\\n',\n"
                                                                   "              'before': '',\n"
                                                                   "              'offset': "
                                                                   '4914},\n'
                                                                   "             {'after': '    # "
                                                                   'These additive current layers '
                                                                   "retain the complete older '\n"
                                                                   '                       '
                                                                   "'authorities.\\n'\n"
                                                                   "                       '    # "
                                                                   'The outer capture still holds '
                                                                   'physical bytes; only this '
                                                                   "named view '\n"
                                                                   "                       'is "
                                                                   "old.\\n'\n"
                                                                   '                       "    if '
                                                                   'name == '
                                                                   '\'tests/test_hia_agent_native_proof_contract.py\':\\n"\n'
                                                                   '                       '
                                                                   "'        from tools import "
                                                                   'hia_agent_proof_source_history '
                                                                   "as proof\\n'\n"
                                                                   '                       '
                                                                   "'        if _pin(raw) == "
                                                                   "proof.CURRENT:\\n'\n"
                                                                   '                       '
                                                                   "'            helper = "
                                                                   "take(root / proof.SELF)\\n'\n"
                                                                   '                       '
                                                                   "'            if _pin(helper) "
                                                                   '!= '
                                                                   "PROOF_SOURCE_READER_PIN:\\n'\n"
                                                                   '                       '
                                                                   '"                raise '
                                                                   "ValueError('proof caller "
                                                                   'source-history reader "\n'
                                                                   '                       '
                                                                   '"differs\')\\n"\n'
                                                                   '                       '
                                                                   "'            "
                                                                   "proof.verify_executed_source(helper)\\n'\n"
                                                                   '                       '
                                                                   "'            if take(root / "
                                                                   "name) != raw:\\n'\n"
                                                                   '                       '
                                                                   '"                raise '
                                                                   "ValueError('proof caller "
                                                                   'argument differs from its "\n'
                                                                   '                       '
                                                                   '"captured source\')\\n"\n'
                                                                   '                       '
                                                                   "'            raw, _ = "
                                                                   "proof.predecessor(raw)\\n'\n"
                                                                   '                       "    if '
                                                                   'name == '
                                                                   '\'tests/test_hia_agent_installed_resources.py\':\\n"\n'
                                                                   '                       '
                                                                   "'        from tools import "
                                                                   'hia_source_support_history as '
                                                                   "support\\n'\n"
                                                                   '                       '
                                                                   '"        if _pin(raw) == '
                                                                   'support.RELATION[\'current\']:\\n"\n'
                                                                   '                       '
                                                                   "'            helper = "
                                                                   "take(root / support.SELF)\\n'\n"
                                                                   '                       '
                                                                   "'            if _pin(helper) "
                                                                   '!= '
                                                                   "SUPPORT_SOURCE_READER_PIN:\\n'\n"
                                                                   '                       '
                                                                   '"                raise '
                                                                   "ValueError('support "
                                                                   'registration source-history "\n'
                                                                   '                       "reader '
                                                                   'differs\')\\n"\n'
                                                                   '                       '
                                                                   "'            "
                                                                   "support.verify_executed_source(helper)\\n'\n"
                                                                   '                       '
                                                                   "'            physical, prior = "
                                                                   'raw, '
                                                                   "support.predecessor(raw)\\n'\n"
                                                                   '                       '
                                                                   "'            outer_take = "
                                                                   "take\\n'\n"
                                                                   '                       '
                                                                   "'            def "
                                                                   "prior_take(path):\\n'\n"
                                                                   '                       '
                                                                   "'                observed = "
                                                                   "outer_take(path)\\n'\n"
                                                                   '                       '
                                                                   "'                if Path(path) "
                                                                   "== root / name:\\n'\n"
                                                                   '                       '
                                                                   "'                    if "
                                                                   "observed != physical:\\n'\n"
                                                                   '                       '
                                                                   '"                        raise '
                                                                   "ValueError('support "
                                                                   'registration physical "\n'
                                                                   '                       "source '
                                                                   'changed\')\\n"\n'
                                                                   '                       '
                                                                   "'                    return "
                                                                   "prior\\n'\n"
                                                                   '                       '
                                                                   "'                return "
                                                                   "observed\\n'\n"
                                                                   '                       '
                                                                   "'            raw, take = "
                                                                   "prior, prior_take\\n',\n"
                                                                   "              'before': '',\n"
                                                                   "              'offset': "
                                                                   '5049}]}\n',
                                                          'before': '',
                                                          'offset': 1057},
                                                         {'after': 'def '
                                                                   '_current_with_support(capture, '
                                                                   'supplied=None):\n'
                                                                   '    """Compose the explicit '
                                                                   'addition with immutable v2 '
                                                                   'whole-source endpoints."""\n'
                                                                   '    value = '
                                                                   '_current(capture.read(CURRENT_FIXTURE))\n'
                                                                   '    physical = '
                                                                   'capture.read(PATH)\n'
                                                                   '    from tools import '
                                                                   'hia_source_support_history as '
                                                                   'support\n'
                                                                   '    if (supplied is not None '
                                                                   'and pin(supplied) == '
                                                                   "support.RELATION['current']\n"
                                                                   '            and physical != '
                                                                   'supplied):\n'
                                                                   '        raise '
                                                                   "ValueError('support "
                                                                   'registration caller differs '
                                                                   "from its physical source')\n"
                                                                   '    if pin(physical) != '
                                                                   "support.RELATION['current']:\n"
                                                                   '        return value\n'
                                                                   '    helper = '
                                                                   'capture.read(SUPPORT_SOURCE_READER)\n'
                                                                   '    if pin(helper) != '
                                                                   'SUPPORT_SOURCE_READER_PIN:\n'
                                                                   '        raise '
                                                                   "ValueError('complete support "
                                                                   "registration reader differs')\n"
                                                                   '    '
                                                                   'support.verify_executed_source(helper)\n'
                                                                   '    retained = '
                                                                   'support.predecessor(physical)\n'
                                                                   '    for key in '
                                                                   "('current_caller_relation', "
                                                                   "'binding_caller_relation'):\n"
                                                                   '        record = value[key]\n'
                                                                   '        original = '
                                                                   '_reverse(retained, record)\n'
                                                                   '        value[key] = '
                                                                   'support.extend_record(physical, '
                                                                   'retained, original, record)\n'
                                                                   '        if _reverse(physical, '
                                                                   'value[key]) != original:\n'
                                                                   '            raise '
                                                                   "ValueError('support "
                                                                   'registration composed inverse '
                                                                   "changed an old endpoint')\n"
                                                                   '    '
                                                                   "value['support_registration_successor'] "
                                                                   '= {\n'
                                                                   "        'reader': {'path': "
                                                                   'SUPPORT_SOURCE_READER, '
                                                                   '**SUPPORT_SOURCE_READER_PIN},\n'
                                                                   "        'retained_current': "
                                                                   "dict(support.RELATION['original']),\n"
                                                                   "        'physical_current': "
                                                                   "dict(support.RELATION['current']),\n"
                                                                   "        'additional_support': "
                                                                   'list(support.ADDITIONAL_SUPPORT),\n'
                                                                   '        '
                                                                   "'original_fixed_fixtures_modified': "
                                                                   'False,\n'
                                                                   '        '
                                                                   "'historical_projection_is_physical_source': "
                                                                   'False,\n'
                                                                   '    }\n'
                                                                   '    return value\n'
                                                                   '\n'
                                                                   '\n',
                                                          'before': '',
                                                          'offset': 3581},
                                                         {'after': '        return '
                                                                   '_current_with_support(capture)\n',
                                                          'before': '        return '
                                                                    '_current(capture.read(CURRENT_FIXTURE))\n',
                                                          'offset': 3708},
                                                         {'after': '        value = '
                                                                   '_current_with_support(capture, '
                                                                   'data)\n',
                                                          'before': '        value = '
                                                                    '_current(capture.read(CURRENT_FIXTURE))\n',
                                                          'offset': 5543},
                                                         {'after': '        value = '
                                                                   '_current_with_support(capture, '
                                                                   'data)\n',
                                                          'before': '        value = '
                                                                    '_current(capture.read(CURRENT_FIXTURE))\n',
                                                          'offset': 6199},
                                                         {'after': '        physical = data\n'
                                                                   '        if pin(data) == '
                                                                   "COMPONENT_SOURCE_SUCCESSOR['current']:\n"
                                                                   '            data = '
                                                                   '_reverse(data, '
                                                                   'COMPONENT_SOURCE_SUCCESSOR)\n',
                                                          'before': '',
                                                          'offset': 8380},
                                                         {'after': '            return physical\n'
                                                                   '        if '
                                                                   'capture.read(COMPONENT_PATH) '
                                                                   '!= physical:\n',
                                                          'before': '            return data\n'
                                                                    '        if '
                                                                    'capture.read(COMPONENT_PATH) '
                                                                    '!= data:\n',
                                                          'offset': 8434}]}}
RETAINED_CURRENT, RETAINED_HISTORY_PIN = CURRENT, HISTORY_PIN
CURRENT = {'bytes': 12682, 'sha256': 'e0651abfe42ecb7ace1279e05fe9e02462dc0a6ae38c792bfd7d5028da13ff73'}
HISTORY_PIN = {'bytes': 26140, 'sha256': 'd0f7c891c9b813a1cb741e3c0b826943ab1cd2d16ad2e129f2ecbb7b34a90686'}


_RETAINED_INPUTS = {'tests/hia_component_authoring_history.py': {'bytes': 8720,
                                              'sha256': '50dc9ccf3cfca3f157fa4abdcac099e2b4c3a43879e25319f970d86ebf4d049a'},
 'tests/hia_installed_resource_history.py': {'bytes': 17692,
                                             'sha256': 'f981d0522dfe72668fcd0669b68b79a024be1f62dc533300b1265bc81148c2f3'},
 'tests/fixtures/hia_installed_resource_component_history_v1.json': {'bytes': 1142,
                                                                     'sha256': 'dd3169a58463be8e4e8b7c37d78e1dd34d2f56dbf7e87dfc7263538fcc6ceb18'}}
_SOURCE_SUCCESSORS = {'tests/hia_component_authoring_history.py': {'original': {'bytes': 8720,
                                                           'sha256': '50dc9ccf3cfca3f157fa4abdcac099e2b4c3a43879e25319f970d86ebf4d049a'},
                                              'current': {'bytes': 10831,
                                                          'sha256': 'e4703b2a97603421dfbd1f4e4a7c95f92e1b60d3b4665dfcae78edddb06b460b'},
                                              'splices': [{'offset': 815,
                                                           'before': '            "bytes": 75642,\n'
                                                                     '            "sha256": '
                                                                     '"6868bf47f02881d8776a85451af9431dfe2ff095446a7adaa1bf01a9a05591fc"\n',
                                                           'after': '            "bytes": 104564,\n'
                                                                    '            "sha256": '
                                                                    '"4e200feddf33e250d3d53d30e71a491c53ef081044f10905f85e375cfab622df"\n'},
                                                          {'offset': 1047,
                                                           'before': '            "bytes": 90613,\n'
                                                                     '            "sha256": '
                                                                     '"f152ce2aa3af3f1a8f4caf9e560e7b95a6fd3172d28902a686228136d0a2f75f"\n',
                                                           'after': '            "bytes": 255961,\n'
                                                                    '            "sha256": '
                                                                    '"12f8de1c75026713cd2b4a2d46c972a5c3dee4fecb7192c220bf3506f505f2da"\n'},
                                                          {'offset': 4387,
                                                           'before': '',
                                                           'after': 'CALLER_VIEW = '
                                                                    "'tools/hia_caller_view_source_history.py'\n"
                                                                    "CALLER_VIEW_PIN = {'bytes': "
                                                                    "12966, 'sha256': "
                                                                    "'b3d3046167f13d7a5a61e07c64b7159f2c670beabf4ef5141e1997f087da59e5'}\n"
                                                                    'NATIVE_COLD = '
                                                                    "'tools/hia_native_cold_caller_history.py'\n"
                                                                    "NATIVE_COLD_PIN = {'bytes': "
                                                                    "44659, 'sha256': "
                                                                    "'0beac4d7b6f9ca0f87aa7b8f6b63cf2ec0a234228e7358d8ff0f33f8e78ee6e1'}\n"
                                                                    'EXECUTION_BUDGET = '
                                                                    "'tests/test_hia_execution_budget_native.py'\n"
                                                                    'EXECUTION_BUDGET_CURRENT = '
                                                                    "{'bytes': 59209, 'sha256': "
                                                                    "'0643d25bd07bcf3a48b9b40e20c9c11f373e5e9c46f090eb812aa1fa80daff78'}\n"
                                                                    '\n'},
                                                          {'offset': 4523,
                                                           'before': '',
                                                           'after': '    if name == '
                                                                    'EXECUTION_BUDGET and '
                                                                    '_pin(raw) == '
                                                                    'EXECUTION_BUDGET_CURRENT:\n'
                                                                    '        helper = take(root / '
                                                                    'CALLER_VIEW)\n'
                                                                    '        if _pin(helper) != '
                                                                    'CALLER_VIEW_PIN:\n'
                                                                    '            raise '
                                                                    "ValueError('execution budget "
                                                                    "caller-view reader differs')\n"
                                                                    '        from tools import '
                                                                    'hia_caller_view_source_history '
                                                                    'as caller_view\n'
                                                                    '        if '
                                                                    'Path(caller_view.__file__).read_bytes() '
                                                                    '!= helper:\n'
                                                                    '            raise '
                                                                    "ValueError('execution budget "
                                                                    'imported another caller-view '
                                                                    "reader')\n"
                                                                    '        projected, history = '
                                                                    'caller_view.prepare(root, '
                                                                    '{name: raw}, take=take)\n'
                                                                    '        if history is None:\n'
                                                                    '            raise '
                                                                    "ValueError('execution budget "
                                                                    'caller-view relation is '
                                                                    "absent')\n"
                                                                    '        cold_history = None\n'
                                                                    '        try:\n'
                                                                    '            cold_bytes = '
                                                                    'take(root / NATIVE_COLD)\n'
                                                                    '            if '
                                                                    '_pin(cold_bytes) != '
                                                                    'NATIVE_COLD_PIN:\n'
                                                                    '                raise '
                                                                    "ValueError('execution budget "
                                                                    "native-cold reader differs')\n"
                                                                    '            from tools import '
                                                                    'hia_native_cold_caller_history '
                                                                    'as native_cold\n'
                                                                    '            if '
                                                                    'Path(native_cold.__file__).read_bytes() '
                                                                    '!= cold_bytes:\n'
                                                                    '                raise '
                                                                    "ValueError('execution budget "
                                                                    'imported another native-cold '
                                                                    "reader')\n"
                                                                    '            if '
                                                                    '_pin(projected[name]) != '
                                                                    'native_cold.KNOWN_CURRENT.get(name):\n'
                                                                    '                raise '
                                                                    "ValueError('execution budget "
                                                                    'native-cold predecessor '
                                                                    "differs')\n"
                                                                    '            projected, '
                                                                    'cold_history = '
                                                                    'native_cold.prepare(\n'
                                                                    '                root, '
                                                                    'projected, '
                                                                    "take=history['prior_take'])\n"
                                                                    '            return '
                                                                    'projected[name]\n'
                                                                    '        finally:\n'
                                                                    '            if cold_history '
                                                                    'is not None:\n'
                                                                    '                '
                                                                    'native_cold.verify_unchanged(cold_history)\n'
                                                                    '            '
                                                                    'caller_view.verify_unchanged(history)\n'}]},
 'tests/hia_installed_resource_history.py': {'original': {'bytes': 17692,
                                                          'sha256': 'f981d0522dfe72668fcd0669b68b79a024be1f62dc533300b1265bc81148c2f3'},
                                             'current': {'bytes': 20746,
                                                         'sha256': '3b2b829b58f206a74ba1aa010c5349c3d7610a3d63a8b8473a277a91a652be3e'},
                                             'splices': [{'offset': 682,
                                                          'before': 'CURRENT_FIXTURE_SHA256 = '
                                                                    "'f152ce2aa3af3f1a8f4caf9e560e7b95a6fd3172d28902a686228136d0a2f75f'\n",
                                                          'after': 'CURRENT_FIXTURE_SHA256 = '
                                                                   "'12f8de1c75026713cd2b4a2d46c972a5c3dee4fecb7192c220bf3506f505f2da'\n"},
                                                         {'offset': 920,
                                                          'before': 'COMPONENT_FIXTURE_SHA256 = '
                                                                    "'dd3169a58463be8e4e8b7c37d78e1dd34d2f56dbf7e87dfc7263538fcc6ceb18'\n",
                                                          'after': 'COMPONENT_FIXTURE_SHA256 = '
                                                                   "'f52cf21fb923e7f19ba71fa4a0f41a0783e3d69c18eb2cbc438081872bd65c83'\n"},
                                                         {'offset': 5930,
                                                          'before': '',
                                                          'after': 'def binding_predecessor(name, '
                                                                   'data, *, root=None, '
                                                                   'take=Path.read_bytes):\n'
                                                                   '    """Replay the exact prior '
                                                                   'observation; retain and reread '
                                                                   'all physical inputs."""\n'
                                                                   '    if name != PATH:\n'
                                                                   '        return data\n'
                                                                   '    capture = _Capture(ROOT if '
                                                                   'root is None else root, take)\n'
                                                                   '    try:\n'
                                                                   '        value = '
                                                                   '_current(capture.read(CURRENT_FIXTURE))\n'
                                                                   '        relation, review = '
                                                                   "value['binding_caller_relation'], "
                                                                   "value['binding_review']\n"
                                                                   "        if (review['schema'] "
                                                                   '!= '
                                                                   "'hepta.hia.installed-resource-binding-successor.v1'\n"
                                                                   '                or '
                                                                   "review['historical_projection_is_physical_source'] "
                                                                   'is not False\n'
                                                                   '                or '
                                                                   "relation['original'] != {\n"
                                                                   "                    'bytes': "
                                                                   '100284,\n'
                                                                   "                    'sha256': "
                                                                   "'dc2e2675f879617d927fcd62fa9ec7231213ae9fe9220f1d2df609a9c68d94a3'}\n"
                                                                   '                or '
                                                                   "review['helper']['path'] != "
                                                                   "'tests/hia_native_resource_bindings.py'):\n"
                                                                   '            raise '
                                                                   "ValueError('installed resource "
                                                                   'binding history scope '
                                                                   "differs')\n"
                                                                   '        if pin(data) != '
                                                                   "relation['current']:\n"
                                                                   '            return data\n'
                                                                   '        if capture.read(PATH) '
                                                                   '!= data:\n'
                                                                   '            raise '
                                                                   "ValueError('binding caller "
                                                                   'argument differs from its '
                                                                   "physical source')\n"
                                                                   '        if '
                                                                   "pin(capture.read(review['helper']['path'])) "
                                                                   "!= review['helper']['pin']:\n"
                                                                   '            raise '
                                                                   "ValueError('complete native "
                                                                   'resource observation helper '
                                                                   "differs')\n"
                                                                   '        return _reverse(data, '
                                                                   'relation)\n'
                                                                   '    finally:\n'
                                                                   '        capture.verify()\n'
                                                                   '\n'
                                                                   '\n'},
                                                         {'offset': 9109,
                                                          'before': '',
                                                          'after': 'def '
                                                                   '_word_inventory_successor(capture, '
                                                                   'value):\n'
                                                                   '    review = '
                                                                   "value['word_inventory_successor']\n"
                                                                   '    resource = '
                                                                   "'examples/hia_bootstrap/service_bootstrap_word.hepta'\n"
                                                                   "    if (review['schema'] != "
                                                                   "'hepta.hia.installed-word-resource-successor.v1'\n"
                                                                   "            or review['path'] "
                                                                   '!= '
                                                                   "'hepta/hia_agent_contract.py'\n"
                                                                   '            or '
                                                                   "review['resource'] != "
                                                                   'resource\n'
                                                                   '            or '
                                                                   "review['archive_used_to_derive_inventory'] "
                                                                   'is not False):\n'
                                                                   "        raise ValueError('Word "
                                                                   'resource source successor '
                                                                   "differs')\n"
                                                                   '    current = '
                                                                   "capture.read(review['path'])\n"
                                                                   '    previous = '
                                                                   '_reverse(current, '
                                                                   "review['producer_relation'])\n"
                                                                   '    if pin(previous) != {\n'
                                                                   "            'bytes': 36639,\n"
                                                                   "            'sha256': "
                                                                   "'dc57d5fd034cc8e76dbb63078f6e4ebfa1180ca6ba751cc56bdce30b9465e20c'}:\n"
                                                                   '        raise '
                                                                   "ValueError('complete previous "
                                                                   'Agent resource producer '
                                                                   "differs')\n"
                                                                   '    native = _literal(capture, '
                                                                   "review['path'], "
                                                                   "'NATIVE_SOURCE_FILES')\n"
                                                                   '    if (len(native) != 246 or '
                                                                   'len(set(native)) != 246 or '
                                                                   'resource not in native\n'
                                                                   '            or '
                                                                   "'examples/hia_bootstrap/service_bootstrap.hepta' "
                                                                   'not in native):\n'
                                                                   '        raise '
                                                                   "ValueError('complete native "
                                                                   'resource successor domain '
                                                                   "differs')\n"
                                                                   '    for key, size in '
                                                                   "(('baseline', 406), "
                                                                   "('complete', 493)):\n"
                                                                   '        prior = '
                                                                   "review['previous_inventory'][key]\n"
                                                                   '        names = '
                                                                   "prior['names']\n"
                                                                   "        if (prior['count'] != "
                                                                   'size or len(names) != size or '
                                                                   'names != sorted(set(names))\n'
                                                                   '                or resource in '
                                                                   'names\n'
                                                                   '                or '
                                                                   "value['inventory'][key]['names'] "
                                                                   '!= sorted([*names, resource])\n'
                                                                   '                or '
                                                                   "value['inventory'][key]['count'] "
                                                                   '!= size + 1):\n'
                                                                   '            raise '
                                                                   "ValueError('complete prior and "
                                                                   'current Word resource '
                                                                   "inventory differs')\n"
                                                                   '\n'
                                                                   '\n'},
                                                         {'offset': 9415,
                                                          'before': '',
                                                          'after': '        '
                                                                   '_word_inventory_successor(capture, '
                                                                   'value)\n'}]},
 'tests/fixtures/hia_installed_resource_component_history_v1.json': {'original': {'bytes': 1142,
                                                                                  'sha256': 'dd3169a58463be8e4e8b7c37d78e1dd34d2f56dbf7e87dfc7263538fcc6ceb18'},
                                                                     'current': {'bytes': 3454,
                                                                                 'sha256': 'f52cf21fb923e7f19ba71fa4a0f41a0783e3d69c18eb2cbc438081872bd65c83'},
                                                                     'splices': [{'offset': 187,
                                                                                  'before': '      '
                                                                                            '"bytes": '
                                                                                            '8720,\n'
                                                                                            '      '
                                                                                            '"sha256": '
                                                                                            '"50dc9ccf3cfca3f157fa4abdcac099e2b4c3a43879e25319f970d86ebf4d049a"\n',
                                                                                  'after': '      '
                                                                                           '"bytes": '
                                                                                           '10831,\n'
                                                                                           '      '
                                                                                           '"sha256": '
                                                                                           '"e4703b2a97603421dfbd1f4e4a7c95f92e1b60d3b4665dfcae78edddb06b460b"\n'},
                                                                                 {'offset': 452,
                                                                                  'before': '        '
                                                                                            '"after": '
                                                                                            '"    '
                                                                                            "'tests/test_hia_agent_installed_resources.py': "
                                                                                            '{\\n        '
                                                                                            '\\"current\\": '
                                                                                            '{\\n            '
                                                                                            '\\"bytes\\": '
                                                                                            '75642,\\n            '
                                                                                            '\\"sha256\\": '
                                                                                            '\\"6868bf47f02881d8776a85451af9431dfe2ff095446a7adaa1bf01a9a05591fc\\"\\n        '
                                                                                            '},\\n        '
                                                                                            '\\"fixture\\": '
                                                                                            '\\"tests/fixtures/hia_installed_resource_successors_v2.json\\",\\n        '
                                                                                            '\\"fixture_pin\\": '
                                                                                            '{\\n            '
                                                                                            '\\"bytes\\": '
                                                                                            '90613,\\n            '
                                                                                            '\\"sha256\\": '
                                                                                            '\\"f152ce2aa3af3f1a8f4caf9e560e7b95a6fd3172d28902a686228136d0a2f75f\\"\\n        '
                                                                                            '},\\n        '
                                                                                            '\\"schema\\": '
                                                                                            '\\"hepta.hia.installed-resource-successors.v2\\"\\n    '
                                                                                            '},\\n",\n',
                                                                                  'after': '        '
                                                                                           '"after": '
                                                                                           '"    '
                                                                                           "'tests/test_hia_agent_installed_resources.py': "
                                                                                           '{\\n        '
                                                                                           '\\"current\\": '
                                                                                           '{\\n            '
                                                                                           '\\"bytes\\": '
                                                                                           '104564,\\n            '
                                                                                           '\\"sha256\\": '
                                                                                           '\\"4e200feddf33e250d3d53d30e71a491c53ef081044f10905f85e375cfab622df\\"\\n        '
                                                                                           '},\\n        '
                                                                                           '\\"fixture\\": '
                                                                                           '\\"tests/fixtures/hia_installed_resource_successors_v2.json\\",\\n        '
                                                                                           '\\"fixture_pin\\": '
                                                                                           '{\\n            '
                                                                                           '\\"bytes\\": '
                                                                                           '255961,\\n            '
                                                                                           '\\"sha256\\": '
                                                                                           '\\"12f8de1c75026713cd2b4a2d46c972a5c3dee4fecb7192c220bf3506f505f2da\\"\\n        '
                                                                                           '},\\n        '
                                                                                           '\\"schema\\": '
                                                                                           '\\"hepta.hia.installed-resource-successors.v2\\"\\n    '
                                                                                           '},\\n",\n'},
                                                                                 {'offset': 1057,
                                                                                  'before': '',
                                                                                  'after': '      '
                                                                                           '},\n'
                                                                                           '      '
                                                                                           '{\n'
                                                                                           '        '
                                                                                           '"after": '
                                                                                           '"CALLER_VIEW '
                                                                                           '= '
                                                                                           "'tools/hia_caller_view_source_history.py'\\nCALLER_VIEW_PIN "
                                                                                           '= '
                                                                                           "{'bytes': "
                                                                                           '12966, '
                                                                                           "'sha256': "
                                                                                           "'b3d3046167f13d7a5a61e07c64b7159f2c670beabf4ef5141e1997f087da59e5'}\\nNATIVE_COLD "
                                                                                           '= '
                                                                                           "'tools/hia_native_cold_caller_history.py'\\nNATIVE_COLD_PIN "
                                                                                           '= '
                                                                                           "{'bytes': "
                                                                                           '44659, '
                                                                                           "'sha256': "
                                                                                           "'0beac4d7b6f9ca0f87aa7b8f6b63cf2ec0a234228e7358d8ff0f33f8e78ee6e1'}\\nEXECUTION_BUDGET "
                                                                                           '= '
                                                                                           "'tests/test_hia_execution_budget_native.py'\\nEXECUTION_BUDGET_CURRENT "
                                                                                           '= '
                                                                                           "{'bytes': "
                                                                                           '59209, '
                                                                                           "'sha256': "
                                                                                           '\'0643d25bd07bcf3a48b9b40e20c9c11f373e5e9c46f090eb812aa1fa80daff78\'}\\n\\n",\n'
                                                                                           '        '
                                                                                           '"before": '
                                                                                           '"",\n'
                                                                                           '        '
                                                                                           '"offset": '
                                                                                           '3883\n'
                                                                                           '      '
                                                                                           '},\n'
                                                                                           '      '
                                                                                           '{\n'
                                                                                           '        '
                                                                                           '"after": '
                                                                                           '"    '
                                                                                           'if '
                                                                                           'name '
                                                                                           '== '
                                                                                           'EXECUTION_BUDGET '
                                                                                           'and '
                                                                                           '_pin(raw) '
                                                                                           '== '
                                                                                           'EXECUTION_BUDGET_CURRENT:\\n        '
                                                                                           'helper '
                                                                                           '= '
                                                                                           'take(root '
                                                                                           '/ '
                                                                                           'CALLER_VIEW)\\n        '
                                                                                           'if '
                                                                                           '_pin(helper) '
                                                                                           '!= '
                                                                                           'CALLER_VIEW_PIN:\\n            '
                                                                                           'raise '
                                                                                           "ValueError('execution "
                                                                                           'budget '
                                                                                           'caller-view '
                                                                                           'reader '
                                                                                           "differs')\\n        "
                                                                                           'from '
                                                                                           'tools '
                                                                                           'import '
                                                                                           'hia_caller_view_source_history '
                                                                                           'as '
                                                                                           'caller_view\\n        '
                                                                                           'if '
                                                                                           'Path(caller_view.__file__).read_bytes() '
                                                                                           '!= '
                                                                                           'helper:\\n            '
                                                                                           'raise '
                                                                                           "ValueError('execution "
                                                                                           'budget '
                                                                                           'imported '
                                                                                           'another '
                                                                                           'caller-view '
                                                                                           "reader')\\n        "
                                                                                           'projected, '
                                                                                           'history '
                                                                                           '= '
                                                                                           'caller_view.prepare(root, '
                                                                                           '{name: '
                                                                                           'raw}, '
                                                                                           'take=take)\\n        '
                                                                                           'if '
                                                                                           'history '
                                                                                           'is '
                                                                                           'None:\\n            '
                                                                                           'raise '
                                                                                           "ValueError('execution "
                                                                                           'budget '
                                                                                           'caller-view '
                                                                                           'relation '
                                                                                           'is '
                                                                                           "absent')\\n        "
                                                                                           'cold_history '
                                                                                           '= '
                                                                                           'None\\n        '
                                                                                           'try:\\n            '
                                                                                           'cold_bytes '
                                                                                           '= '
                                                                                           'take(root '
                                                                                           '/ '
                                                                                           'NATIVE_COLD)\\n            '
                                                                                           'if '
                                                                                           '_pin(cold_bytes) '
                                                                                           '!= '
                                                                                           'NATIVE_COLD_PIN:\\n                '
                                                                                           'raise '
                                                                                           "ValueError('execution "
                                                                                           'budget '
                                                                                           'native-cold '
                                                                                           'reader '
                                                                                           "differs')\\n            "
                                                                                           'from '
                                                                                           'tools '
                                                                                           'import '
                                                                                           'hia_native_cold_caller_history '
                                                                                           'as '
                                                                                           'native_cold\\n            '
                                                                                           'if '
                                                                                           'Path(native_cold.__file__).read_bytes() '
                                                                                           '!= '
                                                                                           'cold_bytes:\\n                '
                                                                                           'raise '
                                                                                           "ValueError('execution "
                                                                                           'budget '
                                                                                           'imported '
                                                                                           'another '
                                                                                           'native-cold '
                                                                                           "reader')\\n            "
                                                                                           'if '
                                                                                           '_pin(projected[name]) '
                                                                                           '!= '
                                                                                           'native_cold.KNOWN_CURRENT.get(name):\\n                '
                                                                                           'raise '
                                                                                           "ValueError('execution "
                                                                                           'budget '
                                                                                           'native-cold '
                                                                                           'predecessor '
                                                                                           "differs')\\n            "
                                                                                           'projected, '
                                                                                           'cold_history '
                                                                                           '= '
                                                                                           'native_cold.prepare(\\n                '
                                                                                           'root, '
                                                                                           'projected, '
                                                                                           "take=history['prior_take'])\\n            "
                                                                                           'return '
                                                                                           'projected[name]\\n        '
                                                                                           'finally:\\n            '
                                                                                           'if '
                                                                                           'cold_history '
                                                                                           'is not '
                                                                                           'None:\\n                '
                                                                                           'native_cold.verify_unchanged(cold_history)\\n            '
                                                                                           'caller_view.verify_unchanged(history)\\n",\n'
                                                                                           '        '
                                                                                           '"before": '
                                                                                           '"",\n'
                                                                                           '        '
                                                                                           '"offset": '
                                                                                           '4019\n'}]}}


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('component reader source must be complete immutable bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def _physical(path):
    path = Path(path).absolute()
    if '..' in path.parts:
        raise ValueError('component reader input is not a normalized physical path')
    directory = os.open(path.anchor, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    leaf = None
    try:
        for part in path.parts[1:-1]:
            following = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                                dir_fd=directory)
            os.close(directory)
            directory = following
        leaf = os.open(path.name, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW,
                       dir_fd=directory)
        before = os.fstat(leaf)
        if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
                or not 0 <= before.st_size <= 1 << 20):
            raise ValueError('component reader input must be one bounded regular file')
        with os.fdopen(leaf, 'rb') as stream:
            leaf = None
            raw = stream.read(before.st_size + 1)
            after = os.fstat(stream.fileno())
        fields = ('st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_size',
                  'st_mtime_ns', 'st_ctime_ns')
        if len(raw) != before.st_size or any(
                getattr(before, key) != getattr(after, key) for key in fields):
            raise ValueError('component reader input changed during physical capture')
        return raw, stat.S_IMODE(before.st_mode)
    except OSError as error:
        raise ValueError('component reader physical input is unavailable: ' + str(path)) from error
    finally:
        if leaf is not None:
            os.close(leaf)
        os.close(directory)


_EXECUTED_PATH = Path(__file__).absolute()
_EXECUTED_SOURCE, _EXECUTED_MODE = _physical(_EXECUTED_PATH)


def _verify_executed_source():
    origin = globals().get('__file__')
    if (type(origin) is not str or Path(origin).absolute() != _EXECUTED_PATH
            or _physical(_EXECUTED_PATH) != (_EXECUTED_SOURCE, _EXECUTED_MODE)):
        raise ValueError('component reader differs from its complete import-time source')


class Admission:
    def __init__(self, root, take):
        self.root = Path(root).absolute()
        if self.root != self.root.resolve(strict=True):
            raise ValueError('component reader root is redirected')
        self.take = take
        self.captured = {}
        self.loaded = {}
        self.sealed = None
        self.review_raw = None
        self.scope = None

    def read(self, path):
        path = Path(path).absolute()
        try:
            name = path.relative_to(self.root).as_posix()
        except ValueError as error:
            raise ValueError('component reader input escaped its explicit root') from error
        actual = _physical(path)
        raw = self.take(path)
        if (type(raw) is not bytes or raw != actual[0]
                or name in self.captured and self.captured[name] != actual):
            raise ValueError('component reader capture differs from its physical source')
        self.captured[name] = actual
        return raw

    def bind(self, name, module):
        origin = getattr(module, '__file__', None)
        if type(origin) is not str:
            raise ValueError('component reader execution has no physical source')
        path = Path(origin).absolute()
        physical = _physical(path)
        if physical[0] != self.captured[name][0]:
            raise ValueError('component reader executed a foreign source')
        self.loaded[name] = (path, physical)

    def seal(self):
        self.scope = (self.root, self.take)
        self.sealed = (tuple(sorted(self.captured.items())),
                       tuple(sorted(self.loaded.items())))
        self.review_raw = json.dumps({
            'schema': 'hepta.hia.component-reader-source.v1',
            'physical': CURRENT, 'comparison': ORIGINAL,
            'inputs': {name: pin(raw) for name, (raw, _) in sorted(self.captured.items())},
            'historical_bytes_executed': False,
            'original_caller_qualification_transferred': False,
            'native_distribution_qualified': False,
        }, sort_keys=True, separators=(',', ':'))
        verify_unchanged(self)

    @property
    def review(self):
        return json.loads(self.review_raw)


def verify_unchanged(admission):
    if admission is None:
        return
    _verify_executed_source()
    if type(admission) is not Admission or admission.sealed is None:
        raise ValueError('component reader admission is not sealed')
    if (tuple(sorted(admission.captured.items())),
            tuple(sorted(admission.loaded.items()))) != admission.sealed:
        raise ValueError('component reader capture aliases changed')
    if admission.root != admission.scope[0] or admission.take is not admission.scope[1]:
        raise ValueError('component reader captured scope changed')
    expected = dict(admission.sealed[0])
    # Finish all caller callbacks before the final direct physical read. A late
    # callback cannot change an earlier file after its last custody check.
    for name, (raw, _) in expected.items():
        if admission.take(admission.root / name) != raw:
            raise ValueError('component reader source changed at terminal callback')
    for name, value in expected.items():
        if _physical(admission.root / name) != value:
            raise ValueError('component reader source changed at terminal readback')
    for name, (path, value) in admission.sealed[1]:
        if _physical(path) != value or value[0] != expected[name][0]:
            raise ValueError('component reader loaded source changed at terminal readback')
    _verify_executed_source()


def _retained_comparison(state, history, original):
    """Reproduce the prior three authorities as data and compare both paths."""
    current = {COMPONENT: RETAINED_CURRENT, HISTORY: RETAINED_HISTORY_PIN, FIXTURE: FIXTURE_PIN}
    if (type(_SOURCE_SUCCESSORS) is not dict
            or set(_SOURCE_SUCCESSORS) != set(_RETAINED_INPUTS)
            or set(_RETAINED_INPUTS) != set(current)):
        raise ValueError('component reader retained source group differs')
    retained = {}
    for name, expected in _RETAINED_INPUTS.items():
        record = _SOURCE_SUCCESSORS[name]
        if (type(record) is not dict
                or set(record) != {'original', 'current', 'splices'}
                or record['original'] != expected or record['current'] != current[name]
                or type(record['splices']) is not list or not record['splices']):
            raise ValueError('component reader retained source relation differs: ' + name)
        raw = state.captured[name][0]
        if name in CLOSURE_SOURCE_SUCCESSORS:
            raw = history._reverse(raw, CLOSURE_SOURCE_SUCCESSORS[name])
        recovered = history._reverse(raw, record)
        if pin(recovered) != expected:
            raise ValueError('component reader retained source identity differs: ' + name)
        retained[name] = recovered
    fixed = json.loads(retained[FIXTURE])
    if (type(fixed) is not dict or set(fixed) != {
            'schema', 'path', 'relation', 'original_fixed_fixtures_modified',
            'historical_projection_is_physical_source'}
            or fixed['schema'] != 'hepta.hia.installed-resource-component-history.v1'
            or fixed['path'] != COMPONENT
            or fixed['original_fixed_fixtures_modified'] is not False
            or fixed['historical_projection_is_physical_source'] is not False
            or type(fixed['relation']) is not dict
            or set(fixed['relation']) != {'original', 'current', 'splices'}
            or fixed['relation']['original'] != ORIGINAL
            or fixed['relation']['current'] != _RETAINED_INPUTS[COMPONENT]):
        raise ValueError('component reader retained fixture scope differs')
    comparison = history._reverse(retained[COMPONENT], fixed['relation'])
    if pin(comparison) != ORIGINAL or comparison != original:
        raise ValueError('component reader retained and live predecessors differ')


def prepare(root, data, *, take=Path.read_bytes):
    """Admit the complete current reader through both exact retained source paths."""
    _verify_executed_source()
    if pin(data) != CURRENT:
        raise ValueError('unrecognized complete extended component reader')
    state = Admission(root, take)
    if state.read(state.root / COMPONENT) != data:
        raise ValueError('component reader argument differs from the selected physical source')
    for name, fixed in ((HISTORY, HISTORY_PIN), (FIXTURE, FIXTURE_PIN)):
        if pin(state.read(state.root / name)) != fixed:
            raise ValueError('component reader fixed source-history authority changed: ' + name)
    if state.read(state.root / SOURCE) != _EXECUTED_SOURCE:
        raise ValueError('component reader selected source differs from its import-time source')
    from tests import hia_component_authoring_history as component
    from tests import hia_installed_resource_history as history
    import sys
    for name, module in ((SOURCE, sys.modules[__name__]),
                         (COMPONENT, component), (HISTORY, history)):
        state.bind(name, module)
    original = history.component_authoring_predecessor(
        COMPONENT, data, root=state.root, take=state.read)
    if pin(original) != ORIGINAL:
        raise ValueError('complete component reader predecessor differs')
    _retained_comparison(state, history, original)
    state.seal()
    return original, state
