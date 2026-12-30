-- Copyright 2026 TrillionniumFoundation
-- SPDX-License-Identifier: Apache-2.0
import Std

namespace Widened

-- Natural-number byte offsets, measured from the freshly allocated frame.
theorem slot (i : Nat) (h : i < 4032) :
    1024 ≤ 1024+16*i ∧ 1024+16*i+16 ≤ 65536 := by omega

theorem edge (i : Nat) (h : i < 63) :
    16 ≤ 16+16*i ∧ 16+16*i+16 ≤ 1024 := by omega

theorem addressing (off : Nat) (h : off < 65536) (alignment : off % 8 = 0) :
    let base := if off < 32768 then 0 else 32768
    (off-base)/8 < 4096 ∧ base + 8*((off-base)/8) = off := by
  dsimp
  split <;> omega

-- Linux AArch64 takes consecutive 8-byte stack slots for trailing u32s.
-- LDR W uses a 4-byte scaled immediate. A valid stack is assumed.
theorem stackArgument (i : Nat) (l : 8 ≤ i) (u : i < 128) :
    2*(i-8) < 4096 ∧ 4*(2*(i-8)) = (i-8)*8 ∧ (i-8)*8+4 ≤ 960 := by omega

theorem x12Live (i : Nat) (h : i < 128) :
    1024+16*i+8 ≤ 32768 := by omega

theorem pages (next : Nat) (l : 1024 ≤ next) (u : next ≤ 65536) :
    let frames := (next-1)/4096 + 1
    frames ≤ 16 ∧ next ≤ 4096*frames ∧ 4096*frames < next + 4096 := by
  dsimp
  omega

end Widened
