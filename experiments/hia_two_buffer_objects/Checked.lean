-- Copyright 2026 TrillionniumFoundation
-- SPDX-License-Identifier: Apache-2.0
-- Abstract arithmetic for the checked-unsigned and signed-comparison profile.
import Init

namespace HIATwoBuffer

abbrev M : Nat := 2^64

theorem high_zero (x w : Nat) (hw : 0 < w) : x / w = 0 ↔ x < w := by
  have h : x / w < 1 ↔ x < 1*w := Nat.div_lt_iff_lt_mul hw
  rw [Nat.one_mul] at h
  exact Nat.lt_one_iff.symm.trans h

-- ADDS, B.LO and the extra LSR/CMP for narrower widths.
theorem add_checked (x y w : Nat) (hw : 0 < w) (limit : w ≤ M) :
    (x+y < M ∧ (w = M ∨ (x+y)%M / w = 0)) ↔ x+y < w := by
  rw [high_zero _ _ hw]
  constructor
  · rintro ⟨h, h'⟩
    rw [Nat.mod_eq_of_lt h] at h'
    omega
  · intro h
    have h' : x+y < M := by omega
    rw [Nat.mod_eq_of_lt h']
    exact ⟨h',Or.inr h⟩

-- SUBS sets C precisely when no unsigned borrow occurred.
theorem sub_checked (x y w : Nat) (hx : x < w) (limit : w ≤ M) :
    (y ≤ x ↔ (0 : Int) ≤ (x : Int) - y) ∧
    (y ≤ x → (x-y)%M = x-y ∧ x-y < w) := by
  have h : x-y < M := by omega
  rw [Nat.mod_eq_of_lt h]
  omega

-- UMULH sees all high bits of a 64 x 64 product.
theorem mul64_checked (x y : Nat) :
    x*y / M = 0 ↔ x*y < M := high_zero _ _ (by decide)

-- For u8 and u32 a full product always fits an unsigned 64-bit register.
theorem mul_narrow_checked (x y w : Nat) (hx : x < w) (hy : y < w)
    (kind : w = 2^8 ∨ w = 2^32) :
    ((x*y)%M / w = 0 ↔ x*y < w) ∧ (x*y)%M = x*y := by
  have hw : 0 < w := by omega
  have h : x*y < M := by
    have h₁ := Nat.mul_le_mul_right y (Nat.le_of_lt hx)
    have h₂ := Nat.mul_lt_mul_of_pos_left hy hw
    have h₃ : w*w ≤ M := by
      rcases kind with k|k <;> rw [k] <;> decide
    omega
  rw [Nat.mod_eq_of_lt h, high_zero _ _ hw]
  simp

abbrev half : Int := 2^63

-- CMP computes a subtraction modulo 2^64. V marks signed overflow and
-- N is the sign of the low word in two's complement.
def low (d : Int) : Int :=
  if d < -half then d + 2*half else if d ≥ half then d - 2*half else d

def overflow (d : Int) := d < -half ∨ d ≥ half

theorem signed_flags (x y : Int) (hx : -half ≤ x ∧ x < half) (hy : -half ≤ y ∧ y < half) :
    let d := x-y
    let neg := low d < 0
    let zero := low d = 0
    let lt := ¬ (neg ↔ overflow d)
    (-half ≤ low d ∧ low d < half) ∧
    (lt ↔ x < y) ∧ (zero ∨ lt ↔ x ≤ y) ∧
    (¬zero ∧ ¬lt ↔ x > y) ∧ (¬lt ↔ x ≥ y) := by
  dsimp only [overflow, low]
  split
  · omega
  split <;> omega

theorem bool_not (v : Nat) (h : v < 2) :
    (if v = 0 then 1 else 0 : Nat) = 1 - v := by
  split <;> omega

#print axioms add_checked
#print axioms sub_checked
#print axioms mul64_checked
#print axioms mul_narrow_checked
#print axioms signed_flags
#print axioms bool_not
end HIATwoBuffer
