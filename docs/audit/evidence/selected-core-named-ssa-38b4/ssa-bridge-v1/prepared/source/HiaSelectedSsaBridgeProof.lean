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
        simp only [evaluated, Option.map_some]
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
    · simp [valuesOf, readSsa, initialValues, assign, firstMatch, secondMatch]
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
            · simp [position, same, ih, found, last]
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
            simp only [Option.map_some]
            rw [fresh_position_scope_agrees names instruction.output fresh]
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
