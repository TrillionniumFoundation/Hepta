/-!
Model for hia_compare_u8. The parser and assembler are separate obligations.
Once two pure, total functions on bytes have been obtained, the first
difference completely decides this finite relation. No byte in the compiler's
output needs to execute to determine this source-level relation.
-/
namespace HiaU8Table

def scan (f g : Nat → Nat) : Nat → Option Nat
  | 0 => none
  | n+1 =>
    match scan f g n with
    | some x => some x
    | none => if f n = g n then none else some n

theorem scan_ok (f g : Nat → Nat) (n : Nat) :
    (scan f g n = none ↔ ∀ i, i < n → f i = g i) ∧
    (∀ x, scan f g n = some x →
      x < n ∧ f x ≠ g x ∧ ∀ i, i < x → f i = g i) := by
  induction n with
  | zero => simp [scan]
  | succ n ih =>
    rw [scan]
    cases h : scan f g n with
    | none =>
      have prev := ih.1.mp h
      by_cases eq : f n = g n
      · simp only [if_pos eq]
        constructor
        · constructor
          · intro _ i hi
            by_cases e : i = n
            · simpa [e] using eq
            · exact prev i (by omega)
          · intro _
            trivial
        · simp
      · simp only [if_neg eq]
        constructor
        · constructor
          · intro contra
            contradiction
          · intro allEq
            exact False.elim (eq (allEq n (by omega)))
        · intro x hx
          have e : n = x := Option.some.inj hx
          subst x
          exact ⟨by omega, eq, prev⟩
    | some x =>
      obtain ⟨hx, diff, prev⟩ := ih.2 x h
      constructor
      · constructor
        · intro contra
          contradiction
        · intro allEq
          exact False.elim (diff (allEq x (by omega)))
      · intro y hy
        have e : x = y := Option.some.inj hy
        subst y
        exact ⟨by omega, diff, prev⟩

theorem complete (f g : Nat → Nat) :
    scan f g 256 = none ↔ ∀ i : Fin 256, f i.val = g i.val := by
  rw [(scan_ok f g 256).1]
  exact ⟨fun h i => h i.val i.isLt, fun h i hi => h ⟨i,hi⟩⟩

theorem first_difference (f g : Nat → Nat) {x : Nat} (h : scan f g 256 = some x) :
    x < 256 ∧ f x ≠ g x ∧ (∀ i, i < x → f i = g i) :=
  (scan_ok f g 256).2 x h

theorem arena (n bytes index input : Nat)
    (hn : n ≤ 4096) (hb : bytes ≤ 262144) (hi : index ≤ 64) (hx : input < 256) :
    64 + 56*n + bytes ≤ 524288 ∧ 524288 + 32*index + 32 ≤ 528384 ∧
    528384 + index < 1048576 ∧ 136 + input < 392 := by
  omega

def add (x y : Nat) := (x + y) % 256
def mul (x y : Nat) := (x * y) % 256
def base (x : Nat) := add (add (add x x) x) 1
def reordered (x : Nat) := add (add x (add x 1)) x
def negative (x : Nat) := add (add x (add x 2)) x
def shorter (x : Nat) := add (mul x 3) 1

theorem proposals : scan base reordered 256 = none ∧
    scan base shorter 256 = none ∧ scan base negative 1 = some 0 := by
  constructor
  · rw [complete]
    intro i
    unfold base reordered add
    omega
  · constructor
    · rw [complete]
      intro i
      unfold base shorter add mul
      omega
    · rfl

-- The differential corpus places the only mismatch at an arbitrary
-- prescribed byte using t = (x - k) mod 256. First prove the zero detector
-- on one byte, then the algebraic property selecting that byte.
def detect (t : Nat) := ((t + 255) % 256) &&& (t ^^^ 255) &&& 128

set_option maxRecDepth 2048 in
set_option maxHeartbeats 4000000 in
theorem detectByte : ∀ t : Fin 256, detect t.val = if t.val = 0 then 128 else 0 := by
  decide

theorem prescribed (x k : Fin 256) :
    detect ((x.val + 256 - k.val) % 256) = if x = k then 128 else 0 := by
  have h := detectByte ⟨(x.val + 256 - k.val) % 256, by omega⟩
  dsimp only at h
  rw [h]
  have eq : (x.val + 256 - k.val) % 256 = 0 ↔ x = k := by
    rw [Fin.ext_iff]
    omega
  simp only [eq]

end HiaU8Table
