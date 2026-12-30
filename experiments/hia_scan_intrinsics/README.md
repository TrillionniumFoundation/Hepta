# Hand-vectorized controls for the paired byte scan

[both.cpp](both.cpp) and [both.rs](both.rs) implement the same two counts as
[hia_agent_scan](../hia_agent_scan/). They use AVX-512BW intrinsics and
POPCNT. Neither uses inline assembly, a generated HIA artifact or an
external scanner. The wrapper and reference dataset are pinned in
[inputs.sha256](inputs.sha256).

## Reproduce

Use a trusted Linux x86-64 build host with AVX-512F, AVX-512BW and POPCNT.
The tested toolchain was rustc 1.95.0, G++ and GCC 14.2.0, GNU binutils
2.44 and CPython 3.12.16. Both compilers target the local CPU at level 3.
Generated code can use further host features, including BMI2. Rebuild on
the intended CPU. No runtime dispatch is included.

Run from this directory with the previous experiment at `$PAIR`.

~~~sh
set -eu
umask 077
PAIR=../hia_agent_scan
work=$(mktemp -d)
bash build.sh "$PAIR" "$work/lib"
python3 -IB verify.py "$PAIR" "$work/lib" > "$work/checked.json"
diff -u checked.json "$work/checked.json"
~~~

[build.sh](build.sh) requires a new directory. Output names below omit
`.so`. The `batch.so` wrapper comes from the unchanged paired experiment.

| Explicit 64-byte blocks in source | G++ | rustc with matching loop width | rustc with default LLVM unrolling |
|---:|---|---|---|
| 1 | cpp1 | rust1 | rust_auto1 |
| 2 | cpp2 | rust2 | rust_auto2 |
| 4 | cpp4 | rust4 | rust_auto4 |

G++ uses `-O3 -march=native`. Rust uses `-C opt-level=3 -C target-cpu=native`.
For the three matching Rust widths, `-C llvm-args=-unroll-count=1` prevents
extra unrolling. On this host default LLVM unrolling produced eight loads
in the largest loop of all three Rust variants. Include the default builds
when comparing against the strongest local compiler choices.

[verify.py](verify.py) checks the largest conditional loop with two POPCNTs
per full vector and a separate zero-masked tail load using GNU objdump.
Its instruction checks apply to these compiler outputs. A changed compiler or
CPU can alter this pattern and the file hashes. Inspect any differences.

## Contract and checks

Each library exports `uint64_t both(const uint8_t *p, uint64_t n)` on
Linux x86-64. For the existing batch driver use `(both, NULL)`.
A return with zero high 32 bits packs the LF count in bits 0–15 and the
number of bytes outside `80..bf` hex in bits 16–31. This counts possible
UTF-8 starts even in malformed text. It does not validate UTF-8.

- Oversize inputs return `1 << 32`. Zero length returns zero. A null
  pointer with accepted nonzero length returns `2 << 32`. Integer address
  wrap returns `3 << 32`. The caller must keep the region readable and
  unchanged in one allocation throughout a successful nonempty call.
- Full loads consume 64 live bytes. For the final 1–63 bytes a masked load
  enables only the low `n` lanes. Both comparison masks are intersected
  with the live mask because zero-filled inactive lanes would count as starts.
  Signed byte values at least −64 are exactly the non-continuation bytes.
  Neither count can exceed 65,535 per call. The wrapper splits longer documents
  and accumulates each metric separately into 64 bits.
- [checked.json](checked.json) records all nine libraries. For each library,
  the independent generator matched the pinned document lengths, input bytes
  and expected pair digests for all 96,549 documents across nine groups.
  The oracle deletes continuation bytes and counts survivors. Each actual
  pair was checked against that oracle. Separate checks cover the three
  original null-pointer status cases and 32,768 combinations of alignment,
  tail length and full-block count. No artificial address-wrap pointer was
  dereferenced or supplied.

These are functional checks. Timing, model selection and holdout evaluation
belong to the common benchmark driver.
