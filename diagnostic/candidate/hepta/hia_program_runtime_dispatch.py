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

_RUNTIME_SHA256 = "639eb998926598a5af1268098667c419591c3b5da983f008d30e6f9c01f226ca"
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
    # The same three method identities, code objects and defaults, in order.
    # Avoid allocating a generator for every recursive VM function call.
    return (namespace.get(_METHOD_NAMES[0]) is _METHODS[0]
            and _METHODS[0].__code__ is _CODES[0]
            and _METHODS[0].__defaults__ is _DEFAULTS[0][0]
            and _METHODS[0].__kwdefaults__ is _DEFAULTS[0][1]
            and namespace.get(_METHOD_NAMES[1]) is _METHODS[1]
            and _METHODS[1].__code__ is _CODES[1]
            and _METHODS[1].__defaults__ is _DEFAULTS[1][0]
            and _METHODS[1].__kwdefaults__ is _DEFAULTS[1][1]
            and namespace.get(_METHOD_NAMES[2]) is _METHODS[2]
            and _METHODS[2].__code__ is _CODES[2]
            and _METHODS[2].__defaults__ is _DEFAULTS[2][0]
            and _METHODS[2].__kwdefaults__ is _DEFAULTS[2][1])


def _ordinary_machine_type(factory):
    """Admit only a direct ordinary subclass with a live package selector.

    The selected class still runs its full constructor and every original
    operation body. Its package selector is called dynamically, never replaced
    by the base class or evaluated during preparation.
    """
    if factory is _MACHINE:
        return True
    if type(factory) is not type or factory.__bases__ != (_MACHINE,):
        return False
    namespace = vars(factory)
    allowed = {"__module__", "__doc__", "__qualname__", "__firstlineno__",
               "__static_attributes__", "package_scalar_reference"}
    if set(namespace) - allowed:
        return False
    return (type(namespace.get("package_scalar_reference")) is FunctionType
            and factory.__new__ is object.__new__
            and factory.__getattribute__ is object.__getattribute__
            and factory.__setattr__ is object.__setattr__
            and factory.__delattr__ is object.__delattr__
            and factory.__init__ is _METHODS[0]
            and factory.operation is _METHODS[1]
            and factory.invoke is _METHODS[2])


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
    if (not isinstance(value, ast.List) or len(value.elts) != 1
            or not isinstance(value.elts[0], ast.Subscript)
            or ast.unparse(value.elts[0].slice) != "op"
            or not isinstance(value.elts[0].value, ast.Dict)):
        raise ValueError("the fixed comparison lookup changed")
    table = value.elts[0].value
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



def _fixed_shape(prefix, tail, shape):
    """Expand only fixed immutable names; retain live result and zip fallback."""
    argc, outc = shape
    if (type(argc) is not int or type(outc) is not int
            or not 0 <= argc <= 8 or not 0 <= outc <= 3):
        raise ValueError("unknown fixed VM operand/result shape")
    copied = copy.deepcopy(prefix)
    positions = [index for index, node in enumerate(copied)
                 if isinstance(node, ast.Assign) and len(node.targets) == 1
                 and ast.unparse(node.targets[0]) == "args"
                 and ast.unparse(node.value) == "[env[name] for name in names]"]
    if len(positions) != 1:
        raise ValueError("the original argument lookup changed")
    # Only caller-owned, immutable prepared tuples reach these handlers.
    # Exact list construction preserves all env lookups, their order and errors.
    copied[positions[0]].value = ast.List(elts=[
        ast.Subscript(value=ast.Name(id="env", ctx=ast.Load()),
                      slice=ast.Subscript(value=ast.Name(id="names", ctx=ast.Load()),
                                          slice=ast.Constant(value=index), ctx=ast.Load()),
                      ctx=ast.Load()) for index in range(argc)], ctx=ast.Load())
    copied_tail = copy.deepcopy(tail)
    loops = [index for index, node in enumerate(copied_tail)
             if isinstance(node, ast.For)
             and ast.unparse(node.target) == "(output, value)"
             and ast.unparse(node.iter) == "zip(outputs, result)"]
    if len(loops) != 1:
        raise ValueError("the original complete result validation changed")
    loop = copied_tail[loops[0]]
    expanded = []
    for index in range(outc):
        expanded.extend(ast.parse(
            "output = outputs[%d]\nvalue = result[%d]" % (index, index)).body)
        expanded.extend(copy.deepcopy(loop.body))
    copied_tail[loops[0]] = ast.If(
        test=ast.parse("_shape_type(result) is _shape_list and zip is _shape_zip"
                       " and len is _shape_len",
                       mode="eval").body,
        body=expanded or [ast.Pass()], orelse=[loop])
    # The original arity assertion and every original scalar validator remain.
    if (_ast_bytes(copied_tail[:loops[0]]) != _ast_bytes(tail[:loops[0]])
            or _ast_bytes(copied_tail[loops[0]].orelse) != _ast_bytes([tail[loops[0]]])):
        raise ValueError("the original result validation fallback changed")
    return copied, copied_tail


def _handler(parts, ordinal, branch, opcode=None, *, shape=None):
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
    selected_tail = copy.deepcopy(tail)
    if shape is not None:
        kept, selected_tail = _fixed_shape(kept, tail, shape)
        for name in ("_shape_type", "_shape_list", "_shape_zip", "_shape_len"):
            function.args.args.append(ast.arg(arg=name))
            function.args.defaults.append(ast.Constant(value=None))
    first, second = copy.deepcopy(native), copy.deepcopy(package)
    second.orelse = selected_body
    first.orelse = [second]
    function.body = preamble + kept + [first] + selected_tail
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
    if shape is not None:
        relation.update(
            fixed_shape=tuple(shape),
            original_result_tail_sha256=sha256(_ast_bytes(tail)).hexdigest(),
            actual_result_tail_sha256=sha256(_ast_bytes(selected_tail)).hexdigest())
    if (_ast_bytes(second.orelse) != _ast_bytes(reviewed_body)
            or _ast_bytes(function.body[-len(selected_tail):]) != _ast_bytes(selected_tail)):
        raise ValueError("operation body or result validation was changed")
    local = {}
    module = ast.fix_missing_locations(ast.Module(body=[function], type_ignores=[]))
    exec(compile(module, "<explicit-prepared-vm-operation>", "exec"),
         _runtime.__dict__, local)
    actual = local[function.name]
    actual.__defaults__ = (_METHODS[1], _CODES[1], MethodType, _LOADS, _STORES)
    if comparison:
        actual.__defaults__ += (type, int)
    if shape is not None:
        actual.__defaults__ += (type, list, zip, len)
    return actual, MappingProxyType(relation)


class _Invocation(ast.NodeTransformer):
    def __init__(self):
        self.blocks = self.loops = self.calls = self.returns = 0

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


    def visit_If(self, node):
        node = self.generic_visit(node)
        if ast.unparse(node.test) != "term['op'] == 'ret'":
            return node
        if (len(node.body) != 4
                or ast.unparse(node.body[0]) != "values = [env[name] for name in term['values']]"
                or ast.unparse(node.body[1]) != "bindings = {p['name']: a for p, a in zip(fn['params'], arguments)}"
                or not isinstance(node.body[2], ast.For)
                or ast.unparse(node.body[3]) != "return values"):
            raise ValueError("the original complete return/loan body changed")
        # Exact scalar values in a plain list have no finalizers or user
        # iteration. A no-loan function never consumes the temporary bindings.
        # Custom values must retain those references and their release order.
        # Every other input/binding retains the whole original four statements.
        original = copy.deepcopy(node.body)
        condition = ast.parse(
            "self._dispatch_plan.no_return_loans[fn['name']]"
            " and _return_type(arguments) is _return_list"
            " and zip is _return_zip and enumerate is _return_enumerate"
            " and len is _return_len"
            " and _return_all(_return_type(value) in _return_scalars"
            " for value in arguments)", mode="eval").body
        node.body = [ast.If(test=condition,
                           body=[copy.deepcopy(original[0]), copy.deepcopy(original[3])],
                           orelse=original)]
        self.returns += 1
        return node


def _invocation():
    transform = _Invocation()
    function = transform.visit(ast.parse(_TREES["invoke"]).body[0])
    if (transform.blocks, transform.loops, transform.calls, transform.returns) != (1, 1, 1, 1):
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
    for name in ("_return_type", "_return_list", "_return_zip",
                 "_return_enumerate", "_return_len", "_return_all", "_return_scalars"):
        function.args.kwonlyargs.append(ast.arg(arg=name))
        function.args.kw_defaults.append(ast.Constant(value=None))
    module = ast.fix_missing_locations(ast.Module(body=[function], type_ignores=[]))
    local = {}
    exec(compile(module, "<explicit-prepared-vm-invocation>", "exec"),
         _runtime.__dict__, local)
    actual = local["invoke"]
    actual.__kwdefaults__ = {
        "_return_type": type, "_return_list": list, "_return_zip": zip,
        "_return_enumerate": enumerate, "_return_len": len,
        "_return_all": all, "_return_scalars": (int, bool, type(None))}
    return actual


class RuntimeDispatch:
    """One immutable program's metadata; every machine still starts empty."""
    __slots__ = ("program", "document", "canonical", "structured", "functions",
                 "function_objects", "relations", "instruction_count", "_invoke",
                 "machine_type", "no_return_loans")

    def __setattr__(self, name, value):
        raise AttributeError("runtime dispatch metadata is read-only")

    def __delattr__(self, name):
        raise AttributeError("runtime dispatch metadata is read-only")

    def __init__(self, program, machine_type=_MACHINE):
        document = program.as_dict()
        values = {
            "program": program, "document": document, "machine_type": machine_type,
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
                    shape = ((len(instruction["args"]), len(outputs))
                             if len(instruction["args"]) <= 8 and len(outputs) <= 3 else None)
                    handler_key = ordinal, comparison, shape
                    if handler_key not in handlers:
                        handlers[handler_key], relation = _handler(
                            parts, ordinal, body, comparison, shape=shape)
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
            no_return_loans=MappingProxyType({
                function["name"]: not any(kind in {"readbuf", "mutbuf"}
                                          for kind in function["returns"])
                for function in document["functions"]}),
            relations=tuple(relations), instruction_count=instructions,
            _invoke=_invocation(),
        )
        for name, value in values.items():
            object.__setattr__(self, name, value)

    def _valid(self, program):
        return (type(self) is RuntimeDispatch and _ordinary_program(program)
                and _ordinary_machine_type(self.machine_type)
                and program is self.program
                and program._canonical == self.canonical
                and program._structured == self.structured
                and program.as_dict() is self.document)

    def _active(self, machine, function):
        return (type(machine) is self.machine_type and _ordinary_bindings()
                and _ordinary_machine_type(self.machine_type)
                and function is self.function_objects.get(function["name"]))

    def _release(self, machine):
        current = vars(machine).get("invoke")
        if (type(current) is MethodType and current.__self__ is machine
                and current.__func__ is self._invoke):
            del machine.invoke

    def _original_invoke(self, machine, function, arguments, depth):
        factory = _runtime._Machine if self.machine_type is _MACHINE else self.machine_type
        return factory.invoke(machine, function, arguments, depth)

    def new_machine(self, program, *limits):
        # The full ordinary constructor (including dynamic selected decoding)
        # runs first. Changed bindings keep its actual function objects.
        factory = _runtime._Machine if self.machine_type is _MACHINE else self.machine_type
        machine = factory(program, *limits)
        if (not self._valid(program) or type(machine) is not self.machine_type
                or any(machine.functions.get(name) is not function
                       for name, function in self.function_objects.items())):
            return machine
        machine._dispatch_functions = self.functions
        machine._dispatch_plan = self
        machine.invoke = MethodType(self._invoke, machine)
        return machine


def prepare_runtime_dispatch(program, *, machine_type=_MACHINE):
    """Opt in for an exact prepared program and an explicit ordinary factory."""
    if not _ordinary_program(program) or not _ordinary_machine_type(machine_type):
        return None
    if _RUNTIME_PATH.read_bytes() != _RUNTIME_BYTES:
        return None
    dispatch = RuntimeDispatch(program, machine_type)
    if not dispatch._valid(program) or _RUNTIME_PATH.read_bytes() != _RUNTIME_BYTES:
        return None
    return dispatch


def fresh_machine(program, limits, dispatch):
    if type(dispatch) is RuntimeDispatch:
        return dispatch.new_machine(program, *limits)
    return _runtime._Machine(program, *limits)
