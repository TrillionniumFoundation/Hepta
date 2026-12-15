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
Append after the exact HiaSelectedCore.lean and HiaRegisterSafety.lean sources.
This module defines its own named source AST, source interpreter, and compiler.
It proves this Lean compiler's refinement, not the production JSON parser,
Python exporter, native encoder, ABI, loader, or execution environment.
-/
namespace HiaNamedSelectedCore

open HiaSelectedCore

abbrev Name := String
abbrev Values := Name → Option Word

inductive Expression where
  | literal (value : Word)
  | add (left right : Name)
  | sub (left right : Name)

structure Instruction where
  output : Name
  expression : Expression

structure NamedProgram where
  first : Name
  second : Name
  code : List Instruction
  result : Name

def assign {α : Type} (environment : Name → Option α) (name : Name)
    (value : α) : Name → Option α :=
  fun query => if query = name then some value else environment query

def evaluateNamed : Expression → Values → Option Word
  | .literal value, _ => some value
  | .add left right, environment => do
      let a ← environment left
      let b ← environment right
      pure (a + b)
  | .sub left right, environment => do
      let a ← environment left
      let b ← environment right
      pure (a - b)

def stepNamed (instruction : Instruction) (environment : Values) : Option Values :=
  if environment instruction.output = none then
    (evaluateNamed instruction.expression environment).map
      (assign environment instruction.output)
  else none

def runNamed : List Instruction → Values → Option Values
  | [], environment => some environment
  | instruction :: rest, environment =>
      (stepNamed instruction environment).bind (runNamed rest)

def initialValues (first second : Name) (x y : Word) : Values :=
  assign (assign (fun _ => none) first x) second y

def executeNamed (program : NamedProgram) (x y : Word) : Option Word :=
  if program.first = program.second then none
  else (runNamed program.code (initialValues program.first program.second x y)).bind
    (fun environment => environment program.result)

structure Scope where
  next : Nat
  slot : Name → Option Nat

def emptyScope : Scope := ⟨0, fun _ => none⟩

def extendScope (scope : Scope) (name : Name) : Scope :=
  ⟨scope.next + 1, assign scope.slot name scope.next⟩

def initialScope (first second : Name) : Scope :=
  extendScope (extendScope emptyScope first) second

def compileExpression (scope : Scope) : Expression → Option Operation
  | .literal value => some (.literal value)
  | .add left right => do
      let a ← scope.slot left
      let b ← scope.slot right
      pure (.add a b)
  | .sub left right => do
      let a ← scope.slot left
      let b ← scope.slot right
      pure (.sub a b)

def compileInstruction (scope : Scope) (instruction : Instruction) :
    Option (Operation × Scope) :=
  if scope.slot instruction.output = none then
    (compileExpression scope instruction.expression).map
      (fun operation => (operation, extendScope scope instruction.output))
  else none

def compileCode : Scope → List Instruction → Option (List Operation × Scope)
  | scope, [] => some ([], scope)
  | scope, instruction :: rest => do
      let (operation, nextScope) ← compileInstruction scope instruction
      let (tail, finalScope) ← compileCode nextScope rest
      pure (operation :: tail, finalScope)

def Profile (program : NamedProgram) : Prop :=
  program.first ≠ program.second ∧ 0 < program.code.length ∧
    program.code.length ≤ 128

instance (program : NamedProgram) : Decidable (Profile program) :=
  inferInstanceAs (Decidable (program.first ≠ program.second ∧
    0 < program.code.length ∧ program.code.length ≤ 128))

def compileNamed (program : NamedProgram) : Option Program :=
  if Profile program then do
    let (code, finalScope) ← compileCode (initialScope program.first program.second) program.code
    let result ← finalScope.slot program.result
    pure ⟨code, result⟩
  else none

def ScopeValid (scope : Scope) : Prop :=
  ∀ name index, scope.slot name = some index → index < scope.next

def Corresponds (scope : Scope) (environment : Values) (registers : List Word) : Prop :=
  scope.next = registers.length ∧ ScopeValid scope ∧
    ∀ name, environment name = (scope.slot name).bind (read registers)

theorem read_appended (registers : List Word) (value : Word) :
    read (registers ++ [value]) registers.length = some value := by
  induction registers with
  | nil => rfl
  | cons head rest ih => simpa [HiaSelectedCore.read] using ih

theorem extend_scope_valid (scope : Scope) (name : Name) (valid : ScopeValid scope) :
    ScopeValid (extendScope scope name) := by
  intro query index found
  by_cases same : query = name
  · subst query
    simp [extendScope, assign] at found
    subst index
    simp [extendScope]
  · have old : scope.slot query = some index := by
      simpa [extendScope, assign, same] using found
    have bound := valid query index old
    dsimp [extendScope]
    omega

theorem corresponds_extend (scope : Scope) (environment : Values)
    (registers : List Word) (name : Name) (value : Word)
    (related : Corresponds scope environment registers) :
    Corresponds (extendScope scope name) (assign environment name value)
      (registers ++ [value]) := by
  refine ⟨?_, extend_scope_valid scope name related.2.1, ?_⟩
  · simp [extendScope, related.1]
  · intro query
    by_cases same : query = name
    · subst query
      simp [extendScope, assign, related.1, read_appended]
    · simp only [extendScope, assign, if_neg same]
      rw [related.2.2 query]
      cases found : scope.slot query with
      | none => simp [found]
      | some index =>
          have bound : index < registers.length := by
            simpa [← related.1] using related.2.1 query index found
          simp [found, read_append_existing registers [value] index bound]

theorem initial_corresponds (first second : Name) (x y : Word) :
    Corresponds (initialScope first second) (initialValues first second x y) [x, y] := by
  have empty : Corresponds emptyScope (fun _ => none) [] := by
    refine ⟨rfl, ?_, ?_⟩
    · intro name index found
      cases found
    · intro name
      rfl
  have one := corresponds_extend emptyScope (fun _ => none) [] first x empty
  have two := corresponds_extend (extendScope emptyScope first)
    (assign (fun _ => none) first x) [x] second y one
  exact two

theorem compile_expression_valid (scope : Scope) (expression : Expression)
    (operation : Operation) (valid : ScopeValid scope)
    (accepted : compileExpression scope expression = some operation) :
    ValidOperation scope.next operation := by
  cases expression with
  | literal value =>
      simp [compileExpression] at accepted
      subst operation
      trivial
  | add left right =>
      cases a : scope.slot left with
      | none => simp [compileExpression, a] at accepted
      | some li =>
          cases b : scope.slot right with
          | none => simp [compileExpression, a, b] at accepted
          | some ri =>
              simp [compileExpression, a, b] at accepted
              subst operation
              exact ⟨valid left li a, valid right ri b⟩
  | sub left right =>
      cases a : scope.slot left with
      | none => simp [compileExpression, a] at accepted
      | some li =>
          cases b : scope.slot right with
          | none => simp [compileExpression, a, b] at accepted
          | some ri =>
              simp [compileExpression, a, b] at accepted
              subst operation
              exact ⟨valid left li a, valid right ri b⟩

theorem compile_expression_correct (scope : Scope) (environment : Values)
    (registers : List Word) (expression : Expression) (operation : Operation)
    (related : Corresponds scope environment registers)
    (accepted : compileExpression scope expression = some operation) :
    evaluate operation registers = evaluateNamed expression environment := by
  cases expression with
  | literal value =>
      simp [compileExpression] at accepted
      subst operation
      rfl
  | add left right =>
      cases a : scope.slot left with
      | none => simp [compileExpression, a] at accepted
      | some li =>
          cases b : scope.slot right with
          | none => simp [compileExpression, a, b] at accepted
          | some ri =>
              simp [compileExpression, a, b] at accepted
              subst operation
              have leftValue := related.2.2 left
              have rightValue := related.2.2 right
              simp [a] at leftValue
              simp [b] at rightValue
              simp [evaluate, evaluateNamed, leftValue, rightValue]
  | sub left right =>
      cases a : scope.slot left with
      | none => simp [compileExpression, a] at accepted
      | some li =>
          cases b : scope.slot right with
          | none => simp [compileExpression, a, b] at accepted
          | some ri =>
              simp [compileExpression, a, b] at accepted
              subst operation
              have leftValue := related.2.2 left
              have rightValue := related.2.2 right
              simp [a] at leftValue
              simp [b] at rightValue
              simp [evaluate, evaluateNamed, leftValue, rightValue]

theorem compile_instruction_correct (scope nextScope : Scope)
    (environment : Values) (registers : List Word)
    (instruction : Instruction) (operation : Operation)
    (related : Corresponds scope environment registers)
    (accepted : compileInstruction scope instruction = some (operation, nextScope)) :
    ∃ nextValues nextRegisters,
      stepNamed instruction environment = some nextValues ∧
      executeOne operation registers = some nextRegisters ∧
      Corresponds nextScope nextValues nextRegisters := by
  by_cases fresh : scope.slot instruction.output = none
  · cases compiled : compileExpression scope instruction.expression with
    | none => simp [compileInstruction, fresh, compiled] at accepted
    | some op =>
        have pair : (op, extendScope scope instruction.output) = (operation, nextScope) := by
          simpa [compileInstruction, fresh, compiled] using accepted
        cases pair
        have valid : ValidOperation registers.length operation := by
          simpa [related.1] using
            compile_expression_valid scope instruction.expression operation related.2.1 compiled
        obtain ⟨value, evaluated⟩ := evaluate_total operation registers valid
        have same := compile_expression_correct scope environment registers
          instruction.expression operation related compiled
        have sourceValue : evaluateNamed instruction.expression environment = some value := by
          rw [← same]
          exact evaluated
        have freshValue : environment instruction.output = none := by
          simpa [fresh] using related.2.2 instruction.output
        refine ⟨assign environment instruction.output value, registers ++ [value], ?_, ?_,
          corresponds_extend scope environment registers instruction.output value related⟩
        · simp [stepNamed, freshValue, sourceValue]
        · simp [executeOne, evaluated]
  · simp [compileInstruction, fresh] at accepted

theorem compile_code_correct (instructions : List Instruction) :
    ∀ (scope finalScope : Scope) (environment : Values) (registers : List Word)
      (operations : List Operation),
      Corresponds scope environment registers →
      compileCode scope instructions = some (operations, finalScope) →
      ∃ finalValues finalRegisters,
        runNamed instructions environment = some finalValues ∧
        run operations registers = some finalRegisters ∧
        Corresponds finalScope finalValues finalRegisters := by
  induction instructions with
  | nil =>
      intro scope finalScope environment registers operations related accepted
      have pair : ([], scope) = (operations, finalScope) := by
        simpa [compileCode] using accepted
      cases pair
      exact ⟨environment, registers, rfl, rfl, related⟩
  | cons instruction rest ih =>
      intro scope finalScope environment registers operations related accepted
      cases first : compileInstruction scope instruction with
      | none => simp [compileCode, first] at accepted
      | some pair =>
          rcases pair with ⟨operation, nextScope⟩
          cases tail : compileCode nextScope rest with
          | none => simp [compileCode, first, tail] at accepted
          | some pair =>
              rcases pair with ⟨restOperations, lastScope⟩
              have pair : (operation :: restOperations, lastScope) =
                  (operations, finalScope) := by
                simpa [compileCode, first, tail] using accepted
              cases pair
              obtain ⟨nextValues, nextRegisters, sourceStep, targetStep, nextRelated⟩ :=
                compile_instruction_correct scope nextScope environment registers
                  instruction operation related first
              obtain ⟨finalValues, finalRegisters, sourceTail, targetTail, finalRelated⟩ :=
                ih nextScope finalScope nextValues nextRegisters restOperations nextRelated tail
              refine ⟨finalValues, finalRegisters, ?_, ?_, finalRelated⟩
              · simp [runNamed, sourceStep, sourceTail]
              · simp [run, targetStep, targetTail]

theorem accepted_program_total_and_refines (source : NamedProgram) (target : Program)
    (accepted : compileNamed source = some target) (x y : Word) :
    ∃ value, executeNamed source x y = some value ∧ execute target [x, y] = some value := by
  by_cases admitted : Profile source
  · cases body : compileCode (initialScope source.first source.second) source.code with
    | none => simp [compileNamed, admitted, body] at accepted
    | some pair =>
        rcases pair with ⟨operations, finalScope⟩
        cases result : finalScope.slot source.result with
        | none => simp [compileNamed, admitted, body, result] at accepted
        | some index =>
            have equal : ({ code := operations, result := index } : Program) = target := by
              simpa [compileNamed, admitted, body, result] using accepted
            cases equal
            obtain ⟨values, registers, sourceRun, targetRun, related⟩ :=
              compile_code_correct source.code (initialScope source.first source.second)
                finalScope (initialValues source.first source.second x y) [x, y] operations
                (initial_corresponds source.first source.second x y) body
            have bound : index < registers.length := by
              simpa [← related.1] using related.2.1 source.result index result
            obtain ⟨value, readValue⟩ := read_defined registers index bound
            have sourceValue : values source.result = some value := by
              simpa [result, readValue] using related.2.2 source.result
            refine ⟨value, ?_, ?_⟩
            · simp [executeNamed, admitted.1, sourceRun, sourceValue]
            · simp [execute, targetRun, readValue]
  · simp [compileNamed, admitted] at accepted

theorem compile_correct (source : NamedProgram) (target : Program)
    (accepted : compileNamed source = some target) (x y : Word) :
    executeNamed source x y = execute target [x, y] := by
  obtain ⟨value, sourceResult, targetResult⟩ :=
    accepted_program_total_and_refines source target accepted x y
  rw [sourceResult, targetResult]

def exampleProgram : NamedProgram :=
  { first := "left", second := "right", result := "total",
    code := [
      ⟨"bias", .literal (BitVec.ofNat 32 7)⟩,
      ⟨"shifted", .add "left" "bias"⟩,
      ⟨"restored", .sub "shifted" "bias"⟩,
      ⟨"total", .add "restored" "right"⟩] }

def exampleRegisters : Program :=
  { code := [.literal (BitVec.ofNat 32 7), .add 0 2, .sub 3 2, .add 4 1],
    result := 5 }

theorem example_accepted : compileNamed exampleProgram = some exampleRegisters := by
  rfl

theorem example_all_inputs (x y : Word) :
    executeNamed exampleProgram x y = some (x + y) := by
  rw [compile_correct exampleProgram exampleRegisters example_accepted x y]
  simp [execute, exampleRegisters, run, executeOne, evaluate, HiaSelectedCore.read,
    BitVec.add_sub_cancel]

theorem undefined_operand_rejected :
    compileNamed (NamedProgram.mk "x" "y"
      [⟨"out", .add "x" "missing"⟩] "out") = none := by
  rfl

theorem reused_parameter_rejected :
    compileNamed (NamedProgram.mk "x" "y"
      [⟨"x", .literal (BitVec.ofNat 32 1)⟩] "x") = none := by
  rfl

theorem duplicate_output_rejected :
    compileNamed (NamedProgram.mk "x" "y"
      [⟨"out", .add "x" "y"⟩, ⟨"out", .sub "x" "y"⟩] "out") = none := by
  rfl

theorem undefined_return_rejected :
    compileNamed (NamedProgram.mk "x" "y"
      [⟨"out", .add "x" "y"⟩] "missing") = none := by
  rfl

theorem duplicate_parameters_rejected :
    compileNamed (NamedProgram.mk "x" "x"
      [⟨"out", .literal (BitVec.ofNat 32 1)⟩] "out") = none := by
  rfl

theorem forward_reference_rejected :
    compileNamed (NamedProgram.mk "x" "y"
      [⟨"out", .add "x" "later"⟩, ⟨"later", .literal (BitVec.ofNat 32 1)⟩] "out") = none := by
  rfl

end HiaNamedSelectedCore


namespace HiaSelectedCore
def selectedProgram : Program := {
  code := [.sub 0 1, .literal (BitVec.ofNat 32 17), .add 2 3, .sub 4 3],
  result := 5
}
end HiaSelectedCore

namespace HiaNamedSelectedBinding
open HiaSelectedCore HiaNamedSelectedCore
def actualNamedSource : NamedProgram :=
  { first := "left", second := "right",
    code := [⟨"sum", .sub "left" "right"⟩, ⟨"bias", .literal (BitVec.ofNat 32 17)⟩, ⟨"biased", .add "sum" "bias"⟩, ⟨"restored", .sub "biased" "bias"⟩],
    result := "restored" }

theorem bound_export_accepted :
    compileNamed actualNamedSource = some HiaSelectedCore.selectedProgram := by
  rfl

theorem bound_export_refines (x y : Word) :
    executeNamed actualNamedSource x y = execute HiaSelectedCore.selectedProgram [x, y] := by
  exact compile_correct actualNamedSource HiaSelectedCore.selectedProgram bound_export_accepted x y
end HiaNamedSelectedBinding

#print axioms HiaSelectedCore.run_append
#print axioms HiaSelectedCore.read_defined
#print axioms HiaSelectedCore.evaluate_total
#print axioms HiaSelectedCore.executeOne_total
#print axioms HiaSelectedCore.run_total
#print axioms HiaSelectedCore.execute_total
#print axioms HiaSelectedCore.read_append_existing
#print axioms HiaSelectedCore.dead_literal_preserves
#print axioms HiaNamedSelectedCore.read_appended
#print axioms HiaNamedSelectedCore.extend_scope_valid
#print axioms HiaNamedSelectedCore.corresponds_extend
#print axioms HiaNamedSelectedCore.initial_corresponds
#print axioms HiaNamedSelectedCore.compile_expression_valid
#print axioms HiaNamedSelectedCore.compile_expression_correct
#print axioms HiaNamedSelectedCore.compile_instruction_correct
#print axioms HiaNamedSelectedCore.compile_code_correct
#print axioms HiaNamedSelectedCore.accepted_program_total_and_refines
#print axioms HiaNamedSelectedCore.compile_correct
#print axioms HiaNamedSelectedCore.example_accepted
#print axioms HiaNamedSelectedCore.example_all_inputs
#print axioms HiaNamedSelectedCore.undefined_operand_rejected
#print axioms HiaNamedSelectedCore.reused_parameter_rejected
#print axioms HiaNamedSelectedCore.duplicate_output_rejected
#print axioms HiaNamedSelectedCore.undefined_return_rejected
#print axioms HiaNamedSelectedCore.duplicate_parameters_rejected
#print axioms HiaNamedSelectedCore.forward_reference_rejected
#print axioms HiaNamedSelectedBinding.bound_export_accepted
#print axioms HiaNamedSelectedBinding.bound_export_refines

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

/-
Frozen semantics and proof obligations for a pure Lean model bridge.
This file declares executable AST projections and propositions to prove.
It does not assert those propositions, add axioms, or claim a kernel result.

Append after the exact common register models, the independent named compiler,
and the two fixed external reflection/certificate source files listed in PLAN.json.
No JSON parser, Python exporter, machine code, native execution, or loaded image
is represented by these definitions.
-/
namespace HiaSelectedSsaBridgeSpec

open HiaSelectedCore

def toSsaOperation : HiaNamedSelectedCore.Expression →
    HiaSelectedSsaReflection.SsaOperation
  | .literal value => .literal value
  | .add left right => .add left right
  | .sub left right => .sub left right

def fromSsaOperation : HiaSelectedSsaReflection.SsaOperation →
    HiaNamedSelectedCore.Expression
  | .literal value => .literal value
  | .add left right => .add left right
  | .sub left right => .sub left right

def toSsaInstruction (instruction : HiaNamedSelectedCore.Instruction) :
    HiaSelectedSsaReflection.SsaInstruction :=
  { output := instruction.output,
    operation := toSsaOperation instruction.expression }

def fromSsaInstruction (instruction : HiaSelectedSsaReflection.SsaInstruction) :
    HiaNamedSelectedCore.Instruction :=
  { output := instruction.output,
    expression := fromSsaOperation instruction.operation }

def toSsa (source : HiaNamedSelectedCore.NamedProgram) :
    HiaSelectedSsaReflection.SsaProgram :=
  { parameters := [source.first, source.second],
    code := source.code.map toSsaInstruction,
    result := source.result }

def fromSsa (source : HiaSelectedSsaReflection.SsaProgram) :
    Option HiaNamedSelectedCore.NamedProgram :=
  match source.parameters with
  | [first, second] =>
      some (HiaNamedSelectedCore.NamedProgram.mk first second
        (source.code.map fromSsaInstruction) source.result)
  | _ => none

def valuesOf (environment : HiaSelectedSsaReflection.SsaEnvironment) :
    HiaNamedSelectedCore.Values :=
  fun name => HiaSelectedSsaReflection.readSsa name environment

def EnvironmentAgrees (values : HiaNamedSelectedCore.Values)
    (environment : HiaSelectedSsaReflection.SsaEnvironment) : Prop :=
  ∀ name, values name = HiaSelectedSsaReflection.readSsa name environment

def positionScope (names : List String) : HiaNamedSelectedCore.Scope :=
  { next := names.length,
    slot := fun name => HiaSelectedSsaReflection.position name names }

/- The following are named proof goals, not theorem declarations or assumptions. -/
def AstRoundTrips : Prop :=
  (∀ source : HiaNamedSelectedCore.NamedProgram,
    fromSsa (toSsa source) = some source) ∧
  (∀ (source : HiaSelectedSsaReflection.SsaProgram)
      (named : HiaNamedSelectedCore.NamedProgram),
    fromSsa source = some named → toSsa named = source)

def FreshAppendAgrees : Prop :=
  ∀ (values : HiaNamedSelectedCore.Values)
    (environment : HiaSelectedSsaReflection.SsaEnvironment)
    (name : String) (value : Word),
    EnvironmentAgrees values environment →
    values name = none →
    EnvironmentAgrees (HiaNamedSelectedCore.assign values name value)
      (environment ++ [(name, value)])

def SourceSemanticsAgree : Prop :=
  ∀ (source : HiaNamedSelectedCore.NamedProgram) (x y : Word),
    HiaNamedSelectedCore.executeNamed source x y =
      HiaSelectedSsaReflection.executeSsa (toSsa source) [x, y]

def FreshPositionScopeAgrees : Prop :=
  ∀ (names : List String) (name : String),
    HiaSelectedSsaReflection.position name names = none →
    HiaNamedSelectedCore.extendScope (positionScope names) name =
      positionScope (names ++ [name])

def CheckedOperationCompiles : Prop :=
  ∀ (names : List String) (source : HiaSelectedSsaReflection.SsaOperation)
    (row : HiaSelectedSsaReflection.MappingRow),
    HiaSelectedSsaReflection.checkOperation names source row = true →
    HiaNamedSelectedCore.compileExpression (positionScope names)
      (fromSsaOperation source) = some row.emitted

def CheckedRowsCompile : Prop :=
  ∀ (names : List String) (index : Nat)
    (code : List HiaSelectedSsaReflection.SsaInstruction)
    (rows : List HiaSelectedSsaReflection.MappingRow),
    HiaSelectedSsaReflection.checkRows names index code rows = true →
    HiaNamedSelectedCore.compileCode (positionScope names)
      (code.map fromSsaInstruction) =
      some (rows.map (fun row => row.emitted),
        positionScope (names ++ code.map (fun instruction => instruction.output)))

def CheckedCertificateCompiles : Prop :=
  ∀ (source : HiaSelectedSsaReflection.SsaProgram)
    (certificate : HiaSelectedSsaReflection.Certificate),
    HiaSelectedSsaReflection.checkCertificate source certificate = true →
    ∃ named : HiaNamedSelectedCore.NamedProgram,
      fromSsa source = some named ∧
      HiaNamedSelectedCore.compileNamed named =
        some (HiaSelectedSsaReflection.registerProgram certificate)

def CheckedCertificateThreeWayAgreement : Prop :=
  ∀ (source : HiaSelectedSsaReflection.SsaProgram)
    (certificate : HiaSelectedSsaReflection.Certificate),
    HiaSelectedSsaReflection.checkCertificate source certificate = true →
    ∃ named : HiaNamedSelectedCore.NamedProgram,
      fromSsa source = some named ∧
      HiaNamedSelectedCore.compileNamed named =
        some (HiaSelectedSsaReflection.registerProgram certificate) ∧
      ∀ x y : Word,
        HiaNamedSelectedCore.executeNamed named x y =
          HiaSelectedSsaReflection.executeSsa source [x, y] ∧
        HiaSelectedSsaReflection.executeSsa source [x, y] =
          execute (HiaSelectedSsaReflection.registerProgram certificate) [x, y] ∧
        ∃ value, HiaSelectedSsaReflection.executeSsa source [x, y] = some value

end HiaSelectedSsaBridgeSpec

/-
Pure Lean bridge candidate. Append after the five frozen models and the plan
definitions. Both interpreters, compiler and certificate checker are unchanged.
No kernel result is asserted by this source file.
-/
namespace HiaSelectedSsaBridgeProof

open HiaSelectedCore HiaNamedSelectedCore HiaSelectedSsaReflection
  HiaSelectedSsaBridgeSpec

theorem operation_round_trip (expression : Expression) :
    fromSsaOperation (toSsaOperation expression) = expression := by
  cases expression <;> rfl

theorem operation_reverse_round_trip (operation : SsaOperation) :
    toSsaOperation (fromSsaOperation operation) = operation := by
  cases operation <;> rfl

theorem instruction_round_trip (instruction : Instruction) :
    fromSsaInstruction (toSsaInstruction instruction) = instruction := by
  cases instruction with
  | mk output expression => cases expression <;> rfl

theorem instruction_reverse_round_trip (instruction : SsaInstruction) :
    toSsaInstruction (fromSsaInstruction instruction) = instruction := by
  cases instruction with
  | mk output operation => cases operation <;> rfl

theorem program_round_trip (source : NamedProgram) :
    fromSsa (toSsa source) = some source := by
  cases source with
  | mk first second code result =>
      simp [fromSsa, toSsa, List.map_map, Function.comp_def,
        instruction_round_trip]

theorem program_reverse_round_trip (source : SsaProgram) (named : NamedProgram)
    (decoded : fromSsa source = some named) : toSsa named = source := by
  rcases source with ⟨parameters, code, result⟩
  cases parameters with
  | nil => simp [fromSsa] at decoded
  | cons first rest =>
      cases rest with
      | nil => simp [fromSsa] at decoded
      | cons second tail =>
          cases tail with
          | nil =>
              have same : (NamedProgram.mk first second
                  (code.map fromSsaInstruction) result) = named := by
                simpa [fromSsa] using decoded
              cases same
              simp [toSsa, List.map_map, Function.comp_def,
                instruction_reverse_round_trip]
          | cons third more => simp [fromSsa] at decoded

theorem ast_round_trips : AstRoundTrips :=
  ⟨program_round_trip, program_reverse_round_trip⟩

theorem read_ssa_append (left right : SsaEnvironment) (query : String) :
    readSsa query (left ++ right) =
      match readSsa query left with
      | none => readSsa query right
      | some value => some value := by
  induction left with
  | nil => rfl
  | cons entry tail ih =>
      rcases entry with ⟨key, value⟩
      by_cases same : query = key
      · simp [readSsa, same]
      · simp [readSsa, same, ih]

theorem values_of_append_fresh (environment : SsaEnvironment) (name : String)
    (value : Word) (fresh : readSsa name environment = none) :
    valuesOf (environment ++ [(name, value)]) =
      assign (valuesOf environment) name value := by
  funext query
  change readSsa query (environment ++ [(name, value)]) =
    if query = name then some value else readSsa query environment
  rw [read_ssa_append]
  by_cases same : query = name
  · subst query
    simp [fresh, readSsa]
  · cases found : readSsa query environment <;> simp [same, readSsa, found]

theorem fresh_append_agrees : FreshAppendAgrees := by
  intro values environment name value related fresh
  have sameValues : values = valuesOf environment := funext related
  subst values
  have same := values_of_append_fresh environment name value fresh
  intro query
  exact congrFun same.symm query

theorem expression_agrees (expression : Expression) (environment : SsaEnvironment) :
    evaluateNamed expression (valuesOf environment) =
      evaluateSsa (toSsaOperation expression) environment := by
  cases expression <;> rfl

theorem step_agrees (instruction : Instruction) (environment : SsaEnvironment) :
    stepNamed instruction (valuesOf environment) =
      (stepSsa (toSsaInstruction instruction) environment).map valuesOf := by
  change (if readSsa instruction.output environment = none then
      (evaluateNamed instruction.expression (valuesOf environment)).map
        (assign (valuesOf environment) instruction.output) else none) =
    (if readSsa instruction.output environment = none then
      (evaluateSsa (toSsaOperation instruction.expression) environment).map
        (fun value => environment ++ [(instruction.output, value)]) else none).map valuesOf
  rw [expression_agrees]
  by_cases fresh : readSsa instruction.output environment = none
  · simp only [if_pos fresh]
    cases evaluated : evaluateSsa (toSsaOperation instruction.expression) environment with
    | none => simp [evaluated]
    | some value =>
        exact congrArg some
          (values_of_append_fresh environment instruction.output value fresh).symm
  · simp [fresh]

theorem run_agrees (code : List Instruction) (environment : SsaEnvironment) :
    runNamed code (valuesOf environment) =
      (runSsa (code.map toSsaInstruction) environment).map valuesOf := by
  induction code generalizing environment with
  | nil => rfl
  | cons instruction rest ih =>
      simp only [runNamed, List.map_cons, runSsa]
      rw [step_agrees]
      cases stepped : stepSsa (toSsaInstruction instruction) environment with
      | none => simp [stepped]
      | some next => simp [stepped, ih]

theorem values_of_arguments (first second : String) (x y : Word)
    (distinct : first ≠ second) :
    valuesOf [(first, x), (second, y)] = initialValues first second x y := by
  funext query
  by_cases firstMatch : query = first
  · subst query
    simp [valuesOf, readSsa, initialValues, assign, distinct]
  · by_cases secondMatch : query = second
    · subst query
      simp [valuesOf, readSsa, initialValues, assign, Ne.symm distinct]
    · simp [valuesOf, readSsa, initialValues, assign, firstMatch, secondMatch]

theorem source_semantics_agree : SourceSemanticsAgree := by
  intro source x y
  by_cases same : source.first = source.second
  · simp [executeNamed, executeSsa, toSsa, distinctNames, position, same]
  · have externalRun :
        executeSsa (toSsa source) [x, y] =
          (runSsa (source.code.map toSsaInstruction)
            [(source.first, x), (source.second, y)]).bind
              (fun environment => readSsa source.result environment) := by
        simp [executeSsa, toSsa, distinctNames, position, same, bindArguments]
    rw [executeNamed, if_neg same, externalRun]
    rw [← values_of_arguments source.first source.second x y same, run_agrees]
    cases ran : runSsa (source.code.map toSsaInstruction)
        [(source.first, x), (source.second, y)] <;> simp [ran, valuesOf]

theorem position_append_single (names : List String) (name query : String) :
    position query (names ++ [name]) =
      match position query names with
      | some index => some index
      | none => if query = name then some names.length else none := by
  induction names with
  | nil => simp [position]
  | cons key rest ih =>
      by_cases same : query = key
      · simp [position, same]
      · cases found : position query rest with
        | none =>
            by_cases last : query = name
            · subst query
              simp [position, same, ih, found]
            · simp [position, same, ih, found, last]
        | some index => simp [position, same, ih, found]

theorem fresh_position_scope_agrees : FreshPositionScopeAgrees := by
  intro names name fresh
  have slots : assign (fun query => position query names) name names.length =
      (fun query => position query (names ++ [name])) := by
    funext query
    rw [position_append_single]
    by_cases same : query = name
    · subst query
      simp [assign, fresh]
    · cases found : position query names <;> simp [assign, same, found]
  simpa [extendScope, positionScope] using
    congrArg (fun slot => Scope.mk (names.length + 1) slot) slots

theorem initial_position_scope (first second : String) (distinct : first ≠ second) :
    initialScope first second = positionScope [first, second] := by
  have firstScope : extendScope emptyScope first = positionScope [first] := by
    simpa [emptyScope, positionScope] using
      fresh_position_scope_agrees [] first rfl
  rw [initialScope, firstScope]
  exact fresh_position_scope_agrees [first] second
    (by simp [position, Ne.symm distinct])

theorem checked_operation_compiles : CheckedOperationCompiles := by
  intro names source row checked
  cases source with
  | literal value =>
      cases emission : row.emitted with
      | literal emitted =>
          have facts : value = emitted ∧ row.operandRegisters = [] := by
            simpa only [checkOperation, emission, Bool.and_eq_true,
              decide_eq_true_eq] using checked
          simp [compileExpression, fromSsaOperation, emission, facts.1]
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
          simp [compileExpression, fromSsaOperation, positionScope,
            facts.1, facts.2.1, emission]
  | sub left right =>
      cases emission : row.emitted with
      | literal emitted => simp [checkOperation, emission] at checked
      | add a b => simp [checkOperation, emission] at checked
      | sub a b =>
          have facts : position left names = some a ∧
              position right names = some b ∧ row.operandRegisters = [a, b] := by
            simpa only [checkOperation, emission, Bool.and_eq_true,
              decide_eq_true_eq, and_assoc] using checked
          simp [compileExpression, fromSsaOperation, positionScope,
            facts.1, facts.2.1, emission]

theorem checked_rows_compile : CheckedRowsCompile := by
  intro names index code
  induction code generalizing names index with
  | nil =>
      intro rows checked
      cases rows with
      | nil => simp [compileCode, positionScope]
      | cons row rows => simp [checkRows] at checked
  | cons instruction code ih =>
      intro rows checked
      cases rows with
      | nil => simp [checkRows] at checked
      | cons row rows =>
          rcases HiaSsaCertificateSoundness.check_rows_cons_facts
              names index instruction code row rows checked with
            ⟨fresh, operationIndex, outputSlot, operationChecked, tailChecked⟩
          have compiledOperation := checked_operation_compiles
            names instruction.operation row operationChecked
          have compiledInstruction :
              compileInstruction (positionScope names) (fromSsaInstruction instruction) =
                some (row.emitted, positionScope (names ++ [instruction.output])) := by
            change (if position instruction.output names = none then
                (compileExpression (positionScope names)
                  (fromSsaOperation instruction.operation)).map
                    (fun operation => (operation,
                      extendScope (positionScope names) instruction.output))
                else none) = _
            rw [if_pos fresh, compiledOperation]
            rw [fresh_position_scope_agrees names instruction.output fresh]
            rfl
          have compiledTail :=
            ih (names ++ [instruction.output]) (index + 1) rows tailChecked
          simpa [compileCode, compiledInstruction, compiledTail, List.append_assoc]

theorem two_parameters (names : List String) (arity : names.length = 2) :
    ∃ first second, names = [first, second] := by
  cases names with
  | nil => simp at arity
  | cons first rest =>
      cases rest with
      | nil => simp at arity
      | cons second tail =>
          cases tail with
          | nil => exact ⟨first, second, rfl⟩
          | cons third more => simp at arity

theorem checked_certificate_compiles : CheckedCertificateCompiles := by
  intro source certificate checked
  rcases HiaSsaCertificateSoundness.check_certificate_facts source certificate checked with
    ⟨arity, distinct, lowerBound, upperBound, inputSlots, rowsChecked, resultFound⟩
  obtain ⟨first, second, parameters⟩ := two_parameters source.parameters arity
  have different : first ≠ second := by
    intro same
    simp [parameters, distinctNames, position, same] at distinct
  let named : NamedProgram :=
    { first := first, second := second,
      code := source.code.map fromSsaInstruction, result := source.result }
  have decoded : fromSsa source = some named := by
    simp [fromSsa, parameters, named]
  have admitted : Profile named := by
    exact ⟨different, by simpa [named] using lowerBound,
      by simpa [named] using upperBound⟩
  have body := checked_rows_compile source.parameters 0 source.code
    certificate.rows rowsChecked
  have initial := initial_position_scope first second different
  have namedBody :
      compileCode (initialScope first second) named.code =
        some (certificate.rows.map (fun row => row.emitted),
          positionScope
            (source.parameters ++ source.code.map (fun instruction => instruction.output))) := by
    simpa [named, initial, parameters] using body
  have resultSlot :
      (positionScope
        (source.parameters ++ source.code.map (fun instruction => instruction.output))).slot
          source.result = some certificate.resultRegister := resultFound
  refine ⟨named, decoded, ?_⟩
  simp [compileNamed, admitted, namedBody, resultSlot, registerProgram, named]

theorem checked_certificate_three_way_agreement :
    CheckedCertificateThreeWayAgreement := by
  intro source certificate checked
  obtain ⟨named, decoded, compiled⟩ :=
    checked_certificate_compiles source certificate checked
  have represented := program_reverse_round_trip source named decoded
  refine ⟨named, decoded, compiled, ?_⟩
  intro x y
  have sourceAgreement :
      executeNamed named x y = executeSsa source [x, y] := by
    simpa [represented] using source_semantics_agree named x y
  have targetAgreement :=
    compile_correct named (registerProgram certificate) compiled x y
  obtain ⟨value, sourceValue, targetValue⟩ :=
    accepted_program_total_and_refines named (registerProgram certificate) compiled x y
  exact ⟨sourceAgreement, sourceAgreement.symm.trans targetAgreement,
    ⟨value, sourceAgreement.symm.trans sourceValue⟩⟩

/- Concrete, nonempty controls. They establish no machine execution result. -/
def alternateNamed : NamedProgram :=
  { first := "input.a", second := "input.b", result := "difference",
    code := [
      ⟨"offset", .literal (BitVec.ofNat 32 7)⟩,
      ⟨"reduced", .sub "input.a" "offset"⟩,
      ⟨"restored", .add "reduced" "offset"⟩,
      ⟨"difference", .sub "restored" "input.b"⟩] }

def alternateRegisters : Program :=
  { code := [.literal (BitVec.ofNat 32 7), .sub 0 2, .add 3 2, .sub 4 1],
    result := 5 }

def alternateCertificate : Certificate :=
  { inputRegisters := [0, 1],
    rows := [
      ⟨0, [], 2, .literal (BitVec.ofNat 32 7)⟩,
      ⟨1, [0, 2], 3, .sub 0 2⟩,
      ⟨2, [3, 2], 4, .add 3 2⟩,
      ⟨3, [4, 1], 5, .sub 4 1⟩],
    resultRegister := 5 }

theorem alternate_nonempty_compiles :
    compileNamed alternateNamed = some alternateRegisters := by
  rfl

theorem alternate_certificate_accepts :
    checkCertificate (toSsa alternateNamed) alternateCertificate = true := by
  rfl

theorem alternate_all_input_source_bridge (x y : Word) :
    executeNamed alternateNamed x y =
      executeSsa (toSsa alternateNamed) [x, y] :=
  source_semantics_agree alternateNamed x y

theorem selected_certificate_compiler_bridge :
    ∃ named, fromSsa selectedSsa = some named ∧
      compileNamed named = some (registerProgram selectedCertificate) :=
  checked_certificate_compiles selectedSsa selectedCertificate selected_certificate_checked

theorem non_two_arity_rejected :
    fromSsa (SsaProgram.mk [] [] "x") = none ∧
    fromSsa (SsaProgram.mk ["x"] [] "x") = none ∧
    fromSsa (SsaProgram.mk ["x", "y", "z"] [] "x") = none := by
  exact ⟨rfl, rfl, rfl⟩

theorem duplicate_parameter_semantics_rejected (x y : Word) :
    executeNamed (NamedProgram.mk "p" "p" [] "p") x y = none ∧
      executeSsa (toSsa (NamedProgram.mk "p" "p" [] "p")) [x, y] = none := by
  simp [executeNamed, executeSsa, toSsa, distinctNames, position]

theorem ordered_subtraction_preserved :
    compileNamed (NamedProgram.mk "left" "right"
      [⟨"out", .sub "left" "right"⟩] "out") =
        some (Program.mk [.sub 0 1] 2) ∧
    compileNamed (NamedProgram.mk "left" "right"
      [⟨"out", .sub "right" "left"⟩] "out") =
        some (Program.mk [.sub 1 0] 2) := by
  exact ⟨rfl, rfl⟩

theorem output_metadata_not_erased :
    registerProgram wrongOutputSlot = registerProgram selectedCertificate ∧
      checkCertificate selectedSsa wrongOutputSlot = false := by
  exact ⟨wrong_output_slot_program_unchanged, wrong_output_slot_rejected⟩

end HiaSelectedSsaBridgeProof

namespace HiaSelectedProductionBridge
open HiaSelectedCore HiaNamedSelectedCore HiaSelectedSsaReflection HiaSelectedSsaBridgeSpec

def actualSsa : SsaProgram :=
  toSsa HiaNamedSelectedBinding.actualNamedSource

def actualCertificate : Certificate :=
  { inputRegisters := [0, 1],
    rows := [
      ⟨0, [0, 1], 2, .sub 0 1⟩,
      ⟨1, [], 3, .literal (BitVec.ofNat 32 17)⟩,
      ⟨2, [2, 3], 4, .add 2 3⟩,
      ⟨3, [4, 3], 5, .sub 4 3⟩
    ],
    resultRegister := 5 }

theorem actual_certificate_checked :
    checkCertificate actualSsa actualCertificate = true := by
  rfl

theorem actual_source_decodes :
    fromSsa actualSsa = some HiaNamedSelectedBinding.actualNamedSource := by
  exact HiaSelectedSsaBridgeProof.program_round_trip
    HiaNamedSelectedBinding.actualNamedSource

theorem actual_export_matches_certificate :
    registerProgram actualCertificate = HiaSelectedCore.selectedProgram := by
  rfl

theorem actual_compiled_from_certificate :
    compileNamed HiaNamedSelectedBinding.actualNamedSource =
      some HiaSelectedCore.selectedProgram := by
  obtain ⟨source, decoded, compiled⟩ :=
    HiaSelectedSsaBridgeProof.checked_certificate_compiles
      actualSsa actualCertificate actual_certificate_checked
  have same : source = HiaNamedSelectedBinding.actualNamedSource :=
    Option.some.inj (decoded.symm.trans actual_source_decodes)
  rw [same, actual_export_matches_certificate] at compiled
  exact compiled

theorem actual_three_way_semantics (x y : Word) :
    executeNamed HiaNamedSelectedBinding.actualNamedSource x y =
      executeSsa actualSsa [x, y] ∧
    executeSsa actualSsa [x, y] =
      execute HiaSelectedCore.selectedProgram [x, y] ∧
    ∃ value, executeSsa actualSsa [x, y] = some value := by
  obtain ⟨source, decoded, compiled, semantics⟩ :=
    HiaSelectedSsaBridgeProof.checked_certificate_three_way_agreement
      actualSsa actualCertificate actual_certificate_checked
  have same : source = HiaNamedSelectedBinding.actualNamedSource :=
    Option.some.inj (decoded.symm.trans actual_source_decodes)
  simpa [same, actual_export_matches_certificate] using semantics x y

end HiaSelectedProductionBridge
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
#print axioms HiaSsaCertificateSoundness.aligned_length
#print axioms HiaSsaCertificateSoundness.aligned_append
#print axioms HiaSsaCertificateSoundness.position_bound
#print axioms HiaSsaCertificateSoundness.aligned_read
#print axioms HiaSsaCertificateSoundness.aligned_missing
#print axioms HiaSsaCertificateSoundness.bind_arguments_aligned
#print axioms HiaSsaCertificateSoundness.checked_operation_valid
#print axioms HiaSsaCertificateSoundness.checked_operation_agrees
#print axioms HiaSsaCertificateSoundness.check_rows_cons_facts
#print axioms HiaSsaCertificateSoundness.check_certificate_facts
#print axioms HiaSsaCertificateSoundness.checked_rows_valid
#print axioms HiaSsaCertificateSoundness.checked_rows_simulate
#print axioms HiaSsaCertificateSoundness.checked_certificate_well_formed
#print axioms HiaSsaCertificateSoundness.checked_certificate_semantics
#print axioms HiaSsaCertificateSoundness.checked_certificate_total
#print axioms HiaSsaCertificateSoundness.checked_certificate_soundness
#print axioms HiaSsaCertificateSoundness.selected_reflection_from_generic
#print axioms HiaSsaCertificateSoundness.selected_specification_from_generic
#print axioms HiaSelectedSsaBridgeProof.operation_round_trip
#print axioms HiaSelectedSsaBridgeProof.operation_reverse_round_trip
#print axioms HiaSelectedSsaBridgeProof.instruction_round_trip
#print axioms HiaSelectedSsaBridgeProof.instruction_reverse_round_trip
#print axioms HiaSelectedSsaBridgeProof.program_round_trip
#print axioms HiaSelectedSsaBridgeProof.program_reverse_round_trip
#print axioms HiaSelectedSsaBridgeProof.ast_round_trips
#print axioms HiaSelectedSsaBridgeProof.read_ssa_append
#print axioms HiaSelectedSsaBridgeProof.values_of_append_fresh
#print axioms HiaSelectedSsaBridgeProof.fresh_append_agrees
#print axioms HiaSelectedSsaBridgeProof.expression_agrees
#print axioms HiaSelectedSsaBridgeProof.step_agrees
#print axioms HiaSelectedSsaBridgeProof.run_agrees
#print axioms HiaSelectedSsaBridgeProof.values_of_arguments
#print axioms HiaSelectedSsaBridgeProof.source_semantics_agree
#print axioms HiaSelectedSsaBridgeProof.position_append_single
#print axioms HiaSelectedSsaBridgeProof.fresh_position_scope_agrees
#print axioms HiaSelectedSsaBridgeProof.initial_position_scope
#print axioms HiaSelectedSsaBridgeProof.checked_operation_compiles
#print axioms HiaSelectedSsaBridgeProof.checked_rows_compile
#print axioms HiaSelectedSsaBridgeProof.two_parameters
#print axioms HiaSelectedSsaBridgeProof.checked_certificate_compiles
#print axioms HiaSelectedSsaBridgeProof.checked_certificate_three_way_agreement
#print axioms HiaSelectedSsaBridgeProof.alternate_nonempty_compiles
#print axioms HiaSelectedSsaBridgeProof.alternate_certificate_accepts
#print axioms HiaSelectedSsaBridgeProof.alternate_all_input_source_bridge
#print axioms HiaSelectedSsaBridgeProof.selected_certificate_compiler_bridge
#print axioms HiaSelectedSsaBridgeProof.non_two_arity_rejected
#print axioms HiaSelectedSsaBridgeProof.duplicate_parameter_semantics_rejected
#print axioms HiaSelectedSsaBridgeProof.ordered_subtraction_preserved
#print axioms HiaSelectedSsaBridgeProof.output_metadata_not_erased
#print axioms HiaSelectedProductionBridge.actual_certificate_checked
#print axioms HiaSelectedProductionBridge.actual_source_decodes
#print axioms HiaSelectedProductionBridge.actual_export_matches_certificate
#print axioms HiaSelectedProductionBridge.actual_compiled_from_certificate
#print axioms HiaSelectedProductionBridge.actual_three_way_semantics
