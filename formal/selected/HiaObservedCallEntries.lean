import HiaObservedCallBindings
import HiaObservedHeapDeterminism

namespace HiaObservedCallEntries
open HiaObservedResourceHeap HiaObservedReturnContracts HiaObservedCallBindings
open HiaObservedMemoryEvents (Event Anchor)
open HiaObservedReturnedLoans (Call)

def Located (events : List Event) (anchors : List Anchor) (call : Call) (event cut : Nat) : Bool :=
  (match events[event]? with | some ⟨_, .call _ _⟩ => true | _ => false) &&
  decide (events[event + 1]? = some ⟨call.site.frame, .entry⟩ ∧ event + 1 < call.site.event) &&
  (anchors.take cut).all (fun a => decide (a.event < event)) &&
  (anchors.drop cut).all (fun a => decide (event ≤ a.event))

/- Checked partition composition reuses the original ordered anchor chunks.
   It establishes the unchanged Located predicate over every original anchor. -/
def Partition (anchors : List Anchor) (event cut : Nat) : Prop :=
  (anchors.take cut).all (fun a => decide (a.event < event)) = true ∧
  (anchors.drop cut).all (fun a => decide (event ≤ a.event)) = true

theorem partition_right {before after : List Anchor} {count event cut : Nat}
    (length : before.length = count)
    (left : before.all (fun a => decide (a.event < event)) = true)
    (right : Partition after event cut) :
    Partition (before ++ after) event (count + cut) := by
  unfold Partition at *
  rw [← length, List.take_append, List.drop_append, List.all_append, left,
      right.1, right.2]
  exact ⟨rfl, rfl⟩

theorem partition_left {before after : List Anchor} {count event cut : Nat}
    (length : before.length = count) (bounded : cut ≤ count)
    (left : Partition before event cut)
    (right : after.all (fun a => decide (event ≤ a.event)) = true) :
    Partition (before ++ after) event cut := by
  unfold Partition at *
  have small : cut ≤ before.length := by rw [length]; exact bounded
  rw [List.take_append_of_le_length small, List.drop_append_of_le_length small,
      List.all_append, left.1, left.2, right]
  exact ⟨rfl, rfl⟩

theorem located_parts {events : List Event} {anchors : List Anchor}
    {call : Call} {event cut caller block position : Nat}
    (invocation : events[event]? = some ⟨caller, .call block position⟩)
    (entry : events[event + 1]? = some ⟨call.site.frame, .entry⟩)
    (returned : event + 1 < call.site.event)
    (parts : Partition anchors event cut) :
    Located events anchors call event cut = true := by
  simp only [Located, invocation, entry, Option.some.injEq, Event.mk.injEq,
    and_self, true_and, returned, decide_true, Bool.true_and, parts.1, parts.2]

def PartitionChunks (event cut : Nat) : List (List Anchor) → Bool
  | [] => true
  | first :: rest =>
    ((first.take cut).all (fun a => decide (a.event < event)) &&
      (first.drop cut).all (fun a => decide (event ≤ a.event))) &&
      PartitionChunks event (cut - first.length) rest

theorem partition_chunks {chunks : List (List Anchor)} {event cut : Nat}
    (checked : PartitionChunks event cut chunks = true) :
    Partition chunks.flatten event cut := by
  induction chunks generalizing cut with
  | nil => simp [Partition]
  | cons first rest ih =>
    obtain ⟨localCheck, tailCheck⟩ := Bool.and_eq_true_iff.mp checked
    have firstPart : Partition first event cut := Bool.and_eq_true_iff.mp localCheck
    have tailPart := ih tailCheck
    by_cases inside : cut ≤ first.length
    · have zero : cut - first.length = 0 := Nat.sub_eq_zero_of_le inside
      rw [zero] at tailPart
      exact partition_left rfl inside firstPart tailPart.2
    · have beyond : first.length ≤ cut := Nat.le_of_lt (Nat.lt_of_not_ge inside)
      have complete : first.all (fun a => decide (a.event < event)) = true := by
        have before := firstPart.1
        rw [List.take_of_length_le beyond] at before
        exact before
      have result := partition_right (count := first.length) rfl complete tailPart
      rw [Nat.add_sub_of_le beyond] at result
      exact result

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

/- The following decomposition is generic in the complete action list and
   both physical endpoints. It introduces no synthetic call action. -/
theorem walk_append {before middle after : State} {first second : List Action}
    (left : Walk before first middle) (right : Walk middle second after) :
    Walk before (first ++ second) after := by
  induction right with
  | refl => simpa using left
  | next prior step ih =>
      simpa only [List.append_assoc] using Walk.next ih step

theorem cut_append {α : Type} (first second : List α) (cut : Nat)
    (bounded : cut ≤ first.length) :
    (first ++ second).take cut = first.take cut ∧
      (first ++ second).drop cut = first.drop cut ++ second := by
  induction first generalizing cut with
  | nil =>
      have zero : cut = 0 := Nat.eq_zero_of_le_zero bounded
      subst cut
      exact ⟨rfl, rfl⟩
  | cons head tail ih =>
      cases cut with
      | zero => exact ⟨rfl, rfl⟩
      | succ cut =>
          obtain ⟨taken, dropped⟩ := ih cut (Nat.le_of_succ_le_succ bounded)
          exact ⟨congrArg (List.cons head) taken, dropped⟩

theorem walk_split {before after : State} {actions : List Action}
    (walk : Walk before actions after) (cut : Nat) :
    ∃ middle, Walk before (actions.take cut) middle ∧
      Walk middle (actions.drop cut) after := by
  induction walk with
  | refl => exact ⟨before, by simpa using Walk.refl before, by simpa using Walk.refl before⟩
  | @next middle last actions action prior step ih =>
      by_cases bounded : cut ≤ actions.length
      · obtain ⟨pivot, priorWalk, suffix⟩ := ih
        refine ⟨pivot, ?_, ?_⟩
        · rw [(cut_append actions [action] cut bounded).1]
          exact priorWalk
        · rw [(cut_append actions [action] cut bounded).2]
          exact Walk.next suffix step
      · have beyond : (actions ++ [action]).length ≤ cut := by simp; omega
        refine ⟨last, ?_, ?_⟩
        · simpa [List.take_of_length_le beyond] using Walk.next prior step
        · simpa [List.drop_eq_nil_of_le beyond] using Walk.refl last

theorem walk_between_prefixes {initial before after : State} {actions : List Action}
    {start stop : Nat} (unique : HiaCapabilityLifecycle.Unique initial.caps)
    (ordered : start ≤ stop)
    (entry : Walk initial (actions.take start) before)
    (returned : Walk initial (actions.take stop) after) :
    Walk before ((actions.take stop).drop start) after := by
  obtain ⟨middle, priorWalk, suffix⟩ := walk_split returned start
  have samePrefix : (actions.take stop).take start = actions.take start := by
    rw [List.take_take, Nat.min_eq_left ordered]
  rw [samePrefix] at priorWalk
  have same := HiaObservedHeapDeterminism.walk_deterministic unique entry priorWalk
  exact same ▸ suffix

theorem all_entries_member {initial events anchors actions calls call}
    (checked : AllEntries initial events anchors actions calls) (member : call ∈ calls) :
    ∃ event cut, Entry initial events anchors actions call event cut := by
  induction calls with
  | nil => cases member
  | cons first rest ih =>
      cases member with
      | head => exact checked.1
      | tail _ contained => exact ih checked.2 contained

/- A call segment keeps the original event, whole-State entry, source
   contract and physical names. Both safety conclusions are derived from
   the exact selected actions; neither is a segment admission premise. -/
def CallSegment (initial : State) (events : List Event) (anchors : List Anchor)
    (actions : List Action) (call : Call) : Prop :=
  ∃ event start stop layout before inputNames outputNames,
    Entry initial events anchors actions call event start ∧
    HiaObservedCallEndpoints.Endpoint call stop ∧
    Reflected layout call.site.arguments call.site.results call.site.contracts ∧
    Bound layout call.site.arguments call.site.results before call.site.after inputNames outputNames ∧
    Walk initial (actions.take start) before ∧
    Walk before ((actions.take stop).drop start) call.site.after ∧
    Safe before ∧ Safe call.site.after ∧ start < stop ∧ stop ≤ actions.length ∧
    ((actions.take stop).drop start).length = stop - start ∧
    CallReturns call.site.arguments call.site.results call.site.after.caps call.site.contracts

theorem entry_return_segment {initial events anchors actions call event start stop}
    (safe : Safe initial)
    (entry : Entry initial events anchors actions call event start)
    (returned : HiaObservedReturnedLoans.Call.Valid initial events anchors actions call)
    (endpoint : HiaObservedCallEndpoints.Endpoint call stop) :
    CallSegment initial events anchors actions call := by
  have keptEntry := entry
  have ordered := entry_before_endpoint entry endpoint
  obtain ⟨_, _, _, layout, before, inputNames, outputNames, reflected, bound, priorWalk⟩ := entry
  have completed := HiaObservedCallEndpoints.endpoint_walk returned endpoint
  have segment := walk_between_prefixes safe.1.2.1 (Nat.le_of_lt ordered) priorWalk completed
  have beforeSafe := walk_safe priorWalk safe
  have afterSafe := walk_safe segment beforeSafe
  obtain ⟨last, _, position, _, coupled⟩ :=
    HiaObservedCallEndpoints.endpoint_coupled returned endpoint
  have lastBound := (HiaObservedReturnedLoans.coupled_indices coupled).2.2.1
  have stopBound : stop ≤ actions.length := by omega
  refine ⟨event, start, stop, layout, before, inputNames, outputNames,
    keptEntry, endpoint, reflected, bound, priorWalk, segment, beforeSafe, afterSafe,
    ordered, stopBound, ?_, returned.returned⟩
  simp [List.length_drop, List.length_take, Nat.min_eq_left stopBound]

def EveryCallSegment (initial : State) (events : List Event) (anchors : List Anchor)
    (actions : List Action) (calls : List Call) : Prop :=
  ∀ call ∈ calls, CallSegment initial events anchors actions call

theorem every_call_segment {initial events anchors actions calls}
    (safe : Safe initial)
    (entries : AllEntries initial events anchors actions calls)
    (returned : HiaObservedReturnedLoans.AllCalls initial events anchors actions calls)
    (endpoints : HiaObservedCallEndpoints.AllEndpoints calls) :
    EveryCallSegment initial events anchors actions calls := by
  intro call member
  obtain ⟨event, start, entry⟩ := all_entries_member entries member
  obtain ⟨stop, endpoint⟩ := HiaObservedCallEndpoints.all_endpoints_member endpoints member
  exact entry_return_segment safe entry
    (HiaObservedReturnedLoans.all_calls_member returned member) endpoint

end HiaObservedCallEntries

