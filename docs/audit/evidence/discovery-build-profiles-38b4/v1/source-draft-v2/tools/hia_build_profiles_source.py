"""Project fixed build discovery from its actual source data.

Only the reviewed function shapes and data expressions below are admitted.
No producer, CLI policy, compiler, linker, or module body is executed here.
This is a bounded source projection, not an attestation of arbitrary Python
module side effects or of the code executing elsewhere in the process.
"""
from __future__ import annotations

import ast
import hashlib

DATA_SOURCES = (
    "hepta/hia_program_native.py",
    "hepta/hia_program_selfhost.py",
    "hepta/hia_program_aarch64_direct.py",
    "hepta/hia_arm64_scalar.py",
    "hepta/hia_android_arm64_scalar.py",
)

_FUNCTIONS = {
    ("hia_core_api", "build_profiles"):
        "0206db59a698562c6a4b52412373b709aab840bacb633f1e13a0383d55e62785",
    ("hia_arm64_scalar", "macos_arm64_scalar_object_profile"):
        "f5830833821763b889bd9c500fb13903a594610aeffc931d0afce8eb68cca3ef",
    ("hia_android_arm64_scalar", "android_arm64_scalar_object_profile"):
        "27216fb33a50fc899cc187e4dcd0c5c9b5998dd2589114c97b28b501da9c9d97",
}
_DECLARATIONS = {
    "hia_core_api": ("BUILD_BACKENDS", "BUILD_TARGETS", "_BUILD_TARGET_BY_BACKEND"),
    "hia_program_native": (
        "PROFILE", "TARGET", "CORE_SCHEMAS", "SUPPORTED_OPCODES", "IMPORTS",
        "MAX_TEXT_BYTES", "MAX_ARTIFACT_BYTES"),
    "hia_program_selfhost": (
        "PROFILE", "TARGET", "IMPORTS", "MAX_SOURCE_BYTES", "MAX_INPUT_BYTES",
        "MAX_OBJECT_BYTES"),
    "hia_program_aarch64_direct": (
        "PROFILE", "TARGET", "CORE_SCHEMAS", "SUPPORTED_OPCODES", "IMPORTS",
        "MAX_TEXT_BYTES", "MAX_ARTIFACT_BYTES"),
    "hia_arm64_scalar": (
        "PROFILE", "TARGET", "CORE_SCHEMA", "WIDTHS", "OPCODES", "MAX_PARAMS",
        "MAX_OPERATIONS"),
    "hia_android_arm64_scalar": ("PROFILE", "TARGET", "EM_AARCH64"),
    "hia_opcodes": ("WORD_LOADS", "WORD_STORES", "WORD_MEMORY"),
    "hia_agent_assembly": ("CORE_SCHEMAS", "WIRE_HEADER"),
    "hia_schema": (
        "SCHEMA_V6", "SCHEMA_V7", "SCHEMA_V8", "SCHEMA_V9",
        "COMPOSITE_SCHEMA", "COMPOSITE_SCHEMA_V2", "COMPOSITE_SCHEMA_V3",
        "COMPOSITE_SCHEMA_V4", "COMPOSITE_PROFILE", "COMPOSITE_PROFILE_V2",
        "COMPOSITE_PROFILE_V3", "COMPOSITE_PROFILE_V4",
        "COMPOSITE_PROFILES", "COMPOSITE_SCHEMAS"),
}
_IMPORTS = {
    "hia_program_native": {"WORD_MEMORY": ("hia_opcodes", "WORD_MEMORY")},
    "hia_android_arm64_scalar": {
        name: ("hia_arm64_scalar", name)
        for name in ("CORE_SCHEMA", "WIDTHS", "OPCODES", "MAX_PARAMS", "MAX_OPERATIONS")
    },
    "hia_agent_assembly": {
        name: ("hia_schema", name)
        for name in ("SCHEMA_V6", "SCHEMA_V7", "SCHEMA_V8", "SCHEMA_V9")
    },
}

_IMPORT_FORMS = {
    ("hia_program_native", "hia_opcodes", 1):
        "from .hia_opcodes import WORD_LOADS, WORD_STORES, WORD_MEMORY",
    ("hia_android_arm64_scalar", "hia_arm64_scalar", 1):
        "from .hia_arm64_scalar import CORE_SCHEMA, WIDTHS, OPCODES, MAX_PARAMS, "
        "MAX_OPERATIONS, MAX_OBJECT_BYTES, MacOSArm64ScalarRejected, _checked_scalar, "
        "_lower_checked_scalar_a64, _require_hosted_selection, _source_snapshot",
    ("hia_agent_assembly", "hia_schema", 1):
        "from .hia_schema import SCHEMA_V6, SCHEMA_V7, SCHEMA_V8, SCHEMA_V9, supports_feature",
    ("hia_opcodes", "types", 0): "from types import MappingProxyType",
    ("hia_schema", "types", 0): "from types import MappingProxyType",
}


def _shape(node):
    # Stable named-field form, including every nonempty field and constant.
    if isinstance(node, ast.AST):
        fields = []
        for name, value in ast.iter_fields(node):
            if value is None and getattr(type(node), name, ...) is None:
                continue
            if isinstance(value, list) and not value:
                continue
            fields.append(name + "=" + _shape(value))
        return type(node).__name__ + "(" + ", ".join(fields) + ")"
    if isinstance(node, list):
        return "[" + ", ".join(_shape(value) for value in node) + "]"
    return repr(node)


def _same(node, expression):
    return _shape(node) == _shape(ast.parse(expression, mode="eval").body)


def _reject(message):
    raise ValueError("unsupported fixed build-profile source: " + message)


class _Owner:
    def __init__(self, module):
        self.module = module


class _Reader:
    def __init__(self, base, check_bindings):
        self.base, self.check_bindings = base, check_bindings
        self.trees, self.allowed, self.values, self.active = {}, {}, {}, set()

    def tree(self, module):
        if module not in _DECLARATIONS:
            _reject("data owner " + module)
        if module not in self.trees:
            self.trees[module] = ast.parse(
                (self.base / "hepta" / (module + ".py")).read_text())
            self.allowed[module] = {}
        return self.trees[module]

    def imported(self, module, name, source, original, *, level=1):
        tree = self.tree(module)
        matches = [node for node in tree.body if isinstance(node, ast.ImportFrom)
                   and node.module == source and node.level == level
                   and any(alias.name == original and (alias.asname or alias.name) == name
                           for alias in node.names)]
        if len(matches) != 1:
            _reject("one explicit data import required: " + module + "." + name)
        form = _IMPORT_FORMS.get((module, source, level))
        if form is None or _shape(matches[0]) != _shape(ast.parse(form).body[0]):
            _reject("complete data import differs: " + module + "." + name)
        self.allowed[module][name] = matches[0]

    def constant(self, module, name):
        key = (module, name)
        if key in self.values:
            return self.values[key]
        if key in self.active:
            _reject("cyclic constant " + module + "." + name)
        self.active.add(key)
        tree = self.tree(module)
        imported = _IMPORTS.get(module, {}).get(name)
        if imported is not None:
            source, original = imported
            self.imported(module, name, source, original)
            value = self.constant(source, original)
        else:
            if name not in _DECLARATIONS[module]:
                _reject("constant " + module + "." + name)
            matches = [node for node in tree.body if isinstance(node, ast.Assign)
                       and any(isinstance(target, ast.Name) and target.id == name
                               for target in node.targets)]
            if (len(matches) != 1 or len(matches[0].targets) != 1
                    or not isinstance(matches[0].targets[0], ast.Name)):
                _reject("one constant declaration required: " + module + "." + name)
            self.allowed[module][name] = matches[0]
            value = self.expression(matches[0].value, module, {})
        self.active.remove(key)
        self.values[key] = value
        return value

    def function(self, module, name):
        tree = self.tree(module)
        matches = [node for node in tree.body if isinstance(node, ast.FunctionDef)
                   and node.name == name]
        if (len(matches) != 1 or hashlib.sha256(_shape(matches[0]).encode()).hexdigest()
                != _FUNCTIONS.get((module, name))):
            _reject("complete function shape " + module + "." + name)
        self.allowed[module][name] = matches[0]
        return matches[0]

    def finish(self):
        for module, tree in self.trees.items():
            self.check_bindings(tree, self.allowed[module])

    def expression(self, node, module, bindings):
        if isinstance(node, ast.Constant) and type(node.value) in (str, int, bool, type(None)):
            if type(node.value) is int and not 0 <= node.value < (1 << 64):
                _reject("integer outside unsigned 64-bit domain")
            return node.value
        if isinstance(node, ast.Name):
            return bindings[node.id] if node.id in bindings else self.constant(module, node.id)
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
            owner = bindings.get(node.value.id)
            if type(owner) is _Owner:
                return self.constant(owner.module, node.attr)
        if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
            values = [self.expression(item, module, bindings) for item in node.elts]
            return values if isinstance(node, ast.List) else tuple(values) if isinstance(node, ast.Tuple) else set(values)
        if isinstance(node, ast.Dict):
            result = {}
            for key, item in zip(node.keys, node.values):
                if key is None:
                    _reject("dictionary expansion")
                name = self.expression(key, module, bindings)
                if type(name) is not str or name in result:
                    _reject("unique string dictionary keys required")
                result[name] = self.expression(item, module, bindings)
            return result
        if isinstance(node, ast.Subscript):
            parent = self.expression(node.value, module, bindings)
            index = self.expression(node.slice, module, bindings)
            if ((type(parent) in (list, tuple) and type(index) is int and 0 <= index < len(parent))
                    or (type(parent) is dict and type(index) is str and index in parent)):
                return parent[index]
            _reject("data subscript")
        if isinstance(node, ast.BinOp):
            left = self.expression(node.left, module, bindings)
            right = self.expression(node.right, module, bindings)
            if type(node.op) in (ast.BitOr, ast.BitAnd) and type(left) in (set, frozenset) and type(right) in (set, frozenset):
                return left | right if isinstance(node.op, ast.BitOr) else left & right
            if isinstance(node.op, ast.Add) and type(left) is str and type(right) is str:
                return left + right
            if type(left) is int and type(right) is int:
                if isinstance(node.op, ast.Mult):
                    result = left * right
                elif isinstance(node.op, ast.LShift) and right < 64:
                    result = left << right
                else:
                    _reject("integer data operator")
                if not 0 <= result < (1 << 64):
                    _reject("integer data overflow")
                return result
            _reject("data operator")
        if isinstance(node, ast.Compare) and len(node.ops) == 1 and isinstance(node.ops[0], ast.Eq):
            left = self.expression(node.left, module, bindings)
            right = self.expression(node.comparators[0], module, bindings)
            if type(left) is not str or type(right) is not str:
                _reject("string equality required")
            return left == right
        if isinstance(node, ast.IfExp):
            condition = self.expression(node.test, module, bindings)
            if type(condition) is not bool:
                _reject("boolean data condition")
            return self.expression(node.body if condition else node.orelse, module, bindings)
        # Three exact schema enumerations, not a general comprehension interpreter.
        for stop in (9, 10):
            expression = "frozenset(f'hepta.hia.program.v{v}' for v in range(1, " + str(stop) + "))"
            if _same(node, expression):
                self.allowed[module]["frozenset"] = None
                self.allowed[module]["range"] = None
                return frozenset("hepta.hia.program.v" + str(v) for v in range(1, stop))
        if _same(node, "['hepta.hia.program.v' + str(v) for v in range(6, 10)]"):
            self.allowed[module]["str"] = None
            self.allowed[module]["range"] = None
            return ["hepta.hia.program.v" + str(v) for v in range(6, 10)]
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and len(node.args) == 1 and not node.keywords
                and node.func.id in ("sorted", "set", "frozenset", "MappingProxyType")):
            name = node.func.id
            if name == "MappingProxyType":
                self.imported(module, name, "types", name, level=0)
            else:
                self.allowed[module][name] = None
            value = self.expression(node.args[0], module, bindings)
            if type(value) not in (list, tuple, set, frozenset, dict):
                _reject("data collection required")
            if name == "MappingProxyType":
                if type(value) is not dict:
                    _reject("mapping literal required")
                return value
            if any(type(item) is not str for item in value):
                _reject("string collection required")
            if name == "sorted":
                return sorted(value)
            return set(value) if name == "set" else frozenset(value)
        _reject("expression " + type(node).__name__)


def build_profiles_from_source(base, check_bindings):
    """Project the three fixed function bodies from their actual AST nodes.

    The complete shapes bind each loop, field selection, update and default.
    This function does not interpret arbitrary statements or call a producer.
    """
    reader = _Reader(base, check_bindings)
    module = "hia_core_api"
    fn = reader.function(module, "build_profiles")
    reader.allowed[module]["RuntimeError"] = None
    bindings = {
        "native": _Owner("hia_program_native"),
        "selfhost": _Owner("hia_program_selfhost"),
        "aarch64": _Owner("hia_program_aarch64_direct"),
        "ASSEMBLY_SCHEMAS": reader.constant("hia_agent_assembly", "CORE_SCHEMAS"),
        "WIRE_HEADER": reader.constant("hia_agent_assembly", "WIRE_HEADER"),
        "COMPOSITE_SCHEMAS": reader.constant("hia_schema", "COMPOSITE_SCHEMAS"),
    }
    # Positions are covered by the complete function shape above, including
    # all import statements and every statement before and after the loops.
    profiles = reader.expression(fn.body[8].value, module, bindings)
    platform_loop = fn.body[9]
    platform_sources = {
        "macos_arm64_scalar_object_profile": "hia_arm64_scalar",
        "android_arm64_scalar_object_profile": "hia_android_arm64_scalar",
    }
    selector = platform_loop.body[1].value
    selected_fields = reader.expression(selector.generators[0].iter, module, {})
    for pair in platform_loop.iter.elts:
        backend = reader.expression(pair.elts[0], module, {})
        name = pair.elts[1].id
        producer_module = platform_sources[name]
        producer = reader.function(producer_module, name)
        declared = reader.expression(producer.body[1].value, producer_module, {})
        profiles[backend] = {key: declared[key] for key in selected_fields}
        profiles[backend].update(reader.expression(
            platform_loop.body[2].value.args[0], module, bindings))
    common_loop = fn.body[10]
    targets = reader.constant(module, "_BUILD_TARGET_BY_BACKEND")
    for backend in reader.constant(module, "BUILD_BACKENDS"):
        row = profiles[backend]
        if row["target"] != targets[backend]:
            _reject("build target descriptor differs from dispatch: " + backend)
        scope = {**bindings, "backend": backend, "row": row}
        row.update(reader.expression(common_loop.body[2].value.args[0], module, scope))
        for statement in common_loop.body[3:5]:
            key, default = [reader.expression(value, module, scope)
                            for value in statement.value.args]
            row.setdefault(key, default)
    reader.finish()
    return profiles



