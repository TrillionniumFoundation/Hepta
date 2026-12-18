/- Composition of concrete operation, returned-loan call and CFG certificates.

Walks range over the recorded resource control graph. Repetition is unbounded
in this mathematical relation; scalar branch feasibility, interpreter steps,
heap execution and termination are not established by these definitions.
-/
import HiaCapabilityCalls

namespace HiaCapabilityCallCfg
open HiaCapabilityRenaming HiaCapabilityLifecycle HiaCapabilityBorrow HiaCapabilityCalls

def Safe (caps : List Capability) : Prop :=
  Closed caps ∧ Unique caps ∧ Compatible caps

theorem trace_append {before middle after : List Capability}
    (first : HiaCapabilityBorrow.Trace before middle)
    (second : HiaCapabilityBorrow.Trace middle after) :
    HiaCapabilityBorrow.Trace before after := by
  induction second with
  | refl => exact first
  | instruction _ step ih => exact HiaCapabilityBorrow.Trace.instruction ih step
  | edge _ transfer ih => exact HiaCapabilityBorrow.Trace.edge ih transfer

theorem trace_safe {before after : List Capability}
    (trace : HiaCapabilityBorrow.Trace before after) (safe : Safe before) : Safe after :=
  ⟨HiaCapabilityBorrow.trace_closed trace safe.1,
   HiaCapabilityBorrow.trace_unique trace safe.2.1,
   HiaCapabilityBorrow.trace_compatible trace safe.1 safe.2.1 safe.2.2⟩

def CertifiedCall (before after : List Capability) : Prop :=
  ∃ returned : CallReturns,
    ContextValid returned.context ∧ ReturnsValid returned ∧
    before.Perm returned.context.frame ∧ returned.callerAfter = after ∧
    HiaCapabilityBorrow.Trace returned.context.frame returned.expandedAfter

theorem call_safe {before after : List Capability}
    (call : CertifiedCall before after) (safe : Safe before) : Safe after := by
  obtain ⟨returned, _, valid, beforeFrame, returnedAfter, body⟩ := call
  obtain ⟨_, _, _, _, _, _, afterPermutation, _⟩ := valid
  have frameSafe : Safe returned.context.frame := safe_permutation beforeFrame safe
  have expandedSafe : Safe returned.expandedAfter := trace_safe body frameSafe
  have callerSafe : Safe returned.callerAfter := safe_permutation afterPermutation expandedSafe
  simpa only [returnedAfter] using callerSafe

inductive Flow : List Capability → List Capability → Prop where
  | operation {before after} : HiaCapabilityBorrow.Trace before after → Flow before after
  | call {before after} : CertifiedCall before after → Flow before after
  | edge {before after} : Transfer before after → Flow before after

theorem flow_safe {before after : List Capability}
    (flow : Flow before after) (safe : Safe before) : Safe after := by
  cases flow with
  | operation trace => exact trace_safe trace safe
  | call relation => exact call_safe relation safe
  | edge transfer =>
      exact ⟨transfer_closed transfer, transfer_unique transfer safe.2.1,
        transfer_compatible transfer safe.2.1 safe.2.2⟩

structure Node where
  block : Nat
  position : Nat
  caps : List Capability
  deriving DecidableEq

def GraphValid (graph : List (Node × Node)) : Prop :=
  ∀ edge ∈ graph, Flow edge.1.caps edge.2.caps

inductive Walk (graph : List (Node × Node)) : Nat → Node → Node → Prop where
  | refl (node) : Walk graph 0 node node
  | next {count first middle last} : Walk graph count first middle → (middle, last) ∈ graph →
      Walk graph (count + 1) first last

theorem walk_append {graph : List (Node × Node)} {left right : Nat} {before middle after : Node}
    (first : Walk graph left before middle) (second : Walk graph right middle after) :
    Walk graph (left + right) before after := by
  induction second with
  | refl => simpa using first
  | next _ member ih => simpa [Nat.add_assoc] using Walk.next (ih first) member

theorem walk_safe {graph : List (Node × Node)} {count : Nat} {before after : Node}
    (valid : GraphValid graph) (walk : Walk graph count before after)
    (safe : Safe before.caps) : Safe after.caps := by
  induction walk with
  | refl => exact safe
  | next _ member ih => exact flow_safe (valid _ member) (ih safe)

theorem repeat_cycle {graph : List (Node × Node)} {period : Nat} {node : Node}
    (cycle : Walk graph period node node) (iterations : Nat) :
    Walk graph (iterations * period) node node := by
  induction iterations with
  | zero => simpa using Walk.refl (graph := graph) node
  | succ count ih => simpa [Nat.succ_mul] using walk_append ih cycle

end HiaCapabilityCallCfg
