import HiaF127Examples

/-!
Actual byte-array operations: an eight-byte store writes the eight little-
endian bytes at consecutive natural-number addresses. The word model is
related to these bytes only at identical or disjoint eight-byte windows.
Address nonwrap is a caller-side condition when interpreting these naturals
as 64-bit addresses; it is not silently inserted into store8.
-/
namespace HiaF127LittleEndian
open HiaInitializationPrefix HiaPrivateHeaderWord32 HiaF127Machine HiaF127Contract
set_option maxRecDepth 8192
set_option maxHeartbeats 200000

def byteOf (word index : Nat) : Byte := BitVec.ofNat 8 (word / 2^(8*index))

theorem byteOf_nat (word index : Nat) :
    (byteOf word index).toNat = (word / 2^(8*index)) % 256 := by rfl

theorem low_or_shift_is_sum (low high bits : Nat) (bounded : low < 2^bits) :
    low ||| (high <<< bits) = low + high * 2^bits := by
  calc
    low ||| (high <<< bits) = (2^bits * high) ||| low := by
      rw [Nat.or_comm]
      simp only [Nat.shiftLeft_eq, Nat.mul_comm]
    _ = 2^bits * high + low := (Nat.two_pow_add_eq_or_of_lt bounded high).symm
    _ = low + high * 2^bits := by rw [Nat.mul_comm, Nat.add_comm]

theorem pack32_as_sum (a b c d : Byte) :
    pack32 a b c d = a.toNat + b.toNat * 256 + c.toNat * 65536 + d.toNat * 16777216 := by
  have ha := a.isLt
  have hb := b.isLt
  have hc := c.isLt
  have hd := d.isLt
  have first := low_or_shift_is_sum a.toNat b.toNat 8 ha
  have ab : a.toNat + b.toNat * 256 < 2^16 := by omega
  have abc : a.toNat + b.toNat * 256 + c.toNat * 65536 < 2^24 := by omega
  unfold pack32
  rw [first, low_or_shift_is_sum _ c.toNat 16 ab,
      low_or_shift_is_sum _ d.toNat 24 abc]

theorem pack64_as_sum (a b c d e f g h : Byte) :
    pack64 a b c d e f g h = pack32 a b c d + pack32 e f g h * 4294967296 := by
  exact low_or_shift_is_sum (pack32 a b c d) (pack32 e f g h) 32 (pack32_bounded a b c d)

theorem encoded_word_roundtrip (word : Nat) :
    pack64 (byteOf word 0) (byteOf word 1) (byteOf word 2) (byteOf word 3)
      (byteOf word 4) (byteOf word 5) (byteOf word 6) (byteOf word 7) = word % modulus := by
  rw [pack64_as_sum, pack32_as_sum, pack32_as_sum]
  simp only [byteOf_nat, Nat.mul_zero, Nat.pow_zero, Nat.div_one]
  unfold modulus
  omega

def store8 (memory : Memory) (address word : Nat) : Memory :=
  writes memory [
    (address + 0, byteOf word 0), (address + 1, byteOf word 1),
    (address + 2, byteOf word 2), (address + 3, byteOf word 3),
    (address + 4, byteOf word 4), (address + 5, byteOf word 5),
    (address + 6, byteOf word 6), (address + 7, byteOf word 7)]

theorem read64_after_store8 (memory : Memory) (address word : Nat) :
    read64 (store8 memory address word) address = some (word % modulus) := by
  simp [read64, store8, writes, HiaInitializationPrefix.write, encoded_word_roundtrip]

theorem read64_after_store8_bounded (memory : Memory) (address word : Nat)
    (bounded : word < modulus) :
    read64 (store8 memory address word) address = some word := by
  rw [read64_after_store8, Nat.mod_eq_of_lt bounded]

theorem store8_byte_away (memory : Memory) (address word other : Nat)
    (away : other < address ∨ address + 8 ≤ other) :
    store8 memory address word other = memory other := by
  have apart : ∀ index, index < 8 → other ≠ address + index := by
    intro index small
    rcases away with before | after <;> omega
  have head : other ≠ address := by simpa using apart 0 (by decide)
  simp [store8, writes, HiaInitializationPrefix.write, apart, head]

theorem read64_after_separated_store8 (memory : Memory) (address word other : Nat)
    (separate : separatedWords address other) :
    read64 (store8 memory address word) other = read64 memory other := by
  have same : ∀ index, index < 8 →
      store8 memory address word (other + index) = memory (other + index) := by
    intro index small
    apply store8_byte_away
    rcases separate with before | after <;> omega
  simp only [read64, same 0 (by decide), same 1 (by decide), same 2 (by decide),
    same 3 (by decide), same 4 (by decide), same 5 (by decide), same 6 (by decide), same 7 (by decide)]

#print axioms byteOf_nat
#print axioms low_or_shift_is_sum
#print axioms pack32_as_sum
#print axioms pack64_as_sum
#print axioms encoded_word_roundtrip
#print axioms read64_after_store8
#print axioms read64_after_store8_bounded
#print axioms store8_byte_away
#print axioms read64_after_separated_store8
end HiaF127LittleEndian
