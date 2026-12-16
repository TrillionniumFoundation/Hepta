import Lean.Elab.Tactic.Omega

/- Exact call bytes from complete, separately pinned original caller ranges.
The byte-framing reader and source-call association are explicit trusted
bridges. These values do not execute machine code or prove compiler correctness.
-/
namespace HiaPrivateCalls
set_option maxRecDepth 8192
set_option maxHeartbeats 400000

def modulus32 : Nat := 4294967296
def modulus64 : Nat := 18446744073709551616
def textBytes : Nat := 263382

structure ObservedCall where
  caller : String
  callee : String
  pc : Nat
  bytes : List Nat
  target : Nat
  deriving DecidableEq, Repr

def callField : List Nat → Option Nat
  | [232, a, b, c, d] =>
      if a < 256 ∧ b < 256 ∧ c < 256 ∧ d < 256
      then some (a + 256*b + 65536*c + 16777216*d) else none
  | _ => none

def signed32 (field : Nat) : Int :=
  if field < 2147483648 then Int.ofNat field else Int.ofNat field - Int.ofNat modulus32

def signedTarget (pc field : Nat) : Int := Int.ofNat (pc + 5) + signed32 field

def relativeField (pc target : Nat) : Nat := (target + modulus32 - (pc + 5)) % modulus32

def subtract64 (left right : Nat) : Nat := (left + modulus64 - right) % modulus64

/- The actual f15 fixup writes four low bytes of two wrapping subtractions.
The object header is 64 bytes and the immediate starts one byte after E8. -/
def sourceField32 (pc target : Nat) : Nat :=
  (subtract64 (subtract64 (64 + target) (64 + pc + 1)) 4) % modulus32

def ObservationValid (call : ObservedCall) (field : Nat) : Prop :=
  call.pc + 5 ≤ textBytes ∧ call.target < textBytes ∧ field < modulus32 ∧
  signedTarget call.pc field = Int.ofNat call.target ∧ relativeField call.pc call.target = field

instance (call : ObservedCall) (field : Nat) : Decidable (ObservationValid call field) := by
  unfold ObservationValid
  infer_instance

def validObservation (call : ObservedCall) : Bool :=
  match callField call.bytes with
  | none => false
  | some field => decide (ObservationValid call field)

def observations : List ObservedCall := [
  { caller := "f27", callee := "f116", pc := 54349, bytes := [232, 41, 137, 2, 0], target := 220539 },
  { caller := "f27", callee := "f118", pc := 54824, bytes := [232, 197, 168, 2, 0], target := 229106 },
  { caller := "f27", callee := "f37", pc := 54946, bytes := [232, 110, 231, 0, 0], target := 114197 },
  { caller := "f27", callee := "f110", pc := 55213, bytes := [232, 139, 24, 2, 0], target := 192573 },
  { caller := "f27", callee := "f30", pc := 55786, bytes := [232, 186, 4, 0, 0], target := 57001 },
  { caller := "f30", callee := "f38", pc := 57341, bytes := [232, 205, 222, 0, 0], target := 114383 },
  { caller := "f30", callee := "f36", pc := 59377, bytes := [232, 139, 208, 0, 0], target := 112769 },
  { caller := "f30", callee := "f38", pc := 59567, bytes := [232, 27, 214, 0, 0], target := 114383 },
  { caller := "f30", callee := "f38", pc := 60117, bytes := [232, 245, 211, 0, 0], target := 114383 },
  { caller := "f30", callee := "f38", pc := 60213, bytes := [232, 149, 211, 0, 0], target := 114383 },
  { caller := "f30", callee := "f38", pc := 61736, bytes := [232, 162, 205, 0, 0], target := 114383 },
  { caller := "f30", callee := "f38", pc := 61890, bytes := [232, 8, 205, 0, 0], target := 114383 },
  { caller := "f30", callee := "f32", pc := 63283, bytes := [232, 171, 61, 0, 0], target := 79075 },
  { caller := "f30", callee := "f38", pc := 64163, bytes := [232, 39, 196, 0, 0], target := 114383 },
  { caller := "f30", callee := "f38", pc := 64317, bytes := [232, 141, 195, 0, 0], target := 114383 },
  { caller := "f30", callee := "f31", pc := 65989, bytes := [232, 215, 34, 0, 0], target := 74913 },
  { caller := "f30", callee := "f38", pc := 66119, bytes := [232, 131, 188, 0, 0], target := 114383 },
  { caller := "f30", callee := "f36", pc := 66232, bytes := [232, 196, 181, 0, 0], target := 112769 },
  { caller := "f30", callee := "f32", pc := 66983, bytes := [232, 55, 47, 0, 0], target := 79075 },
  { caller := "f30", callee := "f35", pc := 68662, bytes := [232, 209, 168, 0, 0], target := 111884 },
  { caller := "f30", callee := "f38", pc := 68798, bytes := [232, 12, 178, 0, 0], target := 114383 },
  { caller := "f30", callee := "f35", pc := 70713, bytes := [232, 206, 160, 0, 0], target := 111884 },
  { caller := "f30", callee := "f38", pc := 70890, bytes := [232, 224, 169, 0, 0], target := 114383 },
  { caller := "f30", callee := "f33", pc := 73028, bytes := [232, 248, 25, 0, 0], target := 79681 },
  { caller := "f30", callee := "f38", pc := 74854, bytes := [232, 100, 154, 0, 0], target := 114383 },
  { caller := "f111", callee := "f35", pc := 194027, bytes := [232, 28, 191, 254, 255], target := 111884 },
  { caller := "f111", callee := "f35", pc := 196497, bytes := [232, 118, 181, 254, 255], target := 111884 },
  { caller := "f111", callee := "f34", pc := 197114, bytes := [232, 27, 159, 254, 255], target := 106778 },
  { caller := "f111", callee := "f35", pc := 197594, bytes := [232, 45, 177, 254, 255], target := 111884 },
  { caller := "f111", callee := "f36", pc := 197730, bytes := [232, 26, 180, 254, 255], target := 112769 },
  { caller := "f111", callee := "f36", pc := 197843, bytes := [232, 169, 179, 254, 255], target := 112769 },
  { caller := "f111", callee := "f36", pc := 197956, bytes := [232, 56, 179, 254, 255], target := 112769 }
]

def f32Witness : ObservedCall := { caller := "f30", callee := "f32", pc := 63283, bytes := [232, 171, 61, 0, 0], target := 79075 }
def f33Witness : ObservedCall := { caller := "f30", callee := "f33", pc := 73028, bytes := [232, 248, 25, 0, 0], target := 79681 }
def f34Witness : ObservedCall := { caller := "f111", callee := "f34", pc := 197114, bytes := [232, 27, 159, 254, 255], target := 106778 }
def f116Witness : ObservedCall := { caller := "f27", callee := "f116", pc := 54349, bytes := [232, 41, 137, 2, 0], target := 220539 }

theorem all_observed_calls_valid : observations.all validObservation = true := by decide

theorem actual_new_witnesses_present :
    f32Witness ∈ observations ∧ f33Witness ∈ observations ∧
    f34Witness ∈ observations ∧ f116Witness ∈ observations := by decide

#print axioms all_observed_calls_valid
#print axioms actual_new_witnesses_present
end HiaPrivateCalls
