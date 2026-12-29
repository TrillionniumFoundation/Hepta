# Checked encoder coverage in mixed object builds

This is a Linux x86-64 development observation. It exercises the public
`build_core` API from source bytes through publication of a relocatable ELF.
It also rechecks the existing isolated scalar Worker release gate. The
committed reports contain no absolute filenames. Keep the raw runs private.

## Reproduce

Work from the source checkout for a matching cold build. Use its Python
environment and B3, the native directory produced by
`examples/hia_machine_word_candidate/observe.py`, and a fresh external work
directory. The checked compiler and release gate must refer to the same clean
Git checkout. The cold pin comes from the operator. Set `COLD`, `PIN`,
`B3`, `HEAD_SHA`, `VARIANTS` and `WORK` explicitly. Leave all
`HEPTA_HIA_*` selections unset. The release step creates a private root,
activates the reference and the v8 encoder there, then rolls back.

```sh
set -eu
example=examples/hia_machine_mixed
python -I -B tools/qualify_hia_machine_encoding_release.py \
  --compiler "$B3" --cold-report "$COLD" --expected-head "$HEAD_SHA" \
  --output "$WORK/release"
python -I -B "$example/observe.py" --cold "$COLD" --cold-pin "$PIN" \
  --variants "$VARIANTS" --release "$WORK/release" --timing \
  --output "$WORK/mixed" > "$WORK/mixed.json"
python -I -B "$example/review.py" "$WORK/release" "$WORK/mixed.json" \
  > "$WORK/review.json"
```

Omit `--timing` to rerun the functional checks alone. For a repeat on the
original revision, call the two scripts from an external copy of this
example. The paths of the package members, request IDs and Worker state are
local to a run. Individual raw report hashes will vary.

## What is measured

* The source set comprises two real scalar call programs plus the encoder,
  scalar leaf generator, Core JSON front end, assembly renderer and
  self-hosting compiler. Each workload contributes once to the mix. A build
  verifies and emits its object twice. The first, untimed pass records the
  actual encoder requests, requires equal request and byte streams on both
  emissions, and reconciles the per-command counters to the public receipt.
  Length prefixes, relocations and alignment operations are requests too.
  A request count is not an x86 instruction count.
* The default path uses Python `Code`. The checked path consumes the exact
  installed package via its pinned manifest. Timed builds start with reading
  the already loaded source bytes, include parsing, verification, independent
  re-emission and publication, then stop before the independent file
  comparison. The script checks each complete output against the default ELF.
  This is a hosted build **of** `selfhost.hepta`. The B3 compiler running on
  its own has separate `emit_bytes` and relocation writers, as shown in
  `tools/generate_hia_selfhost.py`. No speedup of that path is inferred.
* The v9 control, word and inline arms have explicit source and image pins.
  B3 recompiles each variant and the script compares against the selected
  bytes. Even the byte-identical v9 control is expected to fail checked
  admission under its honest source identity. The script requires that exact
  refusal and no output. It never substitutes the admitted v8 source digest.
* Development comparisons run `_Emitter.render` with a fresh
  `selected_code_class` and compare its whole in-memory ELF. A separate pass
  replays every observed packet through `NativeMachineEncoding.encode` and
  compares its returned bytes. The latter includes Python packing, temporary
  buffers, the foreign call and validation. These experiments grant no
  checked-build identity. Their timings overlap and must not be added.
* Six rounds balance the two build orders and cover all permutations of the
  three development arms. Samples store process CPU and elapsed nanoseconds,
  in that order. For each round, sum all workloads and double the single-pass
  development times to match two emissions. The reported estimates take the
  median across rounds of either the original phase or its paired reduction,
  divided by the observed checked-build time. A negative reduction is a
  slowdown in that sample. These are estimates for this mix on a shared host.
  Wall-clock and CPU cross-checks help expose scheduler noise. The measured
  object builds are separate from Worker process timings.
* `review.py` runs the repository's case summarizer again over retained
  requests, Worker outputs, artifact bytes, evaluation and adoption. It
  checks that the actual backend switches back and both linked images are
  stable. The Worker case called `inline` is an existing scalar program
  transformation. It is unrelated to the experimental v9 encoder called
  `inline`. Neither the active installation nor a system default is changed.

## Recorded run

The retained `review.json` and `mixed.json` use the cold compiler from
`c53a47f1727609d48b5a8464fc41dfc03d2b9bc7`. The stock release command
passed in 331.09 s with 18 native release-tool calls, 264 Worker calls and
27 owned execution children. All nine scalar Worker cases passed. The two
images in the scalar inline case were 13,840 and 13,752 bytes under all
three selections. The byte reduction belongs to that scalar transformation.

| Private selection | Worker calls | Sum of Worker wall times | Sum for hia_emit | Fraction |
| --- | ---: | ---: | ---: | ---: |
| Reference | 88 | 96.086 s | 6.945 s | 7.23% |
| v8 checked | 88 | 101.111 s | 6.781 s | 6.71% |
| Rollback | 88 | 97.401 s | 6.607 s | 6.78% |

Each sum for `hia_emit` includes seven complete process invocations, including
startup and admission. Code generation can occur in other steps too. These
numbers describe this qualification run and do not isolate packet encoder
time or support a throughput ranking. The Worker qualification and mixed
build measurements overlapped on the same host.

The mixed build observed zero calls to the packet encoder by default. The
checked encoder handled 423,310 requests across 28 of 37 commands. Loads and
stores accounted for 319,136 of them. Every emitted ELF matched the reference
byte for byte. All three v9 variants were correctly refused by the v8 release
policy, with no published object.

| Input | Checked calls per build | Command kinds | ELF bytes |
| --- | ---: | ---: | ---: |
| Repeated scalar calls | 162 | 17 | 1,256 |
| Depth-four scalar calls | 258 | 17 | 1,608 |
| Machine encoder | 14,062 | 27 | 46,432 |
| Scalar leaf generator | 28,320 | 27 | 93,112 |
| Core JSON front end | 79,784 | 28 | 265,288 |
| Assembly renderer | 78,436 | 28 | 260,896 |
| Self-hosting compiler | 222,288 | 28 | 753,336 |

The six-round median elapsed time was 8.390 s for the default mixed build
and 11.781 s for the checked v8 build. The checked build took longer.

| Development comparison, two emissions | v9 control | word | inline |
| --- | ---: | ---: | ---: |
| Render to in-memory ELF | 4.518 s | 3.516 s | 3.285 s |
| Replay packet stream including transport | 2.875 s | 1.992 s | 1.780 s |

Paired against the checked v8 build, replay consumed an estimated 22.95%
of elapsed time and rendering consumed an estimated 38.18%. The inline
change saved an estimated 8.34% of checked time in the replay comparison
and 10.99% in the render comparison. Both estimates were positive in all
six rounds. CPU estimates were 8.35% and 11.05% respectively. Those are
two overlapping views of potential savings in the selected path. There
is no measured end-to-end v9 checked build, no default-path speedup and
no change to execution speed of the identical objects.
