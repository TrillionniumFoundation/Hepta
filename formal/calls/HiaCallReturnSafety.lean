import HiaCapabilityCalls

/- Compositional returned-loan safety over the existing capability model.
   The construction uses only pre-state guards and the accepted return relation.
   It produces a Borrow.Trace for an arbitrary list of returned capabilities.
   Parser, production-checker and machine refinement are separate obligations. -/
namespace HiaCallReturnSafety

open HiaCapabilityRenaming HiaCapabilityLifecycle HiaCapabilityBorrow HiaCapabilityCalls

def Safe (caps : List Capability) : Prop :=
  Closed caps ∧ Unique caps ∧ Compatible caps

theorem map_nodup_injective {α β : Type} (f : α → β) {values : List α}
    (unique : (values.map f).Nodup) {a b : α}
    (memberA : a ∈ values) (memberB : b ∈ values) (same : f a = f b) : a = b := by
  induction values with
  | nil => cases memberA
  | cons head rest ih =>
      have separated : f head ∉ rest.map f ∧ (rest.map f).Nodup := by
        simpa only [List.map_cons, List.nodup_cons] using unique
      rcases List.mem_cons.mp memberA with atHead | inTail
      · rcases List.mem_cons.mp memberB with atHeadB | inTailB
        · exact atHead.trans atHeadB.symm
        · exact False.elim (separated.1 (List.mem_map.mpr
            ⟨b, inTailB, same.symm.trans (congrArg f atHead)⟩))
      · rcases List.mem_cons.mp memberB with atHeadB | inTailB
        · exact False.elim (separated.1 (List.mem_map.mpr
            ⟨a, inTail, same.trans (congrArg f atHeadB)⟩))
        · exact ih separated.2 inTail inTailB

theorem access_borrow_guard {caps : List Capability} {source : Capability}
    {kind : Nat} {write : Bool} (compatible : Compatible caps)
    (access : Access caps source write) (mutable : kind = 3 → source.kind = 3) :
    BorrowGuard caps source kind := by
  intro other member roots permission
  have conflict : source.kind = 3 ∨ other.kind = 3 :=
    permission.elim (fun h => Or.inl (mutable h)) Or.inr
  rcases compatible source access.1 other member roots.symm conflict with same | forward | reverse
  · exact Or.inl same
  · exact Or.inr forward
  · exact False.elim (ancestor_blocks_access reverse access)

structure Request where
  source : Capability
  name : Nat
  kind : Nat
  deriving DecidableEq

def requested (request : Request) : Capability :=
  loan request.source request.name request.kind

def BatchReady (frame : List Capability) (requests : List Request) : Prop :=
  (requests.map Request.name).Nodup ∧
  (∀ request ∈ requests, request.source ∈ frame ∧ Fresh frame request.name ∧
    (request.kind = 2 ∨ request.kind = 3) ∧
    (request.source.kind = 2 ∨ request.source.kind = 3) ∧
    (request.kind = 3 → request.source.kind = 3) ∧
    BorrowGuard frame request.source request.kind) ∧
  (∀ a ∈ requests, ∀ b ∈ requests, a ≠ b → a.source.root = b.source.root →
    a.kind = 2 ∧ b.kind = 2)

theorem batch_trace {frame : List Capability} {requests : List Request}
    (ready : BatchReady frame requests) :
    HiaCapabilityBorrow.Trace frame (requests.map requested ++ frame) := by
  induction requests with
  | nil => exact HiaCapabilityBorrow.Trace.refl frame
  | cons request rest ih =>
      rcases ready with ⟨unique, all, pairs⟩
      have separated : request.name ∉ rest.map Request.name ∧
          (rest.map Request.name).Nodup := by
        simpa only [List.map_cons, List.nodup_cons] using unique
      have earlier : HiaCapabilityBorrow.Trace frame (rest.map requested ++ frame) :=
        ih ⟨separated.2, fun r hr => all r (List.mem_cons_of_mem _ hr),
          fun a ha b hb => pairs a (List.mem_cons_of_mem _ ha) b (List.mem_cons_of_mem _ hb)⟩
      rcases all request (by simp) with ⟨member, fresh, kind, sourceKind, mutable, guard⟩
      have included : ∀ c ∈ frame, c ∈ rest.map requested ++ frame :=
        fun _ hc => List.mem_append.mpr (Or.inr hc)
      have newFresh : Fresh (rest.map requested ++ frame) request.name := by
        intro c hc same
        rcases List.mem_append.mp hc with added | retained
        · obtain ⟨r, hr, rfl⟩ := List.mem_map.mp added
          exact separated.1 (List.mem_map.mpr ⟨r, hr, same⟩)
        · exact fresh c retained same
      have newGuard : BorrowGuard (rest.map requested ++ frame) request.source request.kind := by
        intro c hc roots permission
        rcases List.mem_append.mp hc with added | retained
        · obtain ⟨r, hr, rfl⟩ := List.mem_map.mp added
          have different : request ≠ r := by
            intro same
            exact separated.1 (List.mem_map.mpr ⟨r, hr, (congrArg Request.name same).symm⟩)
          have reads := pairs request (by simp) r (List.mem_cons_of_mem _ hr) different roots.symm
          simp only [requested, loan] at permission
          rcases permission with left | right
          · simp [reads.1] at left
          · simp [reads.2] at right
        · rcases guard c retained roots permission with same | path
          · exact Or.inl same
          · exact Or.inr (path_mono included path)
      have step : HiaCapabilityBorrow.Step (rest.map requested ++ frame)
          (requested request :: (rest.map requested ++ frame)) := by
        rcases kind with shared | exclusive
        · rw [requested, shared]
          exact HiaCapabilityBorrow.Step.borrowRead (included _ member) newFresh
            (Or.inr sourceKind) (by simpa only [shared] using newGuard)
        · rw [requested, exclusive]
          exact HiaCapabilityBorrow.Step.borrowMut (included _ member) newFresh
            (Or.inr (mutable exclusive)) (by simpa only [exclusive] using newGuard)
      exact HiaCapabilityBorrow.Trace.instruction earlier step

theorem batch_safe {frame : List Capability} {requests : List Request}
    (ready : BatchReady frame requests) (safe : Safe frame) :
    Safe (requests.map requested ++ frame) :=
  ⟨HiaCapabilityBorrow.trace_closed (batch_trace ready) safe.1,
   HiaCapabilityBorrow.trace_unique (batch_trace ready) safe.2.1,
   HiaCapabilityBorrow.trace_compatible (batch_trace ready) safe.1 safe.2.1 safe.2.2⟩

def returnRequest (returned : ReturnWitness) : Request :=
  ⟨returned.binding.actual, returned.callerResult.name, returned.kind⟩

theorem shared_returns_read {returned : CallReturns}
    (ready : Ready returned.context.frame returned.context.bindings)
    (valid : ReturnsValid returned)
    (compatible : Compatible returned.context.beforeReturn)
    {a b : ReturnWitness} (memberA : a ∈ returned.returns) (memberB : b ∈ returned.returns)
    (different : a ≠ b) (roots : a.binding.actual.root = b.binding.actual.root) :
    a.kind = 2 ∧ b.kind = 2 := by
  rcases valid.1 a memberA with ⟨contextA, validA⟩
  rcases valid.1 b memberB with ⟨contextB, validB⟩
  rcases validA with ⟨bindingA, formalA, valueA, valueKindA, kindA, mutableA,
    _, rootA, _, _, childlessA, _, _, _⟩
  rcases validB with ⟨bindingB, formalB, valueB, valueKindB, kindB, mutableB,
    _, rootB, _, _, childlessB, _, _, _⟩
  rw [contextA] at bindingA valueA childlessA
  rw [contextB] at bindingB valueB childlessB
  have noMutable : ¬ (a.kind = 3 ∨ b.kind = 3) := by
    intro mutation
    by_cases formals : a.binding.formal = b.binding.formal
    · have sameRoots : a.value.root = b.value.root :=
        rootA.trans (formalA.symm.trans (formals.trans (formalB.trans rootB.symm)))
      have conflict : a.value.kind = 3 ∨ b.value.kind = 3 :=
        mutation.elim (fun h => Or.inl (valueKindA.trans h))
          (fun h => Or.inr (valueKindB.trans h))
      rcases compatible a.value valueA b.value valueB sameRoots conflict with same | path | path
      · exact different (map_nodup_injective (fun r : ReturnWitness => r.value.name)
          valid.2.1 memberA memberB same)
      · obtain ⟨child, member, parent⟩ := path_last_child path
        exact childlessB child member parent
      · obtain ⟨child, member, parent⟩ := path_last_child path
        exact childlessA child member parent
    · have shared := ready.2.2 a.binding bindingA b.binding bindingB formals roots
      rcases mutation with left | right
      · have impossible := mutableA left
        simp [shared.1] at impossible
      · have impossible := mutableB right
        simp [shared.2] at impossible
  rcases kindA with sharedA | exclusiveA
  · rcases kindB with sharedB | exclusiveB
    · exact ⟨sharedA, sharedB⟩
    · exact False.elim (noMutable (Or.inr exclusiveB))
  · exact False.elim (noMutable (Or.inl exclusiveA))

theorem returned_batch_ready {returned : CallReturns}
    (ready : Ready returned.context.frame returned.context.bindings)
    (valid : ReturnsValid returned)
    (frameCompatible : Compatible returned.context.frame)
    (calleeCompatible : Compatible returned.context.beforeReturn) :
    BatchReady returned.context.frame (returned.returns.map returnRequest) := by
  refine ⟨?_, ?_, ?_⟩
  · simpa only [List.map_map, returnRequest] using valid.2.2.1
  · intro request member
    obtain ⟨value, valueMember, rfl⟩ := List.mem_map.mp member
    rcases valid.1 value valueMember with ⟨context, checked⟩
    rcases checked with ⟨binding, _, _, _, kind, mutable, _, _, _, _, _, fresh, _, _⟩
    rw [context] at binding fresh
    rcases ready.2.1 value.binding binding with ⟨bindingKind, permission, access⟩
    have sourceKind : value.binding.actual.kind = 2 ∨ value.binding.actual.kind = 3 := by
      rcases permission with same | readOnly
      · exact bindingKind.elim (fun h => Or.inl (same.symm.trans h))
          (fun h => Or.inr (same.symm.trans h))
      · exact Or.inr readOnly.2
    have sourceMutable : value.kind = 3 → value.binding.actual.kind = 3 := by
      intro selected
      have bindingMutable := mutable selected
      rcases permission with same | readOnly
      · exact same.symm.trans bindingMutable
      · simp [readOnly.1] at bindingMutable
    exact ⟨access.1, fresh, kind, sourceKind, sourceMutable,
      access_borrow_guard frameCompatible access sourceMutable⟩
  · intro a memberA b memberB different roots
    obtain ⟨left, leftMember, rfl⟩ := List.mem_map.mp memberA
    obtain ⟨right, rightMember, rfl⟩ := List.mem_map.mp memberB
    exact shared_returns_read ready valid calleeCompatible leftMember rightMember
      (fun same => different (congrArg returnRequest same)) roots

theorem returned_trace {returned : CallReturns}
    (ready : Ready returned.context.frame returned.context.bindings)
    (valid : ReturnsValid returned)
    (frameCompatible : Compatible returned.context.frame)
    (calleeCompatible : Compatible returned.context.beforeReturn) :
    HiaCapabilityBorrow.Trace returned.context.frame
      (returned.returns.map ReturnWitness.callerResult ++ returned.context.frame) := by
  have trace := batch_trace (returned_batch_ready ready valid frameCompatible calleeCompatible)
  have same : (returned.returns.map returnRequest).map requested =
      returned.returns.map ReturnWitness.callerResult := by
    rw [List.map_map]
    apply List.map_congr_left
    intro value member
    have checked := (valid.1 value member).2
    rcases checked with ⟨_, _, _, _, _, _, _, _, _, _, _, _, result, _⟩
    exact result.symm
  rw [same] at trace
  exact trace

theorem caller_after_safe {returned : CallReturns}
    (ready : Ready returned.context.frame returned.context.bindings)
    (valid : ReturnsValid returned) (safe : Safe returned.context.frame)
    (calleeCompatible : Compatible returned.context.beforeReturn) : Safe returned.callerAfter := by
  have trace := returned_trace ready valid safe.2.2 calleeCompatible
  have finalSafe : Safe (returned.returns.map ReturnWitness.callerResult ++ returned.context.frame) :=
    ⟨HiaCapabilityBorrow.trace_closed trace safe.1,
     HiaCapabilityBorrow.trace_unique trace safe.2.1,
     HiaCapabilityBorrow.trace_compatible trace safe.1 safe.2.1 safe.2.2⟩
  exact safe_permutation valid.2.2.2.2.2.1.symm finalSafe

theorem expanded_after_safe {returned : CallReturns}
    (ready : Ready returned.context.frame returned.context.bindings)
    (valid : ReturnsValid returned) (safe : Safe returned.context.frame)
    (calleeCompatible : Compatible returned.context.beforeReturn) : Safe returned.expandedAfter :=
  safe_permutation valid.2.2.2.2.2.2.1.symm
    (caller_after_safe ready valid safe calleeCompatible)

end HiaCallReturnSafety
