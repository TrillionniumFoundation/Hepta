import HiaEmitterWordStoreSource

namespace HiaEmitterPrimitives
open HiaInitializationPrefix HiaPrivateHeaderWord32 HiaF127Machine HiaF127LittleEndian HiaF127ByteResult
set_option maxRecDepth 8192
set_option maxHeartbeats 200000

/- Scope: final byte-memory observations of exclusively borrowed mutable
buffers with no concurrent or intermediate observation. This does not prove
equal intermediate write traces, atomicity, concurrent visibility, physical
alias separation, instruction-budget equality, or full compiler refinement. -/

theorem candidate_cursor_put_matches (memory : Memory) (length address word : Nat) :
    candidateCursorPut32 memory length address word = actualPut32 memory length address word := by
  simp only [candidateCursorPut32, actualPut32, byte_mask]

theorem candidate_cursor_get_matches (memory : Memory) (length address : Nat) :
    candidateCursorGet32 memory length address = actualGet32 memory length address := by rfl

theorem candidate_loop_matches (length cursor count fuel : Nat) (memory : Memory) (word index : Nat) :
    candidateByteLoop length cursor count fuel memory word index =
      runEmitLoop length cursor count fuel memory word index := by
  induction fuel generalizing memory word index with
  | zero => rfl
  | succ fuel previous =>
      simp only [candidateByteLoop, runEmitLoop, Nat.mod_mod, byte_mask, previous]

/- f45 evaluates this subtraction only after cursor <= length. Source length
casts are identities for real usize lengths below 2^64. -/
def capacityGuard (length cursor count : Nat) : Prop :=
  cursor ≤ length ∧ count ≤ sub64 length cursor

instance (length cursor count : Nat) : Decidable (capacityGuard length cursor count) :=
  inferInstanceAs (Decidable (cursor ≤ length ∧ count ≤ sub64 length cursor))

theorem capacity_guard_exact (length cursor count : Nat) :
    capacityGuard length cursor count ↔ cursor + count ≤ length := by
  unfold capacityGuard
  constructor
  · rintro ⟨inside, enough⟩
    rw [sub64_no_borrow length cursor inside] at enough
    omega
  · intro fits
    have inside : cursor ≤ length := by omega
    exact ⟨inside, by rw [sub64_no_borrow length cursor inside]; omega⟩

theorem candidate_word_store_exact (output : Memory) (length cursor word : Nat)
    (fits : cursor + 8 ≤ length) (lengthBound : length ≤ modulus) :
    candidateWordStore output length cursor word = some (store8 output cursor word) := by
  have canonical : cursor < modulus := by omega
  have inside : cursor ≤ length := by omega
  have enough : 8 ≤ length - cursor := by omega
  simp [candidateWordStore, Nat.mod_eq_of_lt canonical, inside, enough]

def parentEightPath (output workspace : Memory)
    (outputLength workspaceLength cursor word : Nat) : Option (Memory × Memory × Nat) := do
  let written ← candidateByteLoop outputLength cursor 8 9 output word 0
  let updated ← candidateCursorPut32 workspace workspaceLength 56 ((cursor + 8) % modulus)
  pure (written.1, updated.1, 0)

def candidateEightPath (output workspace : Memory)
    (outputLength workspaceLength cursor word : Nat) : Option (Memory × Memory × Nat) := do
  let written ← candidateWordStore output outputLength cursor word
  let updated ← candidateCursorPut32 workspace workspaceLength 56 ((cursor + 8) % modulus)
  pure (written, updated.1, 0)

theorem parent_eight_path_exact (output workspace : Memory)
    (outputLength workspaceLength cursor word : Nat)
    (outputBound : outputLength ≤ modulus) (workspaceBound : workspaceLength ≤ modulus)
    (workspaceFits : 60 ≤ workspaceLength) (fits : cursor + 8 ≤ outputLength)
    (cursorFits : cursor + 8 < 2^32) :
    parentEightPath output workspace outputLength workspaceLength cursor word =
      some (store8 output cursor word, store4 workspace 56 (cursor + 8), 0) := by
  simp only [parentEightPath, candidate_loop_matches, candidate_cursor_put_matches,
    actual_emit_eight_loop output outputLength cursor word fits outputBound,
    cursor_increment64_nowrap cursor cursorFits,
    actualPut32_exact workspace workspaceLength 56 (cursor+8) workspaceFits workspaceBound,
    Option.bind]
  rfl

theorem candidate_eight_path_exact (output workspace : Memory)
    (outputLength workspaceLength cursor word : Nat)
    (outputBound : outputLength ≤ modulus) (workspaceBound : workspaceLength ≤ modulus)
    (workspaceFits : 60 ≤ workspaceLength) (fits : cursor + 8 ≤ outputLength)
    (cursorFits : cursor + 8 < 2^32) :
    candidateEightPath output workspace outputLength workspaceLength cursor word =
      some (store8 output cursor word, store4 workspace 56 (cursor + 8), 0) := by
  simp only [candidateEightPath, candidate_word_store_exact output outputLength cursor word fits outputBound,
    candidate_cursor_put_matches, cursor_increment64_nowrap cursor cursorFits,
    actualPut32_exact workspace workspaceLength 56 (cursor+8) workspaceFits workspaceBound,
    Option.bind]
  rfl

theorem eight_paths_equivalent (output workspace : Memory)
    (outputLength workspaceLength cursor word : Nat)
    (outputBound : outputLength ≤ modulus) (workspaceBound : workspaceLength ≤ modulus)
    (workspaceFits : 60 ≤ workspaceLength) (fits : cursor + 8 ≤ outputLength)
    (cursorFits : cursor + 8 < 2^32) :
    candidateEightPath output workspace outputLength workspaceLength cursor word =
      parentEightPath output workspace outputLength workspaceLength cursor word := by
  rw [candidate_eight_path_exact output workspace outputLength workspaceLength cursor word
    outputBound workspaceBound workspaceFits fits cursorFits,
    parent_eight_path_exact output workspace outputLength workspaceLength cursor word
    outputBound workspaceBound workspaceFits fits cursorFits]

/- The common surrounding branches are arbitrary outcomes. In particular the
short-capacity outcome can contain its exact partially-written memory, cursor,
trap or budget result; it is not replaced by an atomic failed word store.
This is local contextual substitution after the unchanged source prelude,
not a claimed proof of the recursive whole HIA compiler. -/
def sourceBranchContext {α : Type} (fastEight : Option (Memory × Memory × Nat))
    (length cursor phase remaining : Nat) (zero modeZero sizeOnly four loop short : α)
    (finish : Option (Memory × Memory × Nat) → α) : α :=
  if remaining = 0 then zero
  else if phase = 0 then modeZero
  else if phase = 1 then sizeOnly
  else if capacityGuard length cursor remaining then
    if phase = 2 then
      if remaining = 4 then four
      else if remaining = 8 then finish fastEight
      else loop
    else sizeOnly
  else short

theorem eight_context_equivalent {α : Type} (output workspace : Memory)
    (outputLength workspaceLength cursor word phase remaining : Nat)
    (zero modeZero sizeOnly four loop short : α)
    (finish : Option (Memory × Memory × Nat) → α)
    (outputBound : outputLength ≤ modulus) (workspaceBound : workspaceLength ≤ modulus)
    (workspaceFits : 60 ≤ workspaceLength) (cursorFits : cursor + 8 < 2^32) :
    sourceBranchContext (candidateEightPath output workspace outputLength workspaceLength cursor word)
      outputLength cursor phase remaining zero modeZero sizeOnly four loop short finish =
    sourceBranchContext (parentEightPath output workspace outputLength workspaceLength cursor word)
      outputLength cursor phase remaining zero modeZero sizeOnly four loop short finish := by
  by_cases h8 : remaining = 8
  · subst remaining
    by_cases hCapacity : capacityGuard outputLength cursor 8
    · have fits := (capacity_guard_exact outputLength cursor 8).mp hCapacity
      rw [eight_paths_equivalent output workspace outputLength workspaceLength cursor word
        outputBound workspaceBound workspaceFits fits cursorFits]
    · simp only [sourceBranchContext, hCapacity, ite_false]
  · simp only [sourceBranchContext, h8, ite_false]

theorem eight_result_readback (output workspace : Memory)
    (outputLength workspaceLength cursor word : Nat)
    (outputBound : outputLength ≤ modulus) (workspaceBound : workspaceLength ≤ modulus)
    (workspaceFits : 60 ≤ workspaceLength) (fits : cursor + 8 ≤ outputLength)
    (cursorFits : cursor + 8 < 2^32) (wordBound : word < modulus) :
    ∃ afterOutput afterWorkspace,
      candidateEightPath output workspace outputLength workspaceLength cursor word = some (afterOutput,afterWorkspace,0) ∧
      parentEightPath output workspace outputLength workspaceLength cursor word = some (afterOutput,afterWorkspace,0) ∧
      read64 afterOutput cursor = some word ∧
      candidateCursorGet32 afterWorkspace workspaceLength 56 = some (afterWorkspace,cursor+8) := by
  refine ⟨store8 output cursor word, store4 workspace 56 (cursor+8),
    candidate_eight_path_exact output workspace outputLength workspaceLength cursor word
      outputBound workspaceBound workspaceFits fits cursorFits,
    parent_eight_path_exact output workspace outputLength workspaceLength cursor word
      outputBound workspaceBound workspaceFits fits cursorFits,
    read64_after_store8_bounded output cursor word wordBound, ?_⟩
  rw [candidate_cursor_get_matches, actualGet32_after_store4 workspace workspaceLength 56 (cursor+8)
    workspaceFits workspaceBound, Nat.mod_eq_of_lt cursorFits]

theorem cursor_store_frame (workspace : Memory) (cursor other : Nat)
    (away : other < 56 ∨ 60 ≤ other) :
    store4 workspace 56 cursor other = workspace other := by
  have n0 : other ≠ 56 := by omega
  have n1 : other ≠ 57 := by omega
  have n2 : other ≠ 58 := by omega
  have n3 : other ≠ 59 := by omega
  simp [store4, writes, HiaInitializationPrefix.write, n0, n1, n2, n3]

theorem eight_output_workspace_frame (output workspace : Memory) (cursor word : Nat) :
    (∀ other, other < cursor ∨ cursor + 8 ≤ other →
      store8 output cursor word other = output other) ∧
    (∀ other, other < 56 ∨ 60 ≤ other →
      store4 workspace 56 (cursor+8) other = workspace other) := by
  exact ⟨store8_byte_away output cursor word, cursor_store_frame workspace (cursor+8)⟩

theorem short_capacity_stays_short (length cursor remaining : Nat)
    (nonzero : 0 < remaining) (short : ¬ capacityGuard length cursor remaining) :
    ¬ capacityGuard length (cursor+1) (remaining-1) := by
  rw [capacity_guard_exact] at short ⊢
  omega

theorem short_eight_recursive_count (remaining : Nat) (nonzero : 0 < remaining) (small : remaining ≤ 8) :
    remaining - 1 < 8 := by omega

#print axioms candidate_cursor_put_matches
#print axioms candidate_cursor_get_matches
#print axioms candidate_loop_matches
#print axioms capacity_guard_exact
#print axioms candidate_word_store_exact
#print axioms parent_eight_path_exact
#print axioms candidate_eight_path_exact
#print axioms eight_paths_equivalent
#print axioms eight_context_equivalent
#print axioms eight_result_readback
#print axioms cursor_store_frame
#print axioms eight_output_workspace_frame
#print axioms short_capacity_stays_short
#print axioms short_eight_recursive_count
end HiaEmitterPrimitives
