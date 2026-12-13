# Fixed c703 reference: original unsuccessful admission attempts

Source-qualified entry: [05010656](https://github.com/TrillionniumFoundation/Hepta/commit/05010656b3fbde9837696eecc2f32b4598600223). The reviewed reference is Runtime `45cebfd39d0827ebcff129b039dd5678694bb39c`, 24,339,384 bytes, SHA-256 `f4b7fff53257283eed0b9d431a0b4a151d5f6be7dcede89dffcdda1226451306`. No other executable is admitted by this fixed profile.

## Original observer failure

Attempt v1, original job `1a270caec26-10ced-149de`, failed before either compared executable launched. The observer incorrectly compared the installed worker executable digest with `hia_worker.worker_sha256`. Runtime source defines that field as the worker's exact sorted **source inventory**. Its original value was retained. The observer error is preserved as a failed attempt, not counted as an HIA/runtime protocol failure.

The independently reconstructed earlier public [5f1b73f9 evidence archive](https://github.com/TrillionniumFoundation/Hepta/tree/5f1b73f9f5139a49c9d31cdf05495b1de55595c6/docs/audit/evidence/core04-c703-native-business-continuation-20261213) contains two original installation records. Both fix `installed/hia-agent-worker` at 764,765 bytes and SHA-256 `843604f5ab5bca045dee2453cb61d5314cc4e4b6f697097a9d2a12219c4ea04c`. The 4,028,924-byte copy manifest was completely decompressed and hashed; the expected image identity was obtained from that original, not substituted from the newly observed file.

## Actual paired startup refusal

Attempt v2, original job `1a270d63160-10ced-14a6f`, completed with exit 1 in 1.2934106569737196 seconds. The native HIA service returned the exact successful initialize and ping messages, exit 0. The fixed Runtime reference exited 2 with:

```text
error: unexpected argument '--hia-controller-manifest' found
```

The complete 177-byte stderr is retained. The positive startup requirement correctly stopped the complete protocol corpus. **Zero of the 1,146 complete corpus cases were launched by this attempt; the preflight is not a protocol pass.** The source entry, ten frozen source/fixture files, reference, native service, baseline/private configuration, worker, worker manifest and controller files remained unchanged.

The private configuration changes only five owned state-path prefixes. Restoring that prefix yields the complete original JSON value. No permission flags or native limits changed. The original case budgets remain 15 seconds and 90 seconds, with four workers. The 14,400-second external observer ceiling is separately declared and did not affect this preflight refusal.

The source-qualified entry, comparison logic, frozen expected wire values and original controller arguments remain unchanged. A future fix must address the Runtime CLI/controller admission contract and obtain its own source/build identity and actual qualification. These originals do not qualify the historical `beb253...` binary, the complete Worker, the language, all platforms, deployment or universal safety.
