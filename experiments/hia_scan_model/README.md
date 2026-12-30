# Four x86-64 scan objects, from entry to return

[The checker](check.py) models the exported SysV function `both` in the
four Linux ELF objects listed in [the scan ledger](../hia_agent_scan/objects.json).
For a valid immutable byte slice of length 0 through 65,535 the specified
return is a zero-extended u32. The low 16 bits count bytes equal to 10.
The high 16 bits count bytes `b` satisfying `(b & 192) != 128`, including
any such bytes in invalid UTF-8. The count requires no UTF-8 validation.

| Variant | Bytes per group | Batch offset | Tail offset | Export offset | Instructions | Unreachable UD2 | Stack bytes |
|---|---:|---:|---:|---:|---:|---:|---:|
| p1 | 8 | 173 | 1,159 | 1,787 | 325 | 6 | 1,880 |
| p2 | 16 | 173 | 1,507 | 2,135 | 388 | 9 | 2,168 |
| p4 | 32 | 173 | 2,203 | 2,831 | 514 | 15 | 2,744 |
| p8 | 64 | 173 | 3,595 | 4,223 | 766 | 27 | 3,896 |

Offsets in the [record](result.json) are decimal bytes relative to
`.text`. Stack bytes count the deepest point below the incoming RSP,
including saved words and the internal call. The table concerns the
four fixed images. No native program is loaded or called by this check.

## Evidence

The source SHA-256 and regenerated HIA text must agree with the pinned
proposal and ledger. Each object must match its recorded bytes. The
[restricted decoder](x64.py) reads the ELF headers, global function
symbol, raw instructions, immediates, displacements and relative targets.
GNU objdump provides an independent check of boundaries, bytes, mnemonics
and branch targets. No text relocations are allowed. The checker rejects
unknown encodings, uninitialised live words and unmodelled operations.

The model starts at the actual exported entry and checks nine paths per
object. Two valid entry cases cover zero and positive lengths. Three
rejection paths cover excessive length, a null pointer with positive
length and unsigned pointer wrap. The latter three concern only the
wrapper status words. At each loop cut, volatile registers, flags and
unneeded stack words are unavailable. Only the saved stack words,
buffer pointer, extent, index and packed accumulator carry over.

| Transition | Obligation |
|---|---|
| Entry to batch | Initialise index and accumulator to zero and preserve the slice. |
| Batch to batch | Read each consecutive little-endian 64-bit word exactly once, advance by the group width and update both packed counts. |
| Batch to tail | Preserve index, slice and accumulator when fewer than one group remain. |
| Tail to tail | Read one byte at the exact index and add the specified two indicators. |
| Tail to caller | With index equal to extent, return the zero-extended accumulator through both machine returns and restore RBP and RSP. |

The selected branches are proof obligations. The solver receives no
assumptions that those decisions succeed. Each case checks satisfiability
of the input conditions first. The 80 machine obligations cover branches,
postconditions and read footprints. Every decoded instruction appears
on a checked path except the 57 `UD2` sites skipped by proven branches.
All 16 deliberately wrong claims admit counterexamples. They shift the
first read by one byte or omit the high count on either loop step.
Each path digest hashes the ordered four-byte little-endian instruction
offsets. The digest excludes the next cut, which is a separate entry.

## Composition and limits

The group postcondition uses the exact bit-vector lane sums, high-byte
multiply reduction and wrapping u32 arithmetic. The checker replays the
[arithmetic proof](../hia_agent_scan/prove.py), compares its complete
receipt and checks structural equality of 16 lane expressions and the
reduction expression. Its 44 arithmetic obligations and three controls
are separate from the machine checks. Five further bit-vector queries
bridge packed increments of widths 1, 8, 16, 32 and 64 to the two exact
nonoverflowing 16-bit counters. One integer query checks the corresponding
absolute address interval given a nonwrapping valid slice.

To compose the results, take the invariant that the accumulator counts
exactly the prefix ending at the current index, and each count is at
most that index. Both counts start at zero. Independent arbitrary load
values suffice because the model proves their exact read locations,
order and widths. Every group adds at most 64 to each count, every
scalar step at most one. Both steps strictly decrease remaining length.
The handoff happens once, preserves the prefix and never jumps back.
At return the prefix is the entire slice. This induction is an argument
over the checked local results. A proof assistant has not checked the
composition or the model's correspondence to the complete x86 ISA.

Assume standard long-mode integer and SysV calling semantics, an aligned
caller stack with sufficient writable storage, a distinct stable readable
slice, valid code and normal execution without external faults. The stack
and input use separate address spaces in the model. A zero-length slice
permits a null pointer. The decoder, Python orchestration, ELF tools and
Z3 remain trusted. No theorem covers other objects, link-time changes,
race freedom, speculative accesses or the entire compiler.

## Replay

Use the `canonical` object and source directory from
[the scan experiment](../hia_agent_scan), a Python environment with
`z3-solver==4.15.4.0` and GNU objdump (tested with Debian 2.44).
Pass `--scan DIR` when the scan experiment is outside the sibling
directory. All paths in the result are relative instruction offsets.

~~~sh
set -eu
D=experiments/hia_scan_model
"$PYTHON" -IB "$D/check.py" "$CANONICAL" > replay.json
cmp replay.json "$D/result.json"
~~~
