-- Copyright 2026 TrillionniumFoundation
-- SPDX-License-Identifier: Apache-2.0
import Std

namespace VariableShift

abbrev W := BitVec 32

theorem shiftAmount (v : W) :
    (v &&& 31).toNat = v.toNat % 32 := by
  have h : (v &&& 31) = v % 32 := by bv_decide
  rw [h, BitVec.toNat_umod]
  rfl

theorem selectAmount (v : W) :
    (1 &&& (~~~v)) &&& 31 = if v &&& 1 = 1 then 0 else 1 := by
  bv_decide

theorem twice (v : W) : v <<< 1 = v+v := by
  rw [BitVec.shiftLeft_eq_mul_twoPow]
  change v * (2 : W) = v + v
  bv_decide

theorem branchless (x flag step : W) :
    (x + step) <<< (((1 &&& (~~~flag)) &&& 31 : W).toNat) =
    (if flag &&& 1 = 1 then x + step else (x + step) + (x + step)) := by
  rw [selectAmount]
  split
  · change (x+step) <<< (0 : Nat) = _
    simp
  · exact twice _

-- Shift-subtract candidates for multipliers 255 and 7 in the measured set.
theorem scalePred (x : W) (k : Nat) :
    (x <<< k) - x = x * (BitVec.twoPow 32 k - 1) := by
  rw [BitVec.shiftLeft_eq_mul_twoPow]
  have h : x * (BitVec.twoPow 32 k - 1) + x = x * BitVec.twoPow 32 k := by
    have unit (v : W) : v - 1 + 1 = v := by bv_decide
    have g : BitVec.twoPow 32 k - 1 + 1 = BitVec.twoPow 32 k := unit _
    have u := congrArg (fun w => x * w) g
    simp only [BitVec.mul_add] at u
    simpa using u
  have cancel (a b : W) : a + b - b = a := by bv_decide
  rw [← h, cancel]

end VariableShift
