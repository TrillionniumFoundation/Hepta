# Actual HIA producer timing

This independent five-arm experiment measures an actual HIA-owned scalar leaf
v3 object against hosted v3, hosted v2, Rust `-O3`/fat LTO, and GCC C++ `-O3`/LTO.
Every arm computes `affine(x) = (3*x + 1) modulo 256`. The three HIA arms use the
same explicit primitive Core v8, and both v3 arms use the same complete ABI,
register, immediate and dying-LHS plan.

The original eight-arm and four-arm protocols, runners and recorded outcomes
are retained. This experiment registers 31 rounds, all five arms per round,
2,000,000 dependent calls and 200,000 warmup calls per sample. The original
common C timing loop is reused unchanged. No failed row is replaced, retried or
trimmed. Per-round ratios are descriptive measurements; observed ranges are
not confidence intervals or a universal performance guarantee.

## Run

First create completed cold evidence for the **current complete source
contract** with `tools/replay_hia_selfhost_cold.py`. Its original isolated replay
must pass all 11 checks. Preserve the original report and the compiler image
whose digest matches every recorded fixed-point generation. A predecessor's
cold report cannot be substituted after any registered source changes.

```sh
python -B tools/qualify_hia_native_leaf_reuse_timing.py run \
  --source-root /absolute/Hepta \
  --compiler /absolute/matching-cold-compiler.bin \
  --cold-report /absolute/current-cold-report.json \
  --output /absolute/new-evidence-directory \
  --cc cc --cxx g++ --rustc rustc --linker ld --cpu 0
```

Choose one CPU in the caller's existing affinity. Evidence must be outside the
source tree. The source root is explicit and must equal this runner's root.
The HIA producer is built during the run by the admitted cold compiler; an
arbitrary prebuilt producer is not accepted. HIA owns instructions and ELF
object construction. GNU `ld` links those actual object bytes, and the native
arm has no hosted-emitter fallback.

Each HIA arm receives a fresh supplied-byte proof in the measurement child,
followed by 1,024 full-RAX checks and full live-segment bindings. The same sealed
descriptor, library reference and function pointer remain live through each
before-binding, timed call and after-binding. Rust and C++ receive all 256 u8
checks and exact file/entry mapping observations; they do not acquire HIA's
SMT or full live-segment proof claims.

`PLAN.json` freezes every sample before builds; `REGISTRATION.json` binds tools,
sources, compiler/cold inputs, producer, artifacts and CPU before measurement.
`RESULT.json` retains the original producer-build command, every arm attempt,
all 155 sample slots, actual child outcomes and paired ratios. Native/hosted
v3 text and object byte equality is observed separately and never replaces a
fresh proof. CPU frequency and exclusive ownership are not assumed.

Parent wall time includes producer construction, arm builds, proofs, loading
and measurement. Nested build and sample times must not be added to it as
disjoint costs. Prior cold bootstrap, engineering, money and energy are outside
that interval; unknown costs stay unknown. This code timing experiment does
not establish Agent/NDU economic benefit, whole-language safety, production
activation, or universal superiority over Rust/C++.
