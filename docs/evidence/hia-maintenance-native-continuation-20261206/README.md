# Private maintenance native continuation checkpoint

This branch is a data-only checkpoint with sole parent D2 `e108c77b530e675364b7f11319d86b83ade7bfec`. It does not change the published D2 or R3 sources. The candidate sources are inside the archives and remain an independent, unfinished successor.

## Actual observations

The v8 document control executed native Store publication, protected-row lookup, complete artifact-byte readback, reopening, repeated-reference reuse, and refusals for a legacy header, an undeclared kind, and changed content SHA. Its report is 21,637 bytes, SHA-256 `c2c6e8a59f19c77751b7e5a114c13adfc4c3457fbca687c518efdbac34da3e31`; elapsed 8.021603724 seconds.

The v8 closeout control executed 19 native commands. Four evidence objects were protected by actual Store publication. The original two-write Journal commit completed the pending request and recorded one measured closeout cost; fresh processes read back the exact response and records. A second closeout was refused without another cost or Journal mutation. Its report is 33,991 bytes, SHA-256 `cf53bf952388cecf92d7c12fda5ba847500392e83fa6519d7aa7f10eef9429dd`; elapsed 34.198091386 seconds.

The parent descriptor dossier and claim/proof/budget/full-ledger origin are explicit component fixtures. These results do not qualify the default Worker, public MCP, full-cost authority, adoption, cold recovery, or an installed release. No model calls were made. The next integration points are the genuine native reservation/proof/budget/ledger producer, the public/default Worker continuation, and adoption/CAS.

The original closeout v1 stopped on ENOSPC while saving a native call's observation and could not write its complete terminal report. The partial raw directory and the observed harness failure are retained; no success is reconstructed. Earlier production and fixture failures are also retained. The original h transport write of v7 part 002 remains UNKNOWN and was not replayed. This independent Git transport does not rewrite that status.

## Recovering the evidence

Each numbered part is UTF-8 base64 text. Decode parts separately in numerical order and concatenate. Check every part and complete archive against `manifest.json` before inspecting or extracting. `restore_checkpoints.py` performs that readback and writes the two archives into a new directory. Extraction or execution is deliberately a separate step.

The v8 archive carries complete source snapshots, build outputs, actual raw observations, earlier failures, and its own member manifest. The earlier v7 archive is retained in full. Intermediate files can be recovered by their member names and full SHA-256; their historical absolute paths are evidence, not instructions to overwrite those locations.
