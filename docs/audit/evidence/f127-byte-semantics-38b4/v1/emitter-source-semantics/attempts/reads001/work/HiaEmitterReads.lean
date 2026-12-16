import HiaEmitterPrimitives
import HiaF127ByteResult

namespace HiaEmitterPrimitives
open HiaInitializationPrefix HiaPrivateHeaderWord32 HiaF127Machine HiaF127LittleEndian HiaF127ByteResult
set_option maxRecDepth 8192
set_option maxHeartbeats 200000

theorem byte_shift_bounded (byte : Byte) (index : Nat) (small : index < 8) :
    byte.toNat * 2^(8*index) < modulus := by
  have byteBound := byte.isLt
  have choices : index = 0 ∨ index = 1 ∨ index = 2 ∨ index = 3 ∨
      index = 4 ∨ index = 5 ∨ index = 6 ∨ index = 7 := by omega
  rcases choices with rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl <;>
    simp only [modulus] <;> omega

theorem byte_shift_nowrap (byte : Byte) (index : Nat) (small : index < 8) :
    (byte.toNat * 2^(8*index)) % modulus = byte.toNat * 2^(8*index) :=
  Nat.mod_eq_of_lt (byte_shift_bounded byte index small)

def sequentialPack32 (a b c d : Byte) : Nat :=
  ((a.toNat ||| ((b.toNat * 2^8) % modulus)) |||
    ((c.toNat * 2^16) % modulus)) ||| ((d.toNat * 2^24) % modulus)

def sequentialPack64 (a b c d e f g h : Byte) : Nat :=
  ((((((a.toNat ||| ((b.toNat * 2^8) % modulus)) |||
    ((c.toNat * 2^16) % modulus)) ||| ((d.toNat * 2^24) % modulus)) |||
    ((e.toNat * 2^32) % modulus)) ||| ((f.toNat * 2^40) % modulus)) |||
    ((g.toNat * 2^48) % modulus)) ||| ((h.toNat * 2^56) % modulus)

theorem sequentialPack32_correct (a b c d : Byte) :
    sequentialPack32 a b c d = pack32 a b c d := by
  simp only [sequentialPack32, byte_shift_nowrap b 1 (by decide),
    byte_shift_nowrap c 2 (by decide), byte_shift_nowrap d 3 (by decide),
    pack32, Nat.shiftLeft_eq, Nat.mul_comm]

theorem or_low_mul (low high bits : Nat) (bounded : low < 2^bits) :
    low ||| (high * 2^bits) = low + high * 2^bits := by
  simpa only [Nat.shiftLeft_eq, Nat.mul_comm] using low_or_shift_is_sum low high bits bounded

theorem sequentialPack64_correct (a b c d e f g h : Byte) :
    sequentialPack64 a b c d e f g h = pack64 a b c d e f g h := by
  have ha := a.isLt
  have hb := b.isLt
  have hc := c.isLt
  have hd := d.isLt
  have he := e.isLt
  have hf := f.isLt
  have hg := g.isLt
  have hh := h.isLt
  have h16 : a.toNat + b.toNat * 2^8 < 2^16 := by omega
  have h24 : a.toNat + b.toNat * 2^8 + c.toNat * 2^16 < 2^24 := by omega
  have h32 : a.toNat + b.toNat * 2^8 + c.toNat * 2^16 + d.toNat * 2^24 < 2^32 := by omega
  have h40 : a.toNat + b.toNat * 2^8 + c.toNat * 2^16 + d.toNat * 2^24 + e.toNat * 2^32 < 2^40 := by omega
  have h48 : a.toNat + b.toNat * 2^8 + c.toNat * 2^16 + d.toNat * 2^24 + e.toNat * 2^32 + f.toNat * 2^40 < 2^48 := by omega
  have h56 : a.toNat + b.toNat * 2^8 + c.toNat * 2^16 + d.toNat * 2^24 + e.toNat * 2^32 + f.toNat * 2^40 + g.toNat * 2^48 < 2^56 := by omega
  simp only [sequentialPack64, byte_shift_nowrap b 1 (by decide), byte_shift_nowrap c 2 (by decide),
    byte_shift_nowrap d 3 (by decide), byte_shift_nowrap e 4 (by decide),
    byte_shift_nowrap f 5 (by decide), byte_shift_nowrap g 6 (by decide), byte_shift_nowrap h 7 (by decide)]
  rw [or_low_mul _ _ 8 ha, or_low_mul _ _ 16 h16, or_low_mul _ _ 24 h24,
    or_low_mul _ _ 32 h32, or_low_mul _ _ 40 h40, or_low_mul _ _ 48 h48, or_low_mul _ _ 56 h56]
  rw [pack64_as_sum, pack32_as_sum, pack32_as_sum]
  omega

theorem actualGet64_bytes (memory : Memory) (length address : Nat)
    (a b c d e f g h : Byte)
    (fits : address + 8 ≤ length) (lengthBound : length ≤ modulus)
    (h0 : memory address = some a) (h1 : memory (address+1) = some b)
    (h2 : memory (address+2) = some c) (h3 : memory (address+3) = some d)
    (h4 : memory (address+4) = some e) (h5 : memory (address+5) = some f)
    (h6 : memory (address+6) = some g) (h7 : memory (address+7) = some h) :
    actualGet64 memory length address = some (memory, pack64 a b c d e f g h) := by
  have within := address_in_range address 8 length
  have nowrap := address_nowrap address 8 length
  have first : address % modulus = address := by simpa using nowrap 0 fits lengthBound (by decide)
  have inside : address < length := by simpa using within 0 fits (by decide)
  calc
    actualGet64 memory length address = some (memory, sequentialPack64 a b c d e f g h) := by
      simp [actualGet64, sequentialPack64, checkedLoad, Nat.mod_mod, first, inside,
        nowrap 1 fits lengthBound (by decide), nowrap 2 fits lengthBound (by decide),
        nowrap 3 fits lengthBound (by decide), nowrap 4 fits lengthBound (by decide),
        nowrap 5 fits lengthBound (by decide), nowrap 6 fits lengthBound (by decide),
        nowrap 7 fits lengthBound (by decide),
        within 1 fits (by decide), within 2 fits (by decide), within 3 fits (by decide),
        within 4 fits (by decide), within 5 fits (by decide), within 6 fits (by decide),
        within 7 fits (by decide), h0,h1,h2,h3,h4,h5,h6,h7]
    _ = some (memory, pack64 a b c d e f g h) := by rw [sequentialPack64_correct]

theorem actualGet32_bytes (memory : Memory) (length address : Nat) (a b c d : Byte)
    (fits : address + 4 ≤ length) (lengthBound : length ≤ modulus)
    (h0 : memory address = some a) (h1 : memory (address+1) = some b)
    (h2 : memory (address+2) = some c) (h3 : memory (address+3) = some d) :
    actualGet32 memory length address = some (memory, pack32 a b c d) := by
  have within := address_in_range address 4 length
  have nowrap := address_nowrap address 4 length
  have first : address % modulus = address := by simpa using nowrap 0 fits lengthBound (by decide)
  have inside : address < length := by simpa using within 0 fits (by decide)
  calc
    actualGet32 memory length address = some (memory, sequentialPack32 a b c d) := by
      simp [actualGet32, sequentialPack32, checkedLoad, Nat.mod_mod, first, inside,
        nowrap 1 fits lengthBound (by decide), nowrap 2 fits lengthBound (by decide),
        nowrap 3 fits lengthBound (by decide),
        within 1 fits (by decide), within 2 fits (by decide), within 3 fits (by decide), h0,h1,h2,h3]
    _ = some (memory, pack32 a b c d) := by rw [sequentialPack32_correct]

theorem actualGet64_after_store8 (memory : Memory) (length address word : Nat)
    (fits : address + 8 ≤ length) (lengthBound : length ≤ modulus) :
    actualGet64 (store8 memory address word) length address =
      some (store8 memory address word, word % modulus) := by
  have h := actualGet64_bytes (store8 memory address word) length address
    (byteOf word 0) (byteOf word 1) (byteOf word 2) (byteOf word 3)
    (byteOf word 4) (byteOf word 5) (byteOf word 6) (byteOf word 7) fits lengthBound
    (by simpa using store8_at_offset memory address word 0 (by decide))
    (store8_at_offset memory address word 1 (by decide))
    (store8_at_offset memory address word 2 (by decide))
    (store8_at_offset memory address word 3 (by decide))
    (store8_at_offset memory address word 4 (by decide))
    (store8_at_offset memory address word 5 (by decide))
    (store8_at_offset memory address word 6 (by decide))
    (store8_at_offset memory address word 7 (by decide))
  simpa only [encoded_word_roundtrip] using h

theorem actualPut64_Get64_roundtrip (memory : Memory) (length address word : Nat)
    (fits : address + 8 ≤ length) (lengthBound : length ≤ modulus) (wordBound : word < modulus) :
    ∃ after, actualPut64 memory length address word = some (after,0) ∧
      actualGet64 after length address = some (after,word) := by
  refine ⟨store8 memory address word, actualPut64_exact memory length address word fits lengthBound, ?_⟩
  rw [actualGet64_after_store8 memory length address word fits lengthBound, Nat.mod_eq_of_lt wordBound]

theorem encoded32_roundtrip (word : Nat) :
    pack32 (byteOf word 0) (byteOf word 1) (byteOf word 2) (byteOf word 3) = word % 2^32 := by
  rw [pack32_as_sum]
  simp only [byteOf_nat, Nat.mul_zero, Nat.pow_zero, Nat.div_one]
  omega

theorem actualGet32_after_store4 (memory : Memory) (length address word : Nat)
    (fits : address + 4 ≤ length) (lengthBound : length ≤ modulus) :
    actualGet32 (store4 memory address word) length address =
      some (store4 memory address word, word % 2^32) := by
  have h := actualGet32_bytes (store4 memory address word) length address
    (byteOf word 0) (byteOf word 1) (byteOf word 2) (byteOf word 3) fits lengthBound
    (by simp [store4,writes,HiaInitializationPrefix.write])
    (by simp [store4,writes,HiaInitializationPrefix.write])
    (by simp [store4,writes,HiaInitializationPrefix.write])
    (by simp [store4,writes,HiaInitializationPrefix.write])
  simpa only [encoded32_roundtrip] using h

theorem actualPut32_Get32_roundtrip (memory : Memory) (length address word : Nat)
    (fits : address + 4 ≤ length) (lengthBound : length ≤ modulus) (wordBound : word < 2^32) :
    ∃ after, actualPut32 memory length address word = some (after,0) ∧
      actualGet32 after length address = some (after,word) := by
  refine ⟨store4 memory address word, actualPut32_exact memory length address word fits lengthBound, ?_⟩
  rw [actualGet32_after_store4 memory length address word fits lengthBound, Nat.mod_eq_of_lt wordBound]

#print axioms byte_shift_bounded
#print axioms byte_shift_nowrap
#print axioms sequentialPack32_correct
#print axioms or_low_mul
#print axioms sequentialPack64_correct
#print axioms actualGet64_bytes
#print axioms actualGet32_bytes
#print axioms actualGet64_after_store8
#print axioms actualPut64_Get64_roundtrip
#print axioms encoded32_roundtrip
#print axioms actualGet32_after_store4
#print axioms actualPut32_Get32_roundtrip
end HiaEmitterPrimitives
