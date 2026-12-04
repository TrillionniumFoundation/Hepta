# Original ordinary Worker Store registration readback

This evidence closes the remaining registration-link gap in the two **original** ordinary Worker A/B states. The original A/B driver is still `QUALIFICATION_FAILED`; neither its status nor its raw output is rewritten.

## Observed result

The original read-only capture, AI395 job `1a240382135-e37d-8908`, terminated with exit 0 and complete, durable output. It re-read both complete 69-file states against the earlier physically pinned readback before and after capture. There were no new Describe calls, native image executions, or business-request replays.

For each original state, the scoped offline observer verified:

- 26,147 WAL bytes, all 111 complete frame hashes, 37 complete begin/insert/commit transactions, and all 38 anchors including generation zero. Every anchor binds the actual namespace and the SHA-256 of its exact complete WAL prefix.
- All 28 artifact registrations, all 8 profile registrations, and the one actual Describe cost row. ID and URI resolve uniquely to the same row, which binds the declared content digest to the actually read leaf file. All metadata, kind, content-key derivation and serialized profile references are retained.
- All 26 named manifest references, the response manifest, and the language catalog are reachable through the stored registrations. The original 55-value manifest/reply relation is preserved and extended to a 58-value bijection, including the language-catalog identity and the content-derived manifest key.
- Exact forward and inverse reconstruction of all 41 Store files (31,027 bytes), the complete 7,341-byte manifests and the 1,616-byte replies. No fields are discarded. Namespace bytes, freshly generated artifact identities and the two **actual** inner Describe timing counters are explicit observed differences.
- Twelve negative controls refuse changed/truncated WAL, broken anchor/namespace binding, wrong or duplicated registrations, altered content keys, profile-reference substitution, missing leaves and invalid cost/replay observations.

The full source-bound row decoder is extracted from the exact pinned `hepta/hia_agent_store_native.py` pure function. The module, native Store classes, executable selectors and launchers are not imported or executed. The complete source files and Git blob hashes are checked before decoding.

## Reproduce

From this commit's repository root, run:

```sh
python3 docs/evidence/hia-worker-sha-store-registration-20261204/inspect_original_worker_store.py \
  --capture docs/evidence/hia-worker-sha-store-registration-20261204/original-store-capture.json \
  --original-readback docs/evidence/hia-worker-sha-ordinary-ai395-20261204/independent-readback.json \
  --source-root . \
  --output /tmp/hia-original-store-registration-readback.json
```

The output path must not already exist. The observer accepts only these two retained snapshots; it is not a replacement Store implementation or a product recovery gate.

## Boundaries retained

The separately measured complete Worker wall intervals remain 17.641402267 s (A) and 13.937747584 s (B), one ordinary pair. The retained Store cost rows report 466,017,623 ns and 466,882,094 ns for their inner Describe scopes; those counters are not presented as total Worker or economic cost. Neither observation establishes general performance, a statistical comparison, or net benefit.

This evidence does **not** qualify the common installed release, Rust MCP, cold recovery, adoption or rollback. The original A/B owner's `QUALIFICATION_FAILED` disposition remains recorded. Those release gates require their own actual executions.

## Complete retained files

- `original-store-capture.json`: 159,699 bytes, SHA-256 `7957e4fad0ffe94ac8c6f50d47e9f05a432692e85107a2450d74d48741bce187`.
- `STORE-REGISTRATION-READBACK.json`: 62,171 bytes, SHA-256 `d1091703ad0e201e6a4f975ca74d14da073424056c4bb64e8f99ea11da2dc1f9`.
- `capture-owner.json`: original request, original launch binding, authoritative terminal state and every lossless read cursor.
- `inspect_original_worker_store.py`: complete scoped observer and negative controls.
