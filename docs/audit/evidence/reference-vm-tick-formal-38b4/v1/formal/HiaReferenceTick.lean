import HiaReferenceTickSource

namespace HiaReferenceTick
open HiaInitializationPrefix HiaPrivateHeaderWord32 HiaF127Machine HiaF127LittleEndian
set_option maxRecDepth 8192
set_option maxHeartbeats 200000

theorem action_bind_pure {α : Type} (action : Action α) :
    actionBind action actionPure = action := by
  funext memory
  cases h : action memory <;> simp [actionBind, actionPure, h]

theorem action_pure_bind {α β : Type} (value : α) (next : α → Action β) :
    actionBind (actionPure value) next = next value := by rfl

theorem action_bind_assoc {α β γ : Type} (first : Action α)
    (second : α → Action β) (third : β → Action γ) :
    actionBind (actionBind first second) third =
      actionBind first (fun value => actionBind (second value) third) := by
  funext memory
  cases h : first memory <;> simp [actionBind, h]

theorem candidate_fallback_matches (slow : SlowHelpers) (source workspace : View) :
    candidateTickFallback slow source workspace = originalTick slow source workspace := by rfl

theorem candidate_guard_exact (source workspace : View)
    (sourceBound : source.length < modulus) (workspaceBound : workspace.length < modulus) :
    candidateTickGuard source workspace = true ↔
      8 ≤ workspace.length ∧ 16 ≤ source.length := by
  simp [candidateTickGuard, Nat.mod_eq_of_lt sourceBound, Nat.mod_eq_of_lt workspaceBound]

theorem actual_get_guard_zero (workspace : View)
    (bound : workspace.length < modulus) (fits : 8 ≤ workspace.length) :
    actualGetGuard workspace 0 = true := by
  simp [actualGetGuard, Nat.mod_eq_of_lt bound, sub64, fits]

theorem actual_uint_guard_eight (source : View)
    (bound : source.length < modulus) (fits : 16 ≤ source.length) :
    actualUintGuard source 8 8 = true := by
  have inside : 8 ≤ source.length := by omega
  have enough : 8 ≤ source.length - 8 := by omega
  simp [actualUintGuard, Nat.mod_eq_of_lt bound, sub64, inside, enough]

theorem actual_write_guard_zero (workspace : View) (word : Nat)
    (bound : workspace.length < modulus) (fits : 8 ≤ workspace.length) :
    actualWriteGuard workspace 0 word 8 = true := by
  simp [actualWriteGuard, Nat.mod_eq_of_lt bound, sub64, fits]

theorem eight_modulus : (8 : Nat) % modulus = 8 := by decide

theorem actual_get_zero (slow : SlowHelpers) (workspace : View)
    (bound : workspace.length < modulus) (fits : 8 ≤ workspace.length) :
    actualGet slow workspace 0 = loadWord workspace 0 := by
  unfold actualGet
  rw [actual_get_guard_zero workspace bound fits]
  change actionBind (loadWord workspace (0 % modulus)) actionPure = loadWord workspace 0
  simpa using action_bind_pure (loadWord workspace 0)

theorem actual_uint_eight (slow : SlowHelpers) (source : View)
    (bound : source.length < modulus) (fits : 16 ≤ source.length) :
    actualUint slow source 8 8 = loadWord source 8 := by
  unfold actualUint
  rw [actual_uint_guard_eight source bound fits]
  change actionBind (loadWord source (8 % modulus)) actionPure = loadWord source 8
  rw [eight_modulus]
  exact action_bind_pure (loadWord source 8)

theorem actual_put_zero (slow : SlowHelpers) (workspace : View) (word : Nat)
    (bound : workspace.length < modulus) (fits : 8 ≤ workspace.length) :
    actualPut slow workspace 0 word =
      actionBind (storeWord workspace 0 word) (fun _ => actionPure 0) := by
  change actionBind (actualWrite slow workspace 0 word 8) actionPure = _
  rw [action_bind_pure]
  unfold actualWrite
  rw [actual_write_guard_zero workspace word bound fits]
  rfl

/- The only specialized calls are the actual f82, f84/f83 and f81 fast regions.
The arbitrary slow-region functions disappear under the complete range guard. -/
theorem original_tick_matches_fast (slow : SlowHelpers) (source workspace : View)
    (sourceBound : source.length < modulus) (workspaceBound : workspace.length < modulus)
    (sourceFits : 16 ≤ source.length) (workspaceFits : 8 ≤ workspace.length) :
    originalTick slow source workspace = candidateTickFast source workspace := by
  have get := actual_get_zero slow workspace workspaceBound workspaceFits
  have uint := actual_uint_eight slow source sourceBound sourceFits
  have put (word : Nat) := actual_put_zero slow workspace word workspaceBound workspaceFits
  change actionBind (actualGet slow workspace 0) (fun counter =>
      actionBind (actualPut slow workspace 0 ((counter + 1) % modulus)) (fun _ =>
      actionBind (actualUint slow source 8 8) (fun limit =>
      actionPure (if (decide ((counter + 1) % modulus > limit) : Bool) then 0 else 1)))) =
    actionBind (loadWord workspace (0 % modulus)) (fun counter =>
      actionBind (storeWord workspace (0 % modulus) ((counter + 1) % modulus)) (fun _ =>
      actionBind (loadWord source (8 % modulus)) (fun limit =>
      actionPure (if (decide ((counter + 1) % modulus > limit) : Bool) then 0 else 1))))
  simp only [get, put, uint, Nat.zero_mod, eight_modulus, action_bind_assoc, action_pure_bind]

theorem fast_tick_shared_memory_specification (source workspace : View)
    (sourceFits : 16 ≤ source.length) (workspaceFits : 8 ≤ workspace.length) :
    candidateTickFast source workspace = tickSpecification source workspace := by
  funext memory
  change (actionBind (loadWord workspace 0) (fun counter =>
    actionBind (storeWord workspace 0 (nextCounter counter)) (fun _ =>
    actionBind (loadWord source (8 % modulus)) (fun limit =>
    actionPure (if (decide (nextCounter counter > limit) : Bool) then 0 else 1))))) memory =
      tickSpecification source workspace memory
  rw [eight_modulus]
  have sourceInside : 8 ≤ source.length := by omega
  have sourceEnough : 8 ≤ source.length - 8 := by omega
  cases counterRead : read64 memory workspace.base with
  | none =>
      simp [tickSpecification, loadWord, storeWord, actionBind, actionPure,
        workspaceFits, sourceInside, sourceEnough, counterRead]
  | some counter =>
      cases limitRead : read64 (store8 memory workspace.base (nextCounter counter)) (source.base + 8) with
      | none =>
          simp [tickSpecification, loadWord, storeWord, actionBind, actionPure,
            workspaceFits, sourceInside, sourceEnough, counterRead, comparisonResult, limitRead]
      | some limit =>
          simp [tickSpecification, loadWord, storeWord, actionBind, actionPure,
            workspaceFits, sourceInside, sourceEnough, counterRead, comparisonResult, limitRead]

theorem original_tick_shared_memory_specification (slow : SlowHelpers) (source workspace : View)
    (sourceBound : source.length < modulus) (workspaceBound : workspace.length < modulus)
    (sourceFits : 16 ≤ source.length) (workspaceFits : 8 ≤ workspace.length) :
    originalTick slow source workspace = tickSpecification source workspace := by
  rw [original_tick_matches_fast slow source workspace sourceBound workspaceBound sourceFits workspaceFits,
      fast_tick_shared_memory_specification source workspace sourceFits workspaceFits]

/- Equality retains the shared final memory on both success and failure and
holds for every possible interpretation of the unchanged slow helper bodies.
Valid views and canonical usize lengths are an external invocation contract.
This is not a whole-VM/native implementation or evaluator-fuel refinement. -/
theorem complete_tick_local_equivalence (slow : SlowHelpers) (source workspace : View)
    (sourceBound : source.length < modulus) (workspaceBound : workspace.length < modulus) :
    candidateTick slow source workspace = originalTick slow source workspace := by
  by_cases fast : candidateTickGuard source workspace = true
  · obtain ⟨workspaceFits, sourceFits⟩ := (candidate_guard_exact source workspace sourceBound workspaceBound).mp fast
    simp only [candidateTick, fast, ite_true]
    exact (original_tick_matches_fast slow source workspace sourceBound workspaceBound sourceFits workspaceFits).symm
  · simp only [candidateTick, fast, ite_false]
    exact candidate_fallback_matches slow source workspace

#print axioms action_bind_pure
#print axioms action_pure_bind
#print axioms action_bind_assoc
#print axioms candidate_fallback_matches
#print axioms candidate_guard_exact
#print axioms actual_get_guard_zero
#print axioms actual_uint_guard_eight
#print axioms actual_write_guard_zero
#print axioms eight_modulus
#print axioms actual_get_zero
#print axioms actual_uint_eight
#print axioms actual_put_zero
#print axioms original_tick_matches_fast
#print axioms fast_tick_shared_memory_specification
#print axioms original_tick_shared_memory_specification
#print axioms complete_tick_local_equivalence
end HiaReferenceTick
