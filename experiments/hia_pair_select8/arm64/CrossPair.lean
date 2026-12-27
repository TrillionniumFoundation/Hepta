import PairSelect8
import PairSelect12

/-!
Two independently decoded machine languages. Compare their complete return
registers at their respective RETs. The state outside the inputs may vary.
-/
namespace CrossPair
open PairSelect12

def intel : Relation → PairSelect8.Relation
  | .eq => .eq
  | .ne => .ne
  | .lt => .lt
  | .le => .le
  | .gt => .gt
  | .ge => .ge

def armResult (r : Relation) (d : Bool) (s : State) : Option Nat :=
  (beforeRet (image r d) s).map fun final => final.x0.toNat

def intelResult (r : Relation) (d : Bool) (s : PairSelect8.State) : Option Nat :=
  PairSelect8.run (PairSelect8.image (intel r) d) s

theorem arm_value (r : Relation) (d : Bool) (s : State) :
    armResult r d s = some (source r d s.x0 s.x1) := by
  unfold armResult beforeRet
  rw [(literal_layout r d).2]
  exact congrArg some (trace_value r d s)

theorem intel_value (r : Relation) (d : Bool) (s : PairSelect8.State) :
    intelResult r d s = some (source r d s.rdi s.rsi) := by
  unfold intelResult
  rw [(PairSelect8.all_inputs (intel r) d s).2.2.1]
  cases r <;> rfl

theorem same_descriptor (r : Relation) (d : Bool) (a : State) (b : PairSelect8.State)
    (hx : u32 a.x0 = u32 b.rdi) (hy : u32 a.x1 = u32 b.rsi) :
    armResult r d a = intelResult r d b := by
  rw [arm_value, intel_value]
  simp only [source, hx, hy]

/-- The return on equal low words is fixed. Two unequal orders determine
the entire function on all pairs of u32 inputs. -/
def picksX (r : Relation) (d : Bool) (a b : Nat) : Bool :=
  compareSource r a b != d

def signature (r : Relation) (d : Bool) : Bool × Bool :=
  (picksX r d 0 1, picksX r d 1 0)

theorem choose (r : Relation) (d : Bool) (x y : X) :
    source r d x y = if picksX r d (u32 x) (u32 y) then u32 x else u32 y := by
  unfold source picksX
  cases d <;> cases compareSource r (u32 x) (u32 y) <;> rfl

theorem less (r : Relation) (d : Bool) (x y : Nat) (h : x < y) :
    picksX r d x y = (signature r d).1 := by
  have c : compareSource r x y = compareSource r 0 1 := by
    rw [Bool.eq_iff_iff]
    cases r <;> simp [compareSource] <;> omega
  simp only [signature, picksX, c]

theorem greater (r : Relation) (d : Bool) (x y : Nat) (h : x > y) :
    picksX r d x y = (signature r d).2 := by
  have c : compareSource r x y = compareSource r 1 0 := by
    rw [Bool.eq_iff_iff]
    cases r <;> simp [compareSource] <;> omega
  simp only [signature, picksX, c]

theorem signatures_suffice (r q : Relation) (d e : Bool)
    (h : signature r d = signature q e) (x y : X) :
    source r d x y = source q e x y := by
  rw [choose, choose]
  rcases Nat.lt_trichotomy (u32 x) (u32 y) with lt | eq | gt
  · rw [less _ _ _ _ lt, less q e _ _ lt, h]
  · simp only [eq, ite_self]
  · rw [greater _ _ _ _ gt, greater q e _ _ gt, h]

def equivalent (r q : Relation) (d e : Bool) : Prop :=
  ∀ (a : State) (b : PairSelect8.State),
    u32 a.x0 = u32 b.rdi → u32 a.x1 = u32 b.rsi → armResult r d a = intelResult q e b

def armSeed (x y : X) : State :=
  ⟨x, y, fun _ => 0, 0, 0, ⟨false, false, false, false⟩, fun _ => 0, fun _ => 0⟩

def intelSeed (x y : X) : PairSelect8.State :=
  ⟨0, x, y, ⟨false, false⟩⟩

theorem probe (r q : Relation) (d e : Bool) (x y : X) (ne : u32 x ≠ u32 y)
    (h : armResult r d (armSeed x y) = intelResult q e (intelSeed x y)) :
    picksX r d (u32 x) (u32 y) = picksX q e (u32 x) (u32 y) := by
  rw [arm_value, intel_value, Option.some.injEq] at h
  change source r d x y = source q e x y at h
  rw [choose, choose] at h
  cases a : picksX r d (u32 x) (u32 y) <;>
    cases b : picksX q e (u32 x) (u32 y) <;> simp [a, b, ne, Ne.symm ne] at h ⊢

theorem classification (r q : Relation) (d e : Bool) :
    equivalent r q d e ↔ signature r d = signature q e := by
  constructor
  · intro same
    exact Prod.ext
      (probe r q d e 0 1 (by decide) (same (armSeed 0 1) (intelSeed 0 1) rfl rfl))
      (probe r q d e 1 0 (by decide) (same (armSeed 1 0) (intelSeed 1 0) rfl rfl))
  · intro eq a b hx hy
    rw [arm_value, signatures_suffice r q d e eq, ← arm_value]
    exact same_descriptor q e a b hx hy

end CrossPair

#print axioms CrossPair.same_descriptor
#print axioms CrossPair.classification
