# Explicit Worker review of a retained Pair8 package

An operator can request a fresh in-process review of an inline Pair8 input already retained by this Worker. This mode accepts the reference issued by `hia_artifact` and its original request key. It accepts no package path, raw machine code argument or executable. The Worker derives fresh Core and machine queries from the four supplied subjects. It does not execute the image, invoke a linker, trust embedded solver results or mint a native build receipt.

## Protocol

Use a private ordinary Worker state directory, one configured artifact root, Linux x86-64, Python 3.11+ and Z3 4.15.4. Keep the Worker, backend and catalog pins from the selected trusted installation. Take the expected package digest from a separate trusted package publication receipt.

1. Discover the ordinary Worker's `artifact` profile with `hia_describe` and `hia_read`.
2. Register the exact canonical UTF-8 package, including its final newline, with `hia_artifact`. Retain the request key and exact three-field reference. This upload grants no execution authority.
3. Construct the request through the selected Hepta client library. The four arguments are the installation dictionary, the original artifact profile, the issued reference and the completed upload key.

```python
from hepta.hia_pair8_worker import request_bytes

payload = request_bytes(installation, artifact_profile, reference, upload_request_key)
```

Pass `payload` directly as the following process's standard input. Launch in the selected source checkout or its installed environment. Use a clean process environment without Worker helper or transport selectors.

```sh
python -B -E -s -m hepta.hia_agent_worker \
  --pair8-package-review-profile u32-pair-select8.supplied-package.v1 \
  --state-root "$STATE" --artifact-root "$ARTIFACT_ROOT" \
  --expected-worker-sha256 "$WORKER_SHA" \
  --expected-backend-sha256 "$BACKEND_SHA" \
  --expected-catalog-sha256 "$CATALOG_SHA" \
  --expected-package-sha256 "$PACKAGE_SHA" --request-json-stdin
```

The worker requires the canonical newline-terminated request, bounded to 4,096 bytes. It checks the exact reference, input kind, profile, completed upload request and original response in the existing read-only SQLite namespace. The package is bounded to 65,536 bytes. It reads the original artifacts and records again after the fresh check. The verification protocol writes no application records. SQLite may maintain its own WAL sidecars.

The caller must require exit 0 and a complete `hepta.hia.worker.pair8-review-report.v1` with `status=verified`. Match the installation, artifact, artifact profile, package digest, request digest, original upload digest and the exact supplied-package review. Require every execution and deployment authority to remain false. A changed proof with a correct outer digest fails with exit 2 and a correlated `E_HIA_PAIR8_PACKAGE` refusal. Malformed input, a mixed selector, missing evidence or an incomplete report never grants authority.

## Compatibility

| Selection | Result |
| --- | --- |
| Ordinary Worker request or installation manifest | Original protocol and tool catalog |
| Explicit package profile and matching ordinary inline upload | Fresh review under the separate operator protocol |
| Worker profile mixed with native helpers or another producer | Refused |
| File-source upload, wrong root, stale pins or absent upload key | Refused |
| Ordinary `hia_verify` or `hia_emit` | Existing subject and build-receipt requirements |
| Adoption, loading, or execution | No new authority |

The Worker source digest changes with these Python modules and the regenerated support manifest. Existing pinned installations keep their original source pair. This operation remains an explicit operator process. It is outside the ordinary Worker tool envelope and adds no Rust MCP tool. A process owner must retain original process identity, cancellation and replay evidence separately.

Run `python -B -m unittest tests.test_hia_pair8_worker` from the checkout. The tests launch ordinary and selected Worker subprocesses, upload two distinct valid packages, and exercise refusal and stale-evidence paths.

## Require the original Core proof and Worker review for static publication

Use this optional check on the host retaining the ordinary Worker state. It runs inside the existing `package-pair8` and `recheck-pair8-package` commands. It changes neither the portable package bytes nor the ordinary Worker tool catalog. An unselected invocation keeps the original static checks and returns no `worker_release_evidence`.

1. Under one live context, obtain both canonical Core artifacts from `hia_candidate`. Call `hia_verify` with that exact base and candidate, subject `{"kind":"core"}`, and both `core_admission` and `behavior_equivalence`. Retain its request key and the SHA-256 of `result.verification_receipt` from the original terminal. Both checks must be proved.
2. Use the issued bytes read through `hia_read` and the corresponding ET_REL and ET_DYN files to prepare a private draft with ordinary `package-pair8`. Upload and review the draft as described above. Require a successful process exit. Save the exact request and stdout bytes including the final newlines. Independently retain the stdout digest at the original process owner. A hash read from a replacement report provides no provenance.
3. Before the original context expires, publish to a **new** destination. Use absolute paths for the stores and the artifact root used by the package upload. Omit only `--core-state-root` when both operations use the same store.

```sh
set -- --worker-state-root "$PACKAGE_STATE" --worker-artifact-root "$PACKAGE_INPUTS" \
  --core-state-root "$CORE_STATE" --worker-verification-key "$VERIFY_KEY" \
  --expected-core-receipt-sha256 "$CORE_RECEIPT_SHA" \
  --worker-review-request "$REVIEW_REQUEST" --worker-review-report "$REVIEW_STDOUT" \
  --expected-worker-review-sha256 "$REVIEW_STDOUT_SHA"

python -B -E -s -m hepta --bootstrap package-pair8 "$BASE_CORE" \
  --candidate "$CANDIDATE_CORE" --route standalone-hia \
  --object "$OBJECT" --image "$IMAGE" --output "$NEW_PACKAGE" "$@" &&
python -B -E -s -m hepta --bootstrap recheck-pair8-package "$NEW_PACKAGE" \
  --expected-sha256 "$PACKAGE_SHA" "$@"
```

The command consumes the retained `hia_verify` response through the ordinary verification replay path. It compares both Core artifacts and the original proof scope. For distinct Core bytes, it requires the checker, solver, policy and complete original Core queries to match the fresh package proof. For identical bytes it requires the Worker's exact `canonical_core_identity` proof, including both hashes and the all-inputs claim. This case records the original evidence digest and zero Worker Core queries. The package checker independently solves the fresh Core and machine obligations in both cases. It reopens the exact completed upload, repeats Worker verification and compares the whole typed report with the pinned stdout. Partial or duplicate Worker selections fail. Missing records, an expired context, mismatched subjects or a changed installation stop publication. The original stores are opened read-only. Disposable state supplies the current profile identities. The retained proof, checked-release description, package, journals and inputs are read again around publication. If a final check fails, the command withdraws only its own output link.

A successful `worker_release_evidence` binds the ordinary Worker's original `checked_release` description and records `checked_release_available=false`. Core equivalence here covers the supplied pair. The evaluation baseline still needs binding to the actual run. The evidence lists the remaining obligations from the existing profile, including independent native build refinement, before and after load observations, adoption and future calls. Nothing in this selection executes the supplied image, promotes the package to a native build receipt, grants deployment authority or changes a slot. A separate process owner remains responsible for the original terminal and transport identity. These live-store checks do not establish origin against a hostile owner of the installation and stores.

Run `python -B -m unittest tests.test_hia_pair8_release` for the two-store workflow and refusal controls.

## Issue and recheck the native build proof

Run this optional step on the same Linux x86-64 host before the original Worker context expires. Keep the original package and all Worker selections above. Use a private directory outside both Worker stores and the upload root. Supply a trusted GNU ld binary digest for the linker on the operator's PATH. Use a new absolute directory name for each issuance.

```sh
python -B -E -s -m hepta --bootstrap recheck-pair8-package "$NEW_PACKAGE" \
  --expected-sha256 "$PACKAGE_SHA" "$@" --expected-linker-sha256 "$LINKER_SHA" \
  --new-native-build-root "$NEW_BUILD_STATE"
```

Require a zero exit status. Retain the two SHA-256 fields `build_receipt_sha256` and `refinement_receipt_sha256` from the successful `native_build_refinement` result separately. A failed command can leave provisional private state. Never accept that state, reuse its directory for issuance or infer trusted pins from it.

```sh
python -B -E -s -m hepta --bootstrap recheck-pair8-package "$NEW_PACKAGE" \
  --expected-sha256 "$PACKAGE_SHA" "$@" --expected-linker-sha256 "$LINKER_SHA" \
  --recheck-native-build-root "$NEW_BUILD_STATE" \
  --expected-build-receipt-sha256 "$BUILD_RECEIPT_SHA" \
  --expected-refinement-receipt-sha256 "$REFINEMENT_RECEIPT_SHA"
```

The explicit service `hia.agent.pair8.checked-build.x86_64.v1` has a separate backend identity bound to the original Worker evidence, package, encoder implementation and linker. It accepts a single reviewed pair. The ordinary tool catalog stays unchanged. The operator invokes this private service locally. The original Worker remains a separate proof and package owner.

Issuance freezes the release objective with a required, unused two-argument workload. It imports both original Core programs, obtains both Core claims and calls the existing `hia_emit` with canonical lowering and shared output. The bounded HIA encoder, hosted object writer and pinned GNU ld must reproduce both reviewed files byte for byte. The resulting ordinary `hepta.hia.agent.build.v1` receipt binds the actual object and image. A separate `hia_verify` checks the exact native subject through the independent supplied-ELF checker and retains five machine queries. The same claim consumer used by evaluation and adoption checks all three proofs against the supplied Core baseline.

Before success, the operator reopens the entire private journal read-only, verifies the original receipts and rederives the native proofs. Explicit recheck repeats this step with the two external pins and requires all original Worker evidence. Recheck invokes no encoder or linker. Both contexts must remain live. The private build context has a 600-second wall budget. The linker binary is trusted during issuance. Retained state and its owner are part of the trust boundary.

`worker_release_evidence` keeps its earlier scope. The additional `native_build_refinement` closes only the exact native refinement obligation for this build. An actual evaluation baseline, before and after loaded-byte observations, adoption and subsequent calls remain outstanding. Neither operation loads the image, grants execution authority, selects a checked execution owner or qualifies this package for deployment.

Run `python -B -m unittest tests.test_hia_pair8_native_build` for real issuance, read-only proof replay and refusal controls.

## Bind the evaluation baseline before execution

This optional preflight connects an actual ordinary Worker baseline build to the exact specialist candidate. It runs only during retained native recheck. Keep the same three stores, linker pin, package, original Worker evidence and specialist receipt pins from the previous command. Leave the original Core proof in place.

In the original Core Worker's store, upload the two canonical Core byte strings as UTF-8 input artifacts. Select a fresh context with the baseline input as `baseline_program`, the ordinary compiler and target profiles, and the exact `release_objective()`. Match the specialist workload with one invocation of the reviewed entry on `[0, 0]`, no warmup and one repetition. Use two candidates, zero model tokens, a 600000 ms wall limit, a 1000 ms native limit and 536870912 bytes of memory. Keep all three external costs unknown, external cost completeness false and expected invocations `"0"`.

Use the ordinary Agent tools in the following order. Each key consists of the chosen prefix followed by the listed suffix. The fixture in `tests/test_hia_pair8_baseline.py` demonstrates the requests.

| Suffix | Tool | Required inputs |
| --- | --- | --- |
| `/context` | `hia_context` | Frozen selection above |
| `/admit-base`, `/admit-candidate` | `hia_candidate` | Original baseline and candidate input references as `core-json` imports |
| `/equivalence` | `hia_verify` | Candidate Core admission and all-input behavior equivalence to the baseline |
| `/admission` | `hia_verify` | Baseline Core admission |
| `/build` | `hia_emit` | Canonical shared output for that baseline and its admission receipt |
| `/refinement` | `hia_verify` | Only `lowering_refinement` under `validation_scalar_v9` on that original ordinary build |

Pin the verification receipt from `/equivalence`, build receipt from `/build` and verification receipt from `/refinement` independently. Add these four options to the previous retained recheck command.

```sh
--baseline-request-prefix "$BASELINE_PREFIX" \
--expected-baseline-equivalence-sha256 "$EQUIVALENCE_SHA" \
--expected-baseline-build-sha256 "$BASELINE_BUILD_SHA" \
--expected-baseline-refinement-sha256 "$BASELINE_PROOF_SHA"
```

The preflight reopens the live ordinary originals on both sides of specialist replay, rechecks the supplied ordinary object and ELF, and compares both frozen contexts. It applies the shared-image, ABI and baseline checks used by `hia_evaluate` and passes the actual ordinary baseline Core digest to the specialist claim consumer. The v2 result binds both builds and both machine proofs. Its baseline flag covers static eligibility only. The two artifact namespaces remain disjoint. No `hia_evaluate` operation or evaluation receipt exists for the pair. Loaded-byte observations, adoption and future calls remain open. The original Worker report and the unselected v1 recheck retain their earlier scope.
