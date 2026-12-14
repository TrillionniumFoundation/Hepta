# Installed Agent contract profiles

This transitional source defines two distributions that require separate qualification. The profile is a build and installation input. It is never a tool argument, Worker option, per-request environment setting, or inference from a submitted source format.

| Installed profile | Exact tool catalog SHA-256 | Intended wire boundary |
| --- | --- | --- |
| `agent-extended-v1` | `ecbaecaa9cf622ce7a0c3513a8da9861998176f55c9c45a6bb82b7ff9c22cf29` | Existing main Typed core-workspace, scalar-leaf and finite ARM interfaces |
| `native-c703-v1` | `5fa3f5dd168df0eb4c3017df5326d916da0983ccc70c9ad2f4d862bb9913ca68` | Existing c703 typed-workspace v3/v6 and native checker interfaces |

The normal catalog generator is `tools/generate_hia_agent_native_contract.py`. Its closed `--contract-profile` argument defaults to `agent-extended-v1`. The integration branch's canonical generated resources and its regeneration CI explicitly pass `--contract-profile native-c703-v1`; the extended distribution is generated and qualified in a separate source capture. Native-default release preparation must select `native-c703-v1` before any source capture. It runs the corresponding original schema generator and its controls, checks the complete output catalog against the profile's fixed SHA-256, then writes `docs/HIA_AGENT_NATIVE_CONTRACT_PROFILE.json`. Optional `--runtime-checkout` retains the original reviewed checker controls. No generated catalog or schema-check result is hand edited.

The generated profile is a UTF-8 object with exactly `schema`, `profile`, and `catalog_sha256`. The schema is `hepta.hia.agent.installed-contract-profile.v1`. Serialization sorts keys, uses compact separators, preserves Unicode, and ends in one LF. No alternate spelling, unknown profile, duplicate field, missing record, mismatched catalog, or noncanonical record is accepted.

`hepta.hia_agent_contract_profile.installed_contract()` returns the frozen `InstalledContract` value with `profile`, `profile_bytes`, `catalog_bytes`, and `catalog_sha256`. `installed_contract_profile()` returns the closed profile name. `EXTENDED` and `NATIVE_C703` expose the two exact names. Neither reader accepts a profile argument. The first read captures actual package-owned resources; later reads refuse any change. A missing record is a build/installation error, not a default or a fallback. Resolution reuses the existing source-anchor/installed-package resource rule; it is not a new directory-ownership verifier. It does not search cwd, HOME, or another checkout to replace a missing installed resource. Reads are bounded to 1,024 profile bytes and the exact catalog size before hashing. On POSIX, each read invokes `loaded_source_identity` for the reader and the admission I/O module used by the source-binding resolver; the loaded-source support module is included automatically. That API imports a missing sibling and then requires its actual top-level registration and matching executing code, rather than hashing an unexecuted file. On non-POSIX systems the extended profile retains the ordinary hosted source/resource boundary and makes no loaded-code proof claim; the native profile is refused. The release closure must include these modules and both data resources. This narrow check is not a claim that every Worker module's executing code was measured.

Build order is mandatory: choose and normally generate the profile/catalog first; then generate profile-sensitive CLI/format/journal and other authors; then generate and validate source contracts, capture sources, build, and qualify that distribution. Installation must publish the profile record in the same resource inventory as the catalog and include both original byte hashes in Worker/source identity. Selecting another distribution requires a distinct installation and fresh matching provenance; rewriting an already captured source or package is not an upgrade operation.

The native-default Worker must have its selected installed or explicitly pinned native bundle. A missing native bundle does not silently choose the hosted Worker. Existing capsule, request, catalog, helper source/image, and result pins remain exact. The native-c703 contract cannot select extended Typed/ARM/scalar-leaf routes, and the extended contract cannot reuse a c703 capsule under another catalog. An explicit shared compiler selection still uses its original admitted delivery/execution scope.

The journal request owner remains its original tool/key. An unselected request retains the exact original `{tool, arguments}` digest input. Explicit producer selections retain the main branch's backend binding and replay identity check. The installed profile/catalog already participates in the context, Worker, and installation identities; this does not introduce a new request key or rerun an old operation.

This is a source-integration boundary. It does not establish a single fully native distribution, transfer prior native qualification to merged source, or prove whole-Worker behavior or absolute safety. Each generated profile, its source/resource closure, actual installation, and applicable original gates require independent results.

## Independent source variants and CI

The canonical integration snapshot is the native profile. An extended build starts in a distinct writable source copy from the same reviewed composition parent. It never changes the canonical checkout, its captured inputs, or an installed package. The two copies share authoring inputs until their declared profile is generated; they do not share a post-generation source identity.

Use the normal module entry in each new copy, before importing an Agent or capturing any build inputs:

```sh
python -B -m tools.generate_hia_agent_native_contract --contract-profile native-c703-v1
```

The independent extended copy uses the same entry with `--contract-profile agent-extended-v1`. If the reviewed Runtime checker is part of the qualification, pass its actual checkout with `--runtime-checkout` in both copies. The unchanged historical checker controls do not register live Runtime tools.

The direct outputs of this entry are exactly:

- `docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json`;
- `docs/HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json`;
- `docs/HIA_AGENT_NATIVE_CONTRACT_PROFILE.json`.

The fixed catalog authors import no Agent contract reader: the extended author uses only its original standard/JSON Schema support, and the c703 author additionally imports a constant-only proof-method source. The wrapper refuses generation if the Agent profile reader is already imported, both before the author and before committing the profile record. Catalog generation and its design checks finish before the record is written; no Agent reader is used to bootstrap that record. If generation fails, this still-unfrozen preparation directory is not an admitted installation. No concurrent Worker may consume a preparation directory. Each subsequent author runs in a fresh Python process and reads the completed fixed record; no running author switches profiles.

Then run the reviewed complete authoring sequence in that copy. The following dependencies make a catalog-only copy insufficient:

| Normal author or capture owner | Profile-sensitive outputs or input boundary |
| --- | --- |
| `tools.generate_hia_agent_schema` | `agent_schema.hepta`, `agent_response_schema.hepta`, `agent_verify_response_schema.hepta`, `agent_payload_schema.hepta`, and `agent_plan_schema.hepta` under `examples/hia_bootstrap/` |
| `tools.generate_hia_agent_journal` | `examples/hia_bootstrap/agent_journal.hepta`; its catalog context and merged replay binding must remain exact |
| `tools.generate_hia_agent_discovery` | `agent_discovery.hepta` and `agent_describe_answer.hepta` under `examples/hia_bootstrap/` |
| `tools.generate_hia_cli_control` and `tools.generate_hia_cli_format` | The actual CLI/format programs for the declared fixed profile; native default is `auto`, extended default is `native` |
| The existing complete service and current-source author sequence | Source-derived service/inspection/verification/bootstrap programs, construction plans, and their actual source predecessors; do not retain a generated program merely because its filename is unchanged |
| `tools.generate_hia_native_worker_sources` | Native-authority Worker resources, helper recipes, page manifests, install identity and protocol sources |
| `tools.hia_native_cold_prepare` | Native source contract, source files, phase plans and construction recipes produced from the complete declared authority |
| Package/source capture and Worker installation | Both exact data resources, the reader, the selected author, all existing resource roles, and the actual installed Worker identity |

The native canonical variant retains the native source-contract domain. The independent extended variant retains the main branch's explicit hosted seed/source-contract domain, then normally regenerates that complete closure. These are different declared build authorities as well as different Agent catalogs. The old main support file supplies only the initial hosted-domain declaration while creating the new extended source tree; it does not supply qualification for that tree. The complete merged implementation inputs must be recorded and compared independently in both variants.

The hosted writer `tools/generate_hia_selfhost_contract.py` intentionally refuses to overwrite an existing native contract. Keep that refusal. Construct the extended variant from the retained hosted declaration and the reviewed merged source inputs, regenerate its authors, then use the normal hosted writer to replace that stale hosted declaration with the exact current hosted source closure. Do not remove a native contract to get around this check, rewrite a captured installation, or treat a domain switch in the same checkout as an upgrade. This explicit extended build is not a fallback in the native distribution.

The existing native source preparation interface, for the canonical native variant, is:

```sh
python -B -m tools.hia_native_cold_prepare \
  --source <absolute-variant-source> \
  --base <actual-current-source-Git-HEAD> \
  --preseed <matching-preseed-directory> \
  --output <new-private-preparation-directory>
```

Its existing owner invokes the actual pinned `hia-source-contract` product with `HIASCG01` metadata and the complete `HIASPI01` inventory. The returned contract is checked against the native variant's declared authority, followed by the existing source-contract and regeneration checks. A preseed must match the source inputs required by that owner; a report from another profile or an earlier tree is not a substitute. This interface has not been executed for the new composition.

The extended variant instead uses the original hosted writer, only after the source tree has an explicitly retained hosted declaration:

```sh
python -B -m tools.generate_hia_selfhost_contract
python -B -m tools.generate_hia_selfhost_contract --check
```

The original extended classic replay exports the complete declared `source_identity.files`, including `tools/qualify_hia_selfhost.py`, before running that seed. The native-only authority deliberately has no Python files. Therefore the classic/keyword gate cannot be run against a native-only contract or be given a native cold report as a substitute. Its extended report and B3 belong to the separately frozen extended source. In the same way the canonical native Worker cannot consume that extended hosted cold qualification.

Registration is part of the composition, before this sequence: add the fixed profile JSON to the complete native authority and installed data inventory; retain both author scripts and the wrapper in the development/package source closure; include the reader and its actual loaded-source dependencies in the applicable source/capture closure. The literal Agent resource union already includes the profile JSON. `MANIFEST.in` alone is insufficient. The native-default distribution and Worker builders must require `native-c703-v1` before their first source/package capture and refuse the extended profile. The new draft does not yet claim those external builder registrations are complete.

After normal generation and contract validation, freeze each variant as its own commit/tree and complete source map, with explicit lineage to the composition parent. Qualifying CI checks out that precise variant. Regeneration repeats the same explicit profile and the complete author sequence, then uses `git diff --exit-code` against the variant's frozen HEAD. It must not compare an extended working tree to the native canonical HEAD, ignore generated differences, omit the profile record, or switch profiles in a running process.

The native lane keeps all applicable original native source, cold, installed reconstruction, Worker and protocol gates. The extended lane keeps the original ARM/Typed/scalar-leaf positive and refusal controls on its own complete installation. Neither lane skips a test just because the other catalog lacks the API, and neither lane borrows the other's successful result. Product publication waits for the appropriate lane's complete provenance and gate results.

## Source candidate status

The narrow source candidate keeps one top-level public class/function set and literal resource declarations. Its native controller wrappers retain their original selected path; the fixed extended installation takes the corresponding explicit reference path. Current-source shared proofs retain the explicit capability-guard layout, separate from the leaf layout. These are implementation choices pending normal generation, syntax/AST controls and independent profile qualification. The rejected whole-module branch draft is lineage evidence only.
