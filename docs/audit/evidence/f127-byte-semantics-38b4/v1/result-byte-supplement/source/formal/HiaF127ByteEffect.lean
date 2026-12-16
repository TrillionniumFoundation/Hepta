import HiaF127ByteTrace

namespace HiaF127ByteEffect
open HiaInitializationPrefix HiaPrivateHeaderWord32
open HiaF127Decoder HiaF127Machine HiaF127CallBase HiaF127Contract HiaF127Return
open HiaF127Examples HiaF127LittleEndian HiaF127ByteTrace
set_option maxRecDepth 8192
set_option maxHeartbeats 200000

def actualStores (call : Call) : List (Nat × Nat) := (state41 call (fun _ => none)).stores

def finalBytes (call : Call) (bytes : Memory) : Memory := byteTrace bytes (actualStores call)

def observationWindows (call : Call) : List Nat := writeAddresses call ++
  [call.stackBase, call.args, call.args + 8, call.args + 16,
   call.workspace + call.index, call.stackBase + 760, call.result + 8]

theorem stores_independent_of_initial_memory (call : Call) (memory : WordMemory) :
    (state41 call memory).stores = actualStores call := by rfl

theorem actual_values_are_words (call : Call) (memory : WordMemory)
    (ready : EntryReady call memory) (wordBound : call.word < modulus)
    (update : Nat × Nat) (member : update ∈ actualStores call) : update.2 < modulus := by
  have oldBP := ready.oldBPBound
  have result := ready.resultBound
  have workspace := ready.workspaceBound
  have index := ready.indexU32
  have budget := ready.budgetBound
  have masked := masked_result_is_u32 call.word
  have small32 : 2^32 < modulus := by decide
  simp only [actualStores, state41, List.mem_cons, List.not_mem_nil, or_false] at member
  rcases member with rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl <;>
    dsimp <;> omega

theorem actual_member_address (call : Call) (update : Nat × Nat)
    (member : update ∈ actualStores call) : update.1 ∈ writeAddresses call := by
  have mapped : update.1 ∈ (actualStores call).map Prod.fst := List.mem_map_of_mem member
  exact mapped

theorem actual_member_extent (call : Call) (update : Nat × Nat)
    (member : update ∈ actualStores call) :
    (call.stackBase + 640 ≤ update.1 ∧ update.1 + 8 ≤ call.stackBase + 760) ∨ update.1 = call.result := by
  have mapped := actual_member_address call update member
  simp only [writeAddresses, List.mem_cons, List.not_mem_nil, or_false] at mapped
  rcases mapped with h | h | h | h | h | h | h | h | h | h | h <;> omega

theorem actual_store_addresses_do_not_wrap (call : Call) (memory : WordMemory)
    (ready : EntryReady call memory) (update : Nat × Nat) (member : update ∈ actualStores call) :
    update.1 + 8 < modulus := by
  have stack := ready.stackBound
  have result := ready.resultBound
  rcases actual_member_extent call update member with frame | output <;> omega

theorem safe_in_written_windows (call : Call) (memory : WordMemory)
    (ready : EntryReady call memory) (observed : Nat) (observedMember : observed ∈ writeAddresses call)
    (update : Nat × Nat) (member : update ∈ actualStores call) : safeWindow update.1 observed :=
  pairwise_members_safe (writeAddresses call) (actual_write_windows_do_not_overlap call memory ready)
    update.1 observed (actual_member_address call update member) observedMember

theorem safe_in_other_region (call : Call) (region length observed : Nat)
    (stackSeparate : disjoint call.stackBase 768 region length)
    (resultSeparate : disjoint call.result 16 region length)
    (within : region ≤ observed ∧ observed + 8 ≤ region + length)
    (update : Nat × Nat) (member : update ∈ actualStores call) : safeWindow update.1 observed := by
  right
  rcases actual_member_extent call update member with frame | output
  · rcases stackSeparate with before | after <;> unfold separatedWords <;> omega
  · rcases resultSeparate with before | after <;> unfold separatedWords <;> omega

theorem all_observation_windows_safe (call : Call) (memory : WordMemory)
    (ready : EntryReady call memory) (readable : call.index + 8 ≤ call.length)
    (observed : Nat) (observedMember : observed ∈ observationWindows call)
    (update : Nat × Nat) (member : update ∈ actualStores call) : safeWindow update.1 observed := by
  rcases List.mem_append.mp observedMember with written | other
  · exact safe_in_written_windows call memory ready observed written update member
  · simp only [List.mem_cons, List.not_mem_nil, or_false] at other
    rcases other with rfl | rfl | rfl | rfl | rfl | rfl | rfl
    · right
      rcases actual_member_extent call update member with frame | output
      · unfold separatedWords; omega
      · rcases ready.stackResult with before | after <;> unfold separatedWords <;> omega
    · exact safe_in_other_region call call.args 32 call.args ready.stackArgs ready.argsResult.symm
        (by omega) update member
    · exact safe_in_other_region call call.args 32 (call.args + 8) ready.stackArgs ready.argsResult.symm
        (by omega) update member
    · exact safe_in_other_region call call.args 32 (call.args + 16) ready.stackArgs ready.argsResult.symm
        (by omega) update member
    · exact safe_in_other_region call call.workspace call.length (call.workspace + call.index)
        ready.stackWorkspace ready.resultWorkspace (by omega) update member
    · right
      rcases actual_member_extent call update member with frame | output
      · unfold separatedWords; omega
      · rcases ready.stackResult with before | after <;> unfold separatedWords <;> omega
    · right
      rcases actual_member_extent call update member with frame | output
      · rcases ready.stackResult with before | after <;> unfold separatedWords <;> omega
      · unfold separatedWords; omega

theorem final_byte_trace_refines_window (call : Call) (bytes : Memory)
    (ready : EntryReady call (wordView bytes)) (readable : call.index + 8 ≤ call.length)
    (wordBound : call.word < modulus) (observed : Nat)
    (member : observed ∈ observationWindows call) :
    read64 (finalBytes call bytes) observed = (state41 call (wordView bytes)).memory observed := by
  rw [memory_is_exact_write_trace, stores_independent_of_initial_memory]
  exact trace_refines_at (actualStores call) bytes (wordView bytes) observed rfl
    (actual_values_are_words call (wordView bytes) ready wordBound)
    (all_observation_windows_safe call (wordView bytes) ready readable observed member)

theorem every_prefix_refines_window (call : Call) (bytes : Memory)
    (ready : EntryReady call (wordView bytes)) (readable : call.index + 8 ≤ call.length)
    (wordBound : call.word < modulus) (before after : List (Nat × Nat))
    (split : before ++ after = actualStores call)
    (observed : Nat) (member : observed ∈ observationWindows call) :
    read64 (byteTrace bytes before) observed = writeAll (wordView bytes) before observed := by
  have original : ∀ update ∈ before, update ∈ actualStores call := by
    intro update inside
    rw [← split]
    exact List.mem_append_left _ inside
  exact trace_refines_at before bytes (wordView bytes) observed rfl
    (fun update inside => actual_values_are_words call (wordView bytes) ready wordBound update (original update inside))
    (fun update inside => all_observation_windows_safe call (wordView bytes) ready readable observed member update (original update inside))

theorem final_result_is_partial_read32 (call : Call) (bytes : Memory)
    (ready : EntryReady call (wordView bytes)) (readable : call.index + 8 ≤ call.length)
    (initialized : WordInitialized bytes (call.workspace + call.index))
    (wordRead : read64 bytes (call.workspace + call.index) = some call.word) :
    read64 (finalBytes call bytes) call.result = read32 bytes (call.workspace + call.index) := by
  have bounded := initialized_word_has_u64_value bytes (call.workspace + call.index) call.word initialized wordRead
  rw [final_byte_trace_refines_window call bytes ready readable bounded call.result
    (by simp [observationWindows, writeAddresses]), exact_result_word]
  have same := initialized_read64_mask_eq_read32 bytes (call.workspace + call.index) initialized
  simpa [wordRead] using same

theorem saved_budget_in_real_bytes (call : Call) (bytes : Memory)
    (ready : EntryReady call (wordView bytes)) (readable : call.index + 8 ≤ call.length)
    (wordBound : call.word < modulus) :
    read64 (finalBytes call bytes) (call.stackBase + 736) = some (call.budget - debit) := by
  rw [final_byte_trace_refines_window call bytes ready readable wordBound (call.stackBase + 736)
    (by simp [observationWindows, writeAddresses])]
  exact exact_saved_budget call (wordView bytes) ready

theorem upper_result_bytes_unchanged (call : Call) (bytes : Memory)
    (ready : EntryReady call (wordView bytes)) (offset : Nat) (lower : 8 ≤ offset) (upper : offset < 16) :
    finalBytes call bytes (call.result + offset) = bytes (call.result + offset) := by
  apply byteTrace_byte_away
  intro update member
  rcases actual_member_extent call update member with frame | output
  · rcases ready.stackResult with before | after <;> omega
  · omega

theorem argument_bytes_unchanged (call : Call) (bytes : Memory)
    (ready : EntryReady call (wordView bytes)) (offset : Nat) (small : offset < 32) :
    finalBytes call bytes (call.args + offset) = bytes (call.args + offset) := by
  apply byteTrace_byte_away
  intro update member
  rcases actual_member_extent call update member with frame | output
  · rcases ready.stackArgs with before | after <;> omega
  · rcases ready.argsResult with before | after <;> omega

theorem workspace_bytes_unchanged (call : Call) (bytes : Memory)
    (ready : EntryReady call (wordView bytes)) (offset : Nat) (small : offset < call.length) :
    finalBytes call bytes (call.workspace + offset) = bytes (call.workspace + offset) := by
  apply byteTrace_byte_away
  intro update member
  rcases actual_member_extent call update member with frame | output
  · rcases ready.stackWorkspace with before | after <;> omega
  · rcases ready.resultWorkspace with before | after <;> omega

theorem actual_decoded_execution_has_byte_trace (call : Call) (bytes : Memory)
    (ready : EntryReady call (wordView bytes)) (readable : call.index + 8 ≤ call.length)
    (initialized : WordInitialized bytes (call.workspace + call.index))
    (wordRead : read64 bytes (call.workspace + call.index) = some call.word) :
    ∃ final, runActual 41 (entry (initialRegisters call) (wordView bytes)) = some final ∧
      final.stop = .returned ∧ final.pc = call.returnPC ∧
      final.registers .sp = call.stackBase + 768 ∧ final.registers .bp = call.oldBP ∧
      read64 (byteTrace bytes final.stores) call.result = read32 bytes (call.workspace + call.index) ∧
      (∀ offset, 8 ≤ offset → offset < 16 →
        byteTrace bytes final.stores (call.result + offset) = bytes (call.result + offset)) := by
  refine ⟨state41 call (wordView bytes), ?_, ?_, ?_, ?_, ?_, ?_, ?_⟩
  · exact actual_bytes_complete_success call (wordView bytes) ready readable wordRead
  · rfl
  · rfl
  · rfl
  · rfl
  · exact final_result_is_partial_read32 call bytes ready readable initialized wordRead
  · exact upper_result_bytes_unchanged call bytes ready

#print axioms stores_independent_of_initial_memory
#print axioms actual_values_are_words
#print axioms actual_member_address
#print axioms actual_member_extent
#print axioms actual_store_addresses_do_not_wrap
#print axioms safe_in_written_windows
#print axioms safe_in_other_region
#print axioms all_observation_windows_safe
#print axioms final_byte_trace_refines_window
#print axioms every_prefix_refines_window
#print axioms final_result_is_partial_read32
#print axioms saved_budget_in_real_bytes
#print axioms upper_result_bytes_unchanged
#print axioms argument_bytes_unchanged
#print axioms workspace_bytes_unchanged
#print axioms actual_decoded_execution_has_byte_trace
end HiaF127ByteEffect
