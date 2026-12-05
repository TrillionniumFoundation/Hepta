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

_RUNTIME_SHA256 = "9744ecdc7169a3a0fdcb53164124e5adb10b050d55bb1831686064149b39189c"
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


def _linear_operation_tree(tree):
    """Prove every exact-string class, then restore the full original chain."""
    tree = copy.deepcopy(tree)
    candidates = [node for node in tree.body if isinstance(node, ast.If)
                  and ast.unparse(node.test).startswith("self.scalar_reference is not None")]
    if len(candidates) != 1:
        raise ValueError('the ordinary selector native prefix changed')
    native = candidates[0]
    if len(native.orelse) != 1 or not isinstance(native.orelse[0], ast.If):
        raise ValueError('the ordinary selector package prefix changed')
    package = native.orelse[0]
    if ast.unparse(package.test) != 'package_scalar is not None':
        raise ValueError('the ordinary selector package predicate changed')
    if len(package.orelse) != 1 or not isinstance(package.orelse[0], ast.If):
        raise ValueError('the ordinary selector constant prefix changed')
    constant = package.orelse[0]
    if ast.unparse(constant.test) != "op == 'const'":
        raise ValueError('the ordinary selector constant predicate changed')
    if len(constant.orelse) != 1 or not isinstance(constant.orelse[0], ast.If):
        raise ValueError('the ordinary selector guard changed')
    ordinary = constant.orelse[0]
    guard = ast.parse("().__class__.__class__(op) is ''.__class__", mode='eval').body
    if ast.dump(ordinary.test, include_attributes=False) != ast.dump(guard, include_attributes=False):
        raise ValueError('the ordinary selector literal type guard changed')
    if len(ordinary.orelse) != 1 or not isinstance(ordinary.orelse[0], ast.If):
        raise ValueError('the complete foreign selector fallback changed')

    branches = []
    node = ordinary.orelse[0]
    while ast.unparse(node.test) != 'op in WORD_LOADS or op in WORD_STORES':
        branches.append(node)
        if len(node.orelse) != 1 or not isinstance(node.orelse[0], ast.If):
            raise ValueError('the dynamic word-map tail is missing')
        node = node.orelse[0]
    word_tail = node
    if len(branches) != 23:
        raise ValueError('the fixed pre-word opcode group count changed')

    keys, prefix_group = {}, None
    for index, branch in enumerate(branches):
        test = branch.test
        if ast.unparse(test) == "op.startswith('compare.')":
            if prefix_group is not None:
                raise ValueError('duplicate comparison prefix group')
            prefix_group = index
            names = {'compare.eq', 'compare.ne', 'compare.lt',
                     'compare.le', 'compare.gt', 'compare.ge'}
        elif (isinstance(test, ast.Compare) and len(test.ops) == len(test.comparators) == 1
              and isinstance(test.left, ast.Name) and test.left.id == 'op'):
            value = test.comparators[0]
            if isinstance(test.ops[0], ast.Eq) and isinstance(value, ast.Constant) and type(value.value) is str:
                names = {value.value}
            elif isinstance(test.ops[0], ast.In):
                if isinstance(value, ast.IfExp):
                    if ast.dump(value.test, include_attributes=False) != ast.dump(guard, include_attributes=False):
                        raise ValueError('the original foreign membership guard changed')
                    value = value.body
                if (not isinstance(value, ast.Set) or not value.elts
                        or any(not isinstance(item, ast.Constant) or type(item.value) is not str for item in value.elts)):
                    raise ValueError('the original ordinary membership set changed')
                names = {item.value for item in value.elts}
                if len(names) != len(value.elts):
                    raise ValueError('duplicate original ordinary opcode')
            else:
                raise ValueError('unsupported original ordinary selector predicate')
        else:
            raise ValueError('unsupported original ordinary selector predicate')
        keys[index] = names
    if prefix_group is None:
        raise ValueError('the complete comparison prefix group is missing')
    all_names = set().union(*keys.values())
    if sum(map(len, keys.values())) != len(all_names):
        raise ValueError('ordinary opcode groups overlap')
    if any(name.startswith('compare.') for index, names in keys.items()
           if index != prefix_group for name in names):
        raise ValueError('a finite group shadows the original comparison prefix')
    bodies = [_ast_bytes(branch.body) for branch in branches] + [_ast_bytes([word_tail])]
    if len(set(bodies)) != len(bodies):
        raise ValueError('ambiguous ordinary selector body identity')

    def inspect(statements):
        body = _ast_bytes(statements)
        if body in bodies:
            return ('leaf', bodies.index(body))
        if len(statements) != 1 or not isinstance(statements[0], ast.If):
            raise ValueError('ordinary selector added a statement or changed an original body')
        branch = statements[0]
        test = branch.test
        if ast.unparse(test) == "op.startswith('compare.')":
            predicate = ('prefix',)
        elif (isinstance(test, ast.Compare) and len(test.ops) == len(test.comparators) == 1
              and isinstance(test.ops[0], ast.In)
              and isinstance(test.left, ast.Name) and test.left.id == 'op'
              and isinstance(test.comparators[0], ast.Set)):
            items = test.comparators[0].elts
            if (not items or any(not isinstance(item, ast.Constant) or type(item.value) is not str
                                 for item in items)):
                raise ValueError('ordinary selector membership is not a literal string set')
            names = {item.value for item in items}
            if len(names) != len(items) or not names <= all_names:
                raise ValueError('ordinary selector membership escapes the original finite groups')
            predicate = ('members', frozenset(names))
        else:
            raise ValueError('ordinary selector added a dynamic predicate')
        return ('choice', predicate, inspect(branch.body), inspect(branch.orelse))

    selection = inspect(ordinary.body)

    def select(path, name, unknown_prefix=False):
        if path[0] == 'leaf':
            return path[1]
        predicate = path[1]
        hit = (unknown_prefix if name is None else name.startswith('compare.')) if predicate[0] == 'prefix' else name in predicate[1]
        return select(path[2] if hit else path[3], name, unknown_prefix)

    for index, names in keys.items():
        if any(select(selection, name) != index for name in names):
            raise ValueError('ordinary selector changes an exact opcode priority or body')
    # Every exact string is one finite name, a remaining compare.* string,
    # or a remaining non-comparison string. No selector reads anything else.
    if select(selection, None, True) != prefix_group:
        raise ValueError('ordinary selector changes an unknown comparison opcode')
    if select(selection, None, False) != len(branches):
        raise ValueError('ordinary selector changes the live word-map or unknown tail')
    constant.orelse = ordinary.orelse
    return tree


def _operation_parts():
    tree = _linear_operation_tree(ast.parse(_TREES["operation"]).body[0])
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


def _handler(parts, ordinal, branch, opcode=None):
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
        "if (type(current) is not _expected_bound_type\n"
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
    local = {}
    module = ast.fix_missing_locations(ast.Module(body=[function], type_ignores=[]))
    exec(compile(module, "<explicit-prepared-vm-operation>", "exec"),
         _runtime.__dict__, local)
    actual = local[function.name]
    actual.__defaults__ = (_METHODS[1], _CODES[1], MethodType, _LOADS, _STORES)
    if comparison:
        actual.__defaults__ += (type, int)
    return actual, MappingProxyType(relation)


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


def _invocation():
    transform = _Invocation()
    function = transform.visit(ast.parse(_TREES["invoke"]).body[0])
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
                 "function_objects", "relations", "instruction_count", "_invoke")

    def __setattr__(self, name, value):
        raise AttributeError("runtime dispatch metadata is read-only")

    def __delattr__(self, name):
        raise AttributeError("runtime dispatch metadata is read-only")

    def __init__(self, program):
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
        for function in document["functions"]:
            blocks = MappingProxyType({block["id"]: block for block in function["blocks"]})
            records = {}
            for block in function["blocks"]:
                prepared = []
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
                    comparison = op if ordinal == comparison_branch or op in _STATIC_ARITHMETIC else None
                    handler_key = ordinal, comparison
                    if handler_key not in handlers:
                        handlers[handler_key], relation = _handler(parts, ordinal, body, comparison)
                        relations.append(relation)
                    metadata = (instruction, op, attrs, instruction["args"], outputs,
                                outputs[0]["type"] if outputs else None,
                                "cast." + attrs["mode"] if op == "int.cast" else op)
                    prepared.append((handlers[handler_key], metadata))
                    instructions += 1
                records[block["id"]] = tuple(prepared)
            functions[function["name"]] = blocks, MappingProxyType(records)
            originals[function["name"]] = function
        values.update(
            functions=MappingProxyType(functions),
            function_objects=MappingProxyType(originals),
            relations=tuple(relations), instruction_count=instructions,
            _invoke=_invocation(),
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


def prepare_runtime_dispatch(program):
    """Opt in only for exact ordinary immutable prepared program metadata."""
    if not _ordinary_program(program):
        return None
    if _RUNTIME_PATH.read_bytes() != _RUNTIME_BYTES:
        return None
    dispatch = RuntimeDispatch(program)
    if not dispatch._valid(program) or _RUNTIME_PATH.read_bytes() != _RUNTIME_BYTES:
        return None
    return dispatch


def fresh_machine(program, limits, dispatch):
    if type(dispatch) is RuntimeDispatch:
        return dispatch.new_machine(program, *limits)
    return _runtime._Machine(program, *limits)
