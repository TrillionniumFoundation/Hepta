/- Selected normal buffer operations over physical-identity capabilities and
observed byte heaps. This relation has pre-state guards and concrete updates;
no constructor assumes that its resulting state is safe. The preservation
theorems quantify over arbitrary finite traces of this relation. Separate
finite witnesses relate actual Python observations to these transitions.
-/
import Lean.Elab.Tactic.Omega
import HiaCapabilityCallCfg

namespace HiaObservedResourceHeap
open HiaCapabilityRenaming HiaCapabilityLifecycle HiaCapabilityBorrow

abbrev Heap := Nat → Option (List Nat)

def put (heap : Heap) (root : Nat) (data : Option (List Nat)) : Heap :=
  fun other => if other = root then data else heap other

structure State where
  caps : List Capability
  heap : Heap

theorem state_ext {a b : State} (caps : a.caps = b.caps)
    (heap : ∀ root, a.heap root = b.heap root) : a = b := by
  cases a; cases b
  simp only [State.mk.injEq] at *
  exact ⟨caps, funext heap⟩

def Checkpoint (accepted physical : List Capability) : Prop :=
  ∃ names : Nat → Nat, Injective names ∧ (accepted.map (rename names)).Perm physical

inductive Datum where
  | scalar (value : Nat)
  | resource (identity : Nat)
  deriving DecidableEq

structure ReturnContract where
  resultSlot : Nat
  originSlot : Nat
  mutable : Bool
  deriving DecidableEq

def ReturnedView (caps : List Capability) (parent child : Nat) (mutable : Bool) : Prop :=
  ∃ p ∈ caps, ∃ c ∈ caps, p.name = parent ∧ c.name = child ∧
    c.parent = some parent ∧ c.root = p.root ∧
    (if mutable then p.kind = 3 ∧ c.kind = 3
      else (p.kind = 2 ∨ p.kind = 3) ∧ (c.kind = 2 ∨ c.kind = 3))

def CallReturns (arguments results : List Datum) (caps : List Capability)
    (contracts : List ReturnContract) : Prop :=
  ∀ contract ∈ contracts, ∃ parent child,
    arguments[contract.originSlot]? = some (.resource parent) ∧
    results[contract.resultSlot]? = some (.resource child) ∧
    ReturnedView caps parent child contract.mutable

/- Finite guard decisions are reduced by the kernel. The following lemmas
connect them to the original universal pre-state predicates. -/
def checkFresh (caps : List Capability) (name : Nat) : Bool :=
  caps.all (fun c => decide (c.name ≠ name))

theorem fresh_of_check {caps : List Capability} {name : Nat}
    (checked : checkFresh caps name = true) : Fresh caps name := by
  intro c member
  exact of_decide_eq_true ((List.all_eq_true.mp checked) c member)

def checkFree (caps : List Capability) (name : Nat) : Bool :=
  caps.all (fun c => decide (c.name ≠ name → c.root ≠ name ∧ c.parent ≠ some name))

theorem free_of_check {caps : List Capability} {name : Nat}
    (checked : checkFree caps name = true) : Unreferenced caps name := by
  intro c member
  exact of_decide_eq_true ((List.all_eq_true.mp checked) c member)

def checkAccess (caps : List Capability) (c : Capability) (write : Bool) : Bool :=
  decide (c ∈ caps) && decide (if write then c.kind = 3 else c.kind = 2 ∨ c.kind = 3) &&
    caps.all (fun child => decide (child.parent ≠ some c.name))

theorem access_of_check {caps : List Capability} {c : Capability} {write : Bool}
    (checked : checkAccess caps c write = true) : Access caps c write := by
  simp only [checkAccess, Bool.and_eq_true] at checked
  refine ⟨of_decide_eq_true checked.1.1, of_decide_eq_true checked.1.2, ?_⟩
  intro child member
  exact of_decide_eq_true ((List.all_eq_true.mp checked.2) child member)

def DataOK (data : List Nat) : Prop := ∀ byte ∈ data, byte < 256
def BytesOK (heap : Heap) : Prop := ∀ root data, heap root = some data → DataOK data
def Backed (state : State) : Prop :=
  ∀ c ∈ state.caps, ∃ data, state.heap c.root = some data
def Owned (state : State) : Prop :=
  ∀ root data, state.heap root = some data →
    ∃ c ∈ state.caps, c.name = root ∧ c.kind = 0
def Safe (state : State) : Prop :=
  HiaCapabilityCallCfg.Safe state.caps ∧ Backed state ∧ Owned state ∧ BytesOK state.heap

inductive Action where
  | stutter
  | allocate (name size : Nat)
  | borrowRead (source name : Nat)
  | borrowMut (source name : Nat)
  | endLoan (name : Nat)
  | dropOwner (name : Nat)
  | readByte (name index value : Nat)
  | writeByte (name index value : Nat)
  deriving DecidableEq

inductive Step : State → Action → State → Prop where
  | stutter {s} : Step s .stutter s
  | allocate {s name size} : Fresh s.caps name → s.heap name = none →
      Step s (.allocate name size)
        ⟨owner name 0 :: s.caps, put s.heap name (some (List.replicate size 0))⟩
  | borrowRead {s c name} : c ∈ s.caps → Fresh s.caps name →
      (c.kind = 0 ∨ c.kind = 2 ∨ c.kind = 3) → BorrowGuard s.caps c 2 →
      Step s (.borrowRead c.name name) ⟨loan c name 2 :: s.caps, s.heap⟩
  | borrowMut {s c name} : c ∈ s.caps → Fresh s.caps name →
      (c.kind = 0 ∨ c.kind = 3) → BorrowGuard s.caps c 3 →
      Step s (.borrowMut c.name name) ⟨loan c name 3 :: s.caps, s.heap⟩
  | endLoan {s c} : c ∈ s.caps → c.external = false →
      (c.kind = 2 ∨ c.kind = 3) → Unreferenced s.caps c.name →
      Step s (.endLoan c.name) ⟨erase c.name s.caps, s.heap⟩
  | dropOwner {s c} : c ∈ s.caps → c.external = false → c.kind = 0 →
      c.root = c.name → c.parent = none → Unreferenced s.caps c.name →
      Step s (.dropOwner c.name) ⟨erase c.name s.caps, put s.heap c.name none⟩
  | readByte {s c data index value} : Access s.caps c false →
      s.heap c.root = some data → data[index]? = some value →
      Step s (.readByte c.name index value) s
  | writeByte {s c data index value} : Access s.caps c true →
      s.heap c.root = some data → index < data.length → value < 256 →
      Step s (.writeByte c.name index value) ⟨s.caps, put s.heap c.root (some (data.set index value))⟩

theorem step_target {before middle after : State} {action : Action}
    (step : Step before action middle) (target : middle = after) : Step before action after := by
  cases target
  exact step

theorem step_resource_trace {before after : State} {action : Action}
    (step : Step before action after) : HiaCapabilityBorrow.Trace before.caps after.caps := by
  cases step with
  | stutter => exact .refl _
  | allocate fresh absent => exact .instruction (.refl _) (.allocate fresh (Or.inl rfl))
  | borrowRead member fresh kind guard => exact .instruction (.refl _) (.borrowRead member fresh kind guard)
  | borrowMut member fresh kind guard => exact .instruction (.refl _) (.borrowMut member fresh kind guard)
  | endLoan member localCap kind free => exact .instruction (.refl _) (.endLoan member localCap kind free)
  | dropOwner member localCap kind root parent free =>
      exact .instruction (.refl _) (.dropOwner member localCap (Or.inl kind) root parent free)
  | readByte access backing value => exact .instruction (.refl _) (.access access)
  | writeByte access backing bounds value => exact .instruction (.refl _) (.access access)

theorem data_set_ok {data : List Nat} {index value : Nat}
    (valid : DataOK data) (byte : value < 256) : DataOK (data.set index value) := by
  induction data generalizing index with
  | nil => simp [DataOK]
  | cons head tail ih =>
      have tailValid : DataOK tail := fun b member => valid b (List.mem_cons_of_mem head member)
      cases index with
      | zero =>
          intro b member
          simp only [List.set, List.mem_cons] at member
          rcases member with rfl | member
          · exact byte
          · exact tailValid b member
      | succ index =>
          intro b member
          simp only [List.set, List.mem_cons] at member
          rcases member with rfl | member
          · exact valid b (by simp)
          · exact ih tailValid b member

theorem put_bytes_ok {heap : Heap} {root : Nat} {data : Option (List Nat)}
    (valid : BytesOK heap) (newData : ∀ bytes, data = some bytes → DataOK bytes) :
    BytesOK (put heap root data) := by
  intro other bytes present
  by_cases same : other = root
  · exact newData bytes (by simpa [put, same] using present)
  · exact valid other bytes (by simpa [put, same] using present)

theorem borrow_backed {s : State} {c : Capability} {name kind : Nat}
    (backed : Backed s) (member : c ∈ s.caps) : Backed ⟨loan c name kind :: s.caps, s.heap⟩ := by
  intro other present
  rcases List.mem_cons.mp present with rfl | present
  · exact backed c member
  · exact backed other present

theorem borrow_owned {s : State} {c : Capability} {name kind : Nat}
    (owned : Owned s) : Owned ⟨loan c name kind :: s.caps, s.heap⟩ := by
  intro root data present
  obtain ⟨owner, member, name, kind⟩ := owned root data present
  exact ⟨owner, List.mem_cons_of_mem _ member, name, kind⟩

theorem end_backed {s : State} {name : Nat} (backed : Backed s) :
    Backed ⟨erase name s.caps, s.heap⟩ := by
  intro c member
  exact backed c ((erased_member _ _ _).mp member).1

theorem end_owned {s : State} {c : Capability} (unique : Unique s.caps)
    (owned : Owned s) (member : c ∈ s.caps) (kind : c.kind = 2 ∨ c.kind = 3) :
    Owned ⟨erase c.name s.caps, s.heap⟩ := by
  intro root data present
  obtain ⟨owner, ownMember, name, ownKind⟩ := owned root data present
  have different : owner.name ≠ c.name := by
    intro same
    have equal := unique_same_name s.caps unique owner c ownMember member same
    rw [equal] at ownKind
    omega
  exact ⟨owner, (erased_member _ _ _).mpr ⟨ownMember, different⟩, name, ownKind⟩

theorem allocate_backed {s : State} {name size : Nat} (backed : Backed s) :
    Backed ⟨owner name 0 :: s.caps, put s.heap name (some (List.replicate size 0))⟩ := by
  intro c member
  rcases List.mem_cons.mp member with rfl | member
  · exact ⟨List.replicate size 0, by simp [put, owner]⟩
  · by_cases same : c.root = name
    · exact ⟨List.replicate size 0, by simp [put, same]⟩
    · obtain ⟨data, present⟩ := backed c member
      exact ⟨data, by simpa [put, same] using present⟩

theorem allocate_owned {s : State} {name size : Nat} (owned : Owned s) :
    Owned ⟨owner name 0 :: s.caps, put s.heap name (some (List.replicate size 0))⟩ := by
  intro root data present
  by_cases same : root = name
  · exact ⟨owner name 0, by simp, by simpa [owner] using same.symm, rfl⟩
  · obtain ⟨c, member, name, kind⟩ := owned root data (by simpa [put, same] using present)
    exact ⟨c, List.mem_cons_of_mem _ member, name, kind⟩

theorem drop_backed {s : State} {name : Nat} (backed : Backed s)
    (free : Unreferenced s.caps name) : Backed ⟨erase name s.caps, put s.heap name none⟩ := by
  intro c member
  obtain ⟨old, different⟩ := (erased_member _ _ _).mp member
  obtain ⟨data, present⟩ := backed c old
  have rootDifferent := (free c old different).1
  exact ⟨data, by simpa [put, rootDifferent] using present⟩

theorem drop_owned {s : State} {name : Nat} (owned : Owned s) :
    Owned ⟨erase name s.caps, put s.heap name none⟩ := by
  intro root data present
  have different : root ≠ name := by intro same; simp [put, same] at present
  obtain ⟨c, member, named, kind⟩ := owned root data (by simpa [put, different] using present)
  exact ⟨c, (erased_member _ _ _).mpr ⟨member, by simpa [named] using different⟩, named, kind⟩

theorem write_backed {s : State} {root : Nat} {data : List Nat} (backed : Backed s) :
    Backed ⟨s.caps, put s.heap root (some data)⟩ := by
  intro c member
  by_cases same : c.root = root
  · exact ⟨data, by simp [put, same]⟩
  · obtain ⟨old, present⟩ := backed c member
    exact ⟨old, by simpa [put, same] using present⟩

theorem write_owned {s : State} {root : Nat} {old data : List Nat} (owned : Owned s)
    (backing : s.heap root = some old) : Owned ⟨s.caps, put s.heap root (some data)⟩ := by
  intro other bytes present
  by_cases same : other = root
  · simpa [same] using owned root old backing
  · exact owned other bytes (by simpa [put, same] using present)

theorem step_safe {before after : State} {action : Action}
    (step : Step before action after) (safe : Safe before) : Safe after := by
  have resource := HiaCapabilityCallCfg.trace_safe (step_resource_trace step) safe.1
  have unique := safe.1.2.1
  refine ⟨resource, ?_⟩
  obtain ⟨_, backed, owned, bytes⟩ := safe
  cases step with
  | stutter => exact ⟨backed, owned, bytes⟩
  | allocate fresh absent =>
      refine ⟨allocate_backed backed, allocate_owned owned, put_bytes_ok bytes ?_⟩
      intro data equal
      cases equal
      intro byte member
      obtain ⟨_, rfl⟩ := List.mem_replicate.mp member
      decide
  | borrowRead member fresh kind guard => exact ⟨borrow_backed backed member, borrow_owned owned, bytes⟩
  | borrowMut member fresh kind guard => exact ⟨borrow_backed backed member, borrow_owned owned, bytes⟩
  | endLoan member localCap kind free => exact ⟨end_backed backed, end_owned unique owned member kind, bytes⟩
  | dropOwner member localCap kind root parent free =>
      exact ⟨drop_backed backed free, drop_owned owned, put_bytes_ok bytes (by simp)⟩
  | readByte access backing value => exact ⟨backed, owned, bytes⟩
  | writeByte access backing bounds value =>
      refine ⟨write_backed backed, write_owned owned backing, put_bytes_ok bytes ?_⟩
      intro data equal
      cases equal
      exact data_set_ok (bytes _ _ backing) value

inductive Walk : State → List Action → State → Prop where
  | refl (s) : Walk s [] s
  | next {first middle last actions action} : Walk first actions middle → Step middle action last →
      Walk first (actions ++ [action]) last

theorem walk_safe {before after : State} {actions : List Action}
    (walk : Walk before actions after) (safe : Safe before) : Safe after := by
  induction walk with
  | refl => exact safe
  | next prior step ih => exact step_safe step ih

theorem walk_resource_trace {before after : State} {actions : List Action}
    (walk : Walk before actions after) : HiaCapabilityBorrow.Trace before.caps after.caps := by
  induction walk with
  | refl => exact .refl _
  | next prior step ih => exact HiaCapabilityCallCfg.trace_append ih (step_resource_trace step)

theorem read_byte_bound {s : State} {c : Capability} {data : List Nat} {index value : Nat}
    (safe : Safe s) (backing : s.heap c.root = some data) (read : data[index]? = some value) : value < 256 :=
  safe.2.2.2 _ _ backing value (List.mem_of_getElem? read)

theorem write_preserves_extents {s : State} {root index value : Nat} {data : List Nat}
    (backing : s.heap root = some data) :
    ∀ other, ((put s.heap root (some (data.set index value))) other).map List.length =
      (s.heap other).map List.length := by
  intro other
  by_cases same : other = root
  · simp [put, same, backing]
  · simp [put, same]

def empty : State := ⟨[], fun _ => none⟩

theorem empty_safe : Safe empty := by
  simp [Safe, empty, HiaCapabilityCallCfg.Safe, Closed, Unique, Compatible, Backed, Owned, BytesOK]

end HiaObservedResourceHeap
