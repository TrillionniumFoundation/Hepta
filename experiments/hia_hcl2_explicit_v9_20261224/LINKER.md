# HCL2 callable native linker and actual v9 target observations

The original HCL1 linker source is reproduced byte-for-byte, then a separately
selected HCL2 callable-only linker is derived with explicit HIACLLN2 frame v2,
HIACLAB2 descriptor v2, HCL2 ELF flag and v2 namespace. Old and stdio frame
magics are rejected; no stdio authority is claimed. Original per-object/graph,
section, relocation, typed interface, resource/size and no-cycle rules remain.

The native HIA linker compilation uses the exact original Direct backend. Its
16MiB private linker scratch contract cannot be exposed through the normal
1MiB borrowed-byte wrapper. The private test fixture changes only the
existing internal slot-entry symbol binding/visibility on a disposable ET_REL
(no instruction or normalized relocation change); exact text and all
relocations are independently compared. The sealed shared compiler is then
loaded and actual HIA linker calls performed against retained exact HCL2
objects. This is not an installed or public ABI. A first private visibility
attempt with a still-hidden symbol failed before native linker entry; its
corrected fixture exposes only the selected test symbol, no gate change.

```sh
python3 -B generate_linker.py /absolute/Hepta
python3 -B qualify_linker.py /absolute/Hepta /absolute/prior-producer-fixture /absolute/new/linker-fixture
```

Actual result: 20 native linker invocations, four complete linked callable
targets, 2,062 native target invocations (signed i64, v9 word endianness,
optional allocation including impossible sizes with normal failure, and a
two-object typed call). Every selected input/output canary, complete returned
value, full buffer and original linked-image readback matched. Controls cover
short output/workspace, wrong protocol/version/ELF type/typed entry, missing
and duplicate providers, and disabled stdio. No cold/installed/ordinary routing
or whole-program formal equivalence claim.

## Real large response rejection (retained)

The independently prepared exact four-module NDU advisory response packet
manifest has SHA256
9bd132cf81dc0d0a5351badc8a7669ca02156383715981612f2b4c5377bb43d3,
Core SHA256
b9074e45e4d205c05f2c807f6f4c1785fcae8dfd63ba984a9a04f1912655a37f.
The four actual larger HCL2 native producer calls all refused atomically:
part_0 original reason11 (per-function block ordinal guard), and part_1/2/3
reason68 at EOF (module export-admission boundary). No large object or linked
NDU target was admitted. This is a real remaining blocker despite small
linked-target success. A future revision must preserve unchanged compiler
caps and exact semantics while addressing the independent full source
partition and private scratch-layout issue. The current full-packet script
and actual report retain all source/packet/scratch hashes; larger raw fixture
sources are separate independently authored research artifacts, not fabricated
example payloads.

```sh
python3 -B qualify_full_packets.py /absolute/Hepta /absolute/prior-producer-fixture /absolute/exact-packets /absolute/new/full-packets-fixture
```
