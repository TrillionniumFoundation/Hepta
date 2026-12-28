# Native HIA Store cost companion

The eight-file product patch moves tree `37b77d27a4bc1247bd22141abe0d74b5c6df5b71` to `45f387eb312027ac8df62fa140aa133dbd150b98`. The original direct suite and historical Store helper fingerprints remain unchanged.

## Selection and boundaries

The normal CLI keeps its previous behavior. Pass both `--source-builder-manifest` and `--source-builder-manifest-sha256` to `tools/build_hia_agent_store_cost_sequence.py` with the matching v3 source builder, compiler and cold report. The direct Store qualifier uses `--cost-source-builder-manifest` and `--cost-source-builder-manifest-sha256` for this companion. Its separate transaction selector still controls only initialization and batch construction.

The native observer runs the cold compiler in four independent processes for the linker, embedder, adapter templates and cost unit. The HIA packet command emits both role selectors, the embed frame and the three-object static link frame. The original HIA images consume these bytes with guarded input, output and workspace storage. The 1 MiB object, 8 MiB link output, 16 MiB link workspace and 4 MiB executable limits remain in force. The host checks all object and executable digests, adapter source identities, ELF placement, stack permissions, untouched buffers and publication custody. The complete link receipt matches the earlier product.

## Results and scope

The cold replay passed 11 checks in 72.845 seconds within 180 seconds. The 24 sealed native process starts include four observed compilations. Four distinct in-process HIA calls received the exact outputs of the packet commands. All eight original files and the static link receipt matched byte for byte. All 100 negative controls across 1,042 process starts rejected as expected. The 1,335 standalone framing cases include all wrong command tags, changed length octets, extra arguments, truncated or oversized requests and correct reference packets.

There were 171 distinct test identities. Three direct Store configurations ran all three original tests each, with 33 retained requests apiece. The eight runtime digests, expected exit statuses and input and output lengths agreed across the ordinary, cost-only and cost-plus-transaction configurations. The complete cost files matched in every gate. The 12 original Controller files and the Core loan qualification were independently replayed.

The engine explicitly used its unchanged `historical-v95-source` profile. Engine compilation, process control, admission and publication still include host code. The result does not activate production, switch the default Store or qualify the entire toolchain.

## Reproduction

Run `bash experiments/hia_native_store_cost_build/run.sh` from a clean Linux x86-64 checkout with a private executable `TMPDIR`. Use Python 3.14.4 as `python3` for the historical Store AST comparison. Set `CHECK_PYTHON` to the offline test interpreter with the solver and packaging dependencies. Set `SEED` to the reviewed native CLI with SHA256 `763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60`. The script prints the private evidence root. The original reference directory stays private and the reproducible check uses `original.json` to bind its eight files.
