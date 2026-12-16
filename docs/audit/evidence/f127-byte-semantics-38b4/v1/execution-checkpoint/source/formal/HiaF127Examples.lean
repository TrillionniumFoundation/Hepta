import HiaF127Rejection

namespace HiaF127Examples
open HiaF127Decoder HiaF127Machine HiaF127CallBase HiaF127Contract HiaF127Rejection
open HiaInitializationPrefix HiaPrivateHeaderWord32
set_option maxRecDepth 8192
set_option maxHeartbeats 200000

/- These are kernel-checked mathematical instances, not native calls. -/

theorem initialized_word_has_u64_value (bytes : Memory) (index word : Nat)
    (initialized : WordInitialized bytes index) (readWord : read64 bytes index = some word) :
    word < modulus := by
  obtain ⟨a, ha⟩ := initialized 0 (by decide)
  obtain ⟨b, hb⟩ := initialized 1 (by decide)
  obtain ⟨c, hc⟩ := initialized 2 (by decide)
  obtain ⟨d, hd⟩ := initialized 3 (by decide)
  obtain ⟨e, he⟩ := initialized 4 (by decide)
  obtain ⟨f, hf⟩ := initialized 5 (by decide)
  obtain ⟨g, hg⟩ := initialized 6 (by decide)
  obtain ⟨h, hh⟩ := initialized 7 (by decide)
  simp only [Nat.add_zero] at ha
  have exactRead : read64 bytes index = some (pack64 a b c d e f g h) := by
    simp [read64, ha, hb, hc, hd, he, hf, hg, hh]
  have same := Option.some.inj (exactRead.symm.trans readWord)
  rw [← same]
  exact packed_word64_bounded a b c d e f g h

theorem arguments_unchanged (call : Call) (memory : WordMemory)
    (ready : EntryReady call memory) (offset : Nat) (small : offset < 32) :
    (HiaF127Return.state41 call memory).memory (call.args + offset) = memory (call.args + offset) := by
  apply all_other_word_cells_unchanged
  intro member
  rcases write_footprint_inside_frame_or_first_result_word call _ member with frame | result
  · rcases ready.stackArgs with before | after <;> omega
  · rcases ready.argsResult with before | after <;> omega

theorem workspace_unchanged (call : Call) (memory : WordMemory)
    (ready : EntryReady call memory) (offset : Nat) (small : offset < call.length) :
    (HiaF127Return.state41 call memory).memory (call.workspace + offset) = memory (call.workspace + offset) := by
  apply all_other_word_cells_unchanged
  intro member
  rcases write_footprint_inside_frame_or_first_result_word call _ member with frame | result
  · rcases ready.stackWorkspace with before | after <;> omega
  · rcases ready.resultWorkspace with before | after <;> omega

def call : Call := {
  stackBase := 4096, oldBP := 17, args := 8192, result := 12288,
  workspace := 16384, length := 1048576, index := 8,
  budget := 3221225728, returnPC := 2097152, probe := 0,
  word := 0xfedcba9876543210, oldAX := 0, oldCX := 0, oldBX := 23 }

def memoryFor (input : Call) : WordMemory := fun address =>
  if address = input.args then some input.workspace else
  if address = input.args + 8 then some input.length else
  if address = input.args + 16 then some input.index else
  if address = input.args + 24 then some 0x1122334455667788 else
  if address = input.stackBase then some input.probe else
  if address = input.stackBase + 760 then some input.returnPC else
  if address = input.workspace + input.index then some input.word else
  if address = input.result then some 0xa5a5a5a5a5a5a5a5 else
  if address = input.result + 8 then some 0xa5a5a5a5a5a5a5a5 else none

theorem nonempty_call_ready : EntryReady call (memoryFor call) := by
  constructor <;> (try unfold disjoint) <;> decide

def sourceBytes : Memory
  | 8 => some 0x10 | 9 => some 0x32 | 10 => some 0x54 | 11 => some 0x76
  | 12 => some 0x98 | 13 => some 0xba | 14 => some 0xdc | 15 => some 0xfe
  | _ => none

theorem nonempty_word_initialized : WordInitialized sourceBytes call.index := by
  intro byte small
  have alternatives : byte = 0 ∨ byte = 1 ∨ byte = 2 ∨ byte = 3 ∨
      byte = 4 ∨ byte = 5 ∨ byte = 6 ∨ byte = 7 := by omega
  rcases alternatives with h | h | h | h | h | h | h | h <;>
    subst byte <;> exact ⟨_, rfl⟩

theorem nonempty_word_view :
    memoryFor call (call.workspace + call.index) = read64 sourceBytes call.index := by decide

theorem nonempty_nonzero_high_word :
    read64 sourceBytes call.index = some 0xfedcba9876543210 ∧
    read32 sourceBytes call.index = some 0x76543210 := by decide

theorem concrete_success_after_41_steps :
    ∃ final, runActual 41 (entry (initialRegisters call) (memoryFor call)) = some final ∧
      final.stop = .returned ∧ final.pc = 2097152 ∧
      final.registers .sp = 4864 ∧ final.registers .bp = 17 ∧
      final.memory 12288 = some 0x76543210 ∧
      final.memory 12296 = some 0xa5a5a5a5a5a5a5a5 ∧
      final.memory 4832 = some 3220832511 ∧ final.stores.length = 11 := by
  refine ⟨HiaF127Return.state41 call (memoryFor call), ?_, ?_, ?_, ?_, ?_, ?_, ?_, ?_, ?_⟩
  · exact actual_bytes_complete_success call (memoryFor call) nonempty_call_ready (by decide) (by decide)
  · rfl
  · rfl
  · rfl
  · rfl
  · exact exact_result_word call (memoryFor call)
  · exact upper_result_word_unchanged call (memoryFor call) nonempty_call_ready
  · exact exact_saved_budget call (memoryFor call) nonempty_call_ready
  · rfl

theorem concrete_partial_read_refinement :
    (run 41 program (entry (initialRegisters call) (memoryFor call))).memory call.result =
      read32 sourceBytes call.index := by
  rw [complete_success call (memoryFor call) nonempty_call_ready (by decide) (by decide)]
  exact stored_word_matches_initialized_partial_read call (memoryFor call) sourceBytes
    nonempty_word_initialized nonempty_word_view (by decide)

def beyondCall : Call := {call with index := 1048577}
def shortCall : Call := {call with index := 1048569}

theorem beyond_call_ready : EntryReady beyondCall (memoryFor beyondCall) := by
  constructor <;> (try unfold disjoint) <;> decide

theorem short_call_ready : EntryReady shortCall (memoryFor shortCall) := by
  constructor <;> (try unfold disjoint) <;> decide

theorem concrete_beyond_rejected :
    ∃ final, runActual 24 (entry (initialRegisters beyondCall) (memoryFor beyondCall)) = some final ∧
      final.stop = .ud2 ∧ faultOffset final = 130 ∧
      final.memory = writeAll (memoryFor beyondCall) (prefixStores beyondCall) ∧
      final.stores = prefixStores beyondCall :=
  actual_index_beyond_length_rejected beyondCall (memoryFor beyondCall) beyond_call_ready (by decide)

theorem concrete_seven_bytes_rejected :
    ∃ final, runActual 27 (entry (initialRegisters shortCall) (memoryFor shortCall)) = some final ∧
      final.stop = .ud2 ∧ faultOffset final = 141 ∧
      final.memory = writeAll (memoryFor shortCall) (prefixStores shortCall) ∧
      final.stores = prefixStores shortCall :=
  actual_short_word_rejected shortCall (memoryFor shortCall) short_call_ready (by decide) (by decide)

theorem concrete_zero_depth_without_memory :
    ∃ final, runActual 3 (entry (initialRegisters {call with budget := 0}) (fun _ => none)) = some final ∧
      final.stop = .ud2 ∧ final.memory = (fun _ => none) ∧ final.stores = [] :=
  actual_zero_depth_rejected _ _ (by decide)

theorem concrete_low_budget_without_memory :
    ∃ final, runActual 5 (entry (initialRegisters {call with budget := 1}) (fun _ => none)) = some final ∧
      final.stop = .ud2 ∧ final.memory = (fun _ => none) ∧ final.stores = [] :=
  actual_insufficient_budget_rejected _ _ (by decide) (by decide)

def onlyFourBytes : Memory := fun index => if index < 4 then some 0 else none

theorem four_bytes_do_not_supply_an_eight_byte_read :
    read32 onlyFourBytes 0 = some 0 ∧ read64 onlyFourBytes 0 = none := by decide

#print axioms initialized_word_has_u64_value
#print axioms arguments_unchanged
#print axioms workspace_unchanged
#print axioms nonempty_call_ready
#print axioms nonempty_word_initialized
#print axioms nonempty_word_view
#print axioms nonempty_nonzero_high_word
#print axioms concrete_success_after_41_steps
#print axioms concrete_partial_read_refinement
#print axioms beyond_call_ready
#print axioms short_call_ready
#print axioms concrete_beyond_rejected
#print axioms concrete_seven_bytes_rejected
#print axioms concrete_zero_depth_without_memory
#print axioms concrete_low_budget_without_memory
#print axioms four_bytes_do_not_supply_an_eight_byte_read
end HiaF127Examples
