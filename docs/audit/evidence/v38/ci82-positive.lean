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
  decide

theorem selected_register_correct (x y : Word) :
    execute (registerProgram selectedCertificate) [x, y] =
      some (specification x y) := by
  simp [registerProgram, selectedCertificate, execute, run, executeOne,
    evaluate, read, specification, BitVec.add_sub_cancel]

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
    run, executeOne, evaluate, read, specification]

end HiaSelectedSsaReflection

#print axioms HiaSelectedCore.run_append
#print axioms HiaSelectedCore.read_defined
#print axioms HiaSelectedCore.evaluate_total
#print axioms HiaSelectedCore.executeOne_total
#print axioms HiaSelectedCore.run_total
#print axioms HiaSelectedCore.execute_total
#print axioms HiaSelectedCore.read_append_existing
#print axioms HiaSelectedCore.dead_literal_preserves
#print axioms HiaSelectedSsaReflection.selected_certificate_checked
#print axioms HiaSelectedSsaReflection.selected_register_well_formed
#print axioms HiaSelectedSsaReflection.selected_register_correct
#print axioms HiaSelectedSsaReflection.selected_ssa_correct
#print axioms HiaSelectedSsaReflection.selected_semantics_agree
#print axioms HiaSelectedSsaReflection.selected_reflection
#print axioms HiaSelectedSsaReflection.selected_register_total
#print axioms HiaSelectedSsaReflection.wrong_operand_order_rejected
#print axioms HiaSelectedSsaReflection.wrong_output_slot_rejected
#print axioms HiaSelectedSsaReflection.wrong_return_register_rejected
#print axioms HiaSelectedSsaReflection.wrong_literal_rejected
#print axioms HiaSelectedSsaReflection.wrong_output_slot_program_unchanged
#print axioms HiaSelectedSsaReflection.wrong_output_slot_still_meets_specification
#print axioms HiaSelectedSsaReflection.wrong_return_register_still_meets_specification
