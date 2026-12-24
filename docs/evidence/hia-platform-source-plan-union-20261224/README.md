# Same object bytes on integrated source

The candidate union source imports exact #1494 platform implementation
and exact #1492 source reference discovery. Initial combined focused
source tests passed, but the actual source gate refused stale generated
common language registry JSON/Markdown because Linux AArch64 now has an
explicit v9 Core and four word operations. The original generator is the
source of truth; regenerated registry changes only those declared Linux
AArch64 support fields and its digest. Existing Mac/Android scalar and
ordinary MCP tool schema are not widened by the registry change.

The actual source-only object regeneration on the union reproduces the
same three object digests previously observed on the separate branch:
Mac direct Mach-O, Android direct ELF and Linux AArch64 ELF. No new
physical target run is implied. Historical target evidence remains
pinned to its exact prior source branch; the actual union report records
device execution qualified false and production activated false.

## Subsequent syntax registry boundary audit

The original language registry suite also exposed an inherited stale
expectation: terminal bare carriage return at EOF was advertised/accepted
by metadata and one test, while the existing hosted and native assembly
frontends already reject this tokenization (v1 normalizer is a distinct
unchanged passthrough, not semantic admission). The union changes
metadata and inconsistent test expectations, not the original parser
policy. LF, CRLF and an unterminated final line without CR remain admitted;
bare CR is rejected. Actual 36 strict language/assembly tests, including
two native development frontend tests, pass. The official complete
derived source writer replayed 100 stages and 260 outputs; it updated
the current MCP author source identity, semantic support hash and
support contract. Final source gate passes; no tool catalog schema or
default selection change. The independent final object regeneration
after these changes exactly matches the retained three-target report
(SHA256 e6cbc0a0733a1300d6b781774730a4fbf145c1cf7367da1c63e21327095d42b5).
