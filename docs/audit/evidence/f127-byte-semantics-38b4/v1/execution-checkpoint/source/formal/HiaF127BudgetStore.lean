import HiaF127CallBase
import HiaF127Registers
namespace HiaF127BudgetStore
open HiaF127Decoder HiaF127Machine HiaF127CallBase HiaF127Registers

def beforeStore (call : Call) (memory : WordMemory) (remaining : Nat) : State :=
  {registers := registerFile call.probe call.oldCX remaining call.oldBX
     call.stackBase (call.stackBase + 752) call.result call.args,
   memory := store memory (call.stackBase + 752) call.oldBP,
   pc := 41, zero := decide (call.stackBase = 0),
   stores := [(call.stackBase + 752, call.oldBP)]}

def afterStore (call : Call) (memory : WordMemory) (remaining : Nat) : State :=
  {registers := registerFile call.probe call.oldCX remaining call.oldBX
     call.stackBase (call.stackBase + 752) call.result call.args,
   memory := store (store memory (call.stackBase + 752) call.oldBP)
     (call.stackBase + 736) remaining,
   pc := 48, zero := decide (call.stackBase = 0),
   stores := [(call.stackBase + 752, call.oldBP), (call.stackBase + 736, remaining)]}

theorem saves_the_actual_rdx_word (call : Call) (memory : WordMemory) (remaining : Nat) :
    step program (beforeStore call memory remaining) = afterStore call memory remaining := by
  simp [step, beforeStore, afterStore, execute, HiaF127Machine.read, HiaF127Machine.write,
    address, sub_offset, sub64_no_borrow]

#print axioms saves_the_actual_rdx_word
end HiaF127BudgetStore
