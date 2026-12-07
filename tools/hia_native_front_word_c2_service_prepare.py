"""Select the exact 1911-source service profile in the original native author."""
import ast
import copy
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import hia_native_front_word_c2_prepare as prior
from tools import hia_front_word_c2_service_profile as current


def source_builder_preparation(original):
    """Select the complete source-builder, composite and catalog authors, retaining main."""
    selected = copy.deepcopy(original)
    dump = lambda node: ast.dump(node, include_attributes=False)
    changes = (
        ('module("worker-native-authority", "tools.generate_hia_native_worker_sources", '
         '["--native-source-authority", str(authority_path)])',
         'module("source-builder-bindings", "tools.hia_native_generation_catalog_binding", '
         '["--root", str(source), "--write"])', False),
        ('module("release-contract-check", "tools.generate_hia_selfhost_contract", ["--check"])',
         'module("source-builder-bindings-check", "tools.hia_native_generation_catalog_binding", '
         '["--root", str(source)])\n'
         'module("source-builder-binding-controls", "unittest", '
         '["-v", "tests.test_hia_native_generation_catalog_binding", "tests.test_hia_generation_identity_catalog_author", "tests.test_hia_scalar_reference_sealing"])', True),
    )
    inserted = []
    for marker, additions, after in changes:
        expected = ast.parse(marker).body[0]
        found = [node for node in ast.walk(selected) if dump(node) == dump(expected)]
        current.require(len(found) == 1, "source-builder preparation anchor differs")
        body, index = prior.containing_statement(selected, found[0])
        nodes = ast.parse(additions).body
        index += int(after)
        body[index:index] = copy.deepcopy(nodes)
        inserted.extend(nodes)
    restored = copy.deepcopy(selected)
    for expected in reversed(inserted):
        found = [node for node in ast.walk(restored) if dump(node) == dump(expected)]
        current.require(len(found) == 1, "source-builder preparation inverse inventory differs")
        body, index = prior.containing_statement(restored, found[0])
        del body[index]
    current.require(dump(restored) == dump(original), "complete preparation main inverse differs")
    return selected


def preparation_function():
    raw = Path(prior.__file__).read_bytes()
    current.require(current.pin(raw) == current.PRIOR_PREPARATION_PIN,
                    "complete 1910-source preparation caller changed")
    tree = ast.parse(raw)
    functions = [node for node in tree.body if isinstance(node, ast.FunctionDef)
                 and node.name == "preparation_function"]
    current.require(len(functions) == 1, "retained preparation selection function inventory differs")
    original = ast.Module(body=functions, type_ignores=[])
    old_argument = 'parser.add_argument("--frontend-vm-profile", choices=("inline-read-guarded-word-c2-v1",), required=True)'
    selected = current.replace_constants(original, (
        (old_argument, old_argument.replace("inline-read-guarded-word-c2-v1", current.PROFILE), 1),
        ("from tools.hia_front_word_c2_profile import generate",
         "from tools.hia_front_word_c2_service_profile import generate", 1),
        ("tools.hia_front_word_c2_profile", "tools.hia_front_word_c2_service_profile", 1),
    ))
    # The original selector still proves the complete prior main inverse. Only
    # after that check does this caller add the bounded successor statements.
    marker = ast.parse("module = ast.fix_missing_locations(ast.Module(body=[selected], type_ignores=[]))").body[0]
    replacement = ast.parse("module = ast.fix_missing_locations(ast.Module(body=[_source_builder_preparation(selected)], type_ignores=[]))").body[0]
    dump = lambda node: ast.dump(node, include_attributes=False)
    found = [node for node in ast.walk(selected) if dump(node) == dump(marker)]
    current.require(len(found) == 1, "retained preparation compilation anchor differs")
    body, index = prior.containing_statement(selected, found[0])
    body[index] = replacement
    restored = copy.deepcopy(selected)
    found = [node for node in ast.walk(restored) if dump(node) == dump(replacement)]
    current.require(len(found) == 1, "preparation compilation inverse inventory differs")
    body, index = prior.containing_statement(restored, found[0])
    body[index] = marker
    expected = current.replace_constants(original, (
        (old_argument, old_argument.replace("inline-read-guarded-word-c2-v1", current.PROFILE), 1),
        ("from tools.hia_front_word_c2_profile import generate",
         "from tools.hia_front_word_c2_service_profile import generate", 1),
        ("tools.hia_front_word_c2_profile", "tools.hia_front_word_c2_service_profile", 1),
    ))
    current.require(dump(restored) == dump(expected), "whole retained preparation selection inverse differs")
    scope = dict(vars(prior))
    scope["_source_builder_preparation"] = source_builder_preparation
    exec(compile(ast.fix_missing_locations(selected), "<service-profile-preparation-selection>", "exec"), scope)
    return scope["preparation_function"]()


def main():
    return preparation_function()()


if __name__ == "__main__":
    main()
