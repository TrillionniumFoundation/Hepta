# End-to-end HIA lexing with bounded output loans on Android

**The direct HIA lexer produced all 16,664,705 token rows in 106.00 ms
per warm corpus sweep on one arm64-v8a phone.** A matched C++ lexer took
115.55 ms and a Rust plus LLVM-intrinsic lexer took 121.57 ms. The
paired HIA time reductions were 8.3% and 12.8%. A reverse-order
confirmation returned similar ratios. This is a result for one pinned
source language, repeated corpus and device.

## Measurements

Each sweep reads 411 historical Hepta sources totaling 50,109,325
bytes. The result is 199,976,460 bytes of little-endian token records.
The runner reuses its output workspace for each file. The timed path
includes the initial count, insufficient-capacity detection,
partitioning, repeat scans, output writes and offset adjustment.
Decompression, allocation, reference checks and disk I/O are outside
the timing. The standalone count-only entries run on the same input.

| Implementation | First wall ms | Warm wall ms | Warm thread ms | HIA / peer, warm wall | Bootstrap 95% |
| --- | ---: | ---: | ---: | ---: | ---: |
| HIA lexer | 106.37 | 106.00 | 105.45 | 1.0000 | — |
| C++ lexer | 115.54 | 115.55 | 114.95 | 0.9175 | 0.9167–0.9179 |
| Rust lexer | 122.40 | 121.57 | 120.89 | 0.8720 | 0.8676–0.8763 |
| HIA count | 28.19 | 28.12 | 28.01 | 1.0000 | — |
| C++ count | 34.20 | 34.19 | 34.04 | 0.8229 | 0.8224–0.8232 |
| Rust count | 35.09 | 35.04 | 34.88 | 0.8028 | 0.8022–0.8036 |

The [first series](results/lex-411-1/) used logical CPU 7 and
rotations 0 through 5. The median within-block differences of
full time minus count time were 77.86 ms for HIA, 81.37 ms for C++
and 86.55 ms for Rust. These differences include the cost of retrying
large files. They do not isolate a standalone writer.

The [second series](results/lex-411-2/) used the same image on the
same Android API 36 phone, with the processes launched in reverse order
5 through 0. The warm wall medians were 106.03, 115.65 and 122.20 ms
for HIA, C++ and Rust respectively. HIA / C++ was 0.9168 (0.9130–0.9179)
and HIA / Rust was 0.8676 (0.8673–0.8723). First sweeps were slower
in this series, with an HIA median of 119.75 ms. Thermal state and
frequency were not controlled.

Within each series, six separate processes each have one first sweep
and six balanced warm blocks. The runner checks the full output after
the first sweep and before the warm blocks. It checks total token count
on every measured sweep. HIA finished ahead of both matched lexers in
all 72 warm blocks across the two series. Times are medians of process
medians. [Forward](results/paired-1.json) and
[reverse](results/paired-2.json) ratios pair times within a block before
taking medians. The central 95% bootstrap ranges enumerate all 46,656
resamples with replacement of the six process medians per series. They
describe observed within-series variation on one phone.

## Source and machine paths

[setup_lex.py](setup_lex.py) extracts the original
`examples/hia_bootstrap/components.hepta` through the end of
`lex_assembly` at `93bea8ccc50e7114404e6299920811e754cd39bd`.
That revision includes the `*` punctuation repair. The pinned
assembler and VM at `8476a26e6890ff57d5525af0154adc89d94c57b6`
admit the prefix as HIA Core v8 with hash
`90d22647a7e4e3b08a36b538c3edd1933baf660bb8e7b9f0996462458eb33c0d`.
The 411 benchmark inputs come from the latter historical revision.

* [lex_hia.py](lex_hia.py) reruns verification, checks this exact
  program and foreign export manifest, and derives a 256-entry class
  table by invoking the verified HIA character predicates. The direct
  A64 emitter specializes the two-pass lexical operation, using the
  locked HIA table counter as a count implementation and the class
  table for the second pass. It combines the three little-endian
  `write_u32` calls into STP and STR. The count phase has already
  validated strings and escapes before the output phase advances over
  those bytes. The profile accepts no other Core identity. It is a local
  opt-in specialization, separate from the unmodified compiler path.
* [cpp_lex.cc](cpp_lex.cc) is an independent C++17 implementation with
  the same predicates and count-first algorithm. The [build
  report](results/lex-411-1/build.json) records Android NDK r28b,
  Clang 19.0.0, `-O3 -march=armv8-a` and no LTO. The counter is a
  separate translation unit.
* [rust_lex.rs](rust_lex.rs) compiles the Rust writer with the same
  Rust 1.95 and LLVM 22 route as the [matching table
  experiment](../hia_read_arm_table/README.md). [rust_codegen.py](rust_codegen.py)
  retargets generic x86-64 IR to AArch64 Android with x18 reserved,
  marks the statically embedded count symbol hidden, and links it
  locally. The Rust table counter includes always-inlined LLVM vector
  adapters. This comparison leaves the native Android Rust frontend
  unmeasured.

[inspect_link.py](inspect_link.py) reads both ELF images as data.
[The linked check](results/linked.json) resolves each count call and
all three 256-byte writer tables. It confirms the same byte classes and
an STP followed by STR for each output row. The HIA and Rust embedded
counters exactly match their standalone symbol bytes. C++ reuses its
standalone entry. Compared with the previous linked C++ table counter,
only the ADR displacement at instruction index 17 changed. Both images
reference the same 128-byte table contents. The HIA symbol spans 4,768
bytes and the Rust symbol spans 1,984, each including its private count
copy and constants. The 596-byte C++ entry calls a separate 1,016-byte
counter and stores constants outside the symbol.

## Fixed one-MiB ABI

The numeric ABI checks each loan in order for excessive extent (status
1), nonempty null (2) and address wrap (3), then rejects overlapping
nonempty ranges (4). Rejections return the status in the high 32 bits.
Core returns an unsigned 32-bit count, 0xffffffff for malformed input
or 0xfffffffe for a short target. Malformed input takes precedence over
insufficient target space. Both return before any caller output write.
The caller provides a live contiguous immutable source and exclusive
output for the call. Numeric checks cannot establish the lifetime or
underlying accessibility of either loan.

Each output row has three unsigned little-endian 32-bit fields.
The kind is 1 for a name, 2 for decimal digits, 3 for a quoted string
and 128 plus the byte for punctuation. Begin and exclusive end are
byte offsets in the original file. Whitespace produces no row. Strings
include their surrounding quotes. No EOF row is appended.

The largest input is 569,966 bytes and the largest output is 2,334,156
bytes. Both foreign ranges are still capped at 1,048,576 bytes per
call. The [runner](runner.c) owns a larger private workspace and passes
bounded subranges to all three implementations.

1. Try the complete source with target capacity
   `min(12 * source_bytes, 1 MiB)`. A short result establishes that
   the entire immutable source is lexically valid.
2. For a short result, take the last raw LF in the next 87,381 bytes,
   include it in this chunk, and continue at the following byte.
   A remaining suffix of at most 87,381 bytes fits directly. If no LF
   exists, an independent scalar scanner can choose the end of at most
   87,381 tokens. The fallback is exercised with one MiB of unbroken
   punctuation. No historical file needed it.
3. Pass each chunk to the same lexer, writing at the next free row.
   Add the chunk's original byte offset to each local begin and end
   before advancing. The first chunk needs no adjustment.

Across the 411 files, 49 short results required 219 chunk calls.
Each timed full sweep therefore makes 630 ABI calls, repeats the
count phase on 17,099,589 additional bytes, probes 3,837 bytes while
looking for line feeds, and adjusts 4,335,653 rows.

### Concatenation argument

An identifier or number pending when LF is read finishes at the LF
offset. A literal LF inside a quoted string or immediately after an
escape is invalid. Consequently every LF in a valid input leaves the
scanner idle, and completing the left chunk at that LF never changes
the token stream. At a fallback boundary, the scalar scanner has
already detected the end of a token. If a name or number was open,
the lookahead byte cannot continue that token. Closing it at EOF and
restarting on the lookahead has the same effect as processing the
lookahead in the original scanner.

Translating both the open token's start and the cursor by a constant
preserves every transition and translates every emitted span by that
constant. Induction over the bytes of a chunk, then over chunks,
gives the complete ordered row stream after rebasing. An input byte
increases the emitted count plus any one pending token by at most one.
Thus there are at most as many rows as bytes. For an 87,381-byte chunk
the required target has at most 1,048,572 bytes. If the fallback used
a longer input, the token count is bounded directly. Previously emitted
rows never outnumber prior input bytes, so the next target subrange
fits the private workspace of 12 times the original input length.

[proof.py](proof.py) checks all 1,536 byte/predicate combinations
against the pinned HIA VM. [Eight Z3 queries](results/proof.json)
cover 38 local claims about the transition model, boundary and EOF,
offset translation, row capacity and numeric ABI checks. Every
premise was satisfiable and every disagreement was unsatisfiable.
An initial bit-vector formulation of the workspace bound timed out.
The final version proves the bounds with linear integer arithmetic
and checks the 64-bit stride and 32-bit conversion separately. The
inductive argument assumes the validated input, the stated scanner
semantics and valid loans. The queries do not prove the complete
translation from Core to machine code or the native calling context.

## Verification

[decoded.py](decoded.py) independently decodes the 107 writer
instructions, checks guard and status paths, the saved caller state,
the capacity check and row stores, then interprets bounded transitions
for every current byte in four scanner states. The [1,028 local
checks](results/decoded.json) include four empty suffix cases and
reject six altered instruction sequences. They model one step under
the validated-input assumption. They do not establish the count
implementation's global semantics.

The [local differential harness](verify.py) compares the direct HIA
and generated Rust AArch64 code in Unicorn, the stock x86-64 HIA
emitter, and host x86-64 Rust and C++ controls against an independent
regular-expression scanner. [The results](results/verified.json)
include 14,099 lexical controls, 10,355 invalid inputs, 19 ABI
and adjacent-range cases per implementation, two changed specialization
requests, target canaries and preserved-register checks. Every
chunk's bytes are checked separately. The rebased concatenation is
checked against the single full-file oracle stream.

The SHA-256 of concatenated record bytes, in the fixed file order, is
`4bbb2a7fb7d19bc5814ede8532c2ff4037d5563caa556f337d05e24272d3843f`.
The Android runner compares the bytes with its own scalar scanner
for every file, and checks CRC-32 `7117e30e` on that reference stream.
It also checks 40,960 edge inputs per implementation, insufficient
capacity without mutation and a one-MiB fallback. [host.py](host.py)
runs the entire protocol with stock x86-64 HIA slots and native
controls. Its [report](results/host.json) records three rejected
input streams and no surrogate timings.

[stock_arm.py](stock_arm.py) supplies an additional AArch64 reference.
It invokes the official direct AArch64 emitter without a custom
machine plan and uses Rust's LLD to resolve its internal calls for
Unicorn. The abort target is unmapped. No host helper services a trap.
The [reference](results/stock.json) runs the same 630 calls and checks all output bytes and
the same 19 ABI cases. Runtime measurements come only from the
physical phone.

## Reproduction

Run on x86-64 Linux from this directory using Python 3.12, Unicorn
2.1.4, Z3 4.15.4, binutils, GCC/G++ 14.2, libLLVM-19.so and the
Rust 1.95.0 installation with shared LLVM and rust-lld. Retain the
earlier token and AArch64 experiment directories. The local Git
history needs the two pinned revisions. If the corrected bootstrap
is in a separate checkout, pass `--hepta /path/to/Hepta` to
`verify.py`, `host.py`, `stock_arm.py` and `proof.py`.

Set `PY` and `RUSTC` to the selected executables. No network is
needed to replay these checks. The stock emulation is the slowest
step. It can take several minutes.

```bash
set -eo pipefail
work=$(mktemp -d)
"$PY" -I -B verify.py --rustc "$RUSTC" --objects "$work/objects.json" | cmp - results/verified.json
"$PY" -I -B proof.py | cmp - results/proof.json
"$PY" -I -B decoded.py --objects "$work/objects.json" | cmp - results/decoded.json
"$PY" -I -B host.py --rustc "$RUSTC" | cmp - results/host.json
"$PY" -I -B stock_arm.py --rustc "$RUSTC" | cmp - results/stock.json
"$PY" -I -B kit.py --objects "$work/objects.json" --output "$work/lexer.zip" | cmp - results/kit.json
for series in 1 2
do
  "$PY" -I -B replay.py --objects "$work/objects.json" --root "results/lex-411-$series" | cmp - "results/paired-$series.json"
done
```

The [workstation kit](kit.py) contains its own off-device NDK build
and execution instructions. The [manifest](results/kit.json) includes
all uncompressed file hashes. The measured 57,445-byte ZIP had SHA-256
`f529f8a157ae9ffeab85e51702bd450574d59421ac0483be88bad83fde4c8cef`.
ZIP compression can vary between library versions. Both complete
measurement series reference image SHA-256
`017b6ce22ba4f7dcec597faa373d9bfffdf932b4c58590c0c1ab6bc39046597c`.

[replay.py](replay.py) checks the raw outputs in the recorded launch
order, regenerates the analyzer report, verifies the linked symbol
hashes against the frozen fixtures, and rejects six altered records or
metadata items. The [independent ELF inspection](results/linked.json)
can be repeated with the exact prior matched counter and current
lexer images. Set `COUNTER_IMAGE` and `LEXER_IMAGE` to those local
builds. Neither executable nor the expanded row stream is archived
here.

```bash
"$PY" -I -B inspect_link.py --prior "$COUNTER_IMAGE" --image "$LEXER_IMAGE" | cmp - results/linked.json
```
