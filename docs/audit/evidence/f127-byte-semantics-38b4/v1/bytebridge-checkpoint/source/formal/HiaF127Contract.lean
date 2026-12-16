import HiaF127Return

/-!
The success and rejection statements concern the preserved body in the stated
integer/eight-byte-window machine model. EntryReady requires nonwrapping,
separated argument/result/workspace/stack ranges and the actual argument,
probe, and return words. These are caller premises, not facts manufactured by
the decoder. Page permissions, physical aliases, instruction fetch and a full
x86 implementation are outside this finite model.
-/
namespace HiaF127Contract
open HiaF127Decoder HiaF127Machine HiaF127CallBase HiaF127Prefix HiaF127Return
open HiaInitializationPrefix HiaPrivateHeaderWord32
set_option maxRecDepth 8192
set_option maxHeartbeats 200000

theorem run_add (first second : Nat) (instructions : List Located) (state : State) :
    run (first + second) instructions state = run second instructions (run first instructions state) := by
  induction first generalizing state with
  | zero => simp only [Nat.zero_add, run]
  | succ first previous =>
      simpa [Nat.succ_add, run] using previous (step instructions state)

theorem complete_success (call : Call) (memory : WordMemory) (ready : EntryReady call memory)
    (readable : call.index + 8 ≤ call.length)
    (wordRead : memory (call.workspace + call.index) = some call.word) :
    run 41 program (entry (initialRegisters call) memory) = state41 call memory := by
  calc
    run 41 program (entry (initialRegisters call) memory) =
        run 20 program (run 21 program (entry (initialRegisters call) memory)) :=
      run_add 21 20 program (entry (initialRegisters call) memory)
    _ = run 20 program (prefixState call memory) := by rw [prefix_execution call memory ready]
    _ = state41 call memory := return_execution call memory ready readable wordRead

theorem actual_bytes_complete_success (call : Call) (memory : WordMemory) (ready : EntryReady call memory)
    (readable : call.index + 8 ≤ call.length)
    (wordRead : memory (call.workspace + call.index) = some call.word) :
    runActual 41 (entry (initialRegisters call) memory) = some (state41 call memory) := by
  rw [actual_execution_uses_decoded_instructions, complete_success call memory ready readable wordRead]

theorem exact_return_registers (call : Call) (memory : WordMemory) :
    (state41 call memory).stop = .returned ∧
    (state41 call memory).pc = call.returnPC ∧
    (state41 call memory).registers .sp = call.stackBase + 768 ∧
    (state41 call memory).registers .bp = call.oldBP ∧
    (state41 call memory).registers .si = call.result ∧
    (state41 call memory).registers .dx = call.length - call.index ∧
    (state41 call memory).registers .ax = call.word &&& 0xffffffff := by
  simp [state41]

def writeAddresses (call : Call) : List Nat :=
  [call.stackBase + 752, call.stackBase + 736, call.stackBase + 744,
   call.stackBase + 720, call.stackBase + 728, call.stackBase + 704,
   call.stackBase + 688, call.stackBase + 672, call.stackBase + 656,
   call.stackBase + 640, call.result]

theorem exactly_ten_stack_writes_and_one_result_write (call : Call) (memory : WordMemory) :
    (state41 call memory).stores.map Prod.fst = writeAddresses call ∧
    (state41 call memory).stores.length = 11 := by constructor <;> rfl

theorem exact_saved_budget (call : Call) (memory : WordMemory) (ready : EntryReady call memory) :
    (state41 call memory).memory (call.stackBase + 736) = some (call.budget - debit) := by
  have apart : call.stackBase + 736 ≠ call.result := by
    simpa using disjoint_addresses _ _ _ _ 736 0 ready.stackResult (by decide) (by decide)
  simp [state41, memory11, memory10, memory9, memory8, memory7, memory6,
    memory5, memory4, memory3, memory2, store, apart]

theorem exact_result_word (call : Call) (memory : WordMemory) :
    (state41 call memory).memory call.result = some (call.word &&& 0xffffffff) := by
  simp [state41, memory11, store]

theorem upper_result_word_unchanged (call : Call) (memory : WordMemory) (ready : EntryReady call memory) :
    (state41 call memory).memory (call.result + 8) = memory (call.result + 8) := by
  have apart : ∀ n, n < 768 → call.result + 8 ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (disjoint_addresses _ _ _ _ n 8 ready.stackResult small (by decide))
  have secondWord : call.result + 8 ≠ call.result := by omega
  simp [state41, memory11, memory10, memory9, memory8, memory7, memory6,
    memory5, memory4, memory3, memory2, memory1, memory0, store, apart, secondWord]

theorem writeAll_away (updates : List (Nat × Nat)) (memory : WordMemory) (address : Nat)
    (away : ∀ update ∈ updates, address ≠ update.1) :
    writeAll memory updates address = memory address := by
  induction updates generalizing memory with
  | nil => rfl
  | cons update rest previous =>
      have head : address ≠ update.1 := away update (by simp)
      have tail : ∀ item ∈ rest, address ≠ item.1 := by
        intro item member
        exact away item (by simp [member])
      rcases update with ⟨target, value⟩
      simpa [writeAll, store, head] using previous (store memory target value) tail

theorem memory_is_exact_write_trace (call : Call) (memory : WordMemory) :
    (state41 call memory).memory = writeAll memory (state41 call memory).stores := by rfl

theorem all_other_word_cells_unchanged (call : Call) (memory : WordMemory) (address : Nat)
    (away : address ∉ writeAddresses call) :
    (state41 call memory).memory address = memory address := by
  rw [memory_is_exact_write_trace]
  apply writeAll_away
  intro update member same
  apply away
  have mapped : update.1 ∈ (state41 call memory).stores.map Prod.fst := List.mem_map_of_mem member
  rw [(exactly_ten_stack_writes_and_one_result_write call memory).1] at mapped
  simpa [same] using mapped

def separatedWords (left right : Nat) : Prop := left + 8 ≤ right ∨ right + 8 ≤ left

theorem actual_write_windows_do_not_overlap (call : Call) (memory : WordMemory)
    (ready : EntryReady call memory) :
    (writeAddresses call).Pairwise separatedWords := by
  rcases ready.stackResult with before | after
  all_goals
    simp [writeAddresses, separatedWords, List.pairwise_cons, Nat.add_assoc]
    omega

theorem write_footprint_inside_frame_or_first_result_word (call : Call) (address : Nat)
    (member : address ∈ writeAddresses call) :
    (call.stackBase ≤ address ∧ address + 8 ≤ call.stackBase + 760) ∨ address = call.result := by
  simp [writeAddresses] at member
  rcases member with h | h | h | h | h | h | h | h | h | h | h <;> omega

theorem write_windows_avoid_workspace_read (call : Call) (memory : WordMemory)
    (ready : EntryReady call memory) (readable : call.index + 8 ≤ call.length)
    (address : Nat) (member : address ∈ writeAddresses call) :
    separatedWords address (call.workspace + call.index) := by
  rcases write_footprint_inside_frame_or_first_result_word call address member with inStack | atResult
  · rcases ready.stackWorkspace with before | after
    all_goals unfold separatedWords; omega
  · subst address
    rcases ready.resultWorkspace with before | after
    all_goals unfold separatedWords; omega

theorem masked_result_is_u32 (word : Nat) : word &&& 0xffffffff < 2^32 := by
  change word &&& (2^32 - 1) < 2^32
  rw [Nat.and_two_pow_sub_one_eq_mod]
  exact Nat.mod_lt _ (by decide)

theorem written_upper_four_bytes_are_zero (word : Nat) :
    (word &&& 0xffffffff) / 2^32 = 0 :=
  Nat.div_eq_of_lt (masked_result_is_u32 word)

theorem stored_word_matches_initialized_partial_read
    (call : Call) (memory : WordMemory) (bytes : Memory)
    (initialized : WordInitialized bytes call.index)
    (view : memory (call.workspace + call.index) = read64 bytes call.index)
    (wordRead : memory (call.workspace + call.index) = some call.word) :
    (state41 call memory).memory call.result = read32 bytes call.index := by
  have sourceRead : read64 bytes call.index = some call.word := view.symm.trans wordRead
  have same := initialized_read64_mask_eq_read32 bytes call.index initialized
  rw [exact_result_word]
  simpa [sourceRead] using same

theorem actual_call_refines_initialized_partial_read
    (call : Call) (memory : WordMemory) (ready : EntryReady call memory)
    (readable : call.index + 8 ≤ call.length) (bytes : Memory)
    (initialized : WordInitialized bytes call.index)
    (view : memory (call.workspace + call.index) = read64 bytes call.index)
    (wordRead : memory (call.workspace + call.index) = some call.word) :
    ∃ final, runActual 41 (entry (initialRegisters call) memory) = some final ∧
      final.stop = .returned ∧ final.pc = call.returnPC ∧
      final.registers .sp = call.stackBase + 768 ∧ final.registers .bp = call.oldBP ∧
      final.memory call.result = read32 bytes call.index ∧
      final.memory (call.result + 8) = memory (call.result + 8) ∧
      final.stores.map Prod.fst = writeAddresses call := by
  refine ⟨state41 call memory, actual_bytes_complete_success call memory ready readable wordRead,
    ?_, ?_, ?_, ?_, ?_, upper_result_word_unchanged call memory ready,
    (exactly_ten_stack_writes_and_one_result_write call memory).1⟩
  · rfl
  · rfl
  · rfl
  · rfl
  · exact stored_word_matches_initialized_partial_read call memory bytes initialized view wordRead

theorem filled_header_call_refines_partial_read
    (call : Call) (memory : WordMemory) (ready : EntryReady call memory)
    (initial : Memory) (values : Nat → Byte) (updates : List (Nat × Byte))
    (workspace : 1048576 ≤ call.length) (field : call.index ≤ 248)
    (view : memory (call.workspace + call.index) =
      read64 (writes (fillPrefix initial values 256) updates) call.index)
    (wordRead : memory (call.workspace + call.index) = some call.word) :
    (run 41 program (entry (initialRegisters call) memory)).memory call.result =
      read32 (writes (fillPrefix initial values 256) updates) call.index := by
  have readable := header_word_inside_workspace call.length call.index workspace field
  rw [complete_success call memory ready readable wordRead]
  exact stored_word_matches_initialized_partial_read call memory _
    (filled_then_written_header_readable initial values updates call.index field) view wordRead

theorem packed_budget_debit (stackBytes depth : Nat) (stackEnough : 768 ≤ stackBytes)
    (depthPositive : 0 < depth) :
    (stackBytes * 512 + depth) - debit = (stackBytes - 768) * 512 + (depth - 1) := by
  unfold debit
  omega

#print axioms run_add
#print axioms complete_success
#print axioms actual_bytes_complete_success
#print axioms exact_return_registers
#print axioms exactly_ten_stack_writes_and_one_result_write
#print axioms exact_saved_budget
#print axioms exact_result_word
#print axioms upper_result_word_unchanged
#print axioms writeAll_away
#print axioms memory_is_exact_write_trace
#print axioms all_other_word_cells_unchanged
#print axioms actual_write_windows_do_not_overlap
#print axioms write_footprint_inside_frame_or_first_result_word
#print axioms write_windows_avoid_workspace_read
#print axioms masked_result_is_u32
#print axioms written_upper_four_bytes_are_zero
#print axioms stored_word_matches_initialized_partial_read
#print axioms actual_call_refines_initialized_partial_read
#print axioms filled_header_call_refines_partial_read
#print axioms packed_budget_debit
end HiaF127Contract
