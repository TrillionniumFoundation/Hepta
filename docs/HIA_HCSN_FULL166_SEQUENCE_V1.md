# HCSN166 single-call sequence: source and equivalence contract

Status: SOURCE_ONLY owned-ELF profile correction. The original 17-method VM
suite passed for the preceding module body in the v164 development run. The
v165 full166 native compilation refused its flat output profile at the first
owned-buffer type (workspace error64); it produced zero sequence observations.
This revision changes the explicit module label to selfhost_elf and uses the
existing checked ELF/link/linked-selfhost path. Its new VM/native observations
are pending. No preceding compiler or component result is a full166 acceptance.

## 1. Fixed meaning and source dependencies

The checkpoint remains the complete original 1,526-byte HCSNQ001 wire object:
198 exact header/constant/shape bytes followed by 166 little-endian binary64
words. It is not HCSNPD01, a Q24 model, or a readout-only checkpoint. Inputs
remain five externally normalized binary64 features per temporal row. The
new entry does not transform the normalization or synthesize features.

The original Rust reference is hcsn_qvi.rs, Git
2494aed61430e9b3b712dd669d8b1e8de253cc67, 18,313 bytes, SHA256
dd67a32894130ac8ea3eac4e6252ba662015fcd0bce209b972b763ed056fed28.
Its original development fixture and trained tests remain independent gates.

Five complete existing HIA components are embedded with only private function
identifier and call-target renaming. Their original entry guards remain:

| Component | Original Git blob | Prefix |
|---|---|---|
| Projection, drive, velocity, initial state, statistics and HF10 frame | c1e0184ab7e51f5e63603d082a929a7abab59ded | p_ |
| Full State400 Euler/FIFO/deposit/escape | ee42879a78f388563caf5df5d3a9920c9e5ae70c | s_ |
| HF10 bias-first, feature-major readout | 7dde6ef54838451ab77c89d0c61f1af4ac816f8a | r_ |
| Native fixed phase cache and per-boundary pairs | d1cc0db43cdf5b79f49cbbd5bfc16e638741908f | ph_ |
| Full-finite exp(-abs), log1p[0,1], softplus and sigmoid profile | ccb3fc854eeb35b0c80dfa92ee65139cb8ae0bba | nl_ |

All internal component functions are retained, including duplicate private
comparison, validation and expm1 helpers. This avoids silent helper folding.
There are no public scalar exports or returned loans. The sole foreign
borrowed entry is new f0(readbuf,mutbuf,mutbuf)->u32, using explicit v11.

Call and Risk are the original within-cell phase observations. They are not
ACT, ESCALATE, a trading CallPut action, a belief API, or NDU acceptance. The
constant Q=1 is the original phase-model constant. The output is ten logits,
not an automatically accepted action or utility.

## 2. Complete parameter map

Offsets below count original parameter words, not bytes:

| Words | Count | Use |
|---|---:|---|
| 0..19 | 20 | Four lower-cell input projections, five inputs each |
| 20..27 | 8 | Drive biases |
| 28..43 | 16 | Two softplus gains per cell: Call then Risk |
| 44..51 | 8 | Self-boundary feedback |
| 52..67 | 16 | Four lower-to-upper old-boundary terms per upper cell |
| 68..75 | 8 | Initial boundary sigmoid arguments |
| 76..155 | 80 | Eight features by ten outputs, feature-major |
| 156..165 | 10 | Readout biases, loaded before the feature accumulation |

The complete vector is finite-checked before any gain is computed. All 16
gains must remain strictly positive; a profile result of +0 is rejected with
NONPOSITIVE_GAIN. No minimum-positive clamp is added at the model level.
The nonlinear component's original exp zero-class rule is unchanged.

## 3. Outer wire and complete results

Input has a 32-byte outer header:
HCSF011 NUL, version u64=1, sequence length u64, retain flag u64 in {0,1}.
The unchanged original checkpoint starts at byte32. Thus parameter0 is at
byte230, intentionally unaligned, and sequence row0 starts at byte1558.
The existing checked little-endian u64 operation supports unaligned accesses;
it is not replaced by pointer arithmetic outside Core.

For N in 1..16384 and t in {0,1}:

- input size =1558+40N;
- output size =3456+3584Nt;
- caller scratch size =16384+3584Nt.

All three exact lengths are checked before checkpoint access and science.
The original checkpoint fields are checked in their original decoder order:
magic, version, scalar type, counts, topology, six dimensions, eleven literal
constant words, seven shape records. The original constants are compared as
bytes, including the exact stored binary64 words.

Output bytes0..31 are HCSO011 NUL, version1, N and t. The fixed result then is:

| Byte range | Complete value |
|---|---|
| 32..3231 | State400: boundary8, active8x40, age8x8, escape8 |
| 3232..3295 | Eight features: four temporal means, four final boundaries |
| 3296..3375 | Ten logits |
| 3376..3439 | Eight cumulative event counts |
| 3440..3447 | Maximum mass error |
| 3448..3455 | Minimum active/age probability |

If t=1, every step contributes exactly3584 bytes: State400, observations16,
drive8, target8, velocity8, events8, in that order. Nothing is truncated.

The existing borrowed native ABI limit remains 1MiB per range. Omit mode's
maximum input is656918 bytes, output3456, scratch16384. Retain mode meets all
three existing range limits only through N=288, where scratch is exactly
1048576. At N=289 the current native ABI must refuse the oversized scratch
range; this patch does not widen it or claim full 16384-step retained traces
were natively admitted. Core source extent formulas retain the original
sequence domain; host/native resource admissibility is a separate condition.

## 4. Exact sequence construction

After outer/checkpoint/finiteness checks, caller scratch is cleared and the
statistics context is initialized to count0, zero accumulated features/events,
maximum error0 and minimum probability1.

1. Compute gains softplus(raw[28..43]) in ascending original order.
2. Call the unchanged phase-cache component once.
3. Compute the eight sigmoid(raw[68..75]) words and call unchanged initial
   state/deposit/validation.
4. For each original row in ascending order, check that row's five words are
   finite, then:
   - evaluate boundary phase pairs from the complete old State and fixed k;
   - run unchanged projection/observations/drive using that same old State,
     the complete native cache and native gains;
   - compute eight sigmoid(drive) words and run unchanged velocity framing;
   - run unchanged State400 law_step with that original law input;
   - run unchanged statistics accumulation using the complete next State
     and event vector;
   - retain the full trace if requested;
   - move the complete next State into the current State slot.
5. Run unchanged feature/HF10 framing, then unchanged HF10 readout.
6. Form the complete result and copy it to public output.

The boundary component intentionally recomputes the fixed kappa word to
validate the supplied cache k, as before. The initial cache is not rebuilt
per step. The projection still reads all eight old boundaries before any cell
advances; upper-cell feedback does not accidentally use newly updated lower
boundaries.

The velocity wrapper computes a duplicate LOW+SPAN*sigmoid expression solely
to retain target words in the trace. The unchanged velocity component performs
its own same ordered expression for velocity. It is not a second nonlinear
call, does not alter state, and cannot overflow for a validated [0,1] sigmoid.
This extra arithmetic is disclosed rather than hidden in operation counts.

## 5. Word-profile equivalence by induction

Define the profile reference to use the exact finite RNE add/mul/div/sqrt
operations of explicit v11, the frozen full-finite nonlinear component, the
frozen phase component's expm1-based exponential recipe, and the unchanged
State/projection/readout arithmetic order.

Base case: the original complete raw vector is copied unchanged into initial
framing. The eight supplied sigmoid words are obtained from the same profile
function. The original initial-state component therefore produces exactly the
profile initial State. The cleared context has the original initial values.

Inductive step: assume the current State and context have the profile words
after i rows. The boundary wrapper copies those exact400 words and native k
into a fresh original-size frame. Projection copies the same old State and
row, gains and full cache into the original5592-byte frame. Its full body is
unchanged. Thus observations and drive have the profile words. Sigmoid and
unchanged velocity produce the profile velocity. The original law kernel then
produces the profile next State and events. Original statistics produce the
profile context. Retained trace copies these exact words. Moving the next
State advances the induction without rerounding.

Termination: after exactly N iterations, original count-to-binary64 conversion,
ordered feature means, final boundary normalization and feature-major readout
yield the profile features/logits. No floating reordering, fused multiply-add,
parallel reduction, float32/Q24 conversion or host nonlinear value is inserted.

This is a compositional source argument on executions that pass all original
component guards and checked arithmetic. Original assembler/verifier, VM and
native observations are still required. It is not a machine-checked compiler
refinement proof.

## 6. Separate allocations and ordinary-return cleanup

Current Core has no subview/slice operation. Offset-disjoint regions of one
mutable root cannot be passed as independent read and write component roots.
Each new stage wrapper therefore uses three existing buffer.new owners at the
old exact input/output/work sizes. It borrows mutable views, populates input,
ends its read loan on caller scratch, borrows the new input for reading, calls
the unchanged component, copies the result back into internal caller scratch,
ends all local loans and drops every local owner.

The component arguments have distinct actual owner roots. No alias exception,
foreign-pointer rule or capability relaxation is added. The source header now
explicitly selects selfhost_elf. The original native compiler emits an ELF64
relocatable object whose closed external imports are calloc and free. The
existing owned-object inspector checks its sections, symbols and relocations;
the existing observed ld helper links it using -shared, -z defs, -z noexecstack,
-z relro, -z now and --build-id=none. The original sealed-memfd native child
loads the resulting shared image as linked-selfhost and calls the same f0
three-range borrowed ABI. Flat-mode owned types remain refused with error64.
This selects existing support; it does not newly prove native refinement.

A wrapper copies only into caller scratch before returning its original
status. If that status is nonzero, the new entry maps it as 256*stage+status
and returns immediately. All local owners have already been released.
The public output is not touched on these ordinary refusals.

On checked arithmetic or allocation traps, the original abort semantics apply:
normal cleanup is not promised. A VM/native budget stop or killed process is
not a successful normal return. Final publication uses existing checked copy
operations and is not a transaction against an asynchronous process kill.
The original native child must retain actual buffers/terminal evidence.

Successful execution creates 12+15N internal owners. All are dropped. One
readout scratch owner has size0, so nonempty allocations/frees are11+15N.
Maximum simultaneously live internal payload is10144 bytes at law_step.
Cumulative allocated payload is18744+33608N bytes, excluding allocator
metadata, stack, caller buffers and compiler/runtime overhead. At N=16384 this
is550652216 bytes cumulatively, not a peak resident-memory claim.

The new fixed VM fixture explicitly supplies1,000,000 steps,16384 heap bytes
and depth8 to the existing Machine. These are test budgets for this allocating
program, not weakened old component limits or promises that all sequence
lengths fit. Budget exhaustion is not relabeled as a language trap or PASS.

## 7. Precision and the original model's independent gates

The phase component uses its declared exact-word recipe; Rust uses platform
libm exp/expm1. The new full-finite component uses the frozen bounded series,
range reductions and cutoffs, not Rust libm. Its local absolute bounds and
zero-class proof remain those in the separate nonlinear proof. In particular,
the below-cut minsub rule is not a claim that every subnormal result is
correctly rounded.

Local scalar bounds do not alone bound full-model logit error. Learned
projections/readout weights may amplify differences, drive cancellation may
matter, and rejected intermediate overflow remains possible. No universal
relative bound for all finite166 vectors is asserted.

The original full golden gate remains seven families, all trace fields,
features/logits/event counts, maximum absolute error<=2e-11,
maximum mass error<1e-12, minimum probability>=-2e-14. It must consume the
actual retained original model and sequence bytes.

The original trained gate remains1495 examples of80 steps for each of two
frozen models. Raw limits: maximum3e-5, RMS4e-6, correct1135.
Anchored-folded limits: maximum2e-4, RMS3e-5, correct1357.
Both require zero argmax disagreements and maximum mass error<1e-11.
Nothing in the new small integration suite replaces or claims these results.

The source-level computational closure now contains the whole raw166-to-ten-
logits profile. End-to-end original-model numerical parity, paired evaluation
receipts, utility/NDU acceptance, resident capability selection and public
deployment are separate unfinished work.

## 8. Prepared meaningful checks and actual status

The17-method regression file invokes the original assembler/VM, compares full
outputs against the independent existing component word references, checks
trace/omit consistency, complete input preservation, owner cleanup, all
checkpoint rejection classes, all11 literal constants, nonfinite parameters
and inputs, underflow gain zero class, exact extents, numeric/allocator aborts,
and the original native extent boundary. The preceding module body passed
these 17 methods in v164. The new explicit module assertion and profile header
must be checked again; those new observations are still pending.

The native comparator retains original require_build, protected snapshots,
compile_stage, invoke and SIGILL handling. One compile plus33 fixed full
sequence/refusal calls gives34 retained native observations if complete. One
separate observed linker process is also required and recorded; it is not
counted as a native sequence call. Compile output is compile-full166-sequence.o;
the linked image is full166-sequence.so. RESULT.json records both full pins,
the closed-object inspection and the original link receipt. Each case uses
image_format=linked-selfhost, preserving the original 20-second child deadline,
10-second child CPU limit, 256MiB address limit and 1MiB per-range ABI.
Object/image bytes are checked again after the cases.

The comparator checks all successful output bytes and preserves all 33
unchanged cases, failure buffers and source/compiler custody. Its protected
v11 compiler source map excludes these integration-only files. A previous
unchanged build can therefore be consumed only after original require_build
and require_cold revalidate their complete source maps and immutable files.
This does not transfer the old full-tree/CI status to this new source revision.
The original golden/trained and paired-producer gates remain separate.

Actual source-text construction happened once after the constructor was
privately frozen and read back. Local source audit:50 functions,371 blocks,
4706 operations, maximum744 SSA names/function, maximum10 block arguments.
The limits128/1536/8192, original per-function2048 SSA and16 edge arguments
were not changed. This local audit is not the authoritative Core verifier.

This profile correction is source-only. It uses no new H process, provider,
Python AST/import, VM/native invocation, model evaluation or ref update.
Its constructor text is rebuilt and compared independently without executing
the emitted HIA. No compiler gate or numerical limit is changed.
