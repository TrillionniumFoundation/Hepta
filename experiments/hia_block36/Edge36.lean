-- Copyright 2026 TrillionniumFoundation
-- SPDX-License-Identifier: Apache-2.0
import Std
namespace Edge36

def packed (v t : Nat) : Nat := v + t * 65536
def field (i : Nat) : Nat := 32 + 4 * i
def start (b : Nat) : Nat := 1048576 + 320 * b

theorem wordBound (v t : Nat) (hv : v < 4096) (ht : t ≤ 16) :
    packed v t < 2^32 := by
  unfold packed
  omega

theorem unpack (v t : Nat) (hv : v < 4096) :
    packed v t % 65536 = v ∧ packed v t / 65536 = t := by
  unfold packed
  omega

theorem wordIdentity (v t a b : Nat) (hv : v < 4096) (ha : a < 4096)
    (h : packed v t = packed a b) : v = a ∧ t = b := by
  have h1 := unpack v t hv
  rw [h] at h1
  have h2 := unpack a b ha
  omega

theorem descriptor (i : Nat) (hi : i < 36) :
    32 ≤ field i ∧ field i + 4 ≤ 176 ∧ field i + 4 ≤ 288 := by
  unfold field
  omega

theorem separated (i j : Nat) (h : i < j) :
    field i + 4 ≤ field j := by
  unfold field
  omega

theorem table (b i : Nat) (hb : b < 3072) (hi : i < 36) :
    start b + field i + 4 ≤ start b + 288 ∧
    start b + 320 ≤ 2031616 ∧ 2031616 ≤ 3 * 1048576 := by
  unfold start field
  omega

theorem inputs (i : Nat) (hi : i < 36) :
    569344 + i*8 + 8 ≤ 570368 := by
  omega

theorem parallelCopy (i : Nat) (hi : i < 36) :
    i*16 + 16 ≤ 576 := by
  omega

-- Argument temporaries start at rbp - frame. Variable v starts at
-- rbp - (32 + v * 16). Express separation in frame coordinates.
theorem variableGap (i n v : Nat) (hi : i < 36) (hv : v ≤ n) :
    i*16 + 16 + (32 + v*16) ≤ (n + 2) * 16 + 576 := by
  omega

end Edge36
