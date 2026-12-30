-- Copyright 2026 TrillionniumFoundation
-- SPDX-License-Identifier: Apache-2.0
import Round

namespace WideCore
open PlatformBoot
open RoundHost

-- The input prefix is present in every wide request, so payload < 2 MiB.
theorem wideJSON (n : Nat) (cap : n < 2097152) :
    64 + ((n+1)/2+1)*56 + n ≤ 64*1048576 ∧
    (n/4+1)*2 ≤ 2097152 ∧ 2097152*8 ≤ 32*1048576 ∧
    128+(128+1)*48 ≤ 32*1048576 ∧ 48+16 ≤ 64*1048576 := by
  omega

theorem reads (header n i : Nat)
    (bound : header+n ≤ 2097152) (live : i < n) :
    header+i < 2097152 ∧ 0xc200000+i < 0xc400000 ∧
    n-(i+1) < n-i ∧ (n-(i+1) = 0 ↔ i+1 = n) := by
  omega

-- Keep the regular object workspace disjoint even from the new reparse.
def extended := maker.dropLast ++
  [(0x8200000 + 0x810000,0x4000000),(0xc200000 + 0x810000,0x200000)]

theorem layout : fits (206 * 1048576) extended := by
  simp [fits,extended,maker,List.dropLast]

def rows : List (Nat × Nat × Nat) := [
  (16436, 0x940eefe3, 3932096),
  (16528, 0x94000019, 16628),
  (16560, 0x940eefc7, 3932108),
  (16824, 0x940ba73b, 3071652),
  (16952, 0x940ba71b, 3071652),
  (17000, 0x9408ba34, 2304824),
  (17052, 0x940000f3, 18024),
  (17100, 0x94000033, 17304),
  (17188, 0x940ba6e0, 3071652),
  (17196, 0x940d032e, 3428324),
  (17220, 0x9408b9fd, 2304824),
  (17336, 0x940b0604, 2907080),
  (17352, 0x940000b6, 18080),
  (17440, 0x94007149, 133444),
  (17448, 0x94021c8b, 570964),
  (17484, 0x94000087, 18024),
  (17500, 0x940467ff, 1172568),
  (17512, 0x94000080, 18024),
  (17520, 0x9400007e, 18024),
  (17544, 0x94063f8c, 1655480),
  (17596, 0x940642ba, 1658788),
  (17676, 0x9408b98b, 2304824),
  (17708, 0x9400004f, 18024),
  (17752, 0x9409ce82, 2588512),
  (17788, 0x940b0593, 2907080),
  (17848, 0x9409ce6a, 2588512),
  (17928, 0x94000012, 18000),
  (17936, 0x94000010, 18000),
  (17992, 0x940b0560, 2907080)]

set_option maxRecDepth 16384 in
theorem table : rows.length = 29 ∧ rows.all callOK = true := by decide

end WideCore
