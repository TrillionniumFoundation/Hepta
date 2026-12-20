import HiaObservedReturnedLoans

/- The complete return State is the endpoint of the original last forwarded
   return action. This adds no action or tick. Calls without forwarded returns
   are outside this selected relation; empty call lists remain valid. -/
namespace HiaObservedCallEndpoints

open HiaObservedResourceHeap

def Endpoint (call : HiaObservedReturnedLoans.Call) (cut : Nat) : Prop :=
  ∃ before last, call.forwards = before ++ [last] ∧
    cut = last.effect + 1 ∧ call.site.after = last.after

theorem endpoint_coupled {initial events anchors actions call cut}
    (valid : HiaObservedReturnedLoans.Call.Valid initial events anchors actions call)
    (endpoint : Endpoint call cut) :
    ∃ last ∈ call.forwards, cut = last.effect + 1 ∧ call.site.after = last.after ∧
      HiaObservedReturnedLoans.Coupled initial events anchors actions call.site last := by
  obtain ⟨before, last, order, index, state⟩ := endpoint
  have member : last ∈ call.forwards := by
    rw [order]
    exact List.mem_append.mpr (Or.inr (by simp))
  exact ⟨last, member, index, state, HiaObservedReturnedLoans.run_member valid.run member⟩

theorem endpoint_walk {initial events anchors actions call cut}
    (valid : HiaObservedReturnedLoans.Call.Valid initial events anchors actions call)
    (endpoint : Endpoint call cut) :
    Walk initial (actions.take cut) call.site.after := by
  obtain ⟨last, _, index, state, coupled⟩ := endpoint_coupled valid endpoint
  rw [index, state]
  exact HiaObservedReturnedLoans.coupled_after_prefix coupled

theorem endpoint_safe {initial events anchors actions call cut}
    (valid : HiaObservedReturnedLoans.Call.Valid initial events anchors actions call)
    (endpoint : Endpoint call cut) (safe : Safe initial) : Safe call.site.after :=
  walk_safe (endpoint_walk valid endpoint) safe

def ReturnsAtPrefix (initial : State) (actions : List Action)
    (call : HiaObservedReturnedLoans.Call) (cut : Nat) : Prop :=
  Walk initial (actions.take cut) call.site.after ∧
    CallReturns call.site.arguments call.site.results call.site.after.caps call.site.contracts

theorem endpoint_returns {initial events anchors actions call cut}
    (valid : HiaObservedReturnedLoans.Call.Valid initial events anchors actions call)
    (endpoint : Endpoint call cut) : ReturnsAtPrefix initial actions call cut :=
  ⟨endpoint_walk valid endpoint, valid.returned⟩

def AllEndpoints : List HiaObservedReturnedLoans.Call → Prop
  | [] => True
  | call :: rest => (∃ cut, Endpoint call cut) ∧ AllEndpoints rest

theorem all_endpoints_member {calls call}
    (checked : AllEndpoints calls) (member : call ∈ calls) : ∃ cut, Endpoint call cut := by
  induction calls with
  | nil => cases member
  | cons first rest ih =>
      cases member with
      | head => exact checked.1
      | tail _ contained => exact ih checked.2 contained

theorem all_endpoints_append {before after}
    (first : AllEndpoints before) (second : AllEndpoints after) : AllEndpoints (before ++ after) := by
  induction before with
  | nil => exact second
  | cons _ _ ih => exact ⟨first.1, ih first.2⟩

def EveryCallReturns (initial : State) (actions : List Action)
    (calls : List HiaObservedReturnedLoans.Call) : Prop :=
  ∀ call ∈ calls, ∃ cut, Endpoint call cut ∧ ReturnsAtPrefix initial actions call cut

theorem every_call_returns_at_prefix {initial events anchors actions calls}
    (checked : HiaObservedReturnedLoans.AllCalls initial events anchors actions calls)
    (endpoints : AllEndpoints calls) : EveryCallReturns initial actions calls := by
  intro call member
  obtain ⟨cut, endpoint⟩ := all_endpoints_member endpoints member
  exact ⟨cut, endpoint, endpoint_returns
    (HiaObservedReturnedLoans.all_calls_member checked member) endpoint⟩

theorem every_returned_effect_returns_at_prefix {initial events anchors actions calls}
    (coverage : HiaObservedReturnedLoans.Covered anchors calls)
    (checked : HiaObservedReturnedLoans.AllCalls initial events anchors actions calls)
    (endpoints : AllEndpoints calls) {effect : Nat}
    (member : effect ∈ HiaObservedReturnedLoans.returnedEffects anchors) :
    ∃ call ∈ calls, ∃ forward ∈ call.forwards, forward.effect = effect ∧
      HiaObservedReturnedLoans.Coupled initial events anchors actions call.site forward ∧
      ∃ cut, Endpoint call cut ∧ ReturnsAtPrefix initial actions call cut := by
  obtain ⟨call, contained, forward, forwarded, index, coupled⟩ :=
    HiaObservedReturnedLoans.every_returned_effect_coupled coverage checked member
  exact ⟨call, contained, forward, forwarded, index, coupled,
    every_call_returns_at_prefix checked endpoints call contained⟩

end HiaObservedCallEndpoints
