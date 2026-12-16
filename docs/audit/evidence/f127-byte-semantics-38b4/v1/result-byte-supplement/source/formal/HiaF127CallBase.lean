import HiaF127Lookup

namespace HiaF127CallBase
open HiaF127Decoder HiaF127Machine
set_option maxRecDepth 8192
set_option maxHeartbeats 200000

structure Call where
  stackBase : Nat
  oldBP : Nat
  args : Nat
  result : Nat
  workspace : Nat
  length : Nat
  index : Nat
  budget : Nat
  returnPC : Nat
  probe : Nat
  word : Nat
  oldAX : Nat
  oldCX : Nat
  oldBX : Nat

def initialRegisters (call : Call) : Registers
  | .ax => call.oldAX | .cx => call.oldCX | .dx => call.budget | .bx => call.oldBX
  | .sp => call.stackBase + 760 | .bp => call.oldBP | .si => call.result | .di => call.args

def disjoint (left leftBytes right rightBytes : Nat) : Prop :=
  left + leftBytes ≤ right ∨ right + rightBytes ≤ left

structure EntryReady (call : Call) (memory : WordMemory) : Prop where
  stackBound : call.stackBase + 768 < modulus
  argsBound : call.args + 32 < modulus
  resultBound : call.result + 16 < modulus
  workspaceBound : call.workspace + call.length < modulus
  indexU32 : call.index < 2^32
  depth : ((call.budget % 2^32) &&& 0x1ff) ≠ 0
  budgetEnough : debit ≤ call.budget
  budgetBound : call.budget < 2^32
  oldBPBound : call.oldBP < modulus
  returnBound : call.returnPC < modulus
  probeBound : call.probe < modulus
  oldAXBound : call.oldAX < modulus
  oldCXBound : call.oldCX < modulus
  oldBXBound : call.oldBX < modulus
  stackArgs : disjoint call.stackBase 768 call.args 32
  stackResult : disjoint call.stackBase 768 call.result 16
  stackWorkspace : disjoint call.stackBase 768 call.workspace call.length
  argsResult : disjoint call.args 32 call.result 16
  argsWorkspace : disjoint call.args 32 call.workspace call.length
  resultWorkspace : disjoint call.result 16 call.workspace call.length
  argWorkspace : memory call.args = some call.workspace
  argLength : memory (call.args + 8) = some call.length
  argIndex : memory (call.args + 16) = some call.index
  returnWord : memory (call.stackBase + 760) = some call.returnPC
  stackProbe : memory call.stackBase = some call.probe

def writeAll : WordMemory → List (Nat × Nat) → WordMemory
  | memory, [] => memory
  | memory, (address, value) :: rest => writeAll (store memory address value) rest

def prefixStores (call : Call) : List (Nat × Nat) := [
  (call.stackBase + 752, call.oldBP),
  (call.stackBase + 736, call.budget - debit),
  (call.stackBase + 744, call.result),
  (call.stackBase + 720, call.workspace),
  (call.stackBase + 728, call.length),
  (call.stackBase + 704, call.index),
  (call.stackBase + 688, call.index)
]

def prefixRegisters (call : Call) : Registers
  | .ax => call.index | .cx => call.index | .dx => call.length | .bx => call.oldBX
  | .sp => call.stackBase | .bp => call.stackBase + 752 | .si => call.result | .di => call.args

def prefixState (call : Call) (memory : WordMemory) : State :=
  {registers := prefixRegisters call, memory := writeAll memory (prefixStores call),
   pc := 125, zero := decide (call.stackBase = 0), carry := false,
   stores := prefixStores call}

theorem sub_offset (base left right : Nat) (enough : right ≤ left) :
    sub64 (base + left) right = base + (left - right) := by
  have total : right ≤ base + left := by omega
  simp [sub64, total, Nat.add_sub_assoc enough]

theorem disjoint_addresses (left leftBytes right rightBytes a b : Nat)
    (separate : disjoint left leftBytes right rightBytes)
    (withinLeft : a < leftBytes) (withinRight : b < rightBytes) :
    left + a ≠ right + b := by
  rcases separate with before | after <;> omega



theorem stack_mod (call : Call) (memory : WordMemory) (ready : EntryReady call memory)
    (n : Nat) (small : n ≤ 768) :
    (call.stackBase + n) % modulus = call.stackBase + n := by
  apply Nat.mod_eq_of_lt
  have := ready.stackBound
  omega

theorem arg_mod (call : Call) (memory : WordMemory) (ready : EntryReady call memory)
    (n : Nat) (small : n ≤ 32) :
    (call.args + n) % modulus = call.args + n := by
  apply Nat.mod_eq_of_lt
  have := ready.argsBound
  omega

theorem arg_stack_apart (call : Call) (memory : WordMemory) (ready : EntryReady call memory)
    (argumentOffset stackOffset : Nat) (argSmall : argumentOffset < 32)
    (stackSmall : stackOffset < 768) :
    call.args + argumentOffset ≠ call.stackBase + stackOffset := by
  exact Ne.symm (disjoint_addresses _ _ _ _ stackOffset argumentOffset
    ready.stackArgs stackSmall argSmall)

theorem initial_test (call : Call) (memory : WordMemory) :
    step program (entry (initialRegisters call) memory) =
      {registers := initialRegisters call, memory := memory, pc := 6,
       zero := decide (((call.budget % 2^32) &&& 0x1ff) = 0)} := by
  simp [step, entry, initialRegisters, execute]

#print axioms sub_offset
#print axioms disjoint_addresses
#print axioms initial_test
#print axioms stack_mod
#print axioms arg_mod
#print axioms arg_stack_apart
end HiaF127CallBase
