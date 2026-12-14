# Fixed-source resource-v2 public qualification method

## Current status

This is an external, disabled method checkpoint for Hepta candidate
`96c2c0279c2390e3c3d67d52ac36b7d648a289d6`, tree
`839cfc87b7d5bbc8f28bfb975df7167ac28e6626`. It is not a claim about current main.
The method, plan and Source controls are outside the product checkout. They
change no product file, resource ABI, public-builder guard or generated HIA
source. Both the method's `EXECUTION_ENABLED` and the plan's `execution_enabled`
are false. All future execution fields are null.

The complete fixed product has 3,377 files / 91,439,731 bytes. The exact map is
Git blob `11742e6fabe09e783180b2aea02b45e4c47c326a` (933,808 bytes, SHA256
`8c96074c0874864f5e2d15998989aed2803495acdc813b14a9d244ed65910dae`).
The method checks all file contents, modes and the absence of unlisted files;
an optional Git administrative directory is excluded. This is an exact content
binding. The externally reviewed commit/tree is recorded honestly; the method
does not fabricate a Git HEAD for a source export.

Root has published this combined source with parents 9d87 and 1f42. Relative to
the earlier 9d87 checkpoint, only the ARM64 proof implementation, its test and
the support contract changed; the other 3,374 files are identical. The complete
content tree was independently rebuilt with Git's actual NUL-separated format.
No cold result, image, object or target outcome is inferred from publication.

## Source validation actually performed

The final method and control file pass Python AST parsing. Ten targeted Source
controls actually ran once under Python 3.12.16 against the exact combined
source export: ten unique successes, no failures, errors, skips, expected
failures or unexpected successes. The outer observation was 1.442 seconds.
The Source admission limit remained 120 seconds, with a 123-second outer
subprocess timeout. Seven controls cover the evidence corrections below; the
other three recheck the actual full source map, registered authority and public
builder guard structure. All 27 methods are defined, but only these ten ran.

The test process installed an audit hook before importing the method. Actual
named-library loads, mmap events, current-process ctypes handles and child
process events were all zero. Its owner and adapter receipts are deliberately
synthetic control data, not evidence of native execution or ECHILD. Real file
custody checks use private temporary plain-text fixtures. The actual product
map and registered public source authority were read and checked. This run used
a fully verified tracked-content export of 96c2, not a fabricated Git checkout
identity. The method, controls, plan and source-map bytes were equal before and
after the run. The complete product map remained identical.

The earlier 20/20 Source result remains tied to the old 9d87 method: 3.758
seconds in unittest and 3.989 seconds in the outer observation. Its complete
checkpoint is Git blob `79ea02a0acd83a50c1b29b89d81f8a1740016f08`. It covered
disabled gates, source/budget substitution, R/W/W layout, typed results,
NO_SPACE/INVALID, output comparison, owner cleanup, canaries, file custody,
request joins and exclusive evidence. That result is not transferred to the
new method or product, and the old full suite was not rerun.

Backend review `d02a4547586546d08545ef04c475208545b494c0` identified two
method-evidence defects after that run. They are preserved in the history:

- Final JSON writing and stdout flushing could occur after the last deadline
  check. Both phases now check the same deadline before writing, after writing
  and after flushing. Controlled clock advances during the final write and
  flush both cause HOLD; the already written original bytes remain retained.
  A compile-failure record also prevents a later owned invocation from using
  a result file left by a late compile phase.
- The compilation reader checked the emitted prefix but did not authenticate
  the complete output buffer. It now requires exactly 1,048,576 output bytes
  and the same full-buffer SHA256 in the actual file, receipt and original
  stdout. Plain-text synthetic fixtures show that truncating the unused tail,
  changing that tail, or changing only the stdout digest is rejected.

These are Source checks of the method's verifier and acceptance timing. They
do not establish that either future native phase will finish or pass.

## Phase A: fresh cold, four owners, public compile and link

`--phase compile` requires an independently reviewed plan SHA, a new private
task directory outside the fixed product, and the complete source map. The
future interpreter is separately constrained to the recorded Python 3.14.4
executable (7,477,160 bytes, SHA256
`52e0a13e60a981d8c4b6478be2ba5176f69da07948a056bf49cf6f077e30cb41`)
with jsonschema 4.26.0. The current Source run used Python 3.12.16 and is not
substituted for this future environment. Interpreter bytes and dependency
version are re-observed; Python's standard library, dependency implementation,
kernel and hardware remain part of the trusted environment.

The method has not been adapted to a GitHub-hosted interpreter. A later
transport workflow must satisfy these exact tool pins or receive a separately
reviewed, observed tool-identity update. Installing the same version number
does not by itself satisfy the executable SHA256 check. This delivery does
not relax that check or enable either execution gate.

The phase calls the original `cold_replay` once in a fresh source-only export,
under its unchanged 180-second qualification and 3-second cleanup owner.
It requires the original 11 cold checks, complete current source authority,
bounded successful owner, ECHILD, original nested report and all three original
full-input B1/B2/B3 generation receipts and bodies. It then calls the real
`admit_cold_build`; no prior binary or result supplies this admission.

An independently owned 180+3 build child then uses `build` from
`tools/build_hia_json_preflight.py` for exactly these owners:

| Role | Candidate | Manifest schema |
| --- | --- | --- |
| Graph | `core-module-graph` | `hepta.hia.core-module-graph-native.v1` |
| Object | `resource-module-object-v2` | `hepta.hia.resource-module-object-native.v2` |
| Frontend | `resource-module-frontend-v2` | `hepta.hia.resource-module-frontend-native.v2` |
| Linker | `resource-module-linker-v2` | `hepta.hia.resource-module-linker-native.v2` |

Each original `compile_stage` keeps its 20-second child limit. The method
retains and joins the source input, request, complete output buffer, produced
image, stdout/stderr, compile receipt, manifest and public build record.
All four compiler identities must equal this same fresh B3.

The exact full-f0 workspace is obtained from the frozen public fixture: all
125 original functions, 1,470 blocks and 8,136 operations, original effects14,
the original R/W/W parameter order, u32 result and sole checked self-tail call.
The actual `build_resource_workspace` performs its initial `current_sources`
check and three later rechecks, all four native selections and compiler/source
comparisons. No guard is replaced. A delegating observer counts actual selected
graph, frontend, object and linker entries; forbidden host assembly/packet
fallbacks raise. The observer restores the original pointers after its scope.

The parent independently reads the complete retained workspace, admitted private
Core, original-to-linked name map, packet JSON, packet, assembly, object, linked
payload, ELF and descriptor. Only function names and call targets are reversed
through the actual graph map before comparing every original function body,
type and effect. No scalar-export qualification is inferred from private Core.

The successful phase status is
`PUBLIC_COMPILE_AND_LINK_PASS_TARGET_UNEXECUTED`. It does not call Phase B.
A 420-second method admission clock rejects late phase acceptance; it is not
a new process-wide watchdog or a replacement for either original 180+3 owner.
The future external launcher/transport supervision still needs Root's review.

## Phase B: two separate owned R/W/W cases

`--phase owned` is a separate invocation. It requires the exact reviewed
`compile-result.json` SHA, absence of any compile-failure record, and unchanged
plan, method, source, cold, four owners and build. An exclusive `owned-start.json` prevents reuse after an unknown,
failed or partial attempt. The existing v2 owned adapter is not modified.

The frozen adapter loads at most a 1 MiB image. The linker's larger payload
envelope does not extend this load limit. If the actual target image exceeds
1 MiB, the method records HOLD before target entry.

| Case | Original input R | Output W | Workspace W | Actual reference |
| --- | ---: | ---: | ---: | --- |
| bytesum | 1,116 | 1,047,460 | 1,048,576 | Same fresh B3 compiling the exact bytesum input with the original 20-second child |
| Full selfhost | 466,227 | 582,349 | 1,048,576 | This fresh cold's exact B3 body, tied to its original full-input generation receipt |

Each row totals 2,097,152 payload bytes, with every region at most 1,048,576.
The order is input, output, workspace. Nonempty small input also consumes the
aggregate bound; it cannot be paired with two full 1 MiB mutable payloads.
Canaries are tracked separately by the unchanged adapter.

Each target invocation uses the original `run_owned` qualification limit of
2 seconds and cleanup limit of 3 seconds. The owner's client adds transport
waiting and may wait again for cleanup after an exception; total wall time is
not claimed to be exactly 5 seconds. The 2-second target limit includes the
adapter's complete Core/file/descriptor admission. No performance result for
full f0 under that limit is presumed.

The parent does not map backing files. It reads them only after the actual
owner confirms deadline compliance, zero result, complete cleanup and ECHILD.
It checks all three original create records, inode identities, full canaries,
read-only input equality, actual child report hashes and result type. It checks
the entire emitted output prefix against the independent same-source reference
and the untouched A5 suffix. Its post-readback admission clock is 30 seconds.

RAX status0, owner exit0 or a zero high half in the result slot is insufficient.
f0 returns the positive output length as logical u32; NO_SPACE is 4,294,967,294,
and INVALID is 4,294,967,295. Actual NO_SPACE is a capacity HOLD even when the
adapter expected it and exited0. No buffer, deadline, capacity or input is
changed and retried. A failing small case stops the batch; the full case then
remains NOT_RUN. Small success never substitutes for the full466,227-byte case.

Even two passing cases would establish only these finite same-source
observations. They would not establish all-input equivalence, a three-generation
v2 bootstrap, installed service/MCP qualification, arbitrary recursion, public
boolean callers or absolute memory safety.

## Failure and evidence retention

The new task preserves, without overwriting:

- `cold.json`, the complete original `cold.cold` export/request/report/owner/
  compiler-generation files and original stdout/stderr;
- `build-request.json`, `build.owner.json` and its request/supervisor streams,
  `build.stdout`, `build.stderr`, and `build.owner-return.json`;
- `owners/build-{graph,object,frontend,linker}` with the actual public build
  records, source input/request/output/receipt and complete original streams;
- `public-f0` with complete public builder products and descriptor;
- both oracle chains and `original-f0-provenance.json`;
- each fixed owned request, original owner/streams, child-created region files
  and creation records, and successful parent readbacks;
- source maps before and after acceptance, runtime identities and method/plan
  hashes, plus exclusive `compile-failure.json` or `owned-failure.json` on error.

Parent phase names do not replace a child's original traceback or compiler
receipt. Missing/unknown cleanup prevents mutable-file observation and cannot
be promoted by the presence of a result file. Partial files remain in place.
Late results do not change a previously refused outcome. Neither phase retries
itself, cancels unrelated tasks, mutates source/installation, activates MCP or
uploads evidence automatically.

Actual future receipts may contain private paths, process identities and other
host metadata. They remain private. A later public evidence projection must
preserve their original sizes/hashes and explicitly redact those fields; the
current source-only capsule contains no native image bodies or private h task
identities. The old interrupted experimental route and its original failure
remain historical evidence and are not invoked here.

## Files and review boundary

The four deliverables are the method, disabled fixed plan, Source controls and
this description. The strict four-addition patch applies to an empty external
method directory, not to the product tree. The complete source map is a
separately pinned immutable input, not a newly invented or generated map.

The former 49,674-byte checkpoint and subsequent static/Source corrections are
retained as author history. Before any later action, Root must review the final
method and the separate transport/activation plan. No native action is
authorized or performed by this source-only delivery.

## Exact CLI contract

The following are the existing argument shapes, not commands run by this
delivery. `PYTHON`, `SOURCE`, `TASK`, `METHOD`, `PLAN` and `MAP` are absolute,
reviewed paths supplied by the future launcher. `TASK` must be a new private
directory outside `SOURCE`. The plan SHA binds its complete original bytes.

```sh
"$PYTHON" -I -B "$METHOD" --phase compile \
  --source "$SOURCE" --task "$TASK" --plan "$PLAN" \
  --plan-sha256 "$PLAN_SHA256" --source-map "$MAP"

"$PYTHON" -I -B "$METHOD" --phase owned \
  --source "$SOURCE" --task "$TASK" --plan "$PLAN" \
  --plan-sha256 "$PLAN_SHA256" --source-map "$MAP" \
  --compile-result-sha256 "$ACTUAL_REVIEWED_COMPILE_RESULT_SHA256"
```

The second invocation is a distinct reviewed phase. The first does not call it.
`--phase build-child` is internal to the original owned build process and takes
only the exact parent request path and SHA256; it is not a public shortcut.
The source-only command actually used for the targeted controls was:

```sh
python3 -I -B test_resource_v2_public_source.py \
  --source <verified-96c2-content-export> --selection rebind
```
