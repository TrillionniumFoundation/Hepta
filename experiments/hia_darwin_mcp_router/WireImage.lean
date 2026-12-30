-- Copyright 2026 TrillionniumFoundation
-- SPDX-License-Identifier: Apache-2.0
import Cross

namespace WireImage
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
    (payload : n ≤ len - (p+8)) (min : 32 ≤ n) (slot : i < 22) :
    p < p+8+n ∧ p+8+n ≤ len ∧ i*16+16 ≤ 352 ∧ i*8+8 ≤ 176 := by omega

theorem copyStep (atByte n i : Nat) (capacity : atByte + n ≤ 0x1d40000)
    (size : n ≤ 1048576) (aligned : n % 65536 = 0)
    (active : i*8 < n) :
    0x1430000+8*i+8 ≤ 0x1530000 ∧ atByte+8*i+8 ≤ 0x1d40000 ∧
    n - 8*i - 8 < n - 8*i ∧ (n - 8*i - 8 = 0 ↔ 8*i+8 = n) := by omega

theorem wipeStep (i : Nat) (active : i < 1048576/16) :
    0x810000 + i*16 + 16 ≤ 0x910000 ∧
    0x1020000 + i*16 + 16 ≤ 0x1120000 ∧
    0x1430000 + i*16 + 16 ≤ 0x1530000 := by omega

-- New RPC request, then the disjoint command, output and scratch buffers.
def parser : List (Nat × Nat) :=
  [(0,0x100008),(0x1640000,0x100000),(0x1740000,0x100000)]

def handoff : List (Nat × Nat) :=
  [(0x110000,0xe00000),(0xf10000,0x600000),(0x1640000,0x100000)]

theorem scratch : fits (30*1048576) parser ∧ fits (30*1048576) handoff := by
  simp [fits,parser,handoff]

theorem payloadStep (n start len i : Nat) (lo : 88 ≤ start)
    (hi : n ≤ 262144) (inside : start < n) (exact : len = n-start) (active : i < len) :
    0x1640000 + start + i < 0x1680000 ∧ 0 < len ∧ len ≤ 262056 := by omega

theorem packetCopy (n i native : Nat) (hi : n ≤ 262144)
    (active : i < n) (cap : native ≤ 262144) :
    (0x110000 - n) + i < 0x110000 ∧ 0x1640000 + i < 0x1680000 ∧
    0x110000 - n + (n + native) ≤ 0x150000 ∧
    n - (i + 1) < n - i ∧ (i + 1 = n ∨ i + 1 < n) := by omega

-- Exact offsets in a particular generation of the unsigned Mach-O command.
def rows : List (Nat × Nat × Nat) := [
  (16436, 0x9419efe3, 6815680),
  (16620, 0x940000b5, 17344),
  (16656, 0x9419efaf, 6815692),
  (16748, 0x94008245, 150144),
  (16780, 0x9417b67f, 6232968),
  (16812, 0x94180889, 6317008),
  (16852, 0x94183b35, 6368936),
  (16952, 0x94008212, 150144),
  (16972, 0x9400005d, 17344),
  (17080, 0x94176753, 6152196),
  (17144, 0x94163029, 5833628),
  (17224, 0x94000019, 17324),
  (17236, 0x94000016, 17324),
  (17256, 0x94000011, 17324),
  (17292, 0x9417671e, 6152196),
  (35792, 0x94000207, 37868),
  (35928, 0x94006f8a, 150144),
  (36064, 0x94018472, 433832),
  (36200, 0x9403bf66, 1018624),
  (36336, 0x94061b50, 1637168),
  (36472, 0x94089088, 2281624),
  (36608, 0x940ab43e, 2842616),
  (36744, 0x940aeb7f, 2899332),
  (36880, 0x940b25a8, 2959024),
  (37016, 0x940b7041, 3035548),
  (37152, 0x940ba417, 3088764),
  (37288, 0x940bd7e5, 3141948),
  (37424, 0x940cc8a9, 3388628),
  (37560, 0x940f4333, 4038532),
  (37696, 0x94117d76, 4622616),
  (37832, 0x9413ca6c, 5225848)]

set_option maxRecDepth 16384 in
theorem table : rows.length = 31 ∧ rows.all callOK = true := by decide

def sizes : List Nat := [20524,112276,283688,584792,618544,644456,560992,56716,59692,76524,53216,53184,246680,649904,584084,603232,607780,318568,80772,84040,51928,202212]

def padded (n : Nat) : Nat := ((n + 8192 + 65535) / 65536) * 65536

theorem layoutBudget : sizes.length = 22 ∧ sizes.sum = 6553804 ∧
    17344 + sizes.sum ≤ 0x680000 - 64 ∧
    (sizes.map padded).sum = 7405568 ∧ (sizes.map padded).sum ≤ 8*1048576 ∧
    sizes.all (fun n => n % 4 == 0 && 16 ≤ n && n ≤ 794624 - 8192) := by decide

end WireImage
