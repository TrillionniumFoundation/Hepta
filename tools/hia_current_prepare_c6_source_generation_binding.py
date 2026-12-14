"""Select c6 physical component evidence around the complete retained reader.

This is the explicitly allowed current preparation selection. Historical
readers, frozen comparisons and records remain unchanged in their own modules.
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import sys
from types import FunctionType, MethodType

from tools import hia_native_final_release_prepare as _ordinary_release
from tools import hia_current_prepare_source_generation_binding as historical
from tools import hia_current_prepare_c6_source_generation as generation
from tools import hia_current_constructor_physical_evidence as physical_evidence
from tools import hia_current_constructor_release_binding as constructor

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_current_prepare_c6_source_generation_binding.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
HISTORICAL_PIN = {"bytes": 8950,
    "sha256": "54d4d8359ef4cb8763da92ac80e959949cfccd98e44270c8aceb33b5d0391a4a"}
previous, retained, products = historical.previous, historical.retained, historical.products
NATIVE_PATHS = tuple(historical.NATIVE_PATHS)
OVERLAPPING_PATHS = tuple(historical.OVERLAPPING_PATHS)
ADDITIONAL_PATHS = tuple(historical.ADDITIONAL_PATHS)
SOURCES = tuple(dict.fromkeys((SELF, *historical.SOURCES, *generation.SOURCES,
                              *physical_evidence.SOURCES, constructor.SELF)))
require = previous.require


def _default_physical_callback(reader, read_argument=None):
    """Select only an actual retained default Path.read_bytes closure.

    Caller-supplied callbacks keep the original complete constructor path.
    No arbitrary callback is run or sampled to decide whether it is pure.
    """
    take = reader.take
    if type(take) is not FunctionType or take.__defaults__ is not None \
            or take.__kwdefaults__ is not None or take.__code__.co_freevars != ("self",) \
            or take.__closure__ is None or len(take.__closure__) != 1:
        return None
    anchor = take.__closure__[0].cell_contents
    anchor_type = type(anchor)
    if anchor_type.__getattribute__ is not object.__getattribute__ \
            or any("root" in vars(cls) or "physical" in vars(cls)
                   for cls in anchor_type.__mro__):
        return None
    try:
        attributes = vars(anchor)
    except TypeError:
        return None
    initializer = None
    if anchor is reader:
        if read_argument is not None:
            return None
    else:
        initializer = attributes.get(constructor._INITIALIZER_ATTRIBUTE)
        if type(initializer) is not constructor._InitializerOwner \
                or initializer.reader is not anchor or initializer.read_argument is not None \
                or initializer.input_type is not type(reader) or initializer.closed \
                or read_argument is not take:
            return None
    root, physical = attributes.get("root"), attributes.get("physical")
    if type(root) is not type(ROOT) or root != ROOT \
            or physical is not reader.physical or attributes.get("take") is not take:
        return None
    initializers = [vars(cls).get("__init__") for cls in anchor_type.__mro__]
    if not any(type(function) is FunctionType
               and function.__globals__ is take.__globals__ for function in initializers):
        return None
    outer = previous._outer()
    for module, name in ((previous, "CurrentPrepareInputs"),
                         (_ordinary_release, "ProofReader")):
        code = constructor._bridge_code(module.EXECUTED_SOURCE, module.__file__,
                                        name + ".__init__.<locals>.<lambda>")
        if outer.LOADED._code_shape(take.__code__) == outer.LOADED._code_shape(code):
            original = vars(vars(module)[name])["__init__"]
            if take.__globals__ is vars(module):
                if not any(function is original for function in initializers):
                    return None
            elif module is _ordinary_release and initializer is not None:
                # The actual ordinary factory makes exactly this private
                # namespace and this completely selected ProofReader class.
                # A copied namespace or merely same-shaped lambda is not an
                # independent grant to share caller callback observations.
                namespace = take.__globals__
                if namespace.keys() != vars(module).keys() | {"_constructor_select_proof"} \
                        or any(namespace[key] is not value for key, value in vars(module).items()) \
                        or namespace["_constructor_select_proof"] is not constructor._select_proof:
                    return None
                initializer.verify(anchor)
                candidates = [cls for cls in anchor_type.__mro__
                    if type(vars(cls).get("__init__")) is FunctionType
                    and vars(cls)["__init__"].__globals__ is namespace]
                if len(candidates) != 1:
                    return None
                actual = candidates[0]
                reference = constructor._proof_class(module.ProofReader).__mro__[1]
                if actual.__name__ != reference.__name__ or actual.__bases__ != reference.__bases__ \
                        or vars(actual).keys() != vars(reference).keys():
                    return None
                for key, expected in vars(reference).items():
                    observed = vars(actual)[key]
                    if type(expected) is FunctionType:
                        if type(observed) is not FunctionType or observed.__globals__ is not namespace \
                                or outer.LOADED._code_shape(observed.__code__) != \
                                    outer.LOADED._code_shape(expected.__code__) \
                                or generation._author_value(observed.__defaults__, set(), []) != \
                                    generation._author_value(expected.__defaults__, set(), []) \
                                or generation._author_value(observed.__kwdefaults__, set(), []) != \
                                    generation._author_value(expected.__kwdefaults__, set(), []) \
                                or observed.__closure__ is not None or expected.__closure__ is not None:
                            return None
                    elif key in ("__dict__", "__weakref__"):
                        if type(observed) is not type(expected) or observed.__objclass__ is not actual:
                            return None
                    elif generation._author_value(observed, set(), []) != \
                            generation._author_value(expected, set(), []):
                        return None
            else:
                return None
            if initializer is not None:
                initializer.verify(anchor)
            return (anchor, take, root, physical, module, initializer)
    return None


# These identities are captured once from the actual builtin operations used
# by the original matcher. A caller may supply synchronized reflective
# replacements, but those calls keep the complete retained authoring path.
_AUTHOR_NATIVE_OPERATIONS = (
    type, id, len, vars, tuple, list, dict, set, frozenset,
    type(None), bool, int, str, bytes, float, FunctionType,
    staticmethod, classmethod, property, zip)


def _author_snapshot_matches(value, before, _operations=(
        type, id, len, vars, tuple, list, dict, set, frozenset,
        type(None), bool, int, str, bytes, float, FunctionType,
        staticmethod, classmethod, property, zip, generation._author_value)):
    """Read every live field against the original complete frozen snapshot.

    No verification result or live field is cached. Mismatches do not stop
    traversal: later inspection exceptions keep their original order. Closed
    identity/recursive leaves keep their strong reference and exact left-hand
    tuple comparison. Sets, floats and reflective cases retain the original.
    """
    (kind_of, identity, size, attributes, tuple_kind, list_kind, dict_kind,
     set_kind, frozenset_kind, none_kind, bool_kind, int_kind, str_kind,
     bytes_kind, float_kind, function_kind, static_kind, class_kind,
     property_kind, pair, original) = _operations
    held = []
    primitive = (none_kind, bool_kind, int_kind, str_kind, bytes_kind)
    # The fast traversal is equivalent only under the original reflection
    # lookups. A changed original namespace still runs the original algorithm,
    # including its own complete inspection, exceptions and final comparison.
    original_globals, original_builtins = original.__globals__, original.__builtins__
    lookups = (
        ("type", kind_of), ("id", identity), ("tuple", tuple_kind),
        ("list", list_kind), ("dict", dict_kind), ("set", set_kind),
        ("frozenset", frozenset_kind), ("bool", bool_kind), ("int", int_kind),
        ("str", str_kind), ("bytes", bytes_kind), ("float", float_kind),
        ("FunctionType", function_kind), ("staticmethod", static_kind),
        ("classmethod", class_kind), ("property", property_kind),
        ("vars", attributes), ("_author_value", original))
    original_state = (original.__code__, original.__defaults__,
                      original.__kwdefaults__, original.__closure__)

    def reflection_unchanged():
        if original.__code__ is not original_state[0] \
                or original.__defaults__ is not original_state[1] \
                or original.__kwdefaults__ is not original_state[2] \
                or original.__closure__ is not original_state[3]:
            return False
        for name, expected in lookups:
            actual = original_globals[name] if name in original_globals else original_builtins.get(name)
            if actual is not expected:
                return False
        return True

    if not reflection_unchanged():
        return original(value, set_kind(), held) == before
    # Test identities before any additional builtin namespace observation.
    # In particular, a substituted vars must not acquire six new calls (or a
    # new first exception) on a primitive input that never reflected before.
    if (kind_of is not _AUTHOR_NATIVE_OPERATIONS[0]
            or identity is not _AUTHOR_NATIVE_OPERATIONS[1]
            or size is not _AUTHOR_NATIVE_OPERATIONS[2]
            or attributes is not _AUTHOR_NATIVE_OPERATIONS[3]
            or tuple_kind is not _AUTHOR_NATIVE_OPERATIONS[4]
            or list_kind is not _AUTHOR_NATIVE_OPERATIONS[5]
            or dict_kind is not _AUTHOR_NATIVE_OPERATIONS[6]
            or set_kind is not _AUTHOR_NATIVE_OPERATIONS[7]
            or frozenset_kind is not _AUTHOR_NATIVE_OPERATIONS[8]
            or none_kind is not _AUTHOR_NATIVE_OPERATIONS[9]
            or bool_kind is not _AUTHOR_NATIVE_OPERATIONS[10]
            or int_kind is not _AUTHOR_NATIVE_OPERATIONS[11]
            or str_kind is not _AUTHOR_NATIVE_OPERATIONS[12]
            or bytes_kind is not _AUTHOR_NATIVE_OPERATIONS[13]
            or float_kind is not _AUTHOR_NATIVE_OPERATIONS[14]
            or function_kind is not _AUTHOR_NATIVE_OPERATIONS[15]
            or static_kind is not _AUTHOR_NATIVE_OPERATIONS[16]
            or class_kind is not _AUTHOR_NATIVE_OPERATIONS[17]
            or property_kind is not _AUTHOR_NATIVE_OPERATIONS[18]
            or pair is not _AUTHOR_NATIVE_OPERATIONS[19]):
        return original(value, set_kind(), held) == before
    leaf_reflection_current = True
    custom_author_seen = False
    # Only these already captured builtin classes participate. Their live MRO
    # and complete item sequence are still read at every occurrence. The table
    # stores immutable leaf descriptions, never a comparison or admission.
    builtin_fields = {cls: None for cls in (
        kind_of, none_kind, bool_kind, int_kind, str_kind, bytes_kind,
        float_kind, tuple_kind, list_kind, dict_kind, set_kind, frozenset_kind,
        function_kind, static_kind, class_kind, property_kind)}
    immutable_field_kinds = (
        kind_of(attributes(tuple_kind)["__new__"]),
        kind_of(attributes(str_kind)["join"]),
        kind_of(attributes(tuple_kind)["__len__"]),
        kind_of(attributes(dict_kind)["fromkeys"]),
        kind_of(attributes(function_kind)["__code__"]),
        kind_of(attributes(property_kind)["fget"]))
    builtin_fields_enabled = True

    def retained(actual, frozen, seen):
        nonlocal leaf_reflection_current
        result = original(actual, seen, held) == frozen
        # An original set/float/shape fallback can reach reflective values.
        # Recheck after its complete comparison, without retaining a result.
        leaf_reflection_current = not custom_author_seen and reflection_unchanged()
        return result

    def compare(actual, frozen, seen):
        nonlocal leaf_reflection_current, custom_author_seen, builtin_fields_enabled
        kind = kind_of(actual)
        if kind_of(kind) is not kind_of:
            # A custom metaclass may run code during the original membership
            # checks. This operation keeps the retained leaf path thereafter.
            custom_author_seen = True
            leaf_reflection_current = False
        if kind in primitive:
            return (kind_of(frozen) is tuple_kind and size(frozen) == 2
                    and frozen[0] is kind and frozen[1] == actual)
        if kind is float_kind:
            return retained(actual, frozen, seen)
        if identity(actual) in seen:
            if not leaf_reflection_current or kind_of(frozen) is not tuple_kind \
                    or size(frozen) != 3 or kind_of(frozen[0]) is not str_kind \
                    or frozen[1] is not kind or kind_of(frozen[2]) is not int_kind:
                return retained(actual, frozen, seen)
            held.append(actual)
            return ("recursive", kind, identity(actual)) == frozen
        if kind in (tuple_kind, list_kind):
            if kind_of(frozen) is not tuple_kind or size(frozen) != 2 \
                    or frozen[0] is not kind or kind_of(frozen[1]) is not tuple_kind \
                    or size(actual) != size(frozen[1]):
                return retained(actual, frozen, seen)
            held.append(actual)
            nested = seen | {identity(actual)}
            matched = True
            for item, old in pair(actual, frozen[1], strict=True):
                item_kind = kind_of(item)
                if item_kind is none_kind or item_kind is bool_kind \
                        or item_kind is int_kind or item_kind is str_kind \
                        or item_kind is bytes_kind:
                    matched = (kind_of(old) is tuple_kind and size(old) == 2
                               and old[0] is item_kind
                               and old[1] == item) and matched
                else:
                    matched = compare(item, old, nested) and matched
            return matched
        if kind is dict_kind:
            if kind_of(frozen) is not tuple_kind or size(frozen) != 2 \
                    or frozen[0] is not kind or kind_of(frozen[1]) is not tuple_kind \
                    or size(actual) != size(frozen[1]):
                return retained(actual, frozen, seen)
            held.append(actual)
            nested = seen | {identity(actual)}
            matched = True
            for (key, item), (old_key, old_item) in pair(actual.items(), frozen[1], strict=True):
                key_kind = kind_of(key)
                if key_kind is none_kind or key_kind is bool_kind \
                        or key_kind is int_kind or key_kind is str_kind \
                        or key_kind is bytes_kind:
                    matched = (kind_of(old_key) is tuple_kind and size(old_key) == 2
                               and old_key[0] is key_kind
                               and old_key[1] == key) and matched
                else:
                    matched = compare(key, old_key, nested) and matched
                item_kind = kind_of(item)
                if item_kind is none_kind or item_kind is bool_kind \
                        or item_kind is int_kind or item_kind is str_kind \
                        or item_kind is bytes_kind:
                    matched = (kind_of(old_item) is tuple_kind and size(old_item) == 2
                               and old_item[0] is item_kind
                               and old_item[1] == item) and matched
                else:
                    matched = compare(item, old_item, nested) and matched
            return matched
        if kind is function_kind:
            if kind_of(frozen) is not tuple_kind or size(frozen) != 7 \
                    or frozen[0] is not kind:
                return retained(actual, frozen, seen)
            held.append(actual)
            nested = seen | {identity(actual)}
            actual_identity = identity(actual)
            actual_code_identity = identity(actual.__code__)
            actual_code = actual.__code__
            matched = (frozen[1] == actual_identity
                       and frozen[2] == actual_code_identity and frozen[3] == actual_code)
            matched = compare(actual.__defaults__, frozen[4], nested) and matched
            matched = compare(actual.__kwdefaults__, frozen[5], nested) and matched
            cells = actual.__closure__ or ()
            if size(cells) != size(frozen[6]):
                observed = tuple_kind(original(cell.cell_contents, nested, held) for cell in cells)
                matched = observed == frozen[6] and matched
                leaf_reflection_current = not custom_author_seen and reflection_unchanged()
            else:
                for cell, old in pair(cells, frozen[6], strict=True):
                    matched = compare(cell.cell_contents, old, nested) and matched
            return matched
        if kind is kind_of:
            if kind_of(frozen) is not tuple_kind or size(frozen) != 4 \
                    or frozen[0] is not kind:
                return retained(actual, frozen, seen)
            held.append(actual)
            nested = seen | {identity(actual)}
            actual_identity = identity(actual)
            mro = tuple_kind(identity(item) for item in actual.__mro__)
            items = attributes(actual)
            matched = frozen[1] == actual_identity and frozen[2] == mro
            if size(items) != size(frozen[3]):
                observed = tuple_kind((name, original(item, nested, held)) for name, item in items.items())
                matched = observed == frozen[3] and matched
                leaf_reflection_current = not custom_author_seen and reflection_unchanged()
                return matched
            layout = builtin_fields.get(actual) if builtin_fields_enabled else None
            collect = builtin_fields_enabled and actual in builtin_fields and layout is None
            observed_fields = [] if collect else None
            field_index = 0
            for (name, item), (old_name, old_item) in pair(items.items(), frozen[3], strict=True):
                # The original name comparison remains before its value.
                # A custom name or frozen leaf keeps the complete old path
                # for this and all subsequent fields in the invocation.
                if kind_of(name) is not str_kind or kind_of(old_name) is not str_kind:
                    builtin_fields_enabled = False
                matched = name == old_name and matched
                entry = layout[field_index] if layout is not None and field_index < size(layout) else None
                observed = None
                if collect:
                    field_kind = kind_of(item)
                    scalar = (field_kind is none_kind or field_kind is bool_kind
                              or field_kind is int_kind or field_kind is str_kind
                              or field_kind is bytes_kind)
                    if kind_of(name) is str_kind and (scalar or field_kind is immutable_field_kinds[0]
                            or field_kind is immutable_field_kinds[1]
                            or field_kind is immutable_field_kinds[2]
                            or field_kind is immutable_field_kinds[3]
                            or field_kind is immutable_field_kinds[4]
                            or field_kind is immutable_field_kinds[5]):
                        field_id = identity(item)
                        observed = (name, item, field_kind, field_id, scalar,
                                    ("identity", field_kind, field_id),
                                    ("recursive", field_kind, field_id))
                used = False
                if builtin_fields_enabled and leaf_reflection_current \
                        and not custom_author_seen and entry is not None \
                        and name is entry[0] and item is entry[1]:
                    field_kind, field_id, scalar = entry[2:5]
                    if scalar:
                        closed = (kind_of(old_item) is tuple_kind and size(old_item) == 2
                                  and old_item[0] is field_kind
                                  and kind_of(old_item[1]) is field_kind)
                        if closed:
                            matched = (old_item[1] == item) and matched
                            used = True
                    else:
                        closed = (kind_of(old_item) is tuple_kind and size(old_item) == 3
                                  and kind_of(old_item[0]) is str_kind
                                  and old_item[1] is field_kind
                                  and kind_of(old_item[2]) is int_kind)
                        if closed:
                            held.append(item)
                            if field_id in nested:
                                representation = entry[6]
                            else:
                                # Retain the original path-set allocation and
                                # left-hand identity tuple comparison.
                                unused_nested = nested | {field_id}
                                representation = entry[5]
                            matched = (representation == old_item) and matched
                            used = True
                    if not closed:
                        builtin_fields_enabled = False
                if not used:
                    matched = compare(item, old_item, nested) and matched
                if collect:
                    observed_fields.append(observed)
                field_index += 1
            if collect:
                builtin_fields[actual] = tuple_kind(observed_fields)
            return matched
        if kind in (static_kind, class_kind):
            if kind_of(frozen) is not tuple_kind or size(frozen) != 3 \
                    or frozen[0] is not kind:
                return retained(actual, frozen, seen)
            held.append(actual)
            nested = seen | {identity(actual)}
            matched = frozen[1] == identity(actual)
            return compare(actual.__func__, frozen[2], nested) and matched
        if kind is property_kind:
            if kind_of(frozen) is not tuple_kind or size(frozen) != 6 \
                    or frozen[0] is not kind:
                return retained(actual, frozen, seen)
            held.append(actual)
            nested = seen | {identity(actual)}
            matched = frozen[1] == identity(actual)
            matched = compare(actual.fget, frozen[2], nested) and matched
            matched = compare(actual.fset, frozen[3], nested) and matched
            matched = compare(actual.fdel, frozen[4], nested) and matched
            matched = compare(actual.__doc__, frozen[5], nested) and matched
            return matched
        if not leaf_reflection_current or kind is set_kind or kind is frozenset_kind \
                or kind_of(frozen) is not tuple_kind or size(frozen) != 3 \
                or kind_of(frozen[0]) is not str_kind or frozen[1] is not kind \
                or kind_of(frozen[2]) is not int_kind:
            return retained(actual, frozen, seen)
        held.append(actual)
        seen = seen | {identity(actual)}
        return ("identity", kind, identity(actual)) == frozen

    return compare(value, before, set_kind())


def _source_generation_bindings(reader, anchor=None):
    """Bind the selected initializer, component class and their real globals."""
    classes = tuple(dict.fromkeys((
        *type(reader).__mro__, *(type(anchor).__mro__ if anchor is not None else ()),
        physical_evidence.replay.RootInputs,
        _SourceGenerationOwner)))
    namespaces, seen = [], set()
    for cls in classes:
        for value in vars(cls).values():
            if type(value) is FunctionType and id(value.__globals__) not in seen:
                seen.add(id(value.__globals__))
                namespaces.append(dict(value.__globals__))
    return (classes, tuple(namespaces), _source_generation_bindings,
            _input_class, _default_physical_callback, _author_snapshot_matches,
            physical_evidence.checked_record)


class _SourceGenerationOwner:
    """One initializer owns one actual component input construction.

    The first complete predecessor derivation stays before the manifest guard.
    The component reader is created at the original checked_record call site.
    Its own complete capture is the initializer's source-generation data.
    No owner, reader or admitted object is returned or kept across initializers.
    """
    def __init__(self, reader, memo, *, read_argument=None):
        require(type(memo) is generation._SourceAuthorMemo and not memo.is_closed(),
                "one live source-generation author memo is required")
        self.reader, self.memo, self.read_argument = reader, memo, read_argument
        self.phase, self.closed, self.failed = "new", False, False
        self.mode = self.default_callback = None
        self.take = self.guard = self.component = self.partial = None
        self.predecessor_sources = {}
        self.predecessors_value = self.reference_value = None
        self.predecessors_bytes = self.reference_bytes = None
        self._evidence_namespace = self._evidence_bindings = None
        self._component_owners = None
        self._owners = (reader, memo, type(reader), type(self), read_argument)
        self.held = []
        self._snapshot_matcher = (
            _author_snapshot_matches, _author_snapshot_matches.__code__,
            _author_snapshot_matches.__defaults__, _author_snapshot_matches.__kwdefaults__,
            _author_snapshot_matches.__closure__, generation._author_value,
            generation._author_value.__code__, generation._author_value.__defaults__,
            generation._author_value.__kwdefaults__, generation._author_value.__closure__)
        self.bindings = generation._author_value(
            _source_generation_bindings(reader), set(), self.held)
        self.component_builds = self.predecessor_adoptions = 0

    def is_closed(self):
        return self.closed

    def _open(self, *, allow_failed=False):
        require(not self.closed and (allow_failed or not self.failed),
                "source-generation construction is closed or failed")
        require(self.reader is self._owners[0] and self.memo is self._owners[1]
                and type(self.reader) is self._owners[2] and type(self) is self._owners[3]
                and self.read_argument is self._owners[4],
                "source-generation initializer identity changed")
        matcher, original = _author_snapshot_matches, generation._author_value
        require(type(matcher) is FunctionType and type(original) is FunctionType
                and all(left is right for left, right in zip((
                    matcher, matcher.__code__, matcher.__defaults__, matcher.__kwdefaults__,
                    matcher.__closure__, original, original.__code__, original.__defaults__,
                    original.__kwdefaults__, original.__closure__), self._snapshot_matcher, strict=True)),
                "complete source-generation snapshot comparator changed")
        require(matcher(_source_generation_bindings(self.reader,
                    None if self.default_callback is None else self.default_callback[0]), self.bindings),
                "complete source-generation class/function/namespace changed")
        self.memo._require_open()

    def _same_read(self, read):
        require(type(read) is MethodType and read.__self__ is self.reader
                and read.__func__ is type(self.reader).read,
                "source-generation callback belongs to another initializer")
        if self.take is not None:
            require(read.__self__ is self.take.__self__
                    and read.__func__ is self.take.__func__,
                    "source-generation bound callback changed")

    def _observe_predecessor(self, name):
        self._open()
        raw = self.take(name)
        require(self.guard.physical.read(name) == raw
                and self.predecessor_sources.setdefault(name, raw) == raw,
                "source-generation predecessor input changed: " + name)
        return raw

    def _verify(self, *, allow_failed=False):
        self._open(allow_failed=allow_failed)
        if self.mode == "legacy":
            require(self.guard is None and self.component is None and self.partial is None,
                    "external callback acquired a shared component construction")
            return
        if self.guard is None:
            require(self.phase in ("new", "binding")
                    and (self.take is None or self.phase == "binding")
                    and not self.predecessor_sources and self.component is None,
                    "unbound source-generation construction retained state")
            return
        self._same_read(self.take)
        current_default = _default_physical_callback(self.reader, self.read_argument)
        require(current_default is not None and all(left is right for left, right in zip(
                    current_default, self.default_callback, strict=True)),
                "retained default physical callback identity changed")
        self.guard.verify()
        for name, raw in tuple(self.predecessor_sources.items()):
            require(self.guard.physical.read(name) == raw == self.take(name),
                    "complete source-generation predecessor input changed: " + name)
        if self.predecessors_value is not None:
            require(tuple(sorted(self.predecessors_value.items())) == self.predecessors_bytes
                    and products.canonical(self.reference_value) == self.reference_bytes,
                    "complete source-generation predecessor data changed")
        if self._evidence_namespace is not None:
            require(self._evidence_namespace.keys() == self._evidence_bindings.keys()
                    and all(self._evidence_namespace[name] is value
                            for name, value in self._evidence_bindings.items()),
                    "complete selected physical-consumer namespace changed")
        selected = self.component if self.component is not None else self.partial
        if selected is not None:
            require(type(selected) is physical_evidence.replay.RootInputs
                    and selected.take is self.take,
                    "component construction belongs to another source callback")
            if self.component is None:
                selected.root_relation.verify()
                for name, raw in tuple(selected.captures.items()):
                    require(selected.read(name) == raw,
                            "partial component source changed: " + name)
            else:
                require(all(left is right for left, right in zip(
                            (selected.take, selected.constructor_inputs, selected.root_relation),
                            self._component_owners, strict=True))
                        and selected.native_predecessors == self.predecessors_value
                        and products.canonical(selected.native_reference) == self.reference_bytes,
                        "complete component construction owner or predecessor changed")
                selected.verify()

    def predecessors(self, read, *, _author_memo=None):
        self._open()
        require(self.phase == "new", "source-generation predecessor order differs")
        self._same_read(read)
        require(_author_memo is self.memo, "source-generation author owner changed")
        default = _default_physical_callback(self.reader, self.read_argument)
        if default is None:
            self.mode, self.phase = "legacy", "legacy-predecessors"
            try:
                return generation.source_predecessors(read, _author_memo=self.memo)
            except BaseException:
                self.failed = True
                raise
        self.mode, self.default_callback = "shared", default
        self.bindings = generation._author_value(
            _source_generation_bindings(self.reader, default[0]), set(), self.held)
        self.take, self.phase = read, "binding"
        try:
            self.guard = generation._SourceAuthorScope(read, memo=self.memo)
            for module in (sys.modules[__name__], physical_evidence,
                           physical_evidence.replay, previous, _ordinary_release):
                constructor._checked_module(module, self.guard.physical.read)
            self.phase = "predecessors"
            old, reference = generation.source_predecessors(
                self._observe_predecessor, _author_memo=self.memo)
            require(type(old) is dict and old
                    and all(type(name) is str and type(raw) is bytes
                            for name, raw in old.items()),
                    "complete immutable source-generation predecessors required")
            self.predecessors_value = dict(old)
            self.predecessors_bytes = tuple(sorted(old.items()))
            self.reference_bytes = products.canonical(reference)
            self.reference_value = deepcopy(reference)
            self._verify()
            return dict(old), deepcopy(reference)
        except BaseException:
            self.failed = True
            raise

    def _component_start(self, memo):
        self._open()
        require(self.phase == "component-building" and memo is self.memo
                and self.component is None and self.partial is None,
                "one original component construction is required")
        self._verify()

    def component_predecessors(self, component, memo):
        self._component_start(memo)
        require(type(component) is physical_evidence.replay.RootInputs
                and component.take is self.take,
                "component predecessor callback belongs to another initializer")
        self.partial = component
        # The original first derivation already checked every inverse and
        # original check_program. Reobserve its full actual input domain through
        # this component's independent physical/callback reader before adoption.
        for name, raw in self.predecessor_sources.items():
            require(component.read(name) == raw,
                    "component predecessor differs from its initializer: " + name)
        self._verify()
        self.predecessor_adoptions += 1
        require(self.predecessor_adoptions == 1,
                "component predecessor acquisition inventory exceeded")
        return dict(self.predecessors_value), deepcopy(self.reference_value)

    def component_inputs(self, read, *, _author_memo=None):
        self._verify()
        self._same_read(read)
        require(self.phase == "record" and _author_memo is self.memo
                and self.component_builds == 0,
                "component construction escaped its original physical-consumer site")
        self.phase = "component-building"
        try:
            selected = physical_evidence.replay.RootInputs(
                self.take, _author_memo=self.memo, _source_owner=self)
            require(selected is self.partial and self.predecessor_adoptions == 1,
                    "the original component constructor did not consume its own predecessor")
            self.component = selected
            self.partial = None
            self._component_owners = (selected.take, selected.constructor_inputs, selected.root_relation)
            self.component_builds += 1
            self.phase = "component"
            self._verify()
            return selected
        except BaseException:
            self.failed = True
            raise

    def checked_record(self, read, *, _author_memo=None):
        self._verify()
        self._same_read(read)
        require(_author_memo is self.memo, "physical evidence author owner changed")
        if self.mode == "legacy":
            require(self.phase == "legacy-predecessors", "external callback evidence order differs")
            try:
                result = physical_evidence.checked_record(read, _author_memo=self.memo)
                self.phase = "legacy-record-checked"
                return result
            except BaseException:
                self.failed = True
                raise
        require(self.phase == "predecessors",
                "physical evidence must follow the complete predecessor guard")
        raw = self.take(physical_evidence.SELF)
        require(raw == physical_evidence.EXECUTED_SOURCE,
                "complete actual physical-consumer source differs")
        selected = constructor._selected(raw, ((
            "inputs = replay.RootInputs(read, _author_memo=_author_memo)",
            "inputs = _source_generation_owner.component_inputs(read, _author_memo=_author_memo)"),))
        original = physical_evidence.checked_record
        namespace = dict(vars(physical_evidence), _source_generation_owner=self)
        code = constructor._bridge_code(selected, physical_evidence.__file__, "checked_record")
        function = FunctionType(code, namespace, original.__name__, original.__defaults__,
                                original.__closure__)
        function.__kwdefaults__ = original.__kwdefaults__
        self._evidence_namespace = namespace
        self._evidence_bindings = dict(namespace)
        self.phase = "record"
        try:
            result = function(read, _author_memo=self.memo)
            require(self.phase == "component" and self.component_builds == 1,
                    "complete physical evidence did not use its original component constructor")
            self._verify()
            self.phase = "record-checked"
            return result
        except BaseException:
            self.failed = True
            raise

    def capture(self, read, report, *, _author_memo=None):
        self._verify()
        self._same_read(read)
        require(_author_memo is self.memo, "source-generation capture author owner changed")
        if self.mode == "legacy":
            require(self.phase == "legacy-record-checked", "external callback capture order differs")
            try:
                generation.capture_source_generation(read, report, _author_memo=self.memo)
                self.phase = "legacy-captured"
                return
            except BaseException:
                self.failed = True
                raise
        require(self.phase == "record-checked" and type(report) is dict and not report,
                "source-generation data precedes complete physical evidence")
        selected = self.component
        # Every original recorded input is physically reread by verify() and
        # the initializer callback, rather than being accepted from the report.
        for name, raw in tuple(selected.captures.items()):
            require(read(name) == raw and selected.read(name) == raw,
                    "source-generation initializer differs from its actual component: " + name)
        self._verify()
        report.update(deepcopy(selected.source_generation))
        self.phase = "captured"

    def close(self):
        require(not self.closed, "source-generation construction is already closed")
        try:
            # A failed operation still checks all custody established before its
            # original exception; it never returns a partial report or reader.
            self._verify(allow_failed=True)
        finally:
            self.closed = True
            self.component = self.partial = None
            self._component_owners = self.default_callback = None
            self._evidence_namespace = self._evidence_bindings = None
            self.predecessors_value = self.reference_value = None
            self.predecessors_bytes = self.reference_bytes = None
            self.predecessor_sources.clear()
            self.take = self.guard = None
            self.held.clear()


def _input_class():
    raw = Path(historical.__file__).read_bytes()
    require(products.pin(raw) == HISTORICAL_PIN and raw == historical.EXECUTED_SOURCE,
            "complete retained source-generation selector differs")
    chosen = constructor._selected(raw, (
        ('schema="hepta.hia.current-prepare-source-generation-binding.v1"',
         'schema="hepta.hia.current-prepare-source-generation-binding.c6-v1"'),
        ('generation.source_predecessors(self.read)',
         '_source_generation_owner.predecessors(self.read, _author_memo=_source_author_memo)'),
        ('physical_evidence.checked_record(self.read)',
         '_source_generation_owner.checked_record(self.read, _author_memo=_source_author_memo)'),
        ('generation.capture_source_generation(self.read, selection)',
         '_source_generation_owner.capture(self.read, selection, _author_memo=_source_author_memo)'),
    ))
    namespace = dict(vars(historical), __name__=__name__, SELF=SELF,
        EXECUTED_SOURCE=EXECUTED_SOURCE, generation=generation,
        physical_evidence=physical_evidence)
    code = previous._class_code(chosen, historical.__file__,
                                "CurrentPrepareSourceGenerationInputs")
    selected = __build_class__(FunctionType(code, namespace),
        "CurrentPrepareSourceGenerationInputs", previous.CurrentPrepareInputs)

    class CurrentPrepareSourceGenerationInputs(selected):
        def __init__(self, root=ROOT, read=None, *, physical=None):
            # This local owner spans exactly this initializer, including its
            # nested physical readback.  It is never stored on the reader.
            memo = generation._SourceAuthorMemo()
            owner = None
            try:
                owner = _SourceGenerationOwner(self, memo, read_argument=read)
                original = selected.__init__
                private = dict(original.__globals__, _source_author_memo=memo,
                               _source_generation_owner=owner)
                initialize = FunctionType(original.__code__, private, original.__name__,
                                          original.__defaults__, original.__closure__)
                initialize.__kwdefaults__ = original.__kwdefaults__
                initialize(self, root, read, physical=physical)
                require(owner.phase in ("captured", "legacy-captured"),
                        "complete source-generation initializer did not finish its original phases")
            finally:
                try:
                    if owner is not None:
                        owner.close()
                finally:
                    memo.close()
    return CurrentPrepareSourceGenerationInputs


def _retained_namespace():
    namespace = dict(vars(retained),
                     CurrentPrepareProductInputs=CurrentPrepareSourceGenerationInputs)
    for name, value in vars(retained).items():
        if type(value) is FunctionType and value.__globals__ is vars(retained):
            selected = FunctionType(value.__code__, namespace, name, value.__defaults__, value.__closure__)
            selected.__kwdefaults__ = value.__kwdefaults__
            namespace[name] = selected
    return namespace


def _selection_namespace(*, rebase_class=None):
    selected = _retained_namespace()["_selection_namespace"]()
    require(selected["CurrentPrepareInputs"] is CurrentPrepareSourceGenerationInputs,
            "complete c6 current input class was not selected")
    if rebase_class is not None:
        require(type(rebase_class) is FunctionType, "an explicit complete rebase is required")
        selected["_rebase_class"] = rebase_class
    return selected


def make_reader(outer=None, *, base=None, rebase_class=None):
    namespace = _retained_namespace()
    namespace["_selection_namespace"] = lambda: _selection_namespace(rebase_class=rebase_class)
    return namespace["make_reader"](outer, base=base)


def checked_preimages(current, old, read=None, *, base_paths=None, base_check=None):
    return _selection_namespace()["checked_preimages"](
        current, old, read, base_paths=base_paths, base_check=base_check)


CurrentPrepareSourceGenerationInputs = _input_class()
