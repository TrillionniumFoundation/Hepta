-- Copyright 2026 TrillionniumFoundation
-- SPDX-License-Identifier: Apache-2.0
import Calls

namespace CommandProfile
open PlatformBoot

-- Forward immediate BL sites for read, f0 and write, relative to the Mach-O header.
def rows : List (Nat × Nat × Nat) := [
  (16436, 0x94030fe3, 819136),
  (16492, 0x9400001a, 16596),
  (16528, 0x94030fcf, 819148)]

def callOK (row : Nat × Nat × Nat) : Bool :=
  let (pc,w,dst) := row
  decide (pc % 4 = 0 ∧ dst % 4 = 0 ∧ pc < dst ∧ w = encode pc dst ∧
          w / 67108864 = 37 ∧ field w < 33554432 ∧ step pc w = (dst,pc+4))

theorem calls : rows.length = 3 ∧ rows.all callOK = true := by decide

-- Offsets relative to x28. One additional input byte detects overlength.
theorem areas :
    1048576 + 1 ≤ 0x110000 ∧ 0x110000 + 1048576 ≤ 0x220000 ∧
    0x220000 + 1048576 ≤ 0x400000 := by decide

-- The body length bound used by the HIA command writer leaves both stubs intact.
theorem textFits (size : Nat) (space : size ≤ 802540) :
    16384 + 53 * 4 + size ≤ 819136 ∧ 819136 + 24 ≤ 0xc8000 := by omega

-- Apple nlist_64 is 16 bytes. Insert one nlist after the local entries.
-- All local entry positions are retained. The old string indices still refer
-- to the same relative positions within the shifted string table.
theorem localLayout (table count i index used : Nat) (member : i < count)
    (inRange : index < used) :
    let old := table + 16 * count
    let next := table + 16 * (count + 1)
    table + 16 * i + 16 ≤ old ∧ next = old + 16 ∧
    next + index = old + index + 16 ∧ next + index < next + used := by
  dsimp
  omega

-- The alias is the first external definition, after all untouched locals.
-- The trailing string is underscore, alias bytes, then NUL, followed by padding.
theorem aliasExtent (cursor len : Nat) (fits : cursor + 2 + len ≤ 1048576) :
    let stop := (cursor + 2 + len + 7) / 8 * 8
    cursor + 2 + len ≤ stop ∧ stop ≤ 1048576 ∧ stop < cursor + 2 + len + 8 ∧
    stop < 2097152 := by
  dsimp
  omega

end CommandProfile
