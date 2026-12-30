import Lean.Elab.Tactic.Omega
import HiaBootValues

set_option autoImplicit false
namespace HiaBoot

/- Offsets below are relative to a successful 44 MiB mapping. Endpoints
   are exclusive. The ordinary single-source route is not live here. -/

theorem layout :
    readRequest = inputLimit + 1 ∧ inputLimit ≤ stateAt ∧
    stateAt + 16 ≤ normalizedAt ∧ normalizedAt + normalSize ≤ normalTemp ∧
    normalTemp + normalWork ≤ machineAt ∧
    machineAt + machineSkip + machineSize ≤ emitTemp ∧
    emitTemp + emitWork ≤ objectAt ∧ objectAt + objectSize ≤ packTemp ∧
    packTemp + packWork ≤ linkAt ∧ linkAt + capacity ≤ imageAt ∧
    imageAt + imageSize ≤ linkTemp ∧ linkTemp + linkWork ≤ arena := by decide

theorem shape :
    fieldBytes = 8 ∧ first = 8 ∧ machineSkip = packHeader ∧
    packSkip = packHeader ∧ objectHeader = 8 ∧ initialBytes = 32 + nameLen ∧
    objectCount = stopCount ∧ stopCount = 13 + 1 ∧
    normalMax ≤ normalSize ∧ machineMax ≤ machineSize ∧ objectMax ≤ objectSize ∧
    imageMax ≤ imageSize := by decide

/-- The read-ahead byte detecting excess input is only live before state initialization. -/
theorem read_ahead {cur n : Nat} (hc : cur ≤ inputLimit)
    (hn : n ≤ readRequest - cur) :
    cur + n ≤ arena ∧ (cur + n ≤ stateAt ∨ cur + n = inputLimit + 1) := by
  change cur ≤ 4194304 at hc
  change n ≤ 4194305 - cur at hn
  change cur + n ≤ 46137344 ∧ (cur + n ≤ 4194304 ∨ cur + n = 4194304 + 1)
  omega

/-- From the three checks performed before advancing to the next length. -/
def SourceGuard (lim cur n : Nat) : Prop :=
  cur ≤ lim ∧ fieldBytes ≤ lim - cur ∧ n ≤ lim - cur - fieldBytes ∧
  n ≤ sourceMax ∧ 0 < n

theorem consume {lim cur n : Nat} (hl : lim ≤ inputLimit) (h : SourceGuard lim cur n) :
    cur + fieldBytes ≤ lim ∧ cur + fieldBytes < cur + fieldBytes + n ∧
    cur + fieldBytes + n ≤ lim ∧ cur + fieldBytes + n ≤ stateAt ∧
    cur < cur + fieldBytes + n := by
  unfold SourceGuard at h
  simp only [inputLimit, fieldBytes, stateAt] at *
  omega

theorem pack_input {len : Nat} (h : len ≤ machineMax) :
    len + packSkip < 2^32 ∧ machineAt + len + packSkip ≤ emitTemp ∧
    machineAt + packHeader = machineAt + machineSkip := by
  refine ⟨?_, ?_, rfl⟩
  all_goals
    simp only [machineAt, machineMax, emitTemp, packSkip] at *
    omega

/-- The untrusted object length is checked before the cumulative comparison. -/
theorem checked_sum {used len : Nat} (a : used ≤ capacity) (b : len ≤ objectMax) :
    used + len + objectHeader < 2^64 ∧
    (used + len + objectHeader) % (2^64) = used + len + objectHeader := by
  have bound : used + len + objectHeader < 2^64 := by
    simp only [capacity, objectMax, objectHeader] at *
    omega
  exact ⟨bound, Nat.mod_eq_of_lt bound⟩

def ObjectGuard (used n : Nat) : Prop :=
  0 < n ∧ n ≤ objectMax ∧ used + n + objectHeader ≤ capacity

theorem append_object {used len : Nat} (h : ObjectGuard used len) :
    objectAt + len ≤ packTemp ∧
    linkAt + used + objectHeader + len ≤ imageAt ∧
    used < used + len + objectHeader ∧ used + len + objectHeader ≤ capacity := by
  unfold ObjectGuard at h
  simp only [objectAt, objectMax, packTemp, linkAt, imageAt, objectHeader, capacity] at *
  omega

theorem pointer {base off len : Nat}
    (hm : base + arena < 2^64) (hr : off + len ≤ arena) :
    base + off + len < 2^64 ∧
    (base + off + len) % (2^64) = base + off + len := by
  have bound : base + off + len < 2^64 := by omega
  exact ⟨bound, Nat.mod_eq_of_lt bound⟩

/-- One execution of the accepted packaging loop, abstracting each kernel by
    its returned byte count. The start object has no source field. -/
inductive Packed (lim : Nat) : Nat → Nat → Nat → Prop where
  | start {n : Nat} (header : first ≤ lim) (h : ObjectGuard initialBytes n) :
      Packed lim 1 first (initialBytes + n + objectHeader)
  | more {k cur used n size : Nat}
      (prev : Packed lim k cur used) (go : k < stopCount)
      (take : SourceGuard lim cur n) (append : ObjectGuard used size) :
      Packed lim (k+1) (cur + fieldBytes + n) (used + size + objectHeader)

theorem packed_invariant {lim k cur used : Nat} (hl : lim ≤ inputLimit)
    (p : Packed lim k cur used) :
    1 ≤ k ∧ k ≤ stopCount ∧ first + 9*(k-1) ≤ cur ∧ cur ≤ lim ∧ cur ≤ inputLimit ∧
    initialBytes + 9*k ≤ used ∧ used ≤ capacity := by
  induction p with
  | start header h =>
    unfold ObjectGuard at h
    simp only [objectHeader, stopCount, first] at *
    omega
  | more prev go take append ih =>
    unfold ObjectGuard at append
    unfold SourceGuard at take
    simp only [objectHeader, fieldBytes] at *
    omega

theorem decreasing {lim k cur used : Nat} (hl : lim ≤ inputLimit)
    (p : Packed lim k cur used) (go : k < stopCount) :
    stopCount - (k+1) < stopCount - k ∧ k + 1 < 2^64 := by
  have hk := packed_invariant hl p
  simp only [stopCount] at *
  omega

/-- The done branch and final cursor equality exclude trailing data and
    allow exactly thirteen source records plus the startup object. -/
theorem finished {lim k cur used : Nat} (hl : lim ≤ inputLimit)
    (p : Packed lim k cur used) (done : ¬ k < stopCount) (allBytes : cur = lim) :
    k = objectCount ∧ k - 1 = 13 ∧ 125 ≤ lim ∧
    linkAt + used ≤ imageAt ∧ 167 ≤ used := by
  have h := packed_invariant hl p
  simp only [first, initialBytes, stopCount, objectCount, linkAt, capacity, imageAt] at *
  omega

theorem output {n : Nat} (lo : imageMin ≤ n) (hi : n ≤ imageMax) :
    imageAt < imageAt + n ∧ imageAt + n ≤ linkTemp ∧ n < 2^32 := by
  simp only [imageMin, imageMax, imageAt, linkTemp] at *
  omega

/-- Abstract the copy into the link request as a half-open range update. -/
def storeRange (old data : Nat → UInt8) (offset n : Nat) (i : Nat) : UInt8 :=
  if offset ≤ i ∧ i < offset + n then data (i-offset) else old i

theorem prefix_preserved (old data : Nat → UInt8) {used len i : Nat}
    (previous : i < linkAt + used) :
    storeRange old data (linkAt + used) (objectHeader + len) i = old i := by
  unfold storeRange
  exact if_neg (by omega)

theorem outside_link_preserved (old data : Nat → UInt8) {used len i : Nat}
    (h : ObjectGuard used len) (outside : i < linkAt ∨ imageAt ≤ i) :
    storeRange old data (linkAt + used) (objectHeader + len) i = old i := by
  have hb := append_object h
  unfold storeRange
  exact if_neg (by omega)

theorem object_payload (old data : Nat → UInt8) {used len j : Nat} (h : j < len) :
    storeRange old data (linkAt + used) (objectHeader + len) (linkAt + used + objectHeader + j)
      = data (objectHeader + j) := by
  unfold storeRange
  rw [if_pos (by omega)]
  congr 1
  omega

theorem normalized_input {lim cur n : Nat} (hl : lim ≤ inputLimit) (h : SourceGuard lim cur n) :
    n ≤ 1048576 ∧ cur + fieldBytes + n ≤ normalizedAt ∧
    lim - (cur + fieldBytes + n) < lim - cur := by
  have hs := consume hl h
  unfold SourceGuard at h
  simp only [sourceMax, stateAt, normalizedAt] at *
  omega

end HiaBoot
