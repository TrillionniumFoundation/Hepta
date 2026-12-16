"""Emit finite Lean proof obligations; the generator is not proof authority."""
from pathlib import Path
import hashlib
import json
ROOT = Path(__file__).resolve().parent
DEST = ROOT / 'source/formal/HiaF127ByteLoads.lean'


def named(n):
    return ('HiaF127Prefix' if n <= 21 else 'HiaF127Return') + f'.state{n}'


def alternatives(limit):
    return ' ∨ '.join(f'index = {n}' for n in range(limit + 1))


def cases(limit):
    return ' | '.join('rfl' for _ in range(limit + 1))


text = '''import HiaF127ByteEffect

namespace HiaF127ByteLoads
open HiaInitializationPrefix HiaPrivateHeaderWord32
open HiaF127Decoder HiaF127Machine HiaF127CallBase HiaF127Contract
open HiaF127LittleEndian HiaF127ByteTrace HiaF127ByteEffect HiaF127Examples
set_option maxRecDepth 8192
set_option maxHeartbeats 200000

def traceState (call : Call) (memory : WordMemory) : Nat → State
'''
for n in range(41):
    text += f'  | {n} => {named(n)} call memory\n'
text += f'  | _ => {named(41)} call memory\n\n'
text += '''def operandReadHeads (state : State) : Operand → List Nat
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
'''
text += f'  have choices : {alternatives(40)} := by omega\n'
text += f'  rcases choices with {cases(40)}\n'
for n in range(41):
    owner = 'HiaF127Prefix' if n <= 20 else 'HiaF127Return'
    args = 'call memory ready' + ('' if n <= 20 else ' readable wordRead')
    text += f'  · exact {owner}.step_{n} {args}\n'
text += '''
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
'''
text += f'  have choices : {alternatives(41)} := by omega\n'
text += f'  rcases choices with {cases(41)} <;> rfl\n\n'
text += '''theorem named_stores_are_prefix (call : Call) (memory : WordMemory)
    (index : Nat) (small : index ≤ 41) :
    (traceState call memory index).stores ++
      (actualStores call).drop (traceState call memory index).stores.length = actualStores call := by
'''
text += f'  have choices : {alternatives(41)} := by omega\n'
text += f'  rcases choices with {cases(41)} <;> rfl\n\n'
text += '''theorem named_read_heads_observed (call : Call) (memory : WordMemory)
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
'''
text += f'  have choices : {alternatives(40)} := by omega\n'
text += f'  rcases choices with {cases(40)}\n'
for n in range(41):
    text += f'''  · simpa [traceState, decodedReadHeads, instructionReadHeads, operandReadHeads,
      {named(n)}, HiaF127Registers.registerFile, address, add64, sub_offset,
      sm, sm0, am, am0, workspaceMod, observationWindows, writeAddresses] using member
'''
text += '''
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
'''
assert not DEST.exists()
DEST.write_text(text)
print(json.dumps({'path': str(DEST), 'bytes': len(text.encode()),
    'git_blob': hashlib.sha1(b'blob ' + str(len(text.encode())).encode() + b'\0' + text.encode()).hexdigest(),
    'product_imports': 0, 'product_execution': False}))
