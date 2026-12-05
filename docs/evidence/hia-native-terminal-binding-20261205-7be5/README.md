# Native terminal binding controls — 2026-12-05

These are the actual records from the isolated ai395 worktree based on common
source 3bec771ca6e67862cad037a4fb8428d157152b0b. The four changed source files were
subsequently saved without alteration in source commit
9b358596847c6a0fd84b870250fe8f50b99ca8f0, tree
78c7a7940ae3b00cf521413d22be4cb9c296913e.

## Results and scope

The final generated HIA passed all 10 source methods (171.142 seconds) and all
10 native methods (4.474 seconds). The native suite preserves the original five
methods, adds five methods, executes 120 actual native ABI calls, and has no
skips, expected failures, failures or errors. Its fresh development B0 → B1 →
terminal build exactly matches the separately retained new native image.

The original native HIA stdio packer mode 1 produced actual old and new executable
ELF files. Eight real stdin/exec calls used the original 3 second deadline.
Both versions accept the valid adoption and same-generation rollback controls.
The old image accepts an incorrect retained generation and a mismatched checker
native-selection digest; the new image refuses both with status 4294967280.
Each process exits 0 with empty stderr and the original length-prefixed wire.
Runtime's separate production async admit_report tests are not represented as
passed by this evidence.

The checked rules are exact u64 epoch + 1, overflow rejection for completed
transitions, exact rollback retained generation, strictly fresh adoption
generation without floating-point conversion, and the SHA256 of the canonical
native-helper selection object for every proof checker. Decimal input parsing
follows Rust's u64 acceptance of leading plus signs and zeroes; the next epoch
is canonical, as produced by Rust to_string.

The first native compilation of the extended single-function key table failed
at the existing per-function block limit. Its original failed source, receipt,
stdout and new-build.json remain in the archive. The final source splits key
lookup without changing key IDs, compiler limits, phase selection or deadlines.

This is focused source/native-terminal validation with the existing development
bootstrap. It is not a completed source derivation, whole cold qualification,
native default installation, final combined-release admission or real-machine
portability result. The common candidate must still run the normal source
authors, freeze F, independently derive D and execute the original full gates.
All 1910 native source paths and the complete 60 phase set remain required;
the normal author computes the actual node count for the changed source.
The original 180 second cold work / 3 second cleanup limits are unchanged.

## Raw evidence

complete-native-records.tar.gz contains all 818 regular files from this run's
terminal-native-controls-v1 directory, including all 120 native ABI requests,
input bytes, output bytes, receipts and stdout/stderr; development build inputs
and artifacts; the failed first compilation; both actual stdio ELF files; and
all eight stdio call inputs and outputs. native-record-manifest.json records each
original member's exact size, SHA256, mode and mtime. Packing and extraction were
byte checked. The archive is a new transport container for existing original
records, not a newly executed qualification.

The original source-run stdout/stderr were copied losslessly from the durable
MCP process stream; terminal status JSON confirms successful exit and complete
logs. Source audit records all four exact Git blob IDs and the common base tree.

The earlier archive-performance ABBA run on 30 sealed phases is a different
experiment. Its original local records remain unavailable, and no such records
are reconstructed or represented in this terminal evidence.
