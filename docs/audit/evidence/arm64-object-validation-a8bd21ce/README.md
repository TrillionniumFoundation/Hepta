# Independent supplied ARM64 object validation

This evidence binds frozen Hepta source `a8bd21ceda8a5ff07501f7db2b34221ecd9c2326` and tree `bdd32159bdc414df2f89a407f6065135557a06c1`. The finite validator checks supplied Mach-O/ELF bytes against one admitted unsigned scalar Core function without importing or invoking a producer. Equivalent noncanonical code is accepted by independent semantics.

## Qualified observations

- The exact-source strict gate passed 20 tests, the original resource classification gate passed 5, and the core-only/source-contract checks passed.
- A real sdist was built into a wheel and installed into a separate directory. A fresh isolated consumer, with producer/checkout imports and subprocesses blocked, independently validated the two retained supplied objects. Each generated five original SMT obligations. Full proof JSON and exact Core/object input bytes are included.
- A matching fresh cold replay passed 11 outer and 5,049 nested checks in 79.162198210 seconds under the unchanged original 180-second qualification and 3-second cleanup limits. Source bytes remained unchanged.
- Original official formal run 48900930145 succeeded on the exact source, including the 20 ARM64 controls. Full Core run 48900930171 was still in progress when this snapshot was published.

## Preserved failures and limits

The original independent feature's Core CI failed the exact source-distribution resource inventory assertion. This forward port explicitly classifies the new source-only guide while preserving the original exact-set, cardinality, disjointness and byte checks. Original failure records remain failures. A first patch context check also failed before editing or executing qualification; the corrected forward port is distinct.

Earlier source/package records retain their historical `current_cold_qualified: false` fields. The later matching cold result is a separate record. No result is reassigned across source trees.

This is a finite supplied-object proof, with Python models/checker and Z3 trusted. It performs zero ARM target executions and adds no ARM MCP/execution profile. Final linked and loaded-byte correspondence, the full ISA/ABI, checker soundness and whole-language safety remain outside this result. Full original local artifacts and official logs remain retained; published raw hashes identify those observations without rerunning them.
