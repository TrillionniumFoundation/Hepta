-- Copyright 2026 TrillionniumFoundation
-- SPDX-License-Identifier: Apache-2.0
import Calls

namespace DarwinBoot
open PlatformBoot

-- The eleven-module layout has a fixed pair of stubs at 3407808.
-- The displacement identity does not depend on a particular module size.
theorem relocated (pc dst delta : Nat) (lo : pc ≤ dst)
    (bound : dst + delta ≤ 3407820) (align : (dst - pc) % 4 = 0)
    (multiple : delta % 4 = 0) :
    step pc (encode pc dst + delta / 4) = (dst + delta,pc + 4) := by
  rw [← grow pc dst delta lo align multiple]
  exact (forward pc (dst + delta) (by omega) (by omega) (by omega)).2.2.2

-- The two fixed stub destinations are outside the variable-length code area.
theorem room (diff : Nat) (h : diff ≤ 242684) :
    17564 + 3147560 + diff ≤ 3407808 ∧ 3407808 + 24 ≤ 3407872 := by
  omega

-- The full allocated extents of nine simultaneously reserved ranges,
-- relative to x28. This arithmetic alone cannot establish access safety.
def areas : List (Nat × Nat) := [
  (0, 0x400001), (0x410000, 0x400000), (0x820000, 0x400000),
  (0x1640000, 0x100000), (0x1750000, 0x100000), (0x1860000, 0x400000),
  (0x1c70000, 0x2000000), (0x3c80000, 0x1000000), (0x4d00000, 0x400000)]

theorem regions :
    areas.Pairwise (fun a b => a.1 + a.2 ≤ b.1) ∧
    (∀ a ∈ areas, a.1 % 16 = 0 ∧ a.1 + a.2 ≤ 81 * 1024 * 1024) := by
  simp [areas]

-- All BL sites between LC_MAIN and the first module, including local helpers.
def rows : List (Nat × Nat × Nat) := [
  (16436, 0x940cefe3, 3407808),
  (16496, 0x9400001a, 16600),
  (16532, 0x940cefce, 3407820),
  (16640, 0x940b6548, 3003936),
  (16712, 0x9400001e, 16832),
  (16800, 0x940b6520, 3003936),
  (16808, 0x940baf6d, 3080028),
  (16856, 0x940000b1, 17564),
  (16944, 0x94007144, 132928),
  (16952, 0x94021c86, 570448),
  (16988, 0x94000082, 17508),
  (17004, 0x940467fa, 1172052),
  (17016, 0x9400007b, 17508),
  (17024, 0x94000079, 17508),
  (17048, 0x94063f87, 1654964),
  (17100, 0x940642b5, 1658272),
  (17180, 0x9408b986, 2304308),
  (17212, 0x9400004a, 17508),
  (17256, 0x9409ce7d, 2587996),
  (17292, 0x940b058e, 2906564),
  (17352, 0x9409ce65, 2587996),
  (17432, 0x9400000d, 17484),
  (17440, 0x9400000b, 17484),
  (17476, 0x940b0560, 2906564)]

def matchesRow (row : Nat × Nat × Nat) : Bool :=
  let (pc,w,dst) := row
  decide (16384 ≤ pc ∧ pc < 17564 ∧ pc % 4 = 0 ∧ pc < dst ∧ dst ≤ 3407820 ∧
          dst % 4 = 0 ∧ w = encode pc dst ∧ w / 67108864 = 37 ∧
          field w < 33554432 ∧ step pc w = (dst,pc+4))

set_option maxRecDepth 4096 in
theorem callTable : rows.length = 24 ∧ rows.all matchesRow = true := by decide

end DarwinBoot
