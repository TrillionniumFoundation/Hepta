# Direct call targets in all 441 x86-64 outputs

The [unified assembler](../hia_unified_x64) reproduced 441 fixed products from v1 and v2 pairs. The [buffer wrapper checker](../hia_native_byte_exports/guards.py) separately checks range and alias conditions. Here the object-level check adds a specific missing condition. A call must go to the expected function's entry, even when several functions have the same ABI.

## Evidence

The [checker](edges.py) uses GNU objdump 2.44 to decode 73,039,118 bytes of code as 10,924,199 instructions. It reads the raw v1 sources and the actual product files. It neither imports the emitter nor loads a product. Both spellings share the same bytes by the paired run.

- 12,891 function bodies are numbered in declaration order. The 234,337 ordinary direct source calls match the ordered callee list separately for every function, including repeated calls. This comparison assumes that the backend emits function bodies and calls in source order.
- Another 24 self calls are tail jumps. For the two observed signatures, the check requires an exact tail return in the source, the specified first entry block, the observed frame allocation, the parameter reloads from the staging slots and a jump back to the instruction following entry setup. These transfers count among the 348,463 direct branches. The checker also verifies that every direct branch lands on an instruction boundary within the same function, wrapper or startup region.
- 467 entry wrappers include 47 named ELF exports. Each wrapper calls its declared target. The other wrappers call the first function. Each of the 75 executable launchers calls the wrapper. Executable headers, the observed empty relocation section in the object profile and a restricted instruction vocabulary are checked. Every decoded instruction sequence ends its region without fall-through.
- Eight negative controls change just a relative displacement. These cover the wrong function, a point inside a prologue, an instruction interior, a different region, a shifted self-tail entry and a launcher bypassing the wrapper. These offline controls skip digest checks and must fail on the indicated structural condition.

This verifies a finite set of static relationships under the layout assumptions. It cannot prove that two same-signature bodies implement their labels, that the correct values were staged, that an intra-function branch represents the intended source branch or that a return address is intact. Dynamic memory, instruction semantics, system calls, CPU behavior, linking and program correctness need separate evidence. GNU decoding is trusted here.

## Reproduce

Use the pinned input checkout, CLI and native-pairs.jsonl from the [paired run](../hia_unified_x64/README.md). Use Python 3.12, Linux x86-64, GNU objdump at /usr/bin/objdump and a fresh private working directory. Run from this directory.

~~~sh
set -eu
umask 077
python3 -IB collect.py "$ROOT" "$BIN/hia-x64" "$W/native-pairs.jsonl" "$W/images"
python3 -IB edges.py "$ROOT" "$W/images" "$W/native-pairs.jsonl" > "$W/edges.json"
cmp results.json "$W/edges.json"
~~~

[The summary](results.json) includes a digest over the per-file counts, path and object digest in ledger order. The code checks the input and object digests before normal inspection. Recompute the report after any change to the pinned assembler or ledger.
