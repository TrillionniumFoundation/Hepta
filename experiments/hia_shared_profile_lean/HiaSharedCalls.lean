import HiaCapabilityCalls
import HiaExtracted
set_option autoImplicit false
namespace HiaShared
open HiaCapabilityRenaming HiaCapabilityBorrow HiaCapabilityCalls

/-- Actual name, root table entry, actual tag and formal tag at one position. -/
structure Arg where
  name : Nat
  root : Nat
  tag : Nat
  formal : Nat

/-- A pair comparison of the active call pass, after signature discovery. -/
abbrev pair (a b : Arg) : Prop :=
  ¬ duplicate a.name b.name a.tag 2 ∧
  ¬ aliasReject a.tag b.tag a.formal b.formal a.root b.root

/-- Newest slot first, then every earlier slot. The duplicate test uses call mode 2. -/
def scan : List Arg → Bool
  | [] => true
  | a :: xs =>
      decide (¬ badType a.tag a.formal) && xs.all (fun b => decide (pair a b)) && scan xs

def accept (xs : List Arg) (expected : Nat) : Bool :=
  decide (¬ arity xs.length expected) && scan xs

theorem scan_iff (xs : List Arg) :
    scan xs = true ↔ (∀ a ∈ xs, ¬ badType a.tag a.formal) ∧ xs.Pairwise pair := by
  induction xs with
  | nil => simp [scan]
  | cons a xs ih =>
    simp only [scan, Bool.and_eq_true, decide_eq_true_iff, List.all_eq_true, ih,
      List.pairwise_cons, List.forall_mem_cons]
    exact ⟨fun h => ⟨⟨h.1.1,h.2.1⟩,h.1.2,h.2.2⟩, fun h => ⟨⟨h.1.1,h.2.1⟩,h.1.2,h.2.2⟩⟩

theorem arity_checked {xs : List Arg} {n : Nat} (ok : accept xs n = true) :
    xs.length = n ∧ n ≤ 16 := by
  simp only [accept, Bool.and_eq_true, decide_eq_true_iff, arity] at ok
  omega

theorem type_preserved {xs : List Arg} {n : Nat} (ok : accept xs n = true)
    (a : Arg) (ha : a ∈ xs) :
    a.tag = a.formal ∨ (a.tag = 7 ∧ a.formal = 6) := by
  have h := ((scan_iff xs).mp (Bool.and_eq_true_iff.mp ok).2).1 a ha
  unfold badType at h
  omega

theorem alias_pair {a b : Arg} (ok : pair a b)
    (left : resource_type a.tag = 1) (right : resource_type b.tag = 1)
    (same : a.root = b.root) :
    a.formal = 6 ∧ b.formal = 6 ∧ a.tag ≤ 7 ∧ b.tag ≤ 7 := by
  have h := ok.2
  unfold aliasReject at h
  omega

/-- Different positions, including two occurrences of the very same actual. -/
theorem same_root {xs : List Arg} {n : Nat} (ok : accept xs n = true)
    {i j : Nat} (hi : i < xs.length) (hj : j < xs.length) (distinct : i ≠ j)
    (left : resource_type xs[i].tag = 1) (right : resource_type xs[j].tag = 1)
    (same : xs[i].root = xs[j].root) :
    xs[i].formal = 6 ∧ xs[j].formal = 6 ∧ xs[i].tag ≤ 7 ∧ xs[j].tag ≤ 7 := by
  have all := List.pairwise_iff_getElem.mp
    ((scan_iff xs).mp (Bool.and_eq_true_iff.mp ok).2).2
  rcases Nat.lt_or_gt_of_ne distinct with h | h
  · exact alias_pair (all i j hi hj h) left right same
  · obtain ⟨x,y,z,w⟩ := alias_pair (all j i hj hi h) right left same.symm
    exact ⟨y,x,w,z⟩

theorem writer_unique {xs : List Arg} {n : Nat} (ok : accept xs n = true)
    {i j : Nat} (hi : i < xs.length) (hj : j < xs.length)
    (write : xs[i].formal = 7) (resource : resource_type xs[j].tag = 1)
    (same : xs[i].root = xs[j].root) :
    xs[i].tag = 7 ∧ i = j := by
  have h := type_preserved ok xs[i] (List.getElem_mem hi)
  have tag : xs[i].tag = 7 := by omega
  refine ⟨tag, ?_⟩
  by_cases eq : i = j
  · exact eq
  have ro := (same_root ok hi hj eq (by rw [tag]; decide) resource same).1
  omega

/-- Read-only formals can share arbitrary mixtures of readbuf and mutbuf. -/
theorem readers_accepted (xs : List Arg) (size : xs.length ≤ 16)
    (views : ∀ a ∈ xs, a.formal = 6 ∧ (a.tag = 6 ∨ a.tag = 7)) :
    accept xs xs.length = true := by
  simp only [accept, Bool.and_eq_true, decide_eq_true_iff, scan_iff, arity]
  refine ⟨by omega, ?_, List.pairwise_iff_getElem.mpr ?_⟩
  · intro a ha
    have h := views a ha
    unfold badType
    omega
  · intro i j hi hj _
    have a := views xs[i] (List.getElem_mem hi)
    have b := views xs[j] (List.getElem_mem hj)
    unfold pair duplicate aliasReject
    omega

theorem repeated_mutable (name root n : Nat) (size : n ≤ 16) :
    accept (List.replicate n ⟨name, root, 7, 6⟩) n = true := by
  let xs := List.replicate n (Arg.mk name root 7 6)
  have len : xs.length = n := List.length_replicate
  have h := readers_accepted xs (by omega) (by
    intro a ha
    obtain ⟨i, hi, rfl⟩ := List.mem_iff_getElem.mp ha
    simp [xs])
  rw [len] at h
  exact h

theorem duplicate_edge (v t : Nat) (ht : resource_type t = 1) :
    duplicate v v t 1 := by
  unfold resource_type at ht
  unfold duplicate
  split at ht <;> omega

/-- Map the existing trusted capability tags 2,3 to HIA's view tags 6,7. -/
def encode (b : ParameterBinding) : Arg :=
  ⟨b.actual.name, b.actual.root, b.actual.kind + 4, b.kind + 4⟩

/-- Check frame obligations separately from the extracted type and alias guards. -/
def live (fr : List Capability) (b : ParameterBinding) : Bool :=
  decide (b.kind = 2 ∨ b.kind = 3) && decide (b.actual ∈ fr) &&
    fr.all (fun c => decide (c.parent ≠ some b.actual.name))

def certify (fr : List Capability) (bs : List ParameterBinding) : Bool :=
  decide (bs.map ParameterBinding.formal).Nodup && bs.all (live fr) &&
    accept (bs.map encode) bs.length

theorem live_spec (fr : List Capability) (b : ParameterBinding) :
    live fr b = true ↔ (b.kind = 2 ∨ b.kind = 3) ∧ b.actual ∈ fr ∧ Childless fr b.actual.name := by
  simp only [live, Bool.and_eq_true, List.all_eq_true, decide_eq_true_iff, Childless, and_assoc]

theorem ready_of_certify (fr : List Capability) (bs : List ParameterBinding)
    (ok : certify fr bs = true) : Ready fr bs := by
  simp only [certify, Bool.and_eq_true, List.all_eq_true, decide_eq_true_iff, live_spec] at ok
  have typed : ∀ b ∈ bs, (b.kind = 2 ∨ b.kind = 3) ∧
      (b.kind = b.actual.kind ∨ b.kind = 2 ∧ b.actual.kind = 3) ∧
      Access fr b.actual (b.kind == 3) := by
    intro b hb
    obtain ⟨bk, member, childless⟩ := ok.1.2 b hb
    have tt := type_preserved ok.2 (encode b) (List.mem_map.mpr ⟨b, hb, rfl⟩)
    simp only [encode] at tt
    refine ⟨bk, by omega, member, ?_, childless⟩
    rcases bk with k | k <;> simp [k] <;> omega
  refine ⟨ok.1.1, typed, ?_⟩
  intro a ha b hb neq root
  have ta := typed a ha
  have tb := typed b hb
  obtain ⟨i, hi, rfl⟩ := List.mem_iff_getElem.mp ha
  obtain ⟨j, hj, rfl⟩ := List.mem_iff_getElem.mp hb
  have diff : i ≠ j := by
    intro eq
    subst j
    exact neq rfl
  have all := same_root ok.2 (i := i) (j := j) (by simpa using hi) (by simpa using hj) diff
  simp only [List.getElem_map, encode, resource_type] at all
  have h := all (by split <;> omega) (by split <;> omega) root
  omega

/-- Completeness on the existing view-only certificate domain. -/
theorem certify_iff (fr : List Capability) (bs : List ParameterBinding) :
    certify fr bs = true ↔ Ready fr bs ∧ bs.length ≤ 16 := by
  constructor
  · intro ok
    have a := arity_checked (Bool.and_eq_true_iff.mp ok).2
    exact ⟨ready_of_certify fr bs ok, a.2⟩
  rintro ⟨ready, count⟩
  simp only [certify, Bool.and_eq_true, List.all_eq_true, decide_eq_true_iff, live_spec,
    accept, scan_iff, arity, List.length_map]
  refine ⟨⟨ready.1, ?_⟩, by omega, ?_, List.pairwise_map.mpr ?_⟩
  · intro b hb
    obtain ⟨kind, _, member, _, childless⟩ := ready.2.1 b hb
    exact ⟨kind, member, childless⟩
  · intro a ha
    obtain ⟨b, hb, rfl⟩ := List.mem_map.mp ha
    have ty := ready.2.1 b hb
    simp only [badType, encode]
    omega
  · have names : bs.Pairwise (fun a b => a.formal ≠ b.formal) :=
      List.pairwise_map.mp ready.1
    apply names.imp_of_mem
    intro a b ha hb ne
    have ax := ready.2.1 a ha
    have bx := ready.2.1 b hb
    have shared := ready.2.2 a ha b hb ne
    simp only [pair, duplicate, aliasReject, encode]
    omega

example : accept [⟨0,1,7,7⟩, ⟨2,1,7,6⟩] 2 = false := by decide
example : accept [⟨2,1,6,6⟩, ⟨0,1,7,7⟩] 2 = false := by decide
example : accept [⟨0,1,7,7⟩, ⟨2,2,7,7⟩] 2 = true := by decide
example : accept [⟨0,1,6,7⟩] 1 = false := by decide
example : accept [⟨0,1,8,8⟩, ⟨2,1,8,8⟩] 2 = false := by decide
example : accept [⟨0,1,7,6⟩, ⟨0,1,7,6⟩] 2 = true := by decide

end HiaShared
