import HiaObservedMemoryWalk

/- The selected heap relation is deterministic when physical capability names
   are unique. These results connect its executable Boolean guards to their
   logical premises and identify one endpoint for an accepted action prefix.
   They do not assert a refinement of the complete Python or machine evaluator. -/
namespace HiaObservedHeapDeterminism

open HiaCapabilityRenaming HiaCapabilityLifecycle HiaCapabilityBorrow
open HiaObservedResourceHeap

theorem check_fresh_iff (caps : List Capability) (name : Nat) :
    checkFresh caps name = true ↔ Fresh caps name := by
  simp [checkFresh, Fresh, List.all_eq_true]

theorem check_free_iff (caps : List Capability) (name : Nat) :
    checkFree caps name = true ↔ Unreferenced caps name := by
  constructor
  · exact free_of_check
  · intro free
    apply List.all_eq_true.mpr
    intro capability present
    simpa only [decide_eq_true_eq] using free capability present

theorem check_access_iff (caps : List Capability) (capability : Capability) (write : Bool) :
    checkAccess caps capability write = true ↔ Access caps capability write := by
  simp [checkAccess, Access, Childless, List.all_eq_true, and_assoc]

theorem step_deterministic_by_action {before first second : HiaObservedResourceHeap.State}
    {firstAction secondAction : Action}
    (unique : Unique before.caps)
    (left : Step before firstAction first) (right : Step before secondAction second)
    (same : firstAction = secondAction) : first = second := by
  cases left <;> cases right <;> simp_all
  case borrowRead.borrowRead =>
    rename_i firstCap firstName firstMember firstKind firstGuard
      secondCap secondName secondMember secondFresh secondKind secondGuard
    have equal := unique_same_name before.caps unique firstCap secondCap firstMember secondMember same.1
    rw [equal]
  case borrowMut.borrowMut =>
    rename_i firstCap firstName firstMember firstKind firstGuard
      secondCap secondName secondMember secondFresh secondKind secondGuard
    have equal := unique_same_name before.caps unique firstCap secondCap firstMember secondMember same.1
    rw [equal]
  case writeByte.writeByte =>
    rename_i firstCap firstData firstIndex firstValue firstAccess firstBacking
      secondCap secondData secondIndex secondValue firstBound secondAccess secondBacking secondBound byte
    have equal := unique_same_name before.caps unique firstCap secondCap firstAccess.1 secondAccess.1 same.1
    rw [equal] at firstBacking ⊢
    have dataEqual := Option.some.inj (firstBacking.symm.trans secondBacking)
    rw [dataEqual]

theorem step_deterministic {before first second : HiaObservedResourceHeap.State} {action : Action}
    (unique : Unique before.caps)
    (left : Step before action first) (right : Step before action second) : first = second :=
  step_deterministic_by_action unique left right rfl

theorem snoc_injective {α : Type} {left right : List α} {first second : α}
    (same : left ++ [first] = right ++ [second]) : left = right ∧ first = second := by
  have reversed : first :: left.reverse = second :: right.reverse := by
    simpa using congrArg List.reverse same
  have parts := List.cons.inj reversed
  refine ⟨?_, parts.1⟩
  simpa using congrArg List.reverse parts.2

theorem walk_deterministic_by_actions {before first second : HiaObservedResourceHeap.State}
    {leftActions rightActions : List Action}
    (unique : Unique before.caps)
    (left : Walk before leftActions first) (right : Walk before rightActions second)
    (same : leftActions = rightActions) : first = second := by
  induction left generalizing second rightActions with
  | refl =>
      cases right with
      | refl => rfl
      | next prior step => simp at same
  | next prior step ih =>
      cases right with
      | refl => simp at same
      | next otherPrior otherStep =>
          have parts := snoc_injective same
          have equal := ih otherPrior parts.1
          subst equal
          exact step_deterministic_by_action
            (HiaCapabilityBorrow.trace_unique (walk_resource_trace prior) unique) step otherStep parts.2

theorem walk_deterministic {before first second : HiaObservedResourceHeap.State}
    {actions : List Action} (unique : Unique before.caps)
    (left : Walk before actions first) (right : Walk before actions second) : first = second :=
  walk_deterministic_by_actions unique left right rfl

theorem anchored_before_is_only_endpoint
    {initial observed : HiaObservedResourceHeap.State}
    {actions : List Action} {occurrence : HiaObservedMemoryEvents.Occurrence}
    (unique : Unique initial.caps)
    (anchored : HiaObservedMemoryWalk.PhysicalAnchored initial actions occurrence)
    (walk : Walk initial (actions.take occurrence.effect) observed) :
    observed = occurrence.before.physical :=
  walk_deterministic unique walk anchored.before_prefix

theorem anchored_after_is_only_endpoint
    {initial observed : HiaObservedResourceHeap.State}
    {actions : List Action} {occurrence : HiaObservedMemoryEvents.Occurrence}
    (unique : Unique initial.caps)
    (anchored : HiaObservedMemoryWalk.PhysicalAnchored initial actions occurrence)
    (walk : Walk initial (actions.take (occurrence.effect + 1)) observed) :
    observed = occurrence.after.physical :=
  walk_deterministic unique walk anchored.after_prefix

end HiaObservedHeapDeterminism
