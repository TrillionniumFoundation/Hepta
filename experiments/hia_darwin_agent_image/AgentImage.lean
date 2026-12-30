-- Copyright 2026 TrillionniumFoundation
-- SPDX-License-Identifier: Apache-2.0
import Cross

namespace AgentImage
open CrossHost

def work : List (Nat × Nat) :=
  [(0,0x800001),(0x810000,0x800000),(0x1020000,0x400000),
   (0x1430000,0x100000),(0x1540000,0x800000)]

-- Three disjoint layouts, used at different times. Dispatch occurs only after EOF.
def helper : List (Nat × Nat) :=
  [(0,0x100008),(0x110000,0x100000),(0x210000,0x100000)]

theorem layouts : fits (30*1048576) work ∧ fits (30*1048576) dispatch ∧
    fits (30*1048576) helper := by
  simp [fits,work,dispatch,helper]

theorem payload (n : Nat) (lo : 8 ≤ n) (hi : n ≤ 1048584) :
    8 + (n - 8) = n ∧ n - 8 ≤ 1048576 ∧ n < 0x110000 := by omega

theorem nextFrame (p n len i : Nat) (rest : p + 8 ≤ len)
    (payload : n ≤ len - (p+8)) (min : 32 ≤ n) (slot : i < 21) :
    p < p+8+n ∧ p+8+n ≤ len ∧ i*16+16 ≤ 336 ∧ i*8+8 ≤ 168 := by omega

theorem copyStep (atByte n i : Nat) (capacity : atByte + n ≤ 0x1d40000)
    (size : n ≤ 1048576) (aligned : n % 65536 = 0)
    (active : i*8 < n) :
    0x1430000+8*i+8 ≤ 0x1530000 ∧ atByte+8*i+8 ≤ 0x1d40000 ∧
    n - 8*i - 8 < n - 8*i ∧ (n - 8*i - 8 = 0 ↔ 8*i+8 = n) := by omega

theorem wipeStep (i : Nat) (active : i < 1048576/16) :
    0x810000 + i*16 + 16 ≤ 0x910000 ∧
    0x1020000 + i*16 + 16 ≤ 0x1120000 ∧
    0x1430000 + i*16 + 16 ≤ 0x1530000 := by omega

-- Exact offsets in a particular generation of the unsigned Mach-O command.
def rows : List (Nat × Nat × Nat) := [
  (16436, 0x9419efe3, 6815680),
  (16596, 0x94000080, 17108),
  (16632, 0x9419efb5, 6815692),
  (16724, 0x94008210, 149908),
  (16756, 0x9417af57, 6225616),
  (16788, 0x94180161, 6309656),
  (16844, 0x94176753, 6151960),
  (16908, 0x94163029, 5833392),
  (16988, 0x94000019, 17088),
  (17000, 0x94000016, 17088),
  (17020, 0x94000011, 17088),
  (17056, 0x9417671e, 6151960),
  (35556, 0x94000207, 37632),
  (35692, 0x94006f8a, 149908),
  (35828, 0x94018472, 433596),
  (35964, 0x9403bf66, 1018388),
  (36100, 0x94061b50, 1636932),
  (36236, 0x94089088, 2281388),
  (36372, 0x940ab43e, 2842380),
  (36508, 0x940aeb7f, 2899096),
  (36644, 0x940b25a8, 2958788),
  (36780, 0x940b7041, 3035312),
  (36916, 0x940ba417, 3088528),
  (37052, 0x940bd7e5, 3141712),
  (37188, 0x940cc8a9, 3388392),
  (37324, 0x940f4333, 4038296),
  (37460, 0x94117d76, 4622380),
  (37596, 0x9413ca6c, 5225612)]

set_option maxRecDepth 16384 in
theorem table : rows.length = 28 ∧ rows.all callOK = true := by decide

def sizes : List Nat := [20524,112276,283688,584792,618544,644456,560992,56716,59692,76524,53216,53184,246680,649904,584084,603232,607780,318568,73656,84040,51928]

def padded (n : Nat) : Nat := ((n + 8192 + 65535) / 65536) * 65536

theorem layoutBudget : sizes.length = 21 ∧ sizes.sum = 6344476 ∧
    17108 + sizes.sum ≤ 0x680000 - 64 ∧
    (sizes.map padded).sum = 7143424 ∧ (sizes.map padded).sum ≤ 8*1048576 ∧
    sizes.all (fun n => n % 4 == 0 && 16 ≤ n && n ≤ 794624 - 8192) := by decide

end AgentImage
