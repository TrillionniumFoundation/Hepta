-- Copyright 2026 TrillionniumFoundation
-- SPDX-License-Identifier: Apache-2.0
import Std

namespace PairedLeaves

abbrev W := BitVec 32
abbrev X := BitVec 64

-- The only flag read by these leaves is Z. Other flags are caller-clobbered.
structure CPU where
  r : Nat → X
  z : Bool

def narrow (v : X) : W := v.setWidth 32
def widen (v : W) : X := v.zeroExtend 64
def vShift (x k : W) : W := x <<< (k &&& 31).toNat
@[simp] theorem narrow_widen (x : W) : narrow (widen x) = x := by simp [narrow,widen]

def get (s : CPU) (i : Nat) : W :=
  if i == 31 then 0 else narrow (s.r i)

def put (s : CPU) (d : Nat) (v : W) : CPU :=
  {s with r := fun i => if i == d then widen v else s.r i}

-- Subset for the measured leaves. No stack, memory or system instructions.
def arithmetic (s : CPU) (w : Nat) : Option W :=
  let n := w / 32 % 32
  let k := w / 1024 % 32
  let m := w / 65536 % 32
  let a := get s n
  let b := get s m
  let imm := BitVec.ofNat 32 (w / 1024 % 4096)
  if w &&& 0xffe00000 == 0x52800000 then
    some (BitVec.ofNat 32 (w/32 % 65536))
  else if w &&& 0xffe08000 == 0x0b000000 then some (a + (b <<< k))
  else if w &&& 0xffe08000 == 0x4b000000 then some (a - (b <<< k))
  else if w &&& 0xffc00000 == 0x11000000 && n != 31 then some (a + imm)
  else if w &&& 0xffc00000 == 0x51000000 && n != 31 then some (a - imm)
  else if w &&& 0xffe08000 == 0x1b000000 then some (a*b + get s k)
  else if w &&& 0xffe0fc00 == 0x0a200000 then some (a &&& (~~~b))
  else if w &&& 0xffe0fc00 == 0x1ac02000 then some (vShift a b)
  else if w &&& 0xffe0fc00 == 0x1a800000 then some (if s.z then a else b)
  else if w &&& 0xffe08000 == 0x53000000 && m == (k+1)%32 then
    some (a <<< (31-k))
  else none

def step (s : CPU) (w : Nat) : Option CPU :=
  if w >= 2^32 then none
  else if w &&& 0xfffffc1f == 0x7200001f then
    some {s with z := (get s (w / 32 % 32) &&& 1) == 0}
  else if w%32 >= 10 then none
  else (arithmetic s w).map (put s (w%32))

def run : List Nat → CPU → Option (X × X)
  | [], _ => none
  | w::ws, s =>
    if w == 0xd65f03c0 then
      if ws.isEmpty then some (s.r 0,s.r 30) else none
    else (step s w).bind (run ws)

theorem outside (s t : CPU) (w i : Nat) (hi : 10 ≤ i)
    (ok : step s w = some t) : t.r i = s.r i := by
  unfold step at ok
  split at ok
  · contradiction
  split at ok
  · injection ok with eq
    subst t
    rfl
  split at ok
  · contradiction
  cases h : arithmetic s w with
  | none => simp [h] at ok
  | some val =>
    rw [h] at ok
    change some (put s (w%32) val) = some t at ok
    injection ok with eq
    subst t
    have ne : i ≠ w%32 := by omega
    simp [put,ne]

-- A successful leaf must terminate in an explicit RET to the initial LR.
theorem link (ws : List Nat) (s : CPU) (v lr : X)
    (ok : run ws s = some (v,lr)) : lr = s.r 30 := by
  induction ws generalizing s with
  | nil => simp [run] at ok
  | cons w ws ih =>
    simp only [run] at ok
    split at ok
    · split at ok
      · simp at ok
        exact ok.2.symm
      · contradiction
    · cases h : step s w with
      | none => simp [h] at ok
      | some t =>
        rw [h] at ok
        exact (ih t ok).trans (outside s t w 30 (by decide) h)

def adjust (x y rate bias : W) : W := (x*rate+bias) + (y*rate+bias)
def conditional (x flag k : W) : W :=
  let a := x+k
  if flag &&& 1 = 1 then a else a+a

theorem selectAmount (v : W) :
    (1 &&& (~~~v)) &&& 31 = if v &&& 1 = 1 then 0 else 1 := by
  change ((1#32 &&& (~~~v)) &&& 31#32) = if v &&& 1#32 = 1#32 then 0#32 else 1#32
  rw [BitVec.and_comm 1#32, BitVec.and_one_eq_setWidth_ofBool_getLsbD,
      BitVec.and_one_eq_setWidth_ofBool_getLsbD, BitVec.getLsbD_not]
  cases v.getLsbD 0 <;> decide

theorem twice (v : W) : v <<< 1 = v+v := by
  rw [BitVec.shiftLeft_eq_mul_twoPow]
  change v * (2 : W) = v + v
  exact BitVec.mul_two

theorem csel (x flag : W) :
    (if flag &&& 1 = 0 then x+x else x) = (if flag &&& 1 = 1 then x else x+x) := by
  have h : flag &&& 1 = 0 ∨ flag &&& 1 = 1 := by
    change flag &&& 1#32 = 0#32 ∨ flag &&& 1#32 = 1#32
    rw [BitVec.and_one_eq_setWidth_ofBool_getLsbD]
    cases flag.getLsbD 0 <;> decide
  rcases h with h|h <;> rw [h] <;> simp

theorem shiftOne (x y : W) :
    vShift x (1 &&& (~~~y)) = (if y &&& 1 = 1 then x else x+x) := by
  unfold vShift
  rw [selectAmount]
  split
  · change x <<< (0 : Nat) = _
    simp
  · exact twice _

theorem combine (x y rate bias : W) :
    (x*rate+bias) + (y*rate+bias) = (x+y)*rate + (bias+bias) := by
  rw [BitVec.mul_comm (x+y), BitVec.mul_add, BitVec.mul_comm rate x, BitVec.mul_comm rate y]
  rw [BitVec.add_assoc, ← BitVec.add_assoc bias, BitVec.add_comm bias (y*rate),
      BitVec.add_assoc, ← BitVec.add_assoc]

theorem scalePred (x : W) (k : Nat) :
    (x <<< k) - x = x * (BitVec.twoPow 32 k - 1) := by
  rw [BitVec.shiftLeft_eq_mul_twoPow]
  have h : x * (BitVec.twoPow 32 k - 1) + x = x * BitVec.twoPow 32 k := by
    have unit (v : W) : v - 1 + 1 = v := BitVec.sub_add_cancel v 1
    have g : BitVec.twoPow 32 k - 1 + 1 = BitVec.twoPow 32 k := unit _
    have u := congrArg (fun w => x * w) g
    simp only [BitVec.mul_add] at u
    simpa using u
  have cancel (a b : W) : a + b - b = a := BitVec.add_sub_cancel a b
  rw [← h, cancel]


theorem scaleSucc (x : W) (k : Nat) :
    x + (x <<< k) = x * (1 + BitVec.twoPow 32 k) := by
  rw [BitVec.shiftLeft_eq_mul_twoPow, BitVec.mul_add]
  simp

theorem negate (x : W) : -x = x * (4294967295#32) := by
  change -x = x * -(1 : W)
  rw [BitVec.mul_neg]
  simp

theorem last (x : W) : x + 4294967295#32 = x - 1#32 := by
  change x + -(1#32) = _
  exact BitVec.add_neg_eq_sub

theorem prior_bitcase0_1 (s : CPU) :
    run [0x7200003f,0x11000400,0xb000002,0x1a800040,0xd65f03c0] s =
    some (widen (conditional (get s 0) (get s 1) 1),s.r 30) := by
  simp [run,step,arithmetic,put,get,conditional,last]
  exact congrArg widen (csel _ _)

theorem prior_bitcase0_31 (s : CPU) :
    run [0x7200003f,0x11007c00,0xb000002,0x1a800040,0xd65f03c0] s =
    some (widen (conditional (get s 0) (get s 1) 31),s.r 30) := by
  simp [run,step,arithmetic,put,get,conditional,last]
  exact congrArg widen (csel _ _)

theorem prior_bitcase0_4294967295 (s : CPU) :
    run [0x7200003f,0x51000400,0xb000002,0x1a800040,0xd65f03c0] s =
    some (widen (conditional (get s 0) (get s 1) 4294967295),s.r 30) := by
  simp [run,step,arithmetic,put,get,conditional,last]
  exact congrArg widen (csel _ _)

theorem prior_bitcase1_1 (s : CPU) :
    run [0x7200003f,0x11000400,0xb000002,0x1a800040,0xd65f03c0] s =
    some (widen (conditional (get s 0) (get s 1) 1),s.r 30) := by
  simp [run,step,arithmetic,put,get,conditional,last]
  exact congrArg widen (csel _ _)

theorem prior_bitcase1_31 (s : CPU) :
    run [0x7200003f,0x11007c00,0xb000002,0x1a800040,0xd65f03c0] s =
    some (widen (conditional (get s 0) (get s 1) 31),s.r 30) := by
  simp [run,step,arithmetic,put,get,conditional,last]
  exact congrArg widen (csel _ _)

theorem prior_bitcase1_4294967295 (s : CPU) :
    run [0x7200003f,0x51000400,0xb000002,0x1a800040,0xd65f03c0] s =
    some (widen (conditional (get s 0) (get s 1) 4294967295),s.r 30) := by
  simp [run,step,arithmetic,put,get,conditional,last]
  exact congrArg widen (csel _ _)

theorem prior_both1 (s : CPU) :
    run [0x528002c0,0xd65f03c0] s =
    some (widen (adjust (get s 0) (get s 1) 0 11),s.r 30) := by
  unfold adjust
  rw [combine]
  simp [run,step,arithmetic,put,get,-BitVec.shiftLeft_add_distrib]

theorem prior_both2 (s : CPU) :
    run [0xb010000,0x52801fe2,0x52800803,0x1b020c00,0xd65f03c0] s =
    some (widen (adjust (get s 0) (get s 1) 255 32),s.r 30) := by
  unfold adjust
  rw [combine]
  simp [run,step,arithmetic,put,get,-BitVec.shiftLeft_add_distrib]

theorem prior_both3 (s : CPU) :
    run [0xb010000,0x11000800,0xd65f03c0] s =
    some (widen (adjust (get s 0) (get s 1) 1 1),s.r 30) := by
  unfold adjust
  rw [combine]
  simp [run,step,arithmetic,put,get,-BitVec.shiftLeft_add_distrib]

theorem prior_both4 (s : CPU) :
    run [0xb010000,0xb001000,0x11010000,0xd65f03c0] s =
    some (widen (adjust (get s 0) (get s 1) 17 32),s.r 30) := by
  unfold adjust
  rw [combine]
  simp [run,step,arithmetic,put,get,-BitVec.shiftLeft_add_distrib]
  rw [scaleSucc]
  rfl

theorem prior_both5 (s : CPU) :
    run [0xb010000,0x4b0003e0,0xd65f03c0] s =
    some (widen (adjust (get s 0) (get s 1) 4294967295 2147483648),s.r 30) := by
  unfold adjust
  rw [combine]
  simp [run,step,arithmetic,put,get,-BitVec.shiftLeft_add_distrib]
  rw [negate]

theorem prior_both6 (s : CPU) :
    run [0xb010000,0x528000e2,0x528001c3,0x1b020c00,0xd65f03c0] s =
    some (widen (adjust (get s 0) (get s 1) 7 2147483655),s.r 30) := by
  unfold adjust
  rw [combine]
  simp [run,step,arithmetic,put,get,-BitVec.shiftLeft_add_distrib]

theorem prior_both7 (s : CPU) :
    run [0xb010000,0xb000c00,0x11032000,0xd65f03c0] s =
    some (widen (adjust (get s 0) (get s 1) 9 100),s.r 30) := by
  unfold adjust
  rw [combine]
  simp [run,step,arithmetic,put,get,-BitVec.shiftLeft_add_distrib]
  rw [scaleSucc]
  rfl

theorem prior_both8 (s : CPU) :
    run [0xb010000,0x52800262,0x52800183,0x1b020c00,0xd65f03c0] s =
    some (widen (adjust (get s 0) (get s 1) 19 6),s.r 30) := by
  unfold adjust
  rw [combine]
  simp [run,step,arithmetic,put,get,-BitVec.shiftLeft_add_distrib]

theorem prior_both9 (s : CPU) :
    run [0xb010000,0x531e7400,0xd65f03c0] s =
    some (widen (adjust (get s 0) (get s 1) 4 0),s.r 30) := by
  unfold adjust
  rw [combine]
  simp [run,step,arithmetic,put,get,-BitVec.shiftLeft_add_distrib]
  rw [BitVec.shiftLeft_eq_mul_twoPow]
  rfl

theorem prior_pair (s : CPU) :
    run [0xb010000,0xb000400,0x11002800,0xd65f03c0] s =
    some (widen (adjust (get s 0) (get s 1) 3 5),s.r 30) := by
  unfold adjust
  rw [combine]
  simp [run,step,arithmetic,put,get,-BitVec.shiftLeft_add_distrib]
  rw [scaleSucc]
  rfl

theorem new_bitcase0_1 (s : CPU) :
    run [0x11000408,0x52800029,0xa210129,0x1ac92100,0xd65f03c0] s =
    some (widen (conditional (get s 0) (get s 1) 1),s.r 30) := by
  simp [run,step,arithmetic,put,get,conditional,last]
  exact congrArg widen (shiftOne _ _)

theorem new_bitcase0_31 (s : CPU) :
    run [0x11007c08,0x52800029,0xa210129,0x1ac92100,0xd65f03c0] s =
    some (widen (conditional (get s 0) (get s 1) 31),s.r 30) := by
  simp [run,step,arithmetic,put,get,conditional,last]
  exact congrArg widen (shiftOne _ _)

theorem new_bitcase0_4294967295 (s : CPU) :
    run [0x51000408,0x52800029,0xa210129,0x1ac92100,0xd65f03c0] s =
    some (widen (conditional (get s 0) (get s 1) 4294967295),s.r 30) := by
  simp [run,step,arithmetic,put,get,conditional,last]
  exact congrArg widen (shiftOne _ _)

theorem new_bitcase1_1 (s : CPU) :
    run [0x11000408,0x52800029,0xa210129,0x1ac92100,0xd65f03c0] s =
    some (widen (conditional (get s 0) (get s 1) 1),s.r 30) := by
  simp [run,step,arithmetic,put,get,conditional,last]
  exact congrArg widen (shiftOne _ _)

theorem new_bitcase1_31 (s : CPU) :
    run [0x11007c08,0x52800029,0xa210129,0x1ac92100,0xd65f03c0] s =
    some (widen (conditional (get s 0) (get s 1) 31),s.r 30) := by
  simp [run,step,arithmetic,put,get,conditional,last]
  exact congrArg widen (shiftOne _ _)

theorem new_bitcase1_4294967295 (s : CPU) :
    run [0x51000408,0x52800029,0xa210129,0x1ac92100,0xd65f03c0] s =
    some (widen (conditional (get s 0) (get s 1) 4294967295),s.r 30) := by
  simp [run,step,arithmetic,put,get,conditional,last]
  exact congrArg widen (shiftOne _ _)

theorem new_both1 (s : CPU) :
    run [0x528002c0,0xd65f03c0] s =
    some (widen (adjust (get s 0) (get s 1) 0 11),s.r 30) := by
  unfold adjust
  rw [combine]
  simp [run,step,arithmetic,put,get,-BitVec.shiftLeft_add_distrib]

theorem new_both2 (s : CPU) :
    run [0xb010008,0x53185d09,0x4b080128,0x11010100,0xd65f03c0] s =
    some (widen (adjust (get s 0) (get s 1) 255 32),s.r 30) := by
  unfold adjust
  rw [combine]
  simp [run,step,arithmetic,put,get,-BitVec.shiftLeft_add_distrib]
  rw [scalePred]
  rfl

theorem new_both3 (s : CPU) :
    run [0xb010000,0x11000800,0xd65f03c0] s =
    some (widen (adjust (get s 0) (get s 1) 1 1),s.r 30) := by
  unfold adjust
  rw [combine]
  simp [run,step,arithmetic,put,get,-BitVec.shiftLeft_add_distrib]

theorem new_both4 (s : CPU) :
    run [0xb010000,0xb001000,0x11010000,0xd65f03c0] s =
    some (widen (adjust (get s 0) (get s 1) 17 32),s.r 30) := by
  unfold adjust
  rw [combine]
  simp [run,step,arithmetic,put,get,-BitVec.shiftLeft_add_distrib]
  rw [scaleSucc]
  rfl

theorem new_both5 (s : CPU) :
    run [0xb010000,0x4b0003e0,0xd65f03c0] s =
    some (widen (adjust (get s 0) (get s 1) 4294967295 2147483648),s.r 30) := by
  unfold adjust
  rw [combine]
  simp [run,step,arithmetic,put,get,-BitVec.shiftLeft_add_distrib]
  rw [negate]

theorem new_both6 (s : CPU) :
    run [0xb010008,0x531d7109,0x4b080128,0x11003900,0xd65f03c0] s =
    some (widen (adjust (get s 0) (get s 1) 7 2147483655),s.r 30) := by
  unfold adjust
  rw [combine]
  simp [run,step,arithmetic,put,get,-BitVec.shiftLeft_add_distrib]
  rw [scalePred]
  rfl

theorem new_both7 (s : CPU) :
    run [0xb010000,0xb000c00,0x11032000,0xd65f03c0] s =
    some (widen (adjust (get s 0) (get s 1) 9 100),s.r 30) := by
  unfold adjust
  rw [combine]
  simp [run,step,arithmetic,put,get,-BitVec.shiftLeft_add_distrib]
  rw [scaleSucc]
  rfl

theorem new_both8 (s : CPU) :
    run [0xb010000,0x52800262,0x52800183,0x1b020c00,0xd65f03c0] s =
    some (widen (adjust (get s 0) (get s 1) 19 6),s.r 30) := by
  unfold adjust
  rw [combine]
  simp [run,step,arithmetic,put,get,-BitVec.shiftLeft_add_distrib]

theorem new_both9 (s : CPU) :
    run [0xb010000,0x531e7400,0xd65f03c0] s =
    some (widen (adjust (get s 0) (get s 1) 4 0),s.r 30) := by
  unfold adjust
  rw [combine]
  simp [run,step,arithmetic,put,get,-BitVec.shiftLeft_add_distrib]
  rw [BitVec.shiftLeft_eq_mul_twoPow]
  rfl

theorem new_pair (s : CPU) :
    run [0xb010000,0xb000400,0x11002800,0xd65f03c0] s =
    some (widen (adjust (get s 0) (get s 1) 3 5),s.r 30) := by
  unfold adjust
  rw [combine]
  simp [run,step,arithmetic,put,get,-BitVec.shiftLeft_add_distrib]
  rw [scaleSucc]
  rfl

#print axioms outside
#print axioms link
#print axioms prior_bitcase0_1
#print axioms prior_bitcase0_31
#print axioms prior_bitcase0_4294967295
#print axioms prior_bitcase1_1
#print axioms prior_bitcase1_31
#print axioms prior_bitcase1_4294967295
#print axioms prior_both1
#print axioms prior_both2
#print axioms prior_both3
#print axioms prior_both4
#print axioms prior_both5
#print axioms prior_both6
#print axioms prior_both7
#print axioms prior_both8
#print axioms prior_both9
#print axioms prior_pair
#print axioms new_bitcase0_1
#print axioms new_bitcase0_31
#print axioms new_bitcase0_4294967295
#print axioms new_bitcase1_1
#print axioms new_bitcase1_31
#print axioms new_bitcase1_4294967295
#print axioms new_both1
#print axioms new_both2
#print axioms new_both3
#print axioms new_both4
#print axioms new_both5
#print axioms new_both6
#print axioms new_both7
#print axioms new_both8
#print axioms new_both9
#print axioms new_pair
end PairedLeaves
