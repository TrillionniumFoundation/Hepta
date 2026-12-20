import HiaObservedCallBindings

namespace HiaObservedCallEntries
open HiaObservedResourceHeap HiaObservedReturnContracts HiaObservedCallBindings
open HiaObservedMemoryEvents (Event Anchor)
open HiaObservedReturnedLoans (Call)

def Located (events : List Event) (anchors : List Anchor) (call : Call) (event cut : Nat) : Bool :=
  (match events[event]? with | some ⟨_, .call _ _⟩ => true | _ => false) &&
  decide (events[event + 1]? = some ⟨call.site.frame, .entry⟩ ∧ event + 1 < call.site.event) &&
  (anchors.take cut).all (fun a => decide (a.event < event)) &&
  (anchors.drop cut).all (fun a => decide (event ≤ a.event))

def Entry (initial : State) (events : List Event) (anchors : List Anchor)
    (actions : List Action) (call : Call) (event cut : Nat) : Prop :=
  cut ≤ actions.length ∧ Located events anchors call event cut = true ∧
  call.forwards.all (fun f => decide (cut ≤ f.effect)) = true ∧
  ∃ layout before inputNames outputNames,
    Reflected layout call.site.arguments call.site.results call.site.contracts ∧
    Bound layout call.site.arguments call.site.results before call.site.after inputNames outputNames ∧
    Walk initial (actions.take cut) before

def AllEntries (initial : State) (events : List Event) (anchors : List Anchor)
    (actions : List Action) : List Call → Prop
  | [] => True
  | call :: rest => (∃ event cut, Entry initial events anchors actions call event cut) ∧
      AllEntries initial events anchors actions rest

theorem entry_nil {initial events anchors actions} :
    AllEntries initial events anchors actions [] := True.intro

theorem entry_cons {initial before : State} {events anchors} {actions history : List Action}
    {call : Call} {rest : List Call} {layout : Layout} {inputNames outputNames : Nat → Nat}
    (event cut : Nat) (location : cut ≤ actions.length ∧
      Located events anchors call event cut = true ∧
      call.forwards.all (fun f => decide (cut ≤ f.effect)) = true)
    (reflected : Reflected layout call.site.arguments call.site.results call.site.contracts)
    (bound : Bound layout call.site.arguments call.site.results before call.site.after inputNames outputNames)
    (position : history = actions.take cut) (walk : Walk initial history before)
    (tail : AllEntries initial events anchors actions rest) :
    AllEntries initial events anchors actions (call :: rest) :=
  ⟨⟨event, cut, location.1, location.2.1, location.2.2, layout, before, inputNames, outputNames,
    reflected, bound, position ▸ walk⟩, tail⟩

theorem entry_before_endpoint {initial events anchors actions call event cut endCut}
    (entry : Entry initial events anchors actions call event cut)
    (endpoint : HiaObservedCallEndpoints.Endpoint call endCut) : cut < endCut := by
  obtain ⟨before, last, order, index, _⟩ := endpoint
  have member : last ∈ call.forwards := by rw [order]; simp
  have bounded := List.all_eq_true.mp entry.2.2.1 last member
  simp only [decide_eq_true_eq] at bounded
  omega

end HiaObservedCallEntries
