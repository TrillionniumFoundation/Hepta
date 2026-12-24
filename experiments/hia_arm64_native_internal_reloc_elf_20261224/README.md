# Detached HIAA64I1 native two-function internal CALL26 serializer

Distinct explicit experiment: one public caller and one defined
callee, local hidden STT_FUNC or public STT_FUNC. Both source bodies
are exact prior actual native A64 module words; one aligned internal
CALL26 placeholder (0x94000000), no undefined symbols/imports,
additional BLs, extra relocations or arbitrary addends. Independent
packet with ten little-endian u64 fields: magic HIAA64I1, version1,
alignment16/32/64, two ordinary ASCII name lengths1..128, caller and
callee lengths (nonempty aligned, total<=2464), caller-relative site,
callee-public flag0/1, zero addend. Original names and two complete
raw code bodies in caller/callee physical order. Packet <=2800,
output4104, workspace8. Preflight validates entire geometry, names
and lack of duplicates, exact zero BL placeholder and no second BL,
before any output/workspace store; unsupported returns 0xfffffffd.
Native code computes ELF header, seven section headers, mapping
symbol, local/public partition and string ordering via lexical
comparison, both ordinary function symbols, exact relocation with
computed defined target symbol index (type283, addend0), raw text and
padding. Host packs only names, metadata and existing raw machine
bytes. Independent stock writer is reference only, never a target
producer. Original HIAA64O1/M1/M2/R1 and all ordinary gates unchanged.

New HIA source11 functions/86 blocks/495ops; direct manifest-bound
A64 helper object74976B SHA
aa07599962d8b2ff7efc977d35d1d8e08ffed942d72fbb89e5965417623fc872,
actual native DSO133080B SHA
bf4e6a4a2f3d842a9715f39ae5c8c1d55d1bd48a0b018cc72d9efb2f91d677d3.
Two identical direct builds and links, independent12 body spans,
70 internal BLs,11 abort BLs; sole f0, GLIBC_2.17, RX/NX/RELRO/NOW
and unchanged original foreign1MiB manifest. One independent bounded
geometry/site UNSAT obligation. This serializer checks format, not
general instruction safety; independent source proof required.

Exact prior two graph sources and four actual independent native
module objects under hia_arm64_authored_modular_pure_20261224/evidence:
publication file digests pinned, actual canonical Core, native source
packet, raw two-body lowerer output, four actual original object
container receipts, exact previous linked text and all four original
all-input proofs rechecked. Old prior source parser status is its
published byte cursor864 (not zero); initial readback assumed zero
before any execution and refused, corrected to check exact published
status/cursor and matching every old raw input/output/work hash.
No prior target rerun. Source bodies288B each, original BL sites72/48.

Actual native serializer outputs: both distinct previous source graph
pairs, both callee visibilities, original lexical names or explicitly
reversed-order export aliases (labels only, unchanged source bodies,
no claim that original Core had alias names), align16/64: 8 actual
complete objects1336/1352B. Full stock ELF byte equality, exact
public/local visibility, sorted string table, exact relative text
and defined internal CALL26 symbol index. 20 actual raw malformed
controls including wrong magic/version, invalid lengths/layout,
wrong visibility/addend, invalid/duplicate names, wrong/extra BL
placeholder, truncated/trailing and wrong output/workspace extent,
each atomic no-write 0xfffffffd. 28 original-cap native helper
calls all valid terminal exit0/stderr0 with source unchanged and
loaded HIA/glibc whole text before/after/ABI guards.

Each actual native output—not hosted reference—is independently
statically linked under the unchanged original wide scalar observer.
Eight real ELF links, two full symbol ranges each; only actual BL
relocation changed four original bytes, exact rest of complete text,
actual relocation reaches defined callee; linked body bytes equal
previously qualified linked source body, 16 all-input source proof
results on actual new linked text. Independent actual target
QEMU ARM64 integer value/GPR/x18/SP/LR and entire loaded text
before/after checks: local callee49 original entry cases per module,
public callee98 original entry+callee cases, total588 real calls.
Original host and guest exact CPU10/AS256MiB/STACK8MiB/FSIZE16MiB/
NOFILE32/CORE0 readiness and release, all eight target exits0/stderr0.
Independent persisted readback of 36 exact resource receipts,
8 complete object/link/semantic results, 20 refusals,588 actual
value/ABI records and16 semantic proofs; no additional execution.

Distinct HIAA64I1 only; does not rerun or infer completion of
the #1749 HIAA64M2 resource-refused gate. No arbitrary instruction
verification, multi-reloc, external imports, general link or
self-host, physical ARM64, Mac/Android/Windows, performance timing,
installed/default/production claim. Public archive retains exact raw
new inputs, output/workspace, object bytes, link/target receipts,
old pinned source input and new direct helper bytes; large static
executable bodies private, no public complete raw custody claim.
DENY_ALL.
