# Selected Core to linked x86-64 arithmetic bytes

The optional `hepta.hia.selected-x64-body.v1` gate checks one source and its
first-operation variant. It combines the [named SSA model](../formal/selected/MAIN_PROFILE.md)
with a Lean decoder for a closed set of linked x86-64 instruction groups.
It also requires a fresh [Safe Core check](HIA_SAFE_CORE_MACHINE_VALIDATION.md)
on each complete object and shared image.

## What the kernel checks

For any named source accepted by the selected Lean compiler, if the body
decodes to the corresponding operations and result slot, then for every
pair of `u32` inputs there exists a source result and the modeled machine
body returns its zero-extension to 64 bits. The existential conclusion
excludes matching failures on both sides. The proof of
`HiaSelectedX64.bytes_refine_named` proceeds by induction over the
operations, including the effect of 64-bit addition or subtraction and
the two shifts that discard the high half.

The runner instantiates the premises for each actual program. It uses the
existing checked named-source projection and complete export adapter. It
extracts the internal function from the final ELF using the checked call
relocations and the public entry offset. The slice begins at the first
byte of the internal function and ends after its normal RET, immediately
before the abort call and UD2. A byte equal to C3 inside an immediate
does not delimit the function.

Lean receives these bytes as a list of integers. The decoder checks all
byte values, the fixed prologue, two input slots, and each MOVABS or
load/arithmetic/shift/store group. A slot must be an aligned eight-byte
word within the frame. A read must refer to a prior slot and a write
must use the next slot. The final rule consumes the exact output load,
output-pointer store, LEAVE and RET with no remainder. The separate theorem
`linked_body_decodes` checks equality by kernel reduction. The final
theorem applies the general result to the checked named source and bytes.

The cross-check uses the second valid program's complete body with the
first source. The gate requires exactly one failure at the byte equality
and rejects a timeout, missing theorem output, unrelated diagnostic or
success. The two positive runs check all 28 original theorem dependencies
and the eight additional outputs in each certificate.

## Scope and trusted components

The source profile uses standalone primitive Core v6, two unsigned 32-bit
arguments, one unsigned 32-bit return, one block and constants or wrapping
addition and subtraction. The byte profile is narrower. It requires the
direct backend's specific straight-line frame layout, a 16-byte aligned
frame size of 32 to 240 bytes, and at most 1,024 bytes of body. Resource
and solver limits of the underlying gates also apply.

Lean assigns semantics to instruction groups and an append-only list of
private stack slots. It assumes valid normalized inputs, a private frame and
a valid result pointer. The theorem covers the computed value. The separate
Python/Z3 model checks the public wrapper, ABI, memory, terminal outcomes
and whole-image agreement under its caller and loader assumptions.
The JSON projection, ELF extraction, modeled semantics, toolchain, and
correspondence to actual hardware remain trusted. The gate does not
load either image, authorize execution, prove the entire ISA or HIA language,
or establish compiler correctness on other programs. The original selected
and Safe Core qualification gates keep their own evidence requirements.

## Reproduction

Use Linux x86-64, GNU ld, glibc, tar and zstd. Start with an unselected
checkout and fresh paths. The installer authenticates the locked Lean
4.19.0 archive.

```sh
python3 -m pip install z3-solver==4.15.4.0
python3 -B tools/install_hia_proof_checker.py --destination /tmp/hia-proof
python3 -B tools/run_hia_unittest_gate.py tests.test_hia_selected_x64
python3 -B tools/qualify_hia_selected_x64.py \
  --lean /tmp/hia-proof/lean-4.19.0-linux/bin/lean \
  --output-directory /tmp/hia-selected-x64
```

The unit tests exercise projection and final-byte extraction. The last
command performs the actual kernel replay using
`formal/selected_u32_bias.core.hepta`. Use
`--core formal/selected_u32_dead_literal.core.hepta` with a new output
directory to check a return from an earlier slot after a dead literal.
Each output retains both raw inputs, objects, images, exact body bytes,
SMT queries, validation reports, generated Lean certificates, process
streams and the failed cross-check. These are local observations without
release authority.
