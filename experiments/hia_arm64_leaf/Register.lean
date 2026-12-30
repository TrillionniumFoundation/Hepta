-- Copyright 2026 TrillionniumFoundation
-- SPDX-License-Identifier: Apache-2.0
import Std

namespace RegisterLeaf

abbrev W := BitVec 32

-- Conditions used for unsigned CSEL after CMP (SUBS with WZR as destination).
def wide (a b : W) := (a.zeroExtend 33) + ((~~~b).zeroExtend 33) + 1
def zero (a b : W) := (wide a b).truncate 32 = 0
def carry (a b : W) := (wide a b).getLsbD 32 = true

theorem compare (a b : W) :
    (zero a b ↔ a = b) ∧ (carry a b ↔ b ≤ a) ∧
    (carry a b ∧ ¬zero a b ↔ b < a) ∧ (¬carry a b ∨ zero a b ↔ a ≤ b) := by
  unfold zero carry wide
  bv_decide

theorem twice (v : W) : v <<< 1 = v+v := by
  rw [BitVec.shiftLeft_eq_mul_twoPow]
  change v * (2 : W) = v + v
  bv_decide

theorem bitCase (x flag step : W) :
    (if flag &&& 1 = 1 then x + step else (x + step) + (x + step)) =
    (if flag &&& 1 = 0 then (x + step) <<< 1 else x + step) := by
  have h : flag &&& 1 = 0 ∨ flag &&& 1 = 1 := by bv_decide
  rw [twice]
  rcases h with h | h <;> rw [h] <;> simp

-- The HIA body of pair adds two calls. The proposed leaf has ADD, ADD LSL and ADD immediate.
theorem combine (x y rate bias : W) :
    (x*rate+bias) + (y*rate+bias) = (x+y)*rate + (bias+bias) := by
  rw [BitVec.mul_comm (x+y), BitVec.mul_add, BitVec.mul_comm rate x, BitVec.mul_comm rate y]
  rw [BitVec.add_assoc, ← BitVec.add_assoc bias, BitVec.add_comm bias (y*rate),
      BitVec.add_assoc, ← BitVec.add_assoc]

theorem pair (x y : W) :
    (x*3+5) + (y*3+5) = ((x+y) + ((x+y) <<< 1)) + 10 := by
  rw [combine, twice]
  generalize x + y = a
  change a * ((1:W) + (1 + 1)) + 10 = _
  rw [BitVec.mul_add, BitVec.mul_add]
  simp

theorem ubfmFields (s : BitVec 5) :
    (0 - s = (31 - s) + 1) ∧ (31 - (31 - s) = s) := by
  bv_decide

-- Worst case, every source operation needs two words and ret needs one.
theorem capacity (steps size : Nat) (hs : steps ≤ 128) (hn : size ≤ 63) :
    320 + 8*steps + 8 + 7 + 16 + size + 3 ≤ 4096 ∧
    64 + 8*steps + 8 + 7 + 96 + size + 5 + 56 + 7 + 384 ≤ 4096 ∧
    64 + 8*steps + 8 + 22 + size + 1 ≤ 4096 := by
  omega

end RegisterLeaf
