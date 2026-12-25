# Branch-consolidation precondition, read-only

GitHub branch enumeration terminated after 14 pages, returning
1,287 distinct observed names including main, with no duplicate
names. This is a paginated live observation, not an atomic ref
snapshot. Branch names are not branch-head identities.

The exact source/wheel audit commit ad929bfb6a8b7f81f5be6db2cefbec2be349e83d
was compared to the observed main
62649f3b05e84ef1309837de52958ca6df8fb923. The connector reported
247 ahead, 4 behind, diverged; merge base 17a779bd834e64f50acdef296e2813e9d23daea1.
The per-file result was capped at 300 rows, not a full diff.

Before any final branch retirement, independently freeze exact
branch-head IDs and ancestry, classify each branch's not-yet-retained
patch/evidence, reconcile actual source conflicts against a verified
native candidate, retain every unique required result and establish
the final original source/installed/cold/native-delivery gates.
Only then is final main consolidation meaningful.

These observations authorize no merge or deletion, and the current
native delivery remains incomplete. No reference changed.
