# Pair-select leaf proof

`PairSelect.lean` uses only Lean 4.19.0's `Init`. The main theorem is `PairSelect.all_inputs`.
For each of six unsigned relations and two select orders it verifies a 32-byte literal, its decoded trace and the full RAX value at the final RET. Every initial RDI, RSI, RAX, RCX, CF and ZF is universally quantified. RDI and RSI may contain arbitrary high bits. The observed return equals a natural number strictly below 2³².

## Replay

Put a trusted Lean 4.19.0 binary directory on PATH. In this directory run

```sh
lean -DwarningAsError=true PairSelect.lean
python3 -I -B check_pair_lean.py > replay.json
cmp lean-check.json replay.json
```

The Python command is optional. It checks the exact proof hash, expected axiom report and four rejected edits in temporary copies. The checked-in JSON records the x86-64 Linux Lean version string. On another platform the version string may differ. The standalone Lean command checks the actual mathematics. The final theorem depends on `propext`, `Classical.choice` and `Quot.sound`.

## Connect a measured leaf

The source fixture is `examples/hia_bootstrap/pair_select.hepta` with SHA-256 `cf74c128a5234c91b8d9ff1e7b89fdccfb2f88073d11476dcefb0530a42a9db9`.
A byte-for-byte comparison is required between the entire measured symbol and the corresponding literal `body_<relation>_<reverse>`. A relation index from 0 through 5 denotes eq, ne, lt, le, gt, ge respectively. For reverse 0 the true branch selects the first argument and the false branch selects the second. Reverse 1 exchanges the choices. Check the extracted bytes, symbol extent, relation and order against the same request and source. The Lean theorem itself makes no assertion that an external binary contains these bytes.

## Model boundary

The recognizer checks the exact long-mode template and requires the terminating C3. The transition rules model MOV to EAX as a zero-extending write, both AND masks, XOR, unsigned subtraction borrow and zero, partial CL writes, TEST, MOV and CMOVNE. Only CF and ZF are relevant. The proof separates fixed-byte recognition, machine execution and equality with the independent mathematical source relation. The condition proof uses Lean's natural-number arithmetic and the kernel checks its proof term.

The source projection assumes two unsigned 32-bit parameters, one comparison in parameter order and one selection of those parameters. This does not prove that the HIA encoder, parser, assembler, ELF extraction or linker is correct. The model assumes standard x86-64 instruction semantics for this template and observes the result before RET consumes a stack address. It does not model the return stack, memory mapping, faults, speculative execution, timing or the whole ISA. It gives no security or performance guarantee for other programs.

## From HIA source to loaded bytes

On Linux x86-64 use the repository's pinned Lean binary, a Python environment with z3-solver 4.15.4.0, GNU ld and a temporary directory allowing execution. From this directory run

```sh
python3 -I -B replay.py "$(command -v lean)" > local-replay.json
cmp linked-replay.json local-replay.json
```

The second command checks byte reproducibility on matching toolchains. Other linker builds can give a different ELF or be refused. No external input program, object, plan or image is accepted. Use only a trusted local checkout. This experiment builds and executes the compiler and generated functions locally.

The script checks Lean and its printed axioms, rebuilds B1 through B3 and the pinned HIA encoder, and compares all 32 bytes for every request before linking. It invokes the existing independent supplied-ELF checker on each Core, object and final image. Only after successful checks does it load the sealed image and compare the observed executable segment with the Lean literal. Every call group is bracketed by two observations.

The 12 bodies have 147 calls each. Each argument takes seven boundary values crossed with those of the other argument and three high-bit patterns. These 1,764 concrete observations supplement the universal statement in the model. The replay is a separate Python bridge to real system interfaces, outside the theorem. It gives no installation or deployment authority.
