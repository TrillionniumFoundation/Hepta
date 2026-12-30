-- Copyright 2026 TrillionniumFoundation
-- SPDX-License-Identifier: Apache-2.0
import Std

namespace FPWords

-- W0 route marker used by TBZ and AND.
theorem marker (n : BitVec 32) (hi : n ≤ 65536) :
    ((n + 0x40000000) &&& 0x40000000) ≠ 0 ∧
    ((n + 0x40000000) &&& 0x3fffffff) = n ∧
    n + 0x40000000 > 6 := by bv_decide

theorem separate (n : BitVec 32) (hi : n ≤ 1048576) :
    n &&& 0x40000000 = 0 := by bv_decide

-- The opening parenthesis remains in the input until the plain copy.
theorem rewrite (p dst n : Nat) (a : dst ≤ p) (b : p + 17 ≤ n) (c : n ≤ 65536) :
    dst + 12 ≤ p + 16 ∧ p + 16 < n ∧ dst + 12 < 4194304 := by omega

theorem copy (p dst n : Nat) (a : dst ≤ p) (b : p < n) (c : n ≤ 65536) :
    dst + 1 ≤ p + 1 ∧ p + 1 ≤ n ∧ dst < 4194304 := by omega

abbrev Word := BitVec 64
abbrev Ins := BitVec 32
structure Registers where
  control : Word
  flags : Word
  x0 : Word
  x1 : Word
  x2 : Word
  x3 : Word
  d0 : Word
  d1 : Word

-- Parameters: multiply?, FPCR, FPSR, left, right -> result and new FPSR.
abbrev Op := Bool → Word → Word → Word → Word → Word × Word

def step (op : Op) (s : Registers) (i : Ins) : Option Registers :=
  if i == 0xd53b4402 then some {s with x2 := s.control}
  else if i == 0xd53b4423 then some {s with x3 := s.flags}
  else if i == 0xd51b441f then some {s with control := 0}
  else if i == 0xd51b443f then some {s with flags := 0}
  else if i == 0x9e670000 then some {s with d0 := s.x0}
  else if i == 0x9e670021 then some {s with d1 := s.x1}
  else if i == 0x1e610800 || i == 0x1e612800 then
    let pair := op (i == 0x1e610800) s.control s.flags s.d0 s.d1
    some {s with d0 := pair.1, flags := pair.2}
  else if i == 0x9e660000 then some {s with x0 := s.d0}
  else if i == 0xd51b4423 then some {s with flags := s.x3}
  else if i == 0xd51b4402 then some {s with control := s.x2}
  else none

def block (mul : Bool) : List Ins :=
  [0xd53b4402, 0xd53b4423, 0xd51b441f, 0xd51b443f, 0x9e670000, 0x9e670021,
   (if mul then 0x1e610800 else 0x1e612800), 0x9e660000, 0xd51b4423, 0xd51b4402]

def run (op : Op) (s : Registers) (mul : Bool) :=
  (block mul).foldlM (step op) s

theorem isolation (op : Op) (s : Registers) (mul : Bool) :
    (run op s mul).map (fun t => (t.x0, t.x1, t.control, t.flags)) =
      some ((op mul 0 0 s.x0 s.x1).1, s.x1, s.control, s.flags) := by
  cases mul <;> rfl

theorem ordered (op : Op) (s : Registers) (c : Word) :
    ((run op s true).bind (fun u => run op {u with x1 := c} false)).map
      (fun t => (t.x0, t.control, t.flags)) =
      some ((op false 0 0 (op true 0 0 s.x0 s.x1).1 c).1, s.control, s.flags) := by
  rfl

end FPWords

def main : IO Unit := do
  for op in [false, true] do
    IO.println (reprStr ((FPWords.block op).map BitVec.toNat))
