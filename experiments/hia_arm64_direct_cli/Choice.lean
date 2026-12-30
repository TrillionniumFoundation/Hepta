-- Copyright 2026 TrillionniumFoundation
-- SPDX-License-Identifier: Apache-2.0
import Std

namespace DirectCli

-- Abstract the three size tests and the little-endian load from the selector.
def cli (size word : Nat) : Prop :=
  size ≤ 1048576 ∧ 4 < size ∧ word = 0x0a696c63

theorem readWidth (size : Nat) (small : size ≤ 1048576) (read : ¬size ≤ 4) :
    4 ≤ size ∧ 1 ≤ size - 4 ∧ size - 4 ≤ 1048572 := by omega

theorem wireTag (a b c d : Nat) (ha : a < 256) (hb : b < 256)
    (hc : c < 256) :
    a + 256*b + 65536*c + 16777216*d = 0x0a696c63 ↔
    a = 99 ∧ b = 108 ∧ c = 105 ∧ d = 10 := by omega

theorem disjoint (size word : Nat) (large : 1048576 < size) : ¬cli size word := by
  unfold cli
  omega

theorem inputView (base size word : Nat) (entered : cli size word)
    (fits : base + size < 2^64) :
    base < base + 4 ∧ base + 4 < base + size ∧
    base + 4 + (size - 4) = base + size ∧ base + 4 < 2^64 := by
  unfold cli at entered
  omega

-- B immediate in the checked ELF is a forward tail branch. LR is unchanged.
def tail (pc ins lr : Nat) : Nat × Nat := (pc + 4*(ins % 67108864), lr)

theorem tailSite (lr : Nat) :
    0x1409cf07 / 67108864 = 5 ∧ 0x1409cf07 % 67108864 < 33554432 ∧
    tail 8244 0x1409cf07 lr = (2579536, lr) := by
  exact ⟨by decide, by decide, rfl⟩

end DirectCli
