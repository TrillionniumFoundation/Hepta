import HiaObservedHeapDeterminism

/- Whole-list consequences of the selected heap's determinism. The existing
   physical prefix witnesses supply existence, while the initial capability
   uniqueness premise makes both recorded endpoints the only possible ones. -/
namespace HiaObservedMemoryEndpoints

open HiaCapabilityRenaming HiaCapabilityLifecycle HiaCapabilityBorrow
open HiaObservedResourceHeap HiaObservedMemoryEvents HiaObservedMemoryWalk
open HiaObservedHeapDeterminism

structure EndpointUniqueness (initial : HiaObservedResourceHeap.State)
    (actions : List HiaObservedResourceHeap.Action) (occurrence : Occurrence) : Prop where
  anchored : PhysicalAnchored initial actions occurrence
  before_unique : ∀ observed,
    Walk initial (actions.take occurrence.effect) observed → observed = occurrence.before.physical
  after_unique : ∀ observed,
    Walk initial (actions.take (occurrence.effect + 1)) observed → observed = occurrence.after.physical

theorem endpoint_uniqueness_of_anchored {initial actions occurrence}
    (unique : Unique initial.caps)
    (anchored : PhysicalAnchored initial actions occurrence) :
    EndpointUniqueness initial actions occurrence := by
  refine ⟨anchored, ?_, ?_⟩
  · intro observed walk
    exact anchored_before_is_only_endpoint unique anchored walk
  · intro observed walk
    exact anchored_after_is_only_endpoint unique anchored walk

theorem endpoint_uniqueness_of_all_anchored {initial actions occurrences}
    (unique : Unique initial.caps)
    (anchored : AllAnchored initial actions occurrences) :
    ∀ occurrence ∈ occurrences, EndpointUniqueness initial actions occurrence := by
  intro occurrence member
  exact endpoint_uniqueness_of_anchored unique (all_anchored_member anchored member)

theorem endpoint_uniqueness_from_safe_initial {initial actions occurrences}
    (safe : HiaObservedResourceHeap.Safe initial)
    (anchored : AllAnchored initial actions occurrences) :
    ∀ occurrence ∈ occurrences, EndpointUniqueness initial actions occurrence :=
  endpoint_uniqueness_of_all_anchored safe.1.2.1 anchored

theorem every_memory_event_endpoint_uniqueness
    {modulus events anchors actions occurrences initial}
    (safe : HiaObservedResourceHeap.Safe initial)
    (coverage : Covered events occurrences)
    (coupled : AllCoupled modulus events anchors actions occurrences)
    (anchored : AllAnchored initial actions occurrences)
    {event : Nat} (member : event ∈ memoryEvents events) :
    ∃ occurrence ∈ occurrences, occurrence.event = event ∧
      occurrence.Valid modulus events anchors actions ∧ EndpointUniqueness initial actions occurrence := by
  obtain ⟨occurrence, contained, same, valid, physical⟩ :=
    every_memory_event_anchored coverage coupled anchored member
  exact ⟨occurrence, contained, same, valid, endpoint_uniqueness_of_anchored safe.1.2.1 physical⟩

end HiaObservedMemoryEndpoints
