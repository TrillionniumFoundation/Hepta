# Refresh and check current derived source

`tools/refresh_hia_derived.py` is the explicit maintenance entry for the current
Core source-CI authors, the separate current consumed-source authors, and the
complete current MCP author closure. It invokes
the existing authors and compares their actual bytes. Source identity updates
alone do not regenerate an expanded HIA program.

Run from a complete source checkout, using its declared hosted Python dependencies:

```sh
python -B tools/refresh_hia_derived.py --check --report /outside/checkout/check.json
python -B tools/refresh_hia_derived.py --write --report /outside/checkout/refresh.json
```

The optional report path must be new and outside the checkout. Existing paths,
including a hard link to a source file, are refused before replay. The parent
directory must already exist. `--check` returns zero only when the complete
replay succeeds and every replayed output is current. Stale output or an author
failure returns nonzero; the report retains the stage arguments, exit status and
complete stdout/stderr of every author that ran.

Before creating a temporary replay directory or invoking any author, the entry
reads the explicit `jsonschema==...` requirements from the actual
`.github/workflows/hia-core.yml` pip-install commands and compares them with
`importlib.metadata.version('jsonschema')` in the current Python environment.
Missing, non-exact or conflicting CI pins, a missing distribution, or a different
installed version are refused. Repeated identical pins are accepted. Use the
CI-pinned environment to regenerate the report; changing its recorded version
without rerunning the original author does not satisfy this check.

This first gate also starts the same Python executable with `-P` and without
the ambient `PYTHONPATH` that authors will replace. It imports jsonschema and
checks the actual version and absolute module location. A successful parent
lookup cannot hide a different dependency in the author interpreter. The
probe has a ten-second deadline and rejects nonzero exit, stderr, oversized,
partial or noncanonical responses.

A second gate runs after the private stage is created, before any author. It
uses the exact author environment and checks that dependency version and module
identity still match the first gate. The stage and each script-style author's
import directory must not contain a shadowing `jsonschema` module or package.
Failure leaves all original source files unchanged. This second check is
explicitly after temporary-directory creation; neither check runs an author.

## Original author order

The entry first checks its explicit `CORE_AUTHORS` tuple against the actual
source-CI loop in `.github/workflows/hia-core.yml`. A missing, added, reordered or
duplicated author requires an explicit update; it cannot silently escape this
entry. The current tuple has 102 authors. `agent_schema` runs immediately after the
catalog and rewrites all five current input, response, verify, payload and plan
schema sources. All 96 authors from commit `4674035adabe4377de6556ba0cd76153fc16a6b5`
retain their order. The incoming `core_backend_support_result` and
`core_value_result` authors run immediately after `program_admission_result`;
`core_call_result` follows `core_value_result`, before `artifact_publication`. The existing `core_admission_result` and
`program_admission_result` authors remain after `function_shape` in that order. This includes `json_source_positions`
immediately after `json_decode`, and `assembly_v2_frontend`,
`assembly_core_frontend`, and `assembly_renderer` after `core_json_frontend`
and before `selfhost`. These three existing authors rewrite their captured
bootstrap HIA sources. `core_admission_result` follows `function_shape` and
precedes `artifact_publication`, matching the original CI loop. Its existing
author rewrites the complete captured `core_admission_result.hepta`; copied or
empty bytes cannot stand in for replay. This number is descriptive, not a permanent ceiling.

| Order | Existing owner | Actual work |
| --- | --- | --- |
| 1 | `generate_hia_agent_native_contract.py` | Regenerate the canonical Agent catalog and default schema-check report. |
| 2 | The source CI's ordered `generate_hia_*` modules | Replay every listed author, including catalog-bound journal and slot-result sources. |
| 3 | The separate 22 `CURRENT_SOURCE_AUTHORS` modules | Regenerate the 27 tracked current builder, runtime-manifest and scalar-leaf sources using each original default writer. |
| 4 | `current_component_sources()`, `current_supplemental_sources()`, and the audit adapter author | Regenerate all 64 current MCP roles / 62 unique HIA sources, the HTTP supplement and the syscall adapter; apply the original shape/roundtrip check to every emitted HIA source. |
| 5 | `qualify_hia_mcp_author_closure.py --update-contract` | Bind the complete actual current author closure to its generated sources. |
| 6 | `generate_hia_language_registry.py` | Regenerate the shared language registry, prose and MCP projection. |
| 7 | `generate_hia_current_native_source_authority.py` | Replay the complete current native path projection through its original create-only publisher and exact read-only check in the private stage. |
| 8 | `generate_hia_selfhost_contract.py` | Regenerate the semantic support projection before its language-inventory consumer. |
| 9 | The original language inventory generator | Regenerate the source-facing language support inventory. |
| 10 | `generate_hia_direct_load_plan.py`, `generate_hia_release_build_entry.py`, `generate_hia_worker_install_entry.py`, `generate_hia_worker_config_bind.py`, each followed by `--check` | Regenerate and fully compare the eleven tracked direct-load, release/Worker entry and Worker configuration sources. |
| 11 | `generate_hia_worker_install_sources.py`, then its `--check` entry | Run the current binder and installed-entry authors for the three tracked installation sources, then compare every full output byte. |
| 12 | `generate_hia_current_release_inventory.py`, then its `--check` entry | Regenerate the complete current Core path projector using the selected private stage as its explicit root, then compare every output byte. |
| 13 | `generate_hia_selfhost_contract.py` | Regenerate the final selfhost source identity after all preceding outputs. |

The original 100 author stages remain an unchanged ordered subsequence: the 94
Core authors and six surrounding stages. The four current construction authors
add eight writer/check commands. The original current-installation writer and check
remain ordered immediately before the current Core inventory projector. The new function-shape and program-structure result authors
and the original support author's semantic prepass extend these 110 commands to
113 maintenance commands; removing exactly those three additions recovers every
original command byte in its original order. The current native authority replay
adds one further stage, for 114 total; removing that one stage recovers the
complete 113-command sequence from commit `310350b201595f5180b9ed7223beb370d9493b5d`.
The two incoming backend-support and value-result authors extend that sequence
to 116 maintenance commands. Removing exactly these two complete commands
recovers all 114 predecessor commands byte for byte and in order; the source
controls bind that original sequence independently. Both new HIA outputs are
regenerated by their original authors and enter the complete captured source
closure. The separate current Core inventory replay adds one further command,
for 117 total. Removing only that command restores the complete 116-command
sequence; removing the two incoming result authors as well restores the original
114-command sequence. This author replay does not establish native qualification.

The finite checked-shift coordinator adds one author after `fd_transfer`, for
99 Core authors and 118 maintenance commands. Removing only
`core:checked_shift_proof` recovers every byte of the complete preceding
117-command sequence (SHA256
`70be8ee95ef2d3f1212b51e5377358901953174de16977d563c1b9f15b7b5b45`).
The coordinator author, generated HIA, finite VM controls and documentation
enter the complete source inventory together with the current MCP readmission
sources and controls. These Python readmission entries are source inputs,
not additional HIA authors. Native execution and installed Worker qualification
remain separate gates.

The owned scalar wrapper author runs immediately after `machine_encoding`,
before `arm64_encoding`, for 100 Core authors and 119 maintenance commands.
Removing only `core:owned_scalar_wrappers` restores all 118 predecessor
commands byte for byte and in order (SHA256
`ad06a9324f57e6aedd7afc0722cb4182204e9c8b8549917d394539a74b17e63e`).
The three current controller entrypoints, their original source controls and
qualification document also enter the complete captured inventory. They are
source inputs; the single new HIA author is `owned_scalar_wrappers`.

The Core call result author follows `core_value_result`, before
`artifact_publication`, for 101 Core authors and 120 maintenance commands at
`b2abd9abc022385b6ca06d2a088aa2522a8d83a2`. Removing only
`core:core_call_result` from that stage restores all 119 predecessor commands
byte for byte and in order (SHA256
`9e18df20f7b3c35d8341d7387da03d758a0312310c7214a0aa79d4823424ca4b`).
The imported flow author remains an input of the call author, not a separate
replay command or separately registered HIA resource.

The existing continuation header author is now explicit in both source loops:
`continuation_build` runs immediately after `continuation`, before
`fd_transfer`. All five ABI producers, `core_lowering`, `core_emitter`,
`byte_wrapper`, `machine_object` and `execution_observation`, precede it.
It reads their actual ABI JSON and regenerates the complete tracked
`examples/hia_bootstrap/continuation_build.hepta`; updating only a support
digest cannot repair a stale unit count in that HIA program. This makes 102 Core
authors and 121 maintenance commands at `bfab4f1a168e96a8ad3c1333811eb326eb27fe51`.
Removing only
`core:continuation_build` restores the exact 120-command sequence at
`b2abd9abc022385b6ca06d2a088aa2522a8d83a2` (SHA256
`6474e289d93eb09223f3274f288f1d7734b0a79866d00197c06ccc8142efa80c`).
The existing older sequence hashes and count assertions remain unchanged;
historical controls project the explicitly added authors away before comparing
their original stage.

Source CI checks the complete Emitter dispatch and the continuation header
source contract early, through
`CoreEmitterSourceTests.test_complete_original_Emitter_AST_and_constructor_transport`
and `ContinuationBuildSourceTests`. This gate selects source controls only.
The mixed reference-VM `ContinuationBuildTests` and all existing native gates
remain separate. Registering and regenerating this author does not update
`tools/hia_continuation_native_build.py`'s pinned machine-command digest,
rewrite historical experiment results, or qualify an installed continuation.
Those claims require their original execution and admission routes. The
refresh entry still requires complete replay and final source-contract generation
before publication.

Each domain has its own exact CI declaration, checked independently before any
generation. The original hundred commands and original installation pair remain
ordered subsequences of this complete entry.
Catalog-bound sources are emitted after the catalog. The full MCP replay
runs after the legacy source loop because some current MCP authors compose these
earlier products. Registry and the current semantic support prepass precede language inventory.
The native path authority runs before the semantic support prepass. Its complete
path set must equal the native projection of the full current source registry;
source CI checks the tracked document through the original author's `--check`
entry. The maintenance replay validates and removes only the private staged
preimage, then invokes the original create-only publisher and complete readback.
The original checkout is still published only after all stages succeed. Symlink,
hardlink, invalid-document and concurrent-source refusals remain enforced.
The final selfhost identity remains last so it covers every final source byte.
The prepass invokes the same original support author; it does not substitute or
skip any author or custody check.

The current installation entry invokes the complete existing binder author and
the installed-entry policy and packer authors. Its closed output set is
`source_worker_install_bind.hepta`, `installed_worker_entry.hepta`, and
`installed_worker_entry_packer.hepta` under `examples/hia_bootstrap/`. The packer
still uses the original full assembly adapter, HIAWEP01 format, three call sites,
and 1 MiB limit. It assembles the adapter with the admitted GNU tools and never
executes the generated ELF. Its relative adapter path is accepted only from the
current source root. The context-dependent identity pair, continuation frontend,
capsule checks, manifest and installation recipes keep their explicit installation
authoring paths; this maintenance entry does not synthesize an installation context.

The construction output set comprises `direct_load_plan.hepta`,
`direct_call_packer.hepta`, and the policy, binder and packer triplets
`release_build_entry{,_bind,_packer}.hepta` and
`worker_install_entry{,_bind,_packer}.hepta`, followed by
`worker_config_bind.hepta`, `worker_config_json.hepta`, and
`worker_config_bind_packer.hepta`. The configuration writer reuses the existing
JSON author; it does not replace that author with a second JSON implementation.
Each is tracked Core source and
enters the same cold/source-view closure. The Worker author uses the current
explicit protocol `03`; all assembly adapters remain declared source inputs.
Primary `source_release_kit.hepta`, member/stage plan and compiler-manifest HIA
programs remain authored source. This entry captures them but does not invent
replacement generators for them. They are excluded from the generated-output
classification: a missing primary source is refused before author replay, and
rewriting a primary source in the private stage prevents publication.

The existing MCP closure excludes its own generated manifest and the final
selfhost support document from its input digest. The language inventory's
existing projection omits source identity. Those original definitions avoid
digest cycles; this entry does not invent a fixed-point shortcut or amend any
source digest without invoking its author.

## Current consumed-source author domain

The separate `CURRENT_SOURCE_AUTHORS` tuple adds 22 default writer commands
after all 102 Core authors and before the original MCP source replay. The
complete current maintenance sequence has 143 commands. Removing only the
22 `current-source:` commands restores every original 121-command argument
byte in the same order (SHA256
`46c4ce2d792b26ecd4a71966bba6f4165d5966ff8cb1f7dc4efe8ec3134bfaff`).
The complete 143-command sequence is separately checked (SHA256
`8b295f2b41410bbbdaa663da7667d890d1422930680c498a0342aea442b5480d`).
Historical assertions retain their original count/hash projections; current
construction and inventory relations include the complete new domain.

These outputs already have current consumers or source checks. This registration
closes a maintenance-call coverage gap. It does not establish that their retained
bytes were stale or that their native consumers have passed new qualification.
The 22 original author implementations and all historical compiler/image pins
remain unchanged.

| Default author suffix | Complete tracked outputs in `examples/hia_bootstrap/` |
| --- | --- |
| `source_build_bootstrap` | `source_build_bootstrap.hepta` |
| `runtime_manifest` | `runtime_digest.hepta`, `runtime_manifest.hepta` |
| `candidate_build` | `candidate_build.hepta` |
| `machine_build` | `backend_build.hepta`, `machine_build.hepta` |
| `filter_build` | `filter_build.hepta` |
| `scalar_leaf_native` | `scalar_leaf_native.hepta` |
| `scalar_leaf_immediates_native` | `scalar_leaf_immediates_native.hepta` |
| `agent_stdio_build` | `agent_stdio_build.hepta` |
| `agent_transaction_build` | `agent_transaction_build.hepta` |
| `publication_build` | `publication_build.hepta` |
| `installed_release_build` | `installed_release_build.hepta` |
| `controller_tools_build` | `controller_tools_build.hepta` |
| `core_json_build` | `core_json_build.hepta` |
| `core_pair_build` | `core_pair_bridge.hepta`, `core_pair_build.hepta` |
| `core_loan_module_build` | `core_loan_module_build.hepta` |
| `composite_build` | `composite_build.hepta` |
| `worker_build` | `worker_build.hepta` |
| `workspace_build` | `workspace_bridge.hepta`, `workspace_build.hepta` |
| `leaf_build` | `leaf_build.hepta` |
| `keyword_build` | `keyword_frame.hepta`, `keyword_packer_cli.hepta` |
| `store_cost_build` | `store_cost_build.hepta` |
| `source_envelope` | `source_envelope.hepta` |

The explicit CI `current_source_component` loop must contain the same complete,
unique ordered author tuple immediately after the original Core loop. Missing,
reordered, duplicate, redirected or misplaced declarations fail before source
capture or replay. The private maintenance stage keeps all prior command bytes
and the same original failure and publication behavior. The keyword writer runs
after the original keyword-module author; its input packer source is therefore
available before it is read. Scalar-leaf v1 precedes the immediate-aware v2 author,
and the shared bootstrap/runtime helpers precede their dependent builder authors.

All 22 author files are required captured inputs. All 27 output paths are explicit
captured generated sources, even when the bootstrap inventory omits them. Before
publication, each declared output must be nonempty and physically rewritten in
the private stage; retaining the same stale file or omitting one member of a
multiple-output author is refused. Equal output bytes are valid only after that
observed replay. Existing non-generated-input and undeclared-output checks still
apply to the entire stage. An author failure stops the chain and preserves its
original return code and captured streams; no later stage or publication occurs.

The new registration controls use source/file fixtures and mocked subprocess
returns. They do not invoke these 22 real writers or qualify their native
consumers. The default-writer call graph is host source construction, validation
and rendering; ambient native manifest selectors remain refused by the
maintenance entry. The complete original maintenance chain still starts hosted
Python children and includes GNU tools in its existing MCP author path. It must
not be described as a zero-process or wholly self-hosted qualification.

## Read-only checking and bounded publication

Input files are captured through the existing no-follow, nonblocking, bounded
regular-file reader. Captured bytes and filesystem identities are checked again
after replay. The private replay copy contains detached ordinary files, never
hard links to the source checkout.

Before any temporary-directory probe or creation, the entry resolves and
validates the selected `TMPDIR`, `TEMP`, `TMP`, or `/tmp` parent. It must be
outside the source checkout. The parent and replay paths must not contain the
platform's path-list separator, so a captured directory cannot become multiple
Python import roots. Existing authors receive that same admitted parent and
import project modules from the captured stage.
A source refresh refuses ambient `HEPTA_HIA_*_MANIFEST` selections: it does not
select a native execution profile.

Only the declared derived documents, the two existing composite-error modules,
the syscall adapter and captured bootstrap `.hepta` outputs may be published.
An author that changes implementation source or adds an undeclared output is
rejected. A copied generated file is not evidence of replay: the entry requires
the original author to rewrite that file in the private copy, and requires every
declared derived document/adapter to be rewritten.
All three declared tracked installation inputs must also be nonempty and
rewritten in the private copy, even when their resulting bytes equal the
captured bytes. Keeping a stale tracked binder untouched cannot count as replay.
Every captured construction output must likewise be nonempty and physically
rewritten in the private stage. The construction and installation checks compare
complete output bytes without changing tracked files. The final source contract
is generated only after all eight construction commands, both installation
commands and the current Core inventory replay succeed; a failed check prevents
publication of all staged outputs. The inventory step calls the original author
and its read-only check with the complete selected stage as the explicit root.
Its declared HIA projector must be nonempty and physically rewritten, including
when the emitted bytes equal the captured bytes. The CI inventory check is
independently required before capture; a missing, duplicated or different-root
check is refused.

`docs/CURRENT.md` is a required captured input as well as an output of the
original registry author. Only its one compiler-capacity section is generated.
The entry requires the original start/end markers in order and preserves all
bytes before and after that section, including historical observations. A
missing document, duplicated marker, changed manual text or concurrent inode
replacement is refused; `--check` cannot create or repair the input document.

`--check` never writes, removes or replaces source files. Missing generated
files remain missing, and stale bytes remain stale. It reports the differences
after successful replay and rechecks all captured source identities.

`--write` publishes only changed generated bytes after the entire author chain
has completed. Each destination is checked immediately before replacement; all
source bytes and identities are checked again afterward. A concurrent edit is
preserved and causes failure. Publication uses per-file replacement, so it is
not a multi-file atomic transaction; a late failure can leave an earlier
generated output written and still reports failure.

## Extending the declared domain

When adding a new ordinary author, explicitly add it to the existing source-CI
loop and `CORE_AUTHORS` in the same order. Add its source and outputs to the
selfhost source closure as required. New non-HIA derived outputs also need an
explicit classification in this entry. The author-domain check detects drift
before generation begins.

Current tracked installation authors use the separate `INSTALLATION_AUTHORS`
declaration and matching CI writer/check loop. Add their complete tracked output
set to `INSTALLATION_OUTPUTS`. The original Core-author tuple and its hundred
commands stay intact; the report records their count and the additional
installation command/output counts separately.

The fixed release-owner construction sources use `CONSTRUCTION_AUTHORS`, its
matching CI `construction_component` writer/check loop, and the complete
`CONSTRUCTION_OUTPUTS` set. Its counts are reported separately. Removing a
constructor, reordering it, duplicating it or dropping its check fails before
capture or author invocation. Add new constructor inputs to the same selfhost
source closure rather than relying on ambient files.

Current consumed-source authors use the separate `CURRENT_SOURCE_AUTHORS`
tuple and matching `current_source_component` loop. Keep their complete output
set in `CURRENT_SOURCE_OUTPUTS`; their author paths are required independently
through `CURRENT_SOURCE_INPUTS`. Preserve the previous complete maintenance
sequence as an ordered subsequence, and update both the independent new-domain
controls and the current full-stage relations. Project only the new labels out
of historical fixed-sequence assertions; do not change those historical hashes
or omit the new labels from current coverage checks.

This entry covers the current source CI and current MCP closure. Historical or
experimental authors outside those domains keep their separate explicit
qualification routes. Cross-repository Runtime projections must still be
checked against their selected Runtime checkout; the default catalog report
here remains reproducible without a Runtime checkout.

The canonical catalog report records only its 380 local schema checks. Optional
`--runtime-checkout` replay retains all three pinned Runtime checker cases in
stdout and, with `--runtime-report /outside/checkout/replay.json`, in a separate
new report. It cannot change the canonical files or overwrite an existing report.
A Runtime checker refusal still fails the command; the external report is written
only after all three checks succeed. Source CI preserves that invocation evidence
as a separate artifact.

The entry needs the original hosted author dependencies, including jsonschema
and the GNU assembler/object tools used by the existing MCP adapter author.
It does not install tools, execute target images, run Lean, extend any budget or
grant source admission, native execution, installation, recovery or release
qualification. All such qualification fields in its report remain false.

