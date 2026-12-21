import HiaObservedCallEndpoints
import HiaObservedReturnContracts

/- Explicit resource-slot identities under the existing checkpoint renamings.
   Scalar holes stay in place. The source call, physical arguments/results,
   complete return State and original action inventory remain unchanged. -/
namespace HiaObservedCallBindings

open HiaCapabilityRenaming HiaObservedResourceHeap HiaObservedReturnContracts

def resourceID : Datum → Option Nat
  | .scalar _ => none
  | .resource name => some name

def Aligned {α : Type} (slots : List (Option α)) (values : List Datum)
    (name : α → Nat) : Prop :=
  slots.map (Option.map name) = values.map resourceID

structure Bound (layout : Layout) (arguments results : List Datum)
    (before after : State) (inputNames outputNames : Nat → Nat) : Prop where
  input_injective : Injective inputNames
  output_injective : Injective outputNames
  before_frame : (layout.accepted.context.frame.map (rename inputNames)).Perm before.caps
  after_frame : (layout.accepted.callerAfter.map (rename outputNames)).Perm after.caps
  arguments : Aligned layout.parameters arguments (fun binding => inputNames binding.actual.name)
  results : Aligned layout.results results (fun returned => outputNames returned.callerResult.name)
  frame_names : layout.accepted.context.frame.map (fun c => inputNames c.name) =
    layout.accepted.context.frame.map (fun c => outputNames c.name)
  body : HiaCapabilityBorrow.Trace layout.accepted.context.frame layout.accepted.expandedAfter

theorem aligned_slot {α : Type} {slots : List (Option α)} {values : List Datum}
    {name : α → Nat} (aligned : Aligned slots values name)
    {slot : Nat} {value : α} (found : slots[slot]? = some (some value)) :
    values[slot]? = some (.resource (name value)) := by
  have equal := congrArg (fun items => items[slot]?) aligned
  simp only [List.getElem?_map, found, Option.map_some] at equal
  cases actual : values[slot]? with
  | none => simp [actual] at equal
  | some datum =>
      cases datum with
      | scalar scalar => simp [actual, resourceID] at equal
      | resource identity =>
          have names : name value = identity := by simpa [actual, resourceID] using equal
          simpa [names] using actual

theorem bound_parameter {layout arguments results before after inputNames outputNames}
    (bound : Bound layout arguments results before after inputNames outputNames)
    {slot : Nat} {binding : HiaCapabilityCalls.ParameterBinding}
    (found : layout.parameters[slot]? = some (some binding)) :
    arguments[slot]? = some (Datum.resource (inputNames binding.actual.name)) :=
  aligned_slot bound.arguments found

theorem bound_result {layout arguments results before after inputNames outputNames}
    (bound : Bound layout arguments results before after inputNames outputNames)
    {slot : Nat} {returned : HiaCapabilityCalls.ReturnWitness}
    (found : layout.results[slot]? = some (some returned)) :
    results[slot]? = some (Datum.resource (outputNames returned.callerResult.name)) :=
  aligned_slot bound.results found

theorem bound_checkpoints {layout arguments results before after inputNames outputNames}
    (bound : Bound layout arguments results before after inputNames outputNames) :
    Checkpoint layout.accepted.context.frame before.caps ∧
      Checkpoint layout.accepted.callerAfter after.caps :=
  ⟨⟨inputNames, bound.input_injective, bound.before_frame⟩,
   ⟨outputNames, bound.output_injective, bound.after_frame⟩⟩

theorem bound_source_call {layout arguments results contracts before after inputNames outputNames}
    (reflected : Reflected layout arguments results contracts)
    (bound : Bound layout arguments results before after inputNames outputNames) :
    HiaCapabilityCallCfg.CertifiedCall layout.accepted.context.frame layout.accepted.callerAfter :=
  ⟨layout.accepted, reflected.valid.context, reflected.valid.accepted,
   List.Perm.refl _, rfl, bound.body⟩

theorem bound_coupled_names {initial events anchors actions site forward layout before inputNames outputNames}
    (coupled : HiaObservedReturnedLoans.Coupled initial events anchors actions site forward)
    (reflected : Reflected layout site.arguments site.results site.contracts)
    (bound : Bound layout site.arguments site.results before site.after inputNames outputNames) :
    ∃ returned ∈ layout.accepted.returns,
      HiaCapabilityCalls.ReturnValid returned ∧ OriginBound layout forward.contract returned ∧
      forward.parent = inputNames returned.binding.actual.name ∧
      forward.child = outputNames returned.callerResult.name := by
  obtain ⟨returned, member, valid, origin⟩ := coupled_accepted_origin coupled reflected
  have parent := (coupled.origin.symm).trans (bound_parameter bound origin.2.1)
  have child := (coupled.returned_value.symm).trans (bound_result bound origin.1)
  exact ⟨returned, member, valid, origin,
    Datum.resource.inj (Option.some.inj parent), Datum.resource.inj (Option.some.inj child)⟩

def AllBindings : List HiaObservedReturnedLoans.Call → Prop
  | [] => True
  | call :: rest =>
      (∃ layout before inputNames outputNames,
        Reflected layout call.site.arguments call.site.results call.site.contracts ∧
        Bound layout call.site.arguments call.site.results before call.site.after inputNames outputNames) ∧
      AllBindings rest

theorem all_bindings_member {calls call} (checked : AllBindings calls) (member : call ∈ calls) :
    ∃ layout before inputNames outputNames,
      Reflected layout call.site.arguments call.site.results call.site.contracts ∧
      Bound layout call.site.arguments call.site.results before call.site.after inputNames outputNames := by
  induction calls with
  | nil => cases member
  | cons first rest ih =>
      cases member with
      | head => exact checked.1
      | tail _ contained => exact ih checked.2 contained

def NamedEffects (initial : State) (events : List HiaObservedMemoryEvents.Event)
    (anchors : List HiaObservedMemoryEvents.Anchor) (actions : List Action)
    (calls : List HiaObservedReturnedLoans.Call) : Prop :=
  ∀ effect ∈ HiaObservedReturnedLoans.returnedEffects anchors,
    ∃ call ∈ calls, ∃ forward ∈ call.forwards, ∃ layout : Layout, ∃ before inputNames outputNames,
      ∃ returned ∈ layout.accepted.returns,
      forward.effect = effect ∧
      HiaObservedReturnedLoans.Coupled initial events anchors actions call.site forward ∧
      Reflected layout call.site.arguments call.site.results call.site.contracts ∧
      Bound layout call.site.arguments call.site.results before call.site.after inputNames outputNames ∧
      HiaCapabilityCalls.ReturnValid returned ∧ OriginBound layout forward.contract returned ∧
      forward.parent = inputNames returned.binding.actual.name ∧
      forward.child = outputNames returned.callerResult.name

theorem every_returned_effect_named {initial events anchors actions calls}
    (covered : HiaObservedReturnedLoans.Covered anchors calls)
    (coupled : HiaObservedReturnedLoans.AllCalls initial events anchors actions calls)
    (bindings : AllBindings calls) : NamedEffects initial events anchors actions calls := by
  intro effect member
  obtain ⟨call, contained, forward, forwarded, equal, physical⟩ :=
    HiaObservedReturnedLoans.every_returned_effect_coupled covered coupled member
  obtain ⟨layout, before, inputNames, outputNames, reflected, bound⟩ :=
    all_bindings_member bindings contained
  obtain ⟨returned, accepted, valid, origin, parent, child⟩ :=
    bound_coupled_names physical reflected bound
  exact ⟨call, contained, forward, forwarded, layout, before, inputNames, outputNames,
    returned, accepted, equal, physical, reflected, bound, valid, origin, parent, child⟩

end HiaObservedCallBindings
