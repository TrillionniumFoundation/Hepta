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
