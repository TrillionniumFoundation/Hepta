"""Retain old package comparisons after two exact Apple target classifications.

The current package classifier admits only the two named additions as optional
target data. Historical source and method comparisons receive complete prior
files; current package execution and current inventory controls remain current.
"""
import json
from pathlib import Path

from tools import hia_native_package_source_history as history

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_native_package_optional_target_successor.py"
PROFILE = "tests/fixtures/hia_native_package_optional_target_successor_v1.json"
TEST = "tests/test_hia_native_package_optional_target_successor.py"
SOURCE = "tools/hia_native_package_custody.py"
DEVELOPMENT = "tests/test_hia_native_package_development.py"
SUFFIX_TEST = "tests/test_hia_authoring_source_suffix.py"
CAPTURE_SOURCE = "tools/hia_native_package_cli_history.py"
PROFILE_PIN = {'bytes': 7889, 'sha256': '7bd6a4d27ea9515679b48b57cb8e31429ba4c1dd8e974786d75d2d770806f1c4', 'git_blob': '85593e38bdce0a2547c2d64f86baa4f2aceb99de'}
BASE_COMMIT = "be1a7affa7ac7e68a08a05d4db2a928e792ac026"
SCOPE = "EXACT_APPLE_OPTIONAL_PACKAGE_TARGETS_WITH_RETAINED_COMPARISONS"
ADDITIONS = (
    "examples/hia_bootstrap/selfhost_aarch64_ios_macho.hepta",
    "examples/hia_bootstrap/selfhost_aarch64_macos_macho.hepta",
)
_EXECUTED_PATH = Path(__file__).resolve(strict=True)
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()
require = history.require


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def compose_classifier(previous):
    anchor = b'    "examples/hia_bootstrap/selfhost_aarch64_host4.hepta",\n'
    require(type(previous) is bytes and previous.count(anchor) == 1
            and not any(name.encode() in previous for name in ADDITIONS),
            "optional target successor classifier predecessor differs")
    return previous.replace(anchor, anchor + b"".join(
        ('    "' + name + '",\n').encode() for name in ADDITIONS))


def _view(root):
    from tools import hia_native_package_cli_history as reader
    from tools import hia_native_package_development_successor as development_successor
    capture = development_successor.HistoricalInputs(reader._Capture(root))
    require(capture.take(SELF) == _EXECUTED_SOURCE
            and history._read(_EXECUTED_PATH)[0] == _EXECUTED_SOURCE,
            "optional target successor executing source differs")
    raw = capture.take(PROFILE)
    require(PROFILE_PIN is not None and history.pin(raw) == PROFILE_PIN,
            "optional target successor complete profile changed")
    value = json.loads(raw)
    require(canonical(value) == raw and set(value) == {
        "schema", "scope", "base_commit", "additional_optional_targets",
        "source_relations", "unchanged_inputs", "support_sources",
        "native_source_count", "cold_source_count", "native_authority_changed",
        "native_execution_claimed", "whole_native_delivery_qualified"}
        and value["schema"] == "hepta.hia.native-package-optional-target-successor.v1"
        and value["scope"] == SCOPE and value["base_commit"] == BASE_COMMIT
        and value["additional_optional_targets"] == list(ADDITIONS)
        and value["native_source_count"] == 1912 and value["cold_source_count"] == 1911
        and all(value[key] is False for key in ("native_authority_changed",
            "native_execution_claimed", "whole_native_delivery_qualified")),
            "optional target successor changed its exact package-only scope")
    require(set(value["unchanged_inputs"]) == {
        history.SELF, CAPTURE_SOURCE,
        "tests/fixtures/hia_authoring_source_suffix_v1.json",
        "tests/fixtures/hia_package_development_source_predecessor.json",
        "docs/HIA_NATIVE_SOURCE_AUTHORITY.json", "docs/HIA_COLD_NATIVE_SOURCE_FILES.json"}
        and set(value["support_sources"]) == {TEST},
            "optional target successor support inventory differs")
    for name, expected in {**value["unchanged_inputs"], **value["support_sources"]}.items():
        require(history.pin(capture.take(name)) == expected,
                "optional target successor complete support changed: " + name)
    require(capture.take(CAPTURE_SOURCE) == reader._EXECUTED_SOURCE
            and history._read(reader._EXECUTED_PATH)[0] == reader._EXECUTED_SOURCE
            and history._read(Path(history.__file__).resolve(strict=True))[0]
                == capture.take(history.SELF),
            "optional target successor physical capture or inverse engine differs")
    relations = value["source_relations"]
    require(type(relations) is dict and set(relations) == {SOURCE, DEVELOPMENT, SUFFIX_TEST},
            "optional target successor relation domain differs")
    current = {name: capture.take(name) for name in relations}
    previous = {name: history.original_source(current[name], relation)
                for name, relation in relations.items()}
    require(compose_classifier(previous[SOURCE]) == current[SOURCE],
            "optional target successor changed another package statement")
    native = json.loads(capture.take("docs/HIA_NATIVE_SOURCE_AUTHORITY.json"))["paths"]
    cold = json.loads(capture.take("docs/HIA_COLD_NATIVE_SOURCE_FILES.json"))["files"]
    require(len(native) == len(set(native)) == 1912
            and len(cold) == len(set(cold)) == 1911
            and set(native) == set(cold) | {"docs/HIA_SELFHOST_CORE_SUPPORT.json"}
            and not set(ADDITIONS).intersection(native),
            "optional target successor expanded the native source domain")
    capture.verify()
    return capture, current, previous


def project(raw, *, reverse=False, root=ROOT):
    """Compose exactly the complete current classifier and its predecessor."""
    history.pin(raw)
    capture, current, previous = _view(root)
    require(raw == (current[SOURCE] if reverse else previous[SOURCE]),
            "optional target successor complete classifier input differs")
    result = previous[SOURCE] if reverse else current[SOURCE]
    capture.verify()
    return result


def retained_source(root, name):
    """Old comparisons see old bytes; all other files are physically current."""
    capture, current, previous = _view(root)
    raw = capture.take(name)
    result = previous[name] if name in (SOURCE, DEVELOPMENT) else raw
    if name in previous:
        require(raw == current[name], "optional target successor source changed during comparison")
    capture.verify()
    return result
