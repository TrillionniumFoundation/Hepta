# Composed native scalar liveness and direct edge copies

The current cold backend combines the bounded scalar spill elimination from
[PR #1025](https://github.com/TrillionniumFoundation/Hepta/pull/1025) with the
direct parallel edge copies already present in delivery
`f4777644ece3bda58a7d19cfe106170708470f18`.

Both transformations accept the same exact word-read parent, SHA-256
`e864e868564e137a730290563c8d1ba090f426ada721602390a7a97962e933e1`.
The new composition executes both original parent guards. The liveness
transformation changes only `generate` and `scalar` and adds its private
helpers. Direct copies change only `edge` and add `copy_injective_edge`.
The composition copies each changed function and helper exactly from its
original transform. Reversing either change recovers the other complete
original AST. All other functions retain the common parent AST.

## Native state and effects

Liveness suppresses a result spill only when the existing RAX forwarding
path supplies the next nonconstant consumer and the virtual slot is dead
on every subsequent CFG path. Branch argument sources remain live uses;
branch destinations do not kill liveness. This deliberately overapproximates
live values. Scalar operations, checked traps, resource accesses, admission,
and all fallback stores remain.

Analysis stays in the original 1 MiB workspace. Its disjoint tables occupy
bytes 831072 through 1001320. A function with more than 128 blocks, a failure
to converge in 128 rounds, or exhaustion of the 131072-unit analysis budget
uses the original stores. These are optimizer fallback bounds and do not
alter the original 2048-register, 128-function, or 16384-instruction admission
limits. The direct-edge transform adds no workspace region. It preserves
all original noninjective-edge bounce fallback code.

## Integrated release changes

This source also imports the complete workspace bridge change from
[PR #1020](https://github.com/TrillionniumFoundation/Hepta/pull/1020).
The ordinary release member table gains `hia-workspace-json` as member 205,
using its existing admitted sources and the exact `HIAWJS01` wrapper.
The role recognizer retains all previous policy code outside this exact new
role. No native authority path is removed or added: all 1894 paths already
include both bridge sources and the member table/policy.

The MCP transport correction is documented separately in
`docs/qualification/mcp-deadlines-20261202/`. It shares this source freeze
with the backend and bridge; the final derived delivery must be produced
from this same commit.

## Actual component validation

The reports in `docs/qualification/native-composition-20261202/` retain their
actual invocations, source pins, local paths, and ancestral commit. The
source-preparation report was produced while creating this candidate and
records the expected regenerated contract change. A clean exact-commit
producer must reproduce that contract without changes.

* The combined source gate passes all 37 original and added controls, including
  real subprocess MCP deadline and write-pressure cases.
* Four original pinned native seed roots construct B1. B2 and B3 are equal
  at 125260 bytes, SHA-256
  `131923cccc31d1a4eafe0dc212ad5b6c5f9c7e2ca0bf4adee06264fc15a8b715`.
* All 921 numeric, CFG, call, resource, and fallback controls pass, including
  ten trap cases. All 439 complete shared-allocation alias/bounds/trap
  controls and ten original admission refusals pass.
* All three original direct-edge native profiles pass: each has 475 cases,
  thirteen rejection controls, five trap controls, and B2/B3 equality.
* The actual six-word rolling SHA source is freshly projected and emitted
  by the direct-edge parent and both composed B1/B2 images. Complete code
  emitted by the latter two is identical. Every call compares the return,
  all 32 output bytes and all 1184 state bytes across all three images.
  The alias dispatcher and complete fallback bytes remain identical.
* All 1894 current native input files, 342885211 bytes, pass 10081 streaming
  state comparisons, followed by independent `hashlib` digest checks.
  Observed aggregate CPU time is 7.243283249 seconds for the parent,
  5.281946441 seconds for composed B1 and 5.469245644 seconds for composed
  B2. These are component observations; the original complete cold gate
  determines release acceptance.
* The original fourteen-source, 53-invocation preseed passes. Complete native
  preparation retains all 1894 authority paths, all sixty phase plans and
  479882 nodes. Native contract SHA-256 is
  `c6ea4c95665ceeeefdfd23d04cd40c347b2c7240f349eb9bf387d2e568c303e1`;
  source manifest SHA-256 is
  `703d9c5cfd807179f2faaadd57914bff0677f9524c0b9ac1d2e63de4325979d0`.

## Previous delivery evidence retained completely

The exact previous delivery `f4777644ece3bda58a7d19cfe106170708470f18`
has different outcomes in its original CI jobs. Both are retained.

| Original job | Complete evidence readback | Cold result |
| --- | --- | --- |
| [Formal push 143883375085](https://github.com/TrillionniumFoundation/Hepta/actions/runs/46998231161/job/143883375085) | 2284 ZIP members / 1674191742 decoded bytes; all sixty journals and archives match their original plans; 479882 complete node records | 162.647718162 seconds work, 0.004871036 cleanup; final machine tests and three actual-loaded cases execute successfully |
| [Verified push 143883375306](https://github.com/TrillionniumFoundation/Hepta/actions/runs/46998231231/job/143883375306) | 2068 ZIP members / 931227211 decoded bytes; 24 complete journals, 23 complete archives, 220765 complete node records | Original 180-second work deadline expires; cleanup 0.026708842 seconds; downstream final-machine step remains skipped |

The failed run's original-signed archive is incomplete. Its two scalar-cast
journals contain 15765 and 15070 of their respective 23768 planned records.
The remaining phases have no completed evidence. The owner returns 124;
the outer native coordinator returns 74 without exhausting its 756-second
observer limit. This is a cold-work timeout, not a demonstrated compiler
syntax or ABI error.

Neither previous success nor the new component results grants whole-cold,
installation, or complete interface acceptance to this new source. Its
original 180-second work, three-second cleanup, complete phase/node count,
original concurrency limits, and downstream refusal controls remain.
The source-derivation workflow now executes both complete component suites
and the full rolling SHA corpus before producing the fresh thirteen delivery
inputs. Its twenty-minute outer development budget is unchanged.
