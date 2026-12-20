import HiaObservedMemoryWalk

/- Finite forwarded-return witnesses over the existing event/action lists.
   Every construction retains its accepted return contract, actual argument
   identity, one return-value update and the original physical Walk prefix.
   Calls and forwarding add no events. General evaluator/checker and native
   execution refinement remain separate obligations. -/
namespace HiaObservedReturnedLoans

open HiaObservedResourceHeap

def borrowAction (mutable : Bool) (parent child : Nat) : Action :=
  if mutable then .borrowMut parent child else .borrowRead parent child

structure Site where
  event : Nat
  frame : Nat
  block : Nat
  arity : Nat
  arguments : List Datum
  contracts : List ReturnContract
  results : List Datum
  after : State

structure Forward where
  effect : Nat
  contract : ReturnContract
  parent : Nat
  child : Nat
  beforeValues : List Datum
  afterValues : List Datum
  before : State
  after : State

structure Coupled (initial : State) (events : List HiaObservedMemoryEvents.Event)
    (anchors : List HiaObservedMemoryEvents.Anchor) (actions : List Action)
    (site : Site) (forward : Forward) : Prop where
  source : events[site.event]? = some ⟨site.frame, .returned site.block site.arity⟩
  effect_site : anchors[forward.effect]? =
    some ⟨site.event, site.frame, .returnedLoan forward.contract.resultSlot⟩
  contract_bound : forward.contract ∈ site.contracts
  arity_bound : forward.beforeValues.length = site.arity
  origin : site.arguments[forward.contract.originSlot]? = some (.resource forward.parent)
  forwarded_value : forward.beforeValues[forward.contract.resultSlot]? =
    some (.resource forward.parent)
  returned_value : site.results[forward.contract.resultSlot]? = some (.resource forward.child)
  replacement : forward.afterValues =
    forward.beforeValues.set forward.contract.resultSlot (.resource forward.child)
  action_bound : actions[forward.effect]? =
    some (borrowAction forward.contract.mutable forward.parent forward.child)
  physical : Step forward.before
    (borrowAction forward.contract.mutable forward.parent forward.child) forward.after
  prior : Walk initial (actions.take forward.effect) forward.before

theorem replace_length {α : Type} (values : List α) (slot : Nat) (value : α) :
    (values.set slot value).length = values.length := by
  induction values generalizing slot with
  | nil => cases slot <;> rfl
  | cons head tail ih =>
      cases slot with
      | zero => rfl
      | succ slot => exact congrArg Nat.succ (ih slot)

theorem replace_selected {α : Type} {values : List α} {slot : Nat} {old value : α}
    (found : values[slot]? = some old) :
    (values.set slot value)[slot]? = some value := by
  induction values generalizing slot with
  | nil => simp at found
  | cons head tail ih =>
      cases slot with
      | zero => rfl
      | succ slot => exact ih found

theorem replace_other {α : Type} (values : List α) (slot index : Nat) (value : α)
    (different : index ≠ slot) : (values.set slot value)[index]? = values[index]? := by
  induction values generalizing slot index with
  | nil => cases slot <;> cases index <;> rfl
  | cons head tail ih =>
      cases slot with
      | zero =>
          cases index with
          | zero => exact False.elim (different rfl)
          | succ index => rfl
      | succ slot =>
          cases index with
          | zero => rfl
          | succ index => exact ih slot index (fun equal => different (congrArg Nat.succ equal))

theorem coupled_indices {initial events anchors actions site forward}
    (coupled : Coupled initial events anchors actions site forward) :
    site.event < events.length ∧ forward.effect < anchors.length ∧
    forward.effect < actions.length ∧ forward.contract.originSlot < site.arguments.length ∧
    forward.contract.resultSlot < forward.beforeValues.length :=
  ⟨HiaObservedMemoryEvents.lookup_in_range coupled.source,
   HiaObservedMemoryEvents.lookup_in_range coupled.effect_site,
   HiaObservedMemoryEvents.lookup_in_range coupled.action_bound,
   HiaObservedMemoryEvents.lookup_in_range coupled.origin,
   HiaObservedMemoryEvents.lookup_in_range coupled.forwarded_value⟩

theorem coupled_changes_selected {initial events anchors actions site forward}
    (coupled : Coupled initial events anchors actions site forward) :
    forward.afterValues[forward.contract.resultSlot]? = some (.resource forward.child) := by
  rw [coupled.replacement]
  exact replace_selected coupled.forwarded_value

theorem coupled_preserves_other {initial events anchors actions site forward}
    (coupled : Coupled initial events anchors actions site forward)
    (index : Nat) (different : index ≠ forward.contract.resultSlot) :
    forward.afterValues[index]? = forward.beforeValues[index]? := by
  rw [coupled.replacement]
  exact replace_other _ _ _ _ different

theorem coupled_preserves_length {initial events anchors actions site forward}
    (coupled : Coupled initial events anchors actions site forward) :
    forward.afterValues.length = forward.beforeValues.length := by
  rw [coupled.replacement]
  exact replace_length _ _ _

theorem coupled_after_prefix {initial events anchors actions site forward}
    (coupled : Coupled initial events anchors actions site forward) :
    Walk initial (actions.take (forward.effect + 1)) forward.after := by
  rw [HiaObservedMemoryWalk.take_succ_of_lookup coupled.action_bound]
  exact Walk.next coupled.prior coupled.physical

theorem coupled_before_safe {initial events anchors actions site forward}
    (coupled : Coupled initial events anchors actions site forward) (safe : Safe initial) :
    Safe forward.before := walk_safe coupled.prior safe

theorem coupled_after_safe {initial events anchors actions site forward}
    (coupled : Coupled initial events anchors actions site forward) (safe : Safe initial) :
    Safe forward.after := walk_safe (coupled_after_prefix coupled) safe

/- The next selected return may follow several ordinary physical actions.
   Compose that exact, retained segment without repeating every prefix. -/
theorem prefix_of_append_take {α : Type} {values before suffix : List α} {index : Nat}
    (length : before.length = index)
    (following : values.take (index + suffix.length) = before ++ suffix) :
    values.take index = before := by
  calc
    values.take index = (values.take (index + suffix.length)).take index := by
      rw [List.take_take, Nat.min_eq_left (Nat.le_add_right _ _)]
    _ = (before ++ suffix).take index := congrArg (fun items : List α => items.take index) following
    _ = before := by
      rw [← length]
      exact HiaObservedMemoryWalk.take_append_at_length before suffix

inductive Run (initial : State) (events : List HiaObservedMemoryEvents.Event)
    (anchors : List HiaObservedMemoryEvents.Anchor) (actions : List Action) (site : Site) :
    List Forward → List Datum → List Datum → Prop where
  | nil (values) : Run initial events anchors actions site [] values values
  | cons {forward rest after} : Coupled initial events anchors actions site forward →
      Run initial events anchors actions site rest forward.afterValues after →
      Run initial events anchors actions site (forward :: rest) forward.beforeValues after

theorem run_length {initial events anchors actions site forwards before after}
    (run : Run initial events anchors actions site forwards before after) :
    after.length = before.length := by
  induction run with
  | nil => rfl
  | cons coupled _ ih => exact ih.trans (coupled_preserves_length coupled)

theorem run_member {initial events anchors actions site forwards before after}
    (run : Run initial events anchors actions site forwards before after)
    {forward : Forward} (member : forward ∈ forwards) :
    Coupled initial events anchors actions site forward := by
  induction run with
  | nil => cases member
  | cons coupled _ ih =>
      cases member with
      | head => exact coupled
      | tail _ contained => exact ih contained

structure Call where
  site : Site
  initialValues : List Datum
  forwards : List Forward

structure Call.Valid (initial : State) (events : List HiaObservedMemoryEvents.Event)
    (anchors : List HiaObservedMemoryEvents.Anchor) (actions : List Action) (call : Call) : Prop where
  source : events[call.site.event]? =
    some ⟨call.site.frame, .returned call.site.block call.site.arity⟩
  arity_bound : call.initialValues.length = call.site.arity
  run : Run initial events anchors actions call.site call.forwards call.initialValues call.site.results
  returned : CallReturns call.site.arguments call.site.results call.site.after.caps call.site.contracts
  distinct_slots : (call.forwards.map (fun forward => forward.contract.resultSlot)).Nodup

def AllCalls (initial : State) (events : List HiaObservedMemoryEvents.Event)
    (anchors : List HiaObservedMemoryEvents.Anchor) (actions : List Action) : List Call → Prop
  | [] => True
  | call :: rest => call.Valid initial events anchors actions ∧ AllCalls initial events anchors actions rest

theorem all_calls_append {initial events anchors actions before after}
    (first : AllCalls initial events anchors actions before)
    (second : AllCalls initial events anchors actions after) :
    AllCalls initial events anchors actions (before ++ after) := by
  induction before with
  | nil => exact second
  | cons _ _ ih => exact ⟨first.1, ih first.2⟩

theorem all_calls_member {initial events anchors actions calls}
    (checked : AllCalls initial events anchors actions calls)
    {call : Call} (member : call ∈ calls) : call.Valid initial events anchors actions := by
  induction calls with
  | nil => cases member
  | cons first rest ih =>
      cases member with
      | head => exact checked.1
      | tail _ contained => exact ih checked.2 contained

def returnedEffectsFrom (offset : Nat) (anchors : List HiaObservedMemoryEvents.Anchor) : List Nat :=
  (anchors.zipIdx offset).filterMap (fun (anchor, index) =>
    match anchor.phase with
    | .returnedLoan _ => some index
    | .primitive => none)

def returnedEffects (anchors : List HiaObservedMemoryEvents.Anchor) : List Nat :=
  returnedEffectsFrom 0 anchors

theorem returned_effects_append {before after : List HiaObservedMemoryEvents.Anchor} {offset count : Nat}
    (length : before.length = count) :
    returnedEffectsFrom offset (before ++ after) =
      returnedEffectsFrom offset before ++ returnedEffectsFrom (offset + count) after := by
  simp only [returnedEffectsFrom, List.zipIdx_append, List.filterMap_append, length]

def callEffects (calls : List Call) : List Nat :=
  calls.flatMap (fun call => call.forwards.map Forward.effect)

def Covered (anchors : List HiaObservedMemoryEvents.Anchor) (calls : List Call) : Prop :=
  callEffects calls = returnedEffects anchors

theorem every_returned_effect_coupled {initial events anchors actions calls}
    (coverage : Covered anchors calls) (checked : AllCalls initial events anchors actions calls)
    {effect : Nat} (member : effect ∈ returnedEffects anchors) :
    ∃ call ∈ calls, ∃ forward ∈ call.forwards, forward.effect = effect ∧
      Coupled initial events anchors actions call.site forward := by
  have listed : effect ∈ callEffects calls := coverage.symm ▸ member
  obtain ⟨call, contained, selected⟩ := List.mem_flatMap.mp listed
  obtain ⟨forward, forwarded, equal⟩ := List.mem_map.mp selected
  exact ⟨call, contained, forward, forwarded, equal,
    run_member (all_calls_member checked contained).run forwarded⟩

end HiaObservedReturnedLoans
