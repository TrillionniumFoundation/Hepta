# Exact HIA physical UTF-8 coordinate source: stock AArch64 parity

This independent experiment emits the unchanged `#1721`
`coordinates.hepta` on the existing stock AArch64 object producer
from the exact #1702 tree. This is **not** native self-hosted A64
compilation: the stock object producer is the existing host Python
implementation. No external assembler produces the HIA object.
GNU cross tools compile only the bounded observer and link the exact
HIA object. Two object emissions must match. The static verifier checks
the complete object text against the final linked bytes except exact
CALL26 relocation patches to known targets, the six stock local body spans and four exported stub spans, closed HIA import inventory, one RX
load segment and non-executable stack. The observer compares all
subject text bytes to linked file bytes before and after exercising its
exports using full-u64 scalar ABI guards (stack, x18–x30, return).
The observer is not a complete formal ABI proof.

The original `_source` is independently consulted for complete physical
source acceptance. Accepted rows use strict decoded Unicode scalar
boundaries; query positions inside multibyte scalars return three
zeroes. The actual ordinary v1/v2 source-map and diagnostic columns
are checked against these same independently derived coordinates.
Rejected streams supply no coordinate map and partial observations
cannot establish source validity. The fixture contains raw bytes, not
native state; the guest feeds every byte in order to the actual HIA
state step. Separate 1 MiB and overflow owners preserve original bounds.

Reproduce with Python 3.12 in the exact #1702 checkout:

```
python3.12 -I -S -B <this-directory>/qualify.py \
  --source-root <exact-1702-checkout> \
  --coordinate-source <exact-1721-experiment-directory> \
  --tool-root <pinned-rootless-cross-toolchain-root> \
  --output <new-output-directory>
```

The guest processes retain the earlier real QEMU A64 numerical
experiment's resource caps (10 CPU seconds, 256 MiB AS, 8 MiB stack,
16 MiB file, 32 FDs, zero core size; 20 seconds max wall, guest
non-dumpable). No cap enlargement, no physical ARM64 or timing
claim, no default source-map routing, no platform release/production
authority, no installed path, no added-tree cold qualification and
no complete HIA rewrite claim. The earlier #1721 x64 direct B3
evidence remains separate.

## Actual observation

All five capped guest owners passed on the exact source. Total
2,349,730 guarded u64 calls; 295 normal streams (214 accepted/81
refused), all 11,264 representative next-byte/suffix streams (595
accepted/10,669 refused), six line/count-limit streams (three of each),
and two source-size streams (exact 1 MiB admitted, one additional
byte refused). The guest compared 29,428 queried positions, including
3,016 ordinary assembly/diagnostic boundary matches previously
computed by the independently pinned reference; 22 full-width invalid
controls passed. No partial refused maps are claimed.

Two stock emitted object bytes agree at SHA256
`a95827fc7db0331a4ab9f450442cb6d0688d27a979956ae21c15298892c494c0`.
Actual statically linked image
`83df53f26ec1cc9b8fefdc8d05f4eba4a4a74db2aa3a1eb40288b140c77face3`.
Exact 17,740 linked loaded text bytes, including 33 verified CALL26
relocations (27 internal and six existing checked-trap abort targets).
Every actual call verified the full returned u64 and/or carried guest
native state with preserved callee registers, stack, and return; no
actual trap branch taken on this domain. The standalone evidence is
the exact successful report (including owner host caps and fixture
hashes); both Python entrypoints refused optimized execution.
