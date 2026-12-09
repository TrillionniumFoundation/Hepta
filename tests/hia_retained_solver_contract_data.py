"""Prepare exact historical contract and callers as private test data.

The repository capture remains current. Only a detached fixture mapping gets
the known predecessor; this helper executes no contract or product code and
does not change the retained Fixture's original acceptance rules.
"""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import os
import stat
import json

SOURCE = 'tests/hia_retained_solver_contract_data.py'
CONTRACT = 'hepta/hia_agent_contract.py'
PROOF = 'tests/test_hia_agent_native_proof_contract.py'
PROOF_RELATION = 'tools/hia_agent_proof_source_history.py'
PROOF_RELATION_PIN = (4000, '96cbd4f82fd93212e7dd726aaecb575c0390b4223b2a86e8cefc9b6ede5f92b7')
PROOF_CURRENT = (25975, 'b11263806603e5c3c28c14f2ff5a3633bdf18405444744cdac99d2c013936bcb')
PROOF_PRIOR = (24953, 'cb958dfdac9ae83b421a55c34109247dbda64af85171525969da55ad3a6d1f03')
TOOLS = 'tests/test_hia_agent_native_tools.py'
TOOLS_RELATION = 'tools/hia_agent_deadline_source_history.py'
TOOLS_RELATION_PIN = (13604, 'f2ba8868d80e0902842965eb0b1cf376f0253e460e223df80a22ae8f99637cf8')
TOOLS_CURRENT = (57234, 'fb115d1cd664cbecf0825591b487895b51ae7022e00d409fd5f5752a1c477769')
TOOLS_PRIOR = (47052, '9af14ac9dc15cafcd60be2c4e8690fafa778b41bc66c73379e9490ac67376fc2')
STORE_DELIVERY = 'tests/hia_store_delivery_successor.py'
STORE_DELIVERY_CURRENT = (23150, '344cd9261bd15a008dbfe9d3c7e2e772e5d6c748bbbc13a9827c5631b021ab62')
STORE_DELIVERY_PRIOR = (23058, '9369552a11e6a740af023fbdfa39826addc3c746197b93531aec165f4721a51b')
STORE_SERVICE_PRIOR = (
    b'    if (type(raw) is bytes and len(raw) == 274230\n'
    b"            and sha256(raw).hexdigest() == '7351b80e8f8d46c6cf1988a56b5eb0d2acb5c31727e3d5e63bf5b6355d1e4525'):\n")
STORE_SERVICE_CURRENT = (
    b'    if (type(raw) is bytes and (len(raw), sha256(raw).hexdigest()) in (\n'
    b"            (274230, '7351b80e8f8d46c6cf1988a56b5eb0d2acb5c31727e3d5e63bf5b6355d1e4525'),\n"
    b"            (279188, '9ad2c615288e3d40a1cccebb60f814eb37f58c0005ef175760e671a6fded15b8'))):\n")
INPUTS = (CONTRACT, PROOF_RELATION, PROOF, TOOLS_RELATION, TOOLS, SOURCE,
          'tests/hia_current_caller_input_profile.py',
          'tests/fixtures/hia_current_caller_input_profile_v1.json')
GATE_RELATION = 'tools/hia_additive_caller_gate_history.py'
GATE_FIXTURE = 'tests/fixtures/hia_additive_caller_gate_sources_v1.json'
GATE_RELATION_PIN = (8338, '8758ceaa089de80e8d4b04209e76536623faada21a03938bdf6dea1cc0fe6fda')
GATE_FIXTURE_PIN = (61611, 'b1662cf134bc0063b070b1ae1190be03239215efcde08232760c286a814d758d')
GATE_PRIOR = {
    'tools/qualify_hia_service_discovery_callers.py':
        (21093, 'cf1bb6aee879b4c4fc46ebca7941e0b6d06f2f4b7c776b7534aba19c73388c27'),
    'tools/qualify_hia_service_verification_callers.py':
        (20861, '682205868e539cd199523130a9027e442a57121386ec7ce7f2cb2c1b4cadd0c6'),
}
GATE_CURRENT = {
    'tools/qualify_hia_service_discovery_callers.py':
        (21993, 'e26e159c16d931613dfc49d8d7075f974769ed08aefb4dc71a2aaf1ddf37ea47'),
    'tools/qualify_hia_service_verification_callers.py':
        (21761, 'cf0522ea0fd87241f51fc0a3e2340a741ce479c37a4c3987e3e74fe0e90f067b'),
}
CURRENT = (36858, '1785cd075d914d9ed48ff24c7c15d68cb23fc772228989120474058e40e41166')
# ae414461 adds one explicit compiler input.  The retained solver endpoint
# remains immutable; this complete successor has its own inverse and replay.
AARCH64_CURRENT = (36917, 'fae36f9fa1c80cd7849721ba3992a3a5743fffc01ee33666681cb1b6588c4d13')
COMPILER_PRIOR = b"COMPILER_BUILD_FILES = ('examples/hia_bootstrap/core_json_cli_packer.hepta',)\n"
COMPILER_CURRENT = (b"COMPILER_BUILD_FILES = (\n"
                    b"    'examples/hia_bootstrap/core_json_cli_packer.hepta',\n"
                    b"    'examples/hia_bootstrap/selfhost_aarch64.hepta',\n"
                    b")\n")
PRIOR = (36698, '8fd46b95221c8890250127cd89fb24bbdf426eecfd9602a8bdf15dea99596a6a')
PRIOR_COMMIT = 'a6ad4c563dffce86214a018b77c0659040e76349'
OLD_DOC = b'    """Hash actual installed source bytes, never infer a clean Git commit."""\n'
NEW_DOC = b'    """Hash installed source and optional solver inputs, never infer a clean Git commit."""\n'
ANCHOR = b'    from .hia_native_helpers import native_helpers_identity\n'
ADDITION = (b'    from .hia_solver_environment import solver_installation_fingerprint\n'
            b'    entries["dependencies/z3-solver"] = solver_installation_fingerprint()\n')


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('historical contract requires complete immutable bytes')
    return len(raw), sha256(raw).hexdigest()


def _physical(path):
    path = Path(path).absolute()
    if '..' in path.parts:
        raise ValueError('historical fixture path is not normalized')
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
                or not 0 <= before.st_size <= 2 << 20):
            raise ValueError('historical fixture requires a bounded private regular file')
        with os.fdopen(leaf, 'rb') as stream:
            leaf = None
            raw = stream.read(before.st_size + 1)
            after = os.fstat(stream.fileno())
        fields = ('st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_size',
                  'st_mtime_ns', 'st_ctime_ns')
        if len(raw) != before.st_size or any(
                getattr(before, key) != getattr(after, key) for key in fields):
            raise ValueError('historical fixture changed during physical capture')
        return raw, stat.S_IMODE(before.st_mode)
    except OSError as error:
        raise ValueError('historical fixture physical input unavailable') from error
    finally:
        if leaf is not None:
            os.close(leaf)
        os.close(directory)


_OWN_PATH = Path(__file__).absolute()
_OWN_SOURCE = _physical(_OWN_PATH)
from tools import hia_agent_proof_source_history as _proof
from tools import hia_agent_deadline_source_history as _tools
_PROOF_PATH = Path(_proof.__file__).absolute()
_TOOLS_PATH = Path(_tools.__file__).absolute()


def solver_source_predecessor(raw):
    """Recover the exact pre-AArch64 solver source without changing its pin."""
    identity = pin(raw)
    if identity in (CURRENT, PRIOR):
        return raw
    if identity != AARCH64_CURRENT or raw.count(COMPILER_CURRENT) != 1:
        raise ValueError('historical contract complete current source differs')
    prior = raw.replace(COMPILER_CURRENT, COMPILER_PRIOR, 1)
    if (pin(prior) != CURRENT or prior.count(COMPILER_PRIOR) != 1
            or prior.replace(COMPILER_PRIOR, COMPILER_CURRENT, 1) != raw):
        raise ValueError('historical contract AArch64 complete inverse and replay differ')
    return prior


def store_delivery_predecessor(raw):
    """Reverse only the complete 5223c9a8 Store caller successor."""
    if pin(raw) == STORE_DELIVERY_PRIOR:
        return raw
    if pin(raw) != STORE_DELIVERY_CURRENT or raw.count(STORE_SERVICE_CURRENT) != 1:
        raise ValueError('historical Store delivery complete source differs')
    prior = raw.replace(STORE_SERVICE_CURRENT, STORE_SERVICE_PRIOR, 1)
    if (pin(prior) != STORE_DELIVERY_PRIOR or prior.count(STORE_SERVICE_PRIOR) != 1
            or prior.replace(STORE_SERVICE_PRIOR, STORE_SERVICE_CURRENT, 1) != raw):
        raise ValueError('historical Store delivery complete inverse and replay differ')
    return prior


def predecessor(raw, expected_prior):
    """Reverse both fixed edits and replay the whole file to the physical end."""
    if (type(expected_prior) is not dict
            or expected_prior != {'bytes': PRIOR[0], 'sha256': PRIOR[1]}):
        raise ValueError('historical contract original endpoint differs')
    physical = raw
    raw = solver_source_predecessor(raw)
    identity = pin(raw)
    if identity == PRIOR:
        return raw
    if identity != CURRENT:
        raise ValueError('historical contract complete current source differs')
    if raw.count(NEW_DOC) != 1 or raw.count(ADDITION) != 1 or raw.count(ANCHOR) != 1:
        raise ValueError('historical contract exact inverse differs')
    prior = raw.replace(NEW_DOC, OLD_DOC, 1).replace(ADDITION, b'', 1)
    if pin(prior) != PRIOR or prior.count(OLD_DOC) != 1 or prior.count(ANCHOR) != 1:
        raise ValueError('historical contract complete predecessor differs')
    replay = prior.replace(OLD_DOC, NEW_DOC, 1).replace(ANCHOR, ANCHOR + ADDITION, 1)
    if replay != raw:
        raise ValueError('historical contract complete forward replay differs')
    if pin(physical) == AARCH64_CURRENT and replay.replace(
            COMPILER_PRIOR, COMPILER_CURRENT, 1) != physical:
        raise ValueError('historical contract complete AArch64 forward replay differs')
    return prior


class _Stage:
    def __init__(self, root, captured, expected_prior, expected_proof, expected_tools, take):
        self.root = Path(root).absolute()
        if self.root != self.root.resolve(strict=True):
            raise ValueError('historical fixture root is redirected')
        if (type(captured) is not dict
                or any(name not in captured for name in (CONTRACT, PROOF, TOOLS))):
            raise ValueError('historical fixture lost its complete contract capture')
        self.original = captured
        self.original_snapshot = dict(captured)
        self.take = take
        self.physical = {}
        self.physical_identities = {}
        for name in INPUTS:
            self._retain_physical(name)
        if (self.physical[CONTRACT] != captured[CONTRACT]
                or self.physical[PROOF] != captured[PROOF]
                or self.physical[TOOLS] != captured[TOOLS]
                or self.physical[SOURCE] != _OWN_SOURCE
                or _physical(_OWN_PATH) != _OWN_SOURCE):
            raise ValueError('historical fixture is not bound to actual captured inputs')
        if (pin(self.physical[PROOF_RELATION][0]) != PROOF_RELATION_PIN
                or _physical(_PROOF_PATH) != self.physical[PROOF_RELATION]):
            raise ValueError('historical fixture proof relation source differs')
        _proof.verify_executed_source(self.physical[PROOF_RELATION][0])
        if (pin(self.physical[TOOLS_RELATION][0]) != TOOLS_RELATION_PIN
                or _physical(_TOOLS_PATH) != self.physical[TOOLS_RELATION]):
            raise ValueError('historical fixture deadline relation source differs')
        _tools.verify_executed_source(self.physical[TOOLS_RELATION][0])
        prior = predecessor(self.physical[CONTRACT][0], expected_prior)
        if (type(expected_proof) is not dict
                or expected_proof != {'bytes': PROOF_PRIOR[0], 'sha256': PROOF_PRIOR[1]}):
            raise ValueError('historical fixture proof endpoint differs')
        proof_raw = self.physical[PROOF][0]
        if pin(proof_raw) == PROOF_CURRENT:
            proof_prior, proof_review = _proof.predecessor(proof_raw)
        elif pin(proof_raw) == PROOF_PRIOR:
            proof_prior = proof_raw
            proof_review = {'scope': 'EXACT_RETAINED_HISTORICAL_DATA',
                            'prior_projection_is_physical_source': False,
                            'current_product_execution_qualified': False}
        else:
            raise ValueError('historical fixture complete proof caller differs')
        if pin(proof_prior) != PROOF_PRIOR:
            raise ValueError('historical fixture proof inverse endpoint differs')
        if (type(expected_tools) is not dict
                or expected_tools != {'bytes': TOOLS_PRIOR[0], 'sha256': TOOLS_PRIOR[1]}):
            raise ValueError('historical fixture deadline endpoint differs')
        tools_raw = self.physical[TOOLS][0]
        if pin(tools_raw) == TOOLS_CURRENT:
            tools_prior, tools_review = _tools.predecessor(tools_raw)
        elif pin(tools_raw) == TOOLS_PRIOR:
            tools_prior = tools_raw
            tools_review = {'scope': 'EXACT_RETAINED_HISTORICAL_DATA',
                            'prior_projection_is_physical_source': False,
                            'current_product_execution_qualified': False}
        else:
            raise ValueError('historical fixture complete deadline caller differs')
        if pin(tools_prior) != TOOLS_PRIOR:
            raise ValueError('historical fixture deadline inverse endpoint differs')
        self.gate_state = self.gate_module = self.gate_path = None
        gate_prior, gate_review = self._gate_predecessors()
        store_prior, store_review = {}, None
        if STORE_DELIVERY in self.original:
            actual = self._read_gate(self.root / STORE_DELIVERY)
            store_prior[STORE_DELIVERY] = store_delivery_predecessor(actual)
            store_review = {
                'scope': 'EXACT_RETAINED_STORE_DELIVERY_DATA' if pin(actual) == STORE_DELIVERY_PRIOR
                         else 'PRIVATE_CURRENT_STORE_DELIVERY_PREDECESSOR_DATA',
                'physical_source': {'bytes': len(actual), 'sha256': pin(actual)[1]},
                'historical_source': {'bytes': STORE_DELIVERY_PRIOR[0], 'sha256': STORE_DELIVERY_PRIOR[1]},
                'complete_inverse_and_forward_replay_verified': True,
                'physical_capture_rewritten': False,
                'current_product_execution_qualified': False,
            }
        self.sources = dict(captured)
        self.sources[CONTRACT] = (prior, captured[CONTRACT][1])
        self.sources[PROOF] = (proof_prior, captured[PROOF][1])
        self.sources[TOOLS] = (tools_prior, captured[TOOLS][1])
        for name, raw in gate_prior.items():
            self.sources[name] = (raw, captured[name][1])
        for name, raw in store_prior.items():
            self.sources[name] = (raw, captured[name][1])
        self.sources_snapshot = dict(self.sources)
        self._report = {
            'schema': 'hepta.hia.retained-solver-contract-test-data.v1',
            'scope': 'PRIVATE_HISTORICAL_FIXTURE_DATA_ONLY',
            'repository_source': CONTRACT,
            'physical_current': {'bytes': len(self.physical[CONTRACT][0]),
                                 'sha256': pin(self.physical[CONTRACT][0])[1],
                                 'mode': self.physical[CONTRACT][1]},
            'historical_fixture': {'bytes': PRIOR[0], 'sha256': PRIOR[1],
                                   'mode': captured[CONTRACT][1]},
            'solver_source_comparison': {
                'bytes': len(solver_source_predecessor(self.physical[CONTRACT][0])),
                'sha256': pin(solver_source_predecessor(self.physical[CONTRACT][0]))[1],
                'aarch64_source_relation_verified': pin(self.physical[CONTRACT][0]) == AARCH64_CURRENT,
            },
            'prior_commit': PRIOR_COMMIT,
            'proof_caller': {'path': PROOF, 'physical_current': {
                'bytes': len(proof_raw), 'sha256': pin(proof_raw)[1]},
                'historical_fixture': dict(expected_proof), 'relation': proof_review,
                'relation_source': {'path': PROOF_RELATION,
                                   'bytes': PROOF_RELATION_PIN[0],
                                   'sha256': PROOF_RELATION_PIN[1]}},
            'deadline_caller': {'path': TOOLS, 'physical_current': {
                'bytes': len(tools_raw), 'sha256': pin(tools_raw)[1]},
                'historical_fixture': dict(expected_tools), 'relation': tools_review,
                'relation_source': {'path': TOOLS_RELATION,
                                   'bytes': TOOLS_RELATION_PIN[0],
                                   'sha256': TOOLS_RELATION_PIN[1]}},
            'additive_gate_source_data': gate_review,
            'store_delivery_source_data': store_review,
            'helper': {'path': SOURCE, 'bytes': len(_OWN_SOURCE[0]),
                       'sha256': pin(_OWN_SOURCE[0])[1], 'mode': _OWN_SOURCE[1]},
            'relation': ('EXACT_AARCH64_AND_SOLVER_INVERSE_AND_FORWARD' if
                         pin(self.physical[CONTRACT][0]) == AARCH64_CURRENT else
                         'EXACT_CURRENT_INVERSE_AND_FORWARD' if
                         pin(self.physical[CONTRACT][0]) == CURRENT else 'EXACT_RETAINED_DATA'),
            'physical_capture_rewritten': False,
            'historical_data_is_repository_source': False,
            'product_qualification_transferred': False,
            'whole_native_qualified': False,
        }
        self._scope = (self.root, self.take, id(self.original), id(self.sources), id(self.physical),
                       id(self.physical_identities))
        self._physical_snapshot = dict(self.physical)
        self._identity_snapshot = dict(self.physical_identities)
        self._gate_snapshot = self._gate_identity()
        self._report_snapshot = json.dumps(self._report, sort_keys=True)
        self.verify()

    def _retain_physical(self, name):
        path = self.root / name
        before = path.lstat()
        actual = _physical(path)
        after = path.lstat()
        identity = (before.st_dev, before.st_ino)
        if (identity != (after.st_dev, after.st_ino)
                or (name in self.physical_identities and self.physical_identities[name] != identity)):
            raise ValueError('historical fixture physical file identity changed')
        if name in self.physical and self.physical[name] != actual:
            raise ValueError('historical fixture terminal physical input differs')
        self.physical[name] = actual
        self.physical_identities[name] = identity
        return actual

    def _read_gate(self, path):
        path = Path(path).absolute()
        try:
            name = path.relative_to(self.root).as_posix()
        except ValueError as error:
            raise ValueError('historical gate input escaped its actual root') from error
        actual = self._retain_physical(name)
        if ((name in self.physical and self.physical[name] != actual)
                or (name in self.original and self.original[name] != actual)):
            raise ValueError('historical gate input differs from its actual capture')
        raw = self.take(path)
        if type(raw) is not bytes or raw != actual[0]:
            raise ValueError('historical gate callback differs from actual bytes')
        self.physical[name] = actual
        return raw

    def _gate_predecessors(self):
        selected = set(self.original).intersection(GATE_PRIOR)
        if not selected:
            return {}, None
        if selected != set(GATE_PRIOR):
            raise ValueError('historical gate data omitted its complete selected pair')
        physical = {name: self._read_gate(self.root / name) for name in sorted(selected)}
        observed = {name: pin(raw) for name, raw in physical.items()}
        if observed == GATE_PRIOR:
            return {}, {
                'scope': 'EXACT_RETAINED_GATE_PAIR_DATA',
                'physical_inputs': {name: {'bytes': row[0], 'sha256': row[1]}
                                    for name, row in observed.items()},
                'physical_capture_rewritten': False,
                'current_product_execution_qualified': False,
            }
        if observed != GATE_CURRENT:
            raise ValueError('historical gate data pair is mixed or unreviewed')
        reader = self._read_gate(self.root / GATE_RELATION)
        frozen = self._read_gate(self.root / GATE_FIXTURE)
        if pin(reader) != GATE_RELATION_PIN or pin(frozen) != GATE_FIXTURE_PIN:
            raise ValueError('historical gate complete source authority changed')
        from tools import hia_additive_caller_gate_history as gates
        loaded_path = Path(gates.__file__).absolute()
        if (_physical(loaded_path) != self.physical[GATE_RELATION]
                or gates.SELF != GATE_RELATION or gates.FIXTURE != GATE_FIXTURE
                or len(gates.SOURCES) != 13):
            raise ValueError('historical gate relation loaded another complete source')
        gates.verify_executed_source(reader)
        from tests.hia_current_caller_input_profile import prepare_gate
        prior, state = prepare_gate(self.root, selected, take=self._read_gate)
        if (state is None or {name: pin(raw) for name, raw in prior.items()} != GATE_PRIOR
                or set(state['review']['complete_physical_sources']) != set(gates.SOURCES)):
            raise ValueError('historical gate complete inverse endpoint differs')
        self.gate_state, self.gate_module, self.gate_path = state, gates, loaded_path
        return prior, {
            'scope': 'PRIVATE_CURRENT_GATE_PAIR_WITH_COMPLETE_THIRTEEN_SOURCE_RELATION',
            'complete_source_relation': json.loads(json.dumps(state['review'])),
            'selected_physical_sources': {name: {'bytes': row[0], 'sha256': row[1]}
                                          for name, row in observed.items()},
            'selected_historical_sources': {name: {'bytes': row[0], 'sha256': row[1]}
                                            for name, row in GATE_PRIOR.items()},
            'physical_capture_rewritten': False,
            'current_product_execution_qualified': False,
        }

    def _gate_identity(self):
        if self.gate_state is None:
            if self.gate_module is not None or self.gate_path is not None:
                raise ValueError('historical gate source state changed')
            return None
        state = self.gate_state
        if (type(state) is not dict or set(state) != {
                'capture', 'prior_take', 'review', '_review', '_prior', 'prior_sources'}
                or self.gate_module is None
                or type(state['capture']) is not self.gate_module._Capture):
            raise ValueError('historical gate source state changed')
        capture = state['capture']
        return (id(state), id(capture), capture.root, capture.take,
                tuple(sorted(capture.saved.items())), state['prior_take'],
                json.dumps(state['review'], sort_keys=True), state['_review'],
                tuple(sorted(state['_prior'].items())),
                tuple(sorted(state['prior_sources'].items())),
                id(self.gate_module), self.gate_path, self.gate_module.__file__)

    @property
    def report(self):
        import copy
        return copy.deepcopy(self._report)

    def _state(self):
        if ((self.root, self.take, id(self.original), id(self.sources), id(self.physical),
             id(self.physical_identities)) != self._scope
                or self.original != self.original_snapshot or self.sources != self.sources_snapshot
                or self.physical != self._physical_snapshot
                or self.physical_identities != self._identity_snapshot
                or self._gate_identity() != self._gate_snapshot
                or json.dumps(self._report, sort_keys=True) != self._report_snapshot):
            raise ValueError('historical fixture captured or detached data map changed')

    def verify(self):
        self._state()
        # Complete callbacks first, then reread physical inputs without callbacks.
        for name, (raw, _) in self.physical.items():
            if self.take(self.root / name) != raw:
                raise ValueError('historical fixture terminal callback differs')
        self._state()
        if self.gate_state is not None:
            self.gate_module.verify_executed_source(self.physical[GATE_RELATION][0])
            self.gate_module.verify_unchanged(self.gate_state)
            self._state()
        for name, expected in self.physical.items():
            if _physical(self.root / name) != expected:
                raise ValueError('historical fixture terminal physical input differs')
            info = (self.root / name).lstat()
            if (info.st_dev, info.st_ino) != self.physical_identities[name]:
                raise ValueError('historical fixture terminal physical file identity differs')
        if _physical(_OWN_PATH) != _OWN_SOURCE:
            raise ValueError('historical fixture executing helper changed')
        if _physical(_PROOF_PATH) != self.physical[PROOF_RELATION]:
            raise ValueError('historical fixture executing proof relation changed')
        _proof.verify_executed_source(self.physical[PROOF_RELATION][0])
        if _physical(_TOOLS_PATH) != self.physical[TOOLS_RELATION]:
            raise ValueError('historical fixture executing deadline relation changed')
        _tools.verify_executed_source(self.physical[TOOLS_RELATION][0])
        if self.gate_state is not None:
            if _physical(self.gate_path) != self.physical[GATE_RELATION]:
                raise ValueError('historical fixture executing gate relation changed')
            self.gate_module.verify_executed_source(self.physical[GATE_RELATION][0])
        self._state()


@contextmanager
def prepare(root, captured, *, expected_prior, expected_proof, expected_tools, take=Path.read_bytes):
    state = _Stage(root, captured, expected_prior, expected_proof, expected_tools, take)
    try:
        yield state
    finally:
        state.verify()
