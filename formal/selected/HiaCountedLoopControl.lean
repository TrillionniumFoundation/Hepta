import Lean.Elab.Tactic.Omega
import HiaCapabilityCallCfg

/- Positive unsigned counter transitions for a selected normal CFG cycle.
   The source observer separately checks the comparison, subtraction, and
   simultaneous block-argument maps. Runtime failure and wall time are not
   modeled by this relation. -/
namespace HiaCountedLoopControl

def Step (modulus before after : Nat) : Prop :=
  before < modulus ∧ 0 < before ∧ after = (before - 1) % modulus

theorem step_rank {modulus before after : Nat} (step : Step modulus before after) :
    after + 1 = before := by
  obtain ⟨bounded, positive, output⟩ := step
  have less : before - 1 < modulus := by omega
  rw [output, Nat.mod_eq_of_lt less]
  omega

theorem step_bounded {modulus before after : Nat} (step : Step modulus before after) :
    after < modulus := by
  have rank := step_rank step
  have bound := step.1
  omega

inductive Trace (modulus : Nat) : Nat → Nat → Nat → Prop where
  | empty (value) : Trace modulus 0 value value
  | next {count before middle after} : Step modulus before middle →
      Trace modulus count middle after → Trace modulus (count + 1) before after

theorem trace_rank {modulus count before after : Nat}
    (trace : Trace modulus count before after) : after + count = before := by
  induction trace with
  | empty => omega
  | next step _ ih =>
      have rank := step_rank step
      omega

theorem trace_length_bounded {modulus count before after : Nat}
    (trace : Trace modulus count before after) : count ≤ before := by
  have rank := trace_rank trace
  omega

theorem completed_iterations {modulus count before : Nat}
    (trace : Trace modulus count before 0) : count = before := by
  have rank := trace_rank trace
  omega

theorem normal_trace_exists {modulus before : Nat} (bounded : before < modulus) :
    Trace modulus before before 0 := by
  induction before with
  | zero => exact Trace.empty 0
  | succ before ih =>
      have smaller : before < modulus := by omega
      have step : Step modulus (before + 1) before := by
        refine ⟨bounded, by omega, ?_⟩
        simp [Nat.mod_eq_of_lt smaller]
      exact Trace.next step (ih smaller)

theorem no_infinite_positive_cycles {modulus : Nat} (values : Nat → Nat)
    (steps : ∀ index, Step modulus (values index) (values (index + 1))) : False := by
  have conserved : ∀ index, values index + index = values 0 := by
    intro index
    induction index with
    | zero => omega
    | succ index ih =>
        have rank := step_rank (steps index)
        omega
  have impossible := conserved (values 0 + 1)
  omega

/- One complete normal control execution. Base accounts for root entry,
   setup, the final header and normal finish. Period includes every caller
   operation/terminator and every nonrecursive leaf entry/body/return. -/
inductive Execution (modulus base period : Nat) : Nat → Nat → Prop where
  | finish : Execution modulus base period 0 base
  | cycle {before after ticks} : Step modulus before after →
      Execution modulus base period after ticks →
      Execution modulus base period before (period + ticks)

theorem execution_ticks {modulus base period before ticks : Nat}
    (execution : Execution modulus base period before ticks) :
    ticks = base + before * period := by
  induction execution with
  | finish => simp
  | @cycle before after ticks step _ ih =>
      have rank := step_rank step
      rw [← rank, Nat.add_mul, Nat.one_mul]
      omega

theorem normal_execution_exists {modulus base period before : Nat}
    (bounded : before < modulus) :
    Execution modulus base period before (base + before * period) := by
  induction before with
  | zero => simpa using Execution.finish (modulus := modulus) (base := base) (period := period)
  | succ before ih =>
      have smaller : before < modulus := by omega
      have step : Step modulus (before + 1) before := by
        refine ⟨bounded, by omega, ?_⟩
        simp [Nat.mod_eq_of_lt smaller]
      have composed := Execution.cycle step (ih smaller)
      simpa [Nat.add_mul, Nat.add_assoc, Nat.add_comm, Nat.add_left_comm] using composed

end HiaCountedLoopControl
