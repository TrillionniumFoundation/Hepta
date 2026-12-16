import HiaF127ByteEffect

namespace HiaF127ByteLoads
open HiaInitializationPrefix HiaPrivateHeaderWord32
open HiaF127Decoder HiaF127Machine HiaF127CallBase HiaF127Contract
open HiaF127LittleEndian HiaF127ByteTrace HiaF127ByteEffect HiaF127Examples
set_option maxRecDepth 8192
set_option maxHeartbeats 200000

def traceState (call : Call) (memory : WordMemory) : Nat → State
  | 0 => HiaF127Prefix.state0 call memory
  | 1 => HiaF127Prefix.state1 call memory
  | 2 => HiaF127Prefix.state2 call memory
  | 3 => HiaF127Prefix.state3 call memory
  | 4 => HiaF127Prefix.state4 call memory
  | 5 => HiaF127Prefix.state5 call memory
  | 6 => HiaF127Prefix.state6 call memory
  | 7 => HiaF127Prefix.state7 call memory
  | 8 => HiaF127Prefix.state8 call memory
  | 9 => HiaF127Prefix.state9 call memory
  | 10 => HiaF127Prefix.state10 call memory
  | 11 => HiaF127Prefix.state11 call memory
  | 12 => HiaF127Prefix.state12 call memory
  | 13 => HiaF127Prefix.state13 call memory
  | 14 => HiaF127Prefix.state14 call memory
  | 15 => HiaF127Prefix.state15 call memory
  | 16 => HiaF127Prefix.state16 call memory
  | 17 => HiaF127Prefix.state17 call memory
  | 18 => HiaF127Prefix.state18 call memory
  | 19 => HiaF127Prefix.state19 call memory
  | 20 => HiaF127Prefix.state20 call memory
  | 21 => HiaF127Prefix.state21 call memory
  | 22 => HiaF127Return.state22 call memory
  | 23 => HiaF127Return.state23 call memory
  | 24 => HiaF127Return.state24 call memory
  | 25 => HiaF127Return.state25 call memory
  | 26 => HiaF127Return.state26 call memory
  | 27 => HiaF127Return.state27 call memory
  | 28 => HiaF127Return.state28 call memory
  | 29 => HiaF127Return.state29 call memory
  | 30 => HiaF127Return.state30 call memory
  | 31 => HiaF127Return.state31 call memory
  | 32 => HiaF127Return.state32 call memory
  | 33 => HiaF127Return.state33 call memory
  | 34 => HiaF127Return.state34 call memory
  | 35 => HiaF127Return.state35 call memory
  | 36 => HiaF127Return.state36 call memory
  | 37 => HiaF127Return.state37 call memory
  | 38 => HiaF127Return.state38 call memory
  | 39 => HiaF127Return.state39 call memory
  | 40 => HiaF127Return.state40 call memory
  | _ => HiaF127Return.state41 call memory

def operandReadHeads (state : State) : Operand → List Nat
  | .mem base displacement => [address state.registers base displacement]
  | _ => []

def instructionReadHeads (state : State) : Instruction → List Nat
  | .move _ source => operandReadHeads state source
  | .compare left right => operandReadHeads state left ++ operandReadHeads state right
  | .subtract left right => operandReadHeads state left ++ operandReadHeads state right
  | .add left right => operandReadHeads state left ++ operandReadHeads state right
  | .bitand left right => operandReadHeads state left ++ operandReadHeads state right
  | .leave => [state.registers .bp]
  | .ret => [state.registers .sp]
  | _ => []

def decodedReadHeads (state : State) : List Nat :=
  match program.find? (fun located => located.offset = state.pc) with
  | some located => instructionReadHeads state located.instruction
  | none => []

theorem run_last (count : Nat) (instructions : List Located) (state : State) :
    run (count + 1) instructions state = step instructions (run count instructions state) := by
  induction count generalizing state with
  | zero => rfl
  | succ count previous => simpa only [run] using previous (step instructions state)

theorem named_trace_step (call : Call) (memory : WordMemory) (ready : EntryReady call memory)
    (readable : call.index + 8 ≤ call.length)
    (wordRead : memory (call.workspace + call.index) = some call.word)
    (index : Nat) (small : index < 41) :
    step program (traceState call memory index) = traceState call memory (index + 1) := by
  have choices : index = 0 ∨ index = 1 ∨ index = 2 ∨ index = 3 ∨ index = 4 ∨ index = 5 ∨ index = 6 ∨ index = 7 ∨ index = 8 ∨ index = 9 ∨ index = 10 ∨ index = 11 ∨ index = 12 ∨ index = 13 ∨ index = 14 ∨ index = 15 ∨ index = 16 ∨ index = 17 ∨ index = 18 ∨ index = 19 ∨ index = 20 ∨ index = 21 ∨ index = 22 ∨ index = 23 ∨ index = 24 ∨ index = 25 ∨ index = 26 ∨ index = 27 ∨ index = 28 ∨ index = 29 ∨ index = 30 ∨ index = 31 ∨ index = 32 ∨ index = 33 ∨ index = 34 ∨ index = 35 ∨ index = 36 ∨ index = 37 ∨ index = 38 ∨ index = 39 ∨ index = 40 := by omega
  rcases choices with rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl
  · exact HiaF127Prefix.step_0 call memory ready
  · exact HiaF127Prefix.step_1 call memory ready
  · exact HiaF127Prefix.step_2 call memory ready
  · exact HiaF127Prefix.step_3 call memory ready
  · exact HiaF127Prefix.step_4 call memory ready
  · exact HiaF127Prefix.step_5 call memory ready
  · exact HiaF127Prefix.step_6 call memory ready
  · exact HiaF127Prefix.step_7 call memory ready
  · exact HiaF127Prefix.step_8 call memory ready
  · exact HiaF127Prefix.step_9 call memory ready
  · exact HiaF127Prefix.step_10 call memory ready
  · exact HiaF127Prefix.step_11 call memory ready
  · exact HiaF127Prefix.step_12 call memory ready
  · exact HiaF127Prefix.step_13 call memory ready
  · exact HiaF127Prefix.step_14 call memory ready
  · exact HiaF127Prefix.step_15 call memory ready
  · exact HiaF127Prefix.step_16 call memory ready
  · exact HiaF127Prefix.step_17 call memory ready
  · exact HiaF127Prefix.step_18 call memory ready
  · exact HiaF127Prefix.step_19 call memory ready
  · exact HiaF127Prefix.step_20 call memory ready
  · exact HiaF127Return.step_21 call memory ready readable wordRead
  · exact HiaF127Return.step_22 call memory ready readable wordRead
  · exact HiaF127Return.step_23 call memory ready readable wordRead
  · exact HiaF127Return.step_24 call memory ready readable wordRead
  · exact HiaF127Return.step_25 call memory ready readable wordRead
  · exact HiaF127Return.step_26 call memory ready readable wordRead
  · exact HiaF127Return.step_27 call memory ready readable wordRead
  · exact HiaF127Return.step_28 call memory ready readable wordRead
  · exact HiaF127Return.step_29 call memory ready readable wordRead
  · exact HiaF127Return.step_30 call memory ready readable wordRead
  · exact HiaF127Return.step_31 call memory ready readable wordRead
  · exact HiaF127Return.step_32 call memory ready readable wordRead
  · exact HiaF127Return.step_33 call memory ready readable wordRead
  · exact HiaF127Return.step_34 call memory ready readable wordRead
  · exact HiaF127Return.step_35 call memory ready readable wordRead
  · exact HiaF127Return.step_36 call memory ready readable wordRead
  · exact HiaF127Return.step_37 call memory ready readable wordRead
  · exact HiaF127Return.step_38 call memory ready readable wordRead
  · exact HiaF127Return.step_39 call memory ready readable wordRead
  · exact HiaF127Return.step_40 call memory ready readable wordRead

theorem run_is_named_trace (call : Call) (memory : WordMemory) (ready : EntryReady call memory)
    (readable : call.index + 8 ≤ call.length)
    (wordRead : memory (call.workspace + call.index) = some call.word)
    (index : Nat) (small : index ≤ 41) :
    run index program (entry (initialRegisters call) memory) = traceState call memory index := by
  induction index with
  | zero => exact (HiaF127Prefix.initial_state call memory).symm
  | succ index previous =>
    have previousBound : index ≤ 41 := by omega
    have stepBound : index < 41 := by omega
    rw [run_last, previous previousBound]
    exact named_trace_step call memory ready readable wordRead index stepBound

theorem named_memory_is_trace (call : Call) (memory : WordMemory)
    (index : Nat) (small : index ≤ 41) :
    (traceState call memory index).memory = writeAll memory (traceState call memory index).stores := by
  have choices : index = 0 ∨ index = 1 ∨ index = 2 ∨ index = 3 ∨ index = 4 ∨ index = 5 ∨ index = 6 ∨ index = 7 ∨ index = 8 ∨ index = 9 ∨ index = 10 ∨ index = 11 ∨ index = 12 ∨ index = 13 ∨ index = 14 ∨ index = 15 ∨ index = 16 ∨ index = 17 ∨ index = 18 ∨ index = 19 ∨ index = 20 ∨ index = 21 ∨ index = 22 ∨ index = 23 ∨ index = 24 ∨ index = 25 ∨ index = 26 ∨ index = 27 ∨ index = 28 ∨ index = 29 ∨ index = 30 ∨ index = 31 ∨ index = 32 ∨ index = 33 ∨ index = 34 ∨ index = 35 ∨ index = 36 ∨ index = 37 ∨ index = 38 ∨ index = 39 ∨ index = 40 ∨ index = 41 := by omega
  rcases choices with rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl <;> rfl

theorem named_stores_are_prefix (call : Call) (memory : WordMemory)
    (index : Nat) (small : index ≤ 41) :
    (traceState call memory index).stores ++
      (actualStores call).drop (traceState call memory index).stores.length = actualStores call := by
  have choices : index = 0 ∨ index = 1 ∨ index = 2 ∨ index = 3 ∨ index = 4 ∨ index = 5 ∨ index = 6 ∨ index = 7 ∨ index = 8 ∨ index = 9 ∨ index = 10 ∨ index = 11 ∨ index = 12 ∨ index = 13 ∨ index = 14 ∨ index = 15 ∨ index = 16 ∨ index = 17 ∨ index = 18 ∨ index = 19 ∨ index = 20 ∨ index = 21 ∨ index = 22 ∨ index = 23 ∨ index = 24 ∨ index = 25 ∨ index = 26 ∨ index = 27 ∨ index = 28 ∨ index = 29 ∨ index = 30 ∨ index = 31 ∨ index = 32 ∨ index = 33 ∨ index = 34 ∨ index = 35 ∨ index = 36 ∨ index = 37 ∨ index = 38 ∨ index = 39 ∨ index = 40 ∨ index = 41 := by omega
  rcases choices with rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl <;> rfl

theorem named_read_heads_observed (call : Call) (memory : WordMemory)
    (ready : EntryReady call memory) (readable : call.index + 8 ≤ call.length)
    (index : Nat) (small : index < 41) (observed : Nat)
    (member : observed ∈ decodedReadHeads (traceState call memory index)) :
    observed ∈ observationWindows call := by
  have sm := stack_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have am := arg_mod call memory ready
  have am0 : call.args % modulus = call.args := by simpa using am 0 (by decide)
  have workspaceMod : (call.workspace + call.index) % modulus = call.workspace + call.index := by
    apply Nat.mod_eq_of_lt
    have bound := ready.workspaceBound
    omega
  have choices : index = 0 ∨ index = 1 ∨ index = 2 ∨ index = 3 ∨ index = 4 ∨ index = 5 ∨ index = 6 ∨ index = 7 ∨ index = 8 ∨ index = 9 ∨ index = 10 ∨ index = 11 ∨ index = 12 ∨ index = 13 ∨ index = 14 ∨ index = 15 ∨ index = 16 ∨ index = 17 ∨ index = 18 ∨ index = 19 ∨ index = 20 ∨ index = 21 ∨ index = 22 ∨ index = 23 ∨ index = 24 ∨ index = 25 ∨ index = 26 ∨ index = 27 ∨ index = 28 ∨ index = 29 ∨ index = 30 ∨ index = 31 ∨ index = 32 ∨ index = 33 ∨ index = 34 ∨ index = 35 ∨ index = 36 ∨ index = 37 ∨ index = 38 ∨ index = 39 ∨ index = 40 := by omega
  rcases choices with rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Prefix.state0, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Prefix.state1, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Prefix.state2, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Prefix.state3, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Prefix.state4, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Prefix.state5, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Prefix.state6, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Prefix.state7, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Prefix.state8, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Prefix.state9, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Prefix.state10, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Prefix.state11, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Prefix.state12, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Prefix.state13, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Prefix.state14, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Prefix.state15, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Prefix.state16, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Prefix.state17, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Prefix.state18, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Prefix.state19, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Prefix.state20, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Prefix.state21, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Return.state22, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Return.state23, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Return.state24, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Return.state25, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Return.state26, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Return.state27, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Return.state28, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Return.state29, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Return.state30, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Return.state31, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Return.state32, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Return.state33, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Return.state34, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Return.state35, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Return.state36, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Return.state37, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Return.state38, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Return.state39, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]
  · simp [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      HiaF127Return.state40, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] at member
    all_goals simp [observationWindows, writeAddresses, member]

theorem every_actual_load_matches_byte_memory (call : Call) (bytes : Memory)
    (ready : EntryReady call (wordView bytes)) (readable : call.index + 8 ≤ call.length)
    (wordBound : call.word < modulus)
    (wordRead : read64 bytes (call.workspace + call.index) = some call.word)
    (index : Nat) (small : index < 41) (observed : Nat)
    (member : observed ∈ decodedReadHeads
      (run index program (entry (initialRegisters call) (wordView bytes)))) :
    read64 (byteTrace bytes (run index program (entry (initialRegisters call) (wordView bytes))).stores) observed =
      (run index program (entry (initialRegisters call) (wordView bytes))).memory observed := by
  have bound : index ≤ 41 := by omega
  rw [run_is_named_trace call (wordView bytes) ready readable wordRead index bound] at member ⊢
  rw [named_memory_is_trace call (wordView bytes) index bound]
  exact every_prefix_refines_window call bytes ready readable wordBound
    (traceState call (wordView bytes) index).stores
    ((actualStores call).drop (traceState call (wordView bytes) index).stores.length)
    (named_stores_are_prefix call (wordView bytes) index bound)
    observed (named_read_heads_observed call (wordView bytes) ready readable index small observed member)

#print axioms run_last
#print axioms named_trace_step
#print axioms run_is_named_trace
#print axioms named_memory_is_trace
#print axioms named_stores_are_prefix
#print axioms named_read_heads_observed
#print axioms every_actual_load_matches_byte_memory
end HiaF127ByteLoads
