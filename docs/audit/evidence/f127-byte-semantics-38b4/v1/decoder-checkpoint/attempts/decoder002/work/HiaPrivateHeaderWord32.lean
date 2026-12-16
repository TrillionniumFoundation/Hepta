import HiaInitializationPrefix
import Init.Data.Nat.Bitwise.Lemmas

/-!
Local value and initialization obligations for four byte reads replaced by one
little-endian word read and a 32-bit mask. Memory may contain uninitialized
bytes. The proofs require eight readable bytes, derive them after a 256-byte
fill and ordinary writes, and allow arbitrary upper-word contents.
Parser, emitter, ISA interpretation, linker, ABI, process isolation and
complete compiler remain separate proof obligations.
-/
namespace HiaPrivateHeaderWord32
open HiaInitializationPrefix

def pack32 (a b c d : Byte) : Nat :=
  ((a.toNat ||| (b.toNat <<< 8)) ||| (c.toNat <<< 16)) ||| (d.toNat <<< 24)

def pack64 (a b c d e f g h : Byte) : Nat :=
  pack32 a b c d ||| (pack32 e f g h <<< 32)

theorem pack32_bounded (a b c d : Byte) : pack32 a b c d < 2^32 := by
  have ha := a.isLt
  have hb := b.isLt
  have hc := c.isLt
  have hd := d.isLt
  have aBound : a.toNat < 2^32 := by omega
  have bBound : b.toNat <<< 8 < 2^32 := by
    simp only [Nat.shiftLeft_eq]
    omega
  have cBound : c.toNat <<< 16 < 2^32 := by
    simp only [Nat.shiftLeft_eq]
    omega
  have dBound : d.toNat <<< 24 < 2^32 := by
    simp only [Nat.shiftLeft_eq]
    omega
  exact Nat.or_lt_two_pow
    (Nat.or_lt_two_pow (Nat.or_lt_two_pow aBound bBound) cBound) dBound

theorem masked_low32 (low high : Nat) (bounded : low < 2^32) :
    (low ||| (high <<< 32)) &&& (2^32 - 1) = low := by
  rw [Nat.and_two_pow_sub_one_eq_mod, Nat.or_mod_two_pow, Nat.mod_eq_of_lt bounded]
  have upper : (high <<< 32) % 2^32 = 0 := by
    simp [Nat.shiftLeft_eq, Nat.mul_mod]
  rw [upper]
  simp

theorem masked_little_endian_word (a b c d e f g h : Byte) :
    pack64 a b c d e f g h &&& 4294967295 = pack32 a b c d := by
  exact masked_low32 (pack32 a b c d) (pack32 e f g h) (pack32_bounded a b c d)

theorem packed_word64_bounded (a b c d e f g h : Byte) :
    pack64 a b c d e f g h < 2^64 := by
  have lower := pack32_bounded a b c d
  have upper := pack32_bounded e f g h
  have left : pack32 a b c d < 2^64 := by omega
  have right : pack32 e f g h <<< 32 < 2^64 := by
    simp only [Nat.shiftLeft_eq]
    omega
  exact Nat.or_lt_two_pow left right

def WordInitialized (memory : Memory) (index : Nat) : Prop :=
  ∀ byte, byte < 8 → ∃ value, memory (index + byte) = some value

theorem field_eight_within_prefix (index byte : Nat)
    (field : index ≤ 248) (withinWord : byte < 8) :
    index + byte < 256 := by omega

theorem initialized_header_word_readable (memory : Memory) (index : Nat)
    (initialized : FullyInitialized memory 256) (field : index ≤ 248) :
    WordInitialized memory index := by
  intro byte withinWord
  exact initialized (index + byte) (field_eight_within_prefix index byte field withinWord)

theorem filled_header_word_initialized
    (initial : Memory) (values : Nat → Byte) (index : Nat) (field : index ≤ 248) :
    WordInitialized (fillPrefix initial values 256) index :=
  initialized_header_word_readable _ index (completed_fill_initialized initial values 256) field

theorem write_preserves_initialization (memory : Memory) (length address : Nat)
    (value : Byte) (initialized : FullyInitialized memory length) :
    FullyInitialized (write memory address value) length := by
  intro index below
  by_cases same : index = address
  · subst index
    exact ⟨value, write_at_index memory address value⟩
  · obtain ⟨old, present⟩ := initialized index below
    exact ⟨old, (write_at_other memory address index value same).trans present⟩

def writes : Memory → List (Nat × Byte) → Memory
  | memory, [] => memory
  | memory, (address, value) :: rest => writes (write memory address value) rest

theorem writes_preserve_initialization (updates : List (Nat × Byte))
    (memory : Memory) (length : Nat) (initialized : FullyInitialized memory length) :
    FullyInitialized (writes memory updates) length := by
  induction updates generalizing memory with
  | nil => exact initialized
  | cons update rest previous =>
    rcases update with ⟨address, value⟩
    exact previous (write memory address value)
      (write_preserves_initialization memory length address value initialized)

theorem filled_then_written_header_readable
    (initial : Memory) (values : Nat → Byte) (updates : List (Nat × Byte))
    (index : Nat) (field : index ≤ 248) :
    WordInitialized (writes (fillPrefix initial values 256) updates) index :=
  initialized_header_word_readable _ index
    (writes_preserve_initialization updates _ 256
      (completed_fill_initialized initial values 256)) field

theorem header_word_inside_workspace (length index : Nat)
    (workspace : 1048576 ≤ length) (field : index ≤ 248) :
    index + 8 ≤ length := by omega

/- The reads return none for an uninitialized byte. The eight-byte premise is
needed even though only the low four bytes affect the masked value. -/
def read32 (memory : Memory) (index : Nat) : Option Nat := do
  let a ← memory (index + 0)
  let b ← memory (index + 1)
  let c ← memory (index + 2)
  let d ← memory (index + 3)
  pure (pack32 a b c d)

def read64 (memory : Memory) (index : Nat) : Option Nat := do
  let a ← memory (index + 0)
  let b ← memory (index + 1)
  let c ← memory (index + 2)
  let d ← memory (index + 3)
  let e ← memory (index + 4)
  let f ← memory (index + 5)
  let g ← memory (index + 6)
  let h ← memory (index + 7)
  pure (pack64 a b c d e f g h)

theorem initialized_reads_match (memory : Memory) (index : Nat)
    (initialized : WordInitialized memory index) :
    ∃ low high : Nat, read32 memory index = some low ∧
      read64 memory index = some high ∧ high &&& 4294967295 = low := by
  obtain ⟨a, ha⟩ := initialized 0 (by decide)
  obtain ⟨b, hb⟩ := initialized 1 (by decide)
  obtain ⟨c, hc⟩ := initialized 2 (by decide)
  obtain ⟨d, hd⟩ := initialized 3 (by decide)
  obtain ⟨e, he⟩ := initialized 4 (by decide)
  obtain ⟨f, hf⟩ := initialized 5 (by decide)
  obtain ⟨g, hg⟩ := initialized 6 (by decide)
  obtain ⟨h, hh⟩ := initialized 7 (by decide)
  simp only [Nat.add_zero] at ha
  refine ⟨pack32 a b c d, pack64 a b c d e f g h, ?_, ?_, ?_⟩
  · simp [read32, ha, hb, hc, hd]
  · simp [read64, ha, hb, hc, hd, he, hf, hg, hh]
  · exact masked_little_endian_word a b c d e f g h

theorem initialized_read64_mask_eq_read32 (memory : Memory) (index : Nat)
    (initialized : WordInitialized memory index) :
    (read64 memory index).map (fun word => word &&& 4294967295) =
      read32 memory index := by
  obtain ⟨low, high, lowRead, highRead, same⟩ :=
    initialized_reads_match memory index initialized
  simp [lowRead, highRead, same]

theorem filled_then_written_read64_mask_eq_read32
    (initial : Memory) (values : Nat → Byte) (updates : List (Nat × Byte))
    (index : Nat) (field : index ≤ 248) :
    (read64 (writes (fillPrefix initial values 256) updates) index).map
      (fun word => word &&& 4294967295) =
      read32 (writes (fillPrefix initial values 256) updates) index :=
  initialized_read64_mask_eq_read32 _ index
    (filled_then_written_header_readable initial values updates index field)

#print axioms pack32_bounded
#print axioms masked_low32
#print axioms masked_little_endian_word
#print axioms packed_word64_bounded
#print axioms field_eight_within_prefix
#print axioms initialized_header_word_readable
#print axioms filled_header_word_initialized
#print axioms write_preserves_initialization
#print axioms writes_preserve_initialization
#print axioms filled_then_written_header_readable
#print axioms header_word_inside_workspace
#print axioms initialized_reads_match
#print axioms initialized_read64_mask_eq_read32
#print axioms filled_then_written_read64_mask_eq_read32
end HiaPrivateHeaderWord32
