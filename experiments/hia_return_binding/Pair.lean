-- Copyright 2026 TrillionniumFoundation
-- SPDX-License-Identifier: Apache-2.0
import Std

namespace HIA.ReturnValue

abbrev W := BitVec 32

theorem pair (x y a b : W) :
    (x * a + b) + (y * a + b) = (x+y)*a + (b+b) := by
  rw [BitVec.mul_comm (x+y) a, BitVec.mul_add]
  rw [BitVec.mul_comm x a, BitVec.mul_comm y a]
  ac_rfl

theorem examplePair (x y : W) :
    (x*3 + 5) + (y*3 + 5) = (x+y)*3 + 10 := by
  rw [pair]
  rfl

theorem badBias : ((0:W)*3 + 5) + ((0:W)*3 + 5) ≠ (0+0)*3 + 11 := by decide

theorem outputSize (n old fresh : Nat)
    (h : n ≤ 65536) (small : 1 ≤ old) (large : fresh ≤ 8) :
    n - 2*old + 2*fresh ≤ 65550 := by omega

end HIA.ReturnValue
