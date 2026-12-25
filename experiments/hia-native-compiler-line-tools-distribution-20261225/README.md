# HIA native compile-only tools, scoped historical build

Linux x86-64 only. Extract the tar archive, preserving executable bits.
`bin/hia-compile-filter` accepts HIA source on stdin (at most 1 MiB) and writes compiled bytes on stdout. It accepts no arguments. Outputs are bytes only; this distribution never runs generated programs.
`bin/hia-line03-filter` accepts the existing HIALIN03 packet on stdin: eight bytes HIALIN03, little-endian positive u64 line number, u64 raw-byte-length, u64 zero, then raw bytes. The total cap is 1 MiB (raw cap 1,048,544). Its 40-byte result is the existing five-word line record.
Both executables are unchanged, previously qualified static HIA-built ELF files, not wrappers, and execute independently with no Python, dynamic linker or PATH dependency. Corresponding exact source is included. No installation/default change. This historical source qualification is not current-source cold admission, full language CLI, Agent interface, or full HIA-only replacement. The existing separate HIALIN02 full-raw limit remains unchanged.

## Qualification and reproducibility

One fresh local raw-fixture replay and a second independently reconstructed replay using the exact predecessor publication ZIPs each exercised all 250 prior static cases from two independently extracted archives (1,000 actual processes total). All stdout, stderr and exit statuses matched their original raw trials exactly. The new archive bytes are identical across both procedures and across repeated deterministic assembly. The final `REPORT.json.gz` is the independently reconstructed archive replay; `LOCAL-RAW-REPLAY.json.gz` is the initial local raw replay. Every archive member is checked before the static ELF is invoked, with no generated program execution.

The independent verifier initially refused before any filter calls because predecessor request JSON metadata describes the pre-redaction byte length, while the published digest describes the redacted bytes. The corrected verifier checks each published digest and checks original length only for original-identical bytes. This distinction does not modify or normalize any input/output bytes.

`python build_and_verify.py --output /new/output` reconstructs the exact package and replays the predecessor ZIP cases from their sibling experiment folders. Python is verifier-only and not a runtime dependency.
