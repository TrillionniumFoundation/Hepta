# Checking the measured short JSON entry

[The result](result.json) covers all 424 added x86-64 bytes in
[the short-input experiment](../hia_short_inputs/README.md) from the
exported `json_marks` symbol to the first instruction of its previous
wrapper. It covers every fast length 0 through 15, every sequence of
bytes and each valid incoming state. The claim is conditional on the
machine and memory assumptions below.

[The verifier](verify.py) reads the ELF files as data. It has no dependency
on the emitter, C benchmark, generated controls or runtime loader. Both
timing records bind the same complete object and shared image hashes.
[The reader](decode.py) checks their section and symbol layouts, the
dynamic export, the RX mapping, relocations and all three RIP-relative
table addresses. It compares the code and table bytes across the two
images, then decodes both with a restricted instruction grammar. All
other encodings are rejected. The entry starts at object text offset
`0x6a0`, file offset `0x6e0` in the object and `0x17c0` in the linked
file. SHA-256 of just the 424 bytes is
`422145b455c0f40d0d5e4152023607f77a82a88aebed38ff3f5f98352dc10edd`.

## What was checked

1. Under the Linux x86-64 System V calling convention, the guard reads
   the five argument registers and writes only flags and caller-saved
   scratch registers R9 and R10. The unsigned branch conditions and
   carry tests match a separately expressed 65-bit interval contract.
   The fast path requires equal lengths at most 15, raw R8 at most two,
   non-null pointers, no end-pointer wrap and disjoint ranges.
   Other arguments, including nonzero unspecified high bits of a valid
   32-bit seed, enter the old wrapper with all five arguments and the
   stack unchanged. The 350 wrapper bytes equal the store16 wrapper in
   the relocatable objects. The linked private call target is checked.
   Verification of the old path stops at that handoff.
2. [The finite check](claims.py) compares the actual little-endian
   scalar words and pair dwords against the independent scalar reference.
   It covers 768 byte/state transitions, 196,608 word/state transitions
   and all 81 key classes. It verifies the high zero byte of each
   reachable dword and closure of the three states. The reference
   manually translates the two arms of the [fixed HIA source](../hia_state_workloads/tasks.hepta).
   [An additional comparison](crosscheck.py) evaluates the original HIA
   arms with the earlier independent checker. All 768 transitions agree.
3. Actual length branches determine whether the scalar load runs and
   which suffix of the seven pair steps executes. All ten tree nodes are
   visited. At each length the ordered read and write offsets obtained
   from signed displacements must each equal `0, ..., n-1` exactly.
   Zero length reads no buffer or table. The address queries check
   non-wrapping physical footprints, disjointness, separation of stores
   from the return slot and the table index arithmetic, including the
   32-bit class shift and dword load width.
4. The bit-vector model checks the little-endian word store at an
   arbitrary probe. Each length then has a separate composition query.
   The symbolic mark and successor functions range over closed
   three-state transducers. The finite check instantiates the relationship
   between two scalar steps and each packed row. The query follows
   zero-extension, shift counts, output byte observations and carry
   between steps. It compares a probe relative to the destination to
   sequential byte stores, checks unchanged memory outside the
   destination and compares all 64 bits of RAX to the final source state.
   The recognized `mov rax,r8` and `ret` terminate the path. No other
   fast instruction touches RSP, the stack or callee-saved registers.

All 20 premises were satisfiable. All 20 negated conclusions were
unsatisfiable with Z3 4.15.4, including a second run from exported
SMT-LIB queries. Any unknown result fails the check. SMT-LIB replay
covers the solver obligations only. The byte decoder, finite transition
enumeration, exact offset checks and image binding are separate checks.

[The mutation suite](controls.py) requires [34 specific rejections](controls.json).
Five edits change both ELF files in lockstep and must fail on a guard,
footprint, scalar value, instruction or fallback comparison before the
whole-image digests. Further controls change branch targets, operand
sizes, shifts, state acceptance, relocations, table data, source or
receipt identity. Incorrect limits, shifts and addressing also exercise
the solver's counterexample path. None of the images or mutations run.

## Assumptions and limits

The model assumes a normal little-endian call with a valid 8-byte
return slot, stack pointer and target, contiguous immutable RX image
and tables, live ordinary buffers, readable source, writable destination,
and support for unaligned accesses. Buffers must be separate from code,
tables and the return slot with no alternate aliases, concurrent access
or faults. Numeric address checks cannot establish these facts. The
caller observes final memory and the returned integer. Device memory,
volatile or intermediate observations, timing, speculation, atomicity
and loader behavior are outside the claim.

The trusted components include the restricted ELF reader and decoder,
handwritten instruction and HIA semantics, solver, Python and the
recorded identities. This is a local equivalence check. It leaves
the fallback implementation, the rest of the DSO, the full compiler,
the dispatch policy and other platforms unproved. No production profile
changes.

## Replay

Use Python 3.11 or newer, `z3-solver==4.15.4.0` and the matching
`z3` command. Only the optional rebuild uses trusted compiler sources,
Linux x86-64, Debian GCC 14.2 and GNU ld 2.44. Existing `store16.o`,
`image.o` and `hia_short.so` can be supplied in one directory instead.
The whole-file digests must match.

~~~sh
set -eu
d=experiments/hia_short_inputs_proof
base=$(mktemp -d)
images="$base/images"
python -IB "$d/rebuild.py" "$images"
python -IB "$d/verify.py" "$images" --queries "$base/queries" > "$base/report"
cmp "$base/report" "$d/result.json"
python -IB "$d/crosscheck.py"
python -IB "$d/controls.py" "$images" > "$base/negative"
cmp "$base/negative" "$d/controls.json"
for query in "$base"/queries/*.smt2
do
    z3 -T:30 "$query" > "$base/answer"
    printf 'sat\nunsat\n' | cmp - "$base/answer"
done
~~~

For split checkouts each script accepts `--root` for the Hepta source
tree. The rebuild, verifier and mutation suite also accept `--short`
for the directory containing the frozen short experiment.
