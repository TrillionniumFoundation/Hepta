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
