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
      some { first := first, second := second,
        code := source.code.map fromSsaInstruction, result := source.result }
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
