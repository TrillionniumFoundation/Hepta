-- Copyright 2026 TrillionniumFoundation
-- SPDX-License-Identifier: Apache-2.0
import Round

namespace WordCore
open RoundHost

-- The text parser uses two matching operations. The renderer compares five u64 words.
def first : List Nat := [104,101,112,116,97,46,104,105,97,46,112,114,111,103,114,97,109,46,102,112]
def second : List Nat := [54,52,95,119,111,114,100,115,95,114,101,115,101,97,114,99,104,46,118,49]
def constants : List Nat := [7595371767660569960,7021788497383009889,8601651221719559789,8315178041292911215,3564087180990243173]

def bytes (w : Nat) : List Nat :=
  (List.range 8).map fun i => (w / (256^i)) % 256

theorem constantsAgree : constants.flatMap bytes = first ++ second ∧
    first.length = 20 ∧ second.length = 20 := by decide

theorem sameLiteral (xs : List Nat) :
    xs.take 20 = first ∧ xs.drop 20 = second ↔ xs = constants.flatMap bytes := by
  rw [constantsAgree.1]
  constructor
  · rintro ⟨h,k⟩
    rw [← h, ← k, List.take_append_drop]
  · rintro rfl
    decide

def rows : List (Nat × Nat × Nat) := [
  (16436, 0x940eefe3, 3932096),
  (16528, 0x94000019, 16628),
  (16560, 0x940eefc7, 3932108),
  (16824, 0x940bb45e, 3085104),
  (16952, 0x940bb43e, 3085104),
  (17000, 0x9408ba6e, 2305056),
  (17052, 0x940000f5, 18032),
  (17100, 0x94000033, 17304),
  (17188, 0x940bb403, 3085104),
  (17196, 0x940d140f, 3445608),
  (17220, 0x9408ba37, 2305056),
  (17336, 0x940b0c4c, 2913512),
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
  (17752, 0x9409d4ca, 2594944),
  (17788, 0x940b0bdb, 2913512),
  (17828, 0x94000041, 18088),
  (17856, 0x9409d4b0, 2594944),
  (17936, 0x94000012, 18008),
  (17944, 0x94000010, 18008),
  (18000, 0x940b0ba6, 2913512),
  (18152, 0x9408b94e, 2305056),
  (18236, 0x940bb2fd, 3085104)]

set_option maxRecDepth 16384 in
theorem table : rows.length = 32 ∧ rows.all callOK = true := by decide

end WordCore
