"""Run every retained C2 assertion against explicit complete predecessor data.

Physical files and old modules are unchanged. Only named fixture reads are
projected; each selected module must restore its entire frozen AST. The new
profile's own physical inputs and rejection controls are checked separately.
"""
import ast
import copy
from pathlib import Path
from types import ModuleType, SimpleNamespace

from tools import hia_front_word_c2_service_profile as current
from tools import hia_service_source_history as history
from tests import hia_front_word_c2_retained_scope as retained

ROOT = Path(__file__).resolve().parents[1]
NORMAL = ".github/workflows/hia-native-source-derivation.yml"
PINS = {
    "profile": ("tests/test_hia_front_word_c2_profile.py", 9169,
                "5ab5317b68b9bbebaa4bfe0e116c2e118b5b074c1327bb933738cd7dca61c71f"),
    "capture": ("tests/test_hia_front_word_c2_source_capture.py", 7213,
                "24c440b79a7ef68e9a007c511a60b1407a89a8af937a987210f2138418bc26f9"),
    "workflow": ("tests/test_hia_front_word_c2_workflow.py", 19115,
                 "e20992edebc998d5cf671551dc8b90ef6ccbfdef633d988959073edc14cd3f76"),
    "history": ("tests/test_hia_c2_source_history.py", 26408,
                "f01d84c0c7265d8c4b87b4513ab9a625f84f277a6b7084028c5fd090da6e91a5"),
    "products": ("tests/test_hia_native_preparation_products.py", 22037,
                 "6de8498ace5906abf27fe6d32c6cd79ab08b60a3300f827bb2d39aadae4526a3"),
}
RETAINED_SCOPE_PIN = (5318, "ea50538b437f73fbe0a8a9a209ff6f1ac287ba690b93e7c6391a32f551dd264d")


def predecessor_read(name):
    raw = (ROOT / name).read_bytes()
    if name == current.AUTHORITY:
        return current.inverse_authority(raw)
    if name in history.IDENTITIES:
        return history.workflow_predecessor(name, raw)
    return raw


def copy_predecessor(source, target):
    # This writes only the old test's own newly created temporary fixture.
    name = Path(source).relative_to(ROOT).as_posix()
    Path(target).write_bytes(predecessor_read(name))


def service_fixture_native(name, original):
    # Only the two record-linked native fixtures use actual committed bytes.
    # Every other fixture remains the original synthetic test input.
    from tools import capture_hia_native_service_preparation_products as observer
    roles = {observer.TABLE: "table", observer.POLICY: "policy"}
    if name not in roles:
        return original
    raw = (ROOT / name).read_bytes()
    current.require(current.pin(raw) == observer.CURRENT[roles[name]],
                    "complete service record native fixture differs")
    return raw


def service_fixture_record(base, alias):
    from tools import capture_hia_native_service_preparation_products as observer
    alias.chmod(0o644)
    raw = (ROOT / observer.DEVELOPMENT_RECORD).read_bytes()
    current.require(observer.record_current(raw) == raw,
                    "complete current development record fixture required")
    path = base / observer.DEVELOPMENT_RECORD
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    path.chmod(0o644)


def prior_scope(kind, *, workflow_inverse=None):
    bindings = dict(vars(current.prior))
    bindings.update(
        complete_common_authority=lambda raw: current.prior.complete_common_authority(current.inverse_authority(raw)),
        inverse_authority=lambda raw: current.prior.inverse_authority(current.inverse_authority(raw)))
    selected = current.retained_function(retained, "scope", RETAINED_SCOPE_PIN,
                                         {"current": SimpleNamespace(**bindings)})
    selected_inverse = None
    if workflow_inverse is not None:
        selected_inverse = lambda raw: workflow_inverse(history.workflow_predecessor(NORMAL, raw))
    return selected(kind, workflow_inverse=selected_inverse)


def scope(kind, *, service_products=False):
    current.require(kind in PINS and (not service_products or kind == "products"),
                    "registered service retained module required")
    name, size, digest = PINS[kind]
    raw = (ROOT / name).read_bytes()
    current.require(current.pin(raw) == (size, digest), "complete retained service test module changed")
    original = ast.parse(raw)
    selected = copy.deepcopy(original)
    dump = lambda node: ast.dump(node, include_attributes=False)
    replacements = []

    def replace(before, after, count=1):
        before, after = ast.parse(before).body[0], ast.parse(after).body[0]
        found = []
        for owner in ast.walk(selected):
            for _, values in ast.iter_fields(owner):
                if isinstance(values, list):
                    found.extend((values, index) for index, node in enumerate(values)
                                 if isinstance(node, ast.AST) and dump(node) == dump(before))
        current.require(len(found) == count, "retained service fixture selection differs: " + ast.unparse(before))
        for values, index in found:
            values[index] = copy.deepcopy(after)
        replacements.append((before, after, count))

    if kind in ("profile", "capture", "workflow"):
        replace("from tests.hia_front_word_c2_retained_scope import scope", "scope = _prior_scope")
    if kind == "profile":
        replace('cls.authority = (ROOT / "docs/HIA_NATIVE_SOURCE_AUTHORITY.json").read_bytes()',
                'cls.authority = _predecessor_read("docs/HIA_NATIVE_SOURCE_AUTHORITY.json")')
        replace("from tests.test_hia_c2_source_history import C2SourceHistoryTests",
                'C2SourceHistoryTests = _service_scope("history")["C2SourceHistoryTests"]')
    elif kind == "capture":
        replace("CURRENT_RAW = (ROOT / AUTHORITY).read_bytes()", "CURRENT_RAW = _predecessor_read(AUTHORITY)")
    elif kind == "workflow":
        replace("normal = (ROOT / WORKFLOW).read_bytes()", "normal = _predecessor_read(WORKFLOW)")
        replace("raw = (ROOT / name).read_bytes()", "raw = _predecessor_read(name)", 3)
        replace("raw = (ROOT / WORKFLOW).read_bytes()", "raw = _predecessor_read(WORKFLOW)")
    elif kind == "history":
        replace("shutil.copyfile(ROOT / name, target)", "_copy_predecessor(ROOT / name, target)")
        replace("raw = (ROOT / name).read_bytes()", "raw = _predecessor_read(name)", 2)
        replace("normal = (ROOT / history.NORMAL_WORKFLOW).read_bytes()", "normal = _predecessor_read(history.NORMAL_WORKFLOW)")
    elif kind == "products":
        if not service_products:
            replace("authority = (ROOT / observer.AUTHORITY).read_bytes()", "authority = _predecessor_read(observer.AUTHORITY)")
        else:
            replace('raw = authority if name == observer.AUTHORITY else b"original synthetic source\\n"',
                    'raw = _service_fixture_native(name, authority if name == observer.AUTHORITY else b"original synthetic source\\n")')
            replace("alias.chmod(0o644)", "_service_fixture_record(cls.base, alias)")
        replace("raw = (ROOT / name).read_bytes()", "raw = _predecessor_read(name)")
    restored = copy.deepcopy(selected)
    for before, after, count in reversed(replacements):
        found = []
        for owner in ast.walk(restored):
            for _, values in ast.iter_fields(owner):
                if isinstance(values, list):
                    found.extend((values, index) for index, node in enumerate(values)
                                 if isinstance(node, ast.AST) and dump(node) == dump(after))
        current.require(len(found) == count, "retained service fixture inverse inventory differs")
        for values, index in found:
            values[index] = copy.deepcopy(before)
    current.require(dump(restored) == dump(original), "whole retained service test AST inverse differs")
    namespace = {"__name__": "tests._service_retained_" + kind + ("_1911" if service_products else ""),
                 "__file__": str(ROOT / name), "__package__": "tests",
                 "_prior_scope": prior_scope, "_service_scope": scope,
                 "_predecessor_read": predecessor_read, "_copy_predecessor": copy_predecessor,
                 "_service_fixture_native": service_fixture_native,
                 "_service_fixture_record": service_fixture_record}
    if service_products:
        # Reuse every original product-custody refusal at the explicit new
        # domain as well as the original 1910 domain. These are synthetic data.
        from tools import capture_hia_native_service_preparation_products as observer
        module = ModuleType("tools._service_product_control_observer")
        observer.selected_scope(vars(module))
        namespace["_service_observer"] = module
        expected = ast.parse("from tools import capture_hia_native_preparation_products as observer").body[0]
        found = [index for index, node in enumerate(selected.body) if dump(node) == dump(expected)]
        current.require(len(found) == 1, "service product fixture observer selection differs")
        index = found[0]
        before_observer = copy.deepcopy(selected)
        selected.body[index] = ast.parse("observer = _service_observer").body[0]
        restored = copy.deepcopy(selected)
        restored.body[index] = expected
        current.require(dump(restored) == dump(before_observer),
                        "service observer selection inverse differs")
        selected = current.replace_constants(selected, (
            (1910, 1911, 2), (1912, 1913, 1),
            ("inline-read-guarded-word-c2-v1", current.PROFILE, 1)))
    exec(compile(ast.fix_missing_locations(selected), str(ROOT / name), "exec"), namespace)
    return namespace
