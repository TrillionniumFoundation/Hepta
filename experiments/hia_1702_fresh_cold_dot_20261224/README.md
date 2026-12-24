# Fresh Dot cold observation of exact #1702 source

The original independent source-only replay ran on the unchanged Git checkout
`5eeb378bf008d70921eef9cae3702146a9a755a6` (tree
`ac8903994ea8e0fb5646b56dea26416c9cecf88b`). `make source` passed on the
original optimized CPython 3.12.16: 594 HIA files, 351 package Python modules,
2,694 active Python source files and 3,724 support members. Terminal log
SHA-256 `693846ed529957f4e2996fd8c3e7dca55aefcc4f59ca1ffe514edca5726b2b52`.

Fresh original cold replay passed in 166.800423027 seconds (unchanged 180
second qualification + 3 second cleanup). All 11 outer and 5,157 nested
checks passed, all 38 phases completed, no phase exception. All B1/B2/B3
machine images have SHA-256 `b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96`.
Independent readback rehashed the complete 3,725-member source/export maps,
all 38 phase reports and 64,579,237 packed archive bytes, and all six
generation images; original verified retirement reports cover 44,249
members and 2,519,344,562 unpacked bytes. Process owner exited successfully
with ECHILD cleanup. The actual phase-by-phase receipt is retained beside
this note; no original input, gate or default changed.

This is a source-specific bounded fixed-Core cold pass; it does not qualify
a later integration, repeated stability, original standalone source-builder
trace suite, CLI, finite HCL2, installed Worker/MCP or whole HIA-native
self-hosting/delivery. Other exact source results must remain separate.
