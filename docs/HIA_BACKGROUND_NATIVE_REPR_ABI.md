# Native builtin value representation

This independently frozen component extends the real background worker exception
path with native scalar and exact-container formatting. The actual worker
receives and retains a real exception Value, reads its actual args, formats the
native values, and produces the same report text as the retained CPython oracle.

## Scalar capsule

The six-word native entry accepts an input header consisting of magic
`HIASRP01`, kind, mode and integer digit limit, followed by the actual scalar
bytes. Kind is 0 None, 1 bool, 2 int, 3 binary64, 4 str or 7 bytes. Mode 0 is
str and mode 1 is repr. A digit limit of zero disables that limit. The output
is the exact bytes, and the native return is their length. The capsule has
three actual HIA leaves: scalar policy, Unicode string repr and binary64 format.
Its mechanical bridge only dispatches to those fixed bodies.

The scalar gate compares 15,680 native operations and 37 rejection controls
with the original Python oracle, including exact and insufficient capacities,
IEEE754 boundary values, surrogatepass strings and every byte value.

## Worker container path

The worker capsule contains four HIA policies and the three-leaf scalar
capsule. It owns real native stack frames and uses one actual Q09 Value
snapshot for each container. Every returned key/value cap is held until its
real Q05/78 consumed receipt. Lists, dictionaries, tuples, nesting and cycles
use Python punctuation and exact scalar representations. The actual output
is captured as a Value string, then the inherited worker constructs the
real rejection or worker-failure report.

Six new worker cases and all nine inherited worker cases passed against the
same native products. Three initial failures occurred before the formatter
during global/Runtime/BG initialization; their original reports are retained.
The same three commands, unchanged assertions and 400-second budgets passed
in a separately recorded recheck. No failed report was overwritten.

## Scope and budgets

The independently installed BG child has 60 recursively expanded HIA algorithm
leaves and 11,411,896 text bytes, both within the original 64-leaf and 16 MiB
limits. The physical offset/extent/SHA tree is recorded in the construction
receipt. Capsule names are not counted as replacements for their child leaves.

This checkpoint uses the retained NI3 parent, Value115 and historical public
proof as an explicit component baseline. It does not qualify the final shared
root, the current proof rebinding or complete release. Generic object repr,
complete allocation failure recovery and final public Future protocols remain
open. The final installation keeps the single actual Value arena and imports
the final separately built proof products; it does not substitute this
historical parent for that final graph.
