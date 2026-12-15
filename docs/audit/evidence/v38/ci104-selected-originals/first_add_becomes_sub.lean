import Lean.Elab.Tactic.Omega

/- Independent register-machine semantics for the selected standalone HIA
   u32 profile. A register is appended by each instruction; reading a missing
   register fails. The exporter is not part of this formal definition. -/
namespace HiaSelectedCore

abbrev Word := BitVec 32

inductive Operation where
  | literal (value : Word)
  | add (left right : Nat)
  | sub (left right : Nat)

structure Program where
  code : List Operation
  result : Nat

def read (registers : List Word) (index : Nat) : Option Word := registers[index]?

def evaluate : Operation → List Word → Option Word
  | .literal value, _ => some value
  | .add left right, registers => do
      let a ← read registers left
      let b ← read registers right
      pure (a + b)
  | .sub left right, registers => do
      let a ← read registers left
      let b ← read registers right
      pure (a - b)

def executeOne (operation : Operation) (registers : List Word) : Option (List Word) :=
  (evaluate operation registers).map (fun value => registers ++ [value])

def run : List Operation → List Word → Option (List Word)
  | [], registers => some registers
  | operation :: rest, registers => (executeOne operation registers).bind (run rest)

def execute (program : Program) (arguments : List Word) : Option Word :=
  (run program.code arguments).bind (fun registers => read registers program.result)

theorem run_append (a b : List Operation) (registers : List Word) :
    run (a ++ b) registers = (run a registers).bind (run b) := by
  induction a generalizing registers with
  | nil => rfl
  | cons head rest ih =>
    simp only [List.cons_append, run]
    cases h : executeOne head registers <;> simp [h, ih]

/- The external requirement is addition modulo 2^32. It is written separately
   from the generated instruction stream and remains fixed for mutations. -/
def specification (left right : Word) : Word := left + right

end HiaSelectedCore

namespace HiaSelectedCore
def selectedProgram : Program := {
  code := [.sub 0 1, .literal (BitVec.ofNat 32 17), .add 2 3, .sub 4 3],
  result := 5
}
theorem selected_program_correct (x y : Word) :
    execute selectedProgram [x, y] = some (specification x y) := by
  simp [selectedProgram, execute, run, executeOne, evaluate, read, specification, BitVec.add_sub_cancel]
end HiaSelectedCore
#print axioms HiaSelectedCore.run_append
#print axioms HiaSelectedCore.selected_program_correct

/-
Appended to the exact HiaSelectedCore.lean model by
tools/qualify_hia_register_safety.py.  The two files form one kernel input.

These are generic theorems about the selected register machine, not a claim
that the production Python verifier or LLVM lowering has been proved sound.
-/
namespace HiaSelectedCore

def ValidOperation (available : Nat) : Operation → Prop
  | .literal _ => True
  | .add left right | .sub left right => left < available ∧ right < available

def ValidCode : List Operation → Nat → Prop
  | [], _ => True
  | operation :: rest, available =>
      ValidOperation available operation ∧ ValidCode rest (available + 1)

def WellFormed (program : Program) (arity : Nat) : Prop :=
  ValidCode program.code arity ∧ program.result < arity + program.code.length

theorem read_defined (registers : List Word) (index : Nat)
    (valid : index < registers.length) :
    ∃ value, read registers index = some value := by
  induction registers generalizing index with
  | nil => simp at valid
  | cons head rest ih =>
      cases index with
      | zero => exact ⟨head, rfl⟩
      | succ index =>
          obtain ⟨value, found⟩ := ih index (by simpa using valid)
          exact ⟨value, by simpa [read] using found⟩

theorem evaluate_total (operation : Operation) (registers : List Word)
    (valid : ValidOperation registers.length operation) :
    ∃ value, evaluate operation registers = some value := by
  cases operation with
  | literal value => exact ⟨value, rfl⟩
  | add left right =>
      obtain ⟨a, leftRead⟩ := read_defined registers left valid.1
      obtain ⟨b, rightRead⟩ := read_defined registers right valid.2
      exact ⟨a + b, by simp [evaluate, leftRead, rightRead]⟩
  | sub left right =>
      obtain ⟨a, leftRead⟩ := read_defined registers left valid.1
      obtain ⟨b, rightRead⟩ := read_defined registers right valid.2
      exact ⟨a - b, by simp [evaluate, leftRead, rightRead]⟩

theorem executeOne_total (operation : Operation) (registers : List Word)
    (valid : ValidOperation registers.length operation) :
    ∃ next, executeOne operation registers = some next ∧
      next.length = registers.length + 1 := by
  obtain ⟨value, evaluated⟩ := evaluate_total operation registers valid
  exact ⟨registers ++ [value], by simp [executeOne, evaluated], by simp⟩

theorem run_total (code : List Operation) (registers : List Word)
    (valid : ValidCode code registers.length) :
    ∃ final, run code registers = some final ∧
      final.length = registers.length + code.length := by
  induction code generalizing registers with
  | nil => exact ⟨registers, rfl, by simp⟩
  | cons operation rest ih =>
      obtain ⟨next, stepped, nextLength⟩ := executeOne_total operation registers valid.1
      have restValid : ValidCode rest next.length := by
        rw [nextLength]
        exact valid.2
      obtain ⟨final, ran, finalLength⟩ := ih next restValid
      refine ⟨final, by simp [run, stepped, ran], ?_⟩
      simp only [List.length_cons]
      omega

theorem execute_total (program : Program) (arguments : List Word)
    (valid : WellFormed program arguments.length) :
    ∃ value, execute program arguments = some value := by
  obtain ⟨final, ran, finalLength⟩ := run_total program.code arguments valid.1
  have resultValid : program.result < final.length := by
    have bound := valid.2
    omega
  obtain ⟨value, found⟩ := read_defined final program.result resultValid
  exact ⟨value, by simp [execute, ran, found]⟩

theorem read_append_existing (registers suffix : List Word) (index : Nat)
    (valid : index < registers.length) :
    read (registers ++ suffix) index = read registers index := by
  induction registers generalizing index with
  | nil => simp at valid
  | cons head rest ih =>
      cases index with
      | zero => rfl
      | succ index =>
          simpa [read] using ih index (by simpa using valid)

def appendDeadLiteral (program : Program) (value : Word) : Program :=
  { code := program.code ++ [.literal value], result := program.result }

theorem dead_literal_preserves (program : Program) (arguments : List Word)
    (value : Word) (valid : WellFormed program arguments.length) :
    execute (appendDeadLiteral program value) arguments = execute program arguments := by
  obtain ⟨final, ran, finalLength⟩ := run_total program.code arguments valid.1
  have resultValid : program.result < final.length := by
    have bound := valid.2
    omega
  have tailRan : run [.literal value] final = some (final ++ [value]) := rfl
  calc
    execute (appendDeadLiteral program value) arguments = read (final ++ [value]) program.result := by
      simp [execute, appendDeadLiteral, run_append, ran, tailRan]
    _ = read final program.result := read_append_existing final [value] program.result resultValid
    _ = execute program arguments := by simp [execute, ran]

end HiaSelectedCore

/-
Append this reviewed fragment to unchanged HiaSelectedCore.lean and
HiaRegisterSafety.lean. It is outside the retained formal/*.lean inventory.
This is an unchecked source candidate, not a new qualification result.

The named SSA evaluator does not call the register evaluator or mapping checker.
The checker binds explicit source names, instruction indices, operand positions,
output positions and the return position. All-input claims below concern only
the fixed selected source, not every program accepted by the checker.
-/
namespace HiaSelectedSsaReflection

open HiaSelectedCore

inductive SsaOperation where
  | literal (value : Word)
  | add (left right : String)
  | sub (left right : String)

structure SsaInstruction where
  output : String
  operation : SsaOperation

structure SsaProgram where
  parameters : List String
  code : List SsaInstruction
  result : String

structure MappingRow where
  operationIndex : Nat
  operandRegisters : List Nat
  resultRegister : Nat
  emitted : Operation

structure Certificate where
  inputRegisters : List Nat
  rows : List MappingRow
  resultRegister : Nat

def position (name : String) : List String → Option Nat
  | [] => none
  | head :: rest =>
      if name = head then some 0 else (position name rest).map Nat.succ

def distinctNames : List String → Bool
  | [] => true
  | name :: rest => decide (position name rest = none) && distinctNames rest

def checkOperation (names : List String) (source : SsaOperation)
    (row : MappingRow) : Bool :=
  match source, row.emitted with
  | .literal value, .literal emitted =>
      decide (value = emitted) && decide (row.operandRegisters = [])
  | .add left right, .add a b =>
      decide (position left names = some a) &&
      decide (position right names = some b) &&
      decide (row.operandRegisters = [a, b])
  | .sub left right, .sub a b =>
      decide (position left names = some a) &&
      decide (position right names = some b) &&
      decide (row.operandRegisters = [a, b])
  | _, _ => false

def checkRows (names : List String) (index : Nat) :
    List SsaInstruction → List MappingRow → Bool
  | [], [] => true
  | instruction :: rest, row :: rows =>
      decide (position instruction.output names = none) &&
      decide (row.operationIndex = index) &&
      decide (row.resultRegister = names.length) &&
      checkOperation names instruction.operation row &&
      checkRows (names ++ [instruction.output]) (index + 1) rest rows
  | _, _ => false

def checkCertificate (source : SsaProgram) (certificate : Certificate) : Bool :=
  decide (source.parameters.length = 2) &&
  distinctNames source.parameters &&
  decide (1 ≤ source.code.length) &&
  decide (source.code.length ≤ 128) &&
  decide (certificate.inputRegisters = [0, 1]) &&
  checkRows source.parameters 0 source.code certificate.rows &&
  decide (position source.result
    (source.parameters ++ source.code.map (fun instruction => instruction.output)) =
      some certificate.resultRegister)

def registerProgram (certificate : Certificate) : Program :=
  { code := certificate.rows.map (fun row => row.emitted),
    result := certificate.resultRegister }

abbrev SsaEnvironment := List (String × Word)

def readSsa (name : String) : SsaEnvironment → Option Word
  | [] => none
  | (key, value) :: rest =>
      if name = key then some value else readSsa name rest

def bindArguments : List String → List Word → Option SsaEnvironment
  | [], [] => some []
  | name :: names, value :: values =>
      (bindArguments names values).map (fun rest => (name, value) :: rest)
  | _, _ => none

def evaluateSsa : SsaOperation → SsaEnvironment → Option Word
  | .literal value, _ => some value
  | .add left right, environment => do
      let a ← readSsa left environment
      let b ← readSsa right environment
      pure (a + b)
  | .sub left right, environment => do
      let a ← readSsa left environment
      let b ← readSsa right environment
      pure (a - b)

def stepSsa (instruction : SsaInstruction)
    (environment : SsaEnvironment) : Option SsaEnvironment :=
  if readSsa instruction.output environment = none then
    (evaluateSsa instruction.operation environment).map
      (fun value => environment ++ [(instruction.output, value)])
  else none

def runSsa : List SsaInstruction → SsaEnvironment → Option SsaEnvironment
  | [], environment => some environment
  | instruction :: rest, environment =>
      (stepSsa instruction environment).bind (runSsa rest)

def executeSsa (source : SsaProgram) (arguments : List Word) : Option Word :=
  if distinctNames source.parameters = true then do
    let environment ← bindArguments source.parameters arguments
    let final ← runSsa source.code environment
    readSsa source.result final
  else none

-- BEGIN FIXED SELECTED DATA
def selectedSsa : SsaProgram :=
  { parameters := ["left", "right"],
    code := [
      { output := "sum", operation := .add "left" "right" },
      { output := "bias", operation := .literal (BitVec.ofNat 32 17) },
      { output := "biased", operation := .add "sum" "bias" },
      { output := "restored", operation := .sub "biased" "bias" }
    ],
    result := "restored" }

def selectedCertificate : Certificate :=
  { inputRegisters := [0, 1],
    rows := [
      { operationIndex := 0, operandRegisters := [0, 1],
        resultRegister := 2, emitted := .add 0 1 },
      { operationIndex := 1, operandRegisters := [],
        resultRegister := 3, emitted := .literal (BitVec.ofNat 32 17) },
      { operationIndex := 2, operandRegisters := [2, 3],
        resultRegister := 4, emitted := .add 2 3 },
      { operationIndex := 3, operandRegisters := [4, 3],
        resultRegister := 5, emitted := .sub 4 3 }
    ],
    resultRegister := 5 }
-- END FIXED SELECTED DATA

theorem selected_certificate_checked :
    checkCertificate selectedSsa selectedCertificate = true := by
  decide

theorem selected_register_well_formed :
    WellFormed (registerProgram selectedCertificate) 2 := by
  simp [HiaSelectedCore.WellFormed, HiaSelectedCore.ValidCode,
    HiaSelectedCore.ValidOperation, registerProgram, selectedCertificate]

theorem selected_register_correct (x y : Word) :
    execute (registerProgram selectedCertificate) [x, y] =
      some (specification x y) := by
  simp [registerProgram, selectedCertificate, execute, run, executeOne,
    evaluate, HiaSelectedCore.read, specification, BitVec.add_sub_cancel]

theorem selected_ssa_correct (x y : Word) :
    executeSsa selectedSsa [x, y] = some (specification x y) := by
  simp [executeSsa, selectedSsa, distinctNames, position, bindArguments,
    runSsa, stepSsa, evaluateSsa, readSsa, specification, BitVec.add_sub_cancel]

theorem selected_semantics_agree (x y : Word) :
    execute (registerProgram selectedCertificate) [x, y] =
      executeSsa selectedSsa [x, y] := by
  rw [selected_register_correct, selected_ssa_correct]

theorem selected_reflection (x y : Word) :
    checkCertificate selectedSsa selectedCertificate = true ∧
    WellFormed (registerProgram selectedCertificate) 2 ∧
    execute (registerProgram selectedCertificate) [x, y] =
      executeSsa selectedSsa [x, y] ∧
    executeSsa selectedSsa [x, y] = some (specification x y) := by
  exact ⟨selected_certificate_checked, selected_register_well_formed,
    selected_semantics_agree x y, selected_ssa_correct x y⟩

theorem selected_register_total (x y : Word) :
    ∃ value, execute (registerProgram selectedCertificate) [x, y] = some value := by
  exact execute_total (registerProgram selectedCertificate) [x, y]
    selected_register_well_formed

def wrongOperandOrder : Certificate :=
  { selectedCertificate with rows :=
      { operationIndex := 0, operandRegisters := [1, 0],
        resultRegister := 2, emitted := .add 1 0 } ::
      selectedCertificate.rows.drop 1 }

def wrongOutputSlot : Certificate :=
  { selectedCertificate with rows :=
      { operationIndex := 0, operandRegisters := [0, 1],
        resultRegister := 3, emitted := .add 0 1 } ::
      selectedCertificate.rows.drop 1 }

def wrongReturnRegister : Certificate :=
  { selectedCertificate with resultRegister := 2 }

def wrongLiteral : Certificate :=
  { selectedCertificate with rows := [
      { operationIndex := 0, operandRegisters := [0, 1],
        resultRegister := 2, emitted := .add 0 1 },
      { operationIndex := 1, operandRegisters := [],
        resultRegister := 3, emitted := .literal (BitVec.ofNat 32 18) },
      { operationIndex := 2, operandRegisters := [2, 3],
        resultRegister := 4, emitted := .add 2 3 },
      { operationIndex := 3, operandRegisters := [4, 3],
        resultRegister := 5, emitted := .sub 4 3 }
    ] }

theorem wrong_operand_order_rejected :
    checkCertificate selectedSsa wrongOperandOrder = false := by
  decide

theorem wrong_output_slot_rejected :
    checkCertificate selectedSsa wrongOutputSlot = false := by
  decide

theorem wrong_return_register_rejected :
    checkCertificate selectedSsa wrongReturnRegister = false := by
  decide

theorem wrong_literal_rejected :
    checkCertificate selectedSsa wrongLiteral = false := by
  decide

/- Arithmetic agreement alone cannot establish the exact source mapping.
   The output-slot metadata is ignored by register execution. Returning the
   earlier sum still meets the requirement. Both fail the mapping check. -/
theorem wrong_output_slot_program_unchanged :
    registerProgram wrongOutputSlot = registerProgram selectedCertificate := by
  rfl

theorem wrong_output_slot_still_meets_specification (x y : Word) :
    execute (registerProgram wrongOutputSlot) [x, y] =
      some (specification x y) := by
  rw [wrong_output_slot_program_unchanged]
  exact selected_register_correct x y

theorem wrong_return_register_still_meets_specification (x y : Word) :
    execute (registerProgram wrongReturnRegister) [x, y] =
      some (specification x y) := by
  simp [wrongReturnRegister, registerProgram, selectedCertificate, execute,
    run, executeOne, evaluate, HiaSelectedCore.read, specification]

end HiaSelectedSsaReflection

/-
Append this source candidate after the exact e367 selected reflection fragment
and its two unchanged register-machine models. No kernel run is claimed here.

The theorem uses the existing Boolean certificate checker and the existing
independent named-SSA and positional-register interpreters. No interpreter or
certificate condition is replaced by a specification or a fixed test program.
-/
namespace HiaSsaCertificateSoundness

open HiaSelectedCore HiaSelectedSsaReflection

inductive Aligned : List String → List Word → SsaEnvironment → Prop where
  | nil : Aligned [] [] []
  | cons {names : List String} {registers : List Word}
      {environment : SsaEnvironment}
      (name : String) (value : Word)
      (tail : Aligned names registers environment) :
      Aligned (name :: names) (value :: registers) ((name, value) :: environment)

theorem aligned_length {names : List String} {registers : List Word}
    {environment : SsaEnvironment} (aligned : Aligned names registers environment) :
    names.length = registers.length := by
  induction aligned with
  | nil => rfl
  | cons name value tail ih => simpa using congrArg Nat.succ ih

theorem aligned_append {names : List String} {registers : List Word}
    {environment : SsaEnvironment} (aligned : Aligned names registers environment)
    (name : String) (value : Word) :
    Aligned (names ++ [name]) (registers ++ [value])
      (environment ++ [(name, value)]) := by
  induction aligned with
  | nil => exact Aligned.cons name value Aligned.nil
  | @cons names registers environment key head tail ih =>
      simpa only [List.cons_append] using Aligned.cons key head ih

theorem position_bound (names : List String) :
    ∀ (query : String) (slot : Nat),
      position query names = some slot → slot < names.length := by
  induction names with
  | nil =>
      intro query slot found
      simp [position] at found
  | cons key names ih =>
      intro query slot found
      by_cases same : query = key
      · have zeroSlot : 0 = slot := by simpa [position, same] using found
        simp only [List.length_cons]
        omega
      · cases tailPosition : position query names with
        | none => simp [position, same, tailPosition] at found
        | some oldSlot =>
            have nextSlot : Nat.succ oldSlot = slot := by
              simpa [position, same, tailPosition] using found
            have smaller := ih query oldSlot tailPosition
            simp only [List.length_cons]
            omega

theorem aligned_read {names : List String} {registers : List Word}
    {environment : SsaEnvironment} (aligned : Aligned names registers environment) :
    ∀ (query : String) (slot : Nat), position query names = some slot →
      readSsa query environment = HiaSelectedCore.read registers slot := by
  induction aligned with
  | nil =>
      intro query slot found
      simp [position] at found
  | @cons names registers environment key value tail ih =>
      intro query slot found
      by_cases same : query = key
      · have zeroSlot : 0 = slot := by simpa [position, same] using found
        subst slot
        simp [readSsa, same, HiaSelectedCore.read]
      · cases tailPosition : position query names with
        | none => simp [position, same, tailPosition] at found
        | some oldSlot =>
            have nextSlot : Nat.succ oldSlot = slot := by
              simpa [position, same, tailPosition] using found
            subst slot
            simpa [readSsa, same, HiaSelectedCore.read] using
              ih query oldSlot tailPosition

theorem aligned_missing {names : List String} {registers : List Word}
    {environment : SsaEnvironment} (aligned : Aligned names registers environment) :
    ∀ query, position query names = none → readSsa query environment = none := by
  induction aligned with
  | nil =>
      intro query missing
      rfl
  | @cons names registers environment key value tail ih =>
      intro query missing
      by_cases same : query = key
      · simp [position, same] at missing
      · cases tailPosition : position query names with
        | none =>
            simpa [readSsa, same] using ih query tailPosition
        | some oldSlot =>
            simp [position, same, tailPosition] at missing

theorem bind_arguments_aligned (names : List String) (registers : List Word)
    (sameLength : names.length = registers.length) :
    ∃ environment, bindArguments names registers = some environment ∧
      Aligned names registers environment := by
  induction names generalizing registers with
  | nil =>
      cases registers with
      | nil => exact ⟨[], rfl, Aligned.nil⟩
      | cons value rest => simp at sameLength
  | cons name names ih =>
      cases registers with
      | nil => simp at sameLength
      | cons value rest =>
          obtain ⟨environment, bound, aligned⟩ :=
            ih rest (by simpa using sameLength)
          refine ⟨(name, value) :: environment, ?_, Aligned.cons name value aligned⟩
          simp [bindArguments, bound]

theorem checked_operation_valid (names : List String) (source : SsaOperation)
    (row : MappingRow) (checked : checkOperation names source row = true) :
    ValidOperation names.length row.emitted := by
  cases source with
  | literal value =>
      cases emission : row.emitted with
      | literal emitted => simp [ValidOperation, emission]
      | add left right => simp [checkOperation, emission] at checked
      | sub left right => simp [checkOperation, emission] at checked
  | add left right =>
      cases emission : row.emitted with
      | literal emitted => simp [checkOperation, emission] at checked
      | sub a b => simp [checkOperation, emission] at checked
      | add a b =>
          have facts : position left names = some a ∧
              position right names = some b ∧ row.operandRegisters = [a, b] := by
            simpa only [checkOperation, emission, Bool.and_eq_true,
              decide_eq_true_eq, and_assoc] using checked
          simpa [ValidOperation, emission] using
            And.intro (position_bound names left a facts.1)
              (position_bound names right b facts.2.1)
  | sub left right =>
      cases emission : row.emitted with
      | literal emitted => simp [checkOperation, emission] at checked
      | add a b => simp [checkOperation, emission] at checked
      | sub a b =>
          have facts : position left names = some a ∧
              position right names = some b ∧ row.operandRegisters = [a, b] := by
            simpa only [checkOperation, emission, Bool.and_eq_true,
              decide_eq_true_eq, and_assoc] using checked
          simpa [ValidOperation, emission] using
            And.intro (position_bound names left a facts.1)
              (position_bound names right b facts.2.1)

theorem checked_operation_agrees {names : List String} {registers : List Word}
    {environment : SsaEnvironment} (aligned : Aligned names registers environment)
    (source : SsaOperation) (row : MappingRow)
    (checked : checkOperation names source row = true) :
    evaluateSsa source environment = evaluate row.emitted registers := by
  cases source with
  | literal value =>
      cases emission : row.emitted with
      | literal emitted =>
          have facts : value = emitted ∧ row.operandRegisters = [] := by
            simpa only [checkOperation, emission, Bool.and_eq_true,
              decide_eq_true_eq] using checked
          simp [evaluateSsa, evaluate, emission, facts.1]
      | add left right => simp [checkOperation, emission] at checked
      | sub left right => simp [checkOperation, emission] at checked
  | add left right =>
      cases emission : row.emitted with
      | literal emitted => simp [checkOperation, emission] at checked
      | sub a b => simp [checkOperation, emission] at checked
      | add a b =>
          have facts : position left names = some a ∧
              position right names = some b ∧ row.operandRegisters = [a, b] := by
            simpa only [checkOperation, emission, Bool.and_eq_true,
              decide_eq_true_eq, and_assoc] using checked
          have leftRead := aligned_read aligned left a facts.1
          have rightRead := aligned_read aligned right b facts.2.1
          simp [evaluateSsa, evaluate, emission, leftRead, rightRead]
  | sub left right =>
      cases emission : row.emitted with
      | literal emitted => simp [checkOperation, emission] at checked
      | add a b => simp [checkOperation, emission] at checked
      | sub a b =>
          have facts : position left names = some a ∧
              position right names = some b ∧ row.operandRegisters = [a, b] := by
            simpa only [checkOperation, emission, Bool.and_eq_true,
              decide_eq_true_eq, and_assoc] using checked
          have leftRead := aligned_read aligned left a facts.1
          have rightRead := aligned_read aligned right b facts.2.1
          simp [evaluateSsa, evaluate, emission, leftRead, rightRead]

theorem check_rows_cons_facts (names : List String) (index : Nat)
    (instruction : SsaInstruction) (code : List SsaInstruction)
    (row : MappingRow) (rows : List MappingRow)
    (checked : checkRows names index (instruction :: code) (row :: rows) = true) :
    position instruction.output names = none ∧
    row.operationIndex = index ∧ row.resultRegister = names.length ∧
    checkOperation names instruction.operation row = true ∧
    checkRows (names ++ [instruction.output]) (index + 1) code rows = true := by
  simpa only [checkRows, Bool.and_eq_true, decide_eq_true_eq, and_assoc] using checked

theorem check_certificate_facts (source : SsaProgram) (certificate : Certificate)
    (checked : checkCertificate source certificate = true) :
    source.parameters.length = 2 ∧ distinctNames source.parameters = true ∧
    1 ≤ source.code.length ∧ source.code.length ≤ 128 ∧
    certificate.inputRegisters = [0, 1] ∧
    checkRows source.parameters 0 source.code certificate.rows = true ∧
    position source.result
      (source.parameters ++ source.code.map (fun instruction => instruction.output)) =
        some certificate.resultRegister := by
  simpa only [checkCertificate, Bool.and_eq_true, decide_eq_true_eq, and_assoc] using checked

theorem checked_rows_valid (code : List SsaInstruction) :
    ∀ (names : List String) (index : Nat) (rows : List MappingRow),
      checkRows names index code rows = true →
      ValidCode (rows.map (fun row => row.emitted)) names.length ∧
      rows.length = code.length := by
  induction code with
  | nil =>
      intro names index rows checked
      cases rows with
      | nil => exact ⟨True.intro, rfl⟩
      | cons row rest => simp [checkRows] at checked
  | cons instruction code ih =>
      intro names index rows checked
      cases rows with
      | nil => simp [checkRows] at checked
      | cons row rows =>
          rcases check_rows_cons_facts names index instruction code row rows checked with
            ⟨fresh, operationIndex, outputSlot, operationChecked, tailChecked⟩
          obtain ⟨tailValid, sameLength⟩ :=
            ih (names ++ [instruction.output]) (index + 1) rows tailChecked
          constructor
          · change ValidOperation names.length row.emitted ∧
              ValidCode (rows.map (fun row => row.emitted)) (names.length + 1)
            exact ⟨checked_operation_valid names instruction.operation row operationChecked,
              by simpa using tailValid⟩
          · simpa only [List.length_cons] using congrArg Nat.succ sameLength

theorem checked_rows_simulate (code : List SsaInstruction) :
    ∀ (names : List String) (index : Nat) (rows : List MappingRow)
      (registers : List Word) (environment : SsaEnvironment),
      checkRows names index code rows = true → Aligned names registers environment →
      ∃ finalRegisters finalEnvironment,
        run (rows.map (fun row => row.emitted)) registers = some finalRegisters ∧
        runSsa code environment = some finalEnvironment ∧
        Aligned (names ++ code.map (fun instruction => instruction.output))
          finalRegisters finalEnvironment := by
  induction code with
  | nil =>
      intro names index rows registers environment checked aligned
      cases rows with
      | nil => exact ⟨registers, environment, rfl, rfl, by simpa using aligned⟩
      | cons row rest => simp [checkRows] at checked
  | cons instruction code ih =>
      intro names index rows registers environment checked aligned
      cases rows with
      | nil => simp [checkRows] at checked
      | cons row rows =>
          rcases check_rows_cons_facts names index instruction code row rows checked with
            ⟨fresh, operationIndex, outputSlot, operationChecked, tailChecked⟩
          have valid : ValidOperation registers.length row.emitted := by
            rw [← aligned_length aligned]
            exact checked_operation_valid names instruction.operation row operationChecked
          obtain ⟨value, evaluated⟩ := evaluate_total row.emitted registers valid
          have operationAgrees :=
            checked_operation_agrees aligned instruction.operation row operationChecked
          have freshRead := aligned_missing aligned instruction.output fresh
          have registerStep :
              executeOne row.emitted registers = some (registers ++ [value]) := by
            simp [executeOne, evaluated]
          have ssaStep : stepSsa instruction environment =
              some (environment ++ [(instruction.output, value)]) := by
            simp [stepSsa, freshRead, operationAgrees, evaluated]
          obtain ⟨finalRegisters, finalEnvironment, registerRan, ssaRan, finalAligned⟩ :=
            ih (names ++ [instruction.output]) (index + 1) rows
              (registers ++ [value]) (environment ++ [(instruction.output, value)])
              tailChecked (aligned_append aligned instruction.output value)
          refine ⟨finalRegisters, finalEnvironment, ?_, ?_, ?_⟩
          · simp [run, registerStep, registerRan]
          · simp [runSsa, ssaStep, ssaRan]
          · simpa [List.append_assoc] using finalAligned

theorem checked_certificate_well_formed (source : SsaProgram)
    (certificate : Certificate) (checked : checkCertificate source certificate = true) :
    WellFormed (registerProgram certificate) 2 := by
  rcases check_certificate_facts source certificate checked with
    ⟨arity, distinct, lowerBound, upperBound, inputSlots, rowsChecked, resultFound⟩
  obtain ⟨valid, sameLength⟩ :=
    checked_rows_valid source.code source.parameters 0 certificate.rows rowsChecked
  have resultBound := position_bound
    (source.parameters ++ source.code.map (fun instruction => instruction.output))
    source.result certificate.resultRegister resultFound
  simp only [List.length_append, List.length_map, arity] at resultBound
  constructor
  · change ValidCode (certificate.rows.map (fun row => row.emitted)) 2
    simpa only [arity] using valid
  · change certificate.resultRegister <
      2 + (certificate.rows.map (fun row => row.emitted)).length
    simpa only [List.length_map, sameLength] using resultBound

theorem checked_certificate_semantics (source : SsaProgram)
    (certificate : Certificate) (arguments : List Word)
    (checked : checkCertificate source certificate = true)
    (argumentArity : arguments.length = 2) :
    execute (registerProgram certificate) arguments = executeSsa source arguments := by
  rcases check_certificate_facts source certificate checked with
    ⟨arity, distinct, lowerBound, upperBound, inputSlots, rowsChecked, resultFound⟩
  obtain ⟨environment, bound, aligned⟩ :=
    bind_arguments_aligned source.parameters arguments (by omega)
  obtain ⟨finalRegisters, finalEnvironment, registerRan, ssaRan, finalAligned⟩ :=
    checked_rows_simulate source.code source.parameters 0 certificate.rows
      arguments environment rowsChecked aligned
  have resultRead := aligned_read finalAligned
    source.result certificate.resultRegister resultFound
  calc
    execute (registerProgram certificate) arguments =
        HiaSelectedCore.read finalRegisters certificate.resultRegister := by
      simp [execute, registerProgram, registerRan]
    _ = readSsa source.result finalEnvironment := resultRead.symm
    _ = executeSsa source arguments := by
      simp [executeSsa, distinct, bound, ssaRan]

theorem checked_certificate_total (source : SsaProgram)
    (certificate : Certificate) (arguments : List Word)
    (checked : checkCertificate source certificate = true)
    (argumentArity : arguments.length = 2) :
    ∃ value, execute (registerProgram certificate) arguments = some value ∧
      executeSsa source arguments = some value := by
  have valid : WellFormed (registerProgram certificate) arguments.length := by
    rw [argumentArity]
    exact checked_certificate_well_formed source certificate checked
  obtain ⟨value, ran⟩ := execute_total (registerProgram certificate) arguments valid
  exact ⟨value, ran,
    (checked_certificate_semantics source certificate arguments checked argumentArity).symm.trans ran⟩

theorem checked_certificate_soundness (source : SsaProgram)
    (certificate : Certificate) (checked : checkCertificate source certificate = true) :
    WellFormed (registerProgram certificate) 2 ∧
    ∀ x y : Word,
      execute (registerProgram certificate) [x, y] = executeSsa source [x, y] ∧
      ∃ value, executeSsa source [x, y] = some value := by
  refine ⟨checked_certificate_well_formed source certificate checked, ?_⟩
  intro x y
  refine ⟨checked_certificate_semantics source certificate [x, y] checked rfl, ?_⟩
  obtain ⟨value, registerResult, ssaResult⟩ :=
    checked_certificate_total source certificate [x, y] checked rfl
  exact ⟨value, ssaResult⟩

theorem selected_reflection_from_generic (x y : Word) :
    execute (registerProgram selectedCertificate) [x, y] =
      executeSsa selectedSsa [x, y] := by
  exact checked_certificate_semantics selectedSsa selectedCertificate [x, y]
    selected_certificate_checked rfl

theorem selected_specification_from_generic (x y : Word) :
    execute (registerProgram selectedCertificate) [x, y] =
      some (specification x y) := by
  rw [selected_reflection_from_generic, selected_ssa_correct]

end HiaSsaCertificateSoundness

namespace HiaSelectedProgramCertificate
open HiaSelectedCore HiaSelectedSsaReflection

def actualSsa : SsaProgram := {
  parameters := ["left", "right"],
  code := [
    { output := "sum", operation := .sub "left" "right" },
    { output := "bias", operation := .literal (BitVec.ofNat 32 17) },
    { output := "biased", operation := .add "sum" "bias" },
    { output := "restored", operation := .sub "biased" "bias" }
  ],
  result := "restored"
}

def actualCertificate : Certificate := {
  inputRegisters := [0, 1],
  rows := [
    { operationIndex := 0, operandRegisters := [0, 1], resultRegister := 2, emitted := .sub 0 1 },
    { operationIndex := 1, operandRegisters := [], resultRegister := 3, emitted := .literal (BitVec.ofNat 32 17) },
    { operationIndex := 2, operandRegisters := [2, 3], resultRegister := 4, emitted := .add 2 3 },
    { operationIndex := 3, operandRegisters := [4, 3], resultRegister := 5, emitted := .sub 4 3 }
  ],
  resultRegister := 5
}

theorem actual_certificate_checked :
    checkCertificate actualSsa actualCertificate = true := by
  decide

theorem actual_export_matches_certificate :
    HiaSelectedCore.selectedProgram = registerProgram actualCertificate := by
  rfl

theorem actual_export_matches_ssa (x y : Word) :
    execute HiaSelectedCore.selectedProgram [x, y] = executeSsa actualSsa [x, y] := by
  rw [actual_export_matches_certificate]
  exact ((HiaSsaCertificateSoundness.checked_certificate_soundness
    actualSsa actualCertificate actual_certificate_checked).2 x y).1

theorem actual_ssa_meets_fixed_specification (x y : Word) :
    executeSsa actualSsa [x, y] = some (specification x y) := by
  rw [← actual_export_matches_ssa x y]
  exact HiaSelectedCore.selected_program_correct x y

end HiaSelectedProgramCertificate
#print axioms HiaSelectedProgramCertificate.actual_certificate_checked
#print axioms HiaSelectedProgramCertificate.actual_export_matches_certificate
#print axioms HiaSelectedProgramCertificate.actual_export_matches_ssa
#print axioms HiaSelectedProgramCertificate.actual_ssa_meets_fixed_specification
