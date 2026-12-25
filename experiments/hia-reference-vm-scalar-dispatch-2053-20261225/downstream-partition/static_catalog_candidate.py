"""Developer-only static rule descriptor candidate. No admission result is cached."""
from hashlib import sha256
import inspect
from pathlib import Path
from types import MappingProxyType

ORIGINAL_OPCODE_SOURCE_SHA256 = "89b65445d62f2b2c1476a8b70bb7dddf432aedba9bc021793c66cdcb5e705a75"

def make_candidate(module):
    if sha256(Path(module.__file__).read_bytes()).hexdigest() != ORIGINAL_OPCODE_SOURCE_SHA256:
        raise ValueError("exact original opcode source required")
    original = module.check_instruction
    original_match = module._matches
    try:
        if (sha256(inspect.getsource(original).encode()).hexdigest() != "3bdd77b39661c7331896677abfc4979611df165ebcbfd24be60eaba7f4e586f8"
                or sha256(inspect.getsource(original_match).encode()).hexdigest() != "8c27986143683ee86948ad6c37cada2ce541b0ea0e6d03ffbc25fa97993ba2bd"):
            return original
    except (OSError, TypeError):
        return original
    groups = module._GROUPS
    original_catalog = module.OPCODES
    if (type(groups) is not MappingProxyType or type(original_catalog) is not MappingProxyType
            or any(type(k) is not str or type(v) is not frozenset
                   or any(type(t) is not str for t in v) for k, v in groups.items())):
        return original

    def descriptor(rule):
        if type(rule) is not str:
            raise ValueError("closed catalog requires exact rule strings")
        if rule.startswith("="):
            return (0, int(rule[1:]))
        rule = rule.removeprefix("declared:")
        if rule in groups:
            return (1, groups[rule])
        return (2, rule)

    plans = {}
    for spec in original_catalog.values():
        if (type(spec) is not module.OpcodeSpec or type(spec.name) is not str
                or any(value is not None and (type(value) is not tuple
                       or any(type(t) is not str for t in value))
                       for value in (spec.operands, spec.results))
                or any(type(value) is not tuple or any(type(t) is not str for t in value)
                       for value in (spec.attributes, spec.effects))):
            continue
        # Store immutable metadata only, not an instruction, program,
        # validity result, selected image, or dynamic input. Malformed rules
        # in a private replacement spec are never a new construction error:
        # omit their plans and retain original call-time error precedence.
        try:
            plans[id(spec)] = (spec, spec.name, spec.operands, spec.results,
                             spec.attributes, spec.effects,
                             None if spec.operands is None else tuple(descriptor(x) for x in spec.operands),
                             None if spec.results is None else tuple(descriptor(x) for x in spec.results))
        except (ValueError, TypeError, OverflowError):
            continue

    def matches(parsed, typ, operands):
        kind, value = parsed
        if kind == 0:
            return typ == operands[value]
        if kind == 1:
            return typ in value
        return typ == value

    def check(spec, operands, results, attributes):
        plan = plans.get(id(spec))
        # A private caller can fabricate dataclass instances, custom
        # types/containers, malformed metadata, or rebind the catalog.
        # Such calls run the literal unchanged original checker.
        if (plan is None or spec is not plan[0]
                or module._GROUPS is not groups or module.OPCODES is not original_catalog
                or module._matches is not original_match
                or spec.name is not plan[1] or spec.operands is not plan[2]
                or spec.results is not plan[3] or spec.attributes is not plan[4]
                or spec.effects is not plan[5]
                or type(operands) not in (list, tuple) or type(results) not in (list, tuple)
                or type(attributes) is not dict
                or any(type(x) is not str for x in operands)
                or any(type(x) is not str for x in results)
                or any(type(x) is not str for x in attributes)):
            return original(spec, operands, results, attributes)

        # The original order, actual input checks, messages and codes are
        # unchanged. Only interpretation of immutable rule metadata differs.
        if set(attributes) != set(spec.attributes):
            raise module.OpcodeRejected(f"{spec.name}: expected exactly {', '.join(spec.attributes)} attributes", "E_HIA_FORMAT")
        for actual, rules, label, parsed in ((operands, spec.operands, "operand", plan[6]),
                                            (results, spec.results, "output", plan[7])):
            if rules is not None:
                if len(actual) != len(rules):
                    raise module.OpcodeRejected(f"{spec.name}: wrong {label} count", "E_HIA_TYPE")
                if any(not matches(rule, typ, operands) for rule, typ in zip(parsed, actual)):
                    code = "E_HIA_LOAN" if label == "operand" and spec.name in {"borrow.read", "borrow.mut"} else "E_HIA_TYPE"
                    raise module.OpcodeRejected(f"{spec.name}: {label} types must match {rules}", code)
        effects = set(spec.effects)
        if spec.name == "const" and not module.scalar_value_valid(attributes["value"], results[0]):
            raise module.OpcodeRejected("constant must be an exactly typed scalar", "E_HIA_TYPE")
        if spec.name == "int.cast":
            if type(attributes["mode"]) is not str or attributes["mode"] not in {"checked", "wrap"}:
                raise module.OpcodeRejected("unsupported integer cast", "E_HIA_TYPE")
            if attributes["mode"] == "checked":
                effects.add("trap")
        return frozenset(effects)
    return check
