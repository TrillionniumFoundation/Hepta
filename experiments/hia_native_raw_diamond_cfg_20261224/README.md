# Actual variable-identifier canonical raw HIA diamond CFG → native HCFG6401 → A64 target

Separate explicit pure 4-block acyclic diamond source profile.
Canonical v1/v2 explicit block parameters, LF and single spaces;
two u64 parameters, one unsigned compare.eq/ne/lt in entry,
both branch arms one add/sub/mul wrap operation, two-u64 parallel
edge transfers into a common join with one pure arithmetic op
and return of any available u64 slot. Variable ordinary ASCII
module/function/parameter/SSA/block names 1..128 bytes, existing
8192 raw source byte cap. No v2 shorthand/general grammar/default
admission change. Original ordinary parser and Core verification
remain independently mandatory. Native raw DFA token events select
name spans and opcodes, unchanged transitive prior lexical/pair/
scope Core bodies fold exact raw names and native requested slots;
separate native local, whole-function definition and block-label
scope, native typed operation/branch/jump/return descriptor then
all 132 HCFG6401 packet words. Caller-relayed state/table remains
unauthenticated and never grants admission. Host byte packing
merely relays actual native words, no host operation/operand/edge
selection in actual packet. Original #1602 pure HCFG6401 packet
serializer is the independent ordinary oracle only.

Exact historical #1702 stock host direct native compiler (not B3)
and unchanged original HCFG6401 authored source
`c33c88273eb2dde5ea2dccf3c5e64559e912276bbd256aba49150d16d2b09fe7`
as actual x64-host native foreign-buffer lowerer producing A64 words.
Actual frontend Core
`90486a8892201d35f54df55576ced67c38d010a0b21784d700c070ba080222b3`
and actual original lowerer Core
`ded1c12303367bf935953d7c365f73e027571771387a866f0740648c03adb541`.
Two exact same-object emissions each, 94,711 and 62,633 actual linked/
loaded text bytes before/after, all 87/109 exact stock CALL32 patches
independently checked. Source, image and exact scope prior provenance
pinned. Original full foreign-buffer call result word, input/canaries,
untouched output trailing bytes and workspace checked.

First complete original 20+3 owned native source stage PASS:
- 154,791 actual scalar frontend/descriptor native calls + 22 actual
  native lowerer calls, 28 raw streams, 18 exact native complete
  packets compared against original ordinary HCFG6401 oracle,
  666 actual ordinary source-map name intervals. 951 lexical and
  lookup streams, 2,807 complete raw pair streams. Six raw grammar
  refusals (five ordinary-valid outside subset) and four original
  ordinary-invalid semantic cases rejected. 29 actual source/
  packet/descriptor/forged state controls total, including four
  original lowerer no-write malformed packet controls and exact
  direct raw count/identifier cap controls. Two full 128-byte
  late-distinguishing identifier source cases.
- 18 actual 1,056-byte target code outputs (64-byte original private
  frame) emitted by native original HCFG6401 lowerer, no host
  target assembler. Actual original ordinary VM 57 cases per source
  retained for independent target readback.

First complete independent target stage PASS:
- All 18 complete actual native lowerer text byte streams equal
  the independently assembled original HCFG6401 reference text
  (the latter never packaged or executed as the actual target).
  252 direct independent supplied-word block path/guard/parallel
  edge/return bitvector UNSAT queries, original 5,000ms each,
  pinned system Z3 4.13.3.0; explicit private frame/closed
  A64 instruction subset and restored stack on return. No universal
  machine/whole-language or formal memory-safety claim.
- All 18 actual A64 QEMU target owners under exact original caps
  PASS 1,026 guarded actual integer ABI calls matching ordinary
  VM values. Ordinary actual public symbol retained; actual native
  words only packaged as ELF (host object container explicitly
  retained), full linked and actual loaded subject text before/after.
  10 CPU seconds, 256 MiB AS, 8 MiB stack, 16 MiB file, 32 FDs, zero
  core, 5s readiness/20s wall guest alarm, exact host+guest readback.
  No resource refusal occurred; first would stop rather than retry.
  Exact machine/proof queries/generated objects and gate receipts
  retained in compact archive.

Reproduce in exact historical #1702 source checkout:
```
python3.12 -I -S -B author.py --source-root <exact1702> \
    --prior <exact1778-front.hepta> --check
python3.12 -I -S -B qualify.py --source-root <exact1702> --output <fresh>
python3.12 -I -S -B target.py --source-root <exact1702> \
    --receipt <fresh>/report.json --receipt-sha256 <actual-sha256> \
    --tool-root <pinned-rootless-cross-toolchain> --output <fresh-target>
```

No physical ARM64, timing, native B3, installed, default routing,
agent/service/production or inherited current combined source/cold
qualification claim. #1799 current original cold remains separate.
