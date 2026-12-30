-- Copyright 2026 TrillionniumFoundation
-- SPDX-License-Identifier: Apache-2.0
-- Buffer contents are the original bytes in normal memory.
import Init

namespace HIARange

abbrev Bytes := Nat → UInt8

def update (o : Bytes) (d : Nat) (v : UInt8) : Bytes :=
  fun j => if j = d then v else o j

def region (o src : Bytes) (d s n : Nat) : Bytes :=
  fun j => if d ≤ j ∧ j < d + n then src (s + (j - d)) else o j

theorem valid_range (cap d n : Nat) :
    (d ≤ cap ∧ n ≤ cap - d) ↔ d + n ≤ cap := by
  omega

theorem zero_region (o src : Bytes) (d s : Nat) :
    region o src d s 0 = o := by
  funext j
  simp only [region]
  split <;> first | rfl | omega

theorem read_original (o : Bytes) (d s i : Nat) (h : d ≤ s) :
    region o o d s i (s+i) = o (s+i) := by
  simp only [region]
  split <;> first | rfl | omega

-- A forward copy loads the entire next chunk before writing its first byte.
theorem chunk_original (o : Bytes) (d s i j : Nat) (h : d ≤ s) :
    region o o d s i (s+i+j) = o (s+i+j) := by
  simp only [region]
  split <;> first | rfl | omega

theorem append_chunk (o src : Bytes) (d s i k : Nat) :
    region (region o src d s i) src (d+i) (s+i) k =
    region o src d s (i+k) := by
  funext j
  simp only [region]
  repeat' split
  all_goals first | rfl | omega | (congr 1; omega)

theorem forward_step (o : Bytes) (d s i k : Nat) (h : d ≤ s) :
    let now := region o o d s i
    region now now (d+i) (s+i) k = region o o d s (i+k) := by
  dsimp only
  rw [← append_chunk o o d s i k]
  funext j
  unfold region
  repeat' split
  all_goals first | rfl | omega | (congr 1; omega)

-- The suffix already copied in descending order starts at d+i+1.
theorem backward_step (o : Bytes) (d s i k : Nat) (h : s < d) :
    let now := region o o (d+(i+1)) (s+(i+1)) k
    update now (d+i) (now (s+i)) = region o o (d+i) (s+i) (k+1) := by
  dsimp only
  funext j
  simp only [update, region]
  repeat' split
  all_goals first | rfl | omega | (congr 1; omega)

theorem word_progress (done n : Nat) (ha : done ≤ n) (hb : 8 ≤ n - done) :
    done + 8 ≤ n ∧ n - (done + 8) < n - done := by
  omega

theorem byte_progress (done n : Nat) (ha : done ≤ n) (hb : n - done ≠ 0) :
    done + 1 ≤ n ∧ n - (done + 1) < n - done := by
  omega

-- Descending bytes. The first access is at offset n-1.
def descend (d s : Nat) : Nat → Bytes → Bytes
  | 0, now => now
  | i+1, now => descend d s i (update now (d+i) (now (s+i)))

theorem descend_suffix (o : Bytes) (d s : Nat) (h : s < d) (i k : Nat) :
    descend d s i (region o o (d+i) (s+i) k) = region o o d s (i+k) := by
  induction i generalizing k with
  | zero => simp [descend]
  | succ i ih =>
    rw [descend, backward_step o d s i k h, ih (k+1)]
    rw [show i+1+k = i+(k+1) by omega]

theorem descend_ok (o : Bytes) (d s n : Nat) (h : s < d) :
    descend d s n o = region o o d s n := by
  simpa [zero_region] using descend_suffix o d s h n 0

-- Ascending words then bytes. The byte tail is represented by unit chunks.
def chunks (alias : Bool) (src : Bytes) (d s : Nat) : List Nat → Nat → Bytes → Bytes
  | [], _, now => now
  | k::ks, i, now =>
      let fromBuf := if alias then now else src
      chunks alias src d s ks (i+k) (region now fromBuf (d+i) (s+i) k)

theorem chunks_forward (o : Bytes) (d s : Nat) (h : d ≤ s) (ks : List Nat) (i : Nat) :
    chunks true o d s ks i (region o o d s i) = region o o d s (i+ks.sum) := by
  induction ks generalizing i with
  | nil => simp [chunks]
  | cons k ks ih =>
    simp only [chunks, if_true, List.sum_cons]
    rw [forward_step o d s i k h, ih, Nat.add_assoc]

theorem chunks_disjoint (o src : Bytes) (d s : Nat) (ks : List Nat) (i : Nat) :
    chunks false src d s ks i (region o src d s i) = region o src d s (i+ks.sum) := by
  induction ks generalizing i with
  | nil => simp [chunks]
  | cons k ks ih =>
    simp only [chunks, Bool.false_eq_true, if_false, List.sum_cons]
    rw [append_chunk o src d s i k, ih, Nat.add_assoc]

def schedule (n : Nat) := List.replicate (n/8) 8 ++ List.replicate (n%8) 1

theorem total (n : Nat) : (schedule n).sum = n := by
  have aux (k m : Nat) : (List.replicate m k).sum = m*k := by
    induction m with
    | zero => simp
    | succ m ih => simp [List.replicate_succ, ih, Nat.succ_mul, Nat.add_comm]
  have add (a b : List Nat) : (a ++ b).sum = a.sum + b.sum := by
    induction a with
    | nil => simp
    | cons k ks ih => simp [ih, Nat.add_assoc]
  rw [schedule, add, aux, aux]
  omega

def move (o : Bytes) (d s n : Nat) : Bytes :=
  if d ≤ s then chunks true o d s (schedule n) 0 o else descend d s n o

theorem move_ok (o : Bytes) (d s n : Nat) :
    move o d s n = region o o d s n := by
  unfold move
  split
  · rename_i h
    simpa [zero_region,total] using chunks_forward o d s h (schedule n) 0
  · exact descend_ok o d s n (by omega)

theorem copy_ok (o src : Bytes) (d s n : Nat) :
    chunks false src d s (schedule n) 0 o = region o src d s n := by
  simpa [zero_region,total] using chunks_disjoint o src d s (schedule n) 0

#print axioms move_ok
#print axioms copy_ok

end HIARange
