import HiaEmitterPrimitivesSource

namespace HiaEmitterPrimitives
open HiaInitializationPrefix HiaPrivateHeaderWord32 HiaF127Machine HiaF127LittleEndian
set_option maxRecDepth 8192
set_option maxHeartbeats 200000

theorem byte_mask (word : Nat) :
    BitVec.ofNat 8 (word &&& 255) = BitVec.ofNat 8 word := by
  apply BitVec.eq_of_toNat_eq
  simp only [BitVec.toNat_ofNat]
  change (word &&& (2^8-1)) % 2^8 = word % 2^8
  rw [Nat.and_two_pow_sub_one_eq_mod, Nat.mod_mod]

theorem byte_all_ones (value : Byte) : value &&& (255 : Byte) = value := by
  apply BitVec.eq_of_toNat_eq
  change value.toNat &&& (2^8-1) = value.toNat
  rw [Nat.and_two_pow_sub_one_eq_mod, Nat.mod_eq_of_lt value.isLt]

theorem address_in_range (address count length offset : Nat)
    (fits : address + count ≤ length) (small : offset < count) :
    address + offset < length := by omega

theorem address_nowrap (address count length offset : Nat)
    (fits : address + count ≤ length) (lengthBound : length ≤ modulus)
    (small : offset < count) :
    (address + offset) % modulus = address + offset := by
  apply Nat.mod_eq_of_lt
  have inside := address_in_range address count length offset fits small
  omega

def store4 (memory : Memory) (address word : Nat) : Memory :=
  writes memory [(address, byteOf word 0), (address + 1, byteOf word 1),
    (address + 2, byteOf word 2), (address + 3, byteOf word 3)]

theorem actualPut64_exact (memory : Memory) (length address word : Nat)
    (fits : address + 8 ≤ length) (lengthBound : length ≤ modulus) :
    actualPut64 memory length address word = some (store8 memory address word, 0) := by
  have within := address_in_range address 8 length
  have nowrap := address_nowrap address 8 length
  have first : address % modulus = address := by simpa using nowrap 0 fits lengthBound (by decide)
  have inside : address < length := by simpa using within 0 fits (by decide)
  simp only [actualPut64, checkedStore, Nat.mod_mod, first, inside,
    nowrap 1 fits lengthBound (by decide), nowrap 2 fits lengthBound (by decide),
    nowrap 3 fits lengthBound (by decide), nowrap 4 fits lengthBound (by decide),
    nowrap 5 fits lengthBound (by decide), nowrap 6 fits lengthBound (by decide),
    nowrap 7 fits lengthBound (by decide),
    within 1 fits (by decide), within 2 fits (by decide), within 3 fits (by decide),
    within 4 fits (by decide), within 5 fits (by decide), within 6 fits (by decide),
    within 7 fits (by decide), byte_mask, store8, writes, byteOf, ite_true, Option.bind, Nat.add_zero, Nat.mul_zero, Nat.pow_zero, Nat.div_one]
  rfl

theorem actualPut32_exact (memory : Memory) (length address word : Nat)
    (fits : address + 4 ≤ length) (lengthBound : length ≤ modulus) :
    actualPut32 memory length address word = some (store4 memory address word, 0) := by
  have within := address_in_range address 4 length
  have nowrap := address_nowrap address 4 length
  have first : address % modulus = address := by simpa using nowrap 0 fits lengthBound (by decide)
  have inside : address < length := by simpa using within 0 fits (by decide)
  simp only [actualPut32, checkedStore, Nat.mod_mod, first, inside,
    nowrap 1 fits lengthBound (by decide), nowrap 2 fits lengthBound (by decide),
    nowrap 3 fits lengthBound (by decide),
    within 1 fits (by decide), within 2 fits (by decide), within 3 fits (by decide),
    byte_mask, store4, writes, byteOf, ite_true, Option.bind, Nat.add_zero, Nat.mul_zero, Nat.pow_zero, Nat.div_one]
  rfl

theorem actualPut64_roundtrip (memory : Memory) (length address word : Nat)
    (fits : address + 8 ≤ length) (lengthBound : length ≤ modulus) :
    ∃ after, actualPut64 memory length address word = some (after, 0) ∧
      read64 after address = some (word % modulus) := by
  exact ⟨store8 memory address word, actualPut64_exact memory length address word fits lengthBound,
    read64_after_store8 memory address word⟩

theorem actualPut64_frame (memory : Memory) (length address word other : Nat)
    (fits : address + 8 ≤ length) (lengthBound : length ≤ modulus)
    (away : other < address ∨ address + 8 ≤ other) :
    ∃ after, actualPut64 memory length address word = some (after, 0) ∧
      after other = memory other := by
  exact ⟨store8 memory address word, actualPut64_exact memory length address word fits lengthBound,
    store8_byte_away memory address word other away⟩

theorem actualPut32_frame (memory : Memory) (length address word other : Nat)
    (fits : address + 4 ≤ length) (lengthBound : length ≤ modulus)
    (away : other < address ∨ address + 4 ≤ other) :
    ∃ after, actualPut32 memory length address word = some (after, 0) ∧
      after other = memory other := by
  refine ⟨store4 memory address word, actualPut32_exact memory length address word fits lengthBound, ?_⟩
  have apart : ∀ offset, offset < 4 → other ≠ address + offset := by
    intro offset small
    rcases away with before | after <;> omega
  have head : other ≠ address := by simpa using apart 0 (by decide)
  simp [store4, writes, HiaInitializationPrefix.write, head, apart]

#print axioms byte_mask
#print axioms byte_all_ones
#print axioms address_in_range
#print axioms address_nowrap
#print axioms actualPut64_exact
#print axioms actualPut32_exact
#print axioms actualPut64_roundtrip
#print axioms actualPut64_frame
#print axioms actualPut32_frame
end HiaEmitterPrimitives
