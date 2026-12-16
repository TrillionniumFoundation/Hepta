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
