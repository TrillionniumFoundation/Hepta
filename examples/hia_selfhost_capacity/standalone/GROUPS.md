# Verify complete compiler bodies in public-size groups

[The public frontend](../../../hepta/hia_agent_assembly.py) rejects each
of the three assembled compiler sources as a single request. The previous
[whole-document study](FULL_SELF_CHECK.md) measured which limits apply.
Here the public limits are left at their shipped values throughout.
An HIA program creates small checkable groups. The sole machine-code input
after checking is the reassembled complete Core.

## Reproduction

Use the checkout root, Python 3.12 and the Linux x86-64 directory from
[profile.sh](PROFILE.md). Set PROFILE to its output directory.

```bash
set -euo pipefail
D=examples/hia_selfhost_capacity/standalone
python3 -IB "$D/groups.py" "$PWD" "$PROFILE" | cmp - "$D/group-check.json"
```

[groups.py](groups.py) checks the [HIA partitioner](groups.hia.inc) with
the public frontend, assembles it from both source and canonical Core and
compares the images. Only the fixed HIA tools including this partitioner
run. No synthetic group is compiled to machine code or executed.

## What a partition means

The fixed, regular v1 sources use a single line for a declaration,
followed immediately by its entry block. Function names are unique.
The native partitioner indexes the bodies and identifies direct call
targets. Its output is a sequence of three little-endian u64 fields
(first index, exclusive upper bound, byte length) and that many bytes
of v1 text. A group contains up to 135 original bodies and 9,400 lines
of original functions, followed by the declarations needed for calls
outside that range. The largest group here has 183 functions including
imports. The largest group source occupies 419,189 bytes.

For the observed imports the declared effects already include trap.
An import is represented by its original function header and entry
declaration followed by a synthetic user trap. This representation
lets the public verifier check the caller using the unchanged callee
interface. A trap body by itself says nothing about the implementation.
An outside callee without that effect would require a different
representation. The independent Python planner includes the whole
callee in that case. A mismatch with the native plan stops the check.
No such import was needed here.

The checker performs five comparisons.

1. A separate Python pass computes the grouping and dependency closure
   from the original text. It must match **all** bytes of the HIA plan.
2. Every original body must be present in order, without edits, exactly
   once as a real body. Both public assembly admission and public Core
   admission on the resulting JSON must succeed for every group.
3. Every import must have a real definition. All its declaration fields
   including parameter names, effects, return loans and entry name must
   match. The current [Core body checker](../../../hepta/hia_program.py)
   checks each function against a map of immutable callee interfaces.
   Its inputs for the checked body are thereby preserved. A future
   whole-program check depending on callee bodies would require a new
   composition argument.
4. Reassemble only the real functions and serialize them in original
   order. Compare all bytes with the HIA reader and HIA canonicalizer
   working on the unpartitioned text. Check the earlier, independently
   recorded Core digest as well.
5. Feed the reassembled Core to the full HIA backend. Compare the entire
   executable with the original build, including the startup parameters.

## Observations

| Source | Groups | Real bodies | Imported declarations | Internal / external call sites | Core bytes | Image bytes |
|---|---:|---:|---:|---:|---:|---:|
| Bootstrap | 2 | 126 | 40 | 1,355 / 460 | 1,168,850 | 628,752 |
| Ordinary | 9 | 951 | 375 | 6,653 / 4,593 | 8,139,282 | 4,221,311 |
| Wide | 9 | 951 | 375 | 6,653 / 4,593 | 8,139,466 | 4,221,322 |
| Explicit full | 9 | 952 | 375 | 6,654 / 4,593 | 8,140,916 | 4,221,872 |

[Receipts](group-check.json) include ten negative controls, including
missing and overlapping ranges, a declaration substituted for a real
body, an independently admissible change to a formal name, truncated
frames and a wrong final reference. The bootstrap also passed the
public single-document path and the two routes agreed. The other three
still report E_HIA_ASSEMBLY_LIMIT on a single request.

This protocol relies on the public Python verifier for body semantics,
Python for comparison and recomposition, the restricted source shape,
and the pinned HIA tools. It supplies a reproducible check for these
programs. It does not establish an unrestricted public module system,
prove native execution equivalent to Core, or remove the first seed.
