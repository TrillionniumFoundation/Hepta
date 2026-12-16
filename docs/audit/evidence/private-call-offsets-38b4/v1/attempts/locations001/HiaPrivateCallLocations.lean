import HiaPrivateCallData

namespace HiaPrivateCalls
set_option maxRecDepth 8192
set_option maxHeartbeats 400000

/- Small unsigned coordinates make the 32-bit relocation field injective.
This does not infer a source name from an unanchored byte-pattern search. -/
theorem relative_field_roundtrip (pc target : Nat)
    (siteBound : pc + 5 < modulus32) (targetBound : target < modulus32) :
    (relativeField pc target + (pc + 5)) % modulus32 = target := by
  unfold relativeField modulus32 at *
  omega

theorem relative_field_injective (pc left right : Nat)
    (siteBound : pc + 5 < modulus32)
    (leftBound : left < modulus32) (rightBound : right < modulus32)
    (same : relativeField pc left = relativeField pc right) : left = right := by
  have first := relative_field_roundtrip pc left siteBound leftBound
  have second := relative_field_roundtrip pc right siteBound rightBound
  rw [same] at first
  exact first.symm.trans second

/- Matches the captured f15 arithmetic and four low-byte stores. Both inputs
are actual text-relative positions. The object header's 64-byte offset cancels
through the two u64 wrapping subtractions before low32 is written. -/
theorem source_field_matches_relative (pc target : Nat)
    (siteBound : pc + 5 ≤ textBytes) (targetBound : target < textBytes) :
    sourceField32 pc target = relativeField pc target := by
  unfold sourceField32 subtract64 relativeField modulus32 modulus64 textBytes at *
  omega

theorem observation_fields (call : ObservedCall) (member : call ∈ observations) :
    call.pc + 5 ≤ textBytes ∧ call.target < textBytes ∧
    callField call.bytes = some (relativeField call.pc call.target) := by
  have checked := (List.all_eq_true.mp all_observed_calls_valid) call member
  cases field : callField call.bytes with
  | none => simp [validObservation, field] at checked
  | some value =>
      have valid : ObservationValid call value := by
        simpa [validObservation, field] using checked
      obtain ⟨siteBound, targetBound, _, _, exactField⟩ := valid
      refine ⟨siteBound, targetBound, ?_⟩
      simpa only [exactField] using field

/- Explicit conditional bridge: the pinned producer resolves each source call
to the same declaration's recorded start and writes the captured fixup field.
Its parser, source ordering, native compilation and byte-framing are outside
this theorem. Earlier metadata fixes the other 60 definition starts. -/
def PreservedCallRelocations (starts : String → Nat) : Prop :=
  ∀ call ∈ observations,
    starts call.callee < textBytes ∧
    callField call.bytes = some (sourceField32 call.pc (starts call.callee))

theorem actual_call_target (starts : String → Nat) (call : ObservedCall)
    (member : call ∈ observations) (preserved : PreservedCallRelocations starts) :
    starts call.callee = call.target := by
  obtain ⟨siteBound, targetBound, observed⟩ := observation_fields call member
  obtain ⟨actualBound, emitted⟩ := preserved call member
  rw [source_field_matches_relative call.pc (starts call.callee) siteBound actualBound] at emitted
  have same : relativeField call.pc (starts call.callee) = relativeField call.pc call.target :=
    Option.some.inj (emitted.symm.trans observed)
  have textSmall : textBytes < modulus32 := by decide
  exact relative_field_injective call.pc (starts call.callee) call.target
    (lt_of_le_of_lt siteBound textSmall) (lt_trans actualBound textSmall)
    (lt_trans targetBound textSmall) same

theorem actual_f32_location (starts : String → Nat) (preserved : PreservedCallRelocations starts) :
    starts "f32" = 79075 := by
  have result := actual_call_target starts f32Witness actual_new_witnesses_present.1 preserved
  simpa [f32Witness] using result

theorem actual_f33_location (starts : String → Nat) (preserved : PreservedCallRelocations starts) :
    starts "f33" = 79681 := by
  have result := actual_call_target starts f33Witness actual_new_witnesses_present.2.1 preserved
  simpa [f33Witness] using result

theorem actual_f34_location (starts : String → Nat) (preserved : PreservedCallRelocations starts) :
    starts "f34" = 106778 := by
  have result := actual_call_target starts f34Witness actual_new_witnesses_present.2.2.1 preserved
  simpa [f34Witness] using result

theorem actual_f116_location (starts : String → Nat) (preserved : PreservedCallRelocations starts) :
    starts "f116" = 220539 := by
  have result := actual_call_target starts f116Witness actual_new_witnesses_present.2.2.2 preserved
  simpa [f116Witness] using result

theorem four_private_locations (starts : String → Nat) (preserved : PreservedCallRelocations starts) :
    starts "f32" = 79075 ∧ starts "f33" = 79681 ∧ starts "f34" = 106778 ∧ starts "f116" = 220539 := by
  exact ⟨actual_f32_location starts preserved, actual_f33_location starts preserved,
    actual_f34_location starts preserved, actual_f116_location starts preserved⟩

#print axioms relative_field_roundtrip
#print axioms relative_field_injective
#print axioms source_field_matches_relative
#print axioms observation_fields
#print axioms actual_call_target
#print axioms actual_f32_location
#print axioms actual_f33_location
#print axioms actual_f34_location
#print axioms actual_f116_location
#print axioms four_private_locations
end HiaPrivateCalls
