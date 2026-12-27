# A checked alternative for the scanner's private 32-bit fields

The [candidate](state_fields.hepta) changes only helpers f38 and f39. The
ordinary scanner and the keyword compiler still ship their original byte
operations. The experiment checks an alternative for exclusive, initialized
memory with 64-bit usize. If eight bytes remain, a little-endian load
provides the lower four bytes. The corresponding write restores the upper
32 bits unchanged. With fewer than eight bytes remaining, the candidate
performs the original byte operations in order. If the buffer runs out,
a store can leave a prefix before the bounds trap.

## Symbolic check

[verify_state.py](verify_state.py) pins both source files and the candidate.
It assembles both full originals, substitutes the two HIA definitions in
memory, assembles both alternatives, and requires that each pair of helpers
has identical verified Core bodies across the two modules. It reads the
actual SSA instructions and rejects unexpected operations and control flow.

Z3 compares both sets of bodies against one four-byte specification. Length,
offset, value and a byte index are unconstrained 64-bit words. Initial
memory is a symbolic byte array. Bounds arithmetic in the reference uses
65 bits. A freely chosen in-range index checks the final value of any byte,
including writes before a trap. Checked shifts must use valid constant
counts. Both implementations must agree with the specification on the
bounds outcome, returned value on success and observed byte. For the two
new bodies the wide guard must also be equivalent to the full-span check.

The [recorded queries](refinement.json) have 14 unsatisfiable difference
conditions. Four defective variants yield satisfiable conditions when one
mask bit is flipped or a four-byte tail is admitted as an eight-byte span.
The model assumes the documented operation semantics, a single exclusive
buffer, no external observations during access, and sufficient execution
budget. It checks neither the physical access trace nor equal fuel usage.
It trusts the parser, Core checker, symbolic interpreter and Z3.

## Native check

The [native regression](test_native_state.py) drives each implementation
through 162 cases in the Core VM, then builds a fresh seed and B1. B1
compiles each probe for a Linux x86-64 child. Both forms must match the
byte oracle. Shared output preserves bytes written before SIGILL. A mirror
captures the full 64-bit read before the 32-bit ABI return.

The [native result](native.json) records 324 VM and 324 native calls. The
native calls include 236 successful returns, 32 read traps and 56 write
traps. Of the write traps, 36 retain a partial prefix. This comparison
covers the helper bodies. It gives no timing bound or release qualification
for a replacement compiler. Changing the default would also require fresh
module images, descriptors, source identities and generation controls.

## Reproduction

Use a trusted Linux x86-64 checkout with CPython 3.12, Z3 4.15.4 and Debian
GNU ld 2.44. The native regression requires the pinned seed, B1, runner
and probe bytes. From the repository root run

```sh
d=experiments/hia_scanner_state
out=$(mktemp -d)
python -I -B "$d/verify_state.py" > "$out/refinement.json"
cmp "$d/refinement.json" "$out/refinement.json"
python -I -B "$d/test_native_state.py" -v > "$out/native.json"
cmp "$d/native.json" "$out/native.json"
```
