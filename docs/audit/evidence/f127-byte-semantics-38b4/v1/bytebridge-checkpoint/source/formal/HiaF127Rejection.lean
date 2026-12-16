import HiaF127Contract

/-!
The model's pc is the decoded continuation cursor. On UD2 it has already
advanced by the two-byte instruction width; faultOffset recovers the decoded
UD2 location. This does not model the operating system's exception delivery.
The range failures execute the ordinary prologue and its seven stack stores,
but perform no workspace read or result write. Budget failures precede every
memory access and require no readable-memory premise.
-/
namespace HiaF127Rejection
open HiaF127Decoder HiaF127Machine HiaF127CallBase HiaF127Prefix HiaF127Contract
set_option maxRecDepth 8192
set_option maxHeartbeats 200000

def faultOffset (state : State) : Nat := state.pc - 2

theorem index_beyond_length_at_prefix (call : Call) (memory : WordMemory)
    (beyond : call.length < call.index) :
    (run 3 program (prefixState call memory)).stop = .ud2 ∧
    faultOffset (run 3 program (prefixState call memory)) = 130 ∧
    (run 3 program (prefixState call memory)).memory = (prefixState call memory).memory ∧
    (run 3 program (prefixState call memory)).stores = prefixStores call := by
  have notBelow : ¬ call.index < call.length := by omega
  have notEqual : call.index ≠ call.length := by omega
  simp [run, step, prefixState, prefixRegisters, execute, HiaF127Machine.read,
    condition, notBelow, notEqual, faultOffset]

theorem fewer_than_eight_at_prefix (call : Call) (memory : WordMemory)
    (within : call.index ≤ call.length) (short : call.length - call.index < 8) :
    (run 6 program (prefixState call memory)).stop = .ud2 ∧
    faultOffset (run 6 program (prefixState call memory)) = 141 ∧
    (run 6 program (prefixState call memory)).memory = (prefixState call memory).memory ∧
    (run 6 program (prefixState call memory)).stores = prefixStores call := by
  have noBorrow : ¬ call.length < call.index := by omega
  rcases Nat.eq_or_lt_of_le within with same | below
  · simp [run, step, prefixState, prefixRegisters, execute, HiaF127Machine.read,
      HiaF127Machine.write, setReg, condition, sub64, same, faultOffset]
  · have notEqual : call.index ≠ call.length := by omega
    simp [run, step, prefixState, prefixRegisters, execute, HiaF127Machine.read,
      HiaF127Machine.write, setReg, condition, sub64, within, below, noBorrow,
      notEqual, short, faultOffset]

theorem actual_index_beyond_length_rejected (call : Call) (memory : WordMemory)
    (ready : EntryReady call memory) (beyond : call.length < call.index) :
    ∃ final, runActual 24 (entry (initialRegisters call) memory) = some final ∧
      final.stop = .ud2 ∧ faultOffset final = 130 ∧
      final.memory = writeAll memory (prefixStores call) ∧
      final.stores = prefixStores call := by
  refine ⟨run 3 program (prefixState call memory), ?_, ?_⟩
  · rw [actual_execution_uses_decoded_instructions,
      run_add 21 3 program (entry (initialRegisters call) memory), prefix_execution call memory ready]
  · exact index_beyond_length_at_prefix call memory beyond

theorem actual_short_word_rejected (call : Call) (memory : WordMemory)
    (ready : EntryReady call memory) (within : call.index ≤ call.length)
    (short : call.length - call.index < 8) :
    ∃ final, runActual 27 (entry (initialRegisters call) memory) = some final ∧
      final.stop = .ud2 ∧ faultOffset final = 141 ∧
      final.memory = writeAll memory (prefixStores call) ∧
      final.stores = prefixStores call := by
  refine ⟨run 6 program (prefixState call memory), ?_, ?_⟩
  · rw [actual_execution_uses_decoded_instructions,
      run_add 21 6 program (entry (initialRegisters call) memory), prefix_execution call memory ready]
  · exact fewer_than_eight_at_prefix call memory within short

theorem actual_zero_depth_rejected (registers : Registers) (memory : WordMemory)
    (zeroDepth : ((registers .dx % 2^32) &&& 0x1ff) = 0) :
    ∃ final, runActual 3 (entry registers memory) = some final ∧
      final.stop = .ud2 ∧ final.memory = memory ∧ final.stores = [] := by
  exact ⟨run 3 program (entry registers memory),
    actual_execution_uses_decoded_instructions _ _,
    zero_depth_traps_before_memory registers memory zeroDepth⟩

theorem actual_insufficient_budget_rejected (registers : Registers) (memory : WordMemory)
    (depth : ((registers .dx % 2^32) &&& 0x1ff) ≠ 0)
    (insufficient : registers .dx < debit) :
    ∃ final, runActual 5 (entry registers memory) = some final ∧
      final.stop = .ud2 ∧ final.memory = memory ∧ final.stores = [] := by
  exact ⟨run 5 program (entry registers memory),
    actual_execution_uses_decoded_instructions _ _,
    insufficient_stack_traps_before_memory registers memory depth insufficient⟩

theorem range_failure_stores_stay_on_stack (call : Call) (address value : Nat)
    (member : (address, value) ∈ prefixStores call) :
    call.stackBase ≤ address ∧ address + 8 ≤ call.stackBase + 760 := by
  simp [prefixStores, Prod.mk.injEq] at member
  rcases member with h | h | h | h | h | h | h <;> omega

theorem range_failure_preserves_result_words (call : Call) (memory : WordMemory)
    (ready : EntryReady call memory) (offset : Nat) (small : offset < 16) :
    writeAll memory (prefixStores call) (call.result + offset) = memory (call.result + offset) := by
  apply writeAll_away
  intro update member
  rcases update with ⟨address, value⟩
  have bounds := range_failure_stores_stay_on_stack call address value member
  rcases ready.stackResult with before | after <;> omega

#print axioms index_beyond_length_at_prefix
#print axioms fewer_than_eight_at_prefix
#print axioms actual_index_beyond_length_rejected
#print axioms actual_short_word_rejected
#print axioms actual_zero_depth_rejected
#print axioms actual_insufficient_budget_rejected
#print axioms range_failure_stores_stay_on_stack
#print axioms range_failure_preserves_result_words
end HiaF127Rejection
