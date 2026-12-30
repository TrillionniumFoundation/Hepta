-- Copyright 2026 TrillionniumFoundation
-- SPDX-License-Identifier: Apache-2.0
import Std

namespace TypedArm

-- Signed mathematical integers. The low limb is unsigned before extension.
def sx (x : Int) (m : Int) : Int :=
  if x % (2*m) < m then x % (2*m) else x % (2*m) - 2*m

def fits (x : Int) (m : Int) : Prop := -m ≤ x ∧ x < m

theorem signedWord (x : Int) :
    sx x 2147483648 = x ↔ fits x 2147483648 := by
  unfold sx fits
  split <;> omega

-- The register pair contains the exact signed product p. Its high half
-- is compared with an arithmetic right shift of the low half by 63.
theorem signedMulHigh (p : Int) :
    p / 18446744073709551616 =
      (if p % 18446744073709551616 < 9223372036854775808 then 0 else -1)
    ↔ fits p 9223372036854775808 := by
  unfold fits
  split <;> omega

def overflowAdd (a b result : Int) : Prop :=
  (a < 0 ∧ b < 0 ∧ 0 ≤ result) ∨ (0 ≤ a ∧ 0 ≤ b ∧ result < 0)

def overflowSub (a b result : Int) : Prop :=
  (a < 0 ∧ 0 ≤ b ∧ 0 ≤ result) ∨ (0 ≤ a ∧ b < 0 ∧ result < 0)

theorem signedAdd (a b : Int) (ha : fits a 9223372036854775808) (hb : fits b 9223372036854775808) :
    ¬overflowAdd a b (sx (a + b) 9223372036854775808) ↔ fits (a+b) 9223372036854775808 := by
  unfold fits at *
  unfold overflowAdd sx
  split <;> omega

theorem signedSub (a b : Int) (ha : fits a 9223372036854775808) (hb : fits b 9223372036854775808) :
    ¬overflowSub a b (sx (a - b) 9223372036854775808) ↔ fits (a-b) 9223372036854775808 := by
  unfold fits at *
  unfold overflowSub sx
  split <;> omega

theorem signedNeg (a : Int) (ha : fits a 9223372036854775808) :
    ¬overflowSub 0 a (sx (0 - a) 9223372036854775808) ↔ a ≠ -9223372036854775808 := by
  rw [signedSub 0 a (by unfold fits; omega) ha]
  unfold fits at *
  omega

theorem eightBytes (off len : Nat) : (off ≤ len ∧ 8 ≤ len-off) ↔ off + 8 ≤ len := by
  omega

-- Each bound is exclusive. The first power of two at least 3*n
-- is ≤ 65536 for n ≤ 18000.
theorem areas (n bytes slots : Nat)
    (h : n ≤ 18000) (b : bytes ≤ 262144) (s : slots ≤ 65536) :
    128 + 24*slots + 4096*40 + n*120 ≤ 4194304 ∧
    64 + n*56 + bytes ≤ 1500000 ∧
    1500000 + n*16 ≤ 1900000 ∧
    3000000 + n*8 ≤ 4194304 := by
  omega

end TypedArm
