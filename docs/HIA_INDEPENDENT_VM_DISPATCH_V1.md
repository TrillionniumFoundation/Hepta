# Independent VM prepared dispatch, version 1

Profile: `hepta.hia.independent-vm.prepared-dispatch.v1`.

This profile explicitly changes the source VM implementation used by the Slot
component observer. It is neither a native compilation receipt nor unchanged
qualification of the old interpreter. The old failed complete-source gate and
its partial streams remain evidence for the original D14 implementation.

## Execution and independence

The controller's original assembly is assembled and verified before preparing
immutable metadata. Each ABI entry constructs a fresh `IndependentMachine`
through its actual constructor, with the original 4,000,000-step, 16 MiB
scratch, and depth-128 limits. The original runtime implementation and
`tests/hia_independent_vm.py` remain unchanged. The latter continues to
disable package-native fallback. The observer additionally recompiles the fixed 331-byte independent source as
data and binds the actual package-prohibition function's code, defaults, closure,
and module globals to that exact original. Before each entry it rejects a
selected native scalar reference or late replacement of that prohibition.

The opt-in dispatcher admits only its exact ordinary prepared program and an
explicit plain direct interpreter subclass whose constructor, operation, and
invocation remain the original raw instance functions. Static or class method
wrappers, a custom metaclass, extra subclass behavior, altered source bytes,
decoder bindings, defaults, bytecode, function objects, or word maps retain the
original interpreter path. A subclass change after preparation also invalidates
the path. If invocation changes after machine construction, only the dispatcher's
own temporary instance method is removed before actual dynamic method lookup.

Prepared opcode branches retain the original native/package selection prefix,
operation body, result validation, resource effects, every tick, and every
terminator. Comparison specialization remains limited to exact builtin ints;
non-builtin comparisons retain all six original effects. Every root invocation
releases the exact temporary invocation binding, including exceptional exits.
No collector setting, collection call, World lifetime, input order, expected
observation, or fake-provider boundary is changed.

## Complete bound source and costs

The Slot builder's complete INPUTS closure additionally includes the dispatcher,
its existing controls, the new subclass controls, and this profile. The
independent reader requires all sixteen profile source pins, including the
observer, reader, ordinary runtime, prepared runtime, unchanged independent
machine, builder, tests, packaging manifest, this document, and the existing five-file bootstrap observer history chain, to match the
same physically recaptured product closure.

Each observer records the prepared canonical and structured program digests,
opcode relation digest, instruction count, and actual monotonic/process CPU
nanoseconds for assembly, verification, metadata preparation, dispatch creation,
and its profile binding. These costs remain inside the existing supervisor
deadline. Every completed entry is counted as prepared or fallback, and actual
runtime ticks are accumulated. Qualification requires all returned entries to
use the admitted prepared profile, no fallback entries, positive measured
preparation costs, and the original per-entry tick bound. A fallback remains
valid ordinary execution; it does not qualify as this declared prepared profile.

## Original complete gate

The original qualifier and its time constants are unchanged: all 248 original
cases and all 7,574 derived cases, each group's two fresh independent original
runs before candidate execution, the complete original 36-source oracle,
original providers and collector, 180-second original children, 1,800-second
candidate children and total budget, and the original five-second cleanup.

The v4 independent reader continues to consume every original raw/public stream,
ordered started/stopped pair, traceback, SQL prefix, lifetime, collector witness,
source-before/after snapshot, and child receipt. Its new named VM subprofile
refuses old unlabelled VM data as evidence of this successor. The old sources and
reader remain available at the original immutable D14 revision.

## Retained dispatch history control

The original dispatch control also reads the complete service-bootstrap observer
predecessor. D14 already contains its later 42,014-byte retention successor and
the strict recovery reader, but the old test selected only the earlier
41,108-byte reader. The test now exercises both complete domains: the exact
41,108-byte dispatch successor and the exact current retention successor,
recovering the same 40,879-byte original. Both frozen readers and fixtures are
unchanged; missing fixture and terminal source mutation remain refusals in both
domains. This is separate from interpreter performance and preserves the
original D14 failure and first candidate's 54-success/one-error result.
