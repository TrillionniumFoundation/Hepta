-- Copyright 2026 TrillionniumFoundation
-- SPDX-License-Identifier: Apache-2.0
import Round

namespace NativeCycle
open RoundHost

abbrev Bytes := List UInt8
def accepted (run : Bytes → Option Bytes) : List Bytes → Option (List Bytes)
  | [] => some []
  | x::xs => do
    let y ← run x
    if gate x y then
      let tail ← accepted run xs
      some (y::tail)
    else none

theorem preservation (run : Bytes → Option Bytes) (xs ys : List Bytes)
    (ok : accepted run xs = some ys) : ys = xs := by
  induction xs generalizing ys with
  | nil =>
    simpa [accepted] using ok.symm
  | cons x xs ih =>
    cases h : run x with
    | none => simp [accepted,h] at ok
    | some y =>
      by_cases same : gate x y = true
      · obtain rfl := (exactGate x y).mp same
        cases ht : accepted run xs with
        | none => simp [accepted,h,same,ht] at ok
        | some tail =>
          have e := ih tail ht
          simpa [accepted,h,same,ht,e] using ok.symm
      · simp [accepted,h,same] at ok

theorem wipe (i : Nat) (remaining : i < 98*1048576 / 16) :
    0x6200000+16*i+16 ≤ 0xc400000 ∧
    0xc400000+0x810000 ≤ 206*1048576 ∧
    0x8200000+1048576 ≤ 0xc200000 := by
  omega

def rows : List (Nat × Nat × Nat) := [
  (16436, 0x940eefe3, 3932096),
  (16528, 0x94000019, 16628),
  (16560, 0x940eefc7, 3932108),
  (16824, 0x940bae50, 3078904),
  (16952, 0x940bae30, 3078904),
  (17000, 0x9408ba6e, 2305056),
  (17052, 0x940000f5, 18032),
  (17100, 0x94000033, 17304),
  (17188, 0x940badf5, 3078904),
  (17196, 0x940d0a43, 3435576),
  (17220, 0x9408ba37, 2305056),
  (17336, 0x940b063e, 2907312),
  (17352, 0x940000f0, 18312),
  (17440, 0x94007183, 133676),
  (17448, 0x94021cc5, 571196),
  (17484, 0x94000089, 18032),
  (17500, 0x94046839, 1172800),
  (17512, 0x94000082, 18032),
  (17520, 0x94000080, 18032),
  (17544, 0x94063fc6, 1655712),
  (17596, 0x940642f4, 1659020),
  (17676, 0x9408b9c5, 2305056),
  (17708, 0x94000051, 18032),
  (17752, 0x9409cebc, 2588744),
  (17788, 0x940b05cd, 2907312),
  (17828, 0x94000041, 18088),
  (17856, 0x9409cea2, 2588744),
  (17936, 0x94000012, 18008),
  (17944, 0x94000010, 18008),
  (18000, 0x940b0598, 2907312),
  (18152, 0x9408b94e, 2305056),
  (18236, 0x940bacef, 3078904)]

set_option maxRecDepth 16384 in
theorem table : rows.length = 32 ∧ rows.all callOK = true := by decide

end NativeCycle
