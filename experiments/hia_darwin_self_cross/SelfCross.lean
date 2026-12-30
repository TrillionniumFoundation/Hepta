-- Copyright 2026 TrillionniumFoundation
-- SPDX-License-Identifier: Apache-2.0
import Cross

namespace SelfCross
open CrossHost

def work : List (Nat × Nat) :=
  [(0,0x800001),(0x810000,0x800000),(0x1020000,0x400000),
   (0x1430000,0x100000),(0x1540000,0x800000)]

-- Two disjoint layouts, used at different times. Dispatch occurs only after EOF.
theorem layouts : fits (30*1048576) work ∧ fits (30*1048576) dispatch := by
  simp [fits,work,dispatch]

theorem nextFrame (p n len i : Nat) (rest : p + 8 ≤ len)
    (payload : n ≤ len - (p+8)) (min : 32 ≤ n) (slot : i < 19) :
    p < p+8+n ∧ p+8+n ≤ len ∧ i*16+16 ≤ 304 ∧ i*8+8 ≤ 152 := by omega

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
  (16500, 0x94000068, 16916),
  (16536, 0x9419efcd, 6815692),
  (16652, 0x94176753, 6151768),
  (16716, 0x94163029, 5833200),
  (16796, 0x94000019, 16896),
  (16808, 0x94000016, 16896),
  (16828, 0x94000011, 16896),
  (16864, 0x9417671e, 6151768),
  (35364, 0x94000207, 37440),
  (35500, 0x94006f8a, 149716),
  (35636, 0x94018472, 433404),
  (35772, 0x9403bf66, 1018196),
  (35908, 0x94061b50, 1636740),
  (36044, 0x94089088, 2281196),
  (36180, 0x940ab43e, 2842188),
  (36316, 0x940aeb7f, 2898904),
  (36452, 0x940b25a8, 2958596),
  (36588, 0x940b7041, 3035120),
  (36724, 0x940ba417, 3088336),
  (36860, 0x940bd7e5, 3141520),
  (36996, 0x940cc8a9, 3388200),
  (37132, 0x940f4333, 4038104),
  (37268, 0x94117d76, 4622188),
  (37404, 0x9413ca6c, 5225420)]

set_option maxRecDepth 16384 in
theorem table : rows.length = 25 ∧ rows.all callOK = true := by decide

def sizes : List Nat := [20524,112276,283688,584792,618544,644456,560992,56716,59692,76524,53216,53184,246680,649904,584084,603232,607780,318568,67860]

def padded (n : Nat) : Nat := ((n + 8192 + 65535) / 65536) * 65536

theorem layoutBudget : sizes.length = 19 ∧ sizes.sum = 6202712 ∧
    16916 + sizes.sum ≤ 0x680000 - 64 ∧
    (sizes.map padded).sum = 6946816 ∧ (sizes.map padded).sum ≤ 8*1048576 ∧
    sizes.all (fun n => n % 4 == 0 && 16 ≤ n && n ≤ 794624 - 8192) := by decide

end SelfCross
