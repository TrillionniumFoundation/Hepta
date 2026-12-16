import HiaReferenceTick

namespace HiaReferenceTick
open HiaInitializationPrefix HiaPrivateHeaderWord32 HiaF127Machine HiaF127LittleEndian HiaF127Contract
set_option maxRecDepth 8192
set_option maxHeartbeats 200000

theorem next_counter_bounded (counter : Nat) : nextCounter counter < modulus := by
  exact Nat.mod_lt _ (by decide)

theorem next_counter_no_wrap (counter : Nat) (fits : counter + 1 < modulus) :
    nextCounter counter = counter + 1 := by
  exact Nat.mod_eq_of_lt fits

theorem next_counter_wrap : nextCounter (modulus - 1) = 0 := by decide

theorem comparison_zero_iff (steps limit : Nat) :
    comparisonResult steps limit = 0 ↔ steps > limit := by
  by_cases exceeded : steps > limit <;> simp [comparisonResult, exceeded]

theorem comparison_one_iff (steps limit : Nat) :
    comparisonResult steps limit = 1 ↔ steps ≤ limit := by
  by_cases exceeded : steps > limit
  · have denied : ¬ steps ≤ limit := by omega
    simp [comparisonResult, exceeded, denied]
  · have allowed : steps ≤ limit := by omega
    simp [comparisonResult, exceeded, allowed]

theorem comparison_only_zero_or_one (steps limit : Nat) :
    comparisonResult steps limit = 0 ∨ comparisonResult steps limit = 1 := by
  by_cases exceeded : steps > limit <;> simp [comparisonResult, exceeded]

theorem wrapped_zero_counter_continues (limit : Nat) :
    comparisonResult (nextCounter (modulus - 1)) limit = 1 := by
  rw [next_counter_wrap]
  simp [comparisonResult]

theorem guarded_tick_success (slow : SlowHelpers) (source workspace : View)
    (memory : Memory) (counter limit : Nat)
    (sourceBound : source.length < modulus) (workspaceBound : workspace.length < modulus)
    (sourceFits : 16 ≤ source.length) (workspaceFits : 8 ≤ workspace.length)
    (counterRead : read64 memory workspace.base = some counter)
    (limitRead : read64 (store8 memory workspace.base (nextCounter counter)) (source.base + 8) = some limit) :
    candidateTick slow source workspace memory =
      .ok (store8 memory workspace.base (nextCounter counter)) (comparisonResult (nextCounter counter) limit) := by
  rw [complete_tick_local_equivalence slow source workspace sourceBound workspaceBound,
      original_tick_shared_memory_specification slow source workspace sourceBound workspaceBound sourceFits workspaceFits]
  simp [tickSpecification, counterRead, limitRead]

theorem updated_counter_readback (memory : Memory) (workspace : View) (counter : Nat) :
    read64 (store8 memory workspace.base (nextCounter counter)) workspace.base = some (nextCounter counter) := by
  exact read64_after_store8_bounded memory workspace.base (nextCounter counter) (next_counter_bounded counter)

theorem tick_write_frame (memory : Memory) (workspace : View) (counter other : Nat)
    (away : other < workspace.base ∨ workspace.base + 8 ≤ other) :
    store8 memory workspace.base (nextCounter counter) other = memory other := by
  exact store8_byte_away memory workspace.base (nextCounter counter) other away

theorem guarded_tick_counter_and_frame (slow : SlowHelpers) (source workspace : View)
    (memory : Memory) (counter limit : Nat)
    (sourceBound : source.length < modulus) (workspaceBound : workspace.length < modulus)
    (sourceFits : 16 ≤ source.length) (workspaceFits : 8 ≤ workspace.length)
    (counterRead : read64 memory workspace.base = some counter)
    (limitRead : read64 (store8 memory workspace.base (nextCounter counter)) (source.base + 8) = some limit) :
    ∃ after, candidateTick slow source workspace memory = .ok after (comparisonResult (nextCounter counter) limit) ∧
      read64 after workspace.base = some (nextCounter counter) ∧
      ∀ other, other < workspace.base ∨ workspace.base + 8 ≤ other → after other = memory other := by
  exact ⟨store8 memory workspace.base (nextCounter counter),
    guarded_tick_success slow source workspace memory counter limit sourceBound workspaceBound
      sourceFits workspaceFits counterRead limitRead,
    updated_counter_readback memory workspace counter, tick_write_frame memory workspace counter⟩

/- No separation premise is used in guarded_tick_success or the main local
equivalence theorem. This optional lemma permits a pre-store limit read only
when its eight-byte window is disjoint from the counter's write window. -/
theorem separated_limit_read_unchanged (memory : Memory) (source workspace : View) (counter : Nat)
    (separate : separatedWords workspace.base (source.base + 8)) :
    read64 (store8 memory workspace.base (nextCounter counter)) (source.base + 8) =
      read64 memory (source.base + 8) := by
  exact read64_after_separated_store8 memory workspace.base (nextCounter counter) (source.base + 8) separate

theorem same_base_limit_read_unchanged (memory : Memory) (source workspace : View) (counter : Nat)
    (same : source.base = workspace.base) :
    read64 (store8 memory workspace.base (nextCounter counter)) (source.base + 8) =
      read64 memory (source.base + 8) := by
  apply separated_limit_read_unchanged
  unfold separatedWords
  left
  omega

/- General overlapping mathematical views need not be admitted by the HIA
ownership verifier. The theorem does not grant an alias permission. It shows
that, if such valid views are supplied to the operation contract, the limit
read observes the counter store in the exact order present in the source. -/
theorem coincident_limit_reads_updated_counter (memory : Memory) (source workspace : View) (counter : Nat)
    (sameWord : source.base + 8 = workspace.base) :
    read64 (store8 memory workspace.base (nextCounter counter)) (source.base + 8) = some (nextCounter counter) := by
  rw [sameWord]
  exact updated_counter_readback memory workspace counter

theorem coincident_limit_tick_continues (slow : SlowHelpers) (source workspace : View)
    (memory : Memory) (counter : Nat)
    (sourceBound : source.length < modulus) (workspaceBound : workspace.length < modulus)
    (sourceFits : 16 ≤ source.length) (workspaceFits : 8 ≤ workspace.length)
    (counterRead : read64 memory workspace.base = some counter)
    (sameWord : source.base + 8 = workspace.base) :
    candidateTick slow source workspace memory = .ok (store8 memory workspace.base (nextCounter counter)) 1 := by
  have result := guarded_tick_success slow source workspace memory counter (nextCounter counter)
    sourceBound workspaceBound sourceFits workspaceFits counterRead
    (coincident_limit_reads_updated_counter memory source workspace counter sameWord)
  simpa [comparisonResult] using result

theorem missing_limit_premise_retains_written_memory (slow : SlowHelpers) (source workspace : View)
    (memory : Memory) (counter : Nat)
    (sourceBound : source.length < modulus) (workspaceBound : workspace.length < modulus)
    (sourceFits : 16 ≤ source.length) (workspaceFits : 8 ≤ workspace.length)
    (counterRead : read64 memory workspace.base = some counter)
    (unavailable : read64 (store8 memory workspace.base (nextCounter counter)) (source.base + 8) = none) :
    candidateTick slow source workspace memory =
      .failed (store8 memory workspace.base (nextCounter counter)) .unavailablePremise := by
  rw [complete_tick_local_equivalence slow source workspace sourceBound workspaceBound,
      original_tick_shared_memory_specification slow source workspace sourceBound workspaceBound sourceFits workspaceFits]
  simp [tickSpecification, counterRead, unavailable]

theorem actual_uint_guard_short (source : View)
    (bound : source.length < modulus) (short : source.length < 16) :
    actualUintGuard source 8 8 = false := by
  by_cases inside : 8 ≤ source.length
  · have insufficient : ¬ 8 ≤ source.length - 8 := by omega
    simp [actualUintGuard, Nat.mod_eq_of_lt bound, sub64, inside, insufficient]
  · simp [actualUintGuard, Nat.mod_eq_of_lt bound, sub64, inside]

theorem short_source_guard_false (source workspace : View)
    (bound : source.length < modulus) (short : source.length < 16) :
    candidateTickGuard source workspace = false := by
  have insufficient : ¬ 16 ≤ source.length := by omega
  simp [candidateTickGuard, Nat.mod_eq_of_lt bound, insufficient]

theorem short_workspace_guard_false (source workspace : View)
    (bound : workspace.length < modulus) (short : workspace.length < 8) :
    candidateTickGuard source workspace = false := by
  have insufficient : ¬ 8 ≤ workspace.length := by omega
  simp [candidateTickGuard, Nat.mod_eq_of_lt bound, insufficient]

theorem short_source_entire_original_preserved (slow : SlowHelpers) (source workspace : View)
    (bound : source.length < modulus) (short : source.length < 16) :
    candidateTick slow source workspace = originalTick slow source workspace := by
  unfold candidateTick
  rw [short_source_guard_false source workspace bound short]
  exact candidate_fallback_matches slow source workspace

theorem short_workspace_entire_original_preserved (slow : SlowHelpers) (source workspace : View)
    (bound : workspace.length < modulus) (short : workspace.length < 8) :
    candidateTick slow source workspace = originalTick slow source workspace := by
  unfold candidateTick
  rw [short_workspace_guard_false source workspace bound short]
  exact candidate_fallback_matches slow source workspace

/- The complete short-source failure is kept, including a counter write that
precedes the failing read. The premise states the retained helper's outcome;
it is not replaced by a fabricated atomic load or a rollback operation. -/
theorem short_source_late_failure_keeps_exact_memory (slow : SlowHelpers) (source workspace : View)
    (memory failedMemory : Memory) (counter : Nat) (fault : Fault)
    (sourceBound : source.length < modulus) (workspaceBound : workspace.length < modulus)
    (sourceShort : source.length < 16) (workspaceFits : 8 ≤ workspace.length)
    (counterRead : read64 memory workspace.base = some counter)
    (lateFailure : slow.uint source 8 8 (store8 memory workspace.base (nextCounter counter)) = .failed failedMemory fault) :
    candidateTick slow source workspace memory = .failed failedMemory fault := by
  rw [short_source_entire_original_preserved slow source workspace sourceBound sourceShort]
  have get := actual_get_zero slow workspace workspaceBound workspaceFits
  have put (word : Nat) := actual_put_zero slow workspace word workspaceBound workspaceFits
  have uint : actualUint slow source 8 8 = slow.uint source 8 8 := by
    unfold actualUint
    rw [actual_uint_guard_short source sourceBound sourceShort]
    rfl
  change (actionBind (actualGet slow workspace 0) (fun count =>
    actionBind (actualPut slow workspace 0 (nextCounter count)) (fun _ =>
    actionBind (actualUint slow source 8 8) (fun limit =>
    actionPure (if (decide (nextCounter count > limit) : Bool) then 0 else 1))))) memory =
      .failed failedMemory fault
  simp only [get, put, uint, action_bind_assoc, action_pure_bind]
  simp [actionBind, actionPure, loadWord, storeWord, workspaceFits, counterRead, lateFailure]

theorem short_source_read_failure_does_not_rollback (slow : SlowHelpers) (source workspace : View)
    (memory : Memory) (counter : Nat) (fault : Fault)
    (sourceBound : source.length < modulus) (workspaceBound : workspace.length < modulus)
    (sourceShort : source.length < 16) (workspaceFits : 8 ≤ workspace.length)
    (counterRead : read64 memory workspace.base = some counter)
    (lateFailure : slow.uint source 8 8 (store8 memory workspace.base (nextCounter counter)) =
      .failed (store8 memory workspace.base (nextCounter counter)) fault) :
    candidateTick slow source workspace memory = .failed (store8 memory workspace.base (nextCounter counter)) fault := by
  exact short_source_late_failure_keeps_exact_memory slow source workspace memory
    (store8 memory workspace.base (nextCounter counter)) counter fault sourceBound workspaceBound
    sourceShort workspaceFits counterRead lateFailure

#print axioms next_counter_bounded
#print axioms next_counter_no_wrap
#print axioms next_counter_wrap
#print axioms comparison_zero_iff
#print axioms comparison_one_iff
#print axioms comparison_only_zero_or_one
#print axioms wrapped_zero_counter_continues
#print axioms guarded_tick_success
#print axioms updated_counter_readback
#print axioms tick_write_frame
#print axioms guarded_tick_counter_and_frame
#print axioms separated_limit_read_unchanged
#print axioms same_base_limit_read_unchanged
#print axioms coincident_limit_reads_updated_counter
#print axioms coincident_limit_tick_continues
#print axioms missing_limit_premise_retains_written_memory
#print axioms actual_uint_guard_short
#print axioms short_source_guard_false
#print axioms short_workspace_guard_false
#print axioms short_source_entire_original_preserved
#print axioms short_workspace_entire_original_preserved
#print axioms short_source_late_failure_keeps_exact_memory
#print axioms short_source_read_failure_does_not_rollback
end HiaReferenceTick
