-- Copyright 2026 TrillionniumFoundation
-- SPDX-License-Identifier: Apache-2.0
import Std.Tactic.BVDecide

namespace PairArithmetic

-- A private stack room of 4112 bytes, addressed relative to its low endpoint.
-- Stack accesses below operate on aligned 8-byte cells. Inputs have arbitrary high halves.
abbrev X := BitVec 64
structure CPU where
  x : X
  y : X
  fp : X
  lr : X
  ram : Nat → X
  sp : Nat := 4112
  reads : List Nat := []
  writes : List Nat := []
  returned : Bool := false
  valid : Bool := true

def put (s : CPU) (off : Nat) (value : X) : CPU :=
  let p := s.sp + off
  { s with ram := fun i => if i = p then value else s.ram i, writes := s.writes ++ [p] }

def get (s : CPU) (off : Nat) : X := s.ram (s.sp + off)

def pairStore (s : CPU) : CPU := put (put s 0 s.fp) 8 s.lr

def pairLoad (s : CPU) : CPU :=
  { s with fp := get s 0, lr := get s 8, reads := s.reads ++ [s.sp,s.sp+8] }

def low (x : X) : X := (x.setWidth 32).setWidth 64

-- Exact encodings only. The final RET observes the restored link register.
def step (s : CPU) (w : Nat) : CPU :=
  if s.returned then { s with valid := false }
  else if w == 0xd14007ff then { s with sp := s.sp - 4096 }
  else if w == 0x914007ff then { s with sp := s.sp + 4096 }
  else if w == 0xf90003fe then put s 0 s.lr
  else if w == 0xf94003fe then { s with lr := get s 0, reads := s.reads ++ [s.sp] }
  else if w == 0xa9007bfd then pairStore s
  else if w == 0xa9407bfd then pairLoad s
  else if w == 0xa9bf7bfd then pairStore { s with sp := s.sp - 16 }
  else if w == 0xa8c17bfd then { pairLoad s with sp := s.sp + 16 }
  else if w == 0x910003fd then { s with fp := BitVec.ofNat 64 s.sp }
  else if w == 0x910003bf then { s with sp := s.fp.toNat }
  else if w == 0xf90003ff then put s 0 0
  else if w == 0xd3407c00 then { s with x := low s.x }
  else if w == 0xd3407c21 then { s with y := low s.y }
  else if w == 0xf90203e0 then put s 1024 s.x
  else if w == 0xf9020be1 then put s 1040 s.y
  else if w == 0xf90213e0 then put s 1056 s.x
  else if w == 0xf94203e0 then { s with x := get s 1024, reads := s.reads ++ [s.sp+1024] }
  else if w == 0xf9420be1 then { s with y := get s 1040, reads := s.reads ++ [s.sp+1040] }
  else if w == 0xf94213e0 then { s with x := get s 1056, reads := s.reads ++ [s.sp+1056] }
  else if w == 0x8b010000 then { s with x := s.x + s.y }
  else if w == 0xcb010000 then { s with x := s.x - s.y }
  else if w == 0xca010000 then { s with x := s.x ^^^ s.y }
  else if w == 0xd65f03c0 then { s with returned := true }
  else { s with valid := false }

@[simp] theorem op_d14007ff (s : CPU) : step s 0xd14007ff =
    (if s.returned then { s with valid := false } else { s with sp := s.sp - 4096 }) := by
  simp [step]

@[simp] theorem op_914007ff (s : CPU) : step s 0x914007ff =
    (if s.returned then { s with valid := false } else { s with sp := s.sp + 4096 }) := by
  simp [step]

@[simp] theorem op_f90003fe (s : CPU) : step s 0xf90003fe =
    (if s.returned then { s with valid := false } else put s 0 s.lr) := by
  simp [step]

@[simp] theorem op_f94003fe (s : CPU) : step s 0xf94003fe =
    (if s.returned then { s with valid := false } else { s with lr := get s 0, reads := s.reads ++ [s.sp] }) := by
  simp [step]

@[simp] theorem op_a9007bfd (s : CPU) : step s 0xa9007bfd =
    (if s.returned then { s with valid := false } else pairStore s) := by
  simp [step]

@[simp] theorem op_a9407bfd (s : CPU) : step s 0xa9407bfd =
    (if s.returned then { s with valid := false } else pairLoad s) := by
  simp [step]

@[simp] theorem op_a9bf7bfd (s : CPU) : step s 0xa9bf7bfd =
    (if s.returned then { s with valid := false } else pairStore { s with sp := s.sp - 16 }) := by
  simp [step]

@[simp] theorem op_a8c17bfd (s : CPU) : step s 0xa8c17bfd =
    (if s.returned then { s with valid := false } else { pairLoad s with sp := s.sp + 16 }) := by
  simp [step]

@[simp] theorem op_910003fd (s : CPU) : step s 0x910003fd =
    (if s.returned then { s with valid := false } else { s with fp := BitVec.ofNat 64 s.sp }) := by
  simp [step]

@[simp] theorem op_910003bf (s : CPU) : step s 0x910003bf =
    (if s.returned then { s with valid := false } else { s with sp := s.fp.toNat }) := by
  simp [step]

@[simp] theorem op_f90003ff (s : CPU) : step s 0xf90003ff =
    (if s.returned then { s with valid := false } else put s 0 0) := by
  simp [step]

@[simp] theorem op_d3407c00 (s : CPU) : step s 0xd3407c00 =
    (if s.returned then { s with valid := false } else { s with x := low s.x }) := by
  simp [step]

@[simp] theorem op_d3407c21 (s : CPU) : step s 0xd3407c21 =
    (if s.returned then { s with valid := false } else { s with y := low s.y }) := by
  simp [step]

@[simp] theorem op_f90203e0 (s : CPU) : step s 0xf90203e0 =
    (if s.returned then { s with valid := false } else put s 1024 s.x) := by
  simp [step]

@[simp] theorem op_f9020be1 (s : CPU) : step s 0xf9020be1 =
    (if s.returned then { s with valid := false } else put s 1040 s.y) := by
  simp [step]

@[simp] theorem op_f90213e0 (s : CPU) : step s 0xf90213e0 =
    (if s.returned then { s with valid := false } else put s 1056 s.x) := by
  simp [step]

@[simp] theorem op_f94203e0 (s : CPU) : step s 0xf94203e0 =
    (if s.returned then { s with valid := false } else { s with x := get s 1024, reads := s.reads ++ [s.sp+1024] }) := by
  simp [step]

@[simp] theorem op_f9420be1 (s : CPU) : step s 0xf9420be1 =
    (if s.returned then { s with valid := false } else { s with y := get s 1040, reads := s.reads ++ [s.sp+1040] }) := by
  simp [step]

@[simp] theorem op_f94213e0 (s : CPU) : step s 0xf94213e0 =
    (if s.returned then { s with valid := false } else { s with x := get s 1056, reads := s.reads ++ [s.sp+1056] }) := by
  simp [step]

@[simp] theorem op_8b010000 (s : CPU) : step s 0x8b010000 =
    (if s.returned then { s with valid := false } else { s with x := s.x + s.y }) := by
  simp [step]

@[simp] theorem op_cb010000 (s : CPU) : step s 0xcb010000 =
    (if s.returned then { s with valid := false } else { s with x := s.x - s.y }) := by
  simp [step]

@[simp] theorem op_ca010000 (s : CPU) : step s 0xca010000 =
    (if s.returned then { s with valid := false } else { s with x := s.x ^^^ s.y }) := by
  simp [step]

@[simp] theorem op_d65f03c0 (s : CPU) : step s 0xd65f03c0 =
    (if s.returned then { s with valid := false } else { s with returned := true }) := by
  simp [step]

inductive Style where | linux | framed | windows
inductive Op where | add | sub | xor

def linuxHead : List Nat := [0xd14007ff,0xf90003fe]
def framedHead : List Nat := [0xd14007ff,0xa9007bfd,0x910003fd]
def windowsHead : List Nat := [0xa9bf7bfd,0x910003fd,0xd14007ff,0xf90003ff]
def inputs : List Nat := [0xd3407c00,0xf90203e0,0xd3407c21,0xf9020be1,0xf94203e0,0xf9420be1]
def opcodes : List Nat := [0x8b010000,0xcb010000,0xca010000]
def output : List Nat := [0xd3407c00,0xf90213e0,0xf94213e0]
def linuxTail : List Nat := [0xf94003fe,0x914007ff,0xd65f03c0]
def framedTail : List Nat := [0xa9407bfd,0x914007ff,0xd65f03c0]
def windowsTail : List Nat := [0x910003bf,0xa8c17bfd,0xd65f03c0]

def body (style : Style) (op : Op) : List Nat :=
  let pre := match style with
    | .linux => linuxHead
    | .framed => framedHead
    | .windows => windowsHead
  let post := match style with
    | .linux => linuxTail
    | .framed => framedTail
    | .windows => windowsTail
  let i : Nat := match op with | .add => 0 | .sub => 1 | .xor => 2
  pre ++ inputs ++ [opcodes[i]!] ++ output ++ post

def reads : Style → List Nat
  | .linux => [1040,1056,1072,16]
  | .framed => [1040,1056,1072,16,24]
  | .windows => [1024,1040,1056,4096,4104]

def writes : Style → List Nat
  | .linux => [16,1040,1056,1072]
  | .framed => [16,24,1040,1056,1072]
  | .windows => [4096,4104,0,1024,1040,1056]

def inside (p : Nat) : Bool := decide (p % 8 = 0 ∧ p+8 ≤ 4112)

theorem footprint (t : Style) : ((reads t) ++ (writes t)).all inside = true ∧
    (writes t).Nodup := by
  cases t <;> decide

def num (op : Op) (x y : X) : X :=
  low (match op with
       | .add => low x + low y
       | .sub => low x - low y
       | .xor => low x ^^^ low y)

def spec (op : Op) (x y : BitVec 32) : BitVec 32 :=
  match op with
  | .add => x + y
  | .sub => x - y
  | .xor => x ^^^ y

theorem arithmetic (op : Op) (x y : X) :
    num op x y = (spec op (x.setWidth 32) (y.setWidth 32)).setWidth 64 := by
  cases op <;> simp [num, low, spec] <;> bv_decide

def observe (s : CPU) := (s.valid,s.returned,s.sp,s.fp,s.lr,s.reads,s.writes,s.x)

set_option maxRecDepth 8192 in
set_option maxHeartbeats 2500000 in
theorem agreement (style : Style) (op : Op) (x y fp lr : X) (ram : Nat → X) :
    observe ((body style op).foldl step { x, y, fp, lr, ram }) =
    (true,true,4112,fp,lr,reads style,writes style,
     (spec op (x.setWidth 32) (y.setWidth 32)).setWidth 64) := by
  rw [← arithmetic]
  cases style <;> cases op <;>
    simp [body, inputs, output, opcodes, linuxHead, linuxTail, framedHead,
          framedTail, windowsHead, windowsTail, observe, List.foldl, put, get,
          pairLoad, pairStore, writes, reads, num]

end PairArithmetic
