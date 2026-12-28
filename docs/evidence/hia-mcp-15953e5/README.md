# Fresh HIA Worker qualification on 2026-12-28

The measured source pair was [Hepta 15953e5](https://github.com/TrillionniumFoundation/Hepta/commit/15953e5f4ed37db5d45d226e5aab9745dd303d6c) and [hepta-runtime ea03612](https://github.com/TrillionniumFoundation/hepta-runtime/commit/ea03612e3814a02c0121e68dab66cd26e2eca0d1). The Runtime was rebuilt from this revision, including its updated source bindings. Both Git trees and the Runtime executable digest appear in [matrix.json](matrix.json). The Runtime digest matches the [preceding measurement](../hia-mcp-20261228/matrix.json).

This development qualification used the original Linux x86-64 cold replay, a separate Rust stdio controller, real OpenSSH sessions on loopback and native-helper Workers under one account. Each SSH fixture had a private directory. Every daemon exited normally and the fixture removed its private keys and authorization file. No system SSH settings, deployed Worker selection or production policy changed. This run makes no claim about a separate host or a physical ARM target.

## Source checks and native composition

[controls.json](controls.json) binds the cold report and all 14 receipts to the same source pair. The 11 cold checks passed in 67.694 seconds within the official 180-second limit. Three generations reached the same fixed point. The M0 owner source hashes, image lengths and image hashes matched all four entries in the [producer policy](https://github.com/TrillionniumFoundation/Hepta/blob/15953e5f4ed37db5d45d226e5aab9745dd303d6c/hepta/hia_module_compiler_v9_producer.py). The self-host source, cold image, four objects, linked payload and executable image matched the same policy. Source snapshots before and after the M0 installation were identical.

M0 recorded 38 native calls. The three transitions from M0 to M3 accounted for 175 calls across 19 stages. The M3 installation accounted for 16 further calls, Core for one and JSON for two. Each of these three publication steps first stopped under the requested interruption with `HOLD` and no manifest. A separate complete run published the corresponding manifest. Core exercised three native cases and JSON exercised five. Each also checked two accepted and twelve rejected package cases.

The public API and CLI gate and the isolated Agent replay gate passed against the same cold report. Those separate source tests emitted objects without executing them. The Agent gate recorded 13 Worker observations. MCP transport and whole-toolchain bootstrap fall outside these two tests.

## MCP and SSH results

The default and Assembly v2 run passed 16 checks. Repeating the same discovery key preserved the original job. A new key created a different job. A conflicting request retained the supplied observation key. After controller restart, both observations retained their original owners and Worker receipts. A deliberately incorrect helper digest remained attached to its original failed job.

The scalar run passed 44 checks. Both execution paths evaluated all 256 byte values. The retained lease survived rollback and the next lease observed generation zero at epoch two. Both releases persisted. Restart replay returned the original slot snapshot. Typed workspace compilation passed 18 joint checks after three installed-pipeline tests and five Agent tests. The ARM64 profiles passed 90 checks covering 16 macOS and Android object scenarios with zero target invocations.

The nine SSH reports passed 287 checks across 56 transport sessions. The five module profiles below recorded 585 domain calls and 512 distinct terminal job entries across their original and fresh controllers.

| Profile | Local Workers | MCP checks | MCP calls | Original jobs | Fresh jobs |
| --- | ---: | ---: | ---: | ---: | ---: |
| M0 | 49 | 19 | 106 | 67 | 29 |
| M0 + Core | 51 | 23 | 109 | 69 | 30 |
| M3 | 49 | 21 | 106 | 67 | 29 |
| M3 + Core | 51 | 26 | 109 | 69 | 30 |
| M3 + JSON + Core | 73 | 30 | 155 | 90 | 32 |

For each module, controller restart preserved the original owner and the fresh Worker returned the same response, receipt and build bytes. All five profiles emitted identical word and complete compiler objects. Their authority ends at object emission. The complete compiler object was never invoked.

The JSON MCP job used object pins from a parallel 73-process local run against the same newly published M3 + JSON + Core manifest. The official chain ran its own 73-process JSON gate. Both local reports independently matched the MCP installation, object pins and replay evidence. Their report digests are distinct. Both pairs of emitted object files matched byte for byte. The table counts each official local profile once.

## Rechecking the evidence

Use the [reproduction commands](../hia-mcp-20261228/README.md#reproduction) with the two revisions above, fresh paths and the [report reader from 3e0ee52](https://github.com/TrillionniumFoundation/Hepta/blob/3e0ee529f9f383b70c117b3384b8479abf01262f/tools/summarize_hia_mcp_matrix.py). The reader digest is `5d33ee264b89cdbb1986c69fe70ce6e0b88cb278d3e5d90eb9f519b7e2eccc43`. The Runtime build used `CARGO_PROFILE_DEV_DEBUG=0 cargo build --locked --offline --jobs 5 --all-features --bin hepta-runtime`.

For the optional parallel JSON comparison, after publication of the JSON manifest, run [the JSON Worker gate](https://github.com/TrillionniumFoundation/Hepta/blob/15953e5f4ed37db5d45d226e5aab9745dd303d6c/experiments/hia_compiler_modules_v9_generations/run_json_core_worker_qualification.py) with that manifest and its SHA-256 in a second fresh output directory. Use the new output for the JSON MCP object pins. Compare `candidate.o` and `complete-compiler.o` against the official chain files and apply the report reader's JSON module checks to each local report.

The live and retained inputs produced byte-identical copies of the matrix and controls summary. The retained archive index verified all 128 entries. Its SHA-256 was `09fe1dcaf30699f0b1f1b8065323a8b31c855553c70d66e4becc1ccb7161ce11`. Raw reports remain private because they contain local paths and operation identities.

[mutations.json](mutations.json) records seven rejected in-memory changes to each of the nine reports. These included altered restart owners, an altered conflict key, failed terminal publications, substituted object digests, changed lease generations, different Typed manifests and false ARM target execution claims. All originals passed again.
