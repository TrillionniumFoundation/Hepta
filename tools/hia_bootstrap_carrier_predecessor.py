"""Explicit physical carrier source to the complete, fixed v7 data domain.

Only a private source view is changed. The returned captures always describe
actual inputs, and the fixed v7 reader validates the full prepared group.
This preparation grants no current graph or native-stack qualification.
"""
from __future__ import annotations
from contextlib import contextmanager
from hashlib import sha1, sha256
import json
from pathlib import Path
import stat
from tempfile import TemporaryDirectory

SELF = 'tools/hia_bootstrap_carrier_predecessor.py'
FIXTURE = 'tests/fixtures/hia_bootstrap_carrier_service_predecessor_v1.json'
FIXTURE_PIN = {'bytes': 4352, 'sha256': 'cdbfebee1210c4fc38b74338fbd4f96b5de97ae6b9094a55e302daffe0b2c369', 'git_blob': 'd7573747bf969be596693275e2f4fb2e408fbb63'}
SOURCE = 'hepta/hia_service_verification_native.py'
CURRENT = {'bytes': 128296, 'sha256': 'ed4c39fc93e9a6109e31ededdb95f57dad40b7acb26219f105cb10d40fcc502c', 'git_blob': '4bc3e3543578ea66708aa853911dd296bde7b62b'}
PRIOR = {'bytes': 127707, 'sha256': 'c93e6d2a59aeb19dbd0c18c2de6af6be31adf16b4547db8b191bf36e504d3a81', 'git_blob': 'cd5bd50ab254810ee316570f7facf337895faff0'}
# The arithmetic fast path is a distinct whole-source successor of the
# fixed v7 runtime. Only the private historical view applies this inverse.
RUNTIME = 'hepta/hia_program_runtime.py'
RUNTIME_CURRENT = {'bytes': 52550, 'sha256': '639eb998926598a5af1268098667c419591c3b5da983f008d30e6f9c01f226ca', 'git_blob': '54a54bc2268877202063c9a063c7ede7f116dba7'}
RUNTIME_PRIOR = {'bytes': 52245, 'sha256': '76f184195ffc37dab2e327a2170e0999aa51349b9e1f62475084719d675686f4', 'git_blob': 'ec1022db9b980ab86ee76295345741d3001cf49d'}
_RUNTIME_OLD = b'        elif op in {f"int.{a}.{m}" for a in ("add", "sub", "mul") for m in ("checked", "wrap")}:\n'
_RUNTIME_NEW = b'        elif op in ({"int.add.checked", "int.add.wrap", "int.sub.checked",\n                     "int.sub.wrap", "int.mul.checked", "int.mul.wrap"}\n                    # Literal types avoid mutable type/str globals and opcode hooks.\n                    if ().__class__.__class__(op) is "".__class__ else\n                    {f"int.{a}.{m}" for a in ("add", "sub", "mul") for m in ("checked", "wrap")}):\n'

# The public test preparation retains its original methods and child limits.
# Its complete source relation includes native support and both lazy domains.
PREPARATION = 'tests/hia_behavior_original_preparation.py'
PREPARATION_CURRENT = {'bytes': 4798, 'sha256': 'fbe6d2ba4a75ec1502266a8518ffd7fba9bb0e773d8028e91ae62c87f62a674d', 'git_blob': 'f8b210a256977d01b4c175436d220588b1a3cb29'}
PREPARATION_PRIOR = {'bytes': 4527, 'sha256': '90329d03eac4a6cc2b725061e2749421c25ddf402d9c7c68f2a3ec1c28a86e6e', 'git_blob': '189e75a5459ad75b244a5c5acfc9e3e06082878b'}
_PREPARATION_OLD = b"ehavior_source_history import original_view\n\nROOT = Path(__file__).resolve().parents[1]\n_PREPARATION = Path(__file__).resolve()\n_IMPORTED_PREPARATION = _PREPARATION.read_bytes()\n\n\ndef _same_preparation():\n    if _PREPARATION.read_bytes() != _IMPORTED_PREPARATION:\n        raise ValueError('loaded behavior preparation differs from its physical source')\n\n\ndef _run(case, identifier, *, compiler=None):\n    _same_preparation()\n    # Preserve the original supervisor's 600 s original / 1800 s candidate\n    # child limits and its complete process-group cleanup. No replacement\n    # per-method timeout is introduced by this source-view preparation.\n    evidence = os.environ.get('HEPTA_HIA_SERVICE_VERIFICATION_SOURCE_EVIDENCE')\n    parent = None if evidence is None else Path(evidence)\n    if parent is not None:\n        parent.mkdir(mode=0o700, parents=True, exist_ok=True)\n    output = Path(tempfile.mkdtemp(prefix='behavior-predecessor-', dir=parent))\n    env = {key: value for key, value in os.environ.items()\n           if not key.startswith('HEPTA_HIA_')}\n    env['PYTHONDONTWRITEBYTECODE'] = '1'\n    env['HEPTA_HIA_SERVICE_VERIFICATION_SOURCE_EVIDENCE'] = str(output / 'observations')\n    if compiler is not None:\n        # This intentionally qualifies the predecessor as a development\n        # component. It never transfers the current cold source's qualification.\n        env['HEPTA_HIA_SERVICE_VERIFICATION_DEVELOPMENT_COMPILER'] = str(compiler)\n        env['HEPTA_HIA_SERVICE_VERIFICATION_EVIDENCE'] = str(output / 'historical-native')\n    with original_view(ROOT, output / 'source') as (source, report, history):\n        command = [sys.executable, '-m', 'unittest', '-v', identifier]\n        with (output / 'stdout').open('xb') as stdout, (output / 'stderr').open('xb') as stderr:\n            process = subprocess.run(command, cwd=source, env=env, stdout=stdout, stderr=stderr,\n                                     timeout=None)\n        report['original_method_id'] = identifier\n        report['returncode'] = process.returncode\n        report['stdout_sha256'] = sha256((output / 'stdout').read_bytes()).hexdigest()\n        report['stderr_sha256'] = sha256((output / 'stderr').read_bytes()).hexdigest()\n    _same_preparation()\n    (output / 'preparation.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\\n')\n    case.assertEqual(process.returncode, 0, (output / 'stderr').read_text()[-16000:])\n\n\ndef bind_original_verification_tests(namespace):\n    original = namespace['ServiceVerificationSourceTests']\n    methods = {}\n    for name in unittest.defaultTestLoader.getTestCaseNames(original):\n        identifier = original.__module__ + '.' + original.__name__ + '.' + name\n        def invoke(self, identifier=identifier):\n            _run(self, identifier)\n        invoke.__name__ = name\n        methods[name] = invoke\n    methods['__module__'] = original.__module__\n    methods['__doc__'] = 'Explicit predecessor Source domain; not current graph qualification.'\n    namespace['ServiceVerificationSourceTests'] = type(original.__name__, (unittest.TestCase,), methods)\n    native = namespace['ServiceVerificationNativeTests']\n    name = 'test_01_complete_original_first_base_and_every_declared_fault_native'\n    identifier = native.__module__ + '.' + native.__name__ + '.' + name\n    def historical_native(self):\n        _run(self, identifier, compiler=self.compiler)\n    historical_native.__name__ = name\n    setattr(native, name, historical_native"
_PREPARATION_NEW = b"ootstrap_carrier_predecessor import original_view\n\nROOT = Path(__file__).resolve().parents[1]\n_PREPARATION = Path(__file__).resolve()\n_IMPORTED_PREPARATION = _PREPARATION.read_bytes()\n\n\ndef _same_preparation():\n    if _PREPARATION.read_bytes() != _IMPORTED_PREPARATION:\n        raise ValueError('loaded behavior preparation differs from its physical source')\n\n\ndef _run(case, identifier, *, compiler=None):\n    _same_preparation()\n    # Preserve the original supervisor's 600 s original / 1800 s candidate\n    # child limits and its complete process-group cleanup. No replacement\n    # per-method timeout is introduced by this source-view preparation.\n    evidence = os.environ.get('HEPTA_HIA_SERVICE_VERIFICATION_SOURCE_EVIDENCE')\n    parent = None if evidence is None else Path(evidence)\n    if parent is not None:\n        parent.mkdir(mode=0o700, parents=True, exist_ok=True)\n    output = Path(tempfile.mkdtemp(prefix='behavior-predecessor-', dir=parent))\n    env = {key: value for key, value in os.environ.items()\n           if not key.startswith('HEPTA_HIA_')}\n    env['PYTHONDONTWRITEBYTECODE'] = '1'\n    env['HEPTA_HIA_SERVICE_VERIFICATION_SOURCE_EVIDENCE'] = str(output / 'observations')\n    native_tools = None\n    if compiler is not None:\n        from tools.hia_behavior_native_support import selected_tools\n        native_tools = selected_tools(os.environ)\n        # This intentionally qualifies the predecessor as a development\n        # component. It never transfers the current cold source's qualification.\n        env['HEPTA_HIA_SERVICE_VERIFICATION_DEVELOPMENT_COMPILER'] = str(compiler)\n        env['HEPTA_HIA_SERVICE_VERIFICATION_EVIDENCE'] = str(output / 'historical-native')\n    with original_view(ROOT, output / 'source', native_tools=native_tools) as (source, report, history):\n        command = [sys.executable, '-m', 'unittest', '-v', identifier]\n        with (output / 'stdout').open('xb') as stdout, (output / 'stderr').open('xb') as stderr:\n            process = subprocess.run(command, cwd=source, env=env, stdout=stdout, stderr=stderr,\n                                     timeout=None)\n        report['original_method_id'] = identifier\n        report['returncode'] = process.returncode\n        report['stdout_sha256'] = sha256((output / 'stdout').read_bytes()).hexdigest()\n        report['stderr_sha256'] = sha256((output / 'stderr').read_bytes()).hexdigest()\n    _same_preparation()\n    (output / 'preparation.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\\n')\n    case.assertEqual(process.returncode, 0, (output / 'stderr').read_text()[-16000:])\n\n\ndef bind_original_verification_tests(namespace):\n    original = namespace['ServiceVerificationSourceTests']\n    methods = {}\n    for name in unittest.defaultTestLoader.getTestCaseNames(original):\n        identifier = original.__module__ + '.' + original.__name__ + '.' + name\n        def invoke(self, identifier=identifier):\n            _run(self, identifier)\n        invoke.__name__ = name\n        methods[name] = invoke\n    methods['__module__'] = original.__module__\n    methods['__doc__'] = 'Explicit predecessor Source domain; not current graph qualification.'\n    namespace['ServiceVerificationSourceTests'] = type(original.__name__, (unittest.TestCase,), methods)\n    native = namespace['ServiceVerificationNativeTests']\n    name = 'test_01_complete_original_first_base_and_every_declared_fault_native'\n    identifier = native.__module__ + '.' + native.__name__ + '.' + name\n    def historical_native(self):\n        _run(self, identifier, compiler=self.compiler)\n    historical_native.__name__ = name\n    setattr(native, name, historical_native)\n    from tests.hia_service_verification_lazy_preparation import bind\n    bind(namespace, _run"



BASE_READER = 'tools/hia_bootstrap_source_history.py'
BEHAVIOR_READER = 'tools/hia_behavior_source_history.py'
BEHAVIOR_READER_PIN = {'bytes': 7856, 'sha256': 'b8118ce79cd80711e1d6a2e170fcdc5e99b9aa104eee38571ceed423e8c92b7a', 'git_blob': 'af8e08a6d4d14827090cab451d0814d1773a27f6'}
BEHAVIOR_FIXTURE = 'tests/fixtures/hia_behavior_input_history_v7.json'
BEHAVIOR_FIXTURE_PIN = {'bytes': 378805, 'sha256': '6215141499231dca05b9edf889d8113ea0745dbfe081d2f6db7c1224adbc215c', 'git_blob': '283cf68f9eae2e903b269dd2e0e2f56f17903e37'}
RELATED_INPUTS = ('examples/hia_bootstrap/carrier_cell_policy.hepta', 'examples/hia_bootstrap/carrier_image_policy.hepta', 'examples/hia_bootstrap/release_stage_carrier_policies.hiastd', 'hepta/hia_carrier_build_identity.py', 'hepta/hia_carrier_cell_abi.json', 'hepta/hia_carrier_image_abi.json', 'hepta/hia_carrier_policy_release.py', 'hepta/hia_cell_frame.py', 'hepta/hia_current_carrier_worker_bundle.py', 'hepta/hia_native_carrier_worker_bundle.py', 'hepta/hia_native_helpers.py', 'hepta/hia_native_image.py', 'hepta/hia_service_artifact_bridge.py', 'hepta/hia_service_artifact_native.py', 'hepta/hia_service_verification_native.py', 'hepta/native/carrier_cell_abi.c', 'hepta/native/carrier_cell_dispatch.inc', 'hepta/native/carrier_image_abi.c', 'hepta/native/carrier_image_dispatch.inc', 'hepta/native/native_carrier_build.py', 'tests/hia_carrier_policy_controls.py', 'tests/hia_current_carrier_controls.py', 'tests/hia_current_carrier_verification_controls.py', 'tools/capture_hia_current_carrier_bundle.py', 'tools/capture_hia_native_carrier_bundle.py', 'tools/generate_hia_carrier_cell_policy.py', 'tools/generate_hia_carrier_image_policy.py', 'tools/generate_hia_carrier_policy_release.py')
SCHEMA = 'hepta.hia.bootstrap-carrier-service-predecessor.v1'
SCOPE = 'EXPLICIT_PREDECESSOR_446_PORT_9_METHOD_DOMAIN'
_EXECUTED_PATH = Path(__file__).resolve()
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()


def identity(raw):
    if type(raw) is not bytes:
        raise ValueError('carrier source must be complete immutable bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


# A discovery source is a distinct whole-file successor.  Its complete byte
# inverse is data for the fixed v7 reader; it grants no current qualification.
DISCOVERY_SERVICE_RELATION = {'schema': 'hepta.hia.discovery-service-source-predecessor.v1',
 'source': 'hepta/hia_agent_service.py',
 'prior_commit': '7694a7785a3187bf636c94af7381bad027acc297',
 'prior': {'bytes': 274230,
           'sha256': '7351b80e8f8d46c6cf1988a56b5eb0d2acb5c31727e3d5e63bf5b6355d1e4525',
           'git_blob': '7807e795622088206d1e59e7a1569b2b180f01a9'},
 'current': {'bytes': 279238,
             'sha256': 'c19f838309e66a093f34ed28e6559d29b6bb78c4d1b79bbdb09c62d31b087dbb',
             'git_blob': '17fa905610e439f7216a398419406ed9102c81b7'},
 'record': {'old_bytes': 274230,
            'old_sha256': '7351b80e8f8d46c6cf1988a56b5eb0d2acb5c31727e3d5e63bf5b6355d1e4525',
            'new_bytes': 279238,
            'new_sha256': 'c19f838309e66a093f34ed28e6559d29b6bb78c4d1b79bbdb09c62d31b087dbb',
            'hunks': [{'old_offset': 18386,
                       'new_offset': 18386,
                       'old_hex': '202020202020202022636f6c645f7374617274223a205b227265616420617373656d626c795f6772616d6d61722f636f72655f6c616e677561676520616e6420616e206578616374206f70636f646520636174616c6f67222c0a',
                       'new_hex': '202020202020202022636f6c645f7374617274223a205b227265616420746f6f6c5f636174616c6f6720666f7220636f6d706c65746520696e707574536368656d612f6f7574707574536368656d613b20697473206578616374206279746573206861736820746f20636174616c6f675f736861323536222c0a202020202020202020202020227265616420766572696669636174696f6e5f6578616d706c657320666f722072657175657374207368617065733b207265706c61636520657665727920756e697373756564206578616d706c65207265666572656e636520776974682074686520696e646963617465642061637475616c20726573756c74222c0a202020202020202020202020227265616420617373656d626c795f6772616d6d61722f636f72655f6c616e677561676520616e6420616e206578616374206f70636f646520636174616c6f67222c0a'},
                      {'old_offset': 19447,
                       'new_offset': 19694,
                       'old_hex': '',
                       'new_hex': '0a0a646566205f766572696669636174696f6e5f6578616d706c65735f646f63756d656e7428636174616c6f675f7368613235362c2070726f66696c65732c20746f6f6c5f636174616c6f67293a0a20202020222222417574686f72207265717565737420646174613b2073656c65637465642072756e74696d6520646973636f766572792072656e64657273207468697320696e204849412e2222220a20202020646566206172746966616374286e616d65293a0a202020202020202072657475726e207b226964223a2022756e6973737565642d6578616d706c652d22202b206e616d652c2022736861323536223a20223022202a2036342c0a2020202020202020202020202020202022757269223a20226869613a2f2f6172746966616374732f756e6973737565642d6578616d706c652d22202b206e616d657d0a0a20202020636f6d6d6f6e203d207b22636174616c6f675f736861323536223a20636174616c6f675f7368613235362c0a202020202020202022636f6e74657874223a207b226964223a2022756e6973737565642d6578616d706c652d636f6e74657874222c2022736861323536223a20223022202a2036347d2c0a20202020202020202263616e646964617465223a206172746966616374282263616e64696461746522292c2022626173655f70726f6772616d223a204e6f6e652c0a20202020202020202276616c69646174696f6e5f70726f66696c65223a2070726f66696c65735b2276616c69646174696f6e225d7d0a2020202062696e64696e6773203d207b222f726571756573745f6b6579223a20226120756e69717565206b657920666f72207468697320726571756573743b2072657461696e20697420666f722061636365707465642f756e6b6e6f776e207265636f76657279222c0a2020202020202020222f636f6e74657874223a20226869615f636f6e746578742e726573756c742e636f6e74657874222c0a2020202020202020222f63616e646964617465223a20226869615f63616e6469646174652e726573756c742e63616e64696461746520666f72207468652063616e646964617465206265696e6720636865636b6564227d0a202020206578616d706c6573203d207b0a20202020202020202263616e6f6e6963616c5f6c6f776572696e67223a207b0a20202020202020202020202022617267756d656e7473223a207b2a2a636f6d6d6f6e2c2022726571756573745f6b6579223a20227265706c6163652d6578616d706c652d63616e6f6e6963616c2d726571756573742d6b6579222c0a20202020202020202020202020202020227375626a656374223a207b226b696e64223a202263616e6f6e6963616c5f6c6f776572696e67222c20226261636b656e645f70726f66696c65223a2070726f66696c65735b226261636b656e64225d2c0a20202020202020202020202020202020202020202020202020202020226c6f776572696e675f70726f66696c65223a2070726f66696c65735b226c6f776572696e67225d7d2c0a2020202020202020202020202020202022636c61696d73223a205b22636f72655f61646d697373696f6e222c20226c6f776572696e675f726566696e656d656e74225d7d2c0a2020202020202020202020202262696e64696e6773223a20646963742862696e64696e6773292c0a2020202020202020202020202273636f7065223a2022412076616c696420726571756573742073686170653b2063616e6f6e6963616c2077686f6c652d436f7265206c6f776572696e6720726566696e656d656e7420697320756e737570706f7274656420696e207468652063757272656e742076616c69646174696f6e2070726f66696c652e227d2c0a202020202020202022636f72655f6571756976616c656e6365223a207b0a20202020202020202020202022617267756d656e7473223a207b2a2a636f6d6d6f6e2c2022726571756573745f6b6579223a20227265706c6163652d6578616d706c652d6571756976616c656e63652d726571756573742d6b6579222c0a2020202020202020202020202020202022626173655f70726f6772616d223a2061727469666163742822626173656c696e6522292c20227375626a656374223a207b226b696e64223a2022636f7265227d2c0a2020202020202020202020202020202022636c61696d73223a205b22636f72655f61646d697373696f6e222c20226265686176696f725f6571756976616c656e6365225d7d2c0a2020202020202020202020202262696e64696e6773223a207b2a2a62696e64696e67732c20222f626173655f70726f6772616d223a20226869615f63616e6469646174652e726573756c742e63616e64696461746520666f722074686520626173656c696e65227d2c0a2020202020202020202020202273636f7065223a20224265686176696f72206571756976616c656e636520726571756972657320746865206578616374206e6f6e2d6e756c6c20626173656c696e653b20436f72652061646d697373696f6e20616c6f6e6520646f6573206e6f742070726f7665206571756976616c656e63652e227d2c0a202020202020202022656d69747465645f6e6174697665223a207b0a20202020202020202020202022617267756d656e7473223a207b2a2a636f6d6d6f6e2c2022726571756573745f6b6579223a20227265706c6163652d6578616d706c652d6e61746976652d726571756573742d6b6579222c0a20202020202020202020202020202020227375626a656374223a207b226b696e64223a20226e61746976655f6172746966616374222c20226261636b656e645f70726f66696c65223a2070726f66696c65735b226261636b656e64225d2c0a20202020202020202020202020202020202020202020202020202020226e61746976655f6172746966616374223a20617274696661637428226e617469766522292c20226275696c645f72656365697074223a20617274696661637428226275696c642d7265636569707422297d2c0a2020202020202020202020202020202022636c61696d73223a205b22656e636f64696e675f636865636b222c20226c6f776572696e675f726566696e656d656e74225d7d2c0a2020202020202020202020202262696e64696e6773223a207b2a2a62696e64696e67732c20222f7375626a6563742f6e61746976655f6172746966616374223a20226869615f656d69742e726573756c742e6e61746976655f6172746966616374222c0a20202020202020202020202020202020222f7375626a6563742f6275696c645f72656365697074223a20226869615f656d69742e726573756c742e6275696c645f726563656970742066726f6d20746861742073616d652063616e6469646174652f636f6e74657874206275696c64227d2c0a2020202020202020202020202273636f7065223a2022456e636f64696e6720726564657269766174696f6e20616e6420696e646570656e64656e74206e617469766520726566696e656d656e74206172652064697374696e637420636865636b733b20746865206c61747465722072657175697265732074686520646973636f7665726564207368617265642d6f6e6c79205361666520436f72652070726f66696c652e227d2c0a202020207d0a2020202072657475726e207b22736368656d61223a202268657074612e6869612e6167656e742e766572696669636174696f6e2d726571756573742d6578616d706c65732e7631222c2022746f6f6c223a20226869615f766572696679222c0a202020202020202022696e7075745f736368656d615f7265736f75726365223a20746f6f6c5f636174616c6f672c0a2020202020202020226578616d706c655f7265666572656e6365735f697373756564223a2046616c73652c2022657865637574696f6e5f617574686f726974795f6772616e746564223a2046616c73652c0a202020202020202022696e737472756374696f6e73223a202254686573652061726520736368656d612d76616c696420726571756573742074656d706c617465732c206e6f742069737375656420636f6e746578742f6172746966616374207265666572656e636573206f722070726f6f6620726573756c74732e205265706c616365206576657279204a534f4e2d706f696e7465722062696e64696e6720776974682074686520636f6d706c6574652061637475616c2076616c75652e2056616c696461746520776974682074686520646973636f766572656420746f6f6c5f636174616c6f673b206e65766572207765616b656e206f6e654f662f616c6c4f66206f7220696e66657220616e20657865637574696f6e207065726d697373696f6e2066726f6d20736368656d612076616c69646974792e222c0a2020202020202020226578616d706c6573223a206578616d706c65737d0a'},
                      {'old_offset': 22869,
                       'new_offset': 26353,
                       'old_hex': '202020202020202073656c662e7265736f7572636573203d207b22736368656d615f7265676973747279223a2073656c662e73746f72652e7075742872656769737472795f62797465732c2022646973636f7665727922297d0a',
                       'new_hex': '202020202020202023204b6565702074686520657861637420696e7374616c6c656420776972652062797465732c20696e636c7564696e6720666f726d617474696e672e205468652066756c6c0a20202020202020202320636174616c6f67206973206c6172676572207468616e20612072656164207061676520616e64206d757374206e6f7420626520726573657269616c697a65642e0a2020202020202020636174616c6f675f6279746573203d205f6167656e745f7265736f757263655f706174682822646f63732f4849415f4147454e545f4e41544956455f544f4f4c5f434154414c4f472e6a736f6e22292e726561645f627974657328290a20202020202020206966205f6275696c645f696e7075745f64696765737428636174616c6f675f62797465732920213d2073656c662e636174616c6f675f7368613235363a0a20202020202020202020202072656a6563742822455f4849415f434154414c4f475f5354414c45222c2022746f6f6c20636174616c6f67206368616e676564206265666f726520646973636f76657279207075626c69636174696f6e22290a202020202020202073656c662e7265736f7572636573203d207b22736368656d615f7265676973747279223a2073656c662e73746f72652e7075742872656769737472795f62797465732c2022646973636f7665727922292c0a202020202020202020202020202020202020202020202020202022746f6f6c5f636174616c6f67223a2073656c662e73746f72652e70757428636174616c6f675f62797465732c2022646973636f7665727922297d0a'},
                      {'old_offset': 24554,
                       'new_offset': 28543,
                       'old_hex': '',
                       'new_hex': '202020202020202069662073656c65637465643a0a202020202020202020202020766572696669636174696f6e5f6578616d706c6573203d20646973636f766572792e766572696669636174696f6e5f6578616d706c6573280a2020202020202020202020202020202073656c662e636174616c6f675f7368613235362c2073656c662e70726f66696c65732c2073656c662e7265736f75726365735b22746f6f6c5f636174616c6f67225d290a2020202020202020656c73653a0a202020202020202020202020766572696669636174696f6e5f6578616d706c6573203d2077697265285f766572696669636174696f6e5f6578616d706c65735f646f63756d656e74280a2020202020202020202020202020202073656c662e636174616c6f675f7368613235362c2073656c662e70726f66696c65732c2073656c662e7265736f75726365735b22746f6f6c5f636174616c6f67225d29290a2020202020202020666f72206578616d706c6520696e206465636f64655f6461746128766572696669636174696f6e5f6578616d706c6573295b226578616d706c6573225d2e76616c75657328293a0a20202020202020202020202073656c662e5f76616c69646174655f746f6f6c5f617267756d656e747328226869615f766572696679222c206578616d706c655b22617267756d656e7473225d290a202020202020202073656c662e7265736f75726365735b22766572696669636174696f6e5f6578616d706c6573225d203d2073656c662e73746f72652e70757428766572696669636174696f6e5f6578616d706c65732c2022646973636f7665727922290a'},
                      {'old_offset': 48630,
                       'new_offset': 53225,
                       'old_hex': '',
                       'new_hex': '202020202020202023205468652072657461696e656420626f6f7473747261702070726f66696c6520686173206e65697468657220646973636f7665727920657874656e73696f6e2e0a20202020202020202320496620656974686572207265666572656e63652069732070726573656e742c20726571756972652074686520636f6d706c65746520706169722e0a2020202020202020657874656e646564203d2022746f6f6c5f636174616c6f672220696e2073656c662e7265736f7572636573206f722022766572696669636174696f6e5f6578616d706c65732220696e2073656c662e7265736f75726365730a'},
                      {'old_offset': 48652,
                       'new_offset': 53487,
                       'old_hex': '202020202020202020202020226d616e6966657374223a205b73656c662e6d616e69666573745d2c0a',
                       'new_hex': '202020202020202020202020226d616e6966657374223a205b73656c662e6d616e69666573745d202b20285b73656c662e7265736f75726365735b22746f6f6c5f636174616c6f67225d5d20696620657874656e64656420656c7365205b5d292c0a'},
                      {'old_offset': 49355,
                       'new_offset': 54247,
                       'old_hex': '202020202020202020202020226578616d706c6573223a205b73656c662e7265736f75726365735b226578616d706c6573225d5d2c2022646961676e6f7374696373223a205b73656c662e7265736f75726365735b22646961676e6f7374696373225d5d2c0a',
                       'new_hex': '202020202020202020202020226578616d706c6573223a205b73656c662e7265736f75726365735b226578616d706c6573225d5d202b20285b73656c662e7265736f75726365735b22766572696669636174696f6e5f6578616d706c6573225d5d20696620657874656e64656420656c7365205b5d292c2022646961676e6f7374696373223a205b73656c662e7265736f75726365735b22646961676e6f7374696373225d5d2c0a'},
                      {'old_offset': 270896,
                       'new_offset': 275854,
                       'old_hex': '2020202061646170746572203d205f534552564943455f424f4f5453545241505f4c4f41444552282768657074612e6869615f736572766963655f626f6f7473747261705f6e617469766527290a',
                       'new_hex': '2020202061646170746572203d205f534552564943455f424f4f5453545241505f4c4f41444552282768657074612e6869615f736572766963655f626f6f7473747261705f646973636f766572795f6e617469766527290a'},
                      {'old_offset': 271675,
                       'new_offset': 276643,
                       'old_hex': '2020202061646170746572203d205f534552564943455f424f4f5453545241505f4c4f41444552282768657074612e6869615f736572766963655f626f6f7473747261705f6e617469766527290a',
                       'new_hex': '2020202061646170746572203d205f534552564943455f424f4f5453545241505f4c4f41444552282768657074612e6869615f736572766963655f626f6f7473747261705f646973636f766572795f6e617469766527290a'},
                      {'old_offset': 272375,
                       'new_offset': 277353,
                       'old_hex': '2020202061646170746572203d205f534552564943455f424f4f5453545241505f4c4f41444552282768657074612e6869615f736572766963655f626f6f7473747261705f6e617469766527290a',
                       'new_hex': '2020202061646170746572203d205f534552564943455f424f4f5453545241505f4c4f41444552282768657074612e6869615f736572766963655f626f6f7473747261705f646973636f766572795f6e617469766527290a'},
                      {'old_offset': 273231,
                       'new_offset': 278219,
                       'old_hex': '2020202061646170746572203d205f534552564943455f424f4f5453545241505f4c4f41444552282768657074612e6869615f736572766963655f626f6f7473747261705f6e617469766527290a',
                       'new_hex': '2020202061646170746572203d205f534552564943455f424f4f5453545241505f4c4f41444552282768657074612e6869615f736572766963655f626f6f7473747261705f646973636f766572795f6e617469766527290a'},
                      {'old_offset': 273923,
                       'new_offset': 278921,
                       'old_hex': '2020202061646170746572203d205f534552564943455f424f4f5453545241505f4c4f41444552282768657074612e6869615f736572766963655f626f6f7473747261705f6e617469766527290a',
                       'new_hex': '2020202061646170746572203d205f534552564943455f424f4f5453545241505f4c4f41444552282768657074612e6869615f736572766963655f626f6f7473747261705f646973636f766572795f6e617469766527290a'}]},
 'qualification_granted': False}


def discovery_service_predecessor(raw):
    """Restore every byte of the 7694 service and independently replay it."""
    row = DISCOVERY_SERVICE_RELATION
    if (set(row) != {'schema', 'source', 'prior_commit', 'prior', 'current',
                    'record', 'qualification_granted'}
            or row['schema'] != 'hepta.hia.discovery-service-source-predecessor.v1'
            or row['source'] != 'hepta/hia_agent_service.py'
            or row['prior_commit'] != '7694a7785a3187bf636c94af7381bad027acc297'
            or row['qualification_granted'] is not False
            or identity(raw) != row['current']):
        raise ValueError('discovery complete service source relation differs')
    restored = _record(raw, row['record'])
    if identity(restored) != row['prior']:
        raise ValueError('discovery service inverse did not restore complete 7694 source')
    return restored


def runtime_predecessor(raw):
    """Restore the complete v7 runtime without executing either runtime."""
    actual = identity(raw)
    if actual == RUNTIME_PRIOR:
        return raw
    if actual != RUNTIME_CURRENT or raw.count(_RUNTIME_NEW) != 1:
        raise ValueError('unreviewed runtime opcode whole source')
    restored = raw.replace(_RUNTIME_NEW, _RUNTIME_OLD, 1)
    if (identity(restored) != RUNTIME_PRIOR
            or restored.count(_RUNTIME_OLD) != 1
            or restored.replace(_RUNTIME_OLD, _RUNTIME_NEW, 1) != raw):
        raise ValueError('runtime whole-source inverse or forward replay differs')
    return restored


def preparation_predecessor(raw):
    """Restore every byte of the fixed v7 preparation through one exact span."""
    actual = identity(raw)
    if actual == PREPARATION_PRIOR:
        return raw
    if actual != PREPARATION_CURRENT or raw.count(_PREPARATION_NEW) != 1:
        raise ValueError('unreviewed behavior preparation whole source')
    restored = raw.replace(_PREPARATION_NEW, _PREPARATION_OLD, 1)
    if (identity(restored) != PREPARATION_PRIOR
            or restored.count(_PREPARATION_OLD) != 1
            or restored.replace(_PREPARATION_OLD, _PREPARATION_NEW, 1) != raw):
        raise ValueError('preparation whole-source inverse or forward replay differs')
    return restored


def _pairs(items):
    value = {}
    for key, item in items:
        if key in value:
            raise ValueError('duplicate carrier history field')
        value[key] = item
    return value


def _name(name):
    if (type(name) is not str or not name or name.startswith('/')
            or Path(name).as_posix() != name
            or any(part in ('', '.', '..') for part in name.split('/'))):
        raise ValueError('carrier history path is not a confined canonical file')
    return name


def _stamp(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns)


def _read(root, name, take, captures):
    path = root / _name(name)
    current = path
    while current != root:
        if stat.S_ISLNK(current.lstat().st_mode):
            raise ValueError('carrier history input uses a symlink')
        current = current.parent
    before = path.stat()
    if not stat.S_ISREG(before.st_mode):
        raise ValueError('carrier history input is not a regular file')
    raw = take(path)
    if type(raw) is not bytes or path.read_bytes() != raw:
        raise ValueError('carrier capture differs from actual physical bytes: ' + name)
    after = path.stat()
    if _stamp(before) != _stamp(after):
        raise ValueError('carrier physical input changed during capture: ' + name)
    row = (raw, stat.S_IMODE(after.st_mode))
    if captures.setdefault(name, row) != row:
        raise ValueError('carrier physical input changed between captures: ' + name)
    return raw


def _loaded_reader(captures):
    if (not stat.S_ISREG(_EXECUTED_PATH.lstat().st_mode)
            or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE
            or captures[SELF][0] != _EXECUTED_SOURCE):
        raise ValueError('carrier predecessor reader changed after import')
    from tools import hia_behavior_source_history as behavior
    raw = captures[BEHAVIOR_READER][0]
    if (identity(raw) != BEHAVIOR_READER_PIN
            or behavior.SELF != BEHAVIOR_READER
            or behavior.FIXTURE != BEHAVIOR_FIXTURE
            or behavior._IMPORTED_SELF != raw
            or not stat.S_ISREG(Path(behavior.__file__).lstat().st_mode)
            or Path(behavior.__file__).read_bytes() != raw):
        raise ValueError('carrier predecessor did not execute the fixed v7 reader')
    return behavior


def _hex(value):
    if type(value) is not str or len(value) % 2 or value != value.lower():
        raise ValueError('Bootstrap source splice is not canonical hexadecimal')
    try:
        raw = bytes.fromhex(value)
    except ValueError as error:
        raise ValueError('Bootstrap source splice is not hexadecimal') from error
    if raw.hex() != value:
        raise ValueError('Bootstrap source splice is not canonical hexadecimal')
    return raw

def _record(raw, record):
    if (type(record) is not dict
            or set(record) != {'old_bytes', 'new_bytes', 'old_sha256', 'new_sha256', 'hunks'}
            or type(record['old_bytes']) is not int or record['old_bytes'] <= 0
            or type(record['new_bytes']) is not int or record['new_bytes'] != len(raw)
            or sha256(raw).hexdigest() != record['new_sha256']
            or type(record['hunks']) is not list or not record['hunks']):
        raise ValueError('Bootstrap complete source layer differs')
    pieces = []
    old_at = new_at = 0
    decoded = []
    for hunk in record['hunks']:
        if (type(hunk) is not dict or set(hunk) != {'old_offset', 'new_offset', 'old_hex', 'new_hex'}
                or type(hunk['old_offset']) is not int or type(hunk['new_offset']) is not int
                or hunk['old_offset'] < old_at or hunk['new_offset'] < new_at):
            raise ValueError('Bootstrap source layer coordinates differ')
        old, new = _hex(hunk['old_hex']), _hex(hunk['new_hex'])
        gap = hunk['new_offset'] - new_at
        if (old == new or hunk['old_offset'] != old_at + gap
                or hunk['new_offset'] + len(new) > len(raw)
                or raw[hunk['new_offset']:hunk['new_offset'] + len(new)] != new):
            raise ValueError('Bootstrap source splice differs from physical bytes')
        pieces.extend((raw[new_at:hunk['new_offset']], old))
        new_at, old_at = hunk['new_offset'] + len(new), hunk['old_offset'] + len(old)
        decoded.append((hunk['old_offset'], old, new))
    pieces.append(raw[new_at:])
    restored = b''.join(pieces)
    if (len(restored) != record['old_bytes']
            or sha256(restored).hexdigest() != record['old_sha256']):
        raise ValueError('Bootstrap complete predecessor digest differs')
    parts, at = [], 0
    for offset, old, new in decoded:
        if restored[offset:offset + len(old)] != old:
            raise ValueError('Bootstrap source forward predecessor differs')
        parts.extend((restored[at:offset], new))
        at = offset + len(old)
    if b''.join((*parts, restored[at:])) != raw:
        raise ValueError('Bootstrap complete current forward replay differs')
    return restored



def _pins(rows):
    return {name: {**identity(raw), 'mode': mode}
            for name, (raw, mode) in sorted(rows.items())}


def _verify_current(root, take, captures, initial):
    if captures != initial:
        raise ValueError('carrier predecessor actual capture inventory changed')
    _loaded_reader(captures)
    for name, row in tuple(initial.items()):
        _read(root, name, take, captures)
        if captures[name] != row:
            raise ValueError('carrier predecessor actual source changed')
    _loaded_reader(captures)


class _History(dict):
    def __init__(self, root, take, captures, view, entries, preparation):
        super().__init__(root=root, take=take, captures=captures, view=view,
                         scope=SCOPE, entries=tuple(entries), preparation=preparation)
        self._root = root
        self._take = take
        self._initial = dict(captures)
        self._view = dict(view)
        self._entries = tuple(entries)
        self._preparation = json.dumps(preparation, sort_keys=True, separators=(',', ':'))
        def prior_take(path):
            path = Path(path)
            if not path.is_absolute():
                path = root / path
            name = _name(path.relative_to(root).as_posix())
            verify_unchanged(self)
            if name not in self._view:
                raise FileNotFoundError(str(path))
            return self._view[name]
        self['prior_take'] = prior_take
        self._prior_take = prior_take


def verify_unchanged(history):
    if (type(history) is not _History
            or set(history) != {'root', 'take', 'captures', 'view', 'scope',
                                'entries', 'preparation', 'prior_take'}
            or history['root'] != history._root
            or history['take'] is not history._take
            or history['prior_take'] is not history._prior_take
            or history['view'] != history._view
            or history['scope'] != SCOPE or history['entries'] != history._entries
            or json.dumps(history['preparation'], sort_keys=True, separators=(',', ':'))
               != history._preparation):
        raise ValueError('carrier predecessor physical and historical domains changed')
    _verify_current(history._root, history._take, history['captures'], history._initial)


def prepare(root, supplied=None, *, take=Path.read_bytes):
    root = Path(root).resolve()
    captures = {}
    for name in (SELF, FIXTURE, BASE_READER, BEHAVIOR_READER, BEHAVIOR_FIXTURE):
        _read(root, name, take, captures)
    behavior = _loaded_reader(captures)
    if identity(captures[FIXTURE][0]) != FIXTURE_PIN:
        raise ValueError('carrier immutable predecessor fixture differs')
    if identity(captures[BEHAVIOR_FIXTURE][0]) != BEHAVIOR_FIXTURE_PIN:
        raise ValueError('carrier fixed v7 fixture differs')
    relation = json.loads(captures[FIXTURE][0], object_pairs_hook=_pairs)
    if (type(relation) is not dict
            or set(relation) != {'schema', 'source', 'current', 'prior', 'record',
                'behavior_reader', 'behavior_fixture', 'additional_inputs',
                'provenance', 'qualification_granted'}
            or relation['schema'] != SCHEMA or relation['source'] != SOURCE
            or relation['current'] != CURRENT or relation['prior'] != PRIOR
            or relation['behavior_reader'] != BEHAVIOR_READER_PIN
            or relation['behavior_fixture'] != BEHAVIOR_FIXTURE_PIN
            or relation['additional_inputs'] != list(RELATED_INPUTS)
            or relation['qualification_granted'] is not False):
        raise ValueError('carrier whole-source relation domain differs')
    original = json.loads(captures[BEHAVIOR_FIXTURE][0], object_pairs_hook=_pairs)
    if (type(original) is not dict
            or set(original) != {'schema', 'scope', 'entries', 'stage_files'}
            or original['schema'] != 'hepta.hia.behavior-input-history.v1'
            or original['scope'] != SCOPE
            or type(original['stage_files']) is not list
            or len(original['stage_files']) != len(set(original['stage_files']))
            or not original['stage_files']
            or type(original['entries']) is not dict or len(original['entries']) != 12
            or set(original['entries']) - set(original['stage_files'])):
        raise ValueError('carrier fixed v7 complete inventory differs')
    for name in (*original['stage_files'], *RELATED_INPUTS):
        _read(root, name, take, captures)
    actual = captures[SOURCE][0]
    if identity(actual) != CURRENT:
        raise ValueError('unreviewed carrier verification whole source')
    prior = _record(actual, relation['record'])
    if identity(prior) != PRIOR:
        raise ValueError('carrier inverse did not restore the complete v7 source')
    if supplied is not None:
        if type(supplied) is not dict or set(supplied) - set(original['entries']):
            raise ValueError('carrier supplied source inventory differs')
        for name, raw in supplied.items():
            if type(raw) is not bytes or captures[name][0] != raw:
                raise ValueError('carrier supplied source differs from actual physical bytes')
    initial = dict(captures)
    _verify_current(root, take, captures, initial)
    prepared = {name: captures[name] for name in
                (*original['stage_files'], BEHAVIOR_READER, BEHAVIOR_FIXTURE)}
    prepared[SOURCE] = (prior, captures[SOURCE][1])
    discovery_source = DISCOVERY_SERVICE_RELATION['source']
    discovery_actual = captures[discovery_source][0]
    discovery = identity(discovery_actual) == DISCOVERY_SERVICE_RELATION['current']
    if discovery:
        prepared[discovery_source] = (
            discovery_service_predecessor(discovery_actual), captures[discovery_source][1])
    prepared[RUNTIME] = (runtime_predecessor(captures[RUNTIME][0]),
                         captures[RUNTIME][1])
    prepared[PREPARATION] = (preparation_predecessor(captures[PREPARATION][0]),
                             captures[PREPARATION][1])
    view = None
    inner = None
    with TemporaryDirectory(prefix='hia-bootstrap-carrier-v7-') as directory:
        stage = Path(directory).resolve()
        for name, (raw, mode) in prepared.items():
            path = stage / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as stream:
                stream.write(raw)
            path.chmod(mode)
        try:
            view, inner = behavior.prepare(stage)
            behavior.verify_unchanged(inner)
            if (inner['scope'] != SCOPE
                    or inner['entries'] != tuple(original['entries'])
                    or inner['captures'] != prepared):
                raise ValueError('carrier prepared v7 admission omitted a complete input')
            view = dict(view)
            preparation = {
                'schema': SCHEMA, 'source': SOURCE,
                'actual_source': dict(CURRENT), 'prepared_source': dict(PRIOR),
                'runtime_source_history': {
                    'source': RUNTIME,
                    'actual_source': identity(captures[RUNTIME][0]),
                    'prepared_source': identity(prepared[RUNTIME][0]),
                    'complete_inverse_verified': True,
                    'complete_forward_replay_verified': True,
                    'current_semantics_qualified': False,
                },
                'preparation_source_history': {
                    'source': PREPARATION,
                    'actual_source': identity(captures[PREPARATION][0]),
                    'prepared_source': identity(prepared[PREPARATION][0]),
                    'complete_inverse_verified': True,
                    'complete_forward_replay_verified': True,
                    'current_semantics_qualified': False,
                },
                'reader': {'path': SELF, **identity(captures[SELF][0])},
                'fixture': {'path': FIXTURE, **FIXTURE_PIN},
                'actual_physical': _pins(captures),
                'prepared_v7_physical': _pins(prepared),
                'complete_inverse_verified': True,
                'complete_forward_replay_verified': True,
                'complete_fixed_v7_group_admitted': True,
                'private_view_terminal_verified': True,
                'current_semantics_qualified': False,
                'whole_native_stack_qualified': False,
            }
            if discovery:
                preparation['discovery_service_source_history'] = {
                    'schema': DISCOVERY_SERVICE_RELATION['schema'],
                    'source': discovery_source,
                    'actual_source': identity(discovery_actual),
                    'prepared_source': identity(prepared[discovery_source][0]),
                    'actual_mode': captures[discovery_source][1],
                    'prepared_mode': prepared[discovery_source][1],
                    'complete_inverse_verified': True,
                    'complete_forward_replay_verified': True,
                    'qualification_granted': False,
                }
        finally:
            if inner is not None:
                behavior.verify_unchanged(inner)
            check = {}
            for name, (raw, mode) in prepared.items():
                got = _read(stage, name, Path.read_bytes, check)
                if got != raw or check[name][1] != mode:
                    raise ValueError('carrier prepared source view changed before closure')
            _verify_current(root, take, captures, initial)
    history = _History(root, take, captures, view, original['entries'], preparation)
    verify_unchanged(history)
    return view, history


def _verify_physical_view(root, expected):
    """After all supplied callbacks, read every complete physical input again."""
    captured = {}
    for name, (raw, mode) in expected.items():
        value = _read(root, name, Path.read_bytes, captured)
        if value != raw or captured[name][1] != mode:
            raise ValueError('carrier original entry physical source changed: ' + name)
    _loaded_reader(captured)


def _verify_original_view(root, expected):
    files, directories = set(), set()
    for path in root.rglob('*'):
        info = path.lstat()
        name = path.relative_to(root).as_posix()
        if stat.S_ISLNK(info.st_mode):
            raise ValueError('carrier original entry view acquired a symlink')
        if stat.S_ISREG(info.st_mode):
            if info.st_nlink != 1:
                raise ValueError('carrier original entry view acquired a hard link')
            files.add(name)
        elif stat.S_ISDIR(info.st_mode):
            directories.add(name)
        else:
            raise ValueError('carrier original entry view acquired a special file')
    wanted_directories = {parent.as_posix() for name in expected
                          for parent in Path(name).parents if parent != Path('.')}
    if files != set(expected) or directories != wanted_directories:
        raise ValueError('carrier original entry view inventory changed')
    captured = {}
    for name, (raw, mode) in expected.items():
        value = _read(root, name, Path.read_bytes, captured)
        if value != raw or captured[name][1] != mode:
            raise ValueError('carrier original entry view bytes or mode changed: ' + name)


@contextmanager
def original_view(root, destination, *, take=Path.read_bytes, native_tools=None):
    """Execute the unchanged original methods from this explicit carrier domain.

    A complete old v7 checkout retains its original preparation and reader. This
    entry admits only the physical carrier group; unknown groups never fall back.
    """
    root = Path(root).resolve(strict=True)
    destination = Path(destination).absolute()
    if (destination.exists() or destination.is_symlink()
            or destination.resolve().is_relative_to(root)):
        raise ValueError('carrier original entry needs a new view outside its source')
    view, history = prepare(root, take=take)
    physical = dict(history['captures'])
    expected = {name: (raw, physical[name][1]) for name, raw in view.items()}
    fixed_predecessor = dict(expected)
    support = None
    if native_tools is not None:
        from tools.hia_behavior_native_support import NativeSupport
        support = NativeSupport(root, view, physical, history, native_tools, take=take)
        expected = support.expected
    destination.mkdir(mode=0o700)
    for name, (raw, mode) in expected.items():
        path = destination / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(raw)
        path.chmod(mode)
    if support is not None:
        support.build_contract(destination)
    _verify_original_view(destination, expected)
    _verify_physical_view(root, physical)
    report = {'schema': 'hepta.hia.carrier-original-entry-preparation.v1',
              'scope': SCOPE, 'current_graph_qualified': False,
              'whole_native_stack_qualified': False,
              'physical_current_before': _pins(physical),
              'complete_predecessor': _pins(fixed_predecessor),
              'physical_predecessor_preparation': history['preparation']}
    if support is not None:
        report['native_support'] = support.report
    frozen = json.loads(json.dumps(report, sort_keys=True, separators=(',', ':')))
    try:
        yield destination, report, history
    finally:
        verify_unchanged(history)
        _verify_physical_view(root, physical)
        _verify_original_view(destination, expected)
        if any(report.get(name) != value for name, value in frozen.items()):
            raise ValueError('carrier original entry source proof or scope changed')
        if support is not None:
            support.finish()
        report['physical_current_after'] = _pins(physical)
        report['physical_and_projected_unchanged'] = True
