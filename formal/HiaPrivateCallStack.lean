import Lean.Elab.Tactic.Omega

set_option pp.width 1000

/-!
A mathematical model of the physical stack reserve required by the private
Core calling convention.  This file does not supply x86 instruction semantics,
a loader theorem, or a proof that every generated caller establishes the
initial mapping.  The byte recognizers below only recognize finite patterns.
-/
namespace HiaPrivateCallStack

def wordLimit : Nat := 18446744073709551616

/-- At a function body, one additional physical return-address word is
reserved outside the remaining logical stack allowance. -/
def BodyReady (low high sp remaining : Nat) : Prop :=
  low + remaining + 8 ≤ sp ∧ sp ≤ high ∧
  high ≤ wordLimit ∧ sp < wordLimit

/-- E8 has already written the return address before the callee guard runs. -/
def EntryReady (low high entry remaining : Nat) : Prop :=
  low + remaining ≤ entry ∧ entry + 8 ≤ high ∧ high ≤ wordLimit

def packBudget (remaining depth : Nat) : Nat := 512 * remaining + depth
def frameCharge (frame : Nat) : Nat := 512 * (frame + 16) + 1

theorem call_window (low high sp remaining : Nat)
    (h : BodyReady low high sp remaining) :
    low ≤ sp - 8 ∧ sp - 8 + 8 ≤ high ∧ sp - 8 + 8 = sp := by
  unfold BodyReady at h
  omega

theorem call_preserves_entry (low high sp remaining : Nat)
    (h : BodyReady low high sp remaining) :
    EntryReady low high (sp - 8) remaining := by
  unfold BodyReady at h
  unfold EntryReady
  omega

theorem prologue_restores_reserve (low high entry remaining frame : Nat)
    (h : EntryReady low high entry remaining)
    (accepted : frame + 16 ≤ remaining) :
    BodyReady low high (entry - 8 - frame) (remaining - (frame + 16)) := by
  unfold EntryReady at h
  unfold BodyReady
  omega

theorem accepted_frame_is_mapped (low high entry remaining frame : Nat)
    (h : EntryReady low high entry remaining)
    (accepted : frame + 16 ≤ remaining) :
    low ≤ entry - 8 - frame ∧ entry ≤ high ∧
    entry - 8 - frame + frame + 8 = entry := by
  unfold EntryReady at h
  omega

theorem frame_slot_is_mapped (low high entry remaining frame offset : Nat)
    (h : EntryReady low high entry remaining)
    (accepted : frame + 16 ≤ remaining)
    (lower : 8 ≤ offset) (upper : offset ≤ frame) :
    low ≤ entry - 8 - offset ∧ entry - 8 - offset + 8 ≤ high ∧
    entry - 8 - frame ≤ entry - 8 - offset ∧
    entry - 8 - offset + 8 ≤ entry - 8 := by
  unfold EntryReady at h
  omega

theorem saved_rbp_word_is_mapped (low high entry remaining frame : Nat)
    (h : EntryReady low high entry remaining)
    (accepted : frame + 16 ≤ remaining) :
    low ≤ entry - 8 ∧ entry - 8 + 8 ≤ high := by
  unfold EntryReady at h
  omega

theorem header_words_are_mapped (low high entry remaining frame : Nat)
    (h : EntryReady low high entry remaining)
    (accepted : frame + 16 ≤ remaining) (header : 16 ≤ frame) :
    low ≤ entry - 8 - 16 ∧ entry - 8 - 16 + 8 ≤ high ∧
    low ≤ entry - 8 - 8 ∧ entry - 8 - 8 + 8 ≤ high := by
  unfold EntryReady at h
  omega

theorem inadequate_reserve_counterexample (reserve : Nat) (small : reserve < 8) :
    4096 + reserve - 8 < 4096 := by
  omega

theorem packed_guard_exact (remaining depth frame : Nat) (bounded : depth < 512) :
    ((packBudget remaining depth) % 512 ≠ 0 ∧
      frameCharge frame ≤ packBudget remaining depth) ↔
    (1 ≤ depth ∧ frame + 16 ≤ remaining) := by
  unfold packBudget frameCharge
  omega

theorem packed_debit_exact (remaining depth frame : Nat)
    (depthPositive : 1 ≤ depth)
    (accepted : frame + 16 ≤ remaining) :
    packBudget remaining depth - frameCharge frame =
      packBudget (remaining - (frame + 16)) (depth - 1) := by
  unfold packBudget frameCharge
  omega

theorem budget_fits_u64 (remaining depth : Nat)
    (stackBound : remaining ≤ 6291456) (depthBound : depth < 512) :
    packBudget remaining depth < wordLimit := by
  unfold packBudget wordLimit
  omega

theorem charge_fits_positive_imm32 (frame : Nat) (bounded : frame ≤ 33424) :
    0 < frameCharge frame ∧ frameCharge frame < 2147483648 := by
  unfold frameCharge
  omega

/-- This is numerical stack-pointer restoration from the callee's frame base.
It does not prove preservation of the saved caller RBP value or return address.
Those memory-integrity and instruction-semantics obligations are separate. -/
theorem frame_base_return_arithmetic (sp frameBase : Nat) (eight : 16 ≤ sp)
    (frameEstablished : frameBase = sp - 16) :
    frameBase + 16 = sp := by
  omega

abbrev Byte := Fin 256

structure Cell where
  value : Byte
  readable : Bool
  writable : Bool

abbrev Memory := Nat → Option Cell

def MappedReadWrite (memory : Memory) (low high : Nat) : Prop :=
  ∀ address, low ≤ address ∧ address < high →
    ∃ cell, memory address = some cell ∧
      cell.readable = true ∧ cell.writable = true

/-- This model updates values only in already present cells.  It does not
grant permissions or allocate a missing page. -/
def storeEight (memory : Memory) (base : Nat) (bytes : Nat → Byte) : Memory :=
  fun address =>
    if base ≤ address ∧ address < base + 8 then
      (memory address).map (fun cell => { cell with value := bytes (address - base) })
    else memory address

def littleEndianByte (word index : Nat) : Byte :=
  ⟨(word / 256 ^ index) % 256, Nat.mod_lt _ (by decide)⟩

theorem store_outside_unchanged (memory : Memory) (base address : Nat)
    (bytes : Nat → Byte) (outside : ¬ (base ≤ address ∧ address < base + 8)) :
    storeEight memory base bytes address = memory address := by
  simp [storeEight, outside]

theorem store_preserves_mapping (memory : Memory) (base low high : Nat)
    (bytes : Nat → Byte) (mapped : MappedReadWrite memory low high) :
    MappedReadWrite (storeEight memory base bytes) low high := by
  intro address range
  obtain ⟨cell, present, readable, writable⟩ := mapped address range
  by_cases inside : base ≤ address ∧ address < base + 8
  · refine ⟨{ cell with value := bytes (address - base) }, ?_, readable, writable⟩
    simp [storeEight, inside, present]
  · refine ⟨cell, ?_, readable, writable⟩
    simp [storeEight, inside, present]

theorem call_model_effect_is_safe (memory : Memory)
    (low high sp remaining pc : Nat)
    (ready : BodyReady low high sp remaining)
    (mapped : MappedReadWrite memory low high)
    (returnFits : pc + 5 < wordLimit) :
    (∀ index, index < 8 →
      ∃ cell, memory (sp - 8 + index) = some cell ∧
        cell.readable = true ∧ cell.writable = true) ∧
    MappedReadWrite
      (storeEight memory (sp - 8) (littleEndianByte (pc + 5))) low high ∧
    (∀ address, sp ≤ address →
      storeEight memory (sp - 8) (littleEndianByte (pc + 5)) address =
        memory address) ∧
    pc + 5 < wordLimit := by
  have window := call_window low high sp remaining ready
  refine ⟨?_, store_preserves_mapping memory (sp - 8) low high
    (littleEndianByte (pc + 5)) mapped, ?_, returnFits⟩
  · intro index bounded
    apply mapped
    omega
  · intro address afterCallerSp
    apply store_outside_unchanged
    omega

/-- Recognition is deliberately separate from instruction execution.
The loaded-image affine relation and ISA semantics are external premises. -/
def little32 (a b c d : Nat) : Nat := a + 256 * b + 65536 * c + 16777216 * d

def decodeRel32 (bytes : List Nat) : Option Int :=
  match bytes with
  | [0xe8, a, b, c, d] =>
    if a < 256 ∧ b < 256 ∧ c < 256 ∧ d < 256 then
      let value := little32 a b c d
      some (if value < 2147483648 then Int.ofNat value
            else Int.ofNat value - 4294967296)
    else none
  | _ => none

/-- The accepted immediate is nonnegative after signed extension.
Strict positivity of actual frame charges is proved separately. -/
def decodeGuardCharge (bytes : List Nat) : Option Nat :=
  match bytes with
  | [0xf7, 0xc2, 0xff, 0x01, 0, 0, 0x74, 0x09,
     0x48, 0x81, 0xfa, a, b, c, d, 0x73, 0x02, 0x0f, 0x0b,
     0x48, 0x81, 0xea, e, f, g, h] =>
    if a < 256 ∧ b < 256 ∧ c < 256 ∧ d < 256 ∧
       e = a ∧ f = b ∧ g = c ∧ h = d ∧
       little32 a b c d < 2147483648 then some (little32 a b c d)
    else none
  | _ => none

theorem sample_call_displacement :
    decodeRel32 [0xe8, 0xd4, 0x93, 0x01, 0] = some 103380 := by
  decide

theorem sample_file_offset_target : (232 : Nat) + 5 + 103380 = 103617 := by
  decide

theorem sample_guard_charge :
    decodeGuardCharge
      [0xf7, 0xc2, 0xff, 0x01, 0, 0, 0x74, 0x09,
       0x48, 0x81, 0xfa, 0x01, 0x80, 0x0a, 0,
       0x73, 0x02, 0x0f, 0x0b, 0x48, 0x81, 0xea,
       0x01, 0x80, 0x0a, 0] = some (frameCharge 1328) := by
  decide

/-- A file-relative target becomes a loaded target only if the loader supplies
a common affine origin, with no wrap.  No loader is modeled here. -/
theorem affine_loaded_target (origin callFile targetFile displacement : Nat)
    (relative : callFile + 5 + displacement = targetFile)
    (mapped : origin + targetFile < wordLimit) :
    origin + callFile + 5 + displacement = origin + targetFile ∧
    origin + callFile + 5 + displacement < wordLimit := by
  omega

end HiaPrivateCallStack

#print axioms HiaPrivateCallStack.call_window
#print axioms HiaPrivateCallStack.call_preserves_entry
#print axioms HiaPrivateCallStack.prologue_restores_reserve
#print axioms HiaPrivateCallStack.accepted_frame_is_mapped
#print axioms HiaPrivateCallStack.frame_slot_is_mapped
#print axioms HiaPrivateCallStack.saved_rbp_word_is_mapped
#print axioms HiaPrivateCallStack.header_words_are_mapped
#print axioms HiaPrivateCallStack.inadequate_reserve_counterexample
#print axioms HiaPrivateCallStack.packed_guard_exact
#print axioms HiaPrivateCallStack.packed_debit_exact
#print axioms HiaPrivateCallStack.budget_fits_u64
#print axioms HiaPrivateCallStack.charge_fits_positive_imm32
#print axioms HiaPrivateCallStack.frame_base_return_arithmetic
#print axioms HiaPrivateCallStack.store_outside_unchanged
#print axioms HiaPrivateCallStack.store_preserves_mapping
#print axioms HiaPrivateCallStack.call_model_effect_is_safe
#print axioms HiaPrivateCallStack.sample_call_displacement
#print axioms HiaPrivateCallStack.sample_file_offset_target
#print axioms HiaPrivateCallStack.sample_guard_charge
#print axioms HiaPrivateCallStack.affine_loaded_target
