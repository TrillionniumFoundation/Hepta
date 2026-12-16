import HiaF127Prefix
namespace HiaF127Return
open HiaF127Decoder HiaF127Machine HiaF127CallBase HiaF127Prefix HiaF127Registers
set_option maxRecDepth 8192
set_option maxHeartbeats 200000

def memory8 (call : Call) (memory : WordMemory) : WordMemory :=
  store (memory7 call memory) (call.stackBase + 672) (call.word)

def memory9 (call : Call) (memory : WordMemory) : WordMemory :=
  store (memory8 call memory) (call.stackBase + 656) (0xffffffff)

def memory10 (call : Call) (memory : WordMemory) : WordMemory :=
  store (memory9 call memory) (call.stackBase + 640) (call.word &&& 0xffffffff)

def memory11 (call : Call) (memory : WordMemory) : WordMemory :=
  store (memory10 call memory) (call.result) (call.word &&& 0xffffffff)

def state22 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.index) (call.index) (call.length) (call.oldBX) (call.stackBase) (call.stackBase + 752) (call.result) (call.args),
   memory := memory7 call memory, pc := 128, zero := false, carry := true,
   stores := [(call.stackBase + 752, call.oldBP), (call.stackBase + 736, call.budget - debit), (call.stackBase + 744, call.result), (call.stackBase + 720, call.workspace), (call.stackBase + 728, call.length), (call.stackBase + 704, call.index), (call.stackBase + 688, call.index)], stop := .running}

def state23 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.index) (call.index) (call.length) (call.oldBX) (call.stackBase) (call.stackBase + 752) (call.result) (call.args),
   memory := memory7 call memory, pc := 132, zero := false, carry := true,
   stores := [(call.stackBase + 752, call.oldBP), (call.stackBase + 736, call.budget - debit), (call.stackBase + 744, call.result), (call.stackBase + 720, call.workspace), (call.stackBase + 728, call.length), (call.stackBase + 704, call.index), (call.stackBase + 688, call.index)], stop := .running}

def state24 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.index) (call.index) (call.length - call.index) (call.oldBX) (call.stackBase) (call.stackBase + 752) (call.result) (call.args),
   memory := memory7 call memory, pc := 135, zero := false, carry := false,
   stores := [(call.stackBase + 752, call.oldBP), (call.stackBase + 736, call.budget - debit), (call.stackBase + 744, call.result), (call.stackBase + 720, call.workspace), (call.stackBase + 728, call.length), (call.stackBase + 704, call.index), (call.stackBase + 688, call.index)], stop := .running}

def state25 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.index) (call.index) (call.length - call.index) (call.oldBX) (call.stackBase) (call.stackBase + 752) (call.result) (call.args),
   memory := memory7 call memory, pc := 139, zero := decide (call.length - call.index = 8), carry := false,
   stores := [(call.stackBase + 752, call.oldBP), (call.stackBase + 736, call.budget - debit), (call.stackBase + 744, call.result), (call.stackBase + 720, call.workspace), (call.stackBase + 728, call.length), (call.stackBase + 704, call.index), (call.stackBase + 688, call.index)], stop := .running}

def state26 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.index) (call.index) (call.length - call.index) (call.oldBX) (call.stackBase) (call.stackBase + 752) (call.result) (call.args),
   memory := memory7 call memory, pc := 143, zero := decide (call.length - call.index = 8), carry := false,
   stores := [(call.stackBase + 752, call.oldBP), (call.stackBase + 736, call.budget - debit), (call.stackBase + 744, call.result), (call.stackBase + 720, call.workspace), (call.stackBase + 728, call.length), (call.stackBase + 704, call.index), (call.stackBase + 688, call.index)], stop := .running}

def state27 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.workspace) (call.index) (call.length - call.index) (call.oldBX) (call.stackBase) (call.stackBase + 752) (call.result) (call.args),
   memory := memory7 call memory, pc := 150, zero := decide (call.length - call.index = 8), carry := false,
   stores := [(call.stackBase + 752, call.oldBP), (call.stackBase + 736, call.budget - debit), (call.stackBase + 744, call.result), (call.stackBase + 720, call.workspace), (call.stackBase + 728, call.length), (call.stackBase + 704, call.index), (call.stackBase + 688, call.index)], stop := .running}

def state28 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.workspace + call.index) (call.index) (call.length - call.index) (call.oldBX) (call.stackBase) (call.stackBase + 752) (call.result) (call.args),
   memory := memory7 call memory, pc := 153, zero := decide (call.workspace + call.index = 0), carry := false,
   stores := [(call.stackBase + 752, call.oldBP), (call.stackBase + 736, call.budget - debit), (call.stackBase + 744, call.result), (call.stackBase + 720, call.workspace), (call.stackBase + 728, call.length), (call.stackBase + 704, call.index), (call.stackBase + 688, call.index)], stop := .running}

def state29 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.word) (call.index) (call.length - call.index) (call.oldBX) (call.stackBase) (call.stackBase + 752) (call.result) (call.args),
   memory := memory7 call memory, pc := 156, zero := decide (call.workspace + call.index = 0), carry := false,
   stores := [(call.stackBase + 752, call.oldBP), (call.stackBase + 736, call.budget - debit), (call.stackBase + 744, call.result), (call.stackBase + 720, call.workspace), (call.stackBase + 728, call.length), (call.stackBase + 704, call.index), (call.stackBase + 688, call.index)], stop := .running}

def state30 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.word) (call.index) (call.length - call.index) (call.oldBX) (call.stackBase) (call.stackBase + 752) (call.result) (call.args),
   memory := memory8 call memory, pc := 163, zero := decide (call.workspace + call.index = 0), carry := false,
   stores := [(call.stackBase + 752, call.oldBP), (call.stackBase + 736, call.budget - debit), (call.stackBase + 744, call.result), (call.stackBase + 720, call.workspace), (call.stackBase + 728, call.length), (call.stackBase + 704, call.index), (call.stackBase + 688, call.index), (call.stackBase + 672, call.word)], stop := .running}

def state31 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (0xffffffff) (call.index) (call.length - call.index) (call.oldBX) (call.stackBase) (call.stackBase + 752) (call.result) (call.args),
   memory := memory8 call memory, pc := 173, zero := decide (call.workspace + call.index = 0), carry := false,
   stores := [(call.stackBase + 752, call.oldBP), (call.stackBase + 736, call.budget - debit), (call.stackBase + 744, call.result), (call.stackBase + 720, call.workspace), (call.stackBase + 728, call.length), (call.stackBase + 704, call.index), (call.stackBase + 688, call.index), (call.stackBase + 672, call.word)], stop := .running}

def state32 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (0xffffffff) (call.index) (call.length - call.index) (call.oldBX) (call.stackBase) (call.stackBase + 752) (call.result) (call.args),
   memory := memory9 call memory, pc := 180, zero := decide (call.workspace + call.index = 0), carry := false,
   stores := [(call.stackBase + 752, call.oldBP), (call.stackBase + 736, call.budget - debit), (call.stackBase + 744, call.result), (call.stackBase + 720, call.workspace), (call.stackBase + 728, call.length), (call.stackBase + 704, call.index), (call.stackBase + 688, call.index), (call.stackBase + 672, call.word), (call.stackBase + 656, 0xffffffff)], stop := .running}

def state33 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.word) (call.index) (call.length - call.index) (call.oldBX) (call.stackBase) (call.stackBase + 752) (call.result) (call.args),
   memory := memory9 call memory, pc := 187, zero := decide (call.workspace + call.index = 0), carry := false,
   stores := [(call.stackBase + 752, call.oldBP), (call.stackBase + 736, call.budget - debit), (call.stackBase + 744, call.result), (call.stackBase + 720, call.workspace), (call.stackBase + 728, call.length), (call.stackBase + 704, call.index), (call.stackBase + 688, call.index), (call.stackBase + 672, call.word), (call.stackBase + 656, 0xffffffff)], stop := .running}

def state34 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.word) (0xffffffff) (call.length - call.index) (call.oldBX) (call.stackBase) (call.stackBase + 752) (call.result) (call.args),
   memory := memory9 call memory, pc := 194, zero := decide (call.workspace + call.index = 0), carry := false,
   stores := [(call.stackBase + 752, call.oldBP), (call.stackBase + 736, call.budget - debit), (call.stackBase + 744, call.result), (call.stackBase + 720, call.workspace), (call.stackBase + 728, call.length), (call.stackBase + 704, call.index), (call.stackBase + 688, call.index), (call.stackBase + 672, call.word), (call.stackBase + 656, 0xffffffff)], stop := .running}

def state35 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.word &&& 0xffffffff) (0xffffffff) (call.length - call.index) (call.oldBX) (call.stackBase) (call.stackBase + 752) (call.result) (call.args),
   memory := memory9 call memory, pc := 197, zero := decide ((call.word &&& 0xffffffff) = 0), carry := false,
   stores := [(call.stackBase + 752, call.oldBP), (call.stackBase + 736, call.budget - debit), (call.stackBase + 744, call.result), (call.stackBase + 720, call.workspace), (call.stackBase + 728, call.length), (call.stackBase + 704, call.index), (call.stackBase + 688, call.index), (call.stackBase + 672, call.word), (call.stackBase + 656, 0xffffffff)], stop := .running}

def state36 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.word &&& 0xffffffff) (0xffffffff) (call.length - call.index) (call.oldBX) (call.stackBase) (call.stackBase + 752) (call.result) (call.args),
   memory := memory10 call memory, pc := 204, zero := decide ((call.word &&& 0xffffffff) = 0), carry := false,
   stores := [(call.stackBase + 752, call.oldBP), (call.stackBase + 736, call.budget - debit), (call.stackBase + 744, call.result), (call.stackBase + 720, call.workspace), (call.stackBase + 728, call.length), (call.stackBase + 704, call.index), (call.stackBase + 688, call.index), (call.stackBase + 672, call.word), (call.stackBase + 656, 0xffffffff), (call.stackBase + 640, call.word &&& 0xffffffff)], stop := .running}

def state37 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.word &&& 0xffffffff) (0xffffffff) (call.length - call.index) (call.oldBX) (call.stackBase) (call.stackBase + 752) (call.result) (call.args),
   memory := memory10 call memory, pc := 211, zero := decide ((call.word &&& 0xffffffff) = 0), carry := false,
   stores := [(call.stackBase + 752, call.oldBP), (call.stackBase + 736, call.budget - debit), (call.stackBase + 744, call.result), (call.stackBase + 720, call.workspace), (call.stackBase + 728, call.length), (call.stackBase + 704, call.index), (call.stackBase + 688, call.index), (call.stackBase + 672, call.word), (call.stackBase + 656, 0xffffffff), (call.stackBase + 640, call.word &&& 0xffffffff)], stop := .running}

def state38 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.word &&& 0xffffffff) (0xffffffff) (call.length - call.index) (call.oldBX) (call.stackBase) (call.stackBase + 752) (call.result) (call.args),
   memory := memory10 call memory, pc := 218, zero := decide ((call.word &&& 0xffffffff) = 0), carry := false,
   stores := [(call.stackBase + 752, call.oldBP), (call.stackBase + 736, call.budget - debit), (call.stackBase + 744, call.result), (call.stackBase + 720, call.workspace), (call.stackBase + 728, call.length), (call.stackBase + 704, call.index), (call.stackBase + 688, call.index), (call.stackBase + 672, call.word), (call.stackBase + 656, 0xffffffff), (call.stackBase + 640, call.word &&& 0xffffffff)], stop := .running}

def state39 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.word &&& 0xffffffff) (0xffffffff) (call.length - call.index) (call.oldBX) (call.stackBase) (call.stackBase + 752) (call.result) (call.args),
   memory := memory11 call memory, pc := 225, zero := decide ((call.word &&& 0xffffffff) = 0), carry := false,
   stores := [(call.stackBase + 752, call.oldBP), (call.stackBase + 736, call.budget - debit), (call.stackBase + 744, call.result), (call.stackBase + 720, call.workspace), (call.stackBase + 728, call.length), (call.stackBase + 704, call.index), (call.stackBase + 688, call.index), (call.stackBase + 672, call.word), (call.stackBase + 656, 0xffffffff), (call.stackBase + 640, call.word &&& 0xffffffff), (call.result, call.word &&& 0xffffffff)], stop := .running}

def state40 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.word &&& 0xffffffff) (0xffffffff) (call.length - call.index) (call.oldBX) (call.stackBase + 760) (call.oldBP) (call.result) (call.args),
   memory := memory11 call memory, pc := 226, zero := decide ((call.word &&& 0xffffffff) = 0), carry := false,
   stores := [(call.stackBase + 752, call.oldBP), (call.stackBase + 736, call.budget - debit), (call.stackBase + 744, call.result), (call.stackBase + 720, call.workspace), (call.stackBase + 728, call.length), (call.stackBase + 704, call.index), (call.stackBase + 688, call.index), (call.stackBase + 672, call.word), (call.stackBase + 656, 0xffffffff), (call.stackBase + 640, call.word &&& 0xffffffff), (call.result, call.word &&& 0xffffffff)], stop := .running}

def state41 (call : Call) (memory : WordMemory) : State :=
  {registers := registerFile (call.word &&& 0xffffffff) (0xffffffff) (call.length - call.index) (call.oldBX) (call.stackBase + 768) (call.oldBP) (call.result) (call.args),
   memory := memory11 call memory, pc := call.returnPC, zero := decide ((call.word &&& 0xffffffff) = 0), carry := false,
   stores := [(call.stackBase + 752, call.oldBP), (call.stackBase + 736, call.budget - debit), (call.stackBase + 744, call.result), (call.stackBase + 720, call.workspace), (call.stackBase + 728, call.length), (call.stackBase + 704, call.index), (call.stackBase + 688, call.index), (call.stackBase + 672, call.word), (call.stackBase + 656, 0xffffffff), (call.stackBase + 640, call.word &&& 0xffffffff), (call.result, call.word &&& 0xffffffff)], stop := .returned}

theorem step_21 (call : Call) (memory : WordMemory) (ready : EntryReady call memory)
    (readable : call.index + 8 ≤ call.length)
    (wordRead : memory (call.workspace + call.index) = some call.word) :
    step program (state21 call memory) = state22 call memory := by
  have within : call.index < call.length := by omega
  have indexLE : call.index ≤ call.length := by omega
  have notEqual : call.index ≠ call.length := by omega
  have notBorrow : ¬ call.length < call.index := by omega
  have remainder : 8 ≤ call.length - call.index := by omega
  have remainderNonzero : call.length - call.index ≠ 0 := by omega
  have notSmall : ¬ call.length - call.index < 8 := by omega
  have sm := stack_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have wm : (call.workspace + call.index) % modulus = call.workspace + call.index := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have workspaceMod : call.workspace % modulus = call.workspace := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have resultMod : call.result % modulus = call.result := by
    apply Nat.mod_eq_of_lt
    have := ready.resultBound
    omega
  have noAddCarry : ¬ modulus ≤ call.workspace + call.index := by
    have := ready.workspaceBound
    omega
  have workspaceApart : ∀ n, n < 768 → call.workspace + call.index ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (disjoint_addresses _ _ _ _ n call.index ready.stackWorkspace small within)
  have resultApart : ∀ n, n < 768 → call.result ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (by simpa using disjoint_addresses _ _ _ _ n 0 ready.stackResult small (by decide))
  have stackApartResult : ∀ n, n < 768 → call.stackBase + n ≠ call.result := by
    intro n small
    exact Ne.symm (resultApart n small)
  simp [step, state21, state22, execute, HiaF127Machine.read, HiaF127Machine.write,
    condition, address, store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, memory8, memory9, memory10, memory11, add64, sub_offset, sub64_no_borrow,
    within, indexLE, notEqual, notBorrow, remainder, remainderNonzero, notSmall, sm, sm0, wm,
    workspaceMod, resultMod, noAddCarry, workspaceApart, resultApart, stackApartResult,
    wordRead, ready.returnWord, Nat.add_assoc]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_22 (call : Call) (memory : WordMemory) (ready : EntryReady call memory)
    (readable : call.index + 8 ≤ call.length)
    (wordRead : memory (call.workspace + call.index) = some call.word) :
    step program (state22 call memory) = state23 call memory := by
  have within : call.index < call.length := by omega
  have indexLE : call.index ≤ call.length := by omega
  have notEqual : call.index ≠ call.length := by omega
  have notBorrow : ¬ call.length < call.index := by omega
  have remainder : 8 ≤ call.length - call.index := by omega
  have remainderNonzero : call.length - call.index ≠ 0 := by omega
  have notSmall : ¬ call.length - call.index < 8 := by omega
  have sm := stack_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have wm : (call.workspace + call.index) % modulus = call.workspace + call.index := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have workspaceMod : call.workspace % modulus = call.workspace := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have resultMod : call.result % modulus = call.result := by
    apply Nat.mod_eq_of_lt
    have := ready.resultBound
    omega
  have noAddCarry : ¬ modulus ≤ call.workspace + call.index := by
    have := ready.workspaceBound
    omega
  have workspaceApart : ∀ n, n < 768 → call.workspace + call.index ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (disjoint_addresses _ _ _ _ n call.index ready.stackWorkspace small within)
  have resultApart : ∀ n, n < 768 → call.result ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (by simpa using disjoint_addresses _ _ _ _ n 0 ready.stackResult small (by decide))
  have stackApartResult : ∀ n, n < 768 → call.stackBase + n ≠ call.result := by
    intro n small
    exact Ne.symm (resultApart n small)
  simp [step, state22, state23, execute, HiaF127Machine.read, HiaF127Machine.write,
    condition, address, store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, memory8, memory9, memory10, memory11, add64, sub_offset, sub64_no_borrow,
    within, indexLE, notEqual, notBorrow, remainder, remainderNonzero, notSmall, sm, sm0, wm,
    workspaceMod, resultMod, noAddCarry, workspaceApart, resultApart, stackApartResult,
    wordRead, ready.returnWord, Nat.add_assoc]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_23 (call : Call) (memory : WordMemory) (ready : EntryReady call memory)
    (readable : call.index + 8 ≤ call.length)
    (wordRead : memory (call.workspace + call.index) = some call.word) :
    step program (state23 call memory) = state24 call memory := by
  have within : call.index < call.length := by omega
  have indexLE : call.index ≤ call.length := by omega
  have notEqual : call.index ≠ call.length := by omega
  have notBorrow : ¬ call.length < call.index := by omega
  have remainder : 8 ≤ call.length - call.index := by omega
  have remainderNonzero : call.length - call.index ≠ 0 := by omega
  have notSmall : ¬ call.length - call.index < 8 := by omega
  have sm := stack_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have wm : (call.workspace + call.index) % modulus = call.workspace + call.index := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have workspaceMod : call.workspace % modulus = call.workspace := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have resultMod : call.result % modulus = call.result := by
    apply Nat.mod_eq_of_lt
    have := ready.resultBound
    omega
  have noAddCarry : ¬ modulus ≤ call.workspace + call.index := by
    have := ready.workspaceBound
    omega
  have workspaceApart : ∀ n, n < 768 → call.workspace + call.index ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (disjoint_addresses _ _ _ _ n call.index ready.stackWorkspace small within)
  have resultApart : ∀ n, n < 768 → call.result ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (by simpa using disjoint_addresses _ _ _ _ n 0 ready.stackResult small (by decide))
  have stackApartResult : ∀ n, n < 768 → call.stackBase + n ≠ call.result := by
    intro n small
    exact Ne.symm (resultApart n small)
  simp [step, state23, state24, execute, HiaF127Machine.read, HiaF127Machine.write,
    condition, address, store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, memory8, memory9, memory10, memory11, add64, sub_offset, sub64_no_borrow,
    within, indexLE, notEqual, notBorrow, remainder, remainderNonzero, notSmall, sm, sm0, wm,
    workspaceMod, resultMod, noAddCarry, workspaceApart, resultApart, stackApartResult,
    wordRead, ready.returnWord, Nat.add_assoc]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_24 (call : Call) (memory : WordMemory) (ready : EntryReady call memory)
    (readable : call.index + 8 ≤ call.length)
    (wordRead : memory (call.workspace + call.index) = some call.word) :
    step program (state24 call memory) = state25 call memory := by
  have within : call.index < call.length := by omega
  have indexLE : call.index ≤ call.length := by omega
  have notEqual : call.index ≠ call.length := by omega
  have notBorrow : ¬ call.length < call.index := by omega
  have remainder : 8 ≤ call.length - call.index := by omega
  have remainderNonzero : call.length - call.index ≠ 0 := by omega
  have notSmall : ¬ call.length - call.index < 8 := by omega
  have sm := stack_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have wm : (call.workspace + call.index) % modulus = call.workspace + call.index := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have workspaceMod : call.workspace % modulus = call.workspace := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have resultMod : call.result % modulus = call.result := by
    apply Nat.mod_eq_of_lt
    have := ready.resultBound
    omega
  have noAddCarry : ¬ modulus ≤ call.workspace + call.index := by
    have := ready.workspaceBound
    omega
  have workspaceApart : ∀ n, n < 768 → call.workspace + call.index ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (disjoint_addresses _ _ _ _ n call.index ready.stackWorkspace small within)
  have resultApart : ∀ n, n < 768 → call.result ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (by simpa using disjoint_addresses _ _ _ _ n 0 ready.stackResult small (by decide))
  have stackApartResult : ∀ n, n < 768 → call.stackBase + n ≠ call.result := by
    intro n small
    exact Ne.symm (resultApart n small)
  simp [step, state24, state25, execute, HiaF127Machine.read, HiaF127Machine.write,
    condition, address, store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, memory8, memory9, memory10, memory11, add64, sub_offset, sub64_no_borrow,
    within, indexLE, notEqual, notBorrow, remainder, remainderNonzero, notSmall, sm, sm0, wm,
    workspaceMod, resultMod, noAddCarry, workspaceApart, resultApart, stackApartResult,
    wordRead, ready.returnWord, Nat.add_assoc]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_25 (call : Call) (memory : WordMemory) (ready : EntryReady call memory)
    (readable : call.index + 8 ≤ call.length)
    (wordRead : memory (call.workspace + call.index) = some call.word) :
    step program (state25 call memory) = state26 call memory := by
  have within : call.index < call.length := by omega
  have indexLE : call.index ≤ call.length := by omega
  have notEqual : call.index ≠ call.length := by omega
  have notBorrow : ¬ call.length < call.index := by omega
  have remainder : 8 ≤ call.length - call.index := by omega
  have remainderNonzero : call.length - call.index ≠ 0 := by omega
  have notSmall : ¬ call.length - call.index < 8 := by omega
  have sm := stack_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have wm : (call.workspace + call.index) % modulus = call.workspace + call.index := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have workspaceMod : call.workspace % modulus = call.workspace := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have resultMod : call.result % modulus = call.result := by
    apply Nat.mod_eq_of_lt
    have := ready.resultBound
    omega
  have noAddCarry : ¬ modulus ≤ call.workspace + call.index := by
    have := ready.workspaceBound
    omega
  have workspaceApart : ∀ n, n < 768 → call.workspace + call.index ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (disjoint_addresses _ _ _ _ n call.index ready.stackWorkspace small within)
  have resultApart : ∀ n, n < 768 → call.result ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (by simpa using disjoint_addresses _ _ _ _ n 0 ready.stackResult small (by decide))
  have stackApartResult : ∀ n, n < 768 → call.stackBase + n ≠ call.result := by
    intro n small
    exact Ne.symm (resultApart n small)
  simp [step, state25, state26, execute, HiaF127Machine.read, HiaF127Machine.write,
    condition, address, store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, memory8, memory9, memory10, memory11, add64, sub_offset, sub64_no_borrow,
    within, indexLE, notEqual, notBorrow, remainder, remainderNonzero, notSmall, sm, sm0, wm,
    workspaceMod, resultMod, noAddCarry, workspaceApart, resultApart, stackApartResult,
    wordRead, ready.returnWord, Nat.add_assoc]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_26 (call : Call) (memory : WordMemory) (ready : EntryReady call memory)
    (readable : call.index + 8 ≤ call.length)
    (wordRead : memory (call.workspace + call.index) = some call.word) :
    step program (state26 call memory) = state27 call memory := by
  have within : call.index < call.length := by omega
  have indexLE : call.index ≤ call.length := by omega
  have notEqual : call.index ≠ call.length := by omega
  have notBorrow : ¬ call.length < call.index := by omega
  have remainder : 8 ≤ call.length - call.index := by omega
  have remainderNonzero : call.length - call.index ≠ 0 := by omega
  have notSmall : ¬ call.length - call.index < 8 := by omega
  have sm := stack_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have wm : (call.workspace + call.index) % modulus = call.workspace + call.index := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have workspaceMod : call.workspace % modulus = call.workspace := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have resultMod : call.result % modulus = call.result := by
    apply Nat.mod_eq_of_lt
    have := ready.resultBound
    omega
  have noAddCarry : ¬ modulus ≤ call.workspace + call.index := by
    have := ready.workspaceBound
    omega
  have workspaceApart : ∀ n, n < 768 → call.workspace + call.index ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (disjoint_addresses _ _ _ _ n call.index ready.stackWorkspace small within)
  have resultApart : ∀ n, n < 768 → call.result ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (by simpa using disjoint_addresses _ _ _ _ n 0 ready.stackResult small (by decide))
  have stackApartResult : ∀ n, n < 768 → call.stackBase + n ≠ call.result := by
    intro n small
    exact Ne.symm (resultApart n small)
  simp [step, state26, state27, execute, HiaF127Machine.read, HiaF127Machine.write,
    condition, address, store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, memory8, memory9, memory10, memory11, add64, sub_offset, sub64_no_borrow,
    within, indexLE, notEqual, notBorrow, remainder, remainderNonzero, notSmall, sm, sm0, wm,
    workspaceMod, resultMod, noAddCarry, workspaceApart, resultApart, stackApartResult,
    wordRead, ready.returnWord, Nat.add_assoc]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_27 (call : Call) (memory : WordMemory) (ready : EntryReady call memory)
    (readable : call.index + 8 ≤ call.length)
    (wordRead : memory (call.workspace + call.index) = some call.word) :
    step program (state27 call memory) = state28 call memory := by
  have within : call.index < call.length := by omega
  have indexLE : call.index ≤ call.length := by omega
  have notEqual : call.index ≠ call.length := by omega
  have notBorrow : ¬ call.length < call.index := by omega
  have remainder : 8 ≤ call.length - call.index := by omega
  have remainderNonzero : call.length - call.index ≠ 0 := by omega
  have notSmall : ¬ call.length - call.index < 8 := by omega
  have sm := stack_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have wm : (call.workspace + call.index) % modulus = call.workspace + call.index := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have workspaceMod : call.workspace % modulus = call.workspace := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have resultMod : call.result % modulus = call.result := by
    apply Nat.mod_eq_of_lt
    have := ready.resultBound
    omega
  have noAddCarry : ¬ modulus ≤ call.workspace + call.index := by
    have := ready.workspaceBound
    omega
  have workspaceApart : ∀ n, n < 768 → call.workspace + call.index ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (disjoint_addresses _ _ _ _ n call.index ready.stackWorkspace small within)
  have resultApart : ∀ n, n < 768 → call.result ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (by simpa using disjoint_addresses _ _ _ _ n 0 ready.stackResult small (by decide))
  have stackApartResult : ∀ n, n < 768 → call.stackBase + n ≠ call.result := by
    intro n small
    exact Ne.symm (resultApart n small)
  simp [step, state27, state28, execute, HiaF127Machine.read, HiaF127Machine.write,
    condition, address, store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, memory8, memory9, memory10, memory11, add64, sub_offset, sub64_no_borrow,
    within, indexLE, notEqual, notBorrow, remainder, remainderNonzero, notSmall, sm, sm0, wm,
    workspaceMod, resultMod, noAddCarry, workspaceApart, resultApart, stackApartResult,
    wordRead, ready.returnWord, Nat.add_assoc]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_28 (call : Call) (memory : WordMemory) (ready : EntryReady call memory)
    (readable : call.index + 8 ≤ call.length)
    (wordRead : memory (call.workspace + call.index) = some call.word) :
    step program (state28 call memory) = state29 call memory := by
  have within : call.index < call.length := by omega
  have indexLE : call.index ≤ call.length := by omega
  have notEqual : call.index ≠ call.length := by omega
  have notBorrow : ¬ call.length < call.index := by omega
  have remainder : 8 ≤ call.length - call.index := by omega
  have remainderNonzero : call.length - call.index ≠ 0 := by omega
  have notSmall : ¬ call.length - call.index < 8 := by omega
  have sm := stack_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have wm : (call.workspace + call.index) % modulus = call.workspace + call.index := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have workspaceMod : call.workspace % modulus = call.workspace := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have resultMod : call.result % modulus = call.result := by
    apply Nat.mod_eq_of_lt
    have := ready.resultBound
    omega
  have noAddCarry : ¬ modulus ≤ call.workspace + call.index := by
    have := ready.workspaceBound
    omega
  have workspaceApart : ∀ n, n < 768 → call.workspace + call.index ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (disjoint_addresses _ _ _ _ n call.index ready.stackWorkspace small within)
  have resultApart : ∀ n, n < 768 → call.result ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (by simpa using disjoint_addresses _ _ _ _ n 0 ready.stackResult small (by decide))
  have stackApartResult : ∀ n, n < 768 → call.stackBase + n ≠ call.result := by
    intro n small
    exact Ne.symm (resultApart n small)
  simp [step, state28, state29, execute, HiaF127Machine.read, HiaF127Machine.write,
    condition, address, store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, memory8, memory9, memory10, memory11, add64, sub_offset, sub64_no_borrow,
    within, indexLE, notEqual, notBorrow, remainder, remainderNonzero, notSmall, sm, sm0, wm,
    workspaceMod, resultMod, noAddCarry, workspaceApart, resultApart, stackApartResult,
    wordRead, ready.returnWord, Nat.add_assoc]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_29 (call : Call) (memory : WordMemory) (ready : EntryReady call memory)
    (readable : call.index + 8 ≤ call.length)
    (wordRead : memory (call.workspace + call.index) = some call.word) :
    step program (state29 call memory) = state30 call memory := by
  have within : call.index < call.length := by omega
  have indexLE : call.index ≤ call.length := by omega
  have notEqual : call.index ≠ call.length := by omega
  have notBorrow : ¬ call.length < call.index := by omega
  have remainder : 8 ≤ call.length - call.index := by omega
  have remainderNonzero : call.length - call.index ≠ 0 := by omega
  have notSmall : ¬ call.length - call.index < 8 := by omega
  have sm := stack_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have wm : (call.workspace + call.index) % modulus = call.workspace + call.index := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have workspaceMod : call.workspace % modulus = call.workspace := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have resultMod : call.result % modulus = call.result := by
    apply Nat.mod_eq_of_lt
    have := ready.resultBound
    omega
  have noAddCarry : ¬ modulus ≤ call.workspace + call.index := by
    have := ready.workspaceBound
    omega
  have workspaceApart : ∀ n, n < 768 → call.workspace + call.index ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (disjoint_addresses _ _ _ _ n call.index ready.stackWorkspace small within)
  have resultApart : ∀ n, n < 768 → call.result ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (by simpa using disjoint_addresses _ _ _ _ n 0 ready.stackResult small (by decide))
  have stackApartResult : ∀ n, n < 768 → call.stackBase + n ≠ call.result := by
    intro n small
    exact Ne.symm (resultApart n small)
  simp [step, state29, state30, execute, HiaF127Machine.read, HiaF127Machine.write,
    condition, address, store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, memory8, memory9, memory10, memory11, add64, sub_offset, sub64_no_borrow,
    within, indexLE, notEqual, notBorrow, remainder, remainderNonzero, notSmall, sm, sm0, wm,
    workspaceMod, resultMod, noAddCarry, workspaceApart, resultApart, stackApartResult,
    wordRead, ready.returnWord, Nat.add_assoc]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_30 (call : Call) (memory : WordMemory) (ready : EntryReady call memory)
    (readable : call.index + 8 ≤ call.length)
    (wordRead : memory (call.workspace + call.index) = some call.word) :
    step program (state30 call memory) = state31 call memory := by
  have within : call.index < call.length := by omega
  have indexLE : call.index ≤ call.length := by omega
  have notEqual : call.index ≠ call.length := by omega
  have notBorrow : ¬ call.length < call.index := by omega
  have remainder : 8 ≤ call.length - call.index := by omega
  have remainderNonzero : call.length - call.index ≠ 0 := by omega
  have notSmall : ¬ call.length - call.index < 8 := by omega
  have sm := stack_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have wm : (call.workspace + call.index) % modulus = call.workspace + call.index := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have workspaceMod : call.workspace % modulus = call.workspace := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have resultMod : call.result % modulus = call.result := by
    apply Nat.mod_eq_of_lt
    have := ready.resultBound
    omega
  have noAddCarry : ¬ modulus ≤ call.workspace + call.index := by
    have := ready.workspaceBound
    omega
  have workspaceApart : ∀ n, n < 768 → call.workspace + call.index ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (disjoint_addresses _ _ _ _ n call.index ready.stackWorkspace small within)
  have resultApart : ∀ n, n < 768 → call.result ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (by simpa using disjoint_addresses _ _ _ _ n 0 ready.stackResult small (by decide))
  have stackApartResult : ∀ n, n < 768 → call.stackBase + n ≠ call.result := by
    intro n small
    exact Ne.symm (resultApart n small)
  simp [step, state30, state31, execute, HiaF127Machine.read, HiaF127Machine.write,
    condition, address, store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, memory8, memory9, memory10, memory11, add64, sub_offset, sub64_no_borrow,
    within, indexLE, notEqual, notBorrow, remainder, remainderNonzero, notSmall, sm, sm0, wm,
    workspaceMod, resultMod, noAddCarry, workspaceApart, resultApart, stackApartResult,
    wordRead, ready.returnWord, Nat.add_assoc]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_31 (call : Call) (memory : WordMemory) (ready : EntryReady call memory)
    (readable : call.index + 8 ≤ call.length)
    (wordRead : memory (call.workspace + call.index) = some call.word) :
    step program (state31 call memory) = state32 call memory := by
  have within : call.index < call.length := by omega
  have indexLE : call.index ≤ call.length := by omega
  have notEqual : call.index ≠ call.length := by omega
  have notBorrow : ¬ call.length < call.index := by omega
  have remainder : 8 ≤ call.length - call.index := by omega
  have remainderNonzero : call.length - call.index ≠ 0 := by omega
  have notSmall : ¬ call.length - call.index < 8 := by omega
  have sm := stack_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have wm : (call.workspace + call.index) % modulus = call.workspace + call.index := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have workspaceMod : call.workspace % modulus = call.workspace := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have resultMod : call.result % modulus = call.result := by
    apply Nat.mod_eq_of_lt
    have := ready.resultBound
    omega
  have noAddCarry : ¬ modulus ≤ call.workspace + call.index := by
    have := ready.workspaceBound
    omega
  have workspaceApart : ∀ n, n < 768 → call.workspace + call.index ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (disjoint_addresses _ _ _ _ n call.index ready.stackWorkspace small within)
  have resultApart : ∀ n, n < 768 → call.result ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (by simpa using disjoint_addresses _ _ _ _ n 0 ready.stackResult small (by decide))
  have stackApartResult : ∀ n, n < 768 → call.stackBase + n ≠ call.result := by
    intro n small
    exact Ne.symm (resultApart n small)
  simp [step, state31, state32, execute, HiaF127Machine.read, HiaF127Machine.write,
    condition, address, store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, memory8, memory9, memory10, memory11, add64, sub_offset, sub64_no_borrow,
    within, indexLE, notEqual, notBorrow, remainder, remainderNonzero, notSmall, sm, sm0, wm,
    workspaceMod, resultMod, noAddCarry, workspaceApart, resultApart, stackApartResult,
    wordRead, ready.returnWord, Nat.add_assoc]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_32 (call : Call) (memory : WordMemory) (ready : EntryReady call memory)
    (readable : call.index + 8 ≤ call.length)
    (wordRead : memory (call.workspace + call.index) = some call.word) :
    step program (state32 call memory) = state33 call memory := by
  have within : call.index < call.length := by omega
  have indexLE : call.index ≤ call.length := by omega
  have notEqual : call.index ≠ call.length := by omega
  have notBorrow : ¬ call.length < call.index := by omega
  have remainder : 8 ≤ call.length - call.index := by omega
  have remainderNonzero : call.length - call.index ≠ 0 := by omega
  have notSmall : ¬ call.length - call.index < 8 := by omega
  have sm := stack_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have wm : (call.workspace + call.index) % modulus = call.workspace + call.index := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have workspaceMod : call.workspace % modulus = call.workspace := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have resultMod : call.result % modulus = call.result := by
    apply Nat.mod_eq_of_lt
    have := ready.resultBound
    omega
  have noAddCarry : ¬ modulus ≤ call.workspace + call.index := by
    have := ready.workspaceBound
    omega
  have workspaceApart : ∀ n, n < 768 → call.workspace + call.index ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (disjoint_addresses _ _ _ _ n call.index ready.stackWorkspace small within)
  have resultApart : ∀ n, n < 768 → call.result ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (by simpa using disjoint_addresses _ _ _ _ n 0 ready.stackResult small (by decide))
  have stackApartResult : ∀ n, n < 768 → call.stackBase + n ≠ call.result := by
    intro n small
    exact Ne.symm (resultApart n small)
  simp [step, state32, state33, execute, HiaF127Machine.read, HiaF127Machine.write,
    condition, address, store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, memory8, memory9, memory10, memory11, add64, sub_offset, sub64_no_borrow,
    within, indexLE, notEqual, notBorrow, remainder, remainderNonzero, notSmall, sm, sm0, wm,
    workspaceMod, resultMod, noAddCarry, workspaceApart, resultApart, stackApartResult,
    wordRead, ready.returnWord, Nat.add_assoc]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_33 (call : Call) (memory : WordMemory) (ready : EntryReady call memory)
    (readable : call.index + 8 ≤ call.length)
    (wordRead : memory (call.workspace + call.index) = some call.word) :
    step program (state33 call memory) = state34 call memory := by
  have within : call.index < call.length := by omega
  have indexLE : call.index ≤ call.length := by omega
  have notEqual : call.index ≠ call.length := by omega
  have notBorrow : ¬ call.length < call.index := by omega
  have remainder : 8 ≤ call.length - call.index := by omega
  have remainderNonzero : call.length - call.index ≠ 0 := by omega
  have notSmall : ¬ call.length - call.index < 8 := by omega
  have sm := stack_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have wm : (call.workspace + call.index) % modulus = call.workspace + call.index := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have workspaceMod : call.workspace % modulus = call.workspace := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have resultMod : call.result % modulus = call.result := by
    apply Nat.mod_eq_of_lt
    have := ready.resultBound
    omega
  have noAddCarry : ¬ modulus ≤ call.workspace + call.index := by
    have := ready.workspaceBound
    omega
  have workspaceApart : ∀ n, n < 768 → call.workspace + call.index ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (disjoint_addresses _ _ _ _ n call.index ready.stackWorkspace small within)
  have resultApart : ∀ n, n < 768 → call.result ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (by simpa using disjoint_addresses _ _ _ _ n 0 ready.stackResult small (by decide))
  have stackApartResult : ∀ n, n < 768 → call.stackBase + n ≠ call.result := by
    intro n small
    exact Ne.symm (resultApart n small)
  simp [step, state33, state34, execute, HiaF127Machine.read, HiaF127Machine.write,
    condition, address, store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, memory8, memory9, memory10, memory11, add64, sub_offset, sub64_no_borrow,
    within, indexLE, notEqual, notBorrow, remainder, remainderNonzero, notSmall, sm, sm0, wm,
    workspaceMod, resultMod, noAddCarry, workspaceApart, resultApart, stackApartResult,
    wordRead, ready.returnWord, Nat.add_assoc]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_34 (call : Call) (memory : WordMemory) (ready : EntryReady call memory)
    (readable : call.index + 8 ≤ call.length)
    (wordRead : memory (call.workspace + call.index) = some call.word) :
    step program (state34 call memory) = state35 call memory := by
  have within : call.index < call.length := by omega
  have indexLE : call.index ≤ call.length := by omega
  have notEqual : call.index ≠ call.length := by omega
  have notBorrow : ¬ call.length < call.index := by omega
  have remainder : 8 ≤ call.length - call.index := by omega
  have remainderNonzero : call.length - call.index ≠ 0 := by omega
  have notSmall : ¬ call.length - call.index < 8 := by omega
  have sm := stack_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have wm : (call.workspace + call.index) % modulus = call.workspace + call.index := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have workspaceMod : call.workspace % modulus = call.workspace := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have resultMod : call.result % modulus = call.result := by
    apply Nat.mod_eq_of_lt
    have := ready.resultBound
    omega
  have noAddCarry : ¬ modulus ≤ call.workspace + call.index := by
    have := ready.workspaceBound
    omega
  have workspaceApart : ∀ n, n < 768 → call.workspace + call.index ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (disjoint_addresses _ _ _ _ n call.index ready.stackWorkspace small within)
  have resultApart : ∀ n, n < 768 → call.result ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (by simpa using disjoint_addresses _ _ _ _ n 0 ready.stackResult small (by decide))
  have stackApartResult : ∀ n, n < 768 → call.stackBase + n ≠ call.result := by
    intro n small
    exact Ne.symm (resultApart n small)
  simp [step, state34, state35, execute, HiaF127Machine.read, HiaF127Machine.write,
    condition, address, store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, memory8, memory9, memory10, memory11, add64, sub_offset, sub64_no_borrow,
    within, indexLE, notEqual, notBorrow, remainder, remainderNonzero, notSmall, sm, sm0, wm,
    workspaceMod, resultMod, noAddCarry, workspaceApart, resultApart, stackApartResult,
    wordRead, ready.returnWord, Nat.add_assoc]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_35 (call : Call) (memory : WordMemory) (ready : EntryReady call memory)
    (readable : call.index + 8 ≤ call.length)
    (wordRead : memory (call.workspace + call.index) = some call.word) :
    step program (state35 call memory) = state36 call memory := by
  have within : call.index < call.length := by omega
  have indexLE : call.index ≤ call.length := by omega
  have notEqual : call.index ≠ call.length := by omega
  have notBorrow : ¬ call.length < call.index := by omega
  have remainder : 8 ≤ call.length - call.index := by omega
  have remainderNonzero : call.length - call.index ≠ 0 := by omega
  have notSmall : ¬ call.length - call.index < 8 := by omega
  have sm := stack_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have wm : (call.workspace + call.index) % modulus = call.workspace + call.index := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have workspaceMod : call.workspace % modulus = call.workspace := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have resultMod : call.result % modulus = call.result := by
    apply Nat.mod_eq_of_lt
    have := ready.resultBound
    omega
  have noAddCarry : ¬ modulus ≤ call.workspace + call.index := by
    have := ready.workspaceBound
    omega
  have workspaceApart : ∀ n, n < 768 → call.workspace + call.index ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (disjoint_addresses _ _ _ _ n call.index ready.stackWorkspace small within)
  have resultApart : ∀ n, n < 768 → call.result ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (by simpa using disjoint_addresses _ _ _ _ n 0 ready.stackResult small (by decide))
  have stackApartResult : ∀ n, n < 768 → call.stackBase + n ≠ call.result := by
    intro n small
    exact Ne.symm (resultApart n small)
  simp [step, state35, state36, execute, HiaF127Machine.read, HiaF127Machine.write,
    condition, address, store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, memory8, memory9, memory10, memory11, add64, sub_offset, sub64_no_borrow,
    within, indexLE, notEqual, notBorrow, remainder, remainderNonzero, notSmall, sm, sm0, wm,
    workspaceMod, resultMod, noAddCarry, workspaceApart, resultApart, stackApartResult,
    wordRead, ready.returnWord, Nat.add_assoc]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_36 (call : Call) (memory : WordMemory) (ready : EntryReady call memory)
    (readable : call.index + 8 ≤ call.length)
    (wordRead : memory (call.workspace + call.index) = some call.word) :
    step program (state36 call memory) = state37 call memory := by
  have within : call.index < call.length := by omega
  have indexLE : call.index ≤ call.length := by omega
  have notEqual : call.index ≠ call.length := by omega
  have notBorrow : ¬ call.length < call.index := by omega
  have remainder : 8 ≤ call.length - call.index := by omega
  have remainderNonzero : call.length - call.index ≠ 0 := by omega
  have notSmall : ¬ call.length - call.index < 8 := by omega
  have sm := stack_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have wm : (call.workspace + call.index) % modulus = call.workspace + call.index := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have workspaceMod : call.workspace % modulus = call.workspace := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have resultMod : call.result % modulus = call.result := by
    apply Nat.mod_eq_of_lt
    have := ready.resultBound
    omega
  have noAddCarry : ¬ modulus ≤ call.workspace + call.index := by
    have := ready.workspaceBound
    omega
  have workspaceApart : ∀ n, n < 768 → call.workspace + call.index ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (disjoint_addresses _ _ _ _ n call.index ready.stackWorkspace small within)
  have resultApart : ∀ n, n < 768 → call.result ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (by simpa using disjoint_addresses _ _ _ _ n 0 ready.stackResult small (by decide))
  have stackApartResult : ∀ n, n < 768 → call.stackBase + n ≠ call.result := by
    intro n small
    exact Ne.symm (resultApart n small)
  simp [step, state36, state37, execute, HiaF127Machine.read, HiaF127Machine.write,
    condition, address, store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, memory8, memory9, memory10, memory11, add64, sub_offset, sub64_no_borrow,
    within, indexLE, notEqual, notBorrow, remainder, remainderNonzero, notSmall, sm, sm0, wm,
    workspaceMod, resultMod, noAddCarry, workspaceApart, resultApart, stackApartResult,
    wordRead, ready.returnWord, Nat.add_assoc]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_37 (call : Call) (memory : WordMemory) (ready : EntryReady call memory)
    (readable : call.index + 8 ≤ call.length)
    (wordRead : memory (call.workspace + call.index) = some call.word) :
    step program (state37 call memory) = state38 call memory := by
  have within : call.index < call.length := by omega
  have indexLE : call.index ≤ call.length := by omega
  have notEqual : call.index ≠ call.length := by omega
  have notBorrow : ¬ call.length < call.index := by omega
  have remainder : 8 ≤ call.length - call.index := by omega
  have remainderNonzero : call.length - call.index ≠ 0 := by omega
  have notSmall : ¬ call.length - call.index < 8 := by omega
  have sm := stack_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have wm : (call.workspace + call.index) % modulus = call.workspace + call.index := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have workspaceMod : call.workspace % modulus = call.workspace := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have resultMod : call.result % modulus = call.result := by
    apply Nat.mod_eq_of_lt
    have := ready.resultBound
    omega
  have noAddCarry : ¬ modulus ≤ call.workspace + call.index := by
    have := ready.workspaceBound
    omega
  have workspaceApart : ∀ n, n < 768 → call.workspace + call.index ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (disjoint_addresses _ _ _ _ n call.index ready.stackWorkspace small within)
  have resultApart : ∀ n, n < 768 → call.result ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (by simpa using disjoint_addresses _ _ _ _ n 0 ready.stackResult small (by decide))
  have stackApartResult : ∀ n, n < 768 → call.stackBase + n ≠ call.result := by
    intro n small
    exact Ne.symm (resultApart n small)
  simp [step, state37, state38, execute, HiaF127Machine.read, HiaF127Machine.write,
    condition, address, store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, memory8, memory9, memory10, memory11, add64, sub_offset, sub64_no_borrow,
    within, indexLE, notEqual, notBorrow, remainder, remainderNonzero, notSmall, sm, sm0, wm,
    workspaceMod, resultMod, noAddCarry, workspaceApart, resultApart, stackApartResult,
    wordRead, ready.returnWord, Nat.add_assoc]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_38 (call : Call) (memory : WordMemory) (ready : EntryReady call memory)
    (readable : call.index + 8 ≤ call.length)
    (wordRead : memory (call.workspace + call.index) = some call.word) :
    step program (state38 call memory) = state39 call memory := by
  have within : call.index < call.length := by omega
  have indexLE : call.index ≤ call.length := by omega
  have notEqual : call.index ≠ call.length := by omega
  have notBorrow : ¬ call.length < call.index := by omega
  have remainder : 8 ≤ call.length - call.index := by omega
  have remainderNonzero : call.length - call.index ≠ 0 := by omega
  have notSmall : ¬ call.length - call.index < 8 := by omega
  have sm := stack_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have wm : (call.workspace + call.index) % modulus = call.workspace + call.index := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have workspaceMod : call.workspace % modulus = call.workspace := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have resultMod : call.result % modulus = call.result := by
    apply Nat.mod_eq_of_lt
    have := ready.resultBound
    omega
  have noAddCarry : ¬ modulus ≤ call.workspace + call.index := by
    have := ready.workspaceBound
    omega
  have workspaceApart : ∀ n, n < 768 → call.workspace + call.index ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (disjoint_addresses _ _ _ _ n call.index ready.stackWorkspace small within)
  have resultApart : ∀ n, n < 768 → call.result ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (by simpa using disjoint_addresses _ _ _ _ n 0 ready.stackResult small (by decide))
  have stackApartResult : ∀ n, n < 768 → call.stackBase + n ≠ call.result := by
    intro n small
    exact Ne.symm (resultApart n small)
  simp [step, state38, state39, execute, HiaF127Machine.read, HiaF127Machine.write,
    condition, address, store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, memory8, memory9, memory10, memory11, add64, sub_offset, sub64_no_borrow,
    within, indexLE, notEqual, notBorrow, remainder, remainderNonzero, notSmall, sm, sm0, wm,
    workspaceMod, resultMod, noAddCarry, workspaceApart, resultApart, stackApartResult,
    wordRead, ready.returnWord, Nat.add_assoc]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_39 (call : Call) (memory : WordMemory) (ready : EntryReady call memory)
    (readable : call.index + 8 ≤ call.length)
    (wordRead : memory (call.workspace + call.index) = some call.word) :
    step program (state39 call memory) = state40 call memory := by
  have within : call.index < call.length := by omega
  have indexLE : call.index ≤ call.length := by omega
  have notEqual : call.index ≠ call.length := by omega
  have notBorrow : ¬ call.length < call.index := by omega
  have remainder : 8 ≤ call.length - call.index := by omega
  have remainderNonzero : call.length - call.index ≠ 0 := by omega
  have notSmall : ¬ call.length - call.index < 8 := by omega
  have sm := stack_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have wm : (call.workspace + call.index) % modulus = call.workspace + call.index := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have workspaceMod : call.workspace % modulus = call.workspace := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have resultMod : call.result % modulus = call.result := by
    apply Nat.mod_eq_of_lt
    have := ready.resultBound
    omega
  have noAddCarry : ¬ modulus ≤ call.workspace + call.index := by
    have := ready.workspaceBound
    omega
  have workspaceApart : ∀ n, n < 768 → call.workspace + call.index ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (disjoint_addresses _ _ _ _ n call.index ready.stackWorkspace small within)
  have resultApart : ∀ n, n < 768 → call.result ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (by simpa using disjoint_addresses _ _ _ _ n 0 ready.stackResult small (by decide))
  have stackApartResult : ∀ n, n < 768 → call.stackBase + n ≠ call.result := by
    intro n small
    exact Ne.symm (resultApart n small)
  simp [step, state39, state40, execute, HiaF127Machine.read, HiaF127Machine.write,
    condition, address, store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, memory8, memory9, memory10, memory11, add64, sub_offset, sub64_no_borrow,
    within, indexLE, notEqual, notBorrow, remainder, remainderNonzero, notSmall, sm, sm0, wm,
    workspaceMod, resultMod, noAddCarry, workspaceApart, resultApart, stackApartResult,
    wordRead, ready.returnWord, Nat.add_assoc]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem step_40 (call : Call) (memory : WordMemory) (ready : EntryReady call memory)
    (readable : call.index + 8 ≤ call.length)
    (wordRead : memory (call.workspace + call.index) = some call.word) :
    step program (state40 call memory) = state41 call memory := by
  have within : call.index < call.length := by omega
  have indexLE : call.index ≤ call.length := by omega
  have notEqual : call.index ≠ call.length := by omega
  have notBorrow : ¬ call.length < call.index := by omega
  have remainder : 8 ≤ call.length - call.index := by omega
  have remainderNonzero : call.length - call.index ≠ 0 := by omega
  have notSmall : ¬ call.length - call.index < 8 := by omega
  have sm := stack_mod call memory ready
  have sm0 : call.stackBase % modulus = call.stackBase := by simpa using sm 0 (by decide)
  have wm : (call.workspace + call.index) % modulus = call.workspace + call.index := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have workspaceMod : call.workspace % modulus = call.workspace := by
    apply Nat.mod_eq_of_lt
    have := ready.workspaceBound
    omega
  have resultMod : call.result % modulus = call.result := by
    apply Nat.mod_eq_of_lt
    have := ready.resultBound
    omega
  have noAddCarry : ¬ modulus ≤ call.workspace + call.index := by
    have := ready.workspaceBound
    omega
  have workspaceApart : ∀ n, n < 768 → call.workspace + call.index ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (disjoint_addresses _ _ _ _ n call.index ready.stackWorkspace small within)
  have resultApart : ∀ n, n < 768 → call.result ≠ call.stackBase + n := by
    intro n small
    exact Ne.symm (by simpa using disjoint_addresses _ _ _ _ n 0 ready.stackResult small (by decide))
  have stackApartResult : ∀ n, n < 768 → call.stackBase + n ≠ call.result := by
    intro n small
    exact Ne.symm (resultApart n small)
  simp [step, state40, state41, execute, HiaF127Machine.read, HiaF127Machine.write,
    condition, address, store, memory0, memory1, memory2, memory3, memory4, memory5, memory6, memory7, memory8, memory9, memory10, memory11, add64, sub_offset, sub64_no_borrow,
    within, indexLE, notEqual, notBorrow, remainder, remainderNonzero, notSmall, sm, sm0, wm,
    workspaceMod, resultMod, noAddCarry, workspaceApart, resultApart, stackApartResult,
    wordRead, ready.returnWord, Nat.add_assoc]
  all_goals first | rfl | (congr 1; funext register; cases register <;> rfl)

theorem return_execution (call : Call) (memory : WordMemory) (ready : EntryReady call memory)
    (readable : call.index + 8 ≤ call.length)
    (wordRead : memory (call.workspace + call.index) = some call.word) :
    run 20 program (prefixState call memory) = state41 call memory := by
  rw [← final_prefix_state]
  rw [run, step_21 call memory ready readable wordRead]
  rw [run, step_22 call memory ready readable wordRead]
  rw [run, step_23 call memory ready readable wordRead]
  rw [run, step_24 call memory ready readable wordRead]
  rw [run, step_25 call memory ready readable wordRead]
  rw [run, step_26 call memory ready readable wordRead]
  rw [run, step_27 call memory ready readable wordRead]
  rw [run, step_28 call memory ready readable wordRead]
  rw [run, step_29 call memory ready readable wordRead]
  rw [run, step_30 call memory ready readable wordRead]
  rw [run, step_31 call memory ready readable wordRead]
  rw [run, step_32 call memory ready readable wordRead]
  rw [run, step_33 call memory ready readable wordRead]
  rw [run, step_34 call memory ready readable wordRead]
  rw [run, step_35 call memory ready readable wordRead]
  rw [run, step_36 call memory ready readable wordRead]
  rw [run, step_37 call memory ready readable wordRead]
  rw [run, step_38 call memory ready readable wordRead]
  rw [run, step_39 call memory ready readable wordRead]
  rw [run, step_40 call memory ready readable wordRead]
  rfl
#print axioms step_21
#print axioms step_22
#print axioms step_23
#print axioms step_24
#print axioms step_25
#print axioms step_26
#print axioms step_27
#print axioms step_28
#print axioms step_29
#print axioms step_30
#print axioms step_31
#print axioms step_32
#print axioms step_33
#print axioms step_34
#print axioms step_35
#print axioms step_36
#print axioms step_37
#print axioms step_38
#print axioms step_39
#print axioms step_40
#print axioms return_execution
end HiaF127Return
