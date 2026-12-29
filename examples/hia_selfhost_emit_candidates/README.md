# Self-hosted emitter candidates for the original v9 compiler

These two development compilers change the compiler's own instruction writer
in `examples/hia_bootstrap/selfhost.hepta`. The installed default, the
source contract and the separate 37-command encoder are unchanged.

## Rebuild on Linux x86-64

Use a copied [source author kit](../hia_author_kit/README.md) and a new
external directory. Keep the pins with these source fragments.

```sh
set -eu
example=examples/hia_selfhost_emit_candidates
sh "$example/rebuild.sh" "$KIT" "$WORK/native"
```

The kit's compiler first compiles the HIA function author. The author
replaces only the specified function bodies, preserving all ordinals.
Each compiler is produced in flat and ELF formats. Each ELF builds its own
successor, which must reproduce the candidate flat image and the original
B3 image. The shell coordinates files, hashes, time limits and byte
comparisons. HIA performs source composition and compilation without Python.
This is an explicit experiment using an existing seed.

## Changes

* The original f23 and f24 pass widths 8 and 4 to f45. The `emit` arm changes
  f45 and f26. A complete eight-byte write uses the v9 little-endian store.
  A complete four-byte write and the f26 relocation writer reuse f38.
  Other widths keep bytewise emission. A short output follows the original
  one-byte path and updates its cursor for each successful prefix byte.
  Phase 0 does no work and phase 1 advances the cursor without writing.
* The `state` arm also changes f38 and f39. The writer casts each shifted
  value to u8 directly and writes exactly four bytes in order. The private
  reader uses a masked u64 load only if eight bytes are accessible in its
  exclusive buffer. Otherwise it retains four byte loads. The high bytes
  never contribute to its returned value.

## Independent observation

Run from a checkout matching a completed cold build, with its original
nested report and B3. Supply the operator's actual report hash. The
verification output directory must be new.

```sh
python -I -B "$example/verify.py" --cold "$COLD" --cold-pin "$PIN" \
  --native "$WORK/native" --output "$WORK/observations" > "$WORK/evidence.json"
python -I -B "$example/time_builds.py" "$WORK/native" 3 > "$WORK/timing.json"
```

The verifier compares the checked Core inventory and signatures, recompiles
each source with cold B3 and has that flat compiler rebuild its own source
with a different workspace prefill. The resulting successor must reproduce
the candidate ELF and the original B3. It compiles and runs a 128-function
call chain returning 127. Four call errors, three recursion refusals and
two short-capacity cases must yield the specified status with unmodified
input and output.

The private Core interpreter tests f23, f24, f26, f38, f39 and f45 against
an independent byte and cursor model. Per variant, 4,005 normal returns
and 1,335 expected bounds traps matched all bytes, including prefix writes
and the high cursor bytes. This finite comparison observes private traps
in the interpreter. Public compiler refusals use the real native images.
The checks do not establish a proof of compiler correctness or a new
cold qualification.

| Arm | Changed functions | Blocks | Operations | Flat bytes | ELF bytes |
| --- | --- | ---: | ---: | ---: | ---: |
| control | None | 1,520 | 8,057 | 628,108 | 628,650 |
| emit | f26, f45 | 1,518 | 8,045 | 628,179 | 628,721 |
| state | f26, f38, f39, f45 | 1,521 | 8,038 | 628,585 | 629,127 |

## Local timing

All three standalone executables received the **same** four original
sources, including the original self-hosting compiler, machine encoder,
assembly renderer and Core JSON front end. Every output had to match the
control. One untimed warmup per compiler and input precedes three cycles
through all six compiler orders. Each row covers 18 paired rounds.

| Input | Arm | Median elapsed | Median paired saving | Faster rounds |
| --- | --- | ---: | ---: | ---: |
| Original compiler | control | 790.87 ms | — | — |
| Original compiler | emit | 765.84 ms | 2.19% | 11/18 |
| Original compiler | state | 754.55 ms | 2.30% | 12/18 |
| Four inputs | control | 1,408.75 ms | — | — |
| Four inputs | emit | 1,396.00 ms | 0.57% | 9/18 |
| Four inputs | state | 1,342.26 ms | 1.85% | 11/18 |

Elapsed times include process creation and input/output transfer. The
paired saving is the median of one minus the candidate-to-control elapsed
ratio within each round. Child CPU savings on the four inputs were 0.50%
and 1.06% respectively. Both candidates grew slightly. The mixed results
vary too much to recommend changing the default. They concern compilation
time only and make no claim about the execution speed of the resulting
identical programs.
