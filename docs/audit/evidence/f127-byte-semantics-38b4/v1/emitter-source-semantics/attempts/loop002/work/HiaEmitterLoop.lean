import HiaEmitterReads

namespace HiaEmitterPrimitives
open HiaInitializationPrefix HiaPrivateHeaderWord32 HiaF127Machine HiaF127LittleEndian
set_option maxRecDepth 8192
set_option maxHeartbeats 200000

/- The successful mode-2 f71 loop: eight stores selected by the f70 literal.
The index addition and output address remain wrapped 64-bit operations.
The explicit fuel counts loop-head visits, not machine instructions or time.
-/
def runEmitLoop (length cursor count : Nat) :
    Nat → Memory → Nat → Nat → Option (Memory × Nat × Nat)
  | 0, _, _, _ => none
  | fuel + 1, memory, word, index =>
    if index < count then do
      let memory' ← checkedStore memory length ((cursor + index) % modulus)
        (BitVec.ofNat 8 (word &&& 255))
      runEmitLoop length cursor count fuel memory' (word / 256) ((index + 1) % modulus)
    else some (memory, word, index)

theorem actual_emit_eight_loop (memory : Memory) (length cursor word : Nat)
    (fits : cursor + 8 ≤ length) (lengthBound : length ≤ modulus) :
    runEmitLoop length cursor 8 9 memory word 0 =
      some (store8 memory cursor word, word / modulus, 8) := by
  have smallIndex : ∀ i, i ≤ 8 → i % modulus = i := by
    intro i small
    apply Nat.mod_eq_of_lt
    simp only [modulus]
    omega
  have within := address_in_range cursor 8 length
  have nowrap := address_nowrap cursor 8 length
  have first : cursor % modulus = cursor := by simpa using nowrap 0 fits lengthBound (by decide)
  have inside : cursor < length := by simpa using within 0 fits (by decide)
  simp only [runEmitLoop, checkedStore, Nat.mod_mod, first, inside,
    nowrap 1 fits lengthBound (by decide), nowrap 2 fits lengthBound (by decide),
    nowrap 3 fits lengthBound (by decide), nowrap 4 fits lengthBound (by decide),
    nowrap 5 fits lengthBound (by decide), nowrap 6 fits lengthBound (by decide),
    nowrap 7 fits lengthBound (by decide),
    within 1 fits (by decide), within 2 fits (by decide), within 3 fits (by decide),
    within 4 fits (by decide), within 5 fits (by decide), within 6 fits (by decide),
    within 7 fits (by decide), byte_mask, store8, writes, byteOf,
    smallIndex 1 (by decide), smallIndex 2 (by decide), smallIndex 3 (by decide),
    smallIndex 4 (by decide), smallIndex 5 (by decide), smallIndex 6 (by decide),
    smallIndex 7 (by decide), smallIndex 8 (by decide),
    Nat.div_div_eq_div_mul, Nat.add_zero, Nat.mul_zero, Nat.pow_zero, Nat.div_one,
    Nat.reduceLT, Nat.reduceAdd, Nat.reduceMod, ite_true, ite_false, Option.bind]
  rfl

theorem actual_emit_eight_reads_back (memory : Memory) (length cursor word : Nat)
    (fits : cursor + 8 ≤ length) (lengthBound : length ≤ modulus) (wordBound : word < modulus) :
    ∃ final, runEmitLoop length cursor 8 9 memory word 0 = some (final,0,8) ∧
      actualGet64 final length cursor = some (final,word) := by
  refine ⟨store8 memory cursor word, ?_, ?_⟩
  · rw [actual_emit_eight_loop memory length cursor word fits lengthBound,
      Nat.div_eq_of_lt wordBound]
  · rw [actualGet64_after_store8 memory length cursor word fits lengthBound,
      Nat.mod_eq_of_lt wordBound]

theorem actual_emit_eight_frame (memory : Memory) (length cursor word other : Nat)
    (fits : cursor + 8 ≤ length) (lengthBound : length ≤ modulus)
    (away : other < cursor ∨ cursor + 8 ≤ other) :
    ∃ final, runEmitLoop length cursor 8 9 memory word 0 = some (final,word/modulus,8) ∧
      final other = memory other := by
  exact ⟨store8 memory cursor word, actual_emit_eight_loop memory length cursor word fits lengthBound,
    store8_byte_away memory cursor word other away⟩

#print axioms actual_emit_eight_loop
#print axioms actual_emit_eight_reads_back
#print axioms actual_emit_eight_frame
end HiaEmitterPrimitives
