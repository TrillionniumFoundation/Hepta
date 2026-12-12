"""Whole mainline-repair preimages for explicitly historical source controls.

Actual descriptors always describe the current files. The three separately
named byte buffers are only inputs to retained package/source readers; they
are not a native contract, a loaded-code identity, or release qualification.
"""
from __future__ import annotations

from hashlib import sha256
import gzip
import json
from pathlib import Path

from tests import hia_current_caller_input_profile as custody
from tools import hia_audit_package_successor as source_splices

ROOT = Path(__file__).absolute().parents[1]
SELF = "tools/hia_native_mainline_audit_source_history.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
CUSTODY = "tests/hia_current_caller_input_profile.py"
CUSTODY_PIN = {"bytes": 18509, "sha256": "79f735987294b5c1fb4a6d13779dbe7480dc76c198c58f70070e183143eb9d24"}
CUSTODY_HISTORY = "tests/fixtures/hia_native_final_component_package_history_v1.json.gz"
CUSTODY_HISTORY_PIN = {"bytes": 3207486, "sha256": "e2f7ec41f8f72e5c33e3da5e52ff8d3572ca9b2b73fd34deff35d682a013a57c"}
CUSTODY_ENGINE = "tools/hia_audit_package_successor.py"
CUSTODY_ENGINE_PIN = {"bytes": 5844, "sha256": "cd19dc5736b603b41093559480c995b0a362b1ead1f5882f37b9e431572cec10"}
BASE_COMMIT = "6727d9d655e8465c165568669fd1ea4976cdf773"

# Each splice retains both complete byte spans and both offsets. Whole-file
# identities below bind every byte outside those spans as well.
RELATIONS = {'hepta/hia_program_selfhost.py': {'before': {'bytes': 31634, 'sha256': 'b4b5a8fa1bb1f886b9b6616f68ac49fe37cb445231bc9bffd093c0592f3278d0'}, 'after': {'bytes': 32286, 'sha256': 'e3da96289dc8ec038146618b30834dac78131500a214fa9e4261ded43e2e7299'}, 'splices': [[488, '696d706f72742066636e746c0a', 488, ''], [2049, '465f4144445f5345414c53203d20676574617474722866636e746c2c2022465f4144445f5345414c53222c2031303333290a465f4745545f5345414c53203d20676574617474722866636e746c2c2022465f4745545f5345414c53222c2031303334290a', 2036, '2320496d706f72742066636e746c20616674657220686f73742061646d697373696f6e20736f20756e737570706f7274656420686f7374732063616e20646973636f766572207468650a23206261636b656e6420616e64207265636569766520697473207075626c69632074617267657420646961676e6f737469632e0a465f4144445f5345414c53203d20313033330a465f4745545f5345414c53203d20313033340a'], [2460, '', 2511, '0a0a646566205f726571756972655f686f737428293a0a20202020696620287379732e706c6174666f726d20213d20226c696e757822206f7220706c6174666f726d2e6d616368696e6528292e6c6f7765722829206e6f7420696e207b227838365f3634222c2022616d643634227d0a2020202020202020202020206f72207379732e627974656f7264657220213d20226c6974746c65220a2020202020202020202020206f7220616e79286374797065732e73697a656f66286b696e642920213d203820666f72206b696e6420696e0a20202020202020202020202020202020202020286374797065732e635f766f69645f702c206374797065732e635f6c6f6e672c206374797065732e635f73697a655f7429290a2020202020202020202020206f72206e6f742063616c6c61626c652867657461747472286f732c20226d656d66645f637265617465222c204e6f6e6529290a2020202020202020202020206f7220616e79286e6f742068617361747472286f732c206e616d652920666f72206e616d6520696e2028224d46445f434c4f45584543222c20224d46445f414c4c4f575f5345414c494e47222929293a0a20202020202020205f72656a6563742822455f4849415f53454c46484f53545f544152474554222c20227365616c6564206e617469766520636f6d70696c6174696f6e207265717569726573204c696e7578207838362d3634204c50363422290a202020207472793a0a2020202020202020696d706f72742066636e746c0a2020202065786365707420496d706f72744572726f723a0a20202020202020205f72656a6563742822455f4849415f53454c46484f53545f544152474554222c20227365616c6564206e617469766520636f6d70696c6174696f6e20726571756972657320507974686f6e2066636e746c20737570706f727422290a2020202072657475726e2066636e746c0a'], [9211, '2020202020202020696620287379732e706c6174666f726d20213d20226c696e757822206f7220706c6174666f726d2e6d616368696e6528292e6c6f7765722829206e6f7420696e207b227838365f3634222c2022616d643634227d0a202020202020202020202020202020206f72207379732e627974656f7264657220213d20226c6974746c6522206f72206374797065732e73697a656f66286374797065732e635f766f69645f702920213d20380a202020202020202020202020202020206f72206e6f742068617361747472286f732c20226d656d66645f6372656174652229293a0a2020202020202020202020205f72656a6563742822455f4849415f53454c46484f53545f544152474554222c20227365616c6564206e617469766520636f6d70696c6174696f6e207265717569726573204c696e7578207838362d3634204c50363422290a', 9965, '20202020202020205f726571756972655f686f737428290a'], [13371, '', 13818, '2020202066636e746c203d205f726571756972655f686f737428290a'], [23462, '', 23937, '202020202320426f7468207838362d363420616e642041417263683634206f75747075742070726f66696c657320657865637574652074686569722073656c656374656420636f6d70696c65720a2020202023206f6e2074686973204c696e7578207838362d363420686f73742e20507265736572766520746861742064697374696e6374696f6e206265666f726520616e7920656666656374732e0a202020205f726571756972655f686f737428290a']]}, 'hepta/hia_optimization.py': {'before': {'bytes': 38560, 'sha256': '7ad5b0e6ad608845e8d055073df41547d0c5cf8ff2dcb98cc7525b8414551b18'}, 'after': {'bytes': 38884, 'sha256': 'c3ce7c9a52dfe07016e6936f7e06035bf9f9f108a0bf275aefefea2f569604ee'}, 'splices': [[1015, '', 1015, '66726f6d202e6869615f636f72655f61646d697373696f6e5f736f757263657320696d706f727420434f52455f41444d495353494f4e5f534f555243455f46494c45530a'], [2384, '', 2452, '434845434b45525f534f555243455f46494c4553203d207475706c6528736f72746564287b0a202020202a434f52455f41444d495353494f4e5f534f555243455f46494c45532c20226869615f6f7074696d697a6174696f6e2e7079222c20226869615f70726f6772616d5f72756e74696d652e7079222c0a20202020226869615f626f756e6465645f6d656d6f72792e7079222c20226869615f70726f6772616d5f6c6c766d2e7079222c20226869615f736f6c7665725f656e7669726f6e6d656e742e7079222c0a20202020226869615f736f6c7665725f6964656e746974792e7079222c20226869615f6c6f616465645f736f757263652e7079222c20226869615f7363616c61725f73796d626f6c69635f6e61746976652e7079222c0a20202020226869615f636e665f6e61746976652e7079222c0a7d29290a'], [2641, '', 3027, '2020202022222242696e6420746865207368617265642061646d697373696f6e20636c6f7375726520616e6420626f746820686f737465642f6e61746976652070726f6f662068656c706572732e0a0a2020202053656c6563746564206e617469766520696d616765206964656e7469746965732072656d61696e20626f756e642073657061726174656c792062656c6f772e20536f757263650a20202020637573746f647920646f6573206e6f742065737461626c697368206c6f616465642d636f6465206964656e74697479206f7220636865636b657220736f756e646e6573732e0a202020202222220a'], [2663, '20202020666f72206e616d6520696e2028226869615f6f7074696d697a6174696f6e2e7079222c20226869615f70726f6772616d2e7079222c20226869615f6361706162696c6974795f666c6f772e7079222c20226869615f6f70636f6465732e7079222c20226869615f736368656d612e7079222c0a2020202020202020202020202020202020226869615f70726f6772616d5f636f6d706f736974652e7079222c20226869615f6a736f6e5f707265666c696768742e7079222c0a2020202020202020202020202020202020226869615f70726f6772616d5f72756e74696d652e7079222c20226869615f626f756e6465645f6d656d6f72792e7079222c20226869615f736f6c7665725f656e7669726f6e6d656e742e7079222c20226869615f736f6c7665725f6964656e746974792e7079222c20226869615f6c6f616465645f736f757263652e707922293a0a', 3286, '20202020666f72206e616d6520696e20434845434b45525f534f555243455f46494c45533a0a']]}, 'tools/hia_agent_native_transport.py': {'before': {'bytes': 13116, 'sha256': 'dc6693aa41c9fe381e706defbd88beb6e08ad00749f879040da84afcdab72d5f'}, 'after': {'bytes': 13345, 'sha256': '1642029bcc97696a0ecc68661ed2258df135cb8268c18a500692efdedf09ba1f'}, 'splices': [[11760, '202020202020202020202020637572736f72203d20726573756c742e67657428226e657874437572736f7222290a202020202020202020202020696620637572736f72206973204e6f6e653a0a', 11760, '20202020202020202020202023204d435020656e647320706167696e6174696f6e206279206f6d697474696e67206e657874437572736f722e20412070726573656e7420637572736f722069730a2020202020202020202020202320616e206f706171756520737472696e672c20696e636c7564696e6720616e20656d70747920737472696e673b204a534f4e206e756c6c206973206e6f7420616e0a2020202020202020202020202320616c7465726e61746520656e64206d61726b657220616e642063616e6e6f742063657274696679206120636f6d706c657465206f62736572766174696f6e2e0a202020202020202020202020696620226e657874437572736f7222206e6f7420696e20726573756c743a0a'], [11866, '2020202020202020202020206966206e6f74206973696e7374616e636528637572736f722c2073747229206f72206e6f7420637572736f72206f7220637572736f7220696e20637572736f72733a0a', 12067, '202020202020202020202020637572736f72203d20726573756c745b226e657874437572736f72225d0a2020202020202020202020206966206e6f74206973696e7374616e636528637572736f722c2073747229206f7220637572736f7220696e20637572736f72733a0a']]}}

# Preserve the complete original mainline relationships. The later nominal
# observation changed three spans in optimization; its actual public d7f819f
# predecessor is exactly the old mainline endpoint, not a replacement pin.
MAINLINE_RELATIONS = RELATIONS
OPTIMIZATION_SOURCE = "hepta/hia_optimization.py"
OPTIMIZATION_OBSERVATION_BASE = "d7f819fc5346cf10731dcc29acad085e85259ad3"
OPTIMIZATION_OBSERVATION_SCHEMA = "hepta.hia.nominal-optimization-source-continuation.v1"
OPTIMIZATION_OBSERVATION_RELATION = {
    "before": {"bytes": 38884, "sha256": "c3ce7c9a52dfe07016e6936f7e06035bf9f9f108a0bf275aefefea2f569604ee"},
    "after": {"bytes": 39189, "sha256": "31b1aa9692ff9b5c3326d5892af4e4fdf18ff2da71f65741497b43d5384212b1"},
    "splices": [
        [1083, "", 1083,
         b"from .hia_nominal_program_observation import bind_nominal_proof_inputs, record_nominal_proof_inputs\n".hex()],
        [22195, "", 22295, b"@bind_nominal_proof_inputs\n".hex()],
        [23820,
         b"        report.update(status=status, reason=reason, elapsed_ns=time.monotonic_ns() - started)\n".hex(),
         23947,
         (b"        report.update(status=status, reason=reason)\n"
          b"        record_nominal_proof_inputs(report, checker=checker_identity,\n"
          b"                                    started_ns=started, timeout_ms=policy[\"timeout_ms\"])\n"
          b"        report[\"elapsed_ns\"] = time.monotonic_ns() - started\n").hex()],
    ],
}
SOURCE_CHAINS = {name: (row,) for name, row in MAINLINE_RELATIONS.items()}
SOURCE_CHAINS[OPTIMIZATION_SOURCE] += (OPTIMIZATION_OBSERVATION_RELATION,)
RELATIONS = {name: {"before": chain[0]["before"], "after": chain[-1]["after"]}
             for name, chain in SOURCE_CHAINS.items()}
PATHS = tuple(sorted(RELATIONS))
_FIXED_RELATIONS = json.dumps(RELATIONS, sort_keys=True)
_FIXED_CHAINS = json.dumps(SOURCE_CHAINS, sort_keys=True)


def require(condition, message):
    if not condition:
        raise ValueError("mainline source history: " + message)


def pin(raw):
    require(type(raw) is bytes, "complete immutable source bytes required")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def _project_row(name, raw, row, *, reverse):
    incoming, outgoing = ("after", "before") if reverse else ("before", "after")
    require(pin(raw) == row[incoming], "complete " + incoming + " source differs: " + name)
    pieces, previous_end = [], 0
    for old_at, old_hex, new_at, new_hex in row["splices"]:
        at, before_hex, after_hex = ((new_at, new_hex, old_hex) if reverse
                                    else (old_at, old_hex, new_hex))
        before, after = bytes.fromhex(before_hex), bytes.fromhex(after_hex)
        require(previous_end <= at <= len(raw) and raw[at:at + len(before)] == before,
                "complete registered source span differs: " + name)
        pieces.extend((raw[previous_end:at], after))
        previous_end = at + len(before)
    result = b"".join((*pieces, raw[previous_end:]))
    require(pin(result) == row[outgoing], "complete " + outgoing + " source differs: " + name)
    return result


def _project(name, raw, *, reverse):
    require(json.dumps(RELATIONS, sort_keys=True) == _FIXED_RELATIONS
            and json.dumps(SOURCE_CHAINS, sort_keys=True) == _FIXED_CHAINS
            and tuple(sorted(RELATIONS)) == tuple(sorted(SOURCE_CHAINS)) == PATHS,
            "registered whole-source relationships changed")
    require(name in RELATIONS, "registered complete source required")
    incoming, outgoing = ("after", "before") if reverse else ("before", "after")
    require(pin(raw) == RELATIONS[name][incoming],
            "complete " + incoming + " source differs: " + name)
    chain = SOURCE_CHAINS[name]
    result = raw
    for row in reversed(chain) if reverse else chain:
        result = _project_row(name, result, row, reverse=reverse)
    require(pin(result) == RELATIONS[name][outgoing],
            "complete " + outgoing + " source differs: " + name)
    return result


def forward(name, raw):
    return _project(name, raw, reverse=False)


def predecessor(name, raw):
    previous = _project(name, raw, reverse=True)
    require(forward(name, previous) == raw, "whole-source forward replay differs: " + name)
    return previous


def custody_predecessor(raw, read):
    """Check the existing complete package-selector history, keeping Capture live."""
    require(raw == read(CUSTODY), "custody comparison differs from actual complete source")
    engine = read(CUSTODY_ENGINE)
    require(pin(engine) == CUSTODY_ENGINE_PIN and engine == source_splices.EXECUTED_SOURCE
            and Path(source_splices.__file__).resolve() == ROOT / CUSTODY_ENGINE,
            "complete custody source relation engine differs")
    frozen = read(CUSTODY_HISTORY)
    require(pin(frozen) == CUSTODY_HISTORY_PIN, "complete custody source history differs")
    relation = json.loads(gzip.decompress(frozen))["domains"]["final"]["relations"][CUSTODY]
    require(relation["path"] == CUSTODY and relation["before"] == CUSTODY_PIN,
            "custody relation selected another complete predecessor")
    component = raw
    if pin(component) != relation["after"]:
        # A later package selector must supply its own complete inverse before
        # the unchanged v1 component relation can be applied.
        try:
            from tools import hia_current_generation_component_package as current_component
        except ImportError as error:
            raise ValueError("mainline source history: explicit current component source relation required") from error
        component = current_component.retained_component_source(ROOT, CUSTODY, raw, read)
    previous = source_splices.project(component, relation, reverse=True)
    require(pin(previous) == CUSTODY_PIN
            and source_splices.project(previous, relation, reverse=False) == component,
            "complete custody source inverse or forward replay differs")
    return previous


class MainlineHistory:
    """Keep current physical source and three whole historical buffers distinct."""

    def __init__(self, root=ROOT, read=None):
        root = Path(root).absolute()
        require(root == ROOT and root == root.resolve(strict=True),
                "history requires its actual executing source checkout")
        self.physical = custody.Capture(root)
        self.take = self.physical.read if read is None else read
        self.current_files, self.previous_files, self.support = {}, {}, {}
        for name in (SELF, CUSTODY, *PATHS):
            raw = self.physical.read(name)
            require(self.take(name) == raw, "callback differs from physical current source: " + name)
            if name in RELATIONS:
                self.current_files[name] = raw
                self.previous_files[name] = predecessor(name, raw)
            else:
                self.support[name] = raw
        def read_support(name):
            raw = self.physical.read(name)
            require(self.take(name) == raw, "support callback differs from physical current source: " + name)
            self.support[name] = raw
            return raw

        require(self.support[SELF] == EXECUTED_SOURCE
                and pin(custody_predecessor(self.support[CUSTODY], read_support)) == CUSTODY_PIN
                and Path(custody.__file__).read_bytes() == self.support[CUSTODY],
                "actual executing relationship or custody reader differs")
        self._initial_current = dict(self.current_files)
        self._initial_previous = dict(self.previous_files)
        self._initial_support = dict(self.support)
        self._bindings = (self.physical, self.take, self.current_files,
                          self.previous_files, self.support)
        self.verify()

    def verify(self):
        require(all(current is initial for current, initial in zip(
            (self.physical, self.take, self.current_files, self.previous_files, self.support),
            self._bindings, strict=True)), "source custody owner changed")
        require(self.current_files == self._initial_current
                and self.previous_files == self._initial_previous
                and self.support == self._initial_support,
                "complete current or historical byte map changed")
        for name, raw in {**self.support, **self.current_files}.items():
            require(self.take(name) == raw, "terminal current source read differs: " + name)
        for name in PATHS:
            require(predecessor(name, self.current_files[name]) == self.previous_files[name],
                    "complete historical input changed: " + name)
        self.physical.verify()

    def historical_read(self, name):
        """Explicit data reader; physical current callbacks and rows are unchanged."""
        actual = self.take(name)
        if name in self.current_files:
            require(actual == self.current_files[name], "complete current input changed: " + name)
            self.verify()
            return self.previous_files[name]
        return actual

    def observation(self):
        self.verify()
        return {
            "schema": "hepta.hia.native-mainline-source-preimages.v1",
            "base_commit": BASE_COMMIT,
            "scope": "EXPLICIT_RETAINED_SOURCE_INPUTS_ONLY",
            "paths": {name: {"actual_current": pin(self.current_files[name]),
                              "historical_predecessor": pin(self.previous_files[name])}
                      for name in PATHS},
            "registered_whole_predecessors": 3,
            "source_continuations": {
                OPTIMIZATION_SOURCE: {
                    "schema": OPTIMIZATION_OBSERVATION_SCHEMA,
                    "source_base": OPTIMIZATION_OBSERVATION_BASE,
                    "before": OPTIMIZATION_OBSERVATION_RELATION["before"],
                    "after": OPTIMIZATION_OBSERVATION_RELATION["after"],
                    "complete_inverse_and_forward_verified": True,
                },
            },
            "complete_inverse_and_forward_verified": True,
            "physical_capture_rewritten": False,
            "historical_qualification_transferred": False,
            "native_execution_claimed": False,
            "whole_cold_qualified": False,
            "whole_native_delivery_qualified": False,
        }


def historical_buffers(capture):
    selected = MainlineHistory(capture.root, capture.read)
    return selected, dict(selected.previous_files)


def compose_fixture_buffers(kind, capture, buffers, archive, original_verify):
    """Add three disjoint inputs after the unchanged 21/22-row selector."""
    if kind == "workflow":
        return buffers, archive, original_verify
    expected = 22 if kind == "generation-predecessor" else 21
    require(type(buffers) is dict and type(archive) is dict and len(buffers) == expected,
            "original current fixture domain differs")
    selected, additional = historical_buffers(capture)
    require(set(additional) == set(PATHS) and len(additional) == 3
            and not set(additional).intersection(buffers)
            and not set(additional).intersection(archive),
            "whole mainline inputs overlap an original fixture domain")
    result = dict(buffers, **additional)
    before, expected_result = dict(buffers), dict(result)

    def verify():
        original_verify()
        selected.verify()
        capture.verify()
        require(buffers == before and result == expected_result,
                "composed historical fixture data changed")

    verify()
    return result, archive, verify
