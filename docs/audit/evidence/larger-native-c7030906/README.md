# Larger native branch: source snapshot at c70309069c56a222cd08d1cea93c6a50d159deb7

The earlier missing contract input and stale Worker pin are repaired in this exact commit. The source inventory is now **1,885 authority paths, 1,884 cold inputs and 1,884 contract entries**. The authority intentionally contains the support contract itself in addition to the cold inputs. Contract keys exactly equal the cold input set.

The new contract adds `examples/hia_bootstrap/cold_sha256_alias_prefix.hepta` and updates 17 retained hashes. Its Worker pin is `78baf80c4c7701bdd71514c6484b87f8845fc76d0f1e5450b14caa3ee513456a`, matching the actual 291,180-byte `worker_candidate_flow.hepta` body observed at its unchanged parent. The previous `ad585f...` pin and 1,883-entry contract are historical observations at eb32/c4, not current unresolved defects.

## Current declarations

The profile remains `selfhost-core-linux-x86_64-v96-borrowed-u64-flat`. In `docs/HIA_SELFHOST_CORE_SUPPORT.json` and the corresponding native metadata, `claims.whole_HIA_language_self_hosted`, `native_delivery_status.whole_native_qualified`, and `native_default_release.whole_native_delivery_qualified` remain false. Authoring/build custody remains declared hosted in `immutable_release_installation`, `native_assembly_source_build`, and `native_release_selection`.

These declarations coexist with implemented native runtime paths. The Agent stdio path declares no required runtime Python; native assembly-source build declares no required runtime Python, libc, external assembler or child process. This review does not turn a remaining authoring boundary into a claim that native implementation is absent.

## Qualification boundary

The commit changes 14 generated files after the workflow-only c4 predecessor. Its author reports successful native source preparation and strict current-contract admission, and explicitly leaves full cold replay, installed release, Worker and retirement qualification pending. This independent review compares the published sets and selected actual bytes. It does not rerun the branch, rehash every one of its 1,884 source inputs, or certify those author-reported executions.

The exact-head original push workflow states are recorded in the JSON snapshot. The current workflow retains `--current-contract` as a separate final strict gate. No ce6/eb32/c4 historical receipt, nor any qualification of the separate 7e common candidate, is transferred to this source.

See `SOURCE_SNAPSHOT.json` for exact fields, file SHA256 values, changed paths, original workflow IDs and the distinction between current and historical findings. This is a read-only snapshot; the live branch was not modified.
