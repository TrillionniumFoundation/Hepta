-- Copyright 2026 TrillionniumFoundation
-- SPDX-License-Identifier: Apache-2.0
import Calls

namespace CrossHost
open PlatformBoot

-- Executable offsets; both calls and their destinations are 4-byte aligned.
theorem growth (pc dst diff : Nat) (lo : pc ≤ dst)
    (hi : dst + diff < 0x680000) (align : (dst - pc) % 4 = 0)
    (size : diff % 4 = 0) :
    step pc (encode pc dst + diff / 4) = (dst + diff,pc + 4) := by
  rw [← grow pc dst diff lo align size]
  exact (forward pc (dst + diff) (by omega) (by omega) (by omega)).2.2.2

-- A change to the controller length moves the adapter and target equally.
theorem controller (pc dst diff : Nat) :
    encode (pc + diff) (dst + diff) = encode pc dst := by
  unfold encode
  omega

-- Loader-declared zero-fill relative ranges. x28 is moved past input.
def maker : List (Nat × Nat) := (0,0x800001) ::
  [(0x410000,0x400000),(0x820000,0x400000),(0x1640000,0x100000),
   (0x1750000,0x100000),(0x1c70000,0x2000000),(0x3c80000,0x1000000),
   (0x4d00000,0x400000),(0x5100000,0x800000),(0x5900000,0x800000)].map
    (fun a => (a.1 + 0x810000,a.2))

def dispatch : List (Nat × Nat) :=
  [(0,0x100001),(0x110000,0xe00000),(0xf10000,0x600000)]

def fits (n : Nat) (regions : List (Nat × Nat)) : Prop :=
  regions.Pairwise (fun a b => a.1 + a.2 ≤ b.1) ∧
  ∀ area ∈ regions, area.1 % 16 = 0 ∧ area.1 + area.2 ≤ n

theorem layouts : fits (106 * 1048576) maker ∧ fits (22 * 1048576) dispatch := by
  simp [fits,maker,dispatch]

-- A complete frame needs a length word and its full payload. The 17th
-- descriptor occupies the last 16 bytes of the temporary header table.
theorem frameStep (p n len i : Nat) (rest : p + 8 ≤ len)
    (payload : n ≤ len - (p + 8)) (lower : 32 ≤ n) (slot : i < 17) :
    p < p + 8 + n ∧ p + 8 + n ≤ len ∧ i * 16 + 16 ≤ 272 := by omega

theorem slots (first i : Nat) (slot : i < 16) :
    first + i * 136 + 100 + 4 ≤ first + (i + 1) * 136 ∧
    first + (i + 1) * 136 ≤ first + 2176 := by omega

-- The actual call sites in the bootstrap wrapper, the dispatcher's
-- startup, and the controller adapters, in this order.
def rows : List (Nat × Nat × Nat) := [
  (16436, 0x940cefe3, 3407808),
  (16528, 0x94000019, 16628),
  (16560, 0x940cefc7, 3407820),
  (16668, 0x940b99d8, 3057788),
  (16740, 0x9400001e, 16860),
  (16828, 0x940b99b0, 3057788),
  (16836, 0x940c2d67, 3209056),
  (16892, 0x940b0604, 2906636),
  (16908, 0x940000b6, 17636),
  (16996, 0x94007149, 133000),
  (17004, 0x94021c8b, 570520),
  (17040, 0x94000087, 17580),
  (17056, 0x940467ff, 1172124),
  (17068, 0x94000080, 17580),
  (17076, 0x9400007e, 17580),
  (17100, 0x94063f8c, 1655036),
  (17152, 0x940642ba, 1658344),
  (17232, 0x9408b98b, 2304380),
  (17264, 0x9400004f, 17580),
  (17308, 0x9409ce82, 2588068),
  (17344, 0x940b0593, 2906636),
  (17404, 0x9409ce6a, 2588068),
  (17484, 0x94000012, 17556),
  (17492, 0x94000010, 17556),
  (17548, 0x940b0560, 2906636),
  (16436, 0x9419efe3, 6815680),
  (16492, 0x9400001a, 16596),
  (16528, 0x9419efcf, 6815692),
  (35044, 0x94000207, 37120),
  (35180, 0x94006f8a, 149396),
  (35316, 0x94018472, 433084),
  (35452, 0x9403bf66, 1017876),
  (35588, 0x94061b50, 1636420),
  (35724, 0x94089088, 2280876),
  (35860, 0x940ab43e, 2841868),
  (35996, 0x940aeb7f, 2898584),
  (36132, 0x940b25a8, 2958276),
  (36268, 0x940b7041, 3034800),
  (36404, 0x940ba417, 3088016),
  (36540, 0x940bd7e5, 3141200),
  (36676, 0x940cc8a9, 3387880),
  (36812, 0x940f4333, 4037784),
  (36948, 0x94117d76, 4621868),
  (37084, 0x9413ca6c, 5225100)]

def callOK (row : Nat × Nat × Nat) : Bool :=
  let (pc,w,dst) := row
  decide (16384 ≤ pc ∧ pc % 4 = 0 ∧ dst % 4 = 0 ∧ pc < dst ∧ dst < 0x680000 ∧
          w = encode pc dst ∧ w / 67108864 = 37 ∧
          field w < 33554432 ∧ step pc w = (dst,pc+4))

set_option maxRecDepth 16384 in
theorem table : rows.length = 44 ∧ rows.all callOK = true := by decide

end CrossHost
