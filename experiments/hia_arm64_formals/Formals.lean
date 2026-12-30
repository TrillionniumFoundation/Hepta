-- Copyright 2026 TrillionniumFoundation
-- SPDX-License-Identifier: Apache-2.0
-- Relate HIA formal slots to a two-word abstract frame and A64 immediate fields.
import Init

namespace HIAFormals

abbrev Pair := UInt64 × UInt64
abbrev Frame := Nat → Pair

def put (f : Frame) (k : Nat) (v : Pair) : Frame :=
  fun j => if k = j then v else f j

-- The source descriptor vector is fixed during the prologue.
def transfer (args : Frame) (slot : Nat → Nat) : Nat → Frame → Frame
  | 0, f => f
  | n+1, f => put (transfer args slot n f) (64 + slot n) (args n)

def Unique (slot : Nat → Nat) (n : Nat) :=
  ∀ i j, i < n → j < n → slot i = slot j → i = j

theorem assigned (args f : Frame) (slot : Nat → Nat) (n : Nat) (h : Unique slot n)
    (i : Nat) (hi : i < n) :
    transfer args slot n f (64 + slot i) = args i := by
  induction n with
  | zero => omega
  | succ n ih =>
    by_cases eq : n = i
    · subst i
      simp [transfer,put]
    have earlier : i < n := by omega
    have sub : Unique slot n := by
      intro u v hu hv he
      exact h u v (by omega) (by omega) he
    have diff : 64 + slot n ≠ 64 + slot i := by
      intro e
      exact eq (h n i (by omega) hi (by omega))
    simp only [transfer,put,if_neg diff]
    exact ih sub earlier

theorem unchanged (args f : Frame) (slot : Nat → Nat) (n j : Nat)
    (h : ∀ i, i < n → 64 + slot i ≠ j) : transfer args slot n f j = f j := by
  induction n with
  | zero => rfl
  | succ n ih =>
    simp only [transfer,put,if_neg (h n (by omega))]
    exact ih (fun i hi => h i (by omega))

theorem outgoing_unchanged (args f : Frame) (slot : Nat → Nat) (n j : Nat)
    (h : j < 64) : transfer args slot n f j = f j :=
  unchanged args f slot n j (by intros; omega)

theorem declaration_cell (i : Nat) (h : i < 64) :
    24584 + 8 ≤ 24592 + 24*i ∧ 24592 + 24*i + 24 ≤ 26128 := by omega

def pages (v : Nat) := if 1984 ≤ v then 9 + (v - 1984) / 256 else 8
def base (v : Nat) := if 2048 ≤ 64+v then 32768 else 0
def offset (v : Nat) := if 2048 ≤ 64+v then 64+v-2048 else 64+v

theorem frame_address (v second highest : Nat)
    (hv : v ≤ highest) (hh : highest < 3520) (hb : second < 2) :
    offset v < 2048 ∧
    2 * offset v + second < 4096 ∧
    base v + 8 * (2 * offset v + second) = 16 * (64 + v) + 8 * second ∧
    1024 ≤ 16 * (64 + v) ∧
    16 * (64 + v) + 8 * second + 8 ≤ pages highest * 4096 ∧
    pages highest ≤ 14 := by
  unfold base offset pages
  repeat' split
  all_goals omega

-- No native evaluation. Use disjoint field widths to reduce bitwise OR.
theorem packed (a b n : Nat) (ha : a % 2^n = 0) (hb : b < 2^n) :
    a ||| b = a + b := by
  have e : 2^n * (a / 2^n) = a := by
    have := Nat.mod_add_div a (2^n)
    omega
  have r := Nat.two_pow_add_eq_or_of_lt hb (a / 2^n)
  rw [e] at r
  exact r.symm

theorem addressPacking (opcode low slot : Nat)
    (hp : opcode % 2^22 = 0) (hl : low < 2048) (hs : slot < 2048) :
    opcode ||| low ||| (slot <<< 11) = opcode + low + 2048*slot := by
  rw [Nat.or_assoc, Nat.or_comm low, Nat.shiftLeft_eq]
  rw [packed (slot * 2^11) low 11 (by omega) (by omega)]
  rw [packed opcode _ 22 hp (by omega)]
  omega

theorem subfield (base r b : Nat) (hn : base % 32 = 0) (h : base < 1024)
    (hr : r < 32) :
    base ||| r ||| (b <<< 10) = base+r+1024*b := by
  rw [packed base r 5 hn hr, Nat.or_comm, Nat.shiftLeft_eq]
  rw [packed _ (base+r) 10 (by omega) (by omega)]
  omega

def storeWord (r s b : Nat) (high : Bool) :=
  (if high then 4177527264 else 4177527776 : Nat) ||| r ||| (s <<< 11) ||| (b <<< 10)

theorem store_pack (r s b : Nat) (high : Bool)
    (hr : r < 32) (hs : s < 2048) (hb : b < 2) :
    storeWord r s b high =
    0xf9000000 + (if high then 15 else 31)*32 + r + 1024*b + 2048*s := by
  let q := (if high then 15 else 31 : Nat)*32
  have hq : q < 1024 ∧ q % 32 = 0 := by
    unfold q
    cases high <;> decide
  have val : (if high then 4177527264 else 4177527776 : Nat) = (0xf9000000 ||| q) := by
    unfold q
    cases high <;> decide
  have ex (x y z : Nat) : x ||| y ||| z = x ||| z ||| y := by
    rw [Nat.or_assoc, Nat.or_comm y, ← Nat.or_assoc]
  unfold storeWord
  rw [val, ex _ (s <<< 11), Nat.or_assoc 0xf9000000 q r, Nat.or_assoc 0xf9000000 (q ||| r)]
  rw [subfield q r b hq.2 hq.1 hr]
  rw [addressPacking 0xf9000000 _ _ (by decide) (by omega) hs]
  change _ = 0xf9000000 + q + r + 1024*b + 2048*s
  omega

theorem store_fields (r s b : Nat) (high : Bool)
    (hr : r < 32) (hs : s < 2048) (hb : b < 2) :
    let w := storeWord r s b high
    w < 2^32 ∧ w % 32 = r ∧ w / 32 % 32 = (if high then 15 else 31) ∧
    w / 1024 % 4096 = 2*s+b ∧ w / 2^22 = 0xf9000000 / 2^22 := by
  dsimp only
  rw [store_pack r s b high hr hs hb]
  split <;> omega

theorem incoming_fields (i : Nat) (hi : i < 64) :
    let a := (4181721097 : Nat) ||| (i <<< 11)
    let b := (4181722122 : Nat) ||| (i <<< 11)
    a < 2^32 ∧ b < 2^32 ∧
    a % 1024 = 9 ∧ b % 1024 = 10 ∧
    a / 1024 % 4096 = i*2 ∧ b / 1024 % 4096 = i*2+1 ∧
    a / 2^22 = 0xf9400000 / 2^22 ∧ b / 2^22 = 0xf9400000 / 2^22 := by
  dsimp only
  rw [show (4181721097 : Nat) = (0xf9400000 ||| 9) by decide,
      show (4181722122 : Nat) = (0xf9400000 ||| 1034) by decide]
  rw [addressPacking _ 9 i (by decide) (by decide) (by omega),
      addressPacking _ 1034 i (by decide) (by decide) (by omega)]
  omega

#print axioms assigned
#print axioms unchanged
#print axioms outgoing_unchanged
#print axioms declaration_cell
#print axioms frame_address
#print axioms store_fields
#print axioms incoming_fields
end HIAFormals
