# HIAL64R1 — native HIA AArch64 relocatable pair linker

Independent explicit experiment on exact #1622
d913da2e27c8b658ff13b32136ea2cf3bbe5ae3f/tree
e34c1116fccd6db25ceb0c48bcb5fc7ba2fe2ac2. HIALNK01 stock x64
module linker, HIAA64O1, HIAA64R1 and default/installed/owner routes
unchanged. Actual HIA linker consumes two complete exact objects from
previously authored typed pure graph; it does not consume a hosted ELF
projection or pre-resolved text. Closed input is four u64 framing words:
HIAL64R1, caller length, callee length, reserved zero, then original object
bytes. Caller and callee are the original exact HIAA64R1 and HIAA64O1
288-byte pure A64 function layouts, each fully bounded. Native validates
complete ELF headers, null entry, exact seven section records, flags,
section-name table, symbol/string tables, padding, defined/import symbol
names/indices/size/visibility, one R_AARCH64_CALL26 with zero addend,
matching external name, one aligned zero immediate BL placeholder and no
other BL in either body. All validations before output/workspace writes.
It copies the exact caller and callee bodies, applies the native computed
CALL26 displacement and emits closed merged two-function ET_REL with no
remaining relocations or undefined symbols. Native writer owns all layout,
header/sections/string/symbol/padding and relocation patch bytes. Host
framing and independent object/source/semantic checking remain explicit.
This is a finite resolved relocatable image; not general ELF linking or
an independently native final executable/runtime/loader.

Actual native HIA linker source39f4d500… Core3f165b18…,13 functions,
216 blocks,924ops. Direct A64 helper143760B, glibc DSO198704B,
14 spans/124 internal calls/13 abort calls, sole f0 export and GLIBC_2.17
abort. Complete actual link byte/ABI/NX/RELRO/NOW audit, byte-identical
independent repeat. Full exact published #1622 inputs A/B caller1048B
and matching callee984B. Actual native resolved pair objects:
A1312B SHA10cb2dc069b6910a3ee34c034b60b2c2c68cb3802f0986cc8e7c15a25929e4dc;
B1312B SHA788834c5db5efdf1ff01844dc72bdd146d0620a3b857e9aef018f8aa254e59c8.
Actual CALL26 offsets72/48, signed displacements216/240, 1144 complete
nonrelocation bytes equal to original inputs, both complete merged bodies
1152 bytes equal to independently earlier genuine GNU resolved target text.
Both actual resolved objects and helper independently repeated exact bytes.
22 actual helper calls per recorded campaign:2 positive,20 genuine malformed
object no-write refusals including malformed framing, truncation, reversed
objects, machine identity, section alignment, undefined symbol index,
relocation kind/addend/offset, incorrect placeholder, extra caller/callee
BL, unmatched import, visibility, section-name/null-entry damage, wrong
callee size and invalid defined name. Retained original first campaign;
last invalid-name control label corrected (its bytes were always invalid
defined name, not a duplicate-name mutation); full repeated exact campaign.

Genuine GNU static link attaches independent observer harness only, no
relocations remain in HIA body. Actual ELF22080B SHA
984c938cc01e30c25006ca0077f042c54bf56ee52e5b81fe87c3f5e0467aaa18.
All native resolved bodies match real linked and complete RX-loaded bytes
before/after. Independent supplied machine body4 all-input UNSAT results,
2 arithmetic mutant SAT and2 wrong-target controls refused, not executed.
Fresh196/196 QEMU cases, integer x0/x18/x19–29/SP and8 complete RX private
mapping records,24 actual map-parser controls. Original host/guest CPU10/
AS256MiB/STACK8MiB/FSIZE16MiB/NOFILE32/CORE0 and alarm20/wall20 unchanged;
exit0/stderr0. Initial independent target-driver import resolution failed
before any target setup, corrected only explicit source module binding;
subsequent fresh target and repeat same ELF pass. Independent persisted
readback all22 helper calls, four original objects, two actual native
resolved pairs,20 no-write,4 UNSAT,196 actual target cases and8 RX ranges.
No physical ARM64, Mac/Android, general compiler, production or authority
qualification. DENY_ALL.
