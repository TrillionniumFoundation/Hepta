# Shared resource-module kernel, first increment

This is an explicit source-authoring entry for the existing HIA compiler kernel.
It creates a new producer and a new object profile. Existing scalar, borrowed
v1, borrowed-write v2, and borrowed-CFG v3 producers and their artifacts remain
unchanged.

The intended first program is the original ten-function closure rooted at
`f121`: `f37, f36, f39, f112, f113, f38, f35, f96, f98, f121`.
Those original functions contain 47 blocks and 360 operations. Their bodies,
ordered parameters and `read, write, trap` effect declarations are retained.
In particular, `f96` and `f98` have scalar parameters but still declare the
original effect mask 14; `f112`, `f113`, and `f121` retain readbuf before
mutbuf. The compiler source is bound by the full original assembly digest and
each retained function span in the Source controls.

## Source selection and shared semantics

`tools/hia_module_kernel_sources.py` parses the actual existing Python
authoring sources and selects a deterministic direct-call closure. It does not
execute those source strings. Selected function bodies keep their original
names and exact source text. Missing callees, duplicate definitions and indirect
calls fail selection. Only declared module seams may replace kernel definitions;
the parser, CFG edge transfer, graph validation, resource-origin propagation,
argument copying, frame layout and instruction encoding definitions protected
by `SHARED_SEMANTICS` cannot be shadowed.

`tools/generate_hia_resource_module_object.py` supplies the module-frame,
signature, closed instruction-admission and object-wrapper seams. It uses the
existing Builder, compact CFG pass and Core admission for the generated
producer. The generated file is
`examples/hia_bootstrap/resource_module_object.hepta`.

The shared kernel retains general block discovery, the bounded work queue,
entry arity checking, typed block edges, simultaneous argument transfer,
loop/backedge handling and exact resource-origin joins. Two words are copied
for each resource descriptor. The first admitted profile permits u64 scalar
results and the parameter vector u64/readbuf/mutbuf; resource positions are
never inferred from a fixed first-argument convention. A block join must
preserve the same resource origin and parent relationship on every predecessor.

The admitted operations cover the original closure's constants, ordinary
acyclic calls, wrapping integer casts, scalar arithmetic and bit operations,
unsigned comparisons, boolean operations, select, byte-buffer length, load
and store. Store is a true zero-output operation. Existing bounds, checked
shift and resource-access checks remain in the shared implementations.
Allocation, creation of new loans, returned resources and recursive call
cycles are outside this increment. CFG loops are supported; direct self calls
are explicitly refused. The existing compiler's separately checked tail-self
lowering is not enabled by this module entry.

## Independent frame and symbol identity

The profile is `hia.resource-module-kernel.v1-linux-x86_64`.

| Field | Exact contract |
| --- | --- |
| Input frame magic | Eight ASCII bytes `HIARSC01` |
| Frame version | 1 |
| Integer encoding | Unsigned little-endian 64-bit words |
| Import record | 22 words, followed by its three name strings |
| Function parameter codes | 1 = u64, 6 = readbuf, 7 = mutbuf; complete original order |
| Function result | One u64, code 1 |
| Block/value codes | u64 1, usize 2, u8 4, bool 5, readbuf 6, mutbuf 7 |
| Effect field | Original mask, restricted to read/write/trap bits; allocation is refused |
| ELF object marker | Four ASCII bytes `HRK1` in `e_flags` |
| Internal symbol prefix | `.hia_resource_kernel_v1.` |
| Public symbol prefix | `.hia_resource_entry_v1.p` |

Import records retain the alias, module and function name lengths, parameter
count, result code, all 16 parameter slots and effect mask. Unused parameter
slots must be zero. Namespace identity binds both module and function names,
the complete ordered type vector, result type and effects. Imports and local
functions pass the same explicit signature checks.

An internal suffix encodes `m`, four hex digits for the module length, the
module, `f`, four hex digits for the function length, the function, then
`p`, two hex digits for the parameter count, two digits per parameter type,
`r` plus the result code, and `e` plus the effect mask.

A public entry is:

```text
.hia_resource_entry_v1.p<count:02x><each-type:02x>r01e<effects:02x>.<logical-name>
```

The complete public name must fit 128 bytes, in addition to the original
64-byte logical-name limit. With 16 parameters, a 63-byte logical name produces
128 bytes and is accepted; a 64-byte name would produce 129 bytes and is refused
before output publication. The frame export and the Core export must agree.
There is no implicit default public entry.

## ABI and trust boundary

The public wrapper is the existing 13-byte x86-64 wrapper with a verified
relative call to the matching internal function. RDI points to caller-owned
16-byte argument slots. A scalar occupies its first word; a readbuf or mutbuf
occupies pointer and length words in the declared position. RSI points to a
caller-owned u64 result location. RAX reports zero ABI status; it is not the
logical u64 result.

The internal frame and call convention are retained from the existing compiler.
The wrapper does not establish allocation ownership or physical disjointness.
A separate owner must establish live, correctly sized, nonoverlapping resource
regions and keep readonly storage protected for the synchronous call. Numeric
bounds and static origin identities alone cannot prove those physical facts.
The companion linker, bridge, owned adapter and module workspace are separate
changes and are not supplied or qualified by this five-file increment.

## Build and Source controls

Run the explicit generator from a complete source checkout:

```sh
python -I -B tools/generate_hia_resource_module_object.py
python -I -B tools/generate_hia_resource_module_object.py --check
python -I -B tools/run_hia_unittest_gate.py tests.test_hia_resource_module_kernel.ResourceModuleKernelSourceTests
```

The Source class defines nine controls. They cover protected source provenance,
generated Core and assembly roundtrip, original ten-function identities,
scalar/mask-14 compilation, a dual-resource loop with differing block arities,
entry/edge arity and exact origin-join refusals, public wrapper bytes and call
target, the 128/129 public-name boundary, and closed-profile refusals.
Reference compilations run the generated HIA producer in the existing finite
VM with the original 2,000,000-step limit and private bounded buffers. A
rejected packet must leave the output sentinel unchanged. The tests do not
load or execute the emitted target object.

The producer keeps the existing bounds: source, output and workspace each
1 MiB; 128 functions; 1,536 blocks overall and 256 per function; 16 parameters;
2,048 SSA values per function; 8,192 operations; 262,144 Core nodes; and 12,000
relocations. Generation reports actual capacity and refuses over-limit output.
There is no increased budget or fallback producer.

A bounded reference run can exhaust its VM step allowance before a larger
valid closure finishes. That is a budget result, not evidence that the input
is semantically invalid. A separate development build may use the unchanged
B0 builder and original 20-second disposable compiler child under the original
180+3-second owner to produce an object. Such a result qualifies only that
recorded producer invocation and produced bytes. It does not execute `f121`,
establish cold bootstrap qualification or validate a whole linked program.

## Remaining integration

This increment does not register a new MCP profile, replace a default producer,
or alter old artifacts. General module frontend/linker/bridge integration,
native execution through the owned typed-vector adapter, official source
authority registration and ordinary qualification belong to subsequent
explicit changes.

The original complete compiler has 125 functions, 1,470 blocks and 8,136
operations, close to the unchanged 128/1,536/8,192 limits. It also needs a u32
top-level result, an R/W/W signature, additional bulk operations and the
existing restricted tail-self rule. The present ten-function object scope
does not claim those missing capabilities, whole-Core execution, refinement
proof, or unconditional memory safety.
