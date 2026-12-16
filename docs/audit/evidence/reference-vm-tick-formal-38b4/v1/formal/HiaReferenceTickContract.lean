import HiaF127LittleEndian

namespace HiaReferenceTick
open HiaInitializationPrefix HiaPrivateHeaderWord32 HiaF127Machine HiaF127LittleEndian

/- Shared byte memory; views may overlap. Natural addresses are a mathematical
coordinate system, not a proof of physical pointer validity or nonwrap.
External views are live, authorized and stable throughout an invocation.
No concurrent/intermediate observation or evaluator fuel is modeled. -/
structure View where
  base : Nat
  length : Nat

inductive Fault where
  | bounds
  | unavailablePremise
  | retained (code : Nat)

/- A failed operation retains its exact current memory. This is deliberately
not StateT Memory (Except Fault), which would erase memory on failure. -/
inductive Outcome (α : Type) where
  | ok (memory : Memory) (value : α)
  | failed (memory : Memory) (fault : Fault)

abbrev Action (α : Type) := Memory → Outcome α

def actionPure {α : Type} (value : α) : Action α :=
  fun memory => .ok memory value

def actionBind {α β : Type} (action : Action α) (next : α → Action β) : Action β :=
  fun memory => match action memory with
    | .ok after value => next value after
    | .failed after fault => .failed after fault

instance : Monad Action where
  pure := actionPure
  bind := actionBind

/- Word operations use the existing complete little-endian byte definitions.
An unavailable byte is a missing mathematical readability premise, not a
claim that hardware or the runtime detects uninitialized memory. -/
def loadWord (view : View) (index : Nat) : Action Nat := fun memory =>
  if index ≤ view.length ∧ 8 ≤ view.length - index then
    match read64 memory (view.base + index) with
      | some word => .ok memory word
      | none => .failed memory .unavailablePremise
  else .failed memory .bounds

def storeWord (view : View) (index word : Nat) : Action Unit := fun memory =>
  if index ≤ view.length ∧ 8 ≤ view.length - index then
    .ok (store8 memory (view.base + index) word) ()
  else .failed memory .bounds

/- Each function denotes the entire retained slow region of the corresponding
actual helper. It may retain a partially written memory or any failure code.
No proof of these loop bodies is assumed in the local substitution theorem;
the same arbitrary operations are used on both sides. -/
structure SlowHelpers where
  uint : View → Nat → Nat → Action Nat
  get : View → Nat → Action Nat
  put : View → Nat → Nat → Nat → Action Nat

def nextCounter (counter : Nat) : Nat := (counter + 1) % modulus

def comparisonResult (steps limit : Nat) : Nat :=
  if steps > limit then 0 else 1

/- Read the limit from the memory AFTER the workspace write. This preserves
aliasing and the updated memory even if the later read cannot be justified. -/
def tickSpecification (source workspace : View) : Action Nat := fun memory =>
  match read64 memory workspace.base with
  | none => .failed memory .unavailablePremise
  | some counter =>
    let steps := nextCounter counter
    let after := store8 memory workspace.base steps
    match read64 after (source.base + 8) with
    | none => .failed after .unavailablePremise
    | some limit => .ok after (comparisonResult steps limit)

end HiaReferenceTick
