import HiaF127Decoder

/-!
Small-step integer semantics for the closed decoded forms. Memory cells denote
eight-byte windows. The call theorem is restricted to separated windows;
this model does not identify arbitrary overlapping stores with byte-array
updates. Initial workspace windows are connected to the existing partial-byte
read model explicitly. Missing cells mean an unsatisfied readable-memory
premise, not a claim that reading uninitialized hardware RAM raises UD2.
-/
namespace HiaF127Machine
open HiaF127Decoder

def modulus : Nat := 2^64
def add64 (left right : Nat) : Nat := (left + right) % modulus
def sub64 (left right : Nat) : Nat :=
  if right ≤ left then left - right else modulus - (right - left)

abbrev Registers := Reg → Nat
abbrev WordMemory := Nat → Option Nat

def setReg (registers : Registers) (name : Reg) (value : Nat) : Registers :=
  fun other => if other = name then value else registers other

def store (memory : WordMemory) (address value : Nat) : WordMemory :=
  fun other => if other = address then some value else memory other

inductive Stop where
  | running | returned | ud2 | missingWord | invalidInstruction
  deriving DecidableEq, Repr

structure State where
  registers : Registers
  memory : WordMemory
  pc : Nat := 0
  zero : Bool := false
  carry : Bool := false
  stop : Stop := .running
  stores : List (Nat × Nat) := []

def address (registers : Registers) (base : Reg) (displacement : Int) : Nat :=
  if displacement < 0 then sub64 (registers base) displacement.natAbs
  else add64 (registers base) displacement.toNat

def read (state : State) : Operand → Option Nat
  | .reg name => some (state.registers name)
  | .imm value => some value
  | .mem base displacement => state.memory (address state.registers base displacement)

def write (state : State) : Operand → Nat → State
  | .reg name, value => { state with registers := setReg state.registers name value }
  | .mem base displacement, value =>
      let target := address state.registers base displacement
      { state with memory := store state.memory target value,
                   stores := state.stores ++ [(target, value)] }
  | .imm _, _ => { state with stop := .invalidInstruction }

def condition (state : State) : Condition → Bool
  | .zero => state.zero
  | .aboveEqual => !state.carry
  | .belowEqual => state.carry || state.zero

def execute (state : State) : Instruction → State
  | .ud2 => { state with stop := .ud2 }
  | .test32 name mask =>
      { state with zero := decide (((state.registers name % 2^32) &&& mask) = 0), carry := false }
  | .jump kind target => if condition state kind then {state with pc := target} else state
  | .move destination source =>
      match read state source with
      | some value => write state destination value
      | none => {state with stop := .missingWord}
  | .compare left right =>
      match read state left, read state right with
      | some a, some b => {state with zero := decide (a = b), carry := decide (a < b)}
      | _, _ => {state with stop := .missingWord}
  | .subtract destination source =>
      match read state destination, read state source with
      | some a, some b =>
          let value := sub64 a b
          {write state destination value with zero := decide (value = 0), carry := decide (a < b)}
      | _, _ => {state with stop := .missingWord}
  | .add destination source =>
      match read state destination, read state source with
      | some a, some b =>
          let value := add64 a b
          {write state destination value with zero := decide (value = 0), carry := decide (modulus ≤ a + b)}
      | _, _ => {state with stop := .missingWord}
  | .bitand destination source =>
      match read state destination, read state source with
      | some a, some b =>
          let value := a &&& b
          {write state destination value with zero := decide (value = 0), carry := false}
      | _, _ => {state with stop := .missingWord}
  | .push name =>
      let target := sub64 (state.registers .sp) 8
      let value := state.registers name
      {state with registers := setReg state.registers .sp target,
                  memory := store state.memory target value,
                  stores := state.stores ++ [(target, value)]}
  | .leave =>
      let target := state.registers .bp
      match state.memory target with
      | some value =>
          {state with registers := setReg (setReg state.registers .bp value) .sp (add64 target 8)}
      | none => {state with stop := .missingWord}
  | .ret =>
      let target := state.registers .sp
      match state.memory target with
      | some value =>
          {state with registers := setReg state.registers .sp (add64 target 8), pc := value, stop := .returned}
      | none => {state with stop := .missingWord}

def step (instructions : List Located) (state : State) : State :=
  if state.stop ≠ .running then state else
  match instructions.find? (fun located => located.offset = state.pc) with
  | none => {state with stop := .invalidInstruction}
  | some located => execute {state with pc := state.pc + located.width} located.instruction

def run : Nat → List Located → State → State
  | 0, _, state => state
  | fuel + 1, instructions, state => run fuel instructions (step instructions state)

def runActual (fuel : Nat) (state : State) : Option State :=
  (decode actualBytes).map (fun instructions => run fuel instructions state)

theorem actual_execution_uses_decoded_instructions (fuel : Nat) (state : State) :
    runActual fuel state = some (run fuel program state) := by
  simp [runActual, exact_decode]

theorem sub64_no_borrow (left right : Nat) (enough : right ≤ left) :
    sub64 left right = left - right := by simp [sub64, enough]

theorem add64_no_wrap (left right : Nat) (bounded : left + right < modulus) :
    add64 left right = left + right := by simp [add64, Nat.mod_eq_of_lt bounded]

theorem store_same (memory : WordMemory) (address value : Nat) :
    store memory address value address = some value := by simp [store]

theorem store_other (memory : WordMemory) (address other value : Nat) (apart : other ≠ address) :
    store memory address value other = memory other := by simp [store, apart]

def debit : Nat := 0x60001
def frameBytes : Nat := 752

theorem exact_budget_debit : debit = (frameBytes + 16) * 512 + 1 := by decide

def entry (registers : Registers) (memory : WordMemory) : State :=
  {registers, memory}

theorem zero_depth_traps_before_memory (registers : Registers) (memory : WordMemory)
    (zeroDepth : ((registers .dx % 2^32) &&& 0x1ff) = 0) :
    (run 3 program (entry registers memory)).stop = .ud2 ∧
    (run 3 program (entry registers memory)).memory = memory ∧
    (run 3 program (entry registers memory)).stores = [] := by
  simp [run, step, program, entry, execute, condition, zeroDepth]

theorem insufficient_stack_traps_before_memory (registers : Registers) (memory : WordMemory)
    (depth : ((registers .dx % 2^32) &&& 0x1ff) ≠ 0)
    (insufficient : registers .dx < debit) :
    (run 5 program (entry registers memory)).stop = .ud2 ∧
    (run 5 program (entry registers memory)).memory = memory ∧
    (run 5 program (entry registers memory)).stores = [] := by
  have below : registers .dx < 393217 := insufficient
  have noGreater : ¬ 393217 ≤ registers .dx := by omega
  simp [run, step, program, entry, execute, condition, depth, read, below, noGreater]

#print axioms actual_execution_uses_decoded_instructions
#print axioms sub64_no_borrow
#print axioms add64_no_wrap
#print axioms store_same
#print axioms store_other
#print axioms exact_budget_debit
#print axioms zero_depth_traps_before_memory
#print axioms insufficient_stack_traps_before_memory
end HiaF127Machine
