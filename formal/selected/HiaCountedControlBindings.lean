import Lean.Elab.Tactic.Omega
import HiaCountedLoopControl

/- Scalar projection of setup, header and body. Other normal operations may
   change their declared output slots. Heap success, traps and refinement of
   the Python evaluator remain separate obligations. Simultaneous edges read
   all arguments from the preceding environment. -/
namespace HiaCountedControlBindings

abbrev Env := Nat → Nat

def write (env : α → β) [DecidableEq α] (name : α) (value : β) : α → β :=
  fun key => if key = name then value else env key

def wrapSub (modulus left right : Nat) : Nat :=
  (left + modulus - right % modulus) % modulus

inductive Expr where
  | input (name : Nat)
  | literal (value : Nat)
  | subtract (left right : Expr)
  | less (left right : Expr)
  | unknown
  deriving DecidableEq, Repr

def evaluate (modulus : Nat) (inputs : Env) : Expr → Option Nat
  | .input name => some (inputs name)
  | .literal value => some value
  | .subtract left right => do
      let a ← evaluate modulus inputs left
      let b ← evaluate modulus inputs right
      pure (wrapSub modulus a b)
  | .less left right => do
      let a ← evaluate modulus inputs left
      let b ← evaluate modulus inputs right
      pure (if a < b then 1 else 0)
  | .unknown => none

inductive Op where
  | literal (destination value : Nat)
  | subtract (destination left right : Nat)
  | less (destination left right : Nat)
  | other (outputs : List Nat)
  deriving DecidableEq, Repr

def symbolicStep (symbols : Nat → Expr) : Op → Nat → Expr
  | .literal destination value => write symbols destination (.literal value)
  | .subtract destination left right =>
      write symbols destination (.subtract (symbols left) (symbols right))
  | .less destination left right =>
      write symbols destination (.less (symbols left) (symbols right))
  | .other outputs => fun name => if name ∈ outputs then .unknown else symbols name

def symbolicRun : List Op → (Nat → Expr) → Nat → Expr
  | [], symbols => symbols
  | op :: rest, symbols => symbolicRun rest (symbolicStep symbols op)

inductive OpRun (modulus : Nat) : Op → Env → Env → Prop where
  | literal (env destination value) :
      OpRun modulus (.literal destination value) env (write env destination value)
  | subtract (env destination left right) :
      OpRun modulus (.subtract destination left right) env
        (write env destination (wrapSub modulus (env left) (env right)))
  | less (env destination left right) :
      OpRun modulus (.less destination left right) env
        (write env destination (if env left < env right then 1 else 0))
  | other {before after outputs}
      (unchanged : ∀ name, name ∉ outputs → after name = before name) :
      OpRun modulus (.other outputs) before after

inductive Run (modulus : Nat) : List Op → Env → Env → Prop where
  | nil (env) : Run modulus [] env env
  | cons {op rest before middle after} : OpRun modulus op before middle →
      Run modulus rest middle after → Run modulus (op :: rest) before after

def Sound (modulus : Nat) (inputs : Env) (symbols : Nat → Expr) (env : Env) : Prop :=
  ∀ name value, evaluate modulus inputs (symbols name) = some value → env name = value

theorem input_sound (modulus : Nat) (env : Env) : Sound modulus env Expr.input env := by
  intro name value known
  simpa [evaluate] using known

theorem symbolic_step_sound {modulus : Nat} {inputs before after : Env}
    {symbols : Nat → Expr} {op : Op} (sound : Sound modulus inputs symbols before)
    (run : OpRun modulus op before after) :
    Sound modulus inputs (symbolicStep symbols op) after := by
  intro name value known
  cases run with
  | literal env destination literal =>
      by_cases same : name = destination
      · subst name
        simpa [symbolicStep, write, evaluate] using known
      · exact (by simpa [write, same] using
          (sound name value (by simpa [symbolicStep, write, same] using known)))
  | subtract env destination left right =>
      by_cases same : name = destination
      · subst name
        simp only [symbolicStep, write, if_pos rfl] at known
        cases a : evaluate modulus inputs (symbols left) with
        | none => simp [evaluate, a] at known
        | some av =>
            cases b : evaluate modulus inputs (symbols right) with
            | none => simp [evaluate, a, b] at known
            | some bv =>
                have leftValue := sound left av a
                have rightValue := sound right bv b
                simpa [evaluate, a, b, write, leftValue, rightValue] using known
      · exact (by simpa [write, same] using
          (sound name value (by simpa [symbolicStep, write, same] using known)))
  | less env destination left right =>
      by_cases same : name = destination
      · subst name
        simp only [symbolicStep, write, if_pos rfl] at known
        cases a : evaluate modulus inputs (symbols left) with
        | none => simp [evaluate, a] at known
        | some av =>
            cases b : evaluate modulus inputs (symbols right) with
            | none => simp [evaluate, a, b] at known
            | some bv =>
                have leftValue := sound left av a
                have rightValue := sound right bv b
                simpa [evaluate, a, b, write, leftValue, rightValue] using known
      · exact (by simpa [write, same] using
          (sound name value (by simpa [symbolicStep, write, same] using known)))
  | @other before after outputs unchanged =>
      by_cases changed : name ∈ outputs
      · simp [symbolicStep, changed, evaluate] at known
      · rw [unchanged name changed]
        exact sound name value (by simpa [symbolicStep, changed] using known)

theorem symbolic_run_sound {modulus : Nat} {inputs before after : Env}
    {symbols : Nat → Expr} {ops : List Op}
    (sound : Sound modulus inputs symbols before) (run : Run modulus ops before after) :
    Sound modulus inputs (symbolicRun ops symbols) after := by
  induction run generalizing symbols with
  | nil => exact sound
  | cons step _ ih => exact ih (symbolic_step_sound sound step)

def transfer (env : Nat → α) (arguments : List Nat) : Nat → α :=
  fun slot => env (arguments.getD slot 0)

theorem transfer_sound {modulus : Nat} {inputs env : Env} {symbols : Nat → Expr}
    (sound : Sound modulus inputs symbols env) (arguments : List Nat) :
    Sound modulus inputs (transfer symbols arguments) (transfer env arguments) := by
  intro name value known
  exact sound (arguments.getD name 0) value known

structure Program where
  inputArity : Nat
  inputCounter : Nat
  setupBlock : Nat
  headerBlock : Nat
  bodyBlock : Nat
  finishBlock : Nat
  setupTarget : Nat
  positiveTarget : Nat
  negativeTarget : Nat
  backTarget : Nat
  headerArity : Nat
  bodyArity : Nat
  counter : Nat
  zero : Nat
  one : Nat
  condition : Nat
  setup : List Op
  header : List Op
  body : List Op
  setupArguments : List Nat
  forwardArguments : List Nat
  backArguments : List Nat
  deriving Repr

def setupSymbols (program : Program) :=
  transfer (symbolicRun program.setup Expr.input) program.setupArguments

def headerSymbols (program : Program) := symbolicRun program.header Expr.input

def cycleSymbols (program : Program) :=
  transfer (symbolicRun program.body
    (transfer (headerSymbols program) program.forwardArguments)) program.backArguments

def Shape (program : Program) : Prop :=
  program.inputCounter < program.inputArity ∧
  [program.setupBlock, program.headerBlock, program.bodyBlock, program.finishBlock].Nodup ∧
  program.setupTarget = program.headerBlock ∧ program.positiveTarget = program.bodyBlock ∧
  program.negativeTarget = program.finishBlock ∧ program.backTarget = program.headerBlock ∧
  program.setupArguments.length = program.headerArity ∧
  program.forwardArguments.length = program.bodyArity ∧
  program.backArguments.length = program.headerArity ∧
  program.counter < program.headerArity ∧ program.zero < program.headerArity ∧
  program.one < program.headerArity ∧ [program.counter, program.zero, program.one].Nodup

def Accepted (program : Program) : Prop :=
  Shape program ∧
  setupSymbols program program.counter = .input program.inputCounter ∧
  setupSymbols program program.zero = .literal 0 ∧
  setupSymbols program program.one = .literal 1 ∧
  headerSymbols program program.condition = .less (.input program.zero) (.input program.counter) ∧
  cycleSymbols program program.counter = .subtract (.input program.counter) (.input program.one) ∧
  cycleSymbols program program.zero = .input program.zero ∧
  cycleSymbols program program.one = .input program.one

def Invariant (program : Program) (modulus : Nat) (env : Env) : Prop :=
  env program.zero = 0 ∧ env program.one = 1 ∧ env program.counter < modulus

def Setup (program : Program) (modulus : Nat) (inputs header : Env) : Prop :=
  ∃ after, Run modulus program.setup inputs after ∧ header = transfer after program.setupArguments

def Cycle (program : Program) (modulus : Nat) (before after : Env) : Prop :=
  ∃ tested body, Run modulus program.header before tested ∧ tested program.condition = 1 ∧
    Run modulus program.body (transfer tested program.forwardArguments) body ∧
    after = transfer body program.backArguments

def Exit (program : Program) (modulus : Nat) (before : Env) : Prop :=
  ∃ tested, Run modulus program.header before tested ∧ tested program.condition = 0

theorem setup_invariant {program : Program} {modulus : Nat} {inputs header : Env}
    (accepted : Accepted program) (bounded : inputs program.inputCounter < modulus)
    (run : Setup program modulus inputs header) :
    Invariant program modulus header ∧ header program.counter = inputs program.inputCounter := by
  rcases accepted with ⟨_, counter, zero, one, _, _, _, _⟩
  rcases run with ⟨after, run, rfl⟩
  have sound := transfer_sound (symbolic_run_sound (input_sound modulus inputs) run) program.setupArguments
  have c := sound program.counter (inputs program.inputCounter) (by rw [← setupSymbols, counter]; rfl)
  have z := sound program.zero 0 (by rw [← setupSymbols, zero]; rfl)
  have o := sound program.one 1 (by rw [← setupSymbols, one]; rfl)
  exact ⟨⟨z, o, by simpa [c] using bounded⟩, c⟩

theorem cycle_refines {program : Program} {modulus : Nat} {before after : Env}
    (accepted : Accepted program) (invariant : Invariant program modulus before)
    (run : Cycle program modulus before after) :
    Invariant program modulus after ∧
    HiaCountedLoopControl.Step modulus (before program.counter) (after program.counter) := by
  rcases accepted with ⟨_, _, _, _, condition, counter, zero, one⟩
  rcases invariant with ⟨z, o, bounded⟩
  rcases run with ⟨tested, body, headerRun, positive, bodyRun, rfl⟩
  have headerSound := symbolic_run_sound (input_sound modulus before) headerRun
  have branch := headerSound program.condition (if 0 < before program.counter then 1 else 0)
    (by rw [← headerSymbols, condition]; simp [evaluate, z])
  have greater : 0 < before program.counter := by
    by_cases positiveCounter : 0 < before program.counter
    · exact positiveCounter
    · simp [positiveCounter] at branch
      omega
  have bodySound := symbolic_run_sound (transfer_sound headerSound program.forwardArguments) bodyRun
  have sound := transfer_sound bodySound program.backArguments
  have c := sound program.counter (wrapSub modulus (before program.counter) 1)
    (by
      change evaluate modulus before (cycleSymbols program program.counter) = _
      rw [counter]
      simp [evaluate, o])
  have nextZero := sound program.zero 0 (by
    change evaluate modulus before (cycleSymbols program program.zero) = _
    rw [zero]
    simp [evaluate, z])
  have nextOne := sound program.one 1 (by
    change evaluate modulus before (cycleSymbols program program.one) = _
    rw [one]
    simp [evaluate, o])
  have modulusLarge : 1 < modulus := by omega
  have arithmetic : wrapSub modulus (before program.counter) 1 =
      (before program.counter - 1) % modulus := by
    unfold wrapSub
    rw [Nat.mod_eq_of_lt modulusLarge]
    have rearrange : before program.counter + modulus - 1 =
        (before program.counter - 1) + modulus := by omega
    rw [rearrange, Nat.add_mod]
    simp
  have step : HiaCountedLoopControl.Step modulus (before program.counter)
      (transfer body program.backArguments program.counter) :=
    ⟨bounded, greater, c.trans arithmetic⟩
  exact ⟨⟨nextZero, nextOne, HiaCountedLoopControl.step_bounded step⟩, step⟩

theorem exit_zero {program : Program} {modulus : Nat} {before : Env}
    (accepted : Accepted program) (invariant : Invariant program modulus before)
    (run : Exit program modulus before) : before program.counter = 0 := by
  rcases accepted with ⟨_, _, _, _, condition, _, _, _⟩
  rcases run with ⟨tested, headerRun, finished⟩
  have sound := symbolic_run_sound (input_sound modulus before) headerRun
  have branch := sound program.condition (if 0 < before program.counter then 1 else 0)
    (by rw [← headerSymbols, condition]; simp [evaluate, invariant.1])
  by_cases greater : 0 < before program.counter
  · simp [greater] at branch
    omega
  · omega

inductive Cycles (program : Program) (modulus : Nat) : Nat → Env → Env → Prop where
  | nil (env) : Cycles program modulus 0 env env
  | cons {count before middle after} : Cycle program modulus before middle →
      Cycles program modulus count middle after → Cycles program modulus (count + 1) before after

theorem cycles_refine {program : Program} {modulus count : Nat} {before after : Env}
    (accepted : Accepted program) (invariant : Invariant program modulus before)
    (run : Cycles program modulus count before after) :
    Invariant program modulus after ∧
    HiaCountedLoopControl.Trace modulus count (before program.counter) (after program.counter) := by
  induction run with
  | nil => exact ⟨invariant, HiaCountedLoopControl.Trace.empty _⟩
  | cons cycle _ ih =>
      obtain ⟨middleInvariant, step⟩ := cycle_refines accepted invariant cycle
      obtain ⟨afterInvariant, trace⟩ := ih middleInvariant
      exact ⟨afterInvariant, HiaCountedLoopControl.Trace.next step trace⟩

theorem completed_cycles {program : Program} {modulus count : Nat} {before after : Env}
    (accepted : Accepted program) (invariant : Invariant program modulus before)
    (run : Cycles program modulus count before after) (finished : Exit program modulus after) :
    count = before program.counter := by
  obtain ⟨afterInvariant, trace⟩ := cycles_refine accepted invariant run
  have zero := exit_zero accepted afterInvariant finished
  rw [zero] at trace
  exact HiaCountedLoopControl.completed_iterations trace

theorem complete_from_input {program : Program} {modulus count : Nat} {inputs header after : Env}
    (accepted : Accepted program) (bounded : inputs program.inputCounter < modulus)
    (setup : Setup program modulus inputs header) (run : Cycles program modulus count header after)
    (finished : Exit program modulus after) : count = inputs program.inputCounter := by
  obtain ⟨invariant, initialCounter⟩ := setup_invariant accepted bounded setup
  exact (completed_cycles accepted invariant run finished).trans initialCounter

end HiaCountedControlBindings
