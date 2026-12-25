/-!
The cooperative task model used by the task import profile. Integers 0..3
are the live wire tags. 4 is a ghost state after a terminal operation. A
trapping call has no successor. Cleanup means invocation of the user cancel
function, release counts the successful join/close that consumes the token.
These lemmas assume the user functions satisfy their HIA ownership effects.
No result below asserts correctness of decoded native code.
-/
namespace HiaTask

inductive Action
  | start | poll (answer : Nat) | cancel | join | close | observe

open Action

structure Outcome where
  tag : Nat
  cleanups : Nat
  releases : Nat
  deriving DecidableEq

def step (s : Nat) : Action → Option Outcome
  | start => if s = 0 then some ⟨1,0,0⟩ else none
  | poll x => if s = 1 ∧ x ≤ 1 then some ⟨if x = 1 then 2 else 1,0,0⟩ else none
  | cancel => if s < 2 then some ⟨3,1,0⟩ else
                if s ≤ 3 then some ⟨s,0,0⟩ else none
  | join => if s = 2 then some ⟨4,0,1⟩ else none
  | close => if s = 3 then some ⟨4,0,1⟩ else none
  | observe => if s ≤ 3 then some ⟨s,0,0⟩ else none

theorem poll_range (x : Nat) :
    step 1 (poll x) = match x with
      | 0 => some ⟨1,0,0⟩
      | 1 => some ⟨2,0,0⟩
      | _ + 2 => none := by
  cases x with
  | zero => rfl
  | succ x => cases x with
    | zero => rfl
    | succ x => simp [step]

theorem cancel_stable (s : Nat) (o : Outcome) (h : step s cancel = some o) :
    step o.tag cancel = some ⟨o.tag,0,0⟩ ∧
    (o.cleanups = 1 ↔ s < 2) ∧ (s = 2 → o.tag = 2) := by
  simp only [step] at h
  split at h <;> try split at h
  all_goals simp only [Option.some.injEq, reduceCtorEq] at h
  all_goals subst o; simp [step] <;> (repeat' split) <;> first | omega | simp_all

theorem only_one_terminal (s : Nat) :
    (step s join ≠ none ↔ s = 2) ∧ (step s close ≠ none ↔ s = 3) ∧
    (step s join = none ∨ step s close = none) := by
  simp [step]
  omega

theorem released (a : Action) : step 4 a = none := by
  cases a <;> simp [step]

def run (s : Nat) : List Action → Option Outcome
  | [] => some ⟨s,0,0⟩
  | a :: rest => do
    let p ← step s a
    let q ← run p.tag rest
    return ⟨q.tag, p.cleanups + q.cleanups, p.releases + q.releases⟩

-- Ghost potentials are nonincreasing along any successful trace. Remaining
-- release credit always drops by the observed release count, even when it
-- was the last action of a longer trace.
def live (s : Nat) := if s < 4 then 1 else 0
def cancellable (s : Nat) := if s < 2 then 1 else 0

theorem credit (s : Nat) (a : Action) (p : Outcome) (h : step s a = some p) :
    p.tag ≤ 4 ∧ p.cleanups + cancellable p.tag ≤ cancellable s ∧
    p.releases + live p.tag = live s := by
  cases a <;> simp only [step] at h <;> (repeat' split at h)
  all_goals simp only [Option.some.injEq, reduceCtorEq] at h
  all_goals subst p; simp only [live,cancellable]; (repeat' split) <;> omega

theorem trace (events : List Action) (s : Nat) (o : Outcome)
    (bound : s ≤ 4) (h : run s events = some o) :
    o.tag ≤ 4 ∧ o.cleanups + cancellable o.tag ≤ cancellable s ∧
    o.releases + live o.tag = live s := by
  induction events generalizing s o with
  | nil =>
    simp [run] at h
    subst o
    simp [bound]
  | cons a rest ih =>
    cases hp : step s a with
    | none => simp [run, hp] at h
    | some p =>
      have c := credit s a p hp
      cases hq : run p.tag rest with
      | none => simp [run, hp, hq] at h
      | some q =>
        have d := ih p.tag q c.1 hq
        simp [run, hp, hq] at h
        subst o
        dsimp
        omega

theorem at_most_once (events : List Action) (o : Outcome)
    (h : run 0 events = some o) :
    o.cleanups ≤ 1 ∧ o.releases ≤ 1 ∧ (o.releases = 1 ↔ o.tag = 4) := by
  have c := trace events 0 o (by decide) h
  unfold live cancellable at c
  (repeat' split at c) <;> omega

theorem scratch (i : Fin 512) (k : Fin 5) (h : Fin 5) :
    1048576 + 8*(19+h.val) + 8 ≤ 1048832 ∧
    64 + 8*k.val + 8 ≤ 128 ∧
    1048832 + 128*i.val + 64 + 8*k.val + 8 ≤ 1114368 ∧
    1114368 ≤ 2097152 ∧ (i.val + 1)*5 < 10000 := by
  omega

end HiaTask
