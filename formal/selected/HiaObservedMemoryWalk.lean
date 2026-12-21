import HiaObservedMemoryEvents

/- Exact physical prefixes for the finite memory-event coupling layer.
   These obligations identify the physical state before and after a memory
   occurrence at its effect index in one specified ordered action list.
   They do not assert a general evaluator or machine-code refinement. -/
namespace HiaObservedMemoryWalk

open HiaObservedMemoryEvents

theorem take_succ_of_lookup {α : Type} {values : List α} {index : Nat} {value : α}
    (found : values[index]? = some value) :
    values.take (index + 1) = values.take index ++ [value] := by
  induction values generalizing index with
  | nil => simp at found
  | cons first rest ih =>
      cases index with
      | zero =>
          have equal : first = value := Option.some.inj found
          subst first
          rfl
      | succ index =>
          change first :: rest.take (index + 1) = first :: (rest.take index ++ [value])
          exact congrArg (List.cons first) (ih found)

theorem take_append_at_length {α : Type} (before after : List α) :
    (before ++ after).take before.length = before := by
  induction before with
  | nil => rfl
  | cons first rest ih => exact congrArg (List.cons first) ih

theorem take_take_next {α : Type} (values : List α) (index : Nat) :
    (values.take (index + 1)).take index = values.take index := by
  induction values generalizing index with
  | nil => rfl
  | cons first rest ih =>
      cases index with
      | zero => rfl
      | succ index => exact congrArg (List.cons first) (ih index)

/- A descending chain of named equalities binds every existing snoc prefix
   to the final list without repeatedly reducing its complete history. -/
theorem prefix_of_next_take {α : Type} {values before : List α} {index : Nat} {value : α}
    (length : before.length = index)
    (following : values.take (index + 1) = before ++ [value]) :
    values.take index = before := by
  calc
    values.take index = (values.take (index + 1)).take index := (take_take_next values index).symm
    _ = (before ++ [value]).take index := congrArg (fun items : List α => items.take index) following
    _ = before := by
      rw [← length]
      exact take_append_at_length before [value]

structure PhysicalAnchored (initial : HiaObservedResourceHeap.State)
    (actions : List HiaObservedResourceHeap.Action) (occurrence : Occurrence) : Prop where
  before_prefix : HiaObservedResourceHeap.Walk initial (actions.take occurrence.effect)
    occurrence.before.physical
  after_prefix : HiaObservedResourceHeap.Walk initial (actions.take (occurrence.effect + 1))
    occurrence.after.physical

theorem anchored_of_coupled {modulus events anchors actions initial occurrence}
    (coupled : occurrence.Valid modulus events anchors actions)
    (prior : HiaObservedResourceHeap.Walk initial (actions.take occurrence.effect)
      occurrence.before.physical) : PhysicalAnchored initial actions occurrence := by
  obtain ⟨selected, found, stepped⟩ := coupled_physical coupled
  refine ⟨prior, ?_⟩
  rw [take_succ_of_lookup found]
  exact HiaObservedResourceHeap.Walk.next prior stepped

theorem anchored_of_prefix_equation {modulus events anchors actions initial occurrence history}
    (coupled : occurrence.Valid modulus events anchors actions)
    (position : history = actions.take occurrence.effect)
    (walk : HiaObservedResourceHeap.Walk initial history occurrence.before.physical) :
    PhysicalAnchored initial actions occurrence := by
  apply anchored_of_coupled coupled
  rw [← position]
  exact walk

def AllAnchored (initial : HiaObservedResourceHeap.State)
    (actions : List HiaObservedResourceHeap.Action) : List Occurrence → Prop
  | [] => True
  | occurrence :: rest => PhysicalAnchored initial actions occurrence ∧ AllAnchored initial actions rest

theorem all_anchored_append {initial actions before after}
    (first : AllAnchored initial actions before) (second : AllAnchored initial actions after) :
    AllAnchored initial actions (before ++ after) := by
  induction before with
  | nil => exact second
  | cons _ _ ih => exact ⟨first.1, ih first.2⟩

theorem all_anchored_member {initial actions occurrences}
    (checked : AllAnchored initial actions occurrences)
    {occurrence : Occurrence} (member : occurrence ∈ occurrences) :
    PhysicalAnchored initial actions occurrence := by
  induction occurrences with
  | nil => cases member
  | cons first rest ih =>
      cases member with
      | head => exact checked.1
      | tail _ member => exact ih checked.2 member

theorem every_memory_event_anchored {modulus events anchors actions occurrences initial}
    (coverage : Covered events occurrences)
    (coupled : AllCoupled modulus events anchors actions occurrences)
    (anchored : AllAnchored initial actions occurrences)
    {event : Nat} (member : event ∈ memoryEvents events) :
    ∃ occurrence ∈ occurrences, occurrence.event = event ∧
      occurrence.Valid modulus events anchors actions ∧ PhysicalAnchored initial actions occurrence := by
  obtain ⟨occurrence, contained, same, valid⟩ := every_memory_event_coupled coverage coupled member
  exact ⟨occurrence, contained, same, valid, all_anchored_member anchored contained⟩

theorem anchored_before_safe {initial actions occurrence}
    (anchored : PhysicalAnchored initial actions occurrence)
    (safe : HiaObservedResourceHeap.Safe initial) :
    HiaObservedResourceHeap.Safe occurrence.before.physical :=
  HiaObservedResourceHeap.walk_safe anchored.before_prefix safe

theorem anchored_after_safe {initial actions occurrence}
    (anchored : PhysicalAnchored initial actions occurrence)
    (safe : HiaObservedResourceHeap.Safe initial) :
    HiaObservedResourceHeap.Safe occurrence.after.physical :=
  HiaObservedResourceHeap.walk_safe anchored.after_prefix safe

end HiaObservedMemoryWalk
