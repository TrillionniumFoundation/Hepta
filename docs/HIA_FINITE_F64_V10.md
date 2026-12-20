# Explicit finite binary64 Core v10

## Status and scope

This source introduces an opt-in Core grammar, an exact integer VM reference,
direct Linux x86-64 lowering, and a separate HIA-authored keyword compiler
profile. The native application is the fixed HCSN feature-major, bias-first
8-by-10 affine readout. The caller supplies the eight already-computed features.

The default Core catalog remains v9. The classic compiler, its 103 keyword
records, workspace layout, capacity limits and historical v95 evidence keep
their original meanings. No old execution receipt qualifies this new profile.
Qualification is established only by new matching-source executions and their
complete receipts. Authoring, building and finite arithmetic qualification are
separate stages.

The full HCSN state encoder, exponential/probability operators, First-Passage,
Reset, belief, Q continuation, NDU objective, paired evaluator service, durable
phase journal and complete cost receipts remain separate implementation and
qualification work. This readout does not establish model improvement or
generalization, and it performs no automatic parameter selection or editing.

## Versioned type and operations

The schema is hepta.hia.program.v10 and its primitive profile is
closed-ssa-finite-binary64-rne-byte-memory-64-v10. Explicit assembly v1 preserves
that schema. Existing v1 through v9 documents continue to reject every F64 type
and instruction, including unused private F64 declarations.

| Instruction | Inputs | Result | Declared effect |
| --- | --- | --- | --- |
| f64.from_bits.checked | u64 | f64 | trap |
| f64.to_bits | f64 | u64 | none |
| f64.add.rne.checked | f64, f64 | f64 | trap |
| f64.mul.rne.checked | f64, f64 | f64 | trap |

A logical f64 value is one exact finite IEEE binary64 bit word. Conversion from
u64 is bit reinterpretation, not integer-to-floating conversion. Every
exponent-2047 word is rejected, including both infinities and every NaN payload.
Both signs of zero and every subnormal are retained.

Each arithmetic instruction rounds once to nearest with ties to even.
Underflow is gradual. A result that rounds outside the finite domain traps
before publication. Addition and multiplication remain separate operations;
there is no fused multiply-add or reassociation. Exact cancellation produces
positive zero under this rounding rule, except negative zero plus negative
zero, which stays negative. Multiplication uses the XOR of operand signs,
including zero and underflow-to-zero results.

The original observer's trap category is overflow for nonfinite bit input and
arithmetic overflow. The private reference distinguishes those causes before
mapping them to that existing observer category.

F64 is separate from the original SCALARS and TYPES inventories. It cannot
enter via a JSON numeric literal, generic integer cast, equality/order
comparison, generic select, public scalar evaluator argument or public C
signature. Typed private arguments, results and CFG edges are allowed.
Borrowed-byte pointer/length exports and the u32 status ABI remain unchanged.
An f64 value carries no owner, view, loan or allocator capability.

## Exact VM semantics

hepta/hia_f64_reference.py represents a finite value as a signed integer
coefficient times an integral power of two. Addition aligns exponents exactly;
multiplication forms the exact coefficient product. One integer rounding
operation implements nearest-even, including normal/subnormal boundary carries
and overflow.

The implementation does not use Python float, host floating-point rounding,
decimal conversion, libm or a floating-point oracle. A coefficient product
fits at most 106 bits. The conservative bound on an aligned addition
intermediate is 2,099 bits. This bounds this reference's integer magnitude; it
does not certify CPU time, RSS, Python allocator activity or physical memory.

The v10 static budget profile is deliberately allocation-free. It excludes
owned buffers, chains and every allocator operation in every function, even
unused definitions. Each finite instruction contributes the ordinary one VM
instruction tick and no HIA heap payload allocation. Separate report versions
identify the narrow v10 call-depth, tick and zero-HIA-payload scope. Ordinary
evaluator limits and exact effect/resource verification still apply.

## Native arithmetic and compatibility

Direct x86-64 lowering uses MOVQ bit transfers and one ADDSD or MULSD. Before
arithmetic it requires MXCSR mask 0xffc0 to equal 0x1f80: nearest-even,
all six exceptions masked, denormals-are-zero clear and flush-to-zero clear.
Incompatible controls cause the existing native abort. After the operation the
exact previous MXCSR, including status flags, is restored before the finite
result check. No x87 extended arithmetic or FMA instruction is emitted.

The direct finite subclass uses four bytes of the original 32-byte private
temporary slot. Its arithmetic does not enlarge the original bounded function
frame. The frozen v8/v9 _Function body and classic HIA lowering policy remain
unchanged; only the existing factory distinguishes an explicit v10 document.
Selecting a classic Core-lowering owner for v10 causes explicit refusal.
It does not silently fall back to the retained host implementation.

Direct native profile names are:

- hepta.hia.program.direct-linux-x86_64-finite-f64-rne.v10
- hepta.hia.program.direct-linux-x86_64-borrowed-finite-f64-rne.v10

Machine-plan extensions for v10 are refused. LLVM and AArch64 have no v10
lowering in this change. Default hosted selfhost/JSON selection stays within
its existing grammar. Catalog registration alone does not grant a backend
capability.

The new raw native keyword compiler emits its own integer-authored SSE2 byte
templates. Each arithmetic template temporarily reserves 16 bytes, restores
MXCSR and that reservation before result publication, and uses the original
UD2 rejection semantics. This raw-compiler scope is separate from the direct
emitter's frame report. Its fixed readout qualification checks actual execution.

## Selected selfhost compiler and capacity

The explicit profile is hepta.hia.selfhost-keyword-finite-f64-rne.v10.
Its three components use the original keyword initializer and original HIA
packer with one new semantic compiler source:
examples/hia_bootstrap/selfhost_keyword_f64_v10.hepta.

All six new words are exact out-of-line comparisons after token packing.
Original keyword IDs 300 through 402 and their 5,536-byte table stay unchanged.
Adding records to that table would overlap the next workspace region, so this
profile adds no table record or workspace region. New words occupy token IDs
403 through 408 only inside the explicit profile.

The fixed classic source has 126 functions, 1,515 blocks and 8,135 operations.
Its original keyword semantic counterpart has 126 functions, 1,504 blocks and
7,693 operations. The classic headroom is insufficient for a casual extension.
The new author therefore uses the separate keyword path, with exactly the
original limits:

| Quantity | Limit |
| --- | --- |
| Functions | 128 |
| Total blocks | 1,536 |
| Operations | 8,192 |
| Blocks per function | 256 |
| SSA names per function | 2,048 |
| Source and component bytes | 1 MiB |
| Shared workspace | 1 MiB |

The author rejects any generated document exceeding those limits. The exact
new inventory must be obtained by executing the original Python author;
source-level estimates are not a capacity qualification. Generated source
bytes and their pin are not invented in advance.

tools/build_hia_selfhost_f64.py requires a complete matching-source original
cold B3 report, including the original 180-second qualification and cleanup
requirements. It compiles three components, runs the actual HIA packer,
rebuilds all three components with the new compiler, repacks them, and
recompiles the unchanged classic compiler source. It checks component and
bundle byte equality plus exact reproduction of the original classic B3.
These are nine native invocations. A successful build still reports
finite_arithmetic_qualified=false.

## Fixed readout ABI

The input is exactly 1,424 bytes. The first four little-endian u64 words are
808535624, 166, 8 and 10. The first value encodes the ASCII magic HF10 followed
by four zero bytes. The next 166 words are the HCSN parameter words, followed
by eight feature words. All 174 binary64 words, including the 76 protected core
parameters unused by this readout, must be finite.

The output is exactly 80 bytes, ten little-endian binary64 words. Scratch has
zero length. The input, output and scratch use the existing synchronous
three-borrowed-buffer ABI and its disjoint-range checks.

For output index o in 0..9:

1. Initialize the accumulator with parameter 156+o.
2. For feature f in 0..7, multiply parameter 76+10*f+o by feature f.
3. Add that rounded product to the accumulator using a separate RNE addition.
4. After all ten accumulators succeed, write the ten output bit words.

The order is exactly bias first and ascending feature order. There are
80 multiplications and 80 additions. Parameters 0..75 are protected and
validated; the caller provides a full immutable parameter preimage. This
kernel neither parses a checkpoint container nor mutates its weights.

Return status is 0 for a complete output, 1 for any input/output/scratch size
mismatch, and 2 for a header mismatch. A nonfinite value or arithmetic overflow
traps. All length and header refusals occur before output stores. All finite
checks and all ten outputs' arithmetic occur before the first output store,
so a late overflow in output 9 also leaves the output preimage unchanged.

## Source and qualification boundaries

The explicit finite source snapshot extends a validated current default
contract with its additional source, fixture, catalog and generated semantic
leaves. Source snapshots are checked observations, not atomic-filesystem,
authentication or hostile-same-user proofs. The original default contract
must be regenerated by its original generator after current source changes;
historical manifests and old machine bytes are retained.

Required stages are:

1. Execute the original author for the new semantic compiler and verify its
   exact limits. Check the fixed readout against its author.
2. Regenerate current native declaration/policy images, the explicit v10
   catalog and the ordinary source contract with their original generators.
   Keep old classic/keyword source and historical v95 leaves byte-identical.
3. Run all 12 finite reference/Core tests, the original frozen lowering-source
   test, and original affected source controls. Run all three direct native
   methods on Linux x86-64 with cc and ld, with no qualification by skip.
4. Obtain a new matching-source original cold replay. It is not inherited
   from any earlier source tree and its 180-second gate remains unchanged.
5. Build the explicit native finite compiler and then run its qualifier.

tools/qualify_hia_finite_f64.py uses the original stdlib-only native child.
It executes four compiler cases, 38 ordinary returned cases, six real SIGILL
cases with shared unchanged-output witnesses, and 15 compiler refusals.
The 63 native invocations are distinct from the nine build invocations.
Private missing-trap fixtures isolate F64 effect checks from buffer effects.
Raw outputs, receipts, stdin fixtures, stdout and stderr remain separate.

The direct native controls independently observe MXCSR and check its full
restoration, fixed known binary64 words, signed zero, gradual underflow,
incompatible-control rejection, feature order, bias-first order, no-FMA
rounding, buffer canaries and length refusal. Their C helper performs no
floating-point oracle computation.

A root-owned execution envelope must separately bind the complete checkout,
generated output domain, source pre/post identities, compiler/interpreter
identities, process and cumulative CPU accounting, wall limits, full streams,
child reaping and archive custody. These tool entrypoints do not substitute
for that outer resource/receipt owner. A failure is retained without replay
or relabeling it as qualification.

Even a successful finite qualification leaves full-forward evaluation,
trusted holdout provenance, evaluator receipt authentication, NDU units and
no-harm acceptance, durable phase/cost accounting, automatic rollback,
statistical generalization and production-service admission open.
