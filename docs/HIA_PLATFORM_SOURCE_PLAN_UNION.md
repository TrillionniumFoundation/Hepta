# Selected source plan and AArch64 target source union

This independent union combines the exact selected source discovery branch
(Core #1492, 2bcecac853c2ecb0e893243a2a51101813d011a9) with the exact
Linux/Android/macOS selected AArch64 source branch
(#1494, b7bb01bbf7df8fe0ab69451b7dd291e1c6043416). Their common source is
#1464. All platform source and retained target evidence paths are imported
as exact immutable bytes; shared CI/manifest/support entries are combined
additively and source support contract is freshly regenerated. The old
source-only discovery and ordinary tool catalog are unchanged.

Existing Android and macOS target physical evidence continues to refer to
its original exact source branch, not this combined source. Local
regeneration of same objects, source gates or host reference tests must
not be described as a new physical target run, installed native MCP or
full production qualification. The separate cold/HCL2 source branch is
not silently imported or treated as matching this union.
