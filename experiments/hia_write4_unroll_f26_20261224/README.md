# Explicit f26 sequential relocation write4 unroll

This independent optional source-author experiment uses exact #1702
`5eeb378bf008d70921eef9cae3702146a9a755a6`, its actual original #1720
cold-admitted B3 `b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96`,
original compiler source 30381e13… and original generator 46ec42b4….
Only f26 (write4) changes, from 4 to 1 Core blocks. Original source,
author, default and frozen derivations remain untouched.

The actual original full B3 compiler replay yields 3,612 relocation
records for selfhost (1,815 kind1 + 1,797 kind2, all non-kind3), 30 for
the exact resource and 6 for bytesum. In the original `fix_all` source
these non-kind3 records each invoke write4; the actual retained computed
counts are in the quality-matched full compiler report. Other local
branch patching sites may call write4 as well; no broader dynamic count
is asserted.

The original helper writes exactly four successive octets, low first,
shifting the value after each successful store. The candidate unrolls
the same four byte stores with constant shifts, preserving all modular
uint64 address arithmetic, sequential bounds checks, first failing
byte and the visible prefix. It uses no wide store, speculative read,
new capacity, alternate host emitter or shortcut.

## Proof and actual correctness

* Ten independent libz3 QF_BV UNSAT lemmas establish all-uint64 iterative
  versus direct byte extraction, no reachable address wrap after a
  valid first store under the original 1 MiB limit, and first-invalid
  prefix monotonicity; the induction binds the exact effect sequence.
* 805 finite fixture rows, 3,220 actual old/new VM/native calls,
  442 actual bounds/SIGILL trap rows. Expected visible prefix counts:
  0 bytes 306, 1 byte 50, 2 bytes 43, 3 bytes 43, 4 bytes 363.
  Every byte value in each position, arbitrary high/wrapping offsets,
  near-boundary/unaligned sizes and 1 MiB tail verified with complete
  output and workspace bytes, guard bytes and status against an
  independent bytewise model.
* Eight actual full compiler cases agree byte-for-byte: original
  628,108-byte fixed point; original 79,200-byte exact resource object;
  ordinary and long-name bytesum; short resource; malformed,
  leading-zero and overflow input. Actual original relocation profile
  comes from the raw verified 1 MiB workspace, not a lexical estimate.
  Candidate source f7b2ecb2… and actual prior-B3-generated image
  d7c0546c…; full correctness report 1aa615a1….
* Original correctness owner completed unchanged 180+3, ECHILD
  cleanup. No candidate-matching cold qualification inferred.

## Actual paired timing

64 balanced AB/BA actual native entry pairs on exact old/new images,
fresh independent buffers and held identical RX maps. All complete
output/workspace/status bytes agree, quality pinned to the previous
actual correctness report. Original unchanged timing owner completed
with ECHILD cleanup.

| Input | CPU original, s | CPU candidate, s | Ratio | Faster pairs |
|--|--:|--:|--:|--:|
| Original selfhost | 9.784151 | 9.855275 | 1.007269 | 7/16 |
| Exact resource | 2.093870 | 2.149265 | 1.026456 | 6/12 |
| Resource short | 1.020873 | 1.073283 | 1.051339 | 3/8 |
| Bytesum | .013476 | .011372 | .843832 | 6/8 |
| Long-name bytesum | .029643 | .027880 | .940521 | 3/8 |

Original-selfhost median paired CPU ratio 1.021191; important valid
workloads show slight regression. Tiny favorable totals do not establish
a meaningful improvement and long-name outcomes are mixed across pairs.
All refusal timing retained. Retain original baseline: no broad compiler
speedup, stable cold, candidate adoption, new authority, installation
or default change. `DENY_ALL` unchanged.

## Reproduce

Use exact #1702 checkout, preserved #1720 full original cold report
and B3 image. Run `prove_write4.py --output <fresh proof.json>`
with libz3. Run optional `author_candidate.py --root <exact checkout>
--output <fresh generated dir> --explicit-f26-unroll`. Then
`qualify_write4.py --root <exact checkout> --compiler <B3.image.bin>
--cold <original cold.json> --generated <generated dir> --output
<fresh dir>`. Finally run `benchmark_write4.py` with the same
root/compiler/cold, verified explicit candidate image, correctness and
qualification files, and fresh output. Coordinate CPU isolation. The
benchmark deliberately pins observed exact image and correctness
identity; if a reproduction differs, stop and review rather than
silently substitute its proof identity.
