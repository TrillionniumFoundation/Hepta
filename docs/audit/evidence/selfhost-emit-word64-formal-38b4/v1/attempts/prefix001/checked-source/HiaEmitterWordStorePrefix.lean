import HiaEmitterWordStore

namespace HiaEmitterPrimitives
open HiaInitializationPrefix HiaPrivateHeaderWord32 HiaF127Machine HiaF127LittleEndian
set_option maxRecDepth 8192
set_option maxHeartbeats 200000

/- Arithmetic and arbitrary-outcome contextual facts for the unchanged f25 /
recursive f45 fallback. A partial-write/trap outcome remains exactly the
supplied outcome. This does not turn the independent source reader into a
proved HIA evaluator, or claim that failed sequential stores roll back. -/

theorem fallback_cursor_step_no_wrap (cursor remaining : Nat)
    (nonzero : 0 < remaining) (wholeFits32 : cursor + remaining < 2^32) :
    (cursor + 1) % modulus = cursor + 1 ∧
    (cursor + 1) % 2^32 = cursor + 1 ∧
    (cursor + 1) + (remaining - 1) = cursor + remaining ∧
    (cursor + 1) + (remaining - 1) < 2^32 := by
  have small32 : cursor + 1 < 2^32 := by omega
  have small64 : cursor + 1 < modulus := by simp only [modulus]; omega
  exact ⟨Nat.mod_eq_of_lt small64, Nat.mod_eq_of_lt small32, by omega, by omega⟩

theorem short_branch_preserves_exact_outcome {α : Type}
    (fastEight : Option (Memory × Memory × Nat)) (length cursor remaining : Nat)
    (zero modeZero sizeOnly four loop short : α)
    (finish : Option (Memory × Memory × Nat) → α)
    (nonzero : 0 < remaining) (shortCapacity : ¬ capacityGuard length cursor remaining) :
    sourceBranchContext fastEight length cursor 2 remaining
      zero modeZero sizeOnly four loop short finish = short := by
  have different : remaining ≠ 0 := by omega
  simp [sourceBranchContext, different, shortCapacity]

theorem below_eight_ignores_word_branch {α : Type}
    (first second : Option (Memory × Memory × Nat)) (length cursor phase remaining : Nat)
    (zero modeZero sizeOnly four loop short : α)
    (finish : Option (Memory × Memory × Nat) → α) (small : remaining < 8) :
    sourceBranchContext first length cursor phase remaining zero modeZero sizeOnly four loop short finish =
      sourceBranchContext second length cursor phase remaining zero modeZero sizeOnly four loop short finish := by
  have different : remaining ≠ 8 := by omega
  simp only [sourceBranchContext, different, ite_false]

theorem successful_fallback_prefix_retains_conditions (length cursor remaining : Nat)
    (nonzero : 0 < remaining) (small : remaining ≤ 8)
    (wholeFits32 : cursor + remaining < 2^32)
    (shortCapacity : ¬ capacityGuard length cursor remaining) :
    remaining - 1 < 8 ∧
    (cursor + 1) % modulus = cursor + 1 ∧
    (cursor + 1) % 2^32 = cursor + 1 ∧
    ¬ capacityGuard length (cursor + 1) (remaining - 1) := by
  have progress := fallback_cursor_step_no_wrap cursor remaining nonzero wholeFits32
  exact ⟨short_eight_recursive_count remaining nonzero small, progress.1, progress.2.1,
    short_capacity_stays_short length cursor remaining nonzero shortCapacity⟩

#print axioms fallback_cursor_step_no_wrap
#print axioms short_branch_preserves_exact_outcome
#print axioms below_eight_ignores_word_branch
#print axioms successful_fallback_prefix_retains_conditions
end HiaEmitterPrimitives
