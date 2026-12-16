import HiaF127ByteExamples

namespace HiaF127ByteResult
open HiaInitializationPrefix HiaPrivateHeaderWord32
open HiaF127Decoder HiaF127Machine HiaF127CallBase HiaF127Contract HiaF127Return
open HiaF127LittleEndian HiaF127ByteTrace HiaF127ByteEffect
set_option maxRecDepth 8192
set_option maxHeartbeats 200000

theorem store8_at_offset (bytes : Memory) (address word offset : Nat)
    (small : offset < 8) :
    store8 bytes address word (address + offset) = some (byteOf word offset) := by
  have choices : offset = 0 ∨ offset = 1 ∨ offset = 2 ∨ offset = 3 ∨
      offset = 4 ∨ offset = 5 ∨ offset = 6 ∨ offset = 7 := by omega
  rcases choices with rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl <;>
    simp [store8, writes, HiaInitializationPrefix.write]

theorem bounded_u32_has_zero_high_bytes (word offset : Nat)
    (bounded : word < 2^32) (small : offset < 4) : byteOf word (4 + offset) = 0 := by
  have z4 : word / 4294967296 = 0 := Nat.div_eq_of_lt bounded
  have z5 : word / 1099511627776 = 0 := Nat.div_eq_of_lt (by omega)
  have z6 : word / 281474976710656 = 0 := Nat.div_eq_of_lt (by omega)
  have z7 : word / 72057594037927936 = 0 := Nat.div_eq_of_lt (by omega)
  have choices : offset = 0 ∨ offset = 1 ∨ offset = 2 ∨ offset = 3 := by omega
  rcases choices with rfl | rfl | rfl | rfl <;> simp [byteOf, z4, z5, z6, z7]

theorem final_result_bytes_exact (call : Call) (bytes : Memory) (offset : Nat)
    (small : offset < 8) :
    finalBytes call bytes (call.result + offset) = some (byteOf (call.word &&& 0xffffffff) offset) := by
  exact store8_at_offset _ call.result (call.word &&& 0xffffffff) offset small

theorem final_result_upper_four_bytes_zero (call : Call) (bytes : Memory) (offset : Nat)
    (small : offset < 4) :
    finalBytes call bytes (call.result + 4 + offset) = some 0 := by
  have within : 4 + offset < 8 := by omega
  have exactByte := final_result_bytes_exact call bytes (4 + offset) within
  rw [bounded_u32_has_zero_high_bytes _ offset (masked_result_is_u32 call.word) small] at exactByte
  simpa only [Nat.add_assoc] using exactByte

/- The preceding equation concerns the explicitly defined final byte trace.
This theorem connects it to actual successful execution, retaining all
caller, range and source-read premises; no invalid call is executed. -/
theorem actual_return_zero_extends_result (call : Call) (bytes : Memory)
    (ready : EntryReady call (wordView bytes)) (readable : call.index + 8 ≤ call.length)
    (wordRead : read64 bytes (call.workspace + call.index) = some call.word) :
    ∃ final, runActual 41 (entry (initialRegisters call) (wordView bytes)) = some final ∧
      (∀ offset, offset < 4 → byteTrace bytes final.stores (call.result + 4 + offset) = some 0) ∧
      (∀ offset, 8 ≤ offset → offset < 16 →
        byteTrace bytes final.stores (call.result + offset) = bytes (call.result + offset)) := by
  refine ⟨state41 call (wordView bytes),
    actual_bytes_complete_success call (wordView bytes) ready readable wordRead, ?_, ?_⟩
  · intro offset small
    exact final_result_upper_four_bytes_zero call bytes offset small
  · exact upper_result_bytes_unchanged call bytes ready

#print axioms store8_at_offset
#print axioms bounded_u32_has_zero_high_bytes
#print axioms final_result_bytes_exact
#print axioms final_result_upper_four_bytes_zero
#print axioms actual_return_zero_extends_result
end HiaF127ByteResult
