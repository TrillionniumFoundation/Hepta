/- Models of the HIA record and owned-enum profiles. Masks use 64-bit
   operations, as in the emitted frontend. These lemmas do not establish
   a refinement from the parser, code generator, ABI or loader. -/

namespace HiaNominal

def cell (i : Fin 512) : Nat := 1048576 + 256 + 128 * i.val
def member (i : Fin 512) (k : Fin 8) : Nat := cell i + 64 + 8 * k.val

theorem aliases (i j : Fin 512) (k l : Fin 8) :
    1048576 + 256 ≤ cell i ∧ cell i + 64 ≤ member i k ∧
    member i k + 8 ≤ cell i + 128 ∧ cell i + 128 ≤ 1114368 ∧
    (member i k = member j l → i = j ∧ k = l) := by
  unfold member cell
  refine ⟨by omega, by omega, by omega, by omega, ?_⟩
  intro h
  constructor <;> apply Fin.ext <;> omega

theorem fresh_space (cells blocks : Nat) (hc : cells ≤ 512) (hb : blocks ≤ 32) :
    -- A record definition needs at most eight aliases. An enum definition
    -- needs at most a tag and four empty buffer triples. Four decisions per
    -- match can allocate two groups of six names and two comparison names.
    8*cells < 10000 ∧ 13*cells + 4*(6+2+6)*blocks < 10000 ∧
    32768 < 2097152 := by
  omega

abbrev Mask := BitVec 64

theorem insert_take (m b : Mask) (empty : m &&& b = 0) :
    ((m ||| b) &&& b = b) ∧ ((m ||| b) ^^^ b = m) := by
  constructor <;> apply BitVec.eq_of_getLsbD_eq <;> intro i hi
  all_goals
    have h := congrArg (fun x : Mask => x.getLsbD i) empty
    simp only [BitVec.getLsbD_and, BitVec.getLsbD_xor, BitVec.getLsbD_or, BitVec.getLsbD_zero] at h ⊢
    cases hm : m.getLsbD i <;> cases hb : b.getLsbD i <;>
      simp [hm, hb] at h ⊢

theorem take_insert (m b : Mask) (live : m &&& b = b) :
    ((m ^^^ b) &&& b = 0) ∧ ((m ^^^ b) ||| b = m) := by
  constructor <;> apply BitVec.eq_of_getLsbD_eq <;> intro i hi
  all_goals
    have h := congrArg (fun x : Mask => x.getLsbD i) live
    simp only [BitVec.getLsbD_and, BitVec.getLsbD_xor, BitVec.getLsbD_or, BitVec.getLsbD_zero] at h ⊢
    cases hm : m.getLsbD i <;> cases hb : b.getLsbD i <;>
      simp [hm, hb] at h ⊢

theorem other_fields (m b z : Mask) (disjoint : b &&& z = 0) :
    ((m ^^^ b) &&& z = m &&& z) ∧ ((m ||| b) &&& z = m &&& z) := by
  constructor <;> apply BitVec.eq_of_getLsbD_eq <;> intro i hi
  all_goals
    have h := congrArg (fun x : Mask => x.getLsbD i) disjoint
    simp only [BitVec.getLsbD_and, BitVec.getLsbD_xor, BitVec.getLsbD_or, BitVec.getLsbD_zero] at h ⊢
    cases hm : m.getLsbD i <;> cases hb : b.getLsbD i <;> cases hz : z.getLsbD i <;>
      simp [hm, hb, hz] at h ⊢

theorem nonzero_slot : ∀ i : Fin 8, (1 : Mask) <<< i.val ≠ 0 := by decide
theorem separate_slots : ∀ i j : Fin 8, i ≠ j →
    ((1 : Mask) <<< i.val) &&& ((1 : Mask) <<< j.val) = 0 := by decide

-- Follow the successive tag comparisons. The last invalid-tag block traps.
def selectLoop : Nat → Nat → Nat → Option Nat
  | 0, _, _ => none
  | n + 1, start, tag =>
    if tag = start then some start else selectLoop n (start + 1) tag

theorem first_selected (n start tag : Nat) :
    selectLoop n start tag =
      if start ≤ tag ∧ tag < start + n then some tag else none := by
  induction n generalizing start with
  | zero =>
    have hn : ¬ (start ≤ tag ∧ tag < start + 0) := by omega
    rw [selectLoop, if_neg hn]
  | succ n ih =>
    simp only [selectLoop, ih]
    split
    · subst tag
      simp
    · split <;> split <;> first | rfl | omega

def inactive (width selected : Nat) : List Nat :=
  (List.range width).filter (fun i => i != selected)

-- For each admitted arity enumerate the disposition of every owner slot.
-- The selected payload is forwarded once, all others are dropped once.
theorem dispose_once : ∀ width : Fin 5, 2 ≤ width.val →
    ∀ selected slot : Fin 4, selected.val < width.val → slot.val < width.val →
    (inactive width.val selected.val).count slot.val +
      (if slot = selected then 1 else 0) = 1 := by decide

end HiaNominal
