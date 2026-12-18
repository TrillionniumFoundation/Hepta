# Explicit current private-Core frontend selection

`current-core-front-inline-v1` is a separate source selection over
`15be815a7233693fa6978a45419c35cc89929f66`. It retains the complete current
emit64/raw32 Core, its guarded reference VMs, the original word factory,
the complete NDU construction observations, all 60 qualification plans,
and all 907 qualification bindings.

The original 58 root records remain byte identical. Two independently
built complete HIA frontends are appended as roots 58 and 59. Exactly 52
assembly and 52 projector aliases select those new roots. Every original
function remains present in the ten frontend modules. Eight modules have
876 fixed-width getter calls expanded with their full bounds checks;
two module sources are unchanged. The existing frontend author and its
complete inverse remain the source of these HIA bytes.

All ten selected frontend sources already belong to the predecessor
native source domain. The only extra native source member is
`examples/hia_bootstrap/cold_front_inline_current/cold_bundle_recipe.hiadat`.
The explicit native domain therefore has 1,921 members and the cold-input
domain has 1,920, retaining the contract's one self-hash exclusion. No
Python author, ELF, object, flat image or prebuilt compiler enters that
native source domain.

## Original gates remain separate

The original `inline-read-c2-v1` selection and its historical source pins
are unchanged. The new source author reconstructs the complete retained
ten-module constructor, verifies its whole-function AST inverse, and
changes only its two root publication labels. This adds 40 actual native
construction calls to stage 3 of the normal seven-stage build. All
original plan nodes, imports, publications and their shifted indices are
compared before plan output is written; the 64-import cap remains.

The new normal preparation and Worker entry points are complete inverse
derivations of the original current entries. They require the explicit
`--frontend-profile current-core-front-inline-v1` and
`--ndu-profile current-core-front-inline-ndu-v1` selections. The observed
NDU constructor's original 205 calls and its complete source/input/product
readback are retained. The sole added recipe is outside that constructor's
89-source input domain.

The complete cold limit remains 180 seconds plus 3 seconds for cleanup.
The independent frontend component construction and boundary gates retain
their original 240+3 limits. No old qualification transfers to the new
whole source tree.

## Actual predecessor observations

The following development observations ran against the unchanged exact
15be predecessor, using its original four bootstrap images. They establish
component semantics and measured work, not whole-cold qualification.

| Observation | Actual result | Complete report SHA-256 |
| --- | --- | --- |
| Original component constructor | 92 native calls, 51.361095854 s, original assembly/projector reproduced | `8b90265dac40c1cda972b95b4cb9d6f96013af6a720915285f156c91e10056a6` |
| Original frontend boundary gate | 2,378 cases / 4,756 native entries, 20.137486741 s | `a7fcb192e16a3b04077af79c09c7c7421b4c4384509ce60d7f48459127594953` |
| Complete capacity and CLI input comparison | 19 original inputs, two alternating rounds, 76 native calls; full return/stdout/stderr equality | `c5b083260ab121ef7f358c6f3c93c621dfb6032d6f312274f78bfa50659b7f5b` |

The comparison ran under the same 1 CPU, 1 GiB and nice-5 resource
conditions as the original private diagnostic. Its independent 180+3
observation completed in 83.971633140 seconds, including source and all
92 original producer raw-file checks. Accumulated child user CPU was
44.579567 seconds for the original assembly and 32.120781 seconds for the
inlined assembly, a 27.95% reduction on these selected complete inputs.
Accumulated call wall time was 45.939405032 versus 33.178967822 seconds.
These figures do not extrapolate a passing time for all 60 phases.

Both independent component gates and the comparison verified final source
and image bytes and reaped their children with ECHILD. The original
full60 timeout remains a failure under its recorded resource conditions.

## Source verification and normal entry

Run the explicit author from this selected source tree:

```sh
python3 -B -m tools.hia_current_front_inline_profile --check
python3 -B -m tests.test_hia_current_front_inline_profile
```

The source-only test entry requires all 14 methods, zero skips, zero
expected failures and zero unexpected successes. It covers whole source
domain and wrapper inverses, original recipe records, unrelated plan
mutations, omitted actual compilation calls and altered bindings.

The normal preparation entry is
`tools/hia_current_front_inline_prepare.py`. It preserves all original
required options and adds the two explicit selection values above. Its
complete contract/source regeneration and the resulting seven-stage
build must succeed before the exported source-only package can run its
own full60 cold gate. The source preparation itself does not assert any
cold or installed qualification.

`tools/observe_hia_current_front_inline_work.py` retains the complete
original capacity and CLI input reconstruction and the development
comparison. It requires the unchanged exact 15be source and its real
92-call component construction directory. It cannot be used as a new
whole-tree qualification or to bypass the original cold gate.
