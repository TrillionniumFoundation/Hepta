# Making an explicit Core plan fit the native compiler

On Hepta `1d4bfcaea9e2799c140d08c49f7ac9e2e4c31283`, two ordinary native
compilation paths both [decline 26 assembly files](../../experiments/hia_agent_audit/joined-1d4bfca.json).
A wider experimental compiler [covers seven](../../experiments/hia_agent_audit/alternate-1d4bfca.json).
This example handles the other 19 through explicit plans. The original files
and the installed compiler remain unchanged.

The [replay](evidence.json) produced 24 Linux x86-64 ELF objects. For each
object the HIA assembly compiler and the HIA parser feeding the Core JSON
compiler produced equal bytes. Both paths share the machine emitter.
The 34,157 calls below are finite functional comparisons. Most come from
four small integer programs. No speed claim follows from the counts.

| Input family | Inputs | Plan | Calls |
|---|---:|---|---:|
| AArch64 code generators | 3 | Recompute a scalar and pack bounded fields in two of the three | 18 |
| Primitive signed integer examples | 4 | Recheck the complete v6 body as v8, retaining exports | 32,896 |
| Components, root coin, region scalars | 3 | Explicit sorted scalar exports, test one function per module | 341 |
| Scans, state transitions and four numerical programs | 9 | A typed internal HIA adapter per selected entry | 902 |

## A context-dependent change with a separate consumer

The three programs construct AArch64 machine code. The issue lies in
the x86-64 build of those generators. Their hottest constraint for
admission is a 16-parameter limit on each block. The [plan](plans.json)
names the exact original Core, function, blocks and argument positions.
No compiler table, frame, ownership limit or global default changes.

* On every incoming edge into the selected blocks, the row start is the
  cursor plus 40, modulo 2^64. The source checker follows both operands
  together across every predecessor. It requires an establishing addition
  with the specified literal and checks cyclic flows inductively.
  The new block recomputes this scalar with a wrapping add.
* In two generators three blocks still need one more slot. Every origin
  of the parser state is in 0 through 3, and every origin of the flag is
  0 or 1. The checker follows both arms of each select, loop entry and
  loop backedges. The incoming word is `(state + state) | flag`.
  The receiving block recovers the state by logical right shift by one
  and the flag by masking the low bit. A constant shift of one is defined
  for u64. Two Z3 bit-vector queries exclude an incorrect recovered field
  over these ranges.
* [check.py](check.py) parses an independently supplied candidate and
  checks its exact parameters, operations and incoming projections.
  Removing the recognized insertions and restoring the old edge slots must
  recover the complete verified source. The source-invariant routines are
  shared with the [proposer](plan.py). A changed literal, opcode, module or
  incoming operand remains valid Core but must fail the plan check. The
  12 changed candidates were rejected before native execution.

| Source | Original maximum | Planned maximum | Flat x86-64 bytes | Workloads |
|---|---:|---:|---:|---:|
| hia_a64_cold/cold.hepta | 18 | 16 | 285,128 | 8 |
| hia_a64_native/native.hepta | 18 | 16 | 279,325 | 8 |
| hia_a64_self/compiler.hepta | 17 | 16 | 97,774 | 2 |

Both native routes also agree on each flat image. For the execution check
the object profile changes only the module label and exposes the internal
`f0` entry. All 18 inputs and expected outputs were regenerated from the
source reference and matched the respective historical Android records.
Each generator processed its **original** source and the original common
compiler source, or the corresponding admitted packet. The 18 x86-64 runs
returned the expected lengths and bytes. This run does not execute newly
generated AArch64 code, establish new mobile device qualification or prove
all target instructions correct.

## Other input contracts

The four older integer programs retain their function bodies, types and
exports. Each is checked against a mathematical oracle on dividends from
−128 to 128 and nonzero divisors from −16 to 16. Extending that comparison
to all values, including defined trap behavior, needs separate evidence.
No general Core-version migration is inferred.

The nine buffer programs include maxmargin, whose implicit scalar export
list otherwise contains only helper functions. The HIA wrapper calls the
specified function with valid, disjoint internal buffers. The state tasks
receive an eight-byte seed buffer. The remaining wrappers ignore unused
arguments. All original functions are compared structurally after removing
the wrapper. These tests do not expose a C interface for untrusted pointers.
The original hosted foreign buffer checks are recorded [separately](../../experiments/hia_agent_audit/buffer-1d4bfca.json).

## Reproduction

Use Linux x86-64 with a clean, trusted checkout of the source above, GNU
ld, Python 3.12 and Z3 Python bindings. Set REBUILD to the output of
[the native replay](../hia_native_rebuild/README.md). Set CLANG to the
Clang 20 executable matching the repository's historical AArch64 support
object receipt. The two support objects are regenerated solely as inputs
for the AArch64 linkage workloads. They are never run on the host.

Run from this directory, with SOURCE, REBUILD and CLANG absolute.

```sh
set -eu
work=$(mktemp -d)
ulimit -c 0
python3 -IB prepare_support.py "$SOURCE" "$work/support" "$CLANG"
python3 -IB fixtures.py "$SOURCE" "$work/fixtures" "$work/support"
python3 -IB profiles.py "$SOURCE" "$REBUILD" "$work/fixtures" > "$work/observed.json"
cmp evidence.json "$work/observed.json"
```

The example uses Python to propose and check explicit edits, prepare data,
drive the native programs and compare results. HIA emits the tested x86-64
object bytes, GNU ld links the shared libraries and the operating system
loads them. Replay runs local trusted native code. No shared installation,
automatic optimization, default adoption or production qualification occurs.
