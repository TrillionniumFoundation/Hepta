# Explicit HIA-authored finite x86-64 select leaf packet experiment

Exact base Hepta #1616, commit `0af7a975d998181bc655f9894766007a959dafed`,
tree `66bc07ab69ce3603e3169a3a990239963f96ae95`. This is an independent
experimental source + evidence draft. No default, owner, loan, install,
security, registry, prior profile, or production route has changed. The
prior #1631 specialized leaf/affine/branch eight source refusal observations
remain valid; three unchanged supplied-object checkers also actually refused
this new artifact's source. Their refusals are not overwritten by this new,
explicitly separate finite instruction packet experiment. No physical AI MAX
launch; no fresh B3 or HCL2 qualification claim.

## Agent plan -> actual HIA machine code

Unchanged exact original `parity_select.hepta` source SHA256
`dcaade5ef53534ec36931e50a298f725391cbab69666363c596e535bb3c943ed`, canonical
Core `08078f07f8cf81d784b53b6c83d736bfe873adccad9ff61db5a08cf02c8c7490`:
three unsigned full-width scalar params, one masked select condition, two
selects, wrapping multiply/add, one return, no effects. This exact narrow
dataflow permits the additional mask in [1,255] and nonnegative signed-imm32
factor in [0,2147483647] only; source shape and params cannot otherwise change.
The host performs ordinary Core admission and supplies explicit typed
instruction records, not target instruction bytes. Five u64 fields comprise
an explicit version tag, operation ordinal, destination, source, immediate;
the source-bound packet has a record count then exactly seven records.
Ordinals are TEST DL imm8=1, MOV=2, CMOVNE=3, ADD=4, IMUL=5, RET=6. Exact
only low caller scalar regs RAX, RCX, RDX, RSI, RDI; no RSP, callee registers,
external calls or memory operand. Unused operands canonical zero and wrong
version/opcode/immediate/register returns zero refusal. Valid response is a
u64 with byte count in top byte and 1..7 little-endian machine bytes in lower
seven bytes; remaining payload bits zero. Native HIA source `encode.hepta`
computes opcode selection, ModR/M and immediate bytes itself. IMUL chooses
imm8 vs imm32 in HIA; not a preconstructed machine-byte packet. HIA program
is built and run with actual existing ordinary Direct x64 Core machine path,
not native B3. The host only collects the actual HIA return bytes and uses
existing ELF container writer. Independent reference code is used only to
compare packet-level actual native output, never as target output substitute.

Two independent actual builds are byte-identical: 770 packet differential
controls per run (515 refusals), plus21 actual target packet records per
run, 4 source-shape refusals (wrong dataflow, predicate, mask/factor range).
Three actual target objects: exact original 25-byte wrapper-free leaf plus
explicitly separate mask128/factor127 and mask255/factor2147483647 derivatives.
The derivatives exercise actual native encoding's variable immediate and
short/long selection; they are not the original exact source identity.
Complete actual original machine text:

```
f6c2014889f8480f45c6480f45f74869c0e80300004801f0c3
```

Meaning: TEST DL,1; MOV RAX,RDI; CMOVNE RAX,RSI; CMOVNE RSI,RDI;
IMUL RAX,RAX,1000; ADD RAX,RSI; RET. No public stack wrapper or second call.

## Independent proof and actual execution

The original `bind_x64_leaf_module_object` independently binds the complete
supplied ELF text, section/symbol metadata, no imports/relocations, no hidden
padding/text. The new `verify.py` independently decodes these finite supplied
actual machine bytes; it imports no encoder or machine-plan generator, does
not reuse proposed plan records, and evaluates the actual admitted Core
operation graph separately. All inputs are arbitrary 64-bit values, bounded
aligned valid private ABI return slot assumed; register model preserves all
callee-saves and incoming RSP until terminal RET, with no preceding memory
access, no external call and no hidden instruction extent. The IMUL ZF is
undefined in the model and invalidates subsequent CMOV until known flags.
Each actual object has seven solver obligations, 4 UNSAT and3 SAT domain
checks, including full masked-zero and masked-nonzero value refinement and
coverage and callee/RSP. Three actual semantic object mutations (factor,
conditional direction, mask) yield concrete SAT counterexamples; three
malformed byte mutations (bad prefix, callee-save register, premature RET)
refuse. Mutants are never executed. This is a finite supplied-object proof,
not admission of existing specialized profiles, whole-ISA safety, an
arbitrary executable checker, or authority to run arbitrary generated code.
Pin actual independent Z3 4.15.4 as in #1631; independent Core admission and
ELF binder remain trusted. The exact linked native object bytes are checked
again independently: no relocations, no other executable sections, sole
`edge_swap` dynamic export covering complete text, RX-only load segment,
non-executable stack, no RWX, actual loaded function bytes before/after.
Only already proof-checked native-produced target objects are linked/run.

Two independent actual local process runs each 29,024 full RAX +6 callee-save
+ RSP canary observations (25,600 exact parity in five arms and3,424 finite
derivative observations),9,292,800 timed calls on identical previous corpus.
Total 58,048 actual correctness and18,585,600 timed calls, repeated output and
proof bytes identical. Prior actual C++14.2/Rust1.95 same algorithm objects
and default/general Direct v5 wide objects are exact immutable #1631
comparison subjects, not rebuilt differently. 11 paired rotated/reversed
rounds in each of two corpora per run. Timed process CPU medians, actual
full-u64 checksums, min/max and every observation retained. Paired speed
ratios (larger is faster than named baseline):

| Run/corpus | vs default | vs v5 wide | vs same C++ | vs same Rust |
|---|---:|---:|---:|---:|
| 1 small n | 2.636 | 2.210 | 1.232 | 0.931 |
| 1 extreme u64 | 3.323 | 3.209 | 1.184 | 1.004 |
| 2 small n | 3.132 | 2.333 | 1.318 | 1.001 |
| 2 extreme u64 | 2.786 | 2.145 | 1.185 | 1.000 |

This is a genuine finite wrapper-removal result, and C++ wins/losses in the
full per-round table and the small Rust negative result are retained.
Near-Rust parity, no reliable universal Rust superiority, and no broader
language/algorithm claim. Earlier 27x improvement was algorithmic, not this
same-algorithm encoder comparison. Existing general v5 still has its original
wrapper and frame; this experiment does not change it.

Reproduce at the exact parent source with ordinary verified toolchain and
actual previous #1631 artifact custody. Set PYTHONPATH to exact parent checkout
and pinned Z3; run `generate.py output`, `verify.py output`, `old_refusals.py
output`, then `benchmark.py output <previous #1631 native comparison dir>
benchmark`. Repeat in separate `output-repeat` and `benchmark-repeat`, then
`readback.py`. Evidence JSON and all first-run SMT queries are included;
extra raw derivative observations and binary objects remain reproducible
local artifacts bound by hash. Every generated output path must be new.
The actual prior comparison report hash is pinned by benchmark.py. No
installer, MCP route, whole Core compiler selfhost or general global
optimization claim. DENY_ALL.
