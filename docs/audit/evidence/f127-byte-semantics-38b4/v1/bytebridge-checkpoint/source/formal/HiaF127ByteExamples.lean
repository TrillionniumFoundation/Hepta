import HiaF127ByteLoads

namespace HiaF127ByteExamples
open HiaInitializationPrefix HiaPrivateHeaderWord32
open HiaF127Decoder HiaF127Machine HiaF127CallBase HiaF127Contract HiaF127Examples
open HiaF127LittleEndian HiaF127ByteTrace HiaF127ByteEffect HiaF127ByteLoads
set_option maxRecDepth 8192
set_option maxHeartbeats 200000

/- A real byte-array model instance: all initialized words are created only
by the proved eight-byte little-endian store operation. No target is run. -/
def initialBytes : Memory := byteTrace (fun _ => none) [
  (8192, 16384), (8200, 1048576), (8208, 8), (8216, 0x1122334455667788),
  (4096, 0), (4856, 2097152), (16392, 0xfedcba9876543210),
  (12288, 0xa5a5a5a5a5a5a5a5), (12296, 0xa5a5a5a5a5a5a5a5)]

theorem byte_caller_ready : EntryReady call (wordView initialBytes) := by
  constructor <;> (try unfold disjoint) <;> decide

theorem byte_word_initialized : WordInitialized initialBytes (call.workspace + call.index) := by
  intro offset small
  have choices : offset = 0 ∨ offset = 1 ∨ offset = 2 ∨ offset = 3 ∨
      offset = 4 ∨ offset = 5 ∨ offset = 6 ∨ offset = 7 := by omega
  rcases choices with rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl <;> exact ⟨_, rfl⟩

theorem initial_byte_read_matches_word :
    read64 initialBytes (call.workspace + call.index) = some call.word := by decide

theorem initial_reference_is_nonzero :
    read32 initialBytes (call.workspace + call.index) = some 0x76543210 := by decide

theorem concrete_byte_result_word :
    read64 (finalBytes call initialBytes) 12288 = some 0x76543210 := by
  exact (final_result_is_partial_read32 call initialBytes byte_caller_ready (by decide)
    byte_word_initialized initial_byte_read_matches_word).trans initial_reference_is_nonzero

theorem concrete_return_and_real_byte_result :
    ∃ final, runActual 41 (entry (initialRegisters call) (wordView initialBytes)) = some final ∧
      final.stop = .returned ∧ final.pc = 2097152 ∧
      final.registers .sp = 4864 ∧ final.registers .bp = 17 ∧
      read64 (byteTrace initialBytes final.stores) 12288 = some 0x76543210 ∧
      (∀ offset, 8 ≤ offset → offset < 16 →
        byteTrace initialBytes final.stores (12288 + offset) = initialBytes (12288 + offset)) := by
  obtain ⟨final, execution, stopped, pc, sp, bp, output, tail⟩ :=
    actual_decoded_execution_has_byte_trace call initialBytes byte_caller_ready (by decide)
      byte_word_initialized initial_byte_read_matches_word
  exact ⟨final, execution, stopped, pc, sp, bp, output.trans initial_reference_is_nonzero, tail⟩

theorem every_concrete_load_is_a_byte_array_load (index observed : Nat) (small : index < 41)
    (member : observed ∈ decodedReadHeads
      (run index program (entry (initialRegisters call) (wordView initialBytes)))) :
    read64 (byteTrace initialBytes
      (run index program (entry (initialRegisters call) (wordView initialBytes))).stores) observed =
      (run index program (entry (initialRegisters call) (wordView initialBytes))).memory observed := by
  exact every_actual_load_matches_byte_memory call initialBytes byte_caller_ready (by decide)
    (by decide) initial_byte_read_matches_word index small observed member

theorem concrete_upper_four_result_bytes_are_zero (offset : Nat) (small : offset < 4) :
    finalBytes call initialBytes (12292 + offset) = some 0 := by
  have choices : offset = 0 ∨ offset = 1 ∨ offset = 2 ∨ offset = 3 := by omega
  rcases choices with rfl | rfl | rfl | rfl <;> decide

theorem concrete_result_tail_is_a5 (offset : Nat) (lower : 8 ≤ offset) (upper : offset < 16) :
    finalBytes call initialBytes (12288 + offset) = some 0xa5 := by
  change finalBytes call initialBytes (call.result + offset) = some 0xa5
  rw [upper_result_bytes_unchanged call initialBytes byte_caller_ready offset lower upper]
  have choices : offset = 8 ∨ offset = 9 ∨ offset = 10 ∨ offset = 11 ∨
      offset = 12 ∨ offset = 13 ∨ offset = 14 ∨ offset = 15 := by omega
  rcases choices with rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl <;> decide

#print axioms byte_caller_ready
#print axioms byte_word_initialized
#print axioms initial_byte_read_matches_word
#print axioms initial_reference_is_nonzero
#print axioms concrete_byte_result_word
#print axioms concrete_return_and_real_byte_result
#print axioms every_concrete_load_is_a_byte_array_load
#print axioms concrete_upper_four_result_bytes_are_zero
#print axioms concrete_result_tail_is_a5
end HiaF127ByteExamples
