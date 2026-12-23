# Selected native HIA discovery handler

This component moves the current `hia_describe` decision and complete result
construction into `examples/hia_bootstrap/agent_describe.hepta`. Selection is
explicit. Unselected Workers keep their original service path. This component
does not constitute a complete native Worker, a NativeRelease collection, a
FrozenOwner upgrade qualification, or a replacement for the remaining eleven
public handlers.

## Ownership and continuation

The HIA image receives immutable snapshots of the admitted arguments and current
service facts. Its first entry checks the current catalog identity, cursor and
backend selection, then requests the exact supplied language string or the
original v8 default. Unknown strings reach the same existing `opcode_catalog`
operation and preserve its original `E_HIA_OPCODE` refusal before a profile write.
The result entry still accepts only the current nine admitted language profiles.

The bridge performs exactly the named existing foreign operations
`opcode_catalog(language_schema)` and `AgentStore.profile(language_schema, value)`.
These operations remain Python and SQLite responsibilities. The second entry
binds the issued language profile to its artifact, selects the requested resource
section and profile-dependent extensions, and emits the complete canonical result
bytes, including the original observation key. No Python result-selection branch
or resource-order construction is used when this owner is selected.

The original Worker request owner, report/wire owner and native journal remain
required. Request reservation, conflict and restart replay stay in that original
journal. A replay need not enter the describe image again. Storage, schemas,
resource creation, clock/cost observations, process ownership, installed image
admission and final foreign-object transport retain their existing owners.

The bridge retains the same service, Store, SQLite connection, captured argument
bytes, profile/resource objects and fact bytes across both entries and the named
foreign operation. Changed custody refuses without a hosted-handler fallback.
It checks the full-width return, complete canonical JSON and input/output/scratch
extent canaries. These are bounded implementation controls, not a proof that
arbitrary external machine code or pointers are safe.

## Explicit administrator selection

The single-image selector is `HEPTA_HIA_AGENT_DESCRIBE_MANIFEST`; its manifest
schema is `hepta.hia.agent-describe-native.v1`. The selected service also requires
the native request, report and journal selectors. The base v1 helper bundle must
contain its native request and journal dependencies before importing a factory or
mapping the describe image. The enclosing original v2 Worker bundle supplies and
pins the report policy and wire companion. Ambient selector shortcuts remain
refused by the ordinary Worker.

Build the image through the existing complete-source cold admission and native
compiler, without activating any service:

~~~sh
python -B tools/build_hia_agent_describe.py \
  --compiler /absolute/qualified/compiler.bin \
  --cold-report /absolute/matching/cold.json \
  --output /absolute/new/describe-build
~~~

The output uses the existing helper manifest and compile receipts. Compose its
manifest with the matching request and journal manifests in the original v1
helper bundle and use `tools.build_hia_worker_report.bind_worker_bundle` to bind
that bundle to the original report/wire owner. The original Worker
`--native-helpers-manifest` and `--expected-native-helpers-sha256` options select
the result. No catalog tool, Runtime default profile or release policy changes.

## Checks and scope

Source controls compare the actual checked HIA program in the independent Core
VM with the retained service body for all six sections, all nine language
selections, profile-specific resources and original cursor/backend errors.
Additional controls cover catalog and issued-profile binding, malformed phases,
duplicate JSON keys, full-width return values, extent canaries, changed foreign
custody and explicit refusal instead of fallback.

The separate native suite requires a completed cold report matching the entire
current source closure. It builds fresh describe/request/journal/report/wire
images and exercises actual Worker stdin/stdout with the retained describe body,
host journal and report owner forbidden. It records complete input/output bytes
at each describe entry, checks every section, process restart and exact replay,
changed-key conflict, original errors and admission before state effects:

~~~sh
HEPTA_HIA_AGENT_DESCRIBE_COLD_REPORT=/absolute/matching/cold.json \
HEPTA_HIA_AGENT_DESCRIBE_EVIDENCE=/absolute/new/describe-evidence \
python -B tools/run_hia_unittest_gate.py \
  tests.test_hia_agent_describe_worker_native.AgentDescribeNativeTests
~~~

A generated support declaration or a source/VM pass is not a native execution
receipt. Qualification belongs only to the exact public source, matching cold
build, actual native suite, and preserved original observations that ran.
