# Detached AArch64 native multi-export ELF serializer (HIAA64M1)

This experiment extends the #1733 native relay, not the ordinary
backend or the original HIAA64O1 singleton. Explicit versioned packet:
eight little-endian u64 header fields (magic, 1, export count, decimal
name width, text alignment, concatenated text length, zero, zero), then
count pairs (numeric ID, function byte length), then exact native
machine bytes. Count 1..16, decimal width 1..4, strictly ascending
canonical decimal IDs of the same width, prefix dag_, alignment
16/32/64, 4-byte aligned nonempty function ranges, complete contiguous
coverage, text <=2464, packet <=2784, output exactly4104, workspace8.
No arbitrary names, locals beyond section/$x, relocations, undefined
symbols or imports. No partial output: preflight validates all rows
before store; refusal 0xfffffffd. The HIA program sets exact object
extent and cursor, zeros only the object extent, computes all seven
section headers and ELF64 LE machine183 fields, serializes numeric
decimal names and complete symbol and string tables, copies exact
input words. The host neither fills target instructions nor produces
the target serialized objects from reference output. This format is a
detached finite experimental contract, not a registered loader,
compiler installer, default authorization or security policy.

Source is 9 functions/71 blocks/425 Core operations; exact direct
foreign-manifest object 54344B SHA f021ca75f2ec57371e1d83cb51d1bd4128ac46cbfa187579ad4983b1cb36f09b.
Native helper DSO 67480B SHA 18b6b36c68a4091e04e69b39a24d55049d2911b072246dc39057d8f2160b7259,
twice-identical direct objects and links, independent 11 defined
machine spans, 67 internal BL and 9 GLIBC abort calls, sole f0,
GLIBC_2.17, RX/NX/RELRO/NOW, original foreign 1MiB ABI.
Original stock HIAA64O1 six selected formatting helpers are reused
at exact pinned source identity, not changed. Six independently
replayed UNSAT geometry/fixed-width numeric vs lexical ordering
obligations; these are not a proof for all HIA execution or arbitrary
machine content. Raw machine text comes only from the independently
replayed exact #1723 native producer, all 1122 original source and
machine all-input UNSAT proofs, five original scalar boundary values
Cartesian product plus 32 original random pairs per graph. No
machine-byte regeneration as input.

Actual 57 native objects (widths1..4, function counts1/2/4/8/16 where
available, all three alignments); 324 export occurrences, complete
object bytes match independent stock AArch64 ELF writer exactly,
independent header/sections/symbols/stringtable/contiguous text
validation. 3 repeated actual equal objects, 27 malformed raw
controls including version/magic, geometry, decimal range/order,
empty/truncated/out-of-range/range-sum, alignment/CAP, unrecognized
relocation extension, each 0xfffffffd and all output/work unchanged.
Total 87 actual native helper invocations, original source guards and
loaded HIA/glibc text pre/post, original exact CPU10/AS256MiB/STACK8MiB/
FSIZE16MiB/NOFILE32/CORE0 host+guest gates.

Actual native serializer outputs, not reference output, statically
linked into the unchanged exact stock observer; full exact text and
all function ranges, zero relocations, no RWX static segments/nonexec
stack, every in-guest function called 57 times with original source
oracle values, 18,468 actual value, integer register/x18/SP/LR and
full loaded text before/after observations; 57 terminal guest exits0,
stderr0 under unchanged original resource caps. Independent persisted
readback of all 144 cap receipts and exact complete object/fixture/
link/source identities, without new target execution. The initial
preflight replay ran unrelated new Z3 formulae first, making prior
solver's exact serialized transcript comparison refuse (before output
directory or target invocation). The corrected preflight replays the
original query sequence first, then new proof; exact original query
SHA comparison unchanged. No target retry after a failed execution.

Evidence includes original native input/output/workspace, native ELF
object bytes, all source fixtures, tool/observer receipts, and static
link identity; large linked target executable bodies remain private
local evidence, no public complete raw custody claim. No physical
Mac/Android/Windows qualification, no full self-host, no FP/vector,
timing or general object/layout assertion; original profiles/caps
and all ordinary paths untouched. DENY_ALL.

Reproduce with exact tool cache and prior harness: run build.py,
run_multi.py and readback_multi.py, each --help for paths; use pinned
Z3 4.15.4 and the original prior source report/archive.
