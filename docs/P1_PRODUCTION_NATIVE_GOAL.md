# Same-package NativeCnf goal subprocess

This independent component accepts the actual Runtime
`f6bfebbd3d69686d44c6914d5bf6587f66bb1369` / Hepta
`411a4d71180e28af61da57d07e668673f335c651` parent through the production MCP
adapter and its source observer. It is a coordinator observer, not a new
installation, solver, compiler, product service, or deployment decision.
Actual common-parent admission and goal execution remain separate from the
component controls described below.

## Interface and authority

Load this module from its complete pinned external source buffer after the
original parent admission. The coordinator remains a non-root Linux x86-64
`python -I -B` process.

```python
goal = native_goal.admit_goal(
    parent, source_observer, assessor_path, assessor_sha256,
    new_goal_admission_output,
)
result = goal.assess(
    program, absolute_deadline_ns, output=new_goal_invocation_output,
)
```

`source_observer.parent` must be the identical `parent` object. The observer
supplies the complete D411 source copy and its original controlled package
resources: 8,995 tracked source files, 92 data resources, and eight actual native
policy members. The goal component reuses that one observer; it creates no
second source checkout. Every child checks the complete closed 9,095-file
physical inventory, Git blob identities for tracked source, bytes, modes,
inode/stamp identities, and absence of additional files, directories, links,
bytecode, or extension shadows. A fresh private cache prefix and explicit
`tools` namespace prevent a later site package from replacing that namespace.
Actual imported repository modules are recorded and rechecked.

The original parent readers have already admitted the complete package,
depot, nineteen controller roles, Worker, installed profile/capsule, and cold
source/compiler evidence. The goal adapter again reads the complete original
release collection and verifies the selected member slices against the actual
depot files and their original modes. The required members are `hia-proof-cnf`
and `hia-native-proof-build.json`. Missing members produce **HOLD**; no earlier
component image or caller-supplied manifest is selected.

The new output directories must be create-only and outside all original source,
observer, depot, and acceptance inputs. An invocation output is also outside the
goal-admission directory. `GoalBinding` exposes `.parent`, `.observer`,
`.report`, `.report_path`, `.package_sha256`, `.source_identity`, `.image`,
`.manifest`, and `.unchanged()` for coordinator accounting and custody checks.

## Exact ELF payload extraction

The selected package's proof metadata must contain exactly one CNF module.
Both its module source pin and full source-files pin must equal the actual D411
`examples/hia_bootstrap/cnf.hepta`. Its native-filter packer pin must likewise
equal the actual packer source.

The adapter imports D411's actual `tools/generate_hia_native_filter.py`, checks
its full physical bytes, and reconstructs the complete native packer assembly
with its original `document()` / `render_assembly()` functions. That assembly
must equal the actual checked-in packer source. This is a source/template
comparison; it does not build a new executable or supply a replacement compiler.

The unchanged default template supplies the entire ELF header and syscall stub,
including its unique payload call. The inverse verifies the full payload against
the same package's flat declaration, sets the two original ELF size fields,
sets the one original relative call displacement, and requires the reconstructed
**entire executable** to equal the actual package member. It never searches for
a plausible embedded image, accepts an unverified suffix, or merely subtracts
489 bytes based on an earlier image size.

The resulting private compatibility manifest has the original five-field CNF
schema. Its `compiler_sha256` retains the package metadata's compiler
**declaration**. The admission separately records the actual parent cold
compiler and cold report. Those two provenances are not equated. The extraction
scope is `SAME_PACKAGE_PAYLOAD_EXTRACTION`, with `fresh_compilation_performed`
false. Retained paths mentioned inside the package metadata are never opened or
treated as current physical authority.

## Goal process, loaded bytes, and fixed budgets

The original external assessor source is pinned in full and compiled under a
private module name in a fresh child. Its repository imports resolve to the
admitted observer. The child uses the existing `selected_cnf()` and
`assess_directory_alnum_goal()` APIs, with the original policy unchanged:

| Limit | Value |
| --- | ---: |
| Native proof timeout | 5,000 ms |
| Scalar operations | 4,096 |
| Obligations | 1,024 |
| Preconditions | Empty |
| Target | `x86_64-unknown-linux-gnu` |
| Original Core input bound | 8 MiB |
| Assessor memory ceiling | 512 MiB |

The parent supplies the existing monotonic absolute cell deadline, at most 180
seconds away. Source checks, imports, parsing, loading, proof, final checks, and
output must fit the remaining time. The original native proof still has its
5,000 ms internal policy; it receives no extension if the cell has less time.
Startup and source admission therefore consume real remaining cell time.

Before and after assessment, the worker reads **all actual mapped CNF bytes**,
checks the function entry and extent, and verifies the corresponding Linux
mapping is readable/executable and not writable. Both byte snapshots and raw
mapping inventories are retained. The selected native object and its source
identity must remain the same. The returned all-width proof or native
counterexample is validated against that exact image. Finite samples and host
solvers cannot authorize a proved result.

The unchanged R7 `capture_owned` owns the process and its descendants, including
detached children. Its raw stdin, stdout, stderr, command, and ECHILD receipt are
retained on success and failure. The original outer cleanup wait is up to 22
seconds; it does not renew the work deadline. Total process and invocation costs
include cleanup, and time observed after the work deadline is explicit. An
expired deadline, unclosed subtree, failed process, changed custody, or invalid
proof yields top-level `status="unknown"`. Complete native output, when
available, remains nested in the result even if the overall deadline failed.
An unconfirmed subtree explicitly requires the coordinator's outer-owner proof.
There is no automatic retry or synthetic terminal receipt.

The invocation's `RESULT.json` has top-level `proved`, `refuted`, or `unknown`,
the full native result, the original owner record, source/package identities,
and measured costs. This is semantic goal evidence only. It does not establish
model quality, successful MCP execution, deployment benefit, adoption, rollback,
or NDU advantage.

## Explicit component controls

The script is published at
`tools/qualification_controls/test_hia_production_native_goal.py`, outside the
normal repository `tests/` suite because it needs a separate exact R7 source
input. Run it explicitly:

```sh
HIA_PRODUCTION_GOAL_SOURCE=/absolute/Hepta/tools/hia_production_native_goal.py \
HIA_PRODUCTION_TEST_RUNTIME=/absolute/exact-R7-runtime \
HIA_PRODUCTION_TEMPLATE_SOURCE=/absolute/exact-D411-Hepta/tools/generate_hia_native_filter.py \
HIA_PRODUCTION_COMPONENT_RECORDS=/absolute/new-control-records \
python3 -I -B /absolute/Hepta/tools/qualification_controls/test_hia_production_native_goal.py
```

The controls pin the full original R7 owner source and D411 generator source.
They cover complete ELF/stub/relocation/payload changes, duplicate or missing
module declarations, source/size/compiler identity changes, strict JSON and
Boolean-number refusals, complete physical tree/custody checks, actual RX byte
reads and writable mapping rejection, original deadline enforcement, and
same-image proof/counterexample result checks. Synthetic payload and result
fixtures are explicitly limited to these refusal controls. They are not
executed as a CNF solver and do not count as a proof.

Three controls execute the actual original R7 process owner: normal raw input
capture, an actual timeout, and a parent that exits while a detached descendant
remains. All require the appropriate original terminal ECHILD evidence and do
not convert the latter two cases into successful assessment.

The first control launch used a nonexistent local interpreter path and started
zero test children; that failure is retained in `CONTROL-V1.json`. The next run
completed all 16 tests and exposed a `scandir` iterator warning on the deliberate
symlink refusal. That raw result is retained in `CONTROL-V2.json`; the iterator
now closes through its context manager even when admission refuses the tree.
Final control records retain their own exact source pins and execution identity.
No component test claims actual installed-parent admission or same-package goal
execution before those separate real gates pass.
