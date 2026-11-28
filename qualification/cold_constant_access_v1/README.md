# Native constant-address cold backend qualification

The current cold endian/shift and cached bulk/word profiles recognize one
bounded sequence: a literal, its adjacent `u64` to `usize` cast, and a byte or
word resource access. Both original scalar instructions remain. The resource
uses one unsigned `length >= index + width` check and a fixed displacement only
when the literal is at most 2,147,483,639. Every other case uses the complete
original resource emitter.

The cast and resource must both lack a control entry. A separate table mirrors
all original function, jump and branch targets before emission. It occupies
700,000 through 831,071 inside the unchanged 1 MiB workspace and is disjoint
from the original instruction and patch tables. The bulk profile still uses
its byte-identical original path for programs without resource 26. All original
admission functions and the original seven bootstrap inputs remain unchanged.

## Actual native observations

The current-source component tool constructs both parent and current backends
through the four pinned independent native roots. Its 49 directly authored
reference-wire programs cover forward and backward jumps, both branch arms,
function entries, casts with other widths, other registers, and very large
unsigned indices. It checks 441 complete allocations and exit outcomes, and
requires the original complete machine image for every fallback control.

Both profiles additionally execute 439 source/output/workspace alias and short
view controls, for 878 comparisons against independent whole-allocation
expectations. These include the exact partial writes before the first trap.
The unchanged alias dispatcher and complete old SHA fallback are compared byte
for byte inside both resulting SHA images.

The AI395 source-corpus observation used all 1,293 original current-source files,
249,338,559 bytes and 7,125 invocations. Every invocation compared the complete
1,184-byte SHA state, 32-byte output and return value; final file digests were
also checked with an independent implementation. Alternating old/new call order
gave native thread CPU totals of 4.142985780 s and 3.664784149 s. The current
checked-in generators reproduce those same backend and SHA machine-image hashes.

The original complete signed-phase journal contains 1,170,773,679 logical bytes.
Three actual native archive owners consumed the same original physical journal:
the original image, a SHA-only replacement, and both optimized profiles. Every
complete 47,921,021-byte archive and 128-byte receipt was identical. CPU times
were 4.248698 s, 3.396865 s and 3.367356 s respectively.

Two fresh complete executions of the original 22,544-node signed phase, including
1,176 child runs, then passed the original native driver and native archive
checks. Original/current CPU totals were:

| Owner | Original | Current |
| --- | ---: | ---: |
| Complete phase | 12.038626 s | 11.340968 s |
| Native archive | 4.257191 s | 3.409467 s |
| Combined | 16.295817 s | 14.750435 s |

These are finite component observations. They do not establish the complete
240-second cold result. Sampling-disturbed runs are excluded from these numbers.

## Current source and retained failures

Current-source preseed completed all 53 native calls. Source preparation retained
all 1,293 reviewed native paths, 60 original phases and 479,882 qualification
nodes. Both recipes regenerated twice with identical bytes. The original
240-second outer budget, 180-second inner budget, 3-second cleanup and ptrace
requirement are unchanged.

All 25 selected source, historical cache, original frame and source-graph methods
passed without skips. The first source-test observation exposed a stale
word-store-layer fixture: it still assumed the `call` function lacked the frame
guard introduced earlier. Its failure traceback is retained. That comparison
now uses the fixed original word-driver source before the separate frame layer;
the complete `ColdDriverFrameTests` still checks the current guard, original
source inverse and ordered short-view fallback.

The first phase-harness attempt failed before any phase ran because it expected
an archive policy file in preseed. The archive belongs to the later native
construction stage. The corrected harness builds its policy and packer from
current HIA with the original roots and requires the entire resulting executable
to match the installed manifest. The failed attempt and its exact script remain
in the evidence archive.

## Reproduction and complete evidence

From the repository root, the finite component suite is:

```sh
python -B -m tools.qualify_hia_seed_constant_access \
  --bootstrap native/bootstrap/linux-x86_64/bin \
  --output /absolute/new/component-directory
```

Supply `--corpus-root` and `--corpus-manifest` to check an independently pinned
complete source corpus. Without these arguments the tool reports its 15 explicit
boundary-size SHA inputs, and makes no full-corpus claim.

`verification.json` contains the actual reports, full archive member hashes and
the remote retention directory. The archive contains the original and corrected
experiments, original complete journals, complete native archives and receipts,
all author scripts, and a nested independently verified archive of all 706 local
component/preseed/preparation artifacts. The large reproducible bytes remain on
AI395; this directory contains the complete manifest and readback program.

The data-only check reads every member, including the nested archive:

```sh
python -B qualification/cold_constant_access_v1/verify.py \
  --report qualification/cold_constant_access_v1/verification.json \
  --archive /absolute/path/component-evidence.tar.xz
```

The whole-cold and whole-native-delivery flags in this component record remain
false. Published-SHA full-gate observations are recorded separately, including
failures; they are never replaced by these passing component results.
