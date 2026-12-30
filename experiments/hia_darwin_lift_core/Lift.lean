-- Copyright 2026 TrillionniumFoundation
-- SPDX-License-Identifier: Apache-2.0
import Round

namespace DarwinLift
open RoundHost

-- The copy begins after the renderer has returned a length in 1..2^20.
theorem copyBounds (n i : Nat) (size : n ≤ 1048576) (active : i < n) :
    0x6200000+i < 0x8200000 ∧ 0x410000+i < 0x820000 ∧
    0x410000+i < 0x6200000 ∧ 0x810000+0x8200000+0x4000000 ≤ 206*1048576 ∧
    n - i - 1 < n - i ∧ (n - i - 1 = 0 ↔ i+1 = n) := by
  omega

-- An ordinary input starts with an 8-byte prefix followed by a nonempty value.
theorem inputBounds (len : Nat) (pre : 8 < len) (room : len ≤ 1048576) :
    0 < len - 8 ∧ len - 8 ≤ 1048568 ∧ (len - 8) % 4294967296 = len - 8 := by
  have : len - 8 < 4294967296 := by omega
  rw [Nat.mod_eq_of_lt this]
  omega

-- Operations here model the register results of the stages, not their internal correctness.
def outcome (tag n lower admitted norm obj text : Nat) : Option Nat :=
  let m := if tag = 1 then n else lower
  if tag < 1 then none else
  if tag > 3 then none else
  if tag ≠ 1 ∧ (lower = 0 ∨ 262144 < lower) then none else
  if admitted ≠ 0 then none else
  if norm = 0 ∨ norm ≠ m then none else
  if obj = 0 ∨ obj > 1048576 ∨ obj % 8 ≠ 0 then none else
  if text = 0 ∨ text > 1048576 then none else some text

theorem admittedBeforeLift (tag n lower admitted norm obj text k : Nat)
    (ok : outcome tag n lower admitted norm obj text = some k) :
    (tag = 1 ∧ norm = n ∨ (tag = 2 ∨ tag = 3) ∧ norm = lower ∧ 0 < lower ∧ lower ≤ 262144) ∧
    admitted = 0 ∧ norm ≠ 0 ∧ obj ≠ 0 ∧ obj % 8 = 0 ∧ obj ≤ 1048576 ∧
    0 < k ∧ k ≤ 1048576 ∧ k = text := by
  simp only [outcome] at ok
  repeat' split at ok
  all_goals first | contradiction | (simp only [Option.some.injEq] at ok; omega)

-- For each B.cond or CB(N)Z, the 19-bit relative offset is in instruction units.
def branchOK (row : Nat × Nat × Nat × Nat) : Bool :=
  let (idx, word, base, target) := row
  word == base + (word / 32 % 524288) * 32 &&
  (idx + word / 32 % 524288) % 524288 == target &&
  idx < 532 && target < 532

def guards : List (Nat × Nat × Nat × Nat) := [
  (84, 0x54000389, 0x54000009, 112),
  (91, 0x54000f00, 0x54000000, 211),
  (215, 0x54000301, 0x54000001, 239),
  (254, 0x540000a1, 0x54000001, 259),
  (260, 0xb40000b3, 0xb4000013, 265),
  (262, 0x54001583, 0x54000003, 434),
  (264, 0x54001548, 0x54000008, 434),
  (266, 0x54000e20, 0x54000000, 379),
  (267, 0x54001608, 0x54000008, 443),
  (269, 0x54000ba0, 0x54000000, 362),
  (271, 0x54000920, 0x54000000, 344),
  (273, 0x54000320, 0x54000000, 298),
  (275, 0x54000060, 0x54000000, 278),
  (277, 0x540013a1, 0x54000001, 434),
  (285, 0x54000061, 0x54000001, 288),
  (289, 0x34001220, 0x34000000, 434),
  (291, 0x540011e8, 0x54000008, 434),
  (302, 0x35001080, 0x35000000, 434),
  (313, 0x34000f20, 0x34000000, 434),
  (316, 0x54000ec1, 0x54000001, 434),
  (319, 0xb4000073, 0xb4000013, 322),
  (329, 0x34000d20, 0x34000000, 434),
  (331, 0x54000ce8, 0x54000008, 434),
  (333, 0x54000ca1, 0x54000001, 434),
  (334, 0xb5000ed3, 0xb5000013, 452),
  (464, 0x34fffc40, 0x34000000, 434),
  (466, 0x54fffc08, 0x54000008, 434),
  (474, 0x54ffffa1, 0x54000001, 471)]

set_option maxRecDepth 16384 in
theorem branchTable : guards.length = 28 ∧ guards.all branchOK = true := by decide

def rows : List (Nat × Nat × Nat) := [
  (16436, 0x940eefe3, 3932096),
  (16528, 0x94000019, 16628),
  (16560, 0x940eefc7, 3932108),
  (16848, 0x940bba4e, 3091208),
  (16976, 0x940bba2e, 3091208),
  (17024, 0x9408ba9a, 2305256),
  (17076, 0x94000109, 18136),
  (17124, 0x9400003a, 17356),
  (17212, 0x940bb9f3, 3091208),
  (17220, 0x940d19ff, 3451712),
  (17248, 0x9400001d, 17364),
  (17272, 0x9408ba5c, 2305256),
  (17404, 0x940b0c6d, 2913712),
  (17420, 0x94000111, 18512),
  (17528, 0x9400719f, 133876),
  (17536, 0x94021ce1, 571396),
  (17572, 0x9400008d, 18136),
  (17588, 0x94046855, 1173000),
  (17600, 0x94000086, 18136),
  (17608, 0x94000084, 18136),
  (17632, 0x94063fe2, 1655912),
  (17696, 0x9406430d, 1659220),
  (17780, 0x9408b9dd, 2305256),
  (17812, 0x94000051, 18136),
  (17856, 0x9409d4e2, 2595144),
  (17892, 0x940b0bf3, 2913712),
  (17932, 0x94000059, 18288),
  (17960, 0x9409d4c8, 2595144),
  (18040, 0x94000012, 18112),
  (18048, 0x94000010, 18112),
  (18104, 0x940b0bbe, 2913712),
  (18236, 0x940bb8f3, 3091208),
  (18352, 0x9408b94e, 2305256),
  (18436, 0x940bb8c1, 3091208)]

set_option maxRecDepth 16384 in
theorem table : rows.length = 34 ∧ rows.all callOK = true := by decide

end DarwinLift
