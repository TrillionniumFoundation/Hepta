# Current HIA interfaces and release acceptance

The selected default build path is the Linux x86-64 HIA native command and
Worker distribution. The ordinary PEP 517 wheel and editable hooks select that
path when `hia.reference-wheel` is omitted or is explicitly `false`.
The Python import API belongs to the explicitly selected reference profile.

These interfaces belong to the proposed native source composition. The separate
extended profile retains its hosted source contract and reference owners.

This page describes the current interfaces and the evidence required to accept
a release. It is not a successful-run receipt. A changed checkout requires its
own matching construction, installation and execution records.

## Current source composition

This document describes the proposed composition of native candidate
`b3ab7392cb1e4c833d94deca45d2e58bf9147f16`, main
`1f42d962952a9ab76ac9d09be453d074e587b7fb`, and separately reviewed successors.
It is not a receipt for a newly qualified merged release.

The fixed catalog record, complete source authorities, installed resources,
normal generation and independently frozen native/extended trees still require
their own qualification. The extended distribution retains its hosted seed and
source-contract domain. A native-only authority has no Python seed and cannot
supply classic cold replay. Neither distribution can borrow the other's report.
See [installed Agent profiles](HIA_AGENT_INSTALLED_CONTRACT_PROFILES.md).

| Exact source | Completed bounded observation | Limit |
| --- | --- | --- |
| Hepta `208aaa493ddcb8f29aa8d2e64afe989eec9fd631` | 55 linked-function, proof, retained object/Agent and resource checks, zero skips | Single AArch64 ELF function relation; no target execution or whole ELF proof |
| Hepta `a6f51265b222ef9491b5ef9b222d742d8ead0b91` | 87 source checks; its own 368 component calls and all 17 component conditions pass | Whole consumer and merged product require separate results |
| Runtime `92241bbc2b2f18a6c246d4c80fc85857d7fa16cc` | Four targeted modes: 152, 142, 152 and 142 passes | 588 mode executions; not 588 distinct tests, all repository tests or actual Worker qualification |

[B07 originals](https://github.com/TrillionniumFoundation/Hepta/tree/89d33d39a78383531f1b71c23b8fa02dc31d861c/docs/audit/evidence/arm64-linked-function-208aaa49),
[A12-r2 originals](https://github.com/TrillionniumFoundation/Hepta/tree/bfac97c938198214162c07be62c1a1393e36268f/docs/audit/evidence/current-profile-owner-a12-r2-20261214-38b4)
and [Runtime originals](https://github.com/TrillionniumFoundation/hepta-runtime/tree/956aaaaa91a3a80138197ea31a6662033b9f3a91/docs/audit/evidence/runtime-preflight-fixture-9224-20261214-38b4)
remain bound to those exact sources.

The successor B9 source gate reached its original 900-second deadline before all
91 required tests completed. The four ordinary-entry tests passed, but the full
source gate did not. Its later ordinary qualification was not started. These
partial outcomes do not close either consumer or whole-product acceptance.

## Selected source and artifacts

Identify a source checkout from its actual Git commit and complete file
inventory. The [selfhost contract](HIA_SELFHOST_CORE_SUPPORT.json) binds the
registered source bytes; [language coverage](HIA_SELFHOST_LANGUAGE_COVERAGE.json)
describes the admitted language domain. Regenerate derived source identities
before committing the source that will be qualified.

```sh
git rev-parse HEAD
git status --porcelain
```

A release is identified by its complete package digest, matching compiler and
cold report, source manifest, and installed executable hashes. A
`SOURCE_COMMIT` value supplies provenance alongside those byte identities.
A directory name, branch name, historical report or an earlier binary does
not select a different source generation.

The default standalone package uses the
[HIASET01 release collection](HIA_NATIVE_RELEASE_COLLECTION.md). Its matching
`hia-release-set` program admits, installs and verifies the complete
collection. The retained HIAREL01 component contracts remain explicit legacy
formats; use the installer for the actual package format.

## Source format and actual entry points

HIA source files use lowercase `.hepta`; paired structured projections use
`.core.hepta`. Assembly retains `hia-asm.v1`, structured Core retains its
explicit schema, and the `hia` command and `hepta.hia.*` wire names retain
their identities. See the [source naming contract](HIA_SOURCE_SUFFIX.md).

| Interface | Selected path and contract |
| --- | --- |
| Ordinary wheel or editable build | [PEP 517 backend](../tools/hia_wheel_backend.py) and [native distribution builder](../tools/build_hia_native_distribution.py); HIA constructs the complete native wheel |
| Installed command | The package's native `hia` dispatcher and its pinned companion programs; `hia capabilities` describes the command surface |
| Worker installation and operation | The [native Worker installation entry](HIA_WORKER_INSTALL_ENTRY.md), actual installation manifest, and current-generation ownership checks |
| MCP service | The [native MCP service](HIA_NATIVE_MCP_SERVICE.md) and its source-bound service manifest; the selected service profile advertises its actual catalog |
| Python import API and historical Python installation QA | The explicit `hia.reference-wheel=true` reference package; see the [distribution guide](HIA_NATIVE_PYTHON_DISTRIBUTION.md) |
| Development-source archive | The checked `build_sdist` interface, including the authoring sources, fixed fixtures and independent references required to rebuild and qualify the product |

The default native wheel does not install the former `import hepta` API.
The Python CLI bridge and Python provider modules remain reference and
development interfaces. `setup.py` is retained machinery for those builds;
ordinary package installation uses the PEP 517 backend selected by
`pyproject.toml`.

Python build frontends, development authors and independent Python or Rust
oracles can be present in the source repository without becoming installed
native runtime dependencies. External tools used by an admitted operation,
including the documented Clang compilation path, retain that operation's
explicit requirements.

## Build and installation

The [README](../README.md) gives the native construction and collection
installation commands. The [distribution guide](HIA_NATIVE_PYTHON_DISTRIBUTION.md)
gives the public pip interface and the actual default-call qualification gate.
The [native command wheel contract](HIA_NATIVE_COMMAND_WHEEL_COLLECTION.md)
describes its collection admission and native ZIP construction.

Use a frozen source checkout and new output directories on an executable local
filesystem. Source, compiler, cold report and release bytes must belong to the
same admitted generation. Bootstrap assets carry their own source manifest;
their earlier evidence does not qualify later edits.

Installing or verifying package files does not activate a Worker or change a
running service. Worker routing, durable state, generation transitions and
outstanding references have their own admission and terminal checks.

## Final acceptance and cleanup

One frozen source must satisfy every applicable complete gate. Original test
identities, input domains, refusal controls, process-cleanup conditions and
budgets remain in force.

| Scope | Required evidence |
| --- | --- |
| Source and generation | Complete registered inputs and modes, reproducible generated sources, the full applicable source tests and exact historical-source controls |
| Matching cold construction | The complete declared cold campaign, independent references, original and modified-source fixed points, process termination and retained raw-data readback |
| Ordinary native release | Matching post-cold source construction, complete release collection, independent byte readback and actual installation |
| Default Python package interface | Both actual public `build_wheel` calls, with settings omitted and explicitly false; full native wheel verification, real pip installation and the seven CLI comparison cases |
| Worker and MCP behavior | The matching installed Worker and service manifests, complete applicable protocol and business cases, actual terminal outcomes, ownership and durable replay |
| Installed source rebuild and adoption | Rebuild from the installed source, final running-image readback, required state migration and rollback controls, and confirmed retirement of old active references |

The default package gate writes `OUTPUT/result.json`. Its two cases retain
their actual cold inputs, native build and wheel reports, ordinary installation
records and pip/CLI observations. See the
[gate and output layout](HIA_NATIVE_PYTHON_DISTRIBUTION.md#complete-default-call-and-installation-gate).
A successful package gate has the scope stated in that report; the matching
Worker, MCP, rebuild and adoption records must also be read.

An independent data reader establishes which actual bytes and observations
were consumed. The execution outcomes and complete declared domain establish
whether a qualification passed. A source-only control, a component result or
a byte fixed point cannot replace a missing installed-product observation.
Independent references retain their own source and input identities; newly
collected baselines are separate versions, not reconstructed historical hashes.

The compiler and machine validators have explicit bounded profiles. Acceptance
of the declared product does not assert that every language extension, target
ISA or external execution environment has been proved sound. Refer to the
[compiler contract](HIA_SELF_HOSTING_CORE.md) and
[independent machine validation](HIA_SAFE_CORE_MACHINE_VALIDATION.md)
for those domains.

<a name="repository-ownership-and-cleanup"></a>

### Repository cleanup

Keep the selected implementation, active build and package inputs, component
contracts, language examples, effective tests, fixed oracle data and the exact
source-history authorities consumed by those tests. Numbered HIA units can
compose one current program; their filenames alone do not make them obsolete.

Remove a process artifact only after checking the current source registration,
package manifests and actual code, configuration and documentation references.
A directory called `evidence`, `experiments` or `review-evidence` can contain
an active dependency. Generated runs and private build workspaces stay outside
the product tree. Old runtime installations and live references are retired
through their verified lifecycle; deleting repository branches does not
perform that transition.

<a name="latest-completed-source-bound-evidence"></a>
<a name="latest-completed-source-bound-observations"></a>
<a name="preserved-lifetime-traceback-and-resource-failures"></a>
<a name="latest-r25-source-validation-and-corrective-successor"></a>

## Historical source-bound evidence

Earlier outcomes remain attached to their exact source and artifacts. The
pre-consolidation status narrative, including its successes, failures and
incomplete runs, is preserved in Git:

```sh
git show 348e41c7f5912d33afd4354493e68646ab8fc215:docs/CURRENT.md
```

That historical document does not identify the current release. Fixed
fixtures and referenced oracle archives remain in the current source where
their consumers require them. Complete release acceptance is determined from
the matching records described above.

The main branch's December 13 status narrative and all older observations are
retained in the immutable [main source snapshot](https://github.com/TrillionniumFoundation/Hepta/blob/1f42d962952a9ab76ac9d09be453d074e587b7fb/docs/CURRENT.md).
They do not qualify this source composition.
