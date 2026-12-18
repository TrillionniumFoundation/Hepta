# Source-bound compiler function observation

`compile_stage(..., compiler_function_observation=True)` optionally retains
the actual complete compiler workspace. This is build diagnostics. It does
not admit a compiler, qualify native Store, change the default Store, or alter
historical Store plan pins.

The public option is an exact boolean. Callers cannot provide offsets,
addresses, capacities, strides, function identifiers, or a replacement layout.
The checked source contract binds the current `f0` entry, `f1` parser, `f14`
record writer, `f37` reader, and `f36` writer, together with `FBASE=4096`,
`FSTRIDE=320`, and the unchanged 128-function limit. The generated compiler
source and generator identities are captured with the full current source
closure before execution.

The disposable child retains its actual 1 MiB workspace. The sealed HIA native
observer additionally retains the entire original HIAOBR02 response. The
request binds these observations to the compiler image and input source.
Before publishing an output image, an independent check rereads the original
request, workspace, response or child receipt, output, and complete source
closure. It checks actual counters, bounded strictly ordered function starts,
machine prologues, and source-order parameter, block, and result counts.
Receipt hashes alone cannot replace those independent source checks.

Both transports retain their original 1 MiB output and workspace capacities,
20-second per-call wall limit, 10-second CPU limit, and fresh-process behavior.
The default invocation path does not collect this diagnostic. The observation
is restricted to ordinary borrowed v8/v9 flat sources without exports or owned
effects. It does not expand the compiler's accepted language.

The command requires the complete matching cold report before creating its
output directory:

```sh
python -B -m tools.hia_selfhost_compiler_observation \
  --compiler /absolute/current-B3.image.bin \
  --cold-report /absolute/current-cold.json \
  --source examples/hia_bootstrap/bytesum.hepta \
  --output /absolute/new-observation-directory
```

Source controls deliberately use nonexecutable synthetic protocol fixtures.
They test publication refusal and cannot establish native qualification.
Separate real native controls use the matching cold B3 and its sealed observer:

```sh
HEPTA_HIA_COMPILER_OBSERVATION_COLD_REPORT=/absolute/current-cold.json \
  python -B tools/run_hia_unittest_gate.py \
  tests.test_hia_selfhost_compiler_observation.CompilerFunctionObservationNativeTests
```

Missing cold input rejects the native class. Set
`HEPTA_HIA_COMPILER_OBSERVATION_EVIDENCE` to a new directory to retain original
native captures. No skipped or synthetic result is native qualification.
Captured identity checks are point-in-time consistency
checks, not an atomic filesystem snapshot or a hostile same-UID sandbox.
