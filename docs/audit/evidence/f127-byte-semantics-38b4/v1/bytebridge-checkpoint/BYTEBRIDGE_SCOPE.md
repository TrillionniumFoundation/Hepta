# f127 little-endian byte-array trace refinement

## Completed result

Five new Lean modules establish 48 printed theorem dependency records on top
of the unchanged execution checkpoint `79db4a013f4b26d15c4ac2f8011054b3b64bdd5f`.
All thirteen earlier Lean sources, including both original partial-memory
models, remain byte identical. Each selected invocation used the original
60-second qualification and 3-second cleanup, returned zero, and recorded
complete cleanup and kernel ECHILD. No HIA or generated target was executed.

The dependency sets contain only ordinary propext, Classical.choice and
Quot.sound, or no axioms. Choice also occurs in independent geometry and
masking lemmas. There are no new user axioms or accepted sorry/admit,
native_decide, Lean.ofReduceBool or Lean.trustCompiler dependencies.

| Module | Actual successful attempt | Dependency records |
| --- | --- | ---: |
| HiaF127LittleEndian | littleendian002 | 9 |
| HiaF127ByteTrace | bytetrace001 | 7 |
| HiaF127ByteEffect | byteeffect001 | 16 |
| HiaF127ByteLoads | byteloads002 | 7 |
| HiaF127ByteExamples | byteexamples002 | 9 |

## Mathematical connection

LittleEndian implements store8 as eight consecutive updates using the
original partial-byte-memory writes operation. Original read64 returns the
word modulo 2^64, or exactly when bounded. Outside bytes and separated
eight-byte windows are unchanged.

ByteTrace lifts the relation to finite lists of bounded writes. Each
observation window must equal, or be fully disjoint from, every written
window. A mathematical partial-overlap counterexample explains why point-word
memory cannot be equated to byte memory at all addresses.

ByteEffect discharges those conditions for all eleven actual f127 stores:
ten stack words and one result word. Values are bounded, stored addresses
do not wrap, and all eighteen observation heads are safe. Every prefix
refines byte memory. All argument and workspace bytes and result bytes
eight through fifteen are unchanged. The final eight-byte result equals
the original partial-memory read32, and the saved budget is read back from
its encoded stack bytes.

ByteLoads connects named states to actual decoded execution through step
41. Every memory-read head before step 41 belongs to the safe windows, so
every actual load agrees with read64 of the byte memory after preceding
stores. This includes probe, argument, workspace, frame and return reads.

ByteExamples supplies an instance initialized solely by store8: the word
0xfedcba9876543210 yields 0x76543210. The eight-byte result write clears its
upper four bytes and preserves the following eight A5 bytes. Return PC,
restored BP, final SP and every actual load relation are proved. The high
four zero-byte statement here is a concrete instance; a separate general
byte-level zero-extension lemma is not claimed by this checkpoint.

## Actual bytes and premises

The unchanged decoder binds 227 bytes with Git
`a1c23c521c0db4dfc2c2275d04a728d528c7c845` and SHA-256
`02bf0e8cd03618649a9a68678ba67c6da769401fd48cc54e563b098c732f93ab`.
The complete bytes equal object1 interval [261208,261435) and linked ELF
interval [718856,719083), in the original 720896-byte artifact. There are
44 decoded instructions and 41 successful steps.

Premises retain EntryReady, exact argument/probe/return values, bounded
registers, eight initialized source bytes, index+8<=length, sufficient
depth/stack budget, and nonwrapping separated stack/argument/workspace/result
regions. The debit is 0x60001 and the frame is 752 bytes. Budget is not fuel.
Earlier four UD2 results are unchanged. The new per-load byte connection
covers success, not a complete byte-level exception model.

This finite observational refinement is not a general x86 decoder,
hardware page/permission or physical-aliasing model, OS exception theorem,
general partial-overlap equivalence, or compiler/emitter/loader proof. It
grants no cold, installed, whole-language or self-hosting qualification.

## Originals and failures

Three new failed attempts remain intact: littleendian001 lacked an explicit
offset-zero inequality; byteloads001 lacked membership simplification;
byteexamples001 needed a definitional address change before its rewrite.
No theorem statement or premise was weakened. Exact correction diffs are
retained. ByteLoads is reproduced from its retained v1 generator plus the
explicit v2 diff, not from the old generator alone.

READBACK.json records every selected source, import, output, dependency set
and attempted outcome. MANIFEST.json reconstructs all original attempt
inputs, checked imports, raw streams and failures from full content-addressed
objects. PARTS.json and ORIGINALS.part*.b64 reconstruct the deduplicated
archive; all expanded contents were reread, not merely archive metadata.

The reader rereads all 809 fixed proof-tool files against the explicit
byte-bridge before snapshot and earlier execution after snapshot. Content
and resolved nine-field physical records must match. It does not assert
unknown historical symlink-alias inode identities. It invokes neither Lean
nor any target.
