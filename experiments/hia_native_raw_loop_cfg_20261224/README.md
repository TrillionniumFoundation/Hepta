# Explicit native raw countdown-loop CFG to HCFG6401 and A64 words

This standalone source/target-data experiment extends the preceding canonical raw
diamond profile to a cyclic, four-block exact raw HIA grammar. It uses the same
stock native x64-host compiler and unchanged HCFG6401 lowerer as the original
AArch64 authored pure CFG profile. It is not a B3, ordinary/default CLI, installed
or production claim. Ordinary full parser, typed Core verification and source-map
comparison remain mandatory.

The canonical v1/v2 source has three u64 entry parameters, passes them to a loop
header, computes compare.ne(count,0), passes three u64 on the true edge and two
on the false edge, computes count-1 in the body and transfers the simultaneous
swap (y,x,next) on the backedge. At exit it forms x*1000 and one independently
selected wrapping add/sub/mul of two prior u64 slots, then returns any of its five
u64 slots. Every explicit ASCII identifier is 1–128 bytes; 8192 raw bytes maximum;
no v2 star, whitespace normalization, generalized constants, effectful operations
or arbitrary CFG admitted. The fixed countdown and swap are intentionally a strict
profile; other ordinary-valid loops are refused. Caller-relayed scalar states
remain unauthenticated and convey no authority.

Native DFA raw byte transitions yield exact identifier intervals and selected
final arithmetic opcode. Exact inherited native lexical/name and pair equality
folds resolve all formal/entry names, block labels, global SSA uniqueness and
local references. HIA-native block descriptor checks require exact countdown
and swap references, all typed edge arguments and exact halt return range. The
native packet projection emits 132 HCFG6401 words from these descriptors, not from
the host serializer. The host relays raw bytes/observed scalar states, and only
then compares independent original ordinary Core/profile serialization and
map offsets. Actual native lowering returns 1056 A64 bytes, with complete input,
output, workspace and loaded text checks preserved. No host target-word selection.

Actual source run: eight raw v1/v2 inputs with short and exact 128-byte
identifiers, all eight native packets independently exact, 376 original source map
spans, 671 native lexical/lookup streams, 2958 exact pair comparison streams.
The source receipt preserves trace digests, map spans, packet and native words,
controls and 1328 ordinary VM result cases with count 0–64. Four original malformed
packet/no-write controls and malformed native-state/name/descriptor controls
remain. Source owner completed under the unchanged 20+3-second budget.
Exact historical source commit 5eeb378bf008d70921eef9cae3702146a9a755a6,
tree ac8903994ea8e0fb5646b56dea26416c9cecf88b. Front source SHA256
6a622ef79c2fa9989cc723ee81a3fd9c09d4c6252cea43d556b923d88953bad9.
Original lowerer SHA256 c33c88273eb2dde5ea2dccf3c5e64559e912276bbd256aba49150d16d2b09fe7.
Native source report SHA256
4da64fc1adc33c8e8239801a32f0123bfd1b8c1cedd0695330eb52a0b1534975.

Separate static proof decodes actual native words, including MOVZ/MOVK constants,
frame, exact branch guards and simultaneous parallel edge transfers. Actual
pinned Z3 4.13.3.0 resolved 136 local block/guard/edge/return BV obligations UNSAT
under the original 5000ms solver timeout. All eight actual lowered text bodies
equal an independently assembled original mnemonic reference, never used to
produce actual target text. Static report SHA256
59faaa9111716b67c28ca5f9b7e1808df95c1999f7a0839a4cc4b5cd806be848.
This is local transition proof, not whole-loop general termination proof.

**Actual target NOT RUN:** the existing 3.5 GiB free-disk preflight refused before
any QEMU process launched. No retry, cleanup to work around refusal, or cap
change. Static assembly/proof is a separate nonexecuting observation and does not
substitute for target execution. Target harness retains the original CPU,
address-space, stack, file, FD, core, readiness and wall caps; no target ABI
claim, physical target claim or whole-source admission. A new sufficiently
provisioned independent run is required.

Reproduce with exact source and prior frontend references:

    python3.12 -I -S -B author.py --source-root <exact-1702> --prior <exact-1778-front.hepta> --check
    python3.12 -I -S -B qualify.py --source-root <exact-1702> --output <fresh-source-run>
    python3.12 -I -S -B static_proof.py --source-root <exact-1702> --receipt <source-run/report.json> --receipt-sha256 <exact-sha> --tool-root <pinned-tool-root> --output <fresh-static>

Original target harness has the same explicit arguments as static proof. Its
actual result here is the recorded preflight refusal. Original exact VM source
and ordinary gating are unchanged. The historical source's prior cold results
do not qualify this new experiment or repository tree.
