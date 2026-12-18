/- Concrete call-context certificates over the existing capability relation.

Parameter bindings may alias when both permissions are read-only. Fresh local
declarations remain injective and disjoint from the caller frame. These
definitions concern recorded checker states; they do not define heap execution,
stack execution, termination or machine-code refinement.
-/
import HiaCapabilityBorrow

namespace HiaCapabilityCalls
open HiaCapabilityRenaming HiaCapabilityLifecycle HiaCapabilityBorrow

theorem path_permutation {before after : List Capability} (permutation : before.Perm after)
    {child parent : Nat} (path : ParentPath before child parent) : ParentPath after child parent := by
  induction path with
  | edge childMember parentMember relation =>
      exact ParentPath.edge (permutation.mem_iff.mp childMember)
        (permutation.mem_iff.mp parentMember) relation
  | trans left right ihLeft ihRight => exact ParentPath.trans ihLeft ihRight

theorem closed_permutation {before after : List Capability} (permutation : before.Perm after)
    (closed : Closed before) : Closed after := by
  intro c member
  obtain ⟨⟨root, rootMember, rootName⟩, parents⟩ := closed c (permutation.mem_iff.mpr member)
  constructor
  · exact ⟨root, permutation.mem_iff.mp rootMember, rootName⟩
  · intro parent relation
    obtain ⟨value, parentMember, parentName⟩ := parents parent relation
    exact ⟨value, permutation.mem_iff.mp parentMember, parentName⟩

theorem unique_permutation {before after : List Capability} (permutation : before.Perm after)
    (unique : Unique before) : Unique after :=
  (List.Perm.nodup_iff (List.Perm.map Capability.name permutation)).mp unique

theorem compatible_permutation {before after : List Capability} (permutation : before.Perm after)
    (compatible : Compatible before) : Compatible after := by
  intro a memberA b memberB root mutable
  rcases compatible a (permutation.mem_iff.mpr memberA) b
      (permutation.mem_iff.mpr memberB) root mutable with same | forward | reverse
  · exact Or.inl same
  · exact Or.inr (Or.inl (path_permutation permutation forward))
  · exact Or.inr (Or.inr (path_permutation permutation reverse))

theorem safe_permutation {before after : List Capability} (permutation : before.Perm after)
    (safe : Closed before ∧ Unique before ∧ Compatible before) :
    Closed after ∧ Unique after ∧ Compatible after :=
  ⟨closed_permutation permutation safe.1, unique_permutation permutation safe.2.1,
    compatible_permutation permutation safe.2.2⟩

structure ParameterBinding where
  formal : Nat
  kind : Nat
  actual : Capability
  deriving DecidableEq

def Ready (frame : List Capability) (bindings : List ParameterBinding) : Prop :=
  (bindings.map ParameterBinding.formal).Nodup ∧
  (∀ binding ∈ bindings, (binding.kind = 2 ∨ binding.kind = 3) ∧
    (binding.kind = binding.actual.kind ∨ binding.kind = 2 ∧ binding.actual.kind = 3) ∧
    Access frame binding.actual (binding.kind == 3)) ∧
  (∀ a ∈ bindings, ∀ b ∈ bindings, a.formal ≠ b.formal →
    a.actual.root = b.actual.root → a.kind = 2 ∧ b.kind = 2)

def FramePreserved (frame state : List Capability) : Prop :=
  ∀ c ∈ frame, c ∈ state

def LocalNamesFresh (frame : List Capability) (names : List (Nat × Nat)) : Prop :=
  (names.map Prod.fst).Nodup ∧ (names.map Prod.snd).Nodup ∧
  (∀ pair ∈ names, Fresh frame pair.2)

def lookupName : List (Nat × Nat) → Nat → Option Nat
  | [], _ => none
  | (key, value) :: rest, name => if name = key then some value else lookupName rest name

def lookupOrigin : List (Nat × Option Nat) → Nat → Option (Option Nat)
  | [], _ => none
  | (key, value) :: rest, name => if name = key then some value else lookupOrigin rest name

def projectCapability (names roots : List (Nat × Nat)) (origins : List (Nat × Option Nat))
    (c : Capability) : Option Capability := do
  let name ← lookupName names c.name
  let root ← lookupName roots c.root
  let parent ← match c.parent with
    | none => some none
    | some value => (lookupName names value).map some
  let origin ← match c.origin with
    | none => some none
    | some value => lookupOrigin origins value
  pure ⟨name, root, parent, c.kind, c.external, origin⟩

def projectWorld (names roots : List (Nat × Nat)) (origins : List (Nat × Option Nat))
    (frame localState : List Capability) : Option (List Capability) := do
  let projected ← (localState.filter (fun c => !c.external)).mapM (projectCapability names roots origins)
  pure (projected ++ frame)

def formalView (binding : ParameterBinding) : Capability :=
  ⟨binding.formal, binding.formal, none, binding.kind, true, some binding.formal⟩

def ParametersPreserved (bindings : List ParameterBinding) (state : List Capability) : Prop :=
  state.filter Capability.external = (bindings.reverse.map formalView)

structure CallContext where
  frame : List Capability
  bindings : List ParameterBinding
  names : List (Nat × Nat)
  roots : List (Nat × Nat)
  origins : List (Nat × Option Nat)
  locals : List (Nat × Nat)
  prefixes : List (List Capability × List Capability)
  beforeReturn : List Capability
  afterBody : List Capability
  deriving DecidableEq

def ContextValid (context : CallContext) : Prop :=
  Ready context.frame context.bindings ∧
  LocalNamesFresh context.frame context.locals ∧
  (context.names.map Prod.fst).Nodup ∧
  (context.roots.map Prod.fst).Nodup ∧
  (context.origins.map Prod.fst).Nodup ∧
  context.names = context.bindings.map (fun b => (b.formal, b.actual.name)) ++ context.locals ∧
  context.roots = context.bindings.map (fun b => (b.formal, b.actual.root)) ++ context.locals ∧
  context.origins.Perm (context.bindings.map (fun b => (b.formal, b.actual.origin))) ∧
  context.prefixes.getLast? = some (context.beforeReturn, context.afterBody) ∧
  (∀ observed ∈ context.prefixes, ParametersPreserved context.bindings observed.1 ∧
    projectWorld context.names context.roots context.origins context.frame observed.1 = some observed.2 ∧
    FramePreserved context.frame observed.2)

structure ReturnWitness where
  context : CallContext
  binding : ParameterBinding
  origin : Nat
  kind : Nat
  value : Capability
  callerResult : Capability
  expandedResult : Capability
  forwarded : Bool
  deriving DecidableEq

def ReturnValid (returned : ReturnWitness) : Prop :=
  returned.binding ∈ returned.context.bindings ∧
  returned.binding.formal = returned.origin ∧
  returned.value ∈ returned.context.beforeReturn ∧
  returned.value.kind = returned.kind ∧
  (returned.kind = 2 ∨ returned.kind = 3) ∧
  (returned.kind = 3 → returned.binding.kind = 3) ∧
  returned.value.origin = some returned.origin ∧
  returned.value.root = returned.origin ∧
  returned.forwarded = returned.value.external ∧
  ((returned.value.external = true ∧ returned.value.name = returned.origin ∧
      returned.value.parent = none) ∨
    (returned.value.external = false ∧ returned.value.parent = some returned.origin)) ∧
  Childless returned.context.beforeReturn returned.value.name ∧
  Fresh returned.context.frame returned.callerResult.name ∧
  returned.callerResult = loan returned.binding.actual returned.callerResult.name returned.kind ∧
  returned.expandedResult = returned.callerResult

structure CallReturns where
  context : CallContext
  returns : List ReturnWitness
  finished : List Capability
  callerAfter : List Capability
  expandedAfter : List Capability
  deriving DecidableEq

def ReturnsValid (returned : CallReturns) : Prop :=
  (∀ value ∈ returned.returns, value.context = returned.context ∧ ReturnValid value) ∧
  (returned.returns.map (fun value => value.value.name)).Nodup ∧
  (returned.returns.map (fun value => value.callerResult.name)).Nodup ∧
  returned.finished = returned.context.beforeReturn.filter
    (fun c => !(returned.returns.map (fun value => value.value.name)).contains c.name) ∧
  (∀ c ∈ returned.finished, c.external = true) ∧
  returned.callerAfter.Perm (returned.returns.map ReturnWitness.callerResult ++ returned.context.frame) ∧
  returned.expandedAfter.Perm returned.callerAfter ∧
  FramePreserved returned.context.frame returned.expandedAfter

end HiaCapabilityCalls
