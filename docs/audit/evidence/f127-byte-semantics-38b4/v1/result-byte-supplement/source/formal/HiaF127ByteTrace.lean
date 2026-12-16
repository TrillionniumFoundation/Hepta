import HiaF127LittleEndian

namespace HiaF127ByteTrace
open HiaInitializationPrefix HiaPrivateHeaderWord32
open HiaF127Machine HiaF127CallBase HiaF127Contract HiaF127LittleEndian
set_option maxRecDepth 8192
set_option maxHeartbeats 200000

def wordView (memory : Memory) : WordMemory := fun address => read64 memory address

def byteTrace : Memory → List (Nat × Nat) → Memory
  | memory, [] => memory
  | memory, (address, value) :: rest => byteTrace (store8 memory address value) rest

def safeWindow (target observed : Nat) : Prop :=
  observed = target ∨ separatedWords target observed

theorem separated_symmetric (left right : Nat) :
    separatedWords left right → separatedWords right left := by
  intro separate
  exact separate.symm

theorem store_refines_at (bytes : Memory) (words : WordMemory)
    (target value observed : Nat) (bounded : value < modulus)
    (same : read64 bytes observed = words observed)
    (safe : safeWindow target observed) :
    read64 (store8 bytes target value) observed = store words target value observed := by
  rcases safe with equal | separate
  · subst observed
    rw [read64_after_store8_bounded bytes target value bounded, store_same]
  · have apart : observed ≠ target := by
      rcases separate with before | after <;> omega
    rw [read64_after_separated_store8 bytes target value observed separate,
      store_other words target observed value apart]
    exact same

theorem trace_refines_at (updates : List (Nat × Nat)) (bytes : Memory) (words : WordMemory)
    (observed : Nat) (same : read64 bytes observed = words observed)
    (bounded : ∀ update ∈ updates, update.2 < modulus)
    (safe : ∀ update ∈ updates, safeWindow update.1 observed) :
    read64 (byteTrace bytes updates) observed = writeAll words updates observed := by
  induction updates generalizing bytes words with
  | nil => exact same
  | cons update rest previous =>
    rcases update with ⟨target, value⟩
    have firstBound : value < modulus := bounded (target, value) (by simp)
    have firstSafe : safeWindow target observed := safe (target, value) (by simp)
    have restBound : ∀ update ∈ rest, update.2 < modulus := by
      intro update member; exact bounded update (by simp [member])
    have restSafe : ∀ update ∈ rest, safeWindow update.1 observed := by
      intro update member; exact safe update (by simp [member])
    exact previous (store8 bytes target value) (store words target value)
      (store_refines_at bytes words target value observed firstBound same firstSafe) restBound restSafe

theorem byteTrace_byte_away (updates : List (Nat × Nat)) (bytes : Memory) (observed : Nat)
    (away : ∀ update ∈ updates, observed < update.1 ∨ update.1 + 8 ≤ observed) :
    byteTrace bytes updates observed = bytes observed := by
  induction updates generalizing bytes with
  | nil => rfl
  | cons update rest previous =>
    rcases update with ⟨target, value⟩
    have first := away (target, value) (by simp)
    have remaining : ∀ update ∈ rest, observed < update.1 ∨ update.1 + 8 ≤ observed := by
      intro update member; exact away update (by simp [member])
    change byteTrace (store8 bytes target value) rest observed = bytes observed
    rw [previous (store8 bytes target value) remaining, store8_byte_away bytes target value observed first]

theorem pairwise_members_safe (windows : List Nat) (pairwise : windows.Pairwise separatedWords)
    (target observed : Nat) (targetMember : target ∈ windows) (observedMember : observed ∈ windows) :
    safeWindow target observed := by
  induction windows with
  | nil => simp at targetMember
  | cons head rest previous =>
    obtain ⟨headSeparate, tailSeparate⟩ := List.pairwise_cons.mp pairwise
    rcases List.mem_cons.mp targetMember with atHead | inTail
    · subst target
      rcases List.mem_cons.mp observedMember with atHead | inTail
      · exact Or.inl atHead
      · exact Or.inr (headSeparate observed inTail)
    · rcases List.mem_cons.mp observedMember with atHead | observedTail
      · subst observed
        exact Or.inr (separated_symmetric _ _ (headSeparate target inTail))
      · exact previous tailSeparate inTail observedTail

theorem eight_byte_tail_preserved (bytes : Memory) (target value offset : Nat)
    (upper : 8 ≤ offset) :
    store8 bytes target value (target + offset) = bytes (target + offset) := by
  apply store8_byte_away
  omega

/- A concrete mathematical counterexample records why partial overlaps are
excluded from safeWindow. It is not a target invocation. -/
theorem overlapping_window_changes :
    read64 (store8 (fun _ => some 0) 0 0xffffffffffffffff) 1 = some 0x00ffffffffffffff ∧
    store (wordView (fun _ => some 0)) 0 0xffffffffffffffff 1 = some 0 := by decide

#print axioms separated_symmetric
#print axioms store_refines_at
#print axioms trace_refines_at
#print axioms byteTrace_byte_away
#print axioms pairwise_members_safe
#print axioms eight_byte_tail_preserved
#print axioms overlapping_window_changes
end HiaF127ByteTrace
