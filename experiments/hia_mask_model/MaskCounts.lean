import Lean.Elab.Tactic.Omega
set_option autoImplicit false

namespace MaskCounts

abbrev Bytes := List UInt8
abbrev Test := UInt8 → Bool
def hits (q : UInt8) (b : UInt8) := b == q
def starts (b : UInt8) := (b &&& 192) != 128

/-- One predicate bit per lane after the write mask has been applied. -/
def mask (p : Test) (xs : Bytes) : List Bool :=
  List.ofFn (fun i : Fin 64 => if h : i.val < xs.length then p xs[i.val] else false)

theorem padded (p : Test) (xs : Bytes) (fit : xs.length ≤ 64) :
    mask p xs = xs.map p ++ List.replicate (64-xs.length) false := by
  apply List.ext_getElem
  · simp only [mask, List.length_ofFn, List.length_append, List.length_map, List.length_replicate]
    omega
  · intro i left right
    simp only [mask, List.getElem_ofFn]
    by_cases h : i < xs.length
    · have inMap : i < (xs.map p).length := by simpa
      rw [List.getElem_append_left inMap, List.getElem_map]
      simp [h]
    · have after : (xs.map p).length ≤ i := by simp; omega
      rw [List.getElem_append_right after, List.getElem_replicate]
      simp [h]

theorem population (p : Test) (xs : Bytes) (fit : xs.length ≤ 64) :
    (mask p xs).countP id = xs.countP p := by
  rw [padded p xs fit, List.countP_append, List.countP_map, List.countP_replicate]
  simp
  rfl

/-- One POPCNT and ADD per vector. A partial vector consumes its active prefix. -/
def vectors (p : Test) : Nat → Bytes → Nat → Nat
  | 0, _, a => a
  | k+1, xs, a =>
    vectors p k (xs.drop 64) ((a + (mask p (xs.take 64)).countP id) % 4294967296)

theorem pieces (p : Test) (xs : Bytes) (n : Nat) :
    (xs.take n).countP p + (xs.drop n).countP p = xs.countP p := by
  rw [← List.countP_append, List.take_append_drop]

theorem add_fits (p : Test) (xs : Bytes) {a n : Nat} (bound : a + xs.length ≤ 65535) :
    (a + (xs.take n).countP p) % 4294967296 = a + (xs.take n).countP p ∧
    (a + (xs.take n).countP p) + (xs.drop n).length ≤ 65535 := by
  have h : (xs.take n).countP p ≤ (xs.take n).length := List.countP_le_length
  rw [List.length_take] at h
  rw [List.length_drop]
  exact ⟨Nat.mod_eq_of_lt (by omega), by omega⟩

theorem vectors_exact (p : Test) (k : Nat) (xs : Bytes) (a : Nat)
    (extent : xs.length ≤ 64*k) (bound : a + xs.length ≤ 65535) :
    vectors p k xs a = a + xs.countP p := by
  induction k generalizing xs a with
  | zero =>
    have nil := List.length_eq_zero_iff.mp (show xs.length = 0 by omega)
    simp [nil, vectors]
  | succ k ih =>
    obtain ⟨nowrap, room⟩ := add_fits p xs (n := 64) bound
    rw [vectors, population p _ (by rw [List.length_take]; omega), nowrap, ih _ _ (by rw [List.length_drop]; omega) room]
    have h := pieces p xs 64
    omega

/-- The largest available unrolled group, one full vector, or one masked tail. -/
def groups (k n : Nat) := if 64*k ≤ n then k else 1
def width (k n : Nat) := min (64 * groups k n) n

theorem progress {k n : Nat} (pos : 0 < k) (more : 0 < n) :
    0 < width k n ∧ width k n ≤ n ∧ n - width k n < n := by
  unfold width groups
  split <;> omega

theorem stays_small {k n : Nat} (small : n < 64*k) :
    groups k n = 1 ∧ width k n = min 64 n ∧ n - width k n < 64*k := by
  unfold width groups
  split <;> omega

theorem tail_once {k n : Nat} (pos : 0 < k) (tail : n < 64) :
    groups k n = 1 ∧ width k n = n ∧ n - width k n = 0 := by
  unfold width groups
  split <;> omega

def scan (p : Test) (k : Nat) : Nat → Bytes → Nat → Nat
  | 0, _, a => a
  | fuel+1, xs, a =>
    if xs.length = 0 then a else
      let n := width k xs.length
      let next := vectors p (groups k xs.length) (xs.take n) a
      scan p k fuel (xs.drop n) next

/-- Fuel is a mathematical upper bound on loop steps. -/
theorem scan_exact (p : Test) (k fuel : Nat) (xs : Bytes) (a : Nat)
    (pos : 0 < k) (enough : xs.length ≤ fuel) (bound : a + xs.length ≤ 65535) :
    scan p k fuel xs a = a + xs.countP p := by
  induction fuel generalizing xs a with
  | zero =>
    have nil := List.length_eq_zero_iff.mp (show xs.length = 0 by omega)
    simp [nil, scan]
  | succ fuel ih =>
    rw [scan]
    split
    · rename_i empty
      simp [List.length_eq_zero_iff.mp empty]
    · rename_i more
      let n := width k xs.length
      have advances : 0 < n := (progress pos (by omega : 0 < xs.length)).1
      have extent : (xs.take n).length ≤ 64 * groups k xs.length := by
        rw [List.length_take]
        unfold n width
        omega
      have fit : a + (xs.take n).length ≤ 65535 := by rw [List.length_take]; omega
      have room := (add_fits p xs (n := n) bound).2
      dsimp only
      rw [vectors_exact p _ _ _ extent fit]
      rw [ih _ _ (by rw [List.length_drop]; omega) room]
      exact (Nat.add_assoc _ _ _).trans (congrArg (a + ·) (pieces p xs n))

def result (k : Nat) (q : UInt8) (xs : Bytes) : Nat :=
  scan (hits q) k xs.length xs 0 + 65536 * scan starts k xs.length xs 0

theorem result_exact (k : Nat) (q : UInt8) (xs : Bytes) (pos : 0 < k)
    (cap : xs.length ≤ 65535) :
    result k q xs % 65536 = xs.countP (hits q) ∧
    result k q xs / 65536 = xs.countP starts ∧ result k q xs < 4294967296 := by
  unfold result
  rw [scan_exact _ _ _ _ _ pos (by omega) (by omega), scan_exact _ _ _ _ _ pos (by omega) (by omega)]
  have lf : xs.countP (hits q) ≤ xs.length := List.countP_le_length
  have hd : xs.countP starts ≤ xs.length := List.countP_le_length
  omega

example : result 4 0 [0, 128, 191, 192, 255] = 3*65536+1 := by decide
example : result 1 10 [] = 0 := by decide

end MaskCounts
