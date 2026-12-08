"""Select the service-entry successor in the complete retained source preparer.

Only two author module constants and one control module constant change in the
retained main. Its full AST inverse, all original arguments, source authority,
native calls and deadlines remain checked. The workflow has a separate complete
byte inverse for all original workflow, profile and product controls.
No qualification is granted.
"""
from __future__ import annotations

import ast
import copy
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools import hia_native_front_word_c2_service_prepare as retained
from tools import hia_native_service_entry_binding as binding
from tools import hia_service_source_history as history

require, pin = binding.require, binding.pin
PROFILE_PATH = "docs/HIA_NATIVE_SERVICE_ENTRY_PREPARATION_V1.json"
PROFILE_SHA256 = "451e6ef79702ece0d1438b9e2e33abaee483bde8b7017df90c4c52045d7b1d81"
WORKFLOW = ".github/workflows/hia-native-source-derivation.yml"
OLD_TEST = "tests/test_hia_service_source_workflow.py"
OLD_PROFILE_TEST = "tests/test_hia_service_source_profile.py"
OLD_PRODUCT_TEST = "tests/test_hia_service_preparation_products.py"
ORIGINAL_CONTROL_FILES = (OLD_TEST, OLD_PROFILE_TEST, OLD_PRODUCT_TEST)
ORIGINAL_MODULES = ("tests.test_hia_service_source_workflow",
                    "tests.test_hia_service_source_profile",
                    "tests.test_hia_service_preparation_products")
LEGACY_FILES = {
    "tools/hia_native_front_word_c2_service_prepare.py": {"bytes": 5338,
        "sha256": "c5d69d9ad370fff3fdfc2c264ddbddd4c1048f8c69613768c43ad149e855dd1f"},
    OLD_TEST: {"bytes": 12588,
        "sha256": "e0735e511649ea4cec7bf8d054cb9f8165b96248e7a1cb06f2aa9095314b495a"},
    OLD_PROFILE_TEST: {"bytes": 4604,
        "sha256": "7874cb3014a5ab22e4320e556fe1c66ac96327fef90d01b3aab7dd19e7229711"},
    OLD_PRODUCT_TEST: {"bytes": 7935,
        "sha256": "adf313689cb2726b455c679e9ca08189f439cd0d2619659fa2736e266d8ad82e"},
    "tests/test_hia_native_preparation_products.py": {"bytes": 22037,
        "sha256": "6de8498ace5906abf27fe6d32c6cd79ab08b60a3300f827bb2d39aadae4526a3"},
    "tests/hia_service_source_retained_scope.py": {"bytes": 9621,
        "sha256": "06cb72137a5216ec59eec78d510074e99beb4fea823fcaf1f77d32f657c67d8b"},
    "tools/hia_service_source_history.py": {"bytes": 2892,
        "sha256": "8d128973203aeb2cbbeb9821ed92824b2f7db4f97f6bb21ceb3eeae0891bcd32"},
}
CONSTANTS = (
    ("tools.hia_native_generation_catalog_binding", "tools.hia_native_service_entry_binding", 2),
    ("tests.test_hia_native_generation_catalog_binding", "tests.test_hia_native_service_entry_binding", 1),
)


def load_profile(root=ROOT):
    root = Path(root)
    raw = (root/PROFILE_PATH).read_bytes()
    require(sha256(raw).hexdigest() == PROFILE_SHA256,
            "unreviewed complete entry preparation profile")
    profile = json.loads(raw)
    require(profile["schema"] == "hepta.hia.native-service-entry-preparation.v1"
            and profile["legacy_files"] == LEGACY_FILES
            and profile["qualification_granted"] is False
            and profile["native_authority_expanded"] is False
            and profile["whole_release_qualified"] is False,
            "entry preparation profile scope differs")
    require(profile["constant_replacements"] == [
        {"previous": before, "current": after, "count": count}
        for before, after, count in CONSTANTS], "entry preparation constant domain differs")
    for name, expected in LEGACY_FILES.items():
        require(pin((root/name).read_bytes()) == expected,
                "complete retained preparation/control source differs: "+name)
    for name, expected in profile["retained_component_sources"].items():
        require(pin((root/name).read_bytes()) == expected,
                "complete retained workflow support source differs: "+name)
    require(len(profile["retained_component_sources"]) == 19
            and len(profile["original_control_ids"]) == 87
            and len(set(profile["original_control_ids"])) == 87,
            "complete retained workflow inventory differs")
    require(profile["original_modules"] == list(ORIGINAL_MODULES),
            "complete original control modules differ")
    require(set(profile["workflows"]) == set(history.IDENTITIES),
            "complete workflow domain differs")
    for name, workflow in profile["workflows"].items():
        before = dict(zip(("bytes", "sha256"), history.IDENTITIES[name][1]))
        require(workflow["path"] == name and workflow["previous"] == before
                and workflow["previous_commit"] == "22c42499f24036a6c1bbb6fa909b57863651f2f8"
                and len(workflow["replacements"]) == (6 if name == WORKFLOW else 1),
                "complete original workflow relation differs")
    return profile


def workflow_predecessor(raw, *, name=WORKFLOW, root=ROOT):
    profile = load_profile(root)
    require(name in profile["workflows"], "workflow outside the finite entry domain")
    record = profile["workflows"][name]
    require(type(raw) is bytes and pin(raw) == record["current"],
            "complete current entry workflow differs")
    text = raw.decode("utf-8")
    for change in reversed(record["replacements"]):
        require(text.count(change["after"]) == change["count"],
                "entry workflow inverse inventory differs")
        text = text.replace(change["after"], change["before"])
    previous = text.encode("utf-8")
    require(pin(previous) == record["previous"],
            "complete retained service workflow differs")
    for change in record["replacements"]:
        require(text.count(change["before"]) == change["count"],
                "entry workflow forward inventory differs")
        text = text.replace(change["before"], change["after"])
    require(text.encode("utf-8") == raw, "complete entry workflow forward replay differs")
    return previous


def _ast_value(value):
    """Encode every semantic AST field without version-dependent display elision."""
    if isinstance(value, ast.AST):
        return [type(value).__name__, [[name, _ast_value(item)]
                for name, item in ast.iter_fields(value)]]
    if isinstance(value, list):
        return [_ast_value(item) for item in value]
    if type(value) is bytes:
        return {"bytes": value.hex()}
    if type(value) is float:
        return {"float": value.hex()}
    if type(value) is complex:
        return {"complex": [value.real.hex(), value.imag.hex()]}
    if value is Ellipsis:
        return {"ellipsis": True}
    if value is None or type(value) in (str, int, bool):
        return value
    raise ValueError("unsupported complete AST field: " + type(value).__name__)


def _ast_bytes(node):
    return json.dumps(_ast_value(node), ensure_ascii=True,
                      separators=(",", ":")).encode("utf-8")


def select_main(original, *, root=ROOT):
    profile = load_profile(root)
    require(pin(_ast_bytes(original)) == profile["selected_input_ast"],
            "complete retained preparation input AST differs")
    previous = retained.source_builder_preparation(original)
    require(pin(_ast_bytes(previous)) == profile["previous_selected_ast"],
            "complete retained preparation selected AST differs")
    selected = retained.current.replace_constants(previous, CONSTANTS)
    require(pin(_ast_bytes(selected)) == profile["current_selected_ast"],
            "complete entry preparation selected AST differs")
    restored = retained.current.replace_constants(selected, tuple(
        (after, before, count) for before, after, count in reversed(CONSTANTS)))
    require(_ast_bytes(restored) == _ast_bytes(previous),
            "complete preparation main inverse differs")
    return selected


def source_builder_preparation(original):
    return select_main(original)


def preparation_function():
    load_profile(ROOT)
    for name in history.IDENTITIES:
        workflow_predecessor((ROOT/name).read_bytes(), name=name, root=ROOT)
    raw = (ROOT/"tools/hia_native_front_word_c2_service_prepare.py").read_bytes()
    tree = ast.parse(raw)
    functions = [node for node in tree.body if isinstance(node, ast.FunctionDef)
                 and node.name == "preparation_function"]
    require(len(functions) == 1, "complete retained preparation selector inventory differs")
    original = ast.Module(body=functions, type_ignores=[])
    selected = copy.deepcopy(original)
    marker = ast.parse('scope["_source_builder_preparation"] = source_builder_preparation').body[0]
    replacement = ast.parse('scope["_source_builder_preparation"] = _entry_source_builder_preparation').body[0]
    found = [node for node in ast.walk(selected) if _ast_bytes(node) == _ast_bytes(marker)]
    require(len(found) == 1, "retained preparation selector binding differs")
    body, index = retained.prior.containing_statement(selected, found[0])
    body[index] = replacement
    restored = copy.deepcopy(selected)
    found = [node for node in ast.walk(restored) if _ast_bytes(node) == _ast_bytes(replacement)]
    require(len(found) == 1, "preparation selector inverse inventory differs")
    body, index = retained.prior.containing_statement(restored, found[0])
    body[index] = marker
    require(_ast_bytes(restored) == _ast_bytes(original),
            "complete original preparation selector AST inverse differs")
    scope = dict(vars(retained))
    scope["_entry_source_builder_preparation"] = source_builder_preparation
    exec(compile(ast.fix_missing_locations(selected), "<entry-preparation-selection>", "exec"), scope)
    return scope["preparation_function"]()


def main():
    return preparation_function()()


if __name__ == "__main__":
    main()
