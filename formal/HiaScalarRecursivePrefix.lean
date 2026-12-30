/- Explicit finite observations, not whole-program equivalence.

The concrete checker must establish the indexed transition relation for every
reachable input region and close the union of terminal regions. This file proves
composition of that abstract relation. It does not prove the Python/SMT encoder,
Core admission, or any recursive native backend implementation correct.
-/
import Lean.Elab.Tactic.Omega

namespace HiaScalarRecursivePrefix

inductive Stop where
  | eventLimit
  | callDepth
  | returned
  | trapped (code : Nat)
  deriving DecidableEq, Repr

inductive Step (State Event : Type) where
  | next (event : Event) (state : State)
  | stop (event : Event) (reason : Stop)

def observe (step : State → Step State Event) : Nat → State → List Event × Stop
  | 0, _ => ([], .eventLimit)
  | n + 1, state =>
    match step state with
    | .next event after =>
      let suffix := observe step n after
      (event :: suffix.1, suffix.2)
    | .stop event reason => ([event], reason)

/- The index decreases at every event. The zero case makes no assertion about
   the next transition; extending a proof to a larger index is a new obligation. -/
inductive Related (left : L → Step L Event) (right : R → Step R Event) :
    Nat → L → R → Prop where
  | zero (l r) : Related left right 0 l r
  | next {n l r event l' r'}
      (leftStep : left l = .next event l')
      (rightStep : right r = .next event r')
      (tail : Related left right n l' r') : Related left right (n + 1) l r
  | stop {n l r event reason}
      (leftStep : left l = .stop event reason)
      (rightStep : right r = .stop event reason) : Related left right (n + 1) l r

theorem related_observations {left : L → Step L Event} {right : R → Step R Event}
    {n l r} (related : Related left right n l r) :
    observe left n l = observe right n r := by
  induction related with
  | zero => rfl
  | next leftStep rightStep tail ih =>
    simp only [observe, leftStep, rightStep]
    rw [ih]
  | stop leftStep rightStep => simp only [observe, leftStep, rightStep]

theorem zero_observes_no_next_step (left : L → Step L Event)
    (right : R → Step R Event) (l : L) (r : R) :
    observe left 0 l = observe right 0 r := rfl

theorem stop_on_final_event_preserves_reason (step : State → Step State Event)
    (state : State) (event : Event) (reason : Stop)
    (stops : step state = .stop event reason) :
    observe step 1 state = ([event], reason) := by
  simp only [observe, stops]

def firstTrap (previous current : Option Nat) : Option Nat :=
  match previous with
  | some code => some code
  | none => current

theorem first_trap_cannot_be_replaced (code : Nat) (later : Option Nat) :
    firstTrap (some code) later = some code := rfl

theorem absent_prior_trap_observes_current (current : Option Nat) :
    firstTrap none current = current := rfl

inductive Event (Value : Type) where
  | call (callee : String) (arguments : List Value)
  | returned (values : List Value)
  | edge (target : String) (arguments : List Value)
  | branch (condition : Bool) (target : String) (arguments : List Value)
  | trap (code : Nat)
  deriving DecidableEq, Repr

def callStep (limit : Nat) (calleeName : String) (arguments : List Value)
    (callee : Frame) (frames : List Frame) : Step (List Frame) (Event Value) :=
  if frames.length < limit then .next (.call calleeName arguments) (callee :: frames)
  else .stop (.call calleeName arguments) .callDepth

theorem call_pushes_exact_callee (limit : Nat) (name : String) (arguments : List Value)
    (callee : Frame) (frames : List Frame) (room : frames.length < limit) :
    callStep limit name arguments callee frames =
      .next (.call name arguments) (callee :: frames) := by
  simp [callStep, room]

theorem depth_stop_still_observes_call (limit : Nat) (name : String)
    (arguments : List Value) (callee : Frame) (frames : List Frame)
    (full : ¬frames.length < limit) :
    callStep limit name arguments callee frames =
      .stop (.call name arguments) .callDepth := by
  simp [callStep, full]

def returnStep (resume : Frame → List Value → Frame) (older : List Frame)
    (values : List Value) : Step (List Frame) (Event Value) :=
  match older with
  | [] => .stop (.returned values) .returned
  | caller :: rest => .next (.returned values) (resume caller values :: rest)

theorem root_return_finishes (resume : Frame → List Value → Frame)
    (values : List Value) :
    returnStep resume [] values = .stop (.returned values) .returned := rfl

theorem return_restores_saved_continuation (resume : Frame → List Value → Frame)
    (caller : Frame) (rest : List Frame) (values : List Value) :
    returnStep resume (caller :: rest) values =
      .next (.returned values) (resume caller values :: rest) := rfl

/- This closed counterexample explains why Related n is not unbounded
   equivalence. The first event agrees and the second event differs. -/
def leftExample (n : Nat) : Step Nat Nat := .next 0 (n + 1)
def rightExample (n : Nat) : Step Nat Nat := .next (if n = 0 then 0 else 1) (n + 1)

theorem one_event_agrees : observe leftExample 1 0 = observe rightExample 1 0 := by
  decide

theorem two_events_disagree : observe leftExample 2 0 ≠ observe rightExample 2 0 := by
  decide

end HiaScalarRecursivePrefix
