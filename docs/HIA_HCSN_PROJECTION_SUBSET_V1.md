# HCSN projection, boundary and readout-frame subset

## Deliverable and exact source boundary

This is an additive explicit-v11 HIA program, a byte-only frame adapter, and prepared component regressions. It uses the full 166 original coefficient words but does not evaluate all functions of those coefficients natively. It must not be called a full166 native producer, an accepted policy, a production receipt, or a performance result.

The implementation base is Hepta commit f182aaaa421da387ec551d69462214c6b8a7c44b, tree 8e0cc2df595d921232e3a1fdf474a2298272993d. The default Core schema remains v9. This new source explicitly selects hepta.hia.program.v11, because it requires finite checked division. It changes no schema default, source selection, capability, owner, registry, model, old State kernel, or old readout.

The original numerical definition is the complete 18,313-byte hcsn_qvi.rs, Git 2494aed61430e9b3b712dd669d8b1e8de253cc67, SHA256 dd67a32894130ac8ea3eac4e6252ba662015fcd0bce209b972b763ed056fed28. That definition is the research HCSNQ001 QVI model with 8 cells, 40 active bins, 8 age bins, 166 F64 parameters and ten logits. Its native CPU code uses exp, exp_m1 and ln_1p. These names are not instructions added by this delivery.

The unchanged State program is examples/hia_f64/hcsn_law_step_v1.hepta, 32,966 bytes, Git ee42879a78f388563caf5df5d3a9920c9e5ae70c. The unchanged readout is examples/hia_f64/hcsn_readout_v1.hepta, 30,432 bytes, Git 7dde6ef54838451ab77c89d0c61f1af4ac816f8a. New modes 2 and 4 emit these exact existing input ABIs. No replacement readout kernel is supplied.

## 1. Two distinct equivalence statements

### Exact-real statement

Interpret the original arithmetic expressions and the new program's arithmetic expressions over the reals. Supply PhaseFields, softplus gains, initial sigmoids, per-step exp/expm1 values and drive sigmoids equal to the original mathematical definitions for the same model, state and input. Use the same full State and same ordered external input sequence.

Then the new projection/observation/drive formulas, boundary target and velocity, sequence accumulated features and final readout frame equal the corresponding original formulas. Composition with the original State law and original affine readout gives the same exact-real recurrence and logits. This is a conditional decomposition of the original computation, not a proof that an arbitrary domain-valid host record is an original nonlinear evaluation.

### Specified finite-RNE statement

Interpret each checked F64 add, multiply and divide as a separate round-to-nearest, ties-to-even binary64 operation. Sign-bit XOR performs exact negation; the program does not use FMA or reassociation. For a supplied set of identical finite host words, and on the domain where every executed intermediate remains finite and every explicit validation succeeds, the new source matches the word-level expression order described below.

This defines a finite-RNE component reference. It does not establish that a Rust build uses identical reduction, powi, libm or target behavior. In particular, the existing B3 State helper's relation to the original powi implementation remains subject to that component's original qualification. A Rust/library comparison must record the actual compiler and nonlinear output words; the same source formula alone is not a cross-platform bit-equivalence proof.

Ordinary checked failure occurs before publication to the output. Scratch may contain a partial computation. Final buffer copy is not claimed crash-atomic or secure against a defective backend.

## 2. Typed data that remain outside HIA

The host supplies:

* PhaseFields: k, call_scale, call[40], psi[40], waiting[8], delta and missing.
* Sixteen gains softplus(raw_gain), with cell-major Call/Risk channels.
* Eight initial sigmoid(raw_initial_boundary) words.
* For every step and cell, exp((-k)*(RESET-b)) and expm1 of the same rounded argument.
* For every step and cell, the original stable sigmoid of the newly produced drive.

The program checks finite words and necessary scalar domains. Those checks cannot prove the nonlinear relationships. A successful operation therefore establishes evaluation with the supplied typed inputs; it does not authenticate their provenance.

The original stable functions are:
sigmoid(x) uses e=exp(-abs(x)), then 1/(1+e) for x>=0 and e/(1+e) otherwise.
softplus(x)=max(x,0)+log1p(exp(-abs(x))).

A full native producer still needs finite-domain implementations and accepted error/bit comparison profiles for these nonlinear functions and the original PhaseFields construction. Existing explicit v11 division and sqrt do not imply exp, expm1 or log1p support. Previously prepared narrow expm1 source is neither silently imported here nor generalized to all required inputs.

The original PhaseFields formulas are:
k=(sqrt(MU*MU+2*R*SIGMA*SIGMA)+MU)/(SIGMA*SIGMA);
call_scale=Q/(R*k)*(k*LENGTH+expm1(-k*LENGTH));
call[j]=Q/(R*k)*(k*y+expm1(-k*y))/call_scale, y=(j+1/2)*SPACING;
psi[j]=e*(2-e), e=exp(-k*y);
waiting[j]=exp(-R*(j+1/2)*DT);
delta=exp(-R*TAU), missing=-expm1(-R*TAU).

No near-zero expm1 subtraction is replaced by exp(x)-1.

## 3. Full State and observation formulas

State is 400 words: boundary c at c; active(c,j) at 8+40c+j; age(c,a) at 328+8c+a; escape(c) at 392+c. Old and new State are separate frames. Each cell reads the complete OLD boundary vector; no newly computed boundary is used as another cell's input in the same step.

For one cell define gap=RESET-b, arg=(-k)*gap, supplied hit=exp(arg), supplied em1=expm1(arg), psi_reset=hit*(2-hit). Then:
amplitude=missing/(1-delta*psi_reset);
intervention=Q/R*(b+SIGMA*SIGMA*k/(2*R));
reset_value=intervention+Q/(R*k)*(k*gap+em1).

The program returns arg alongside observations so a later comparator can bind the host nonlinear words to the exact argument used. It cannot independently verify exp(arg)=hit.

Call starts at +0 and adds active[j]*call[j] in ascending j. risk_active starts at +0 and adds active[j]*psi[j] in the same order. Risk starts as amplitude*risk_active. In ascending age order the updates are literally:
Call += (age[j]*(waiting[j]*reset_value-intervention))/call_scale;
Risk += (age[j]*waiting[j])*(amplitude*psi_reset).

The multiplication and division grouping is preserved. Escape is an absorbing ledger in the State recurrence; it is not substituted into either age or active observations.

The program requires k>0, call_scale>0, positive gains, delta/missing/waiting/hit in [0,1], em1 in [-1,0], and a positive amplitude denominator. These are necessary domains compatible with the original fixed constants and valid boundaries. Domain-valid values alone do not establish original PhaseFields semantics. Call and psi arrays are checked finite; their original mathematical definitions remain an external condition.

## 4. Projection and boundary drive

Normalize every old boundary before the per-cell loop:
n_c=2*(b_c-LOW)/SPAN-1, SPAN=HIGH-LOW.

The parameter map is unchanged:
0..19 input projection4x5; 20..27 drive bias; 28..43 raw gains; 44..51 self-boundary; 52..67 lower-boundary4x4; 68..75 raw initial boundary; 76..155 readout8x10; 156..165 readout bias.

For cell c, start at bias[c]. For c<4, add input[j]*projection[5c+j] for j=0..4. Add the single grouped feedback expression
(-gain[c,0]*Call_c)+(gain[c,1]*Risk_c).
Then add self[c]*n_c. For c>=4, add n_j*lower[4(c-4)+j] for j=0..3. This is the original bias/input/feedback/self/lower order.

The feedback contains a sign-bit negation of the gain followed by checked multiplication. It is not implemented as post-multiply negation with a changed signed-zero evaluation order.

Mode2 receives the successful projection drive words and the host sigmoid words. It computes:
target_c=LOW+SPAN*sigmoid(drive_c);
velocity_c=RELAXATION*(target_c-b_c).
It returns the exact 3,296-byte original State input: 32-byte HLQ011 header, the same unmodified 400 old State words, and 8 velocity words. The supplied drive is finite-checked but the sigmoid relationship still requires the host provenance condition.

## 5. Initial State and unchanged law

Mode5 forms initial boundaries from supplied sigmoids. It calls the byte-identical original f_deposit for each boundary, copies the full 40 weights into that cell's active bins, initializes age and escape to +0, and validates the complete State through the byte-identical original f_validate.

The copied helper text is pinned independently in the ABI. No support truncation, new normalization formula, or replacement B3 rule is introduced. The same caveat about original powi versus specified finite multiplication order is retained.

The original law consumes the mode2 output. It retains explicit Euler active drift/diffusion, all 40 bins, the exact eight-age FIFO, new-boundary B3 reset release, and a separate escape ledger. Mode3 only consumes a successful complete 3,264-byte State-plus-events output. An error or unknown result cannot be treated as such an output.

## 6. Sequence context and original readout

The 120-byte context is count:u64, accumulated[4], event_count[8], maximum_mass_error and minimum_probability. Count zero is exactly the original initializer: +0 for all numerical accumulators and +1 for minimum_probability. The append domain is old count0..16383; final readout requires count1..16384.

Mode3 processes post-step State. For each cell it adds the cell's event. It computes mass as:
sum(active in ascending order)+sum(age in ascending order)+escape,
then updates maximum absolute mass error. It visits active then age for the minimum probability, excluding escape exactly as the original forward diagnostics do. It subsequently adds normalized POST-step boundaries4..7 to the four accumulated features.

For diagnostics, comparisons use ordered finite values and select the first operand on equality. This preserves the real max/min; Rust diagnostic signed-zero bit equivalence is not claimed. The diagnostic fields do not feed the model's drive or readout.

Mode4 divides each accumulated feature by the integer count and normalizes the final boundaries4..7. No integer-to-F64 instruction is needed: for 1<=n<=16384,
from_bits(bits(2^52)+n)-2^52=n exactly.
The first operation constructs the exactly representable value2^52+n; subtraction is exact. This identity is a bounded conversion, not a general cast.

Mode4 emits the unchanged 1,424-byte original HF10 frame: header[808535624,166,8,10], all166 original parameter words, then mean4/final4 features. The original readout starts each logit at its bias and adds the eight feature-major products with separate checked RNE multiply/add. Its 80-byte output is left to that original program.

## 7. Composition and retained boundaries

For a nonempty sequence of at most16,384 inputs:
1. Obtain host fields/gains/initial sigmoids for one pinned model.
2. Invoke mode5 and initialize Context120.
3. Per input, obtain host hit/em1 for the same old State; invoke mode1.
4. Obtain host stable sigmoids for that successful drive; invoke mode2.
5. Invoke the unchanged State kernel with the exact mode2 output; invoke mode3 with its complete successful output.
6. After all steps, invoke mode4 and then unchanged HF10 readout.

Induction on the ordered steps proves the exact-real decomposition under the stated host-input relations. Word-level reference comparison additionally assumes the specified per-operation finite-RNE profile and compares the same supplied nonlinear words.

No State may be reparented, omitted or reduced to a boundary-only hazard proxy. Context count alone is not proof of sequence provenance. The byte adapter performs layout/finite checks and copies bytes; it does not implement a durable call owner, authenticate receipts or claim full-input coverage.

This package does not attach an NDU utility, trade action, Reset permission, Belief/Q semantic label, paired holdout, candidate acceptance or activation. Its Call/Risk and reset terms retain the exact meaning of the original QVI source; no trading label is inferred from the names.

## 8. Actual source checks and unexecuted checks

Actual work here consists of fixed-source reads, text construction, hashes, full immutable blob readback, constructor-only JavaScript parsing, and a bounded source spelling/local-SSA graph audit. The audit is an explicit small port of relevant source grammar; it is not the original assembler or Core verifier. No Python import/AST, original assembler, VM, native HIA, Rust model or numerical comparison was run.

The new HIA source has15 functions,134 blocks,1343 operations, maximum227 SSA names in one function and10 block arguments. These are source counts checked against the relevant declared limits; they do not establish native compiler capacity, dynamic fuel, runtime or performance.

Prepared tests invoke the existing original assembler and borrowed VM fixture. They must fail rather than skip if explicit v11 is unavailable. Their deterministic host-word cases are component fixtures, not original model or scientific reproduction. A subsequent native comparison must use a genuine v11 build artifact accepted by the existing build gate, execute the original State and HF10 components unchanged, and compare actual output words. Neither the deployed v8 MCP nor an old v10 build may be relabeled as v11.


## 9. Original selfhost tuple-limit correction, before any execution

The first immutable 22-member source kit475797d588a7b12e5f5ade4b68e8df20398fe0d2 is retained. It had f_observe return four private results (Call,Risk,arg,status). Its Core-shaped local audit was insufficient for the selected original selfhost compiler: tools/hia_selfhost_multi_results.py explicitly refuses a fourth result via count>=3 in read_result_types. The direct backend's separate ability to carry more return words does not remove this compiler restriction. No original assembler, native compiler or model was run with that prototype.

The corrected helper returns only Call,Risk,status. Its caller calculates the reported arg with the same checked expression (-k)*(RESET-b) and the same immutable input words. Observation arithmetic, all public buffers, output word order, and status11 for a nonpositive phase denominator remain unchanged. No compiler limit or ABI is enlarged.

Moving this argument expression to the caller does not introduce a new acceptance condition on the already-validated typed domain: k is finite positive and the accepted boundary tolerance gives0<RESET-b<1, so the finite product cannot overflow. The same argument bits result from the same separate RNE subtraction, exact sign-bit negation and multiplication. The phase helper still computes its own gap for reset_value. This duplicates a small arithmetic subexpression; it does not substitute a host result.

The local source audit now checks the actual original maximum of three instruction outputs/private results and sixteen instruction arguments, in addition to its existing call/edge/SSA checks. This is a correction to source review against an existing backend limit, not a new runtime qualification gate. A successful local audit still does not replace the original compiler.
