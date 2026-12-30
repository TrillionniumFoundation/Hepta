-- Copyright 2026 TrillionniumFoundation
-- SPDX-License-Identifier: Apache-2.0
import Std

namespace HiaTrial

theorem unpack (a b : BitVec 32) :
    let pair := (b ++ a : BitVec 64)
    (pair &&& 4294967295) = a.zeroExtend 64 ∧
    (pair >>> 32) = b.zeroExtend 64 := by
  bv_decide

theorem product (n k : Nat) (hn : n < 2^32) (hk : k ≤ 1000000) :
    n*k < 2^64 := by
  have bound := Nat.mul_le_mul (Nat.le_of_lt hn) hk
  omega

-- No wrapping in the subtract or either multiply for the wire domain.
theorem score (a b m : Nat) (ha : a < 2^32) (hb : b < 2^32) (hm : m ≤ 999999) :
    (a*1000000 % 2^64 ≤ b*((1000000+2^64-m) % 2^64) % 2^64) ↔
      a*1000000 ≤ b*(1000000-m) := by
  have sub : (1000000+2^64-m) % 2^64 = 1000000-m := by omega
  rw [sub, Nat.mod_eq_of_lt (product a 1000000 ha (by decide)),
      Nat.mod_eq_of_lt (product b (1000000-m) hb (by omega))]

theorem stronger (a b m n : Nat) (h : m ≤ n)
    (win : a*1000000 ≤ b*(1000000-n)) : a*1000000 ≤ b*(1000000-m) := by
  exact Nat.le_trans win (Nat.mul_le_mul_left _ (by omega))

def offset (g l r : Nat) := 16+16*(g*96+l*24+r)
def slot (g l : Nat) := 24+8*(g*4+l)

theorem inputRange (g l r : Nat) (hg : g < 4) (hl : l < 4) (hr : r < 24) :
    16 ≤ offset g l r ∧ offset g l r + 8 + 8 ≤ 6160 := by
  unfold offset
  omega

theorem outputRange (g l : Nat) (hg : g < 4) (hl : l < 4) :
    24 ≤ slot g l ∧ slot g l + 8 ≤ 152 := by
  unfold slot
  omega

theorem uniqueInput (g l r i j k : Nat) (hl : l < 4) (hr : r < 24)
    (hj : j < 4) (hk : k < 24) (h : offset g l r = offset i j k) :
    g = i ∧ l = j ∧ r = k := by
  unfold offset at h
  omega

theorem uniqueOutput (g l i j : Nat) (hl : l < 4) (hj : j < 4)
    (h : slot g l = slot i j) : g = i ∧ l = j := by
  unfold slot at h
  omega

def wins : List Bool → Nat
  | [] => 0
  | x::xs => (if x then 1 else 0) + wins xs

theorem countBound (xs : List Bool) : wins xs ≤ xs.length := by
  induction xs with
  | nil => simp [wins]
  | cons x _ ih => cases x <;> simp [wins] <;> omega

def tally (start : Nat) (xs : List Bool) :=
  xs.foldl (fun acc x => if x then (acc+1) % 2^64 else acc) start

theorem tallyCorrect (xs : List Bool) (start : Nat) (h : start + xs.length ≤ 24) :
    tally start xs = start + wins xs := by
  induction xs generalizing start with
  | nil => simp [wins,tally]
  | cons x xs ih =>
    simp only [List.length_cons] at h
    cases x
    · change tally start xs = _
      rw [ih start (by omega)]
      simp [wins]
    · change tally ((start+1) % 2^64) xs = _
      rw [Nat.mod_eq_of_lt (show start+1 < 2^64 by omega), ih (start+1) (by omega)]
      simp [wins,Nat.add_assoc]

def retain (acc n : Nat) := if n < 13 then 0 else acc
def accept (a b c d : Nat) := 64 ≤ a+b+c+d ∧
  retain (retain (retain (retain 1 a) b) c) d = 1

theorem groupContract (a b c d : Nat) :
    accept a b c d ↔ 64 ≤ a+b+c+d ∧ 13 ≤ a ∧ 13 ≤ b ∧ 13 ≤ c ∧ 13 ≤ d := by
  unfold accept retain
  by_cases ha : a < 13 <;> by_cases hb : b < 13 <;> by_cases hc : c < 13 <;>
    by_cases hd : d < 13 <;> simp [ha,hb,hc,hd] <;> omega

theorem totalBound (a b c d : Nat) (ha : a ≤ 24) (hb : b ≤ 24)
    (hc : c ≤ 24) (hd : d ≤ 24) : a+b+c+d ≤ 96 := by omega

def bit (x : Bool) (i : Nat) : BitVec 64 := if x then 1 <<< i else 0

theorem finalMask (a b c d : Bool) :
    (bit a 0 ||| bit b 1 ||| bit c 2 ||| bit d 3) = 15 ↔
    a = true ∧ b = true ∧ c = true ∧ d = true := by
  cases a <;> cases b <;> cases c <;> cases d <;> decide

#print axioms score
#print axioms tallyCorrect
#print axioms groupContract
#print axioms finalMask
end HiaTrial
