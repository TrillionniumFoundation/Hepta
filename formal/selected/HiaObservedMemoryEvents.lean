import HiaObservedResourceHeap
import HiaCountedControlBindings

/- Selected memory instructions couple scalar slots and physical actions.
   None in ResourceEnv means no resource binding, never physical identity 0.
   Finite source/event extraction is still outside a general VM refinement. -/
namespace HiaObservedMemoryEvents

abbrev ResourceEnv := Nat → Option Nat

def resourceTable : List (Option Nat) → ResourceEnv
  | [], _ => none
  | value :: _, 0 => value
  | _ :: rest, index + 1 => resourceTable rest index

theorem resource_table_append_none (values : List (Option Nat)) :
    resourceTable (values ++ [none]) = resourceTable values := by
  induction values with
  | nil => funext index; cases index <;> rfl
  | cons value values ih =>
      funext index
      cases index with
      | zero => rfl
      | succ index => exact congrFun ih index

inductive ByteOp where
  | load (view index destination : Nat)
  | store (view index value : Nat)
  deriving DecidableEq

def scalarOp : ByteOp → HiaCountedControlBindings.Op
  | .load _ _ destination => .other [destination]
  | .store _ _ _ => .other []

structure State where
  scalar : HiaCountedControlBindings.Env
  resources : ResourceEnv
  physical : HiaObservedResourceHeap.State

def action (op : ByteOp) (before after : State) : Option HiaObservedResourceHeap.Action :=
  match op with
  | .load view index destination =>
      (before.resources view).map (fun name =>
        .readByte name (before.scalar index) (after.scalar destination))
  | .store view index value =>
      (before.resources view).map (fun name =>
        .writeByte name (before.scalar index) (before.scalar value))

inductive Step (modulus : Nat) : ByteOp → State → State → Prop where
  | load {before after view index destination name} :
      before.resources view = some name → after.resources = before.resources →
      HiaCountedControlBindings.OpRun modulus (.other [destination]) before.scalar after.scalar →
      HiaObservedResourceHeap.Step before.physical
        (.readByte name (before.scalar index) (after.scalar destination)) after.physical →
      Step modulus (.load view index destination) before after
  | store {before after view index value name} :
      before.resources view = some name → after.resources = before.resources →
      HiaCountedControlBindings.OpRun modulus (.other []) before.scalar after.scalar →
      HiaObservedResourceHeap.Step before.physical
        (.writeByte name (before.scalar index) (before.scalar value)) after.physical →
      Step modulus (.store view index value) before after

theorem step_scalar {modulus op before after} (step : Step modulus op before after) :
    HiaCountedControlBindings.OpRun modulus (scalarOp op) before.scalar after.scalar := by
  cases step with
  | load binding resources scalar physical => exact scalar
  | store binding resources scalar physical => exact scalar

theorem step_resources {modulus op before after} (step : Step modulus op before after) :
    after.resources = before.resources := by
  cases step with
  | load binding resources scalar physical => exact resources
  | store binding resources scalar physical => exact resources

theorem step_physical {modulus op before after} (step : Step modulus op before after) :
    ∃ selected, action op before after = some selected ∧
      HiaObservedResourceHeap.Step before.physical selected after.physical := by
  cases step with
  | load binding resources scalar physical =>
      exact ⟨_, by simp [action, binding], physical⟩
  | store binding resources scalar physical =>
      exact ⟨_, by simp [action, binding], physical⟩

theorem step_safe {modulus op before after} (step : Step modulus op before after)
    (safe : HiaObservedResourceHeap.Safe before.physical) :
    HiaObservedResourceHeap.Safe after.physical := by
  obtain ⟨_, _, physical⟩ := step_physical step
  exact HiaObservedResourceHeap.step_safe physical safe

theorem physical_read_value_bound {before after name index value}
    (step : HiaObservedResourceHeap.Step before (.readByte name index value) after)
    (safe : HiaObservedResourceHeap.Safe before) : value < 256 := by
  cases step with
  | readByte access backing value =>
      exact HiaObservedResourceHeap.read_byte_bound safe backing value

theorem physical_read_preserves {before after name index value}
    (step : HiaObservedResourceHeap.Step before (.readByte name index value) after) : after = before := by
  cases step
  rfl

theorem physical_store_value_bound {before after name index value}
    (step : HiaObservedResourceHeap.Step before (.writeByte name index value) after) : value < 256 := by
  cases step with
  | writeByte access backing bounds byte => exact byte

theorem physical_store_preserves_extents {before after name index value}
    (step : HiaObservedResourceHeap.Step before (.writeByte name index value) after) :
    ∀ root, (after.heap root).map List.length = (before.heap root).map List.length := by
  cases step with
  | writeByte access backing bounds byte => exact HiaObservedResourceHeap.write_preserves_extents backing

theorem load_value_bound {modulus before after view index destination}
    (step : Step modulus (.load view index destination) before after)
    (safe : HiaObservedResourceHeap.Safe before.physical) : after.scalar destination < 256 := by
  cases step with
  | load binding resources scalar physical =>
      exact physical_read_value_bound physical safe

theorem load_preserves_physical {modulus before after view index destination}
    (step : Step modulus (.load view index destination) before after) :
    after.physical = before.physical := by
  cases step with
  | load binding resources scalar physical => exact physical_read_preserves physical

theorem store_value_bound {modulus before after view index value}
    (step : Step modulus (.store view index value) before after) : before.scalar value < 256 := by
  cases step with
  | store binding resources scalar physical => exact physical_store_value_bound physical

theorem store_preserves_extents {modulus before after view index value}
    (step : Step modulus (.store view index value) before after) :
    ∀ root, (after.physical.heap root).map List.length =
      (before.physical.heap root).map List.length := by
  cases step with
  | store binding resources scalar physical => exact physical_store_preserves_extents physical

inductive EventRole where
  | entry
  | primitive (block position : Nat) (memory : Option ByteOp)
  | call (block position : Nat)
  | control (block : Nat)
  | returned (block arity : Nat)
  deriving DecidableEq

structure Event where
  frame : Nat
  role : EventRole
  deriving DecidableEq

inductive Phase where
  | primitive
  | returnedLoan (slot : Nat)
  deriving DecidableEq

structure Anchor where
  event : Nat
  frame : Nat
  phase : Phase
  deriving DecidableEq

def fits (events : List Event) (anchor : Anchor) : Bool :=
  match events[anchor.event]? with
  | none => false
  | some event => decide (event.frame = anchor.frame) &&
      match event.role, anchor.phase with
      | .primitive _ _ _, .primitive => true
      | .returned _ arity, .returnedLoan slot => decide (slot < arity)
      | _, _ => false

theorem fits_from_lookup {events : List Event} {index frame : Nat} {role : EventRole} {phase : Phase}
    (found : events[index]? = some ⟨frame, role⟩)
    (single : fits [⟨frame, role⟩] ⟨0, frame, phase⟩ = true) :
    fits events ⟨index, frame, phase⟩ = true := by
  unfold fits
  rw [found]
  exact single

def memoryEventsFrom (offset : Nat) (events : List Event) : List Nat :=
  (events.zipIdx offset).filterMap (fun (event, index) =>
    match event.role with
    | .primitive _ _ (some _) => some index
    | _ => none)

def memoryEvents (events : List Event) : List Nat := memoryEventsFrom 0 events

def primitiveEventsFrom (offset : Nat) (events : List Event) : List Nat :=
  (events.zipIdx offset).filterMap (fun (event, index) =>
    match event.role with
    | .primitive _ _ _ => some index
    | _ => none)

def primitiveEvents (events : List Event) : List Nat := primitiveEventsFrom 0 events

def primitiveAnchors (anchors : List Anchor) : List Nat :=
  anchors.filterMap (fun anchor =>
    match anchor.phase with
    | .primitive => some anchor.event
    | .returnedLoan _ => none)

/- Checked composition keeps long original event lists within the original
   kernel/elaborator limits. No event is omitted and no limit is increased. -/
theorem append_equal {α : Type} {leftBefore leftAfter rightBefore rightAfter : List α}
    (first : leftBefore = leftAfter) (second : rightBefore = rightAfter) :
    leftBefore ++ rightBefore = leftAfter ++ rightAfter := by
  rw [first, second]

theorem memory_events_append {before after : List Event} {offset count : Nat}
    (length : before.length = count) :
    memoryEventsFrom offset (before ++ after) =
      memoryEventsFrom offset before ++ memoryEventsFrom (offset + count) after := by
  simp only [memoryEventsFrom, List.zipIdx_append, List.filterMap_append, length]

theorem primitive_events_append {before after : List Event} {offset count : Nat}
    (length : before.length = count) :
    primitiveEventsFrom offset (before ++ after) =
      primitiveEventsFrom offset before ++ primitiveEventsFrom (offset + count) after := by
  simp only [primitiveEventsFrom, List.zipIdx_append, List.filterMap_append, length]

theorem primitive_anchors_append (before after : List Anchor) :
    primitiveAnchors (before ++ after) = primitiveAnchors before ++ primitiveAnchors after := by
  simp only [primitiveAnchors, List.filterMap_append]

def TraceAligned (events : List Event) (anchors : List Anchor)
    (actions : List HiaObservedResourceHeap.Action) : Prop :=
  anchors.length = actions.length ∧ (∀ anchor ∈ anchors, fits events anchor = true) ∧
    primitiveAnchors anchors = primitiveEvents events

theorem trace_aligned_of_check {events anchors actions}
    (lengths : anchors.length = actions.length)
    (checked : anchors.all (fits events) = true)
    (coverage : primitiveAnchors anchors = primitiveEvents events) : TraceAligned events anchors actions :=
  ⟨lengths, List.all_eq_true.mp checked, coverage⟩

/- The action-index equation cannot pass with two missing values: Step itself
   proves that the source resource resolves to an actual physical identity. -/
structure Coupled (modulus : Nat) (events : List Event) (anchors : List Anchor)
    (actions : List HiaObservedResourceHeap.Action)
    (event effect frame block position : Nat) (op : ByteOp) (before after : State) : Prop where
  source : events[event]? = some ⟨frame, .primitive block position (some op)⟩
  effect_site : anchors[effect]? = some ⟨event, frame, .primitive⟩
  operands : actions[effect]? = action op before after
  step : Step modulus op before after

theorem coupled_physical {modulus events anchors actions event effect frame block position op before after}
    (coupled : Coupled modulus events anchors actions event effect frame block position op before after) :
    ∃ selected, actions[effect]? = some selected ∧
      HiaObservedResourceHeap.Step before.physical selected after.physical := by
  obtain ⟨selected, evaluated, physical⟩ := step_physical coupled.step
  exact ⟨selected, coupled.operands.trans evaluated, physical⟩

theorem lookup_in_range {α : Type} {values : List α} {index : Nat} {value : α}
    (found : values[index]? = some value) : index < values.length := by
  induction values generalizing index with
  | nil => simp at found
  | cons first rest ih =>
      cases index with
      | zero => simp
      | succ index => exact Nat.succ_lt_succ (ih found)

theorem length_append_of_eq {α : Type} {before after : List α} {left right : Nat}
    (first : before.length = left) (second : after.length = right) :
    (before ++ after).length = left + right := by
  rw [List.length_append, first, second]

theorem lookup_append_left_of_some {α : Type} {before after : List α} {index : Nat} {value : α}
    (found : before[index]? = some value) : (before ++ after)[index]? = some value :=
  (List.getElem?_append_left (lookup_in_range found)).trans found

theorem lookup_append_right_of_length {α : Type} {before after : List α}
    {count index : Nat} {value : α} (length : before.length = count)
    (found : after[index]? = some value) : (before ++ after)[count + index]? = some value := by
  rw [List.getElem?_append_right (by rw [length]; exact Nat.le_add_right count index),
      length, Nat.add_sub_cancel_left]
  exact found

theorem all_cons_of_true {α : Type} {predicate : α → Bool} {first : α} {rest : List α}
    (head : predicate first = true) (tail : rest.all predicate = true) :
    (first :: rest).all predicate = true := by
  rw [List.all_cons, head, tail]
  rfl

theorem all_append_of_true {α : Type} {predicate : α → Bool} {before after : List α}
    (first : before.all predicate = true) (second : after.all predicate = true) :
    (before ++ after).all predicate = true := by
  rw [List.all_append, first, second]
  rfl

/- Bounded chunk checks are lifted to the original full event list. The
    lower bound prevents truncated Nat subtraction from selecting another event. -/
def fitsChunk (offset : Nat) (events : List Event) (anchor : Anchor) : Bool :=
  decide (offset ≤ anchor.event) &&
    fits events ⟨anchor.event - offset, anchor.frame, anchor.phase⟩

theorem fits_chunk_before_offset {offset : Nat} {events : List Event} {anchor : Anchor}
    (before : anchor.event < offset) : fitsChunk offset events anchor = false := by
  simp [fitsChunk, Nat.not_le_of_gt before]

theorem fits_chunk_after_end {offset : Nat} {events : List Event} {anchor : Anchor}
    (after : offset + events.length ≤ anchor.event) : fitsChunk offset events anchor = false := by
  have bound : events.length ≤ anchor.event - offset := by omega
  simp [fitsChunk, fits, List.getElem?_eq_none bound]

theorem fits_append_left {before after : List Event} {anchor : Anchor}
    (checked : fits before anchor = true) :
    fits (before ++ after) anchor = true := by
  cases found : before[anchor.event]? with
  | none => simp [fits, found] at checked
  | some event =>
    have lifted : (before ++ after)[anchor.event]? = some event :=
      lookup_append_left_of_some found
    simpa only [fits, found, lifted] using checked

theorem fits_from_chunk {before events : List Event} {offset : Nat} {anchor : Anchor}
    (length : before.length = offset)
    (checked : fitsChunk offset events anchor = true) :
    fits (before ++ events) anchor = true := by
  obtain ⟨bounded, localFit⟩ := Bool.and_eq_true_iff.mp checked
  have lower : offset ≤ anchor.event := of_decide_eq_true bounded
  cases found : events[anchor.event - offset]? with
  | none => simp [fits, found] at localFit
  | some event =>
    have lifted := lookup_append_right_of_length length found
    have position : offset + (anchor.event - offset) = anchor.event :=
      Nat.add_sub_of_le lower
    rw [position] at lifted
    simpa only [fits, found, lifted] using localFit

theorem all_fits_append_left {before after : List Event} {anchors : List Anchor}
    (checked : anchors.all (fits before) = true) :
    anchors.all (fits (before ++ after)) = true :=
  List.all_eq_true.mpr (fun _ member =>
    fits_append_left (List.all_eq_true.mp checked _ member))

theorem all_fits_from_chunk {before events : List Event} {offset : Nat} {anchors : List Anchor}
    (length : before.length = offset)
    (checked : anchors.all (fitsChunk offset events) = true) :
    anchors.all (fits (before ++ events)) = true :=
  List.all_eq_true.mpr (fun _ member =>
    fits_from_chunk length (List.all_eq_true.mp checked _ member))

theorem coupled_in_range {modulus events anchors actions event effect frame block position op before after}
    (coupled : Coupled modulus events anchors actions event effect frame block position op before after) :
    event < events.length ∧ effect < anchors.length ∧ effect < actions.length := by
  obtain ⟨selected, listed, physical⟩ := coupled_physical coupled
  exact ⟨lookup_in_range coupled.source, lookup_in_range coupled.effect_site, lookup_in_range listed⟩

structure Occurrence where
  event : Nat
  effect : Nat
  frame : Nat
  block : Nat
  position : Nat
  op : ByteOp
  before : State
  after : State

def Occurrence.Valid (modulus : Nat) (events : List Event) (anchors : List Anchor)
    (actions : List HiaObservedResourceHeap.Action) (occurrence : Occurrence) : Prop :=
  Coupled modulus events anchors actions occurrence.event occurrence.effect occurrence.frame
    occurrence.block occurrence.position occurrence.op occurrence.before occurrence.after

def AllCoupled (modulus : Nat) (events : List Event) (anchors : List Anchor)
    (actions : List HiaObservedResourceHeap.Action) : List Occurrence → Prop
  | [] => True
  | occurrence :: rest => occurrence.Valid modulus events anchors actions ∧
      AllCoupled modulus events anchors actions rest

theorem all_coupled_append {modulus events anchors actions before after}
    (first : AllCoupled modulus events anchors actions before)
    (second : AllCoupled modulus events anchors actions after) :
    AllCoupled modulus events anchors actions (before ++ after) := by
  induction before with
  | nil => exact second
  | cons _ _ ih => exact ⟨first.1, ih first.2⟩

theorem all_coupled_member {modulus events anchors actions occurrences}
    (checked : AllCoupled modulus events anchors actions occurrences)
    {occurrence : Occurrence} (member : occurrence ∈ occurrences) :
    occurrence.Valid modulus events anchors actions := by
  induction occurrences with
  | nil => cases member
  | cons first rest ih =>
      cases member with
      | head => exact checked.1
      | tail _ member => exact ih checked.2 member

def Covered (events : List Event) (occurrences : List Occurrence) : Prop :=
  occurrences.map Occurrence.event = memoryEvents events

theorem every_memory_event_coupled {modulus events anchors actions occurrences}
    (coverage : Covered events occurrences)
    (checked : AllCoupled modulus events anchors actions occurrences)
    {event : Nat} (member : event ∈ memoryEvents events) :
    ∃ occurrence ∈ occurrences, occurrence.event = event ∧
      occurrence.Valid modulus events anchors actions := by
  have listed : event ∈ occurrences.map Occurrence.event := coverage.symm ▸ member
  obtain ⟨occurrence, contained, equal⟩ := List.mem_map.mp listed
  exact ⟨occurrence, contained, equal, all_coupled_member checked contained⟩

end HiaObservedMemoryEvents
