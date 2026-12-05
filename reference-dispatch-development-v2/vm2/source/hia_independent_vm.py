"""Interpreter for independent HIA observations with no implicit package-native execution."""
from hepta.hia_program_runtime import _Machine


class IndependentMachine(_Machine):
    """Interpret each HIA operation here, including wheels with a default native owner."""

    def package_scalar_reference(self):
        return None


_OMITTED = object()
_MISSING = object()
_MACHINE_NAMESPACE = vars(_Machine)
_INDEPENDENT_NAMESPACE = vars(IndependentMachine)


def _block_invocation(dispatch, *, reference=False):
    """Derive immutable metadata lookup; retain every original semantic body."""
    import ast
    import copy

    original = ast.parse(dispatch._TREES['invoke']).body[0]
    derived = copy.deepcopy(original)
    matches = [node for node in derived.body if isinstance(node, ast.Assign)
               and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
               and node.targets[0].id == 'blocks']
    if len(matches) != 1 or not isinstance(matches[0].value, ast.DictComp):
        raise ValueError('the original independent block lookup changed')
    previous = copy.deepcopy(matches[0].value)
    matches[0].value = ast.parse("_entry.blocks[fn['name']]", mode='eval').body
    if reference:
        transform = dispatch._ReferenceInstructions(
            "_entry.operations.functions[fn['name']][1][block['id']]")
        derived = transform.visit(derived)
        if (transform.loops, transform.calls) != (1, 1):
            raise ValueError("independent reference instruction relation changed")
        restored = transform.restore(derived)
    else:
        restored = copy.deepcopy(derived)
    restored_lookup = next(node for node in restored.body
                           if isinstance(node, ast.Assign)
                           and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                           and node.targets[0].id == 'blocks')
    restored_lookup.value = previous
    if ast.dump(restored, include_attributes=False) != ast.dump(original, include_attributes=False):
        raise ValueError('independent invocation changed more than static block lookup')
    body = derived.body
    # Omitted depth still uses a replaced original default on the ordinary
    # path. Explicit depths remain explicit, including an explicit zero.
    prefix = ast.parse(
        "_entry = self._independent_blocks\n"
        "_implicit_depth = depth is _entry.omitted\n"
        "if not _entry.active(self, fn, _implicit_depth):\n"
        "    return _entry.fallback(self, fn, arguments, depth)\n"
        "if _implicit_depth:\n"
        "    depth = 0\n"
    ).body
    derived.body = prefix + body
    module = ast.fix_missing_locations(ast.Module(body=[derived], type_ignores=[]))
    namespace = {}
    exec(compile(module, '<independent-vm-static-blocks>', 'exec'),
         dispatch._runtime.__dict__, namespace)
    function = namespace['invoke']
    function.__defaults__ = (_OMITTED,)
    return function


def _invoke_entry(machine, function, arguments, depth=_OMITTED):
    """Release this root's cached method even for an explicit nonzero depth."""
    from types import MethodType

    entry = machine._independent_blocks
    machine.invoke = MethodType(entry.invoke, machine)
    try:
        return entry.invoke(machine, function, arguments, depth)
    finally:
        entry.release(machine)


class _IndependentBlocks:
    """Immutable block metadata; each entry uses fresh independent VM state."""
    __slots__ = ('program', 'canonical', 'structured', 'document', 'functions',
                 'blocks', 'function_objects', 'invoke', 'dispatch', 'omitted', 'operations')

    def __setattr__(self, name, value):
        raise AttributeError('independent block metadata is read-only')

    def __delattr__(self, name):
        raise AttributeError('independent block metadata is read-only')

    def __init__(self, program, dispatch):
        from types import MappingProxyType

        document = program.as_dict()
        operations = dispatch.prepare_runtime_dispatch(program, reference=True)
        values = {'program': program, 'canonical': program._canonical,
                  'structured': program._structured, 'document': document,
                  'dispatch': dispatch, 'omitted': _OMITTED,
                  'functions': MappingProxyType({fn['name']: fn for fn in document['functions']}),
                  'function_objects': MappingProxyType({id(fn): fn for fn in document['functions']}),
                  'blocks': MappingProxyType({
                      fn['name']: MappingProxyType({block['id']: block for block in fn['blocks']})
                      for fn in document['functions']}),
                  'operations': operations,
                  'invoke': _block_invocation(dispatch, reference=operations is not None)}
        for name, value in values.items():
            object.__setattr__(self, name, value)

    def valid(self, program):
        return (type(self) is _IndependentBlocks and self.dispatch._ordinary_program(program)
                and program is self.program and program._canonical == self.canonical
                and program._structured == self.structured and program.as_dict() is self.document)

    def active(self, machine, function, implicit_depth):
        original = self.dispatch._METHODS[2]
        # Reference handlers derive complete original semantic bodies;
        # every operation retains live helpers and falls back when the
        # actual operation function/code/override changes. The separate
        # invocation body still needs this per-call code guard.
        return (type(machine) is IndependentMachine
                and IndependentMachine.__getattribute__ is object.__getattribute__
                and '__getattr__' not in _MACHINE_NAMESPACE
                and '__getattr__' not in _INDEPENDENT_NAMESPACE
                and _INDEPENDENT_NAMESPACE.get('invoke', _MISSING) is _MISSING
                and _MACHINE_NAMESPACE.get('invoke') is original
                and original.__code__ is self.dispatch._CODES[2]
                and (not implicit_depth or (
                    original.__defaults__ is self.dispatch._DEFAULTS[2][0]
                    and original.__kwdefaults__ is self.dispatch._DEFAULTS[2][1]))
                # Foreign values must reach the original budget/key errors
                # without an earlier metadata subscription of our own.
                and function is not None
                and self.function_objects.get(id(function)) is function)

    def release(self, machine):
        from types import MethodType

        current = vars(machine).get('invoke')
        if (type(current) is MethodType and current.__self__ is machine
                and current.__func__ in (self.invoke, _invoke_entry)):
            del machine.invoke

    def fallback(self, machine, function, arguments, depth):
        self.release(machine)
        if depth is _OMITTED:
            return machine.invoke(function, arguments)
        return machine.invoke(function, arguments, depth)

    def __call__(self, program, *limits):
        from types import MethodType

        machine = IndependentMachine(program, *limits)
        if (not self.valid(program) or type(machine) is not IndependentMachine
                or any(machine.functions.get(name) is not function
                       for name, function in self.functions.items())):
            return machine
        machine._independent_blocks = self
        machine.invoke = MethodType(_invoke_entry, machine)
        return machine


def prepare_independent_runtime(program):
    """Cache static decode/blocks; every old operation and tick still executes."""
    from hepta.hia_program_runtime_prepared import prepare_runtime_program
    from hepta import hia_program_runtime_dispatch as dispatch

    prepared = prepare_runtime_program(program)
    if (not dispatch._ordinary_program(prepared)
            or dispatch._RUNTIME_PATH.read_bytes() != dispatch._RUNTIME_BYTES):
        return prepared, IndependentMachine
    factory = _IndependentBlocks(prepared, dispatch)
    if (not factory.valid(prepared)
            or dispatch._RUNTIME_PATH.read_bytes() != dispatch._RUNTIME_BYTES):
        return prepared, IndependentMachine
    return prepared, factory
