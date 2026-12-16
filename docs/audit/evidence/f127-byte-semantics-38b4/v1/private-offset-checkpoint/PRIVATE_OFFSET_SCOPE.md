# Actual private f127: source order and object position

## New checkable relation

`check_private_successor.py` is a new independent standard-library reader. It
does not import Hepta or run HIA, native images, a final ELF, or Lean. It consumes
the actual inline8724 packet, object, linked ELF, selected component and original
production records. The previous unique-byte-span record is preserved.

The packet contains 64 definitions in declaration order and 52 typed exports.
Its final definitions are f126, then private f127. The original module_finish
encodes a public symbol as:

```
value = start[f] - 64
end = start[f + 1] if f + 1 < definition_count else body_end
size = end - start[f]
```

The successor indexes ALL definitions, not the next exported symbol. The start
record is written before the first instruction, and body_end is saved before
public wrappers and alignment. This packet has no imports or public wrappers.
The checker binds every typed symbol to the complete original export list and
source signature. It never sorts numeric function names or guesses a prologue.

It also reads the actual generated producer HIA. Finite SSA expression
substitution checks f21's regular/final export branches, f20's three-word symbol
encoding, f65's start-record write before its prologue, and f8's ordered ordinal
guard and increment. Both successor branches and exact phi argument lists are
checked. These are source-data substitutions with uninterpreted primitive calls,
not a general HIA execution engine or a new formal semantics theorem.

| Actual datum | Value |
| --- | ---: |
| f126 symbol index | 53 |
| f126.st_value | 262898 |
| f126.st_size | 257 |
| Derived f127 start in text | 263155 |
| Text end, no wrapper | 263382 |
| Derived size | 227 |
| Text file offset in object | 64 |
| Derived object file span | [263219, 263446) |
| Whole helper text in linked ELF | starts at 460192 |
| Derived linked file span | [723347, 723574) |
| Derived virtual address | 4917651 |

The whole 263382-byte helper text has no external relocations and occurs once,
unchanged, within the actual linked ELF's RX load bytes. The resulting 227-byte
slice must equal Git `a1c23c521c0db4dfc2c2275d04a728d528c7c845`, SHA-256
`02bf0e8cd03618649a9a68678ba67c6da769401fd48cc54e563b098c732f93ab`.
Its complete source body must remain the actual mutbuf/u64 to u64 cast,
load-u64-le, mask-4294967295 and return definition.

Existing metadata establishes 60 of 64 starts. It cannot establish f32, f33,
f34 or f116 inside runs of private definitions. These stay unresolved; requests
without both necessary boundary anchors are refused. No private symbols are
silently inserted into the old object format, and no complete offset map is claimed.

## Exact historical producer

Actual packet source: `00497314c77a1858587cfc55431694d509295824`.
Actual object-producer source: `e3b71fa442da4b67fffe3ef33875f86c86098b13`,
tree `93e15105ca96e5981b6f1c7407b4e63082ab0578`.
Eleven relevant historical source leaves are checked against their complete
actual bytes. This is a stated source subset, not a new whole-repository capture.

The selected role is `roles.object`, never the older `retained_roles.object`:

| Item | Bytes | Git blob |
| --- | ---: | --- |
| Core object HIA | 346599 | 0c6bcb83bd05cb1aceb4ac8f896ca919627108c3 |
| Original v1 compiler | 150975 | c48a3608c635c4e4054f6495df3e954cc4024844 |
| Actual component image | 423855 | 9345b0c78730c175898873650a7511b08e0f173a |
| Producer RESULT | 27459 | a2005789107fe005b77a0bc8a99aeb37a93a5c4e |
| Actual helper packet | 214178 | 65e149f54f4838f7a940cfb8e1a513bc93e8f630 |
| Actual helper object | 269168 | 9250910c168c65f4b56890b443f1d2ae137d2f5c |
| Actual linked ELF | 724992 | 5f6cadc2e92a69654e2e44bad285881c1f266dd8 |

The checker binds the original object-flat call, its program record, frozen role,
actual selected bytes/manifest and actual object-call provenance. The complete
frontend packet must be the same bytes passed to emit_module without repacking.

Original Native custody is at [095b5ecf](https://github.com/TrillionniumFoundation/Hepta/commit/095b5ecf45fa5b5d34f668a77fd58b4e29e82565),
under `docs/audit/evidence/native-archive-lz-branches-38b4/native-budgeted-projection-v1/actual-native-packet-builds-v1/`.
The manifest is `eab219a83317b3aee6d9ca571bd808717c0c69ef`; its 15 ASCII parts
reconstruct original ZIP `fa09602359efc897c9dec93854800c68f44d0ba3`.
The prior formal-byte checkpoint is [30ec66be](https://github.com/TrillionniumFoundation/Hepta/commit/30ec66be1f3ca85610f0fc240b923ba59a0e514f).
None of those previous calls or 35 math attempts was repeated.

## Actual new data validation

Reader attempt001 passed in 127268175 ns. All 24 inputs' complete bytes, modes
and nine-field physical identities were equal before/after. Its external limit
was 60 seconds plus 3 seconds kill grace. It claims no product owner or ECHILD
observation. The separate first control run passed all 12 methods, zero skips,
in 54848080 ns, with its 25 observed inputs unchanged.

The nonempty positive case uses the complete actual packet/object/ELF. Rejection
controls cover definition reordering, typed signatures, imports, wrappers,
incomplete/duplicate private functions, disagreeing adjacent symbols, wrong
227-byte subjects, unknown private boundaries, relocations, altered helper text
outside the target, and changed successor/size expressions in the actual HIA.
All alterations stay in memory and are never executed.

After the environment reset, recovery checked all 491 original ZIP members by
CRC and full hashes, then restored only needed inputs. RECOVERY.json and
EXTRA_RECOVERY.json record fresh local identities; no historical inode or time
stamp is inherited. The new small checkpoint preserves exact inputs, code,
results and logs. ZIP timestamps are transport metadata, not historical stamps.

## Exact remaining boundary

The new field is `source_function_to_private_offset_checked_under_emitter_contract=true`.
The existing `source_function_to_private_offset_proved=false` and new
`unconditional_compiler_refinement_proved=false` remain explicit. A provenance
receipt or source/image hash is not a proof that the compiler preserves HIA.

The expression checker does not prove the full name parser, get64/put64/emit64,
all mutable emitter paths, or the native compiler's preservation of the producer
source. The fixed metadata rule is the stated trust boundary. It provides an
actual source-relative mapping certificate, not unconditional emitter refinement.

The identical 227-byte Lean theorems retain their initialization, non-wrap,
separation, stack, budget and result-slot premises. This reader does not prove
those premises for a live call, every incoming private call target, loaded-code
attestation, general ISA safety, or whole-compiler/cold/installed qualification.
It makes no performance claim and executes no target.
