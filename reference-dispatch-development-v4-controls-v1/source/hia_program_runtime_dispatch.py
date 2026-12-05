"""Explicit static opcode metadata for independently initialized VM entries.

This is not a verifier, an execution receipt, or a global cache. The ordinary
runtime module and its operation bodies are unchanged. Only an exact prepared
immutable program may opt in; dynamic bindings retain the original path.
"""
from __future__ import annotations

import ast
import copy
from hashlib import sha256
from pathlib import Path
from types import CodeType, FunctionType, MappingProxyType, MethodType

from . import hia_program_runtime as _runtime
from . import hia_program_runtime_prepared as _metadata

_RUNTIME_SHA256 = "b03a46457d90500075b917eb63f809a0dec0c926226b0cd7c6af7f62c0f10097"
_RUNTIME_PATH = Path(__file__).resolve().with_name("hia_program_runtime.py")
_RUNTIME_BYTES = _RUNTIME_PATH.read_bytes()
_MACHINE = _runtime._Machine
_METHOD_NAMES = ("__init__", "operation", "invoke")
_METHODS = tuple(vars(_MACHINE)[name] for name in _METHOD_NAMES)
_CODES = tuple(method.__code__ for method in _METHODS)
_DEFAULTS = tuple((method.__defaults__, method.__kwdefaults__) for method in _METHODS)
_PREPARED = _metadata._PreparedRuntimeProgram
_AS_DICT = _PREPARED.as_dict
_AS_DICT_CODE = _AS_DICT.__code__
_PROGRAM_GUARD = _metadata._ordinary_default_program
_PROGRAM_GUARD_CODE = _PROGRAM_GUARD.__code__
_LOADS, _STORES = _runtime.WORD_LOADS, _runtime.WORD_STORES
_LOAD_VALUES, _STORE_VALUES = dict(_LOADS), dict(_STORES)


def _constant_signature(value):
    kind = type(value)
    if kind is CodeType:
        return (CodeType, _code_signature(value))
    if kind is slice:
        return (slice, _constant_signature(value.start),
                _constant_signature(value.stop), _constant_signature(value.step))
    if kind is tuple:
        return (tuple, tuple(_constant_signature(item) for item in value))
    if kind is frozenset:
        return (frozenset, frozenset(_constant_signature(item) for item in value))
    if kind is dict:
        return (dict, frozenset((_constant_signature(key), _constant_signature(item))
                               for key, item in value.items()))
    if kind in (type(None), bool, int, float, complex, str, bytes, type(Ellipsis)):
        return (kind, value)
    return ("unsupported literal type", kind, id(value))


def _code_signature(code):
    return (
        code.co_code,
        tuple(_constant_signature(value) for value in code.co_consts),
        code.co_names, code.co_varnames, code.co_freevars, code.co_cellvars,
        code.co_argcount, code.co_posonlyargcount, code.co_kwonlyargcount,
        code.co_nlocals, code.co_stacksize, code.co_flags, code.co_exceptiontable,
    )


def _source_methods():
    if (sha256(_RUNTIME_BYTES).hexdigest() != _RUNTIME_SHA256
            or Path(_runtime.__file__).resolve() != _RUNTIME_PATH
            or type(_LOADS) is not MappingProxyType
            or type(_STORES) is not MappingProxyType):
        return None
    tree = ast.parse(_RUNTIME_BYTES)
    classes = [node for node in tree.body
               if isinstance(node, ast.ClassDef) and node.name == "_Machine"]
    if len(classes) != 1:
        return None
    methods = {node.name: node for node in classes[0].body
               if isinstance(node, ast.FunctionDef) and node.name in _METHOD_NAMES}
    module_code = compile(_RUNTIME_BYTES, str(_RUNTIME_PATH), "exec", dont_inherit=True)
    class_code = next(value for value in module_code.co_consts
                      if type(value) is CodeType and value.co_name == "_Machine")
    for name, actual in zip(_METHOD_NAMES, _METHODS):
        if (name not in methods or type(actual) is not FunctionType
                or actual.__globals__ is not _runtime.__dict__
                or actual.__closure__ is not None):
            return None
        expected = next(value for value in class_code.co_consts
                        if type(value) is CodeType and value.co_name == name)
        defaults = tuple(ast.literal_eval(value) for value in methods[name].args.defaults) or None
        keywords = {arg.arg: ast.literal_eval(value)
                    for arg, value in zip(methods[name].args.kwonlyargs,
                                          methods[name].args.kw_defaults)
                    if value is not None} or None
        if (_code_signature(actual.__code__) != _code_signature(expected)
                or _constant_signature(actual.__defaults__) != _constant_signature(defaults)
                or _constant_signature(actual.__kwdefaults__) != _constant_signature(keywords)):
            return None
    # Keep immutable source bytes between preparations, not a permanently
    # reachable AST graph that every ordinary full collection must traverse.
    return MappingProxyType({name: ast.unparse(node).encode()
                             for name, node in methods.items()})


_TREES = _source_methods()


def _ordinary_bindings():
    if (_TREES is None or _runtime._Machine is not _MACHINE
            or _PREPARED.as_dict is not _AS_DICT or _AS_DICT.__code__ is not _AS_DICT_CODE
            or _metadata._ordinary_default_program is not _PROGRAM_GUARD
            or _PROGRAM_GUARD.__code__ is not _PROGRAM_GUARD_CODE
            or _runtime.WORD_LOADS is not _LOADS or _runtime.WORD_STORES is not _STORES
            or _LOADS != _LOAD_VALUES or _STORES != _STORE_VALUES):
        return False
    namespace = vars(_MACHINE)
    if (_MACHINE.__getattribute__ is not object.__getattribute__
            or "__getattr__" in namespace):
        return False
    return all(namespace.get(name) is method and method.__code__ is code
               and method.__defaults__ is defaults[0]
               and method.__kwdefaults__ is defaults[1]
               for name, method, code, defaults in zip(
                   _METHOD_NAMES, _METHODS, _CODES, _DEFAULTS))


def _ordinary_program(program):
    return (type(program) is _PREPARED and _ordinary_bindings()
            and _PROGRAM_GUARD(program._program)
            and _metadata._REFERENCE_CANONICAL_FIELD.__get__(
                program._program, _metadata._PROGRAM_TYPE) == program._canonical
            and _metadata._REFERENCE_STRUCTURED_FIELD.__get__(
                program._program, _metadata._PROGRAM_TYPE) == program._structured)


def _ast_bytes(nodes):
    return ast.dump(ast.Module(body=nodes, type_ignores=[]),
                    include_attributes=False).encode()


def _operation_parts():
    tree = ast.parse(_TREES["operation"]).body[0]
    candidates = [node for node in tree.body if isinstance(node, ast.If)
                  and ast.unparse(node.test).startswith("self.scalar_reference is not None")]
    if len(candidates) != 1:
        raise ValueError("the fixed operation dispatch relation changed")
    native = candidates[0]
    if len(native.orelse) != 1 or not isinstance(native.orelse[0], ast.If):
        raise ValueError("the fixed package dispatch relation changed")
    package = native.orelse[0]
    if ast.unparse(package.test) != "package_scalar is not None":
        raise ValueError("the fixed package binding changed")
    branches = []
    node = package.orelse[0]
    while isinstance(node, ast.If):
        branches.append((node.test, node.body))
        if len(node.orelse) == 1 and isinstance(node.orelse[0], ast.If):
            node = node.orelse[0]
        else:
            fallback = node.orelse
            break
    position = tree.body.index(native)
    return tree, native, package, tree.body[:position], tree.body[position + 1:], branches, fallback


def _comparison_body(branch, opcode):
    """Specialize only exact int operands; retain the complete old fallback."""
    if (len(branch) != 2 or ast.unparse(branch[0]) != "a, b = args"
            or not isinstance(branch[1], ast.Assign)
            or ast.unparse(branch[1].targets[0]) != "result"):
        raise ValueError("the fixed comparison body changed")
    value = branch[1].value
    if not isinstance(value, ast.List) or len(value.elts) != 1:
        raise ValueError("the fixed comparison lookup changed")
    selection = value.elts[0]
    if isinstance(selection, ast.IfExp):
        # The current whole-source pin admits this one exact builtin-only
        # successor. Retain the complete current assignment as the fallback;
        # a selected prepared instruction may fold only its immutable opcode.
        expected = ast.parse("(a == b if op == 'compare.eq' else a != b if op == 'compare.ne' else a < b if op == 'compare.lt' else a <= b if op == 'compare.le' else a > b if op == 'compare.gt' else a >= b) if 0 .__class__.__class__(op) is ''.__class__ and 0 .__class__.__class__(a) is 0 .__class__ and (0 .__class__.__class__(b) is 0 .__class__) and (op in {'compare.eq', 'compare.ne', 'compare.lt', 'compare.le', 'compare.gt', 'compare.ge'}) else {'compare.eq': a == b, 'compare.ne': a != b, 'compare.lt': a < b, 'compare.le': a <= b, 'compare.gt': a > b, 'compare.ge': a >= b}[op]", mode="eval").body
        if ast.dump(selection, include_attributes=False) != ast.dump(expected, include_attributes=False):
            raise ValueError("the fixed builtin comparison guard changed")
        selection = selection.orelse
    if (not isinstance(selection, ast.Subscript)
            or ast.unparse(selection.slice) != "op"
            or not isinstance(selection.value, ast.Dict)):
        raise ValueError("the fixed comparison lookup changed")
    table = selection.value
    names = tuple(ast.literal_eval(key) for key in table.keys)
    if names != ("compare.eq", "compare.ne", "compare.lt", "compare.le",
                 "compare.gt", "compare.ge") or opcode not in names:
        raise ValueError("unknown fixed comparison opcode")
    selected = copy.deepcopy(branch[1])
    selected.value = ast.List(elts=[copy.deepcopy(table.values[names.index(opcode)])],
                              ctx=ast.Load())
    guarded = ast.If(
        test=ast.parse("_builtin_type(a) is _builtin_int and "
                       "_builtin_type(b) is _builtin_int", mode="eval").body,
        body=[selected], orelse=[copy.deepcopy(branch[1])])
    body = [copy.deepcopy(branch[0]), guarded]
    if _ast_bytes([body[0]] + guarded.orelse) != _ast_bytes(branch):
        raise ValueError("the original comparison fallback changed")
    return body


_STATIC_ARITHMETIC = frozenset((
    "int.add.checked", "int.add.wrap", "int.sub.checked", "int.sub.wrap",
    "int.mul.checked", "int.mul.wrap", "int.shl.checked", "int.shr.checked",
    "bit.and", "bit.or", "bit.xor",
))


def _opcode_body(branch, opcode):
    """Fold only exact opcode-derived choices; keep all selected expressions."""
    if opcode not in _STATIC_ARITHMETIC:
        raise ValueError("unknown static arithmetic opcode")
    decisions = {
        "kind == 'add'": opcode.split(".")[1] == "add",
        "kind == 'sub'": opcode.split(".")[1] == "sub",
        "op.endswith('checked')": opcode.endswith("checked"),
        "op == 'int.shl.checked'": opcode == "int.shl.checked",
        "op == 'bit.and'": opcode == "bit.and",
        "op == 'bit.or'": opcode == "bit.or",
    }
    class Choices(ast.NodeTransformer):
        count = 0
        def visit_Assign(self, node):
            if (len(node.targets) == 1 and ast.unparse(node.targets[0]) == "kind"
                    and ast.unparse(node.value) == "op.split('.')[1]"):
                self.count += 1
                node.value = ast.Constant(value=opcode.split(".")[1])
                return node
            return self.generic_visit(node)
        def visit_IfExp(self, node):
            text = ast.unparse(node.test)
            if text in decisions:
                self.count += 1
                return self.visit(node.body if decisions[text] else node.orelse)
            return self.generic_visit(node)
    transform = Choices()
    body = [transform.visit(copy.deepcopy(node)) for node in branch]
    expected = (3 if opcode.startswith("int.add.") else
                4 if opcode.startswith(("int.sub.", "int.mul.")) else
                1 if opcode.startswith(("int.shl.", "int.shr.")) or opcode == "bit.and" else 2)
    if transform.count != expected:
        raise ValueError("the fixed opcode-choice relation changed")
    return body, transform.count


def _reference_handler_relation(original, actual, prefix, kept, native, package,
                                branch, tail, ordinal):
    """Invert the complete reference handler to the actual admitted operation.

    Only immutable instruction-field reads and static opcode selection differ.
    The selected semantic statements, native/package path and every output
    validation statement are retained as complete ASTs, with no scalar fold.
    """
    # Independently reconstruct the fixed preamble from the original ordered
    # branch domain. Do not accept a caller's preamble length or a digest of
    # whatever preamble was emitted: either could hide additional effects.
    branches = []
    cursor = package.orelse[0]
    while isinstance(cursor, ast.If):
        branches.append((cursor.test, cursor.body))
        if len(cursor.orelse) == 1 and isinstance(cursor.orelse[0], ast.If):
            cursor = cursor.orelse[0]
        else:
            fallback = cursor.orelse
            break
    if ordinal < 0 or ordinal > len(branches):
        raise ValueError("reference branch ordinal is outside the original domain")
    selected_body = branches[ordinal][1] if ordinal < len(branches) else fallback
    if _ast_bytes(branch) != _ast_bytes(selected_body):
        raise ValueError("reference branch ordinal and original body disagree")
    word_positions = [index for index, (test, body) in enumerate(branches)
                      if ast.unparse(test) == "op in WORD_LOADS or op in WORD_STORES"]
    if len(word_positions) != 1:
        raise ValueError("reference original word-map boundary changed")
    guarded_words = ("\n        or WORD_LOADS is not _expected_loads"
                     "\n        or WORD_STORES is not _expected_stores"
                     if ordinal >= word_positions[0] else "")
    expected_preamble = ast.parse(
        "original, op, attrs, names, outputs, typ, scalar_op = prepared\n"
        "current = self.operation\n"
        "if (0 .__class__.__class__(current) is not _expected_bound_type\n"
        "        or current.__func__ is not _expected_operation\n"
        "        or current.__self__ is not self\n"
        "        or _expected_operation.__code__ is not _expected_code"
        + guarded_words + "):\n"
        "    return current(original, env, depth)\n"
    ).body
    preamble_length = len(expected_preamble)
    if _ast_bytes(actual.body[:preamble_length]) != _ast_bytes(expected_preamble):
        raise ValueError("reference metadata unpack or live-method guard changed")
    restored = copy.deepcopy(actual)
    selected = restored.body[preamble_length + len(kept)]
    if (not isinstance(selected, ast.If)
            or len(selected.orelse) != 1
            or not isinstance(selected.orelse[0], ast.If)):
        raise ValueError("reference handler dispatch structure changed")
    selected_package = selected.orelse[0]
    if (_ast_bytes(restored.body[preamble_length:preamble_length + len(kept)])
            != _ast_bytes(kept)
            or ast.dump(selected.test, include_attributes=False)
                != ast.dump(native.test, include_attributes=False)
            or _ast_bytes(selected.body) != _ast_bytes(native.body)
            or ast.dump(selected_package.test, include_attributes=False)
                != ast.dump(package.test, include_attributes=False)
            or _ast_bytes(selected_package.body) != _ast_bytes(package.body)
            or _ast_bytes(selected_package.orelse) != _ast_bytes(branch)
            or _ast_bytes(restored.body[preamble_length + len(kept) + 1:])
                != _ast_bytes(tail)):
        raise ValueError("reference handler changed an original semantic statement")
    selected_package.orelse = copy.deepcopy(package.orelse)
    # The removed reads address immutable fields of this exact instruction.
    # Reinsert only these five original assignment targets; retained reads,
    # result initialization and native/package selection come from actual.
    replaced = {"(op, attrs)", "names", "outputs", "typ", "scalar_op"}
    pending = iter(restored.body[preamble_length:preamble_length + len(kept)])
    restored_prefix = []
    for node in prefix:
        if isinstance(node, ast.Assign) and ast.unparse(node.targets[0]) in replaced:
            restored_prefix.append(copy.deepcopy(node))
        else:
            restored_prefix.append(next(pending))
    if next(pending, None) is not None:
        raise ValueError("reference handler retained an extra prefix statement")
    # The constructor added only the known metadata parameter and explicit
    # fixed-method guard defaults. These are never implicit call arguments.
    if (len(restored.args.args) != len(original.args.args) + 5
            or len(restored.args.defaults) != len(original.args.defaults) + 5
            or restored.args.args[1].arg != "prepared"
            or any(not isinstance(value, ast.Constant) or value.value is not None
                   for value in restored.args.defaults[-5:])
            or any(arg.annotation is not None or arg.type_comment is not None
                   for arg in restored.args.args[-5:])
            or [arg.arg for arg in restored.args.args[-5:]] != [
                "_expected_operation", "_expected_code", "_expected_bound_type",
                "_expected_loads", "_expected_stores"]):
        raise ValueError("reference handler signature changed")
    restored.name = original.name
    restored.args.args[1].arg = original.args.args[1].arg
    del restored.args.args[-5:]
    del restored.args.defaults[-5:]
    restored.body = restored_prefix + [selected] + copy.deepcopy(
        restored.body[preamble_length + len(kept) + 1:])
    if _ast_bytes([restored]) != _ast_bytes([original]):
        raise ValueError("reference handler does not invert to the complete original operation")
    return {
        "mode": "original-operation-reference.v1",
        "whole_original_operation_sha256": sha256(_ast_bytes([original])).hexdigest(),
        "whole_reference_handler_sha256": sha256(_ast_bytes([actual])).hexdigest(),
        "fixed_reference_preamble_sha256": sha256(_ast_bytes(expected_preamble)).hexdigest(),
        "original_prefix_sha256": sha256(_ast_bytes(prefix)).hexdigest(),
        "original_native_body_sha256": sha256(_ast_bytes(native.body)).hexdigest(),
        "original_package_body_sha256": sha256(_ast_bytes(package.body)).hexdigest(),
        "original_selected_body_sha256": sha256(_ast_bytes(branch)).hexdigest(),
        "original_result_tail_sha256": sha256(_ast_bytes(tail)).hexdigest(),
        "scalar_specializations": False,
    }


def _handler(parts, ordinal, branch, opcode=None, *, reference=False, _tree=False):
    if _tree and not reference:
        raise ValueError("only complete reference bodies expose a construction tree")
    if reference and opcode is not None:
        raise ValueError("reference handlers cannot specialize scalar expressions")
    tree, native, package, prefix, tail, unused, fallback = parts
    function = copy.deepcopy(tree)
    function.name = "_operation_metadata_" + str(ordinal)
    function.args.args[1].arg = "prepared"
    replaced = {"(op, attrs)", "names", "outputs", "typ", "scalar_op"}
    kept = []
    for node in prefix:
        if isinstance(node, ast.Assign) and ast.unparse(node.targets[0]) in replaced:
            continue
        kept.append(copy.deepcopy(node))
    word_branch = next(index for index, (test, body) in enumerate(parts[-2])
                       if ast.unparse(test) == "op in WORD_LOADS or op in WORD_STORES")
    # Earlier fixed opcode tests cannot be affected by either later word map.
    # Preserve the live word binding guard wherever it can affect dispatch.
    word_guard = ("" if ordinal < word_branch else
                  "\n        or WORD_LOADS is not _expected_loads"
                  "\n        or WORD_STORES is not _expected_stores")
    preamble = ast.parse(
        "original, op, attrs, names, outputs, typ, scalar_op = prepared\n"
        "current = self.operation\n"
        + ("if (0 .__class__.__class__(current) is not _expected_bound_type\n"
           if reference else "if (type(current) is not _expected_bound_type\n")
        +
        "        or current.__func__ is not _expected_operation\n"
        "        or current.__self__ is not self\n"
        "        or _expected_operation.__code__ is not _expected_code"
        + word_guard + "):\n"
        "    return current(original, env, depth)\n"
    ).body
    for name in ("_expected_operation", "_expected_code", "_expected_bound_type",
                 "_expected_loads", "_expected_stores"):
        function.args.args.append(ast.arg(arg=name))
        function.args.defaults.append(ast.Constant(value=None))
    comparison = opcode is not None and opcode.startswith("compare.")
    folded_choices = 0
    if opcode is None:
        selected_body = copy.deepcopy(branch)
    elif comparison:
        selected_body = _comparison_body(branch, opcode)
    else:
        selected_body, folded_choices = _opcode_body(branch, opcode)
    if comparison:
        for name in ("_builtin_type", "_builtin_int"):
            function.args.args.append(ast.arg(arg=name))
            function.args.defaults.append(ast.Constant(value=None))
    first, second = copy.deepcopy(native), copy.deepcopy(package)
    second.orelse = selected_body
    first.orelse = [second]
    function.body = preamble + kept + [first] + copy.deepcopy(tail)
    relation = {
        "branch": ordinal,
        "body_sha256": sha256(_ast_bytes(branch)).hexdigest(),
        "tail_sha256": sha256(_ast_bytes(tail)).hexdigest(),
    }
    if comparison:
        relation.update(
            specialization="exact-int-comparison.v1", opcode=opcode,
            original_fallback_sha256=sha256(_ast_bytes(
                [selected_body[0]] + selected_body[1].orelse)).hexdigest(),
            selected_body_sha256=sha256(_ast_bytes(selected_body)).hexdigest())
    elif opcode is not None:
        relation.update(
            specialization="static-opcode-expressions.v1", opcode=opcode,
            folded_choices=folded_choices,
            selected_body_sha256=sha256(_ast_bytes(selected_body)).hexdigest())
    reviewed_body = (branch if opcode is None else
                     _comparison_body(branch, opcode) if comparison else
                     _opcode_body(branch, opcode)[0])
    if (_ast_bytes(second.orelse) != _ast_bytes(reviewed_body)
            or _ast_bytes(function.body[-len(tail):]) != _ast_bytes(tail)):
        raise ValueError("operation body or result validation was changed")
    if reference:
        relation["reference"] = _reference_handler_relation(
            tree, function, prefix, kept, native, package, branch, tail, ordinal)
    if _tree:
        return function, MappingProxyType(relation)
    local = {}
    module = ast.fix_missing_locations(ast.Module(body=[function], type_ignores=[]))
    exec(compile(module, "<explicit-prepared-vm-operation>", "exec"),
         _runtime.__dict__, local)
    actual = local[function.name]
    actual.__defaults__ = (_METHODS[1], _CODES[1], MethodType, _LOADS, _STORES)
    if comparison:
        actual.__defaults__ += (type, int)
    return actual, MappingProxyType(relation)


def _reference_scope(template):
    """Bound operation locals are released before the next original tick.

    Only names in the admitted original operation's local slots participate.
    Optional branch locals start as None so normal completion can release the
    complete selected scope in original slot order. Exceptions retain their
    active scope, as an ordinary operation traceback does.
    """
    names = set()

    class Stores(ast.NodeVisitor):
        def visit_Name(self, node):
            if isinstance(node.ctx, ast.Store):
                names.add(node.id)
        def visit_ListComp(self, node):
            pass
        visit_SetComp = visit_DictComp = visit_GeneratorExp = visit_ListComp
        def visit_ExceptHandler(self, node):
            if node.name is not None:
                names.add(node.name)
            self.generic_visit(node)

    for statement in template.body[3:]:
        Stores().visit(statement)
    fields = {"op", "attrs", "names", "outputs", "typ", "scalar_op"}
    names.update(fields)
    original_locals = _CODES[1].co_varnames[4:]
    if names - set(original_locals):
        raise ValueError("reference scope introduced a foreign operation local")
    ordered = tuple(name for name in original_locals if name in names)
    certain = set(fields)
    for statement in template.body[3:]:
        if isinstance(statement, ast.Assign):
            for target in statement.targets:
                for item in ast.walk(target):
                    if isinstance(item, ast.Name) and isinstance(item.ctx, ast.Store):
                        certain.add(item.id)
    optional = tuple(name for name in ordered if name not in certain)
    initialize = ([ast.Assign(
        targets=[ast.Name(id=name, ctx=ast.Store()) for name in optional],
        value=ast.Constant(value=None))] if optional else [])
    release = ast.Delete(targets=[
        ast.Name(id=name, ctx=ast.Del()) for name in ordered])
    return initialize, release


def _block_metadata_names(index):
    """Name only immutable prepared fields, never an operation's runtime values."""
    return tuple("_ref_meta_" + str(index) + "_" + field for field in
                 ("original", "op", "attrs", "names", "outputs", "typ", "scalar_op"))


def _block_metadata_aliases(nodes, index):
    names = dict(zip(
        ("original", "op", "attrs", "names", "outputs", "typ", "scalar_op"),
        _block_metadata_names(index)))

    class Alias(ast.NodeTransformer):
        def visit_Name(self, node):
            if node.id in names:
                if not isinstance(node.ctx, ast.Load):
                    raise ValueError("reference metadata is written by an operation")
                node.id = names[node.id]
            return node

    return [Alias().visit(copy.deepcopy(node)) for node in nodes]


class _ReferenceBlockProof:
    """Compose complete operations, independently inverting fixed-field aliases.

    The metadata consists only of ordinary frozen JSON and is already strongly
    retained by this plan. Its aliases can remain in the block frame; every
    operation-created value keeps its original ordered release before the next
    tick. This is not an optimization of scalar expressions or result checks.
    """
    def __init__(self, parts, templates):
        self.parts = parts
        tree, native, package, prefix, tail, branches, fallback = parts
        if any(isinstance(node, (ast.Return, ast.Yield, ast.YieldFrom,
                                 ast.Await, ast.Global, ast.Nonlocal, ast.Lambda))
               or (node is not tree and isinstance(
                   node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)))
               for node in ast.walk(tree)):
            raise ValueError("reference operation does not have a straight call scope")
        invoke = ast.parse(_TREES["invoke"]).body[0]
        loops = [node for node in ast.walk(invoke) if isinstance(node, ast.For)
                 and isinstance(node.target, ast.Name) and node.target.id == "ins"]
        expected_loop = ast.parse(
            "for ins in block['ops']:\n"
            "    self.tick()\n"
            "    self.operation(ins, env, depth)\n").body[0]
        if len(loops) != 1 or _ast_bytes(loops) != _ast_bytes([expected_loop]):
            raise ValueError("reference original instruction order changed")
        self.tick = copy.deepcopy(loops[0].body[0])
        kept = [node for node in prefix
                if not (isinstance(node, ast.Assign)
                        and ast.unparse(node.targets[0]) in {
                            "(op, attrs)", "names", "outputs", "typ", "scalar_op"})]
        checked = {}
        for ordinal, template in templates.items():
            branch = branches[ordinal][1] if ordinal < len(branches) else fallback
            receipt = _reference_handler_relation(
                tree, template, prefix, kept, native, package, branch, tail, ordinal)
            scope = _reference_scope(template)
            # Fixed JSON fields contain no operation-created value. Prove that
            # none is assigned or deleted by the selected complete semantics.
            for statement in template.body[3:]:
                if any(isinstance(node, ast.Name) and node.id in {
                        "original", "op", "attrs", "names", "outputs", "typ", "scalar_op"}
                       and not isinstance(node.ctx, ast.Load)
                       for node in ast.walk(statement)):
                    raise ValueError("reference semantics changes immutable metadata")
            checked[ordinal] = (
                _ast_bytes([template]), copy.deepcopy(template), scope, receipt)
        self.checked = MappingProxyType(checked)
        self.predicates = tuple(compile(ast.Expression(copy.deepcopy(test)),
                                       "<reference-block-opcode-proof>", "eval")
                                for test, body in branches)
        self.operation_sha256 = sha256(_ast_bytes([tree])).hexdigest()
        self.invoke_sha256 = sha256(_TREES["invoke"]).hexdigest()

    def check(self, actual, block, metadata, ordinals, block_index):
        # Reconstruct the actual signature independently of the producer's
        # alias helper. A field from another instruction cannot be admitted.
        field_names = ("original", "op", "attrs", "names", "outputs", "typ", "scalar_op")
        fixed_names = ("_expected_operation", "_expected_code", "_expected_bound_type",
                       "_expected_loads", "_expected_stores", "_builtin_type")
        expected_names = list(fixed_names)
        for index in range(len(block["ops"])):
            expected_names.extend("_ref_meta_" + str(index) + "_" + field
                                  for field in field_names)
        name = "_reference_block_" + str(block_index)
        expected_header = ast.parse(
            "def " + name + "(self, env, depth, "
            + ", ".join(item + "=None" for item in expected_names)
            + "):\n    pass\n").body[0]
        header = copy.deepcopy(actual)
        header.body = [ast.Pass()]
        if _ast_bytes([header]) != _ast_bytes([expected_header]):
            raise ValueError("reference block signature or identity changed")
        if len(metadata) != len(block["ops"]) or len(ordinals) != len(metadata):
            raise ValueError("reference block instruction count changed")
        if not metadata:
            if _ast_bytes(actual.body) != _ast_bytes([ast.Pass()]):
                raise ValueError("reference empty block gained an effect")
        elif len(actual.body) != 4 * len(metadata):
            raise ValueError("reference block gained or lost an instruction statement")
        relations = []
        for index, (instruction, record, ordinal) in enumerate(
                zip(block["ops"], metadata, ordinals)):
            op, attrs, outputs = instruction["op"], instruction["attrs"], instruction["out"]
            expected_record = (
                instruction, op, attrs, instruction["args"], outputs,
                outputs[0]["type"] if outputs else None,
                "cast." + attrs["mode"] if op == "int.cast" else op)
            if (type(record) is not tuple or len(record) != 7
                    or any(record[position] is not expected_record[position]
                           for position in range(6))
                    or type(record[6]) is not str or record[6] != expected_record[6]):
                raise ValueError("reference block metadata differs from the actual instruction")
            context = dict(_runtime.__dict__, op=op, attrs=attrs)
            selected = len(self.predicates)
            for candidate, predicate in enumerate(self.predicates):
                if eval(predicate, context):
                    selected = candidate
                    break
            if type(ordinal) is not int or ordinal != selected or ordinal not in self.checked:
                raise ValueError("reference block selected another original opcode branch")
            expected_bytes, template, scope, receipt = self.checked[ordinal]
            initialize, original_release = scope
            release = copy.deepcopy(original_release)
            release.targets = [node for node in release.targets
                               if node.id not in field_names]
            tick, current, guard, drop_current = actual.body[4 * index:4 * index + 4]
            if (_ast_bytes([tick]) != _ast_bytes([self.tick])
                    or _ast_bytes([drop_current]) != _ast_bytes(
                        ast.parse("del current").body)
                    or not isinstance(guard, ast.If)):
                raise ValueError("reference block tick, ordinal, or call lifetime changed")
            expected_guard = copy.deepcopy(template.body[2])
            expected_guard.body = [
                ast.Expr(value=copy.deepcopy(expected_guard.body[0].value))]
            expected_guard.body[0].value.args[0] = ast.Name(
                id="_ref_meta_" + str(index) + "_original", ctx=ast.Load())
            expected_guard.test.values[0].left = ast.parse(
                "_builtin_type(current)", mode="eval").body
            actual_guard = copy.deepcopy(guard)
            actual_guard.orelse = []
            if _ast_bytes([actual_guard]) != _ast_bytes([expected_guard]):
                raise ValueError("reference block live guard or exact-position fallback changed")
            if (len(guard.orelse) < len(initialize) + 1
                    or _ast_bytes(guard.orelse[:len(initialize)]) != _ast_bytes(initialize)
                    or _ast_bytes(guard.orelse[-1:]) != _ast_bytes([release])):
                raise ValueError("reference block operation-local lifetime changed")
            aliases = {"_ref_meta_" + str(index) + "_" + field: field
                       for field in field_names}

            class RestoreFields(ast.NodeTransformer):
                def visit_Name(inner, node):
                    if node.id in aliases:
                        if not isinstance(node.ctx, ast.Load):
                            raise ValueError("reference fixed alias is written or released")
                        node.id = aliases[node.id]
                    elif node.id in field_names or node.id.startswith("_ref_meta_"):
                        raise ValueError("reference metadata alias crosses an instruction")
                    return node

            semantic = [RestoreFields().visit(copy.deepcopy(node)) for node in
                        guard.orelse[len(initialize):-1]]
            restored_guard = copy.deepcopy(guard)
            restored_guard.body = [ast.Return(value=copy.deepcopy(guard.body[0].value))]
            restored_guard.orelse = []
            restored_guard.test.values[0].left = ast.parse(
                "0 .__class__.__class__(current)", mode="eval").body
            restored_guard = RestoreFields().visit(restored_guard)
            restored = copy.deepcopy(template)
            restored.body = [copy.deepcopy(template.body[0]),
                             copy.deepcopy(current), restored_guard] + semantic
            if _ast_bytes([restored]) != expected_bytes:
                raise ValueError("reference block changed an original operation statement")
            relations.append(MappingProxyType({
                "index": index, "opcode": op, "branch": ordinal,
                "reference_handler_sha256": receipt["whole_reference_handler_sha256"],
            }))
        return MappingProxyType({
            "mode": "original-operation-block-reference.v1",
            "whole_block_sha256": sha256(_ast_bytes([actual])).hexdigest(),
            "whole_original_operation_sha256": self.operation_sha256,
            "whole_original_invoke_sha256": self.invoke_sha256,
            "ordered_instructions": tuple(relations),
            "scalar_specializations": False,
        })


    def bind(self, actual, metadata, block_index):
        """Check the values actually bound to every admitted code parameter."""
        fields = ("original", "op", "attrs", "names", "outputs", "typ", "scalar_op")
        expected_names = ["self", "env", "depth",
                          "_expected_operation", "_expected_code", "_expected_bound_type",
                          "_expected_loads", "_expected_stores", "_builtin_type"]
        expected_defaults = [_METHODS[1], _CODES[1], MethodType,
                             _LOADS, _STORES, 0 .__class__.__class__]
        for index, record in enumerate(metadata):
            expected_names.extend("_ref_meta_" + str(index) + "_" + field
                                  for field in fields)
            expected_defaults.extend(record)
        if (type(actual) is not FunctionType
                or actual.__globals__ is not _runtime.__dict__
                or actual.__closure__ is not None or actual.__kwdefaults__ is not None
                or actual.__name__ != "_reference_block_" + str(block_index)
                or actual.__code__.co_argcount != len(expected_names)
                or actual.__code__.co_posonlyargcount != 0
                or actual.__code__.co_kwonlyargcount != 0
                or actual.__code__.co_varnames[:len(expected_names)] != tuple(expected_names)
                or type(actual.__defaults__) is not tuple
                or len(actual.__defaults__) != len(expected_defaults)
                or any(value is not expected for value, expected in
                       zip(actual.__defaults__, expected_defaults))):
            raise ValueError("reference block actual parameter binding changed")


def _reference_block(block, metadata, ordinals, templates, proof, block_index):
    """Bind fixed fields once; retain each original tick, operation, and release."""
    fields = ("original", "op", "attrs", "names", "outputs", "typ", "scalar_op")
    defaults = ["_expected_operation", "_expected_code", "_expected_bound_type",
                "_expected_loads", "_expected_stores", "_builtin_type"]
    for index in range(len(metadata)):
        defaults.extend(_block_metadata_names(index))
    function = ast.parse(
        "def _reference_block_" + str(block_index)
        + "(self, env, depth, " + ", ".join(name + "=None" for name in defaults)
        + "):\n    pass\n").body[0]
    body = []
    for index, ordinal in enumerate(ordinals):
        template = templates[ordinal]
        initialize, original_release = proof.checked[ordinal][2]
        release = copy.deepcopy(original_release)
        release.targets = [node for node in release.targets if node.id not in fields]
        guard = copy.deepcopy(template.body[2])
        guard.body = [ast.Expr(value=copy.deepcopy(guard.body[0].value))]
        guard.test.values[0].left = ast.parse(
            "_builtin_type(current)", mode="eval").body
        guard.orelse = copy.deepcopy(template.body[3:])
        guard = _block_metadata_aliases([guard], index)[0]
        guard.orelse = copy.deepcopy(initialize) + guard.orelse + [release]
        body.extend([ast.parse("self.tick()").body[0],
                     copy.deepcopy(template.body[1]), guard,
                     ast.parse("del current").body[0]])
    function.body = body or [ast.Pass()]
    relation = proof.check(function, block, metadata, ordinals, block_index)
    namespace = {}
    module = ast.fix_missing_locations(ast.Module(body=[function], type_ignores=[]))
    exec(compile(module, "<independent-vm-reference-block>", "exec"),
         _runtime.__dict__, namespace)
    actual = namespace[function.name]
    actual.__defaults__ = (
        _METHODS[1], _CODES[1], MethodType, _LOADS, _STORES,
        0 .__class__.__class__) + tuple(value for record in metadata for value in record)
    proof.bind(actual, metadata, block_index)
    return (actual, actual.__code__, actual.__defaults__, actual.__kwdefaults__), relation

class _ReferenceBlocks(ast.NodeTransformer):
    """Replace only the complete operation loop; leave every terminator intact."""
    def __init__(self, records):
        self.records = records
        self.loops = self.calls = 0
        self.original_loop = ast.parse(
            "for ins in block['ops']:\n"
            "    self.tick()\n"
            "    self.operation(ins, env, depth)\n").body[0]

    def replacement(self):
        lookup = ast.parse(
            "_ref_block, _ref_code, _ref_defaults, _ref_keywords = "
            + self.records + "\n").body[0]
        guarded = ast.parse(
            "if (_ref_block.__code__ is _ref_code\n"
            "        and _ref_block.__defaults__ is _ref_defaults\n"
            "        and _ref_block.__kwdefaults__ is _ref_keywords):\n"
            "    _ref_block(self, env, depth)\n"
            "else:\n"
            "    pass\n").body[0]
        guarded.orelse = [copy.deepcopy(self.original_loop)]
        return [lookup, guarded]

    def visit_For(self, node):
        if isinstance(node.target, ast.Name) and node.target.id == "ins":
            if _ast_bytes([node]) != _ast_bytes([self.original_loop]):
                raise ValueError("reference block original operation loop changed")
            self.loops += 1
            self.calls += 1
            return self.replacement()
        return self.generic_visit(node)

    def restore(self, function):
        expected = self.replacement()
        target = _ast_bytes([expected[0]])
        expected_pair = _ast_bytes(expected)
        original = self.original_loop

        class Restore(ast.NodeTransformer):
            count = 0
            def generic_visit(inner, node):
                for field, value in ast.iter_fields(node):
                    if isinstance(value, list):
                        changed = []
                        index = 0
                        while index < len(value):
                            item = value[index]
                            marker = (isinstance(item, ast.Assign)
                                      and isinstance(item.targets[0], ast.Tuple)
                                      and any(isinstance(part, ast.Name)
                                              and part.id == "_ref_block"
                                              for part in item.targets[0].elts))
                            if marker:
                                if (_ast_bytes([item]) != target
                                        or _ast_bytes(value[index:index + 2]) != expected_pair):
                                    raise ValueError("reference block lookup, guard, call, or fallback changed")
                                changed.append(copy.deepcopy(original))
                                inner.count += 1
                                index += 2
                            else:
                                changed.append(inner.visit(item) if isinstance(item, ast.AST) else item)
                                index += 1
                        setattr(node, field, changed)
                    elif isinstance(value, ast.AST):
                        setattr(node, field, inner.visit(value))
                return node

        inverse = Restore()
        restored = inverse.visit(copy.deepcopy(function))
        if inverse.count != 1:
            raise ValueError("reference block invocation has no unique complete inverse")
        return restored


class _ReferenceInstructions(ast.NodeTransformer):
    """Only select immutable operation metadata; keep live ticks and fallback.

    Records bind each compiled function's complete code/default identities.
    A changed reference function falls back to the current original operation;
    it never executes the changed derived body as a trusted reference.
    """
    def __init__(self, records):
        self.records = records
        self.loops = self.calls = 0

    def visit_For(self, node):
        if isinstance(node.target, ast.Name) and node.target.id == "ins":
            if ast.unparse(node.iter) != "block['ops']":
                raise ValueError("the reference instruction loop changed")
            self.loops += 1
            node.target = ast.parse(
                "_ref_handler, _ref_code, _ref_defaults, _ref_keywords, ins",
                mode="eval").body
            node.target.ctx = ast.Store()
            for item in node.target.elts:
                item.ctx = ast.Store()
            node.iter = ast.parse(self.records, mode="eval").body
        return self.generic_visit(node)

    def visit_Expr(self, node):
        if (isinstance(node.value, ast.Call)
                and isinstance(node.value.func, ast.Attribute)
                and isinstance(node.value.func.value, ast.Name)
                and node.value.func.value.id == "self"
                and node.value.func.attr == "operation"):
            if ast.unparse(node.value) != "self.operation(ins, env, depth)":
                raise ValueError("the reference operation call changed")
            self.calls += 1
            return ast.parse(
                "if (_ref_handler.__code__ is _ref_code\n"
                "        and _ref_handler.__defaults__ is _ref_defaults\n"
                "        and _ref_handler.__kwdefaults__ is _ref_keywords):\n"
                "    _ref_handler(self, ins, env, depth)\n"
                "else:\n"
                "    self.operation(ins[0], env, depth)\n"
            ).body[0]
        return self.generic_visit(node)

    def restore(self, function):
        """Undo only the two recorded edits, refusing any changed guard/call."""
        expected = _ReferenceInstructions(self.records).visit_Expr(
            ast.parse("self.operation(ins, env, depth)").body[0])
        expected_ast = ast.dump(expected, include_attributes=False)
        expected_records = ast.dump(ast.parse(self.records, mode="eval").body,
                                    include_attributes=False)
        expected_target = ast.parse(
            "_ref_handler, _ref_code, _ref_defaults, _ref_keywords, ins",
            mode="eval").body
        expected_target.ctx = ast.Store()
        for item in expected_target.elts:
            item.ctx = ast.Store()
        expected_target = ast.dump(expected_target, include_attributes=False)
        class Restore(ast.NodeTransformer):
            loops = calls = 0
            def visit_For(inner, node):
                if ast.dump(node.target, include_attributes=False) == expected_target:
                    if ast.dump(node.iter, include_attributes=False) != expected_records:
                        raise ValueError("reference instruction metadata source changed")
                    inner.loops += 1
                    node.target = ast.Name(id="ins", ctx=ast.Store())
                    node.iter = ast.parse("block['ops']", mode="eval").body
                return inner.generic_visit(node)
            def visit_If(inner, node):
                if ast.dump(node, include_attributes=False) == expected_ast:
                    inner.calls += 1
                    return ast.parse("self.operation(ins, env, depth)").body[0]
                return inner.generic_visit(node)
        inverse = Restore()
        restored = inverse.visit(copy.deepcopy(function))
        if (inverse.loops, inverse.calls) != (1, 1):
            raise ValueError("reference invocation has no unique complete inverse")
        return restored


class _Invocation(ast.NodeTransformer):
    def __init__(self):
        self.blocks = self.loops = self.calls = 0

    def visit_Assign(self, node):
        if (len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == "blocks"):
            if not isinstance(node.value, ast.DictComp):
                raise ValueError("the fixed block lookup changed")
            self.blocks += 1
            node.value = ast.parse("self._dispatch_functions[fn['name']][0]",
                                   mode="eval").body
        return self.generic_visit(node)

    def visit_For(self, node):
        if isinstance(node.target, ast.Name) and node.target.id == "ins":
            if ast.unparse(node.iter) != "block['ops']":
                raise ValueError("the fixed instruction loop changed")
            self.loops += 1
            node.target = ast.parse("handler, ins", mode="eval").body
            node.target.ctx = ast.Store()
            for item in node.target.elts:
                item.ctx = ast.Store()
            node.iter = ast.parse(
                "self._dispatch_functions[fn['name']][1][block['id']]",
                mode="eval").body
        return self.generic_visit(node)

    def visit_Call(self, node):
        if (isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id == "self" and node.func.attr == "operation"):
            if ast.unparse(node) != "self.operation(ins, env, depth)":
                raise ValueError("the fixed operation invocation changed")
            self.calls += 1
            return ast.parse("handler(self, ins, env, depth)", mode="eval").body
        return self.generic_visit(node)


def _invocation(*, reference=False):
    original = ast.parse(_TREES["invoke"]).body[0]
    if reference:
        transform = _ReferenceInstructions("self._dispatch_functions[fn['name']][1][block['id']]")
        function = transform.visit(copy.deepcopy(original))
        if ((transform.loops, transform.calls) != (1, 1)
                or _ast_bytes([transform.restore(function)]) != _ast_bytes([original])):
            raise ValueError("reference invocation changed original statements")
        assignments = [node for node in function.body if isinstance(node, ast.Assign)
                       and ast.unparse(node.targets[0]) == "blocks"]
        if len(assignments) != 1 or not isinstance(assignments[0].value, ast.DictComp):
            raise ValueError("reference invocation block metadata changed")
        assignments[0].value = ast.parse(
            "self._dispatch_functions[fn['name']][0]", mode="eval").body
    else:
        transform = _Invocation()
        function = transform.visit(original)
        if (transform.blocks, transform.loops, transform.calls) != (1, 1, 1):
            raise ValueError("the fixed invocation relation changed")
    function.body = ast.parse(
        "if not self._dispatch_plan._active(self, fn):\n"
        "    return self._dispatch_plan._original_invoke(self, fn, arguments, depth)\n"
    ).body + function.body
    # The instance binding is needed for nested calls only during this entry.
    # Release our exact binding on every root terminal, including exceptions,
    # so an otherwise unreachable machine is not retained until cyclic GC.
    original_body = function.body
    cleanup = ast.parse(
        "if depth == 0:\n"
        "    _entry_dispatch._release(self)\n"
    ).body
    function.body = ast.parse("_entry_dispatch = self._dispatch_plan").body + [
        ast.Try(body=original_body, handlers=[], orelse=[], finalbody=cleanup)]
    module = ast.fix_missing_locations(ast.Module(body=[function], type_ignores=[]))
    local = {}
    exec(compile(module, "<explicit-prepared-vm-invocation>", "exec"),
         _runtime.__dict__, local)
    return local["invoke"]


class RuntimeDispatch:
    """One immutable program's metadata; every machine still starts empty."""
    __slots__ = ("program", "document", "canonical", "structured", "functions",
                 "function_objects", "relations", "instruction_count", "_invoke", "reference",
                 "reference_blocks", "block_relations")

    def __setattr__(self, name, value):
        raise AttributeError("runtime dispatch metadata is read-only")

    def __delattr__(self, name):
        raise AttributeError("runtime dispatch metadata is read-only")

    def __init__(self, program, *, reference=False):
        if reference is not True and reference is not False:
            raise ValueError("reference mode must be an actual boolean")
        document = program.as_dict()
        values = {
            "program": program, "document": document,
            "canonical": program._canonical, "structured": program._structured,
        }
        parts = _operation_parts()
        branches, fallback = parts[-2:]
        comparison_branch = next(index for index, (test, body) in enumerate(branches)
                                 if ast.unparse(test) == "op.startswith('compare.')")
        predicates = tuple(compile(ast.Expression(copy.deepcopy(test)),
                                   "<static-opcode-metadata>", "eval")
                           for test, body in branches)
        handlers, relations, functions, originals = {}, [], {}, {}
        instructions = 0
        templates, block_inputs = {}, []
        for function in document["functions"]:
            blocks = MappingProxyType({block["id"]: block for block in function["blocks"]})
            records = {}
            for block in function["blocks"]:
                prepared = []
                ordinals = []
                for instruction in block["ops"]:
                    op, attrs = instruction["op"], instruction["attrs"]
                    outputs = instruction["out"]
                    context = dict(_runtime.__dict__, op=op, attrs=attrs)
                    selected = len(branches), fallback
                    for ordinal, (test, body) in enumerate(branches):
                        if eval(predicates[ordinal], context):
                            selected = ordinal, body
                            break
                    ordinal, body = selected
                    comparison = (op if not reference and (
                        ordinal == comparison_branch or op in _STATIC_ARITHMETIC) else None)
                    handler_key = ordinal, comparison
                    if handler_key not in handlers:
                        handlers[handler_key], relation = _handler(
                            parts, ordinal, body, comparison, reference=reference)
                        relations.append(relation)
                        if reference:
                            templates[ordinal], unused_relation = _handler(
                                parts, ordinal, body, reference=True, _tree=True)
                    metadata = (instruction, op, attrs, instruction["args"], outputs,
                                outputs[0]["type"] if outputs else None,
                                "cast." + attrs["mode"] if op == "int.cast" else op)
                    handler = handlers[handler_key]
                    prepared.append((handler, handler.__code__, handler.__defaults__,
                                     handler.__kwdefaults__, metadata) if reference else
                                    (handler, metadata))
                    instructions += 1
                    ordinals.append(ordinal)
                records[block["id"]] = tuple(prepared)
                if reference:
                    block_inputs.append((function["name"], block,
                                         tuple(row[-1] for row in prepared), tuple(ordinals)))
            functions[function["name"]] = blocks, MappingProxyType(records)
            originals[function["name"]] = function
        reference_blocks, block_relations = {}, []
        if reference:
            proof = _ReferenceBlockProof(parts, templates)
            for block_index, (name, block, metadata, ordinals) in enumerate(block_inputs):
                record, relation = _reference_block(
                    block, metadata, ordinals, templates, proof, block_index)
                reference_blocks.setdefault(name, {})[block["id"]] = record
                block_relations.append(relation)
        values.update(
            reference_blocks=MappingProxyType({
                name: MappingProxyType(blocks) for name, blocks in reference_blocks.items()}),
            block_relations=tuple(block_relations),
            functions=MappingProxyType(functions),
            function_objects=MappingProxyType(originals),
            relations=tuple(relations), instruction_count=instructions,
            _invoke=_invocation(reference=reference), reference=reference,
        )
        for name, value in values.items():
            object.__setattr__(self, name, value)

    def _valid(self, program):
        return (type(self) is RuntimeDispatch and _ordinary_program(program)
                and program is self.program
                and program._canonical == self.canonical
                and program._structured == self.structured
                and program.as_dict() is self.document)

    def _active(self, machine, function):
        return (type(machine) is _MACHINE and _ordinary_bindings()
                and function is self.function_objects.get(function["name"]))

    def _release(self, machine):
        current = vars(machine).get("invoke")
        if (type(current) is MethodType and current.__self__ is machine
                and current.__func__ is self._invoke):
            del machine.invoke

    @staticmethod
    def _original_invoke(machine, function, arguments, depth):
        return _runtime._Machine.invoke(machine, function, arguments, depth)

    def new_machine(self, program, *limits):
        # The full ordinary constructor (including dynamic selected decoding)
        # runs first. Changed bindings keep its actual function objects.
        machine = _runtime._Machine(program, *limits)
        if (not self._valid(program) or type(machine) is not _MACHINE
                or any(machine.functions.get(name) is not function
                       for name, function in self.function_objects.items())):
            return machine
        machine._dispatch_functions = self.functions
        machine._dispatch_plan = self
        machine.invoke = MethodType(self._invoke, machine)
        return machine


def prepare_runtime_dispatch(program, *, reference=False):
    """Opt in only for exact ordinary immutable prepared program metadata."""
    if not _ordinary_program(program):
        return None
    if _RUNTIME_PATH.read_bytes() != _RUNTIME_BYTES:
        return None
    dispatch = RuntimeDispatch(program, reference=reference)
    if not dispatch._valid(program) or _RUNTIME_PATH.read_bytes() != _RUNTIME_BYTES:
        return None
    return dispatch


def fresh_machine(program, limits, dispatch):
    if type(dispatch) is RuntimeDispatch:
        return dispatch.new_machine(program, *limits)
    return _runtime._Machine(program, *limits)
