import HiaObservedReturnedLoans

/- Link the existing accepted checker return witnesses to physical return
   contracts. Layouts retain scalar holes, formal parameter positions and
   return positions. Equal physical arguments do not identify their formals.
   This finite link does not prove the Python checker or exporter in general. -/
namespace HiaObservedReturnContracts

open HiaObservedResourceHeap

structure Layout where
  accepted : HiaCapabilityCalls.CallReturns
  parameters : List (Option HiaCapabilityCalls.ParameterBinding)
  results : List (Option HiaCapabilityCalls.ReturnWitness)
  contracts : List ReturnContract

def selectedSlots {α : Type} (values : List (Option α)) : List Nat :=
  values.zipIdx.filterMap (fun (value, index) => if value.isSome then some index else none)

def resource (value : Datum) : Bool :=
  match value with
  | .scalar _ => false
  | .resource _ => true

def Shape {α : Type} (slots : List (Option α)) (values : List Datum) : Prop :=
  slots.map Option.isSome = values.map resource

def OriginBound (layout : Layout) (contract : ReturnContract)
    (returned : HiaCapabilityCalls.ReturnWitness) : Prop :=
  layout.results[contract.resultSlot]? = some (some returned) ∧
  layout.parameters[contract.originSlot]? = some (some returned.binding) ∧
  contract.mutable = (returned.kind == 3)

structure Valid (layout : Layout) : Prop where
  context : HiaCapabilityCalls.ContextValid layout.accepted.context
  accepted : HiaCapabilityCalls.ReturnsValid layout.accepted
  parameters : layout.parameters.filterMap id = layout.accepted.context.bindings
  results : layout.results.filterMap id = layout.accepted.returns
  slots : layout.contracts.map ReturnContract.resultSlot = selectedSlots layout.results
  origins : ∀ contract ∈ layout.contracts, ∃ returned, OriginBound layout contract returned

structure Reflected (layout : Layout) (arguments results : List Datum)
    (contracts : List ReturnContract) : Prop where
  valid : Valid layout
  parameters : Shape layout.parameters arguments
  results : Shape layout.results results
  contracts : contracts = layout.contracts

theorem selected_member {α : Type} {values : List (Option α)} {index : Nat} {value : α}
    (found : values[index]? = some (some value)) : value ∈ values.filterMap id := by
  induction values generalizing index with
  | nil => simp at found
  | cons head tail ih =>
      cases index with
      | zero =>
          have equal : head = some value := Option.some.inj found
          subst head
          simp
      | succ index =>
          have contained := ih found
          cases head <;> simp_all

theorem reflected_contract {layout arguments results contracts}
    (reflected : Reflected layout arguments results contracts)
    {contract : ReturnContract} (member : contract ∈ contracts) :
    ∃ returned ∈ layout.accepted.returns,
      HiaCapabilityCalls.ReturnValid returned ∧ OriginBound layout contract returned := by
  obtain ⟨returned, bound⟩ := reflected.valid.origins contract (reflected.contracts ▸ member)
  have contained : returned ∈ layout.accepted.returns :=
    reflected.valid.results ▸ selected_member bound.1
  exact ⟨returned, contained, (reflected.valid.accepted.1 returned contained).2, bound⟩

theorem reflected_slots {layout arguments results contracts}
    (reflected : Reflected layout arguments results contracts) :
    contracts.map ReturnContract.resultSlot = selectedSlots layout.results := by
  rw [reflected.contracts]
  exact reflected.valid.slots

theorem reflected_arity {layout arguments results contracts}
    (reflected : Reflected layout arguments results contracts) :
    layout.parameters.length = arguments.length ∧ layout.results.length = results.length := by
  constructor
  · have lengths := congrArg List.length reflected.parameters
    simpa only [List.length_map] using lengths
  · have lengths := congrArg List.length reflected.results
    simpa only [List.length_map] using lengths

theorem coupled_accepted_origin {initial events anchors actions site forward layout}
    (coupled : HiaObservedReturnedLoans.Coupled initial events anchors actions site forward)
    (reflected : Reflected layout site.arguments site.results site.contracts) :
    ∃ returned ∈ layout.accepted.returns,
      HiaCapabilityCalls.ReturnValid returned ∧ OriginBound layout forward.contract returned :=
  reflected_contract reflected coupled.contract_bound

def AllDeclared : List HiaObservedReturnedLoans.Call → Prop
  | [] => True
  | call :: rest =>
      (∃ layout, Reflected layout call.site.arguments call.site.results call.site.contracts) ∧
      AllDeclared rest

theorem all_declared_member {calls : List HiaObservedReturnedLoans.Call}
    (checked : AllDeclared calls) {call : HiaObservedReturnedLoans.Call}
    (member : call ∈ calls) :
    ∃ layout, Reflected layout call.site.arguments call.site.results call.site.contracts := by
  induction calls with
  | nil => cases member
  | cons first rest ih =>
      cases member with
      | head => exact checked.1
      | tail _ contained => exact ih checked.2 contained

def AcceptedEffects (initial : State) (events : List HiaObservedMemoryEvents.Event)
    (anchors : List HiaObservedMemoryEvents.Anchor) (actions : List Action)
    (calls : List HiaObservedReturnedLoans.Call) : Prop :=
  ∀ effect ∈ HiaObservedReturnedLoans.returnedEffects anchors,
    ∃ call ∈ calls, ∃ forward ∈ call.forwards, ∃ layout : Layout, ∃ returned ∈ layout.accepted.returns,
      forward.effect = effect ∧
      HiaObservedReturnedLoans.Coupled initial events anchors actions call.site forward ∧
      Reflected layout call.site.arguments call.site.results call.site.contracts ∧
      HiaCapabilityCalls.ReturnValid returned ∧ OriginBound layout forward.contract returned

theorem every_returned_effect_accepted {initial events anchors actions calls}
    (covered : HiaObservedReturnedLoans.Covered anchors calls)
    (coupled : HiaObservedReturnedLoans.AllCalls initial events anchors actions calls)
    (declared : AllDeclared calls) : AcceptedEffects initial events anchors actions calls := by
  intro effect member
  obtain ⟨call, contained, forward, forwarded, equal, bound⟩ :=
    HiaObservedReturnedLoans.every_returned_effect_coupled covered coupled member
  obtain ⟨layout, reflected⟩ := all_declared_member declared contained
  obtain ⟨returned, accepted, checked, origin⟩ := coupled_accepted_origin bound reflected
  exact ⟨call, contained, forward, forwarded, layout, returned, accepted,
    equal, bound, reflected, checked, origin⟩

end HiaObservedReturnContracts
