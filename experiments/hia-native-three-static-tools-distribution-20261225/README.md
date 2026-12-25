# HIA native compilation and static diagnostics, scoped historical build

Linux x86-64 only. Extract the tar archive, preserving executable bits.
`bin/hia-compile-filter` accepts HIA source on stdin (at most 1 MiB) and writes compiled bytes on stdout. It accepts no arguments. Outputs are bytes only; this distribution never runs generated programs.
`bin/hia-line03-filter` accepts the existing HIALIN03 packet on stdin: eight bytes HIALIN03, little-endian positive u64 line number, u64 raw-byte-length, u64 zero, then raw bytes. The total cap is 1 MiB (raw cap 1,048,544). Its 40-byte result is the existing five-word line record.
`bin/hia-preflight03-filter` accepts raw assembly stdin up to 1 MiB, zero arguments. Exit0 delivers a 64-byte LE HIAPRE03 diagnostic envelope (magic, native status, version, reason, phase, physical line, input byte length, Core payload byte length) plus complete payload up to 1,048,512 bytes, not Core admission. Exit3 empty is transport saturation, never a manufactured parser reason. Positions are disabled.
All three executables are unchanged, previously qualified static HIA-built ELF files, not wrappers, and execute independently with no Python, dynamic linker or PATH dependency. Corresponding exact source is included. No installation/default change. This historical source qualification is not current-source cold admission, full language CLI, Agent interface, or full HIA-only replacement. The existing separate HIALIN02 full-raw limit remains unchanged.

## Qualification

This joint distribution adds the exact HIAPRE03 filter independently qualified and preserved in PR #2111, without altering the compiler and HIALIN03 bytes from PR #2108. The combined archive was assembled deterministically twice, extracted into two different directories and exercised against all 507 predecessor exact raw cases per extraction: 11 compiler, 239 HIALIN03 and 257 HIAPRE03, for 1,014 actual processes. Every stdout, stderr and status matched. Each prior ZIP and, for the split HIAPRE03 ZIP, every published part/hash and exact fixture member hash was checked. The original parser capacity refusal and raw metadata correction are preserved upstream. No generated machine code or Core is executed. Runtime does not require Python; the replay verifier does.

Reconstruct and verify from the repository's sibling predecessor directories with `python build_and_verify.py --parser-evidence ../hia-preflight03-static-parser-envelope-20261225 --output /new/output`.
