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
  | cons head rest ih => simpa [read] using ih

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
        have valid : ValidOperation registers.length op := by
          simpa [related.1] using
            compile_expression_valid scope instruction.expression op related.2.1 compiled
        obtain ⟨value, evaluated⟩ := evaluate_total op registers valid
        have same := compile_expression_correct scope environment registers
          instruction.expression op related compiled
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
                ih nextScope lastScope nextValues nextRegisters restOperations nextRelated tail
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
  simp [execute, exampleRegisters, run, executeOne, evaluate, read, BitVec.add_sub_cancel]

theorem undefined_operand_rejected :
    compileNamed { first := "x", second := "y", result := "out",
      code := [⟨"out", .add "x" "missing"⟩] } = none := by
  rfl

theorem reused_parameter_rejected :
    compileNamed { first := "x", second := "y", result := "x",
      code := [⟨"x", .literal (BitVec.ofNat 32 1)⟩] } = none := by
  rfl

theorem duplicate_output_rejected :
    compileNamed { first := "x", second := "y", result := "out",
      code := [⟨"out", .add "x" "y"⟩, ⟨"out", .sub "x" "y"⟩] } = none := by
  rfl

theorem undefined_return_rejected :
    compileNamed { first := "x", second := "y", result := "missing",
      code := [⟨"out", .add "x" "y"⟩] } = none := by
  rfl

theorem duplicate_parameters_rejected :
    compileNamed { first := "x", second := "x", result := "out",
      code := [⟨"out", .literal (BitVec.ofNat 32 1)⟩] } = none := by
  rfl

theorem forward_reference_rejected :
    compileNamed { first := "x", second := "y", result := "out",
      code := [⟨"out", .add "x" "later"⟩, ⟨"later", .literal (BitVec.ofNat 32 1)⟩] } = none := by
  rfl

end HiaNamedSelectedCore
