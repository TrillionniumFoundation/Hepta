"""Compare retained CLI support pins without replacing physical current inputs.

The existing package guard materializes its original builder and the nine
actual current owners. Its original two-path comparison remains fixed; an
explicit additional successor handles four later support inputs and one complete
continuation of the original CLI path. This is source test custody; it grants no
cold, native execution, or product qualification.
"""
import json
from pathlib import Path
from types import MappingProxyType

from tools import hia_native_package_source_history as history

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_native_package_cli_input_successor.py"
PROFILE = "tests/fixtures/hia_native_package_cli_input_successor_v1.json"
TEST = "tests/test_hia_native_package_cli_input_successor.py"
READER = "tools/hia_native_package_cli_history.py"
RETAINED_PROFILE = "tests/fixtures/hia_native_package_cli_source_cdc4f9.json"
PROFILE_PIN = {'bytes': 5624, 'sha256': '3ebdb92801d249c185a0daa7e6618af0e6826d4dc32cf8e3d313c0c199a1ff25', 'git_blob': '403c5bda8ea7c6ebb187fd3210d4ce5603e026d0'}
RETAINED_PROFILE_PIN = {"bytes": 11429, "sha256": "3a04d95a6e5cf524a13475901d02300248b0c7f50d14056b6130755a0c302251", "git_blob": "4a4dc98d168abed4705d562e70234039e6f5a3b0"}
PREVIOUS_READER_PIN = {"bytes": 14081, "sha256": "c63e0e8a01d2dbb9e93d1a3d9778a841ace15eabf0a349c998215c572d239164", "git_blob": "a8d10ee7990a90715c4b117cd0cf6025944b46fd"}
ENGINE_PIN = {"bytes": 13367, "sha256": "0a0f47c08e0ce0d58171307cd2502ab285770215a6a7e7a05939071c39dae005", "git_blob": "3f9f93e9d0ca1d541c793fc43bb6213307c6cc85"}
PATHS = ("hepta/cli.py", "hepta/hia_cli_native.py")
SCOPE = "EXPLICIT_ORIGINAL_PACKAGE_CLI_SUPPORT_COMPARISON_ONLY"
BASE_COMMIT = "be1a7affa7ac7e68a08a05d4db2a928e792ac026"
_EXECUTED_PATH = Path(__file__).resolve(strict=True)
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()
require = history.require


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def compose_reader(previous):
    """The complete old reader has exactly four additive custody call sites."""
    require(history.pin(previous) == PREVIOUS_READER_PIN,
            "CLI input successor complete reader predecessor differs")
    changes = (
        (b'    require({name: history.pin(raw) for name, raw in inputs.items()}\n',
         b'    from tools import hia_native_package_cli_input_successor as input_successor\n'
         b'    comparison = input_successor.InputComparison(current, inputs, profile)\n'
         b'    require({name: history.pin(raw) for name, raw in comparison.sources.items()}\n'),
        (b'            "physical_current_sources": {name: history.pin(raw) for name, raw in inputs.items()},\n',
         b'            "physical_current_sources": {name: history.pin(raw) for name, raw in inputs.items()},\n'
         b'            "retained_input_comparison": comparison.review,\n'),
        (b'        current.verify()\n        materialized.verify()\n',
         b'        current.verify()\n        materialized.verify()\n        comparison.verify()\n'),
        (b'            current.verify()\n            materialized.verify()\n',
         b'            current.verify()\n            materialized.verify()\n            comparison.verify()\n'),
    )
    result = previous
    for before, after in changes:
        require(result.count(before) == 1, "CLI input successor reader call site differs")
        result = result.replace(before, after)
    return result


class InputComparison:
    """Keep actual input and support-file identities through the original call.

    A caller's fixture root owns its complete current inputs. The separately
    captured implementation root owns this executing reader and the immutable
    comparison relation. This also lets the original late-mutation tests enter
    their complete view without inventing new files in their historical fixture.
    """

    def __init__(self, current, inputs, retained_profile, *, support_root=ROOT):
        from tools import hia_native_package_cli_history as reader
        require(type(current) is reader._Capture and type(inputs) is dict,
                "CLI input successor requires the actual physical capture")
        self.current = current
        self.support = reader._Capture(support_root)
        self._inputs = dict(inputs)
        self._executed = history._read(_EXECUTED_PATH)
        require(self.support.take(SELF) == _EXECUTED_SOURCE
                and self._executed[0] == _EXECUTED_SOURCE,
                "CLI input successor executing source differs")
        raw = self.support.take(PROFILE)
        require(PROFILE_PIN is not None and history.pin(raw) == PROFILE_PIN,
                "CLI input successor complete profile changed")
        selected = json.loads(raw)
        require(canonical(selected) == raw and set(selected) == {
            "schema", "scope", "base_commit", "retained_profile", "reader_relation",
            "source_relations", "support_sources", "physical_inputs_rewritten",
            "original_assertions_rewritten", "native_authority_changed",
            "native_execution_claimed", "whole_native_delivery_qualified"}
            and selected["schema"] == "hepta.hia.native-package-cli-input-successor.v1"
            and selected["scope"] == SCOPE and selected["base_commit"] == BASE_COMMIT
            and selected["retained_profile"] == RETAINED_PROFILE_PIN
            and all(selected[key] is False for key in (
                "physical_inputs_rewritten", "original_assertions_rewritten",
                "native_authority_changed", "native_execution_claimed",
                "whole_native_delivery_qualified")),
                "CLI input successor changed its retained comparison scope")
        prior_profile_raw = self.support.take(RETAINED_PROFILE)
        require(history.pin(prior_profile_raw) == RETAINED_PROFILE_PIN
                and retained_profile == json.loads(prior_profile_raw),
                "CLI input successor selected another retained profile")
        engine = self.support.take(history.SELF)
        require(history.pin(engine) == ENGINE_PIN
                and history._read(Path(history.__file__).resolve(strict=True))[0] == engine,
                "CLI input successor inverse engine differs")
        reader_raw = self.support.take(READER)
        require(reader_raw == reader._EXECUTED_SOURCE
                and history._read(reader._EXECUTED_PATH)[0] == reader_raw,
                "CLI input successor executing original guard differs")
        previous = history.original_source(reader_raw, selected["reader_relation"])
        require(history.pin(previous) == PREVIOUS_READER_PIN
                and compose_reader(previous) == reader_raw,
                "CLI input successor changed another original guard statement")
        from tools.hia_native_package_cli_additional_successor import AdditionalComparison
        self.additional = AdditionalComparison(current, inputs, retained_profile,
                                               original_support=self.support)
        require(set(selected["support_sources"]) == {TEST},
                "CLI input successor support inventory differs")
        for name, expected in selected["support_sources"].items():
            require(history.pin(self.additional.support_predecessor(name, self.support.take(name))) == expected,
                    "CLI input successor complete support source changed: " + name)
        relations = selected["source_relations"]
        require(type(relations) is dict and set(relations) == set(PATHS)
                and set(inputs) == set(retained_profile["current_input_sources"]),
                "CLI input successor complete input inventory differs")
        compared = dict(inputs)
        for name, data in inputs.items():
            require(type(data) is bytes and current.take(name) == data
                    and current.files.get(current.root / name) == history._read(current.root / name),
                    "CLI input successor input differs from physical capture: " + name)
            if name in PATHS:
                relation = relations[name]
                require(relation["original_source"] == retained_profile["current_input_sources"][name],
                        "CLI input successor selected another predecessor: " + name)
                compared[name] = history.original_source(self.additional.original_input(name, data), relation)
            elif name in self.additional.paths:
                compared[name] = self.additional.sources[name]
            require(history.pin(compared[name]) == retained_profile["current_input_sources"][name],
                    "CLI input successor unprojected support source changed: " + name)
        self.sources = MappingProxyType(compared)
        self._compared = dict(compared)
        self.review = {
            "schema": selected["schema"], "scope": SCOPE,
            "profile": {"path": PROFILE, **PROFILE_PIN},
            "comparison_projected_paths": list(PATHS),
            "actual_current_sources": {name: history.pin(inputs[name]) for name in PATHS},
            "complete_predecessor_sources": {name: history.pin(compared[name]) for name in PATHS},
            "complete_inverse_and_forward_replay_verified": True,
            "materialized_owners_use_actual_current_bytes": True,
            "physical_capture_rewritten": False, "original_assertions_rewritten": False,
            "native_authority_changed": False, "native_execution_claimed": False,
            "whole_native_delivery_qualified": False,
            "additional_input_comparison": self.additional.review,
        }
        self._review = canonical(self.review)
        self.verify()

    def verify(self):
        require(dict(self.sources) == self._compared and canonical(self.review) == self._review,
                "CLI input successor comparison record changed")
        require(history._read(_EXECUTED_PATH) == self._executed,
                "CLI input successor executing reader changed at terminal")
        for name, data in self._inputs.items():
            require(self.current.take(name) == data
                    and self.current.files.get(self.current.root / name)
                    == history._read(self.current.root / name),
                    "CLI input successor physical input changed at terminal: " + name)
        self.current.verify()
        self.support.verify()
        self.additional.verify()
