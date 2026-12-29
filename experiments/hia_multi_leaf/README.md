# HIA register folds over two to six arguments

The direct route won **480 of 480** paired timing comparisons against
the ordinary HIA route on these five expressions. Against Rust and C++,
the wins split 246/480 and 255/480. The median of the 480 within-round
time ratios was 0.470 against ordinary HIA, 0.99994 against Rust and
0.99949 against C++. Small changes in scheduling and clock rate can
readily reverse such narrow differences.

The [current MCP producer](native/README.md) writes each complete ELF object in HIA. The original measured products and their independently checked final images are byte-identical.

## How the timed version was generated

The Agent supplies one of the explicit plans below. [emit.hepta](emit.hepta)
checks its length, argument order and operators and emits x86-64 machine
code. Independently built HIA compilers generated exactly the same emitter
and ordinary objects. The emitter keeps a partial sum or difference in RAX,
reads each SysV argument register once, masks the final low byte and returns.
The low byte of the result of each addition or subtraction depends only on
the low bytes of its operands. This justifies postponing the mask for these
plans. The HIA emitter owns the instruction bytes. Python packages the
optimized ELF object with the reference writer and GNU ld links both versions.

| Plan | Ordinary .text | Fold .text | Ordinary, ns | Fold, ns | Rust, ns | C++, ns |
|---|---:|---:|---:|---:|---:|---:|
| `a+b` | 173 | 14 | 3.606 | 1.730 | 1.732 | 1.730 |
| `a+b-c` | 226 | 17 | 4.189 | 1.725 | 1.725 | 1.725 |
| `a+b-c+d` | 279 | 20 | 4.244 | 1.608 | 1.611 | 1.620 |
| `a+b-c+d-e` | 332 | 23 | 4.634 | 1.609 | 1.630 | 1.628 |
| `a+b-c+d-e+f` | 385 | 26 | 3.028 | 1.410 | 1.410 | 1.410 |

The table gives medians of the first run's dependent calls, including
caller overhead. The [full comparison](summary.json) retains both runs,
both workloads, paired wins, losses and ratios, including slower results.
For example, the six-input independent calls in that first run had nearly
equal absolute medians. The second run had different absolute speeds.

## Verification before measurement

Each [pair](proof.json) uses the exact same verified primitive v8 Core.
The ordinary profile proves a wrapper plus a body. The optimized profile
requires the explicit leaf layout **and** accumulator instruction policy.
It independently decodes the final bytes, checks all argument registers in
order and verifies the normalization and return. The five Z3 obligations
cover a nonempty caller contract, modeled memory safety, ABI preservation,
termination and return or abort with observable caller bytes. The model
admits arbitrary high bits in each 64-bit input word. We retain all ten
object and final image digests, instruction counts and query identities.
Replacing one plus with a minus produced a counterexample for every arity.
Nine malformed input plans were rejected with no output.

The check depends on the trusted Core, ELF and instruction models, Z3,
the SysV stack and the loader. The compiler cannot select this optimized
profile implicitly. A valid receipt grants no deployment authority.

## Reproduction

Use the pinned Z3 environment, a trusted Linux x86-64 host and two reviewed
assembler builds with the digests in proof.json. CLASSIC is the
[standalone assembler](../../examples/hia_assembler/README.md). FUSED is the
767,010-byte single-Core assembler with digest starting 9a30762e.
Set WORK to a new external directory. Compare with the supplied proof
before running the trusted benchmark. The measurement script only loads
the exact ten shared images in the reviewed bundle.

```sh
D=experiments/hia_multi_leaf
python -IB "$D/build.py" "$CLASSIC" "$FUSED" "$WORK" > "$WORK-proof.json"
cmp "$D/proof.json" "$WORK-proof.json"
python -B -m unittest tests.test_hia_accumulator_leaf tests.test_hia_selfhost_multi_u8
python -IB "$D/measure.py" < "$WORK/images.json" > "$WORK-run1.json"
python -IB "$D/measure.py" < "$WORK/images.json" > "$WORK-run2.json"
python -IB "$D/validate.py" | cmp - "$D/summary.json"
```

The last command checks the retained observations. Independent runs
will have new timings. New toolchains may also change the ELF identity,
which requires fresh verification before any measurement.

For offline checking of a supplied leaf with six inputs, choose a new
output directory. No image is loaded by this command.

```sh
python -IB tools/check_hia_safe_core.py \
  --artifact-layout hia.safe-core.pure-u8-scalar-leaf.elf.x86_64.v1 \
  --scalar-instruction-profile hia.safe-core.pure-u8-multi-leaf.accumulator.v1 \
  --source "$WORK/core6.json" --object "$WORK/fold6.o" \
  --image "$WORK/fold6.so" --output "$NEW_EVIDENCE"
```

## Measurement scope

An AMD Ryzen AI Max+ 395 host ran Rust 1.99.1 with native CPU, opt-level 3
and fat LTO, and g++ 15.2.0 with -O3, -march=native and -flto. The same
C++ caller used a dynamically resolved C ABI function in all four cases.
Arguments and result use u64 carriers and low-byte wrapping semantics.
Each library was tested on 65,536 combinations with variable high bits.
All timed checksums matched a separate reference. The free workload uses
a repeating table of 1,024 rows. The chain workload mixes the prior output
into the first argument. Each timing covers 1,048,576 calls. Each workload
uses all 24 permutations of the four implementations per arity per run.
There are 1,920 timings, 2,013,265,920 timed calls. The process was pinned to
one logical CPU. The host was shared, with neither clock nor load fixed.

These microbenchmarks do not measure inlining, complete applications,
compilation or solver costs, or the total value of a proposed change.
The measurement harness checks the supplied file digests and functional
outputs. It does not repeat the separate live mapping checks from the
[ordinary program study](../hia_assembler_android/README.md).
