import HiaF127CallBase
import HiaF127Registers
import HiaF127BudgetStore
namespace HiaF127Prefix
open HiaF127Decoder HiaF127Machine HiaF127CallBase HiaF127Registers
set_option maxRecDepth 8192
set_option maxHeartbeats 200000

def memory0 (_call : Call) (memory : WordMemory) : WordMemory := memory

def memory1 (call : Call) (memory : WordMemory) : WordMemory :=
  store (memory0 call memory) (call.stackBase + 752) (call.oldBP)

def memory2 (call : Call) (memory : WordMemory) : WordMemory :=
  store (memory1 call memory) (call.stackBase + 736) (call.budget - debit)

def memory3 (call : Call) (memory : WordMemory) : WordMemory :=
  store (memory2 call memory) (call.stackBase + 744) (call.result)

def memory4 (call : Call) (memory : WordMemory) : WordMemory :=
  store (memory3 call memory) (call.stackBase + 720) (call.workspace)

def memory5 (call : Call) (memory : WordMemory) : WordMemory :=
  store (memory4 call memory) (call.stackBase + 728) (call.length)

def memory6 (call : Call) (memory : WordMemory) : WordMemory :=
  store (memory5 call memory) (call.stackBase + 704) (call.index)

def memory7 (call : Call) (memory : WordMemory) : WordMemory :=
  store (memory6 call memory) (call.stackBase + 688) (call.index)

def state0 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.oldAX) (call.oldCX) (call.budget) (call.oldBX) (call.stackBase + 760) (call.oldBP) (call.result) (call.args),
   memory := memory0 call memory, pc := 0, zero := false, carry := false,
   stores := []}

def state1 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.oldAX) (call.oldCX) (call.budget) (call.oldBX) (call.stackBase + 760) (call.oldBP) (call.result) (call.args),
   memory := memory0 call memory, pc := 6, zero := false, carry := false,
   stores := []}

def state2 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.oldAX) (call.oldCX) (call.budget) (call.oldBX) (call.stackBase + 760) (call.oldBP) (call.result) (call.args),
   memory := memory0 call memory, pc := 8, zero := false, carry := false,
   stores := []}

def state3 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.oldAX) (call.oldCX) (call.budget) (call.oldBX) (call.stackBase + 760) (call.oldBP) (call.result) (call.args),
   memory := memory0 call memory, pc := 15, zero := decide (call.budget = debit), carry := false,
   stores := []}

def state4 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.oldAX) (call.oldCX) (call.budget) (call.oldBX) (call.stackBase + 760) (call.oldBP) (call.result) (call.args),
   memory := memory0 call memory, pc := 19, zero := decide (call.budget = debit), carry := false,
   stores := []}

def state5 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.oldAX) (call.oldCX) (call.budget - debit) (call.oldBX) (call.stackBase + 760) (call.oldBP) (call.result) (call.args),
   memory := memory0 call memory, pc := 26, zero := decide (call.budget - debit = 0), carry := false,
   stores := []}

def state6 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.oldAX) (call.oldCX) (call.budget - debit) (call.oldBX) (call.stackBase + 752) (call.oldBP) (call.result) (call.args),
   memory := memory1 call memory, pc := 27, zero := decide (call.budget - debit = 0), carry := false,
   stores := [(call.stackBase + 752, call.oldBP)]}

def state7 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.oldAX) (call.oldCX) (call.budget - debit) (call.oldBX) (call.stackBase + 752) (call.stackBase + 752) (call.result) (call.args),
   memory := memory1 call memory, pc := 30, zero := decide (call.budget - debit = 0), carry := false,
   stores := [(call.stackBase + 752, call.oldBP)]}

def state8 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.oldAX) (call.oldCX) (call.budget - debit) (call.oldBX) (call.stackBase) (call.stackBase + 752) (call.result) (call.args),
   memory := memory1 call memory, pc := 37, zero := decide (call.stackBase = 0), carry := false,
   stores := [(call.stackBase + 752, call.oldBP)]}

def state9 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.probe) (call.oldCX) (call.budget - debit) (call.oldBX) (call.stackBase) (call.stackBase + 752) (call.result) (call.args),
   memory := memory1 call memory, pc := 41, zero := decide (call.stackBase = 0), carry := false,
   stores := [(call.stackBase + 752, call.oldBP)]}

def state10 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.probe) (call.oldCX) (call.budget - debit) (call.oldBX) (call.stackBase) (call.stackBase + 752) (call.result) (call.args),
   memory := memory2 call memory, pc := 48, zero := decide (call.stackBase = 0), carry := false,
   stores := [(call.stackBase + 752, call.oldBP), (call.stackBase + 736, call.budget - debit)]}

def state11 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.probe) (call.oldCX) (call.budget - debit) (call.oldBX) (call.stackBase) (call.stackBase + 752) (call.result) (call.args),
   memory := memory3 call memory, pc := 55, zero := decide (call.stackBase = 0), carry := false,
   stores := [(call.stackBase + 752, call.oldBP), (call.stackBase + 736, call.budget - debit), (call.stackBase + 744, call.result)]}

def state12 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.workspace) (call.oldCX) (call.budget - debit) (call.oldBX) (call.stackBase) (call.stackBase + 752) (call.result) (call.args),
   memory := memory3 call memory, pc := 62, zero := decide (call.stackBase = 0), carry := false,
   stores := [(call.stackBase + 752, call.oldBP), (call.stackBase + 736, call.budget - debit), (call.stackBase + 744, call.result)]}

def state13 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.workspace) (call.oldCX) (call.budget - debit) (call.oldBX) (call.stackBase) (call.stackBase + 752) (call.result) (call.args),
   memory := memory4 call memory, pc := 69, zero := decide (call.stackBase = 0), carry := false,
   stores := [(call.stackBase + 752, call.oldBP), (call.stackBase + 736, call.budget - debit), (call.stackBase + 744, call.result), (call.stackBase + 720, call.workspace)]}

def state14 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.length) (call.oldCX) (call.budget - debit) (call.oldBX) (call.stackBase) (call.stackBase + 752) (call.result) (call.args),
   memory := memory4 call memory, pc := 76, zero := decide (call.stackBase = 0), carry := false,
   stores := [(call.stackBase + 752, call.oldBP), (call.stackBase + 736, call.budget - debit), (call.stackBase + 744, call.result), (call.stackBase + 720, call.workspace)]}

def state15 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.length) (call.oldCX) (call.budget - debit) (call.oldBX) (call.stackBase) (call.stackBase + 752) (call.result) (call.args),
   memory := memory5 call memory, pc := 83, zero := decide (call.stackBase = 0), carry := false,
   stores := [(call.stackBase + 752, call.oldBP), (call.stackBase + 736, call.budget - debit), (call.stackBase + 744, call.result), (call.stackBase + 720, call.workspace), (call.stackBase + 728, call.length)]}

def state16 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.index) (call.oldCX) (call.budget - debit) (call.oldBX) (call.stackBase) (call.stackBase + 752) (call.result) (call.args),
   memory := memory5 call memory, pc := 90, zero := decide (call.stackBase = 0), carry := false,
   stores := [(call.stackBase + 752, call.oldBP), (call.stackBase + 736, call.budget - debit), (call.stackBase + 744, call.result), (call.stackBase + 720, call.workspace), (call.stackBase + 728, call.length)]}

def state17 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.index) (call.oldCX) (call.budget - debit) (call.oldBX) (call.stackBase) (call.stackBase + 752) (call.result) (call.args),
   memory := memory6 call memory, pc := 97, zero := decide (call.stackBase = 0), carry := false,
   stores := [(call.stackBase + 752, call.oldBP), (call.stackBase + 736, call.budget - debit), (call.stackBase + 744, call.result), (call.stackBase + 720, call.workspace), (call.stackBase + 728, call.length), (call.stackBase + 704, call.index)]}

def state18 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.index) (call.oldCX) (call.budget - debit) (call.oldBX) (call.stackBase) (call.stackBase + 752) (call.result) (call.args),
   memory := memory6 call memory, pc := 104, zero := decide (call.stackBase = 0), carry := false,
   stores := [(call.stackBase + 752, call.oldBP), (call.stackBase + 736, call.budget - debit), (call.stackBase + 744, call.result), (call.stackBase + 720, call.workspace), (call.stackBase + 728, call.length), (call.stackBase + 704, call.index)]}

def state19 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.index) (call.oldCX) (call.budget - debit) (call.oldBX) (call.stackBase) (call.stackBase + 752) (call.result) (call.args),
   memory := memory7 call memory, pc := 111, zero := decide (call.stackBase = 0), carry := false,
   stores := [(call.stackBase + 752, call.oldBP), (call.stackBase + 736, call.budget - debit), (call.stackBase + 744, call.result), (call.stackBase + 720, call.workspace), (call.stackBase + 728, call.length), (call.stackBase + 704, call.index), (call.stackBase + 688, call.index)]}

def state20 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.index) (call.index) (call.budget - debit) (call.oldBX) (call.stackBase) (call.stackBase + 752) (call.result) (call.args),
   memory := memory7 call memory, pc := 118, zero := decide (call.stackBase = 0), carry := false,
   stores := [(call.stackBase + 752, call.oldBP), (call.stackBase + 736, call.budget - debit), (call.stackBase + 744, call.result), (call.stackBase + 720, call.workspace), (call.stackBase + 728, call.length), (call.stackBase + 704, call.index), (call.stackBase + 688, call.index)]}

def state21 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.index) (call.index) (call.length) (call.oldBX) (call.stackBase) (call.stackBase + 752) (call.result) (call.args),
   memory := memory7 call memory, pc := 125, zero := decide (call.stackBase = 0), carry := false,
   stores := [(call.stackBase + 752, call.oldBP), (call.stackBase + 736, call.budget - debit), (call.stackBase + 744, call.result), (call.stackBase + 720, call.workspace), (call.stackBase + 728, call.length), (call.stackBase + 704, call.index), (call.stackBase + 688, call.index)]}

theorem step_0 (call : Call) (memory : WordMemory) (ready : EntryReady call memory) :
    step program (state0 call memory) = state1 call memory := by
  have enough : 393217 ≤ call.budget := ready.budgetEnough
  have notBelow : ¬ call.budget < 393217 := by omega
  have probeApart : call.stackBase ≠ call.stackBase + 752 := by omega
  have sm := stack_mod call memory ready
  have am := arg_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have am0 : call.args % modulus = call.args := by simpa using am 0 (by decide)
  have away0 : ∀ n, n < 768 → call.args ≠ call.stackBase + n := by
    intro n bound
    simpa using arg_stack_apart call memory ready 0 n (by decide) bound
  have away8 := arg_stack_apart call memory ready 8
  have away16 := arg_stack_apart call memory ready 16
  simp [step, state0, state1, execute, HiaF127Machine.read, HiaF127Machine.write, condition, address,
    store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, add64, sub_offset, sub64_no_borrow,
    ready.depth, enough, notBelow, sm, am, sm0, am0, away0, away8, away16, probeApart,
    ready.stackProbe, ready.argWorkspace, ready.argLength, ready.argIndex]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_1 (call : Call) (memory : WordMemory) (ready : EntryReady call memory) :
    step program (state1 call memory) = state2 call memory := by
  have enough : 393217 ≤ call.budget := ready.budgetEnough
  have notBelow : ¬ call.budget < 393217 := by omega
  have probeApart : call.stackBase ≠ call.stackBase + 752 := by omega
  have sm := stack_mod call memory ready
  have am := arg_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have am0 : call.args % modulus = call.args := by simpa using am 0 (by decide)
  have away0 : ∀ n, n < 768 → call.args ≠ call.stackBase + n := by
    intro n bound
    simpa using arg_stack_apart call memory ready 0 n (by decide) bound
  have away8 := arg_stack_apart call memory ready 8
  have away16 := arg_stack_apart call memory ready 16
  simp [step, state1, state2, execute, HiaF127Machine.read, HiaF127Machine.write, condition, address,
    store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, add64, sub_offset, sub64_no_borrow,
    ready.depth, enough, notBelow, sm, am, sm0, am0, away0, away8, away16, probeApart,
    ready.stackProbe, ready.argWorkspace, ready.argLength, ready.argIndex]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_2 (call : Call) (memory : WordMemory) (ready : EntryReady call memory) :
    step program (state2 call memory) = state3 call memory := by
  have enough : 393217 ≤ call.budget := ready.budgetEnough
  have notBelow : ¬ call.budget < 393217 := by omega
  have probeApart : call.stackBase ≠ call.stackBase + 752 := by omega
  have sm := stack_mod call memory ready
  have am := arg_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have am0 : call.args % modulus = call.args := by simpa using am 0 (by decide)
  have away0 : ∀ n, n < 768 → call.args ≠ call.stackBase + n := by
    intro n bound
    simpa using arg_stack_apart call memory ready 0 n (by decide) bound
  have away8 := arg_stack_apart call memory ready 8
  have away16 := arg_stack_apart call memory ready 16
  simp [step, state2, state3, execute, HiaF127Machine.read, HiaF127Machine.write, condition, address,
    store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, add64, sub_offset, sub64_no_borrow,
    ready.depth, enough, notBelow, debit, sm, am, sm0, am0, away0, away8, away16, probeApart,
    ready.stackProbe, ready.argWorkspace, ready.argLength, ready.argIndex]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_3 (call : Call) (memory : WordMemory) (ready : EntryReady call memory) :
    step program (state3 call memory) = state4 call memory := by
  have enough : 393217 ≤ call.budget := ready.budgetEnough
  have notBelow : ¬ call.budget < 393217 := by omega
  have probeApart : call.stackBase ≠ call.stackBase + 752 := by omega
  have sm := stack_mod call memory ready
  have am := arg_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have am0 : call.args % modulus = call.args := by simpa using am 0 (by decide)
  have away0 : ∀ n, n < 768 → call.args ≠ call.stackBase + n := by
    intro n bound
    simpa using arg_stack_apart call memory ready 0 n (by decide) bound
  have away8 := arg_stack_apart call memory ready 8
  have away16 := arg_stack_apart call memory ready 16
  simp [step, state3, state4, execute, HiaF127Machine.read, HiaF127Machine.write, condition, address,
    store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, add64, sub_offset, sub64_no_borrow,
    ready.depth, enough, notBelow, sm, am, sm0, am0, away0, away8, away16, probeApart,
    ready.stackProbe, ready.argWorkspace, ready.argLength, ready.argIndex]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_4 (call : Call) (memory : WordMemory) (ready : EntryReady call memory) :
    step program (state4 call memory) = state5 call memory := by
  have enough : 393217 ≤ call.budget := ready.budgetEnough
  have notBelow : ¬ call.budget < 393217 := by omega
  have probeApart : call.stackBase ≠ call.stackBase + 752 := by omega
  have sm := stack_mod call memory ready
  have am := arg_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have am0 : call.args % modulus = call.args := by simpa using am 0 (by decide)
  have away0 : ∀ n, n < 768 → call.args ≠ call.stackBase + n := by
    intro n bound
    simpa using arg_stack_apart call memory ready 0 n (by decide) bound
  have away8 := arg_stack_apart call memory ready 8
  have away16 := arg_stack_apart call memory ready 16
  simp [step, state4, state5, execute, HiaF127Machine.read, HiaF127Machine.write, condition, address,
    store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, add64, sub_offset, sub64_no_borrow,
    ready.depth, enough, notBelow, debit, sm, am, sm0, am0, away0, away8, away16, probeApart,
    ready.stackProbe, ready.argWorkspace, ready.argLength, ready.argIndex]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_5 (call : Call) (memory : WordMemory) (ready : EntryReady call memory) :
    step program (state5 call memory) = state6 call memory := by
  have enough : 393217 ≤ call.budget := ready.budgetEnough
  have notBelow : ¬ call.budget < 393217 := by omega
  have probeApart : call.stackBase ≠ call.stackBase + 752 := by omega
  have sm := stack_mod call memory ready
  have am := arg_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have am0 : call.args % modulus = call.args := by simpa using am 0 (by decide)
  have away0 : ∀ n, n < 768 → call.args ≠ call.stackBase + n := by
    intro n bound
    simpa using arg_stack_apart call memory ready 0 n (by decide) bound
  have away8 := arg_stack_apart call memory ready 8
  have away16 := arg_stack_apart call memory ready 16
  simp [step, state5, state6, execute, HiaF127Machine.read, HiaF127Machine.write, condition, address,
    store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, add64, sub_offset, sub64_no_borrow,
    ready.depth, enough, notBelow, sm, am, sm0, am0, away0, away8, away16, probeApart,
    ready.stackProbe, ready.argWorkspace, ready.argLength, ready.argIndex]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_6 (call : Call) (memory : WordMemory) (ready : EntryReady call memory) :
    step program (state6 call memory) = state7 call memory := by
  have enough : 393217 ≤ call.budget := ready.budgetEnough
  have notBelow : ¬ call.budget < 393217 := by omega
  have probeApart : call.stackBase ≠ call.stackBase + 752 := by omega
  have sm := stack_mod call memory ready
  have am := arg_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have am0 : call.args % modulus = call.args := by simpa using am 0 (by decide)
  have away0 : ∀ n, n < 768 → call.args ≠ call.stackBase + n := by
    intro n bound
    simpa using arg_stack_apart call memory ready 0 n (by decide) bound
  have away8 := arg_stack_apart call memory ready 8
  have away16 := arg_stack_apart call memory ready 16
  simp [step, state6, state7, execute, HiaF127Machine.read, HiaF127Machine.write, condition, address,
    store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, add64, sub_offset, sub64_no_borrow,
    ready.depth, enough, notBelow, sm, am, sm0, am0, away0, away8, away16, probeApart,
    ready.stackProbe, ready.argWorkspace, ready.argLength, ready.argIndex]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_7 (call : Call) (memory : WordMemory) (ready : EntryReady call memory) :
    step program (state7 call memory) = state8 call memory := by
  have enough : 393217 ≤ call.budget := ready.budgetEnough
  have notBelow : ¬ call.budget < 393217 := by omega
  have probeApart : call.stackBase ≠ call.stackBase + 752 := by omega
  have sm := stack_mod call memory ready
  have am := arg_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have am0 : call.args % modulus = call.args := by simpa using am 0 (by decide)
  have away0 : ∀ n, n < 768 → call.args ≠ call.stackBase + n := by
    intro n bound
    simpa using arg_stack_apart call memory ready 0 n (by decide) bound
  have away8 := arg_stack_apart call memory ready 8
  have away16 := arg_stack_apart call memory ready 16
  simp [step, state7, state8, execute, HiaF127Machine.read, HiaF127Machine.write, condition, address,
    store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, add64, sub_offset, sub64_no_borrow,
    ready.depth, enough, notBelow, sm, am, sm0, am0, away0, away8, away16, probeApart,
    ready.stackProbe, ready.argWorkspace, ready.argLength, ready.argIndex]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_8 (call : Call) (memory : WordMemory) (ready : EntryReady call memory) :
    step program (state8 call memory) = state9 call memory := by
  have enough : 393217 ≤ call.budget := ready.budgetEnough
  have notBelow : ¬ call.budget < 393217 := by omega
  have probeApart : call.stackBase ≠ call.stackBase + 752 := by omega
  have sm := stack_mod call memory ready
  have am := arg_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have am0 : call.args % modulus = call.args := by simpa using am 0 (by decide)
  have away0 : ∀ n, n < 768 → call.args ≠ call.stackBase + n := by
    intro n bound
    simpa using arg_stack_apart call memory ready 0 n (by decide) bound
  have away8 := arg_stack_apart call memory ready 8
  have away16 := arg_stack_apart call memory ready 16
  simp [step, state8, state9, execute, HiaF127Machine.read, HiaF127Machine.write, condition, address,
    store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, add64, sub_offset, sub64_no_borrow,
    ready.depth, enough, notBelow, sm, am, sm0, am0, away0, away8, away16, probeApart,
    ready.stackProbe, ready.argWorkspace, ready.argLength, ready.argIndex]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_9 (call : Call) (memory : WordMemory) (ready : EntryReady call memory) :
    step program (state9 call memory) = state10 call memory := by
  exact HiaF127BudgetStore.saves_the_actual_rdx_word call memory (call.budget - debit)

theorem step_10 (call : Call) (memory : WordMemory) (ready : EntryReady call memory) :
    step program (state10 call memory) = state11 call memory := by
  have enough : 393217 ≤ call.budget := ready.budgetEnough
  have notBelow : ¬ call.budget < 393217 := by omega
  have probeApart : call.stackBase ≠ call.stackBase + 752 := by omega
  have sm := stack_mod call memory ready
  have am := arg_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have am0 : call.args % modulus = call.args := by simpa using am 0 (by decide)
  have away0 : ∀ n, n < 768 → call.args ≠ call.stackBase + n := by
    intro n bound
    simpa using arg_stack_apart call memory ready 0 n (by decide) bound
  have away8 := arg_stack_apart call memory ready 8
  have away16 := arg_stack_apart call memory ready 16
  simp [step, state10, state11, execute, HiaF127Machine.read, HiaF127Machine.write, condition, address,
    store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, add64, sub_offset, sub64_no_borrow,
    ready.depth, enough, notBelow, sm, am, sm0, am0, away0, away8, away16, probeApart,
    ready.stackProbe, ready.argWorkspace, ready.argLength, ready.argIndex]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_11 (call : Call) (memory : WordMemory) (ready : EntryReady call memory) :
    step program (state11 call memory) = state12 call memory := by
  have enough : 393217 ≤ call.budget := ready.budgetEnough
  have notBelow : ¬ call.budget < 393217 := by omega
  have probeApart : call.stackBase ≠ call.stackBase + 752 := by omega
  have sm := stack_mod call memory ready
  have am := arg_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have am0 : call.args % modulus = call.args := by simpa using am 0 (by decide)
  have away0 : ∀ n, n < 768 → call.args ≠ call.stackBase + n := by
    intro n bound
    simpa using arg_stack_apart call memory ready 0 n (by decide) bound
  have away8 := arg_stack_apart call memory ready 8
  have away16 := arg_stack_apart call memory ready 16
  simp [step, state11, state12, execute, HiaF127Machine.read, HiaF127Machine.write, condition, address,
    store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, add64, sub_offset, sub64_no_borrow,
    ready.depth, enough, notBelow, sm, am, sm0, am0, away0, away8, away16, probeApart,
    ready.stackProbe, ready.argWorkspace, ready.argLength, ready.argIndex]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_12 (call : Call) (memory : WordMemory) (ready : EntryReady call memory) :
    step program (state12 call memory) = state13 call memory := by
  have enough : 393217 ≤ call.budget := ready.budgetEnough
  have notBelow : ¬ call.budget < 393217 := by omega
  have probeApart : call.stackBase ≠ call.stackBase + 752 := by omega
  have sm := stack_mod call memory ready
  have am := arg_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have am0 : call.args % modulus = call.args := by simpa using am 0 (by decide)
  have away0 : ∀ n, n < 768 → call.args ≠ call.stackBase + n := by
    intro n bound
    simpa using arg_stack_apart call memory ready 0 n (by decide) bound
  have away8 := arg_stack_apart call memory ready 8
  have away16 := arg_stack_apart call memory ready 16
  simp [step, state12, state13, execute, HiaF127Machine.read, HiaF127Machine.write, condition, address,
    store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, add64, sub_offset, sub64_no_borrow,
    ready.depth, enough, notBelow, sm, am, sm0, am0, away0, away8, away16, probeApart,
    ready.stackProbe, ready.argWorkspace, ready.argLength, ready.argIndex]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_13 (call : Call) (memory : WordMemory) (ready : EntryReady call memory) :
    step program (state13 call memory) = state14 call memory := by
  have enough : 393217 ≤ call.budget := ready.budgetEnough
  have notBelow : ¬ call.budget < 393217 := by omega
  have probeApart : call.stackBase ≠ call.stackBase + 752 := by omega
  have sm := stack_mod call memory ready
  have am := arg_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have am0 : call.args % modulus = call.args := by simpa using am 0 (by decide)
  have away0 : ∀ n, n < 768 → call.args ≠ call.stackBase + n := by
    intro n bound
    simpa using arg_stack_apart call memory ready 0 n (by decide) bound
  have away8 := arg_stack_apart call memory ready 8
  have away16 := arg_stack_apart call memory ready 16
  simp [step, state13, state14, execute, HiaF127Machine.read, HiaF127Machine.write, condition, address,
    store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, add64, sub_offset, sub64_no_borrow,
    ready.depth, enough, notBelow, sm, am, sm0, am0, away0, away8, away16, probeApart,
    ready.stackProbe, ready.argWorkspace, ready.argLength, ready.argIndex]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_14 (call : Call) (memory : WordMemory) (ready : EntryReady call memory) :
    step program (state14 call memory) = state15 call memory := by
  have enough : 393217 ≤ call.budget := ready.budgetEnough
  have notBelow : ¬ call.budget < 393217 := by omega
  have probeApart : call.stackBase ≠ call.stackBase + 752 := by omega
  have sm := stack_mod call memory ready
  have am := arg_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have am0 : call.args % modulus = call.args := by simpa using am 0 (by decide)
  have away0 : ∀ n, n < 768 → call.args ≠ call.stackBase + n := by
    intro n bound
    simpa using arg_stack_apart call memory ready 0 n (by decide) bound
  have away8 := arg_stack_apart call memory ready 8
  have away16 := arg_stack_apart call memory ready 16
  simp [step, state14, state15, execute, HiaF127Machine.read, HiaF127Machine.write, condition, address,
    store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, add64, sub_offset, sub64_no_borrow,
    ready.depth, enough, notBelow, sm, am, sm0, am0, away0, away8, away16, probeApart,
    ready.stackProbe, ready.argWorkspace, ready.argLength, ready.argIndex]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_15 (call : Call) (memory : WordMemory) (ready : EntryReady call memory) :
    step program (state15 call memory) = state16 call memory := by
  have enough : 393217 ≤ call.budget := ready.budgetEnough
  have notBelow : ¬ call.budget < 393217 := by omega
  have probeApart : call.stackBase ≠ call.stackBase + 752 := by omega
  have sm := stack_mod call memory ready
  have am := arg_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have am0 : call.args % modulus = call.args := by simpa using am 0 (by decide)
  have away0 : ∀ n, n < 768 → call.args ≠ call.stackBase + n := by
    intro n bound
    simpa using arg_stack_apart call memory ready 0 n (by decide) bound
  have away8 := arg_stack_apart call memory ready 8
  have away16 := arg_stack_apart call memory ready 16
  simp [step, state15, state16, execute, HiaF127Machine.read, HiaF127Machine.write, condition, address,
    store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, add64, sub_offset, sub64_no_borrow,
    ready.depth, enough, notBelow, sm, am, sm0, am0, away0, away8, away16, probeApart,
    ready.stackProbe, ready.argWorkspace, ready.argLength, ready.argIndex]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_16 (call : Call) (memory : WordMemory) (ready : EntryReady call memory) :
    step program (state16 call memory) = state17 call memory := by
  have enough : 393217 ≤ call.budget := ready.budgetEnough
  have notBelow : ¬ call.budget < 393217 := by omega
  have probeApart : call.stackBase ≠ call.stackBase + 752 := by omega
  have sm := stack_mod call memory ready
  have am := arg_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have am0 : call.args % modulus = call.args := by simpa using am 0 (by decide)
  have away0 : ∀ n, n < 768 → call.args ≠ call.stackBase + n := by
    intro n bound
    simpa using arg_stack_apart call memory ready 0 n (by decide) bound
  have away8 := arg_stack_apart call memory ready 8
  have away16 := arg_stack_apart call memory ready 16
  simp [step, state16, state17, execute, HiaF127Machine.read, HiaF127Machine.write, condition, address,
    store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, add64, sub_offset, sub64_no_borrow,
    ready.depth, enough, notBelow, sm, am, sm0, am0, away0, away8, away16, probeApart,
    ready.stackProbe, ready.argWorkspace, ready.argLength, ready.argIndex]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_17 (call : Call) (memory : WordMemory) (ready : EntryReady call memory) :
    step program (state17 call memory) = state18 call memory := by
  have enough : 393217 ≤ call.budget := ready.budgetEnough
  have notBelow : ¬ call.budget < 393217 := by omega
  have probeApart : call.stackBase ≠ call.stackBase + 752 := by omega
  have sm := stack_mod call memory ready
  have am := arg_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have am0 : call.args % modulus = call.args := by simpa using am 0 (by decide)
  have away0 : ∀ n, n < 768 → call.args ≠ call.stackBase + n := by
    intro n bound
    simpa using arg_stack_apart call memory ready 0 n (by decide) bound
  have away8 := arg_stack_apart call memory ready 8
  have away16 := arg_stack_apart call memory ready 16
  simp [step, state17, state18, execute, HiaF127Machine.read, HiaF127Machine.write, condition, address,
    store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, add64, sub_offset, sub64_no_borrow,
    ready.depth, enough, notBelow, sm, am, sm0, am0, away0, away8, away16, probeApart,
    ready.stackProbe, ready.argWorkspace, ready.argLength, ready.argIndex]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_18 (call : Call) (memory : WordMemory) (ready : EntryReady call memory) :
    step program (state18 call memory) = state19 call memory := by
  have enough : 393217 ≤ call.budget := ready.budgetEnough
  have notBelow : ¬ call.budget < 393217 := by omega
  have probeApart : call.stackBase ≠ call.stackBase + 752 := by omega
  have sm := stack_mod call memory ready
  have am := arg_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have am0 : call.args % modulus = call.args := by simpa using am 0 (by decide)
  have away0 : ∀ n, n < 768 → call.args ≠ call.stackBase + n := by
    intro n bound
    simpa using arg_stack_apart call memory ready 0 n (by decide) bound
  have away8 := arg_stack_apart call memory ready 8
  have away16 := arg_stack_apart call memory ready 16
  simp [step, state18, state19, execute, HiaF127Machine.read, HiaF127Machine.write, condition, address,
    store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, add64, sub_offset, sub64_no_borrow,
    ready.depth, enough, notBelow, sm, am, sm0, am0, away0, away8, away16, probeApart,
    ready.stackProbe, ready.argWorkspace, ready.argLength, ready.argIndex]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_19 (call : Call) (memory : WordMemory) (ready : EntryReady call memory) :
    step program (state19 call memory) = state20 call memory := by
  have enough : 393217 ≤ call.budget := ready.budgetEnough
  have notBelow : ¬ call.budget < 393217 := by omega
  have probeApart : call.stackBase ≠ call.stackBase + 752 := by omega
  have sm := stack_mod call memory ready
  have am := arg_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have am0 : call.args % modulus = call.args := by simpa using am 0 (by decide)
  have away0 : ∀ n, n < 768 → call.args ≠ call.stackBase + n := by
    intro n bound
    simpa using arg_stack_apart call memory ready 0 n (by decide) bound
  have away8 := arg_stack_apart call memory ready 8
  have away16 := arg_stack_apart call memory ready 16
  simp [step, state19, state20, execute, HiaF127Machine.read, HiaF127Machine.write, condition, address,
    store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, add64, sub_offset, sub64_no_borrow,
    ready.depth, enough, notBelow, sm, am, sm0, am0, away0, away8, away16, probeApart,
    ready.stackProbe, ready.argWorkspace, ready.argLength, ready.argIndex]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_20 (call : Call) (memory : WordMemory) (ready : EntryReady call memory) :
    step program (state20 call memory) = state21 call memory := by
  have enough : 393217 ≤ call.budget := ready.budgetEnough
  have notBelow : ¬ call.budget < 393217 := by omega
  have probeApart : call.stackBase ≠ call.stackBase + 752 := by omega
  have sm := stack_mod call memory ready
  have am := arg_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have am0 : call.args % modulus = call.args := by simpa using am 0 (by decide)
  have away0 : ∀ n, n < 768 → call.args ≠ call.stackBase + n := by
    intro n bound
    simpa using arg_stack_apart call memory ready 0 n (by decide) bound
  have away8 := arg_stack_apart call memory ready 8
  have away16 := arg_stack_apart call memory ready 16
  simp [step, state20, state21, execute, HiaF127Machine.read, HiaF127Machine.write, condition, address,
    store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, add64, sub_offset, sub64_no_borrow,
    ready.depth, enough, notBelow, sm, am, sm0, am0, away0, away8, away16, probeApart,
    ready.stackProbe, ready.argWorkspace, ready.argLength, ready.argIndex]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem initial_state (call : Call) (memory : WordMemory) :
    state0 call memory = entry (initialRegisters call) memory := by rfl

theorem final_prefix_state (call : Call) (memory : WordMemory) :
    state21 call memory = prefixState call memory := by rfl

theorem prefix_execution (call : Call) (memory : WordMemory) (ready : EntryReady call memory) :
    run 21 program (entry (initialRegisters call) memory) = prefixState call memory := by
  rw [← initial_state, ← final_prefix_state]
  rw [run, step_0 call memory ready]
  rw [run, step_1 call memory ready]
  rw [run, step_2 call memory ready]
  rw [run, step_3 call memory ready]
  rw [run, step_4 call memory ready]
  rw [run, step_5 call memory ready]
  rw [run, step_6 call memory ready]
  rw [run, step_7 call memory ready]
  rw [run, step_8 call memory ready]
  rw [run, step_9 call memory ready]
  rw [run, step_10 call memory ready]
  rw [run, step_11 call memory ready]
  rw [run, step_12 call memory ready]
  rw [run, step_13 call memory ready]
  rw [run, step_14 call memory ready]
  rw [run, step_15 call memory ready]
  rw [run, step_16 call memory ready]
  rw [run, step_17 call memory ready]
  rw [run, step_18 call memory ready]
  rw [run, step_19 call memory ready]
  rw [run, step_20 call memory ready]
  rfl
#print axioms step_0
#print axioms step_1
#print axioms step_2
#print axioms step_3
#print axioms step_4
#print axioms step_5
#print axioms step_6
#print axioms step_7
#print axioms step_8
#print axioms step_9
#print axioms step_10
#print axioms step_11
#print axioms step_12
#print axioms step_13
#print axioms step_14
#print axioms step_15
#print axioms step_16
#print axioms step_17
#print axioms step_18
#print axioms step_19
#print axioms step_20
#print axioms initial_state
#print axioms final_prefix_state
#print axioms prefix_execution
end HiaF127Prefix
