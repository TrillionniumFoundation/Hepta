import Lean.Elab.Tactic.Omega
import HiaCountedControlBindings

/- Normal scalar/call execution with the original VM event accounting.
   Every caller instruction costs one tick. A noncalling leaf additionally
   costs its entry, each leaf instruction, and its return. Calls bind their
   arguments and returned scalar projections simultaneously.
   This relation assumes normal operation/leaf completion. It does not prove
   Python evaluator refinement, heap success, traps, or runtime capacity. -/
namespace HiaCountedMeteredControl
open HiaCountedControlBindings

inductive Op where
  | scalar (operation : HiaCountedControlBindings.Op)
  | call (outputs arguments : List Nat)
      (body : List HiaCountedControlBindings.Op) (returns : List Nat)
  deriving DecidableEq, Repr

def Op.erase : Op → HiaCountedControlBindings.Op
  | .scalar operation => operation
  | .call outputs _ _ _ => .other outputs

def Op.ticks : Op → Nat
  | .scalar _ => 1
  | .call _ _ body _ => 1 + 1 + body.length + 1

def ticks : List Op → Nat
  | [] => 0
  | operation :: rest => operation.ticks + ticks rest

def noCalls (operations : List Op) : Bool :=
  operations.all fun operation => match operation with
    | .scalar _ => true
    | .call _ _ _ _ => false

inductive OpRun (modulus : Nat) : Op → Env → Env → Nat → Prop where
  | scalar {operation before after}
      (normal : HiaCountedControlBindings.OpRun modulus operation before after) :
      OpRun modulus (.scalar operation) before after 1
  | call {outputs arguments body returns before after leafAfter}
      (leaf : HiaCountedControlBindings.Run modulus body
        (transfer before arguments) leafAfter)
      (footprint : HiaCountedControlBindings.OpRun modulus (.other outputs) before after)
      (returned : outputs.map after = returns.map leafAfter) :
      OpRun modulus (.call outputs arguments body returns) before after
        (1 + 1 + body.length + 1)

inductive Run (modulus : Nat) : List Op → Env → Env → Nat → Prop where
  | nil (env) : Run modulus [] env env 0
  | cons {operation rest before middle after operationTicks restTicks} :
      OpRun modulus operation before middle operationTicks →
      Run modulus rest middle after restTicks →
      Run modulus (operation :: rest) before after (operationTicks + restTicks)

theorem op_erases {modulus count : Nat} {operation : Op} {before after : Env}
    (run : OpRun modulus operation before after count) :
    HiaCountedControlBindings.OpRun modulus operation.erase before after := by
  cases run with
  | scalar normal => exact normal
  | call _ footprint _ => exact footprint

theorem op_ticks {modulus count : Nat} {operation : Op} {before after : Env}
    (run : OpRun modulus operation before after count) : count = operation.ticks := by
  cases run <;> rfl

theorem run_erases {modulus count : Nat} {operations : List Op} {before after : Env}
    (run : Run modulus operations before after count) :
    HiaCountedControlBindings.Run modulus (operations.map Op.erase) before after := by
  induction run with
  | nil => exact HiaCountedControlBindings.Run.nil _
  | cons step _ ih => exact HiaCountedControlBindings.Run.cons (op_erases step) ih

theorem run_ticks {modulus count : Nat} {operations : List Op} {before after : Env}
    (run : Run modulus operations before after count) : count = ticks operations := by
  induction run with
  | nil => rfl
  | cons step _ ih => simp only [ticks, op_ticks step, ih]

structure Program where
  control : HiaCountedControlBindings.Program
  setup : List Op
  header : List Op
  body : List Op
  finish : List Op
  finishArguments : List Nat
  deriving Repr

def Aligned (program : Program) : Prop :=
  program.setup.map Op.erase = program.control.setup ∧
  program.header.map Op.erase = program.control.header ∧
  program.body.map Op.erase = program.control.body ∧
  noCalls program.setup = true ∧ noCalls program.header = true ∧
  noCalls program.finish = true

def Program.prefixTicks (program : Program) : Nat := 1 + ticks program.setup + 1
def Program.finishTicks (program : Program) : Nat :=
  ticks program.header + 1 + ticks program.finish + 1
def Program.base (program : Program) : Nat := program.prefixTicks + program.finishTicks
def Program.period (program : Program) : Nat :=
  ticks program.header + 1 + ticks program.body + 1

/- A loop begins at a header. The false branch executes the actual finish
   block; the positive branch executes the actual body and simultaneous
   backedge before recurring. Indices retain both cycles and all tick events. -/
inductive Loop (program : Program) (modulus : Nat) : Env → Env → Nat → Nat → Prop where
  | finish {before tested after headerTicks finishTicks}
      (header : Run modulus program.header before tested headerTicks)
      (negative : tested program.control.condition = 0)
      (finish : Run modulus program.finish
        (transfer tested program.finishArguments) after finishTicks) :
      Loop program modulus before after 0 (headerTicks + 1 + finishTicks + 1)
  | cycle {before tested bodyAfter after count headerTicks bodyTicks remainingTicks}
      (header : Run modulus program.header before tested headerTicks)
      (positive : tested program.control.condition = 1)
      (body : Run modulus program.body
        (transfer tested program.control.forwardArguments) bodyAfter bodyTicks)
      (remaining : Loop program modulus
        (transfer bodyAfter program.control.backArguments) after count remainingTicks) :
      Loop program modulus before after (count + 1)
        (headerTicks + 1 + bodyTicks + 1 + remainingTicks)

inductive Complete (program : Program) (modulus : Nat) : Env → Env → Nat → Nat → Prop where
  | start {inputs setupAfter after count setupTicks loopTicks}
      (setup : Run modulus program.setup inputs setupAfter setupTicks)
      (loop : Loop program modulus
        (transfer setupAfter program.control.setupArguments) after count loopTicks) :
      Complete program modulus inputs after count (1 + setupTicks + 1 + loopTicks)

theorem loop_erases {program : Program} {modulus count spent : Nat} {before after : Env}
    (aligned : Aligned program) (run : Loop program modulus before after count spent) :
    ∃ lastHeader, HiaCountedControlBindings.Cycles program.control modulus count before lastHeader ∧
      HiaCountedControlBindings.Exit program.control modulus lastHeader := by
  induction run with
  | @finish before tested after headerTicks finishTicks header negative finish =>
      refine ⟨before, HiaCountedControlBindings.Cycles.nil before, tested, ?_, negative⟩
      simpa only [aligned.2.1] using run_erases header
  | @cycle before tested bodyAfter after count headerTicks bodyTicks remainingTicks header positive body remaining ih =>
      obtain ⟨lastHeader, cycles, finished⟩ := ih
      have cycle : HiaCountedControlBindings.Cycle program.control modulus before
          (transfer bodyAfter program.control.backArguments) := by
        refine ⟨tested, bodyAfter, ?_, positive, ?_, rfl⟩
        · simpa only [aligned.2.1] using run_erases header
        · simpa only [aligned.2.2.1] using run_erases body
      exact ⟨lastHeader, HiaCountedControlBindings.Cycles.cons cycle cycles, finished⟩

theorem loop_refines {program : Program} {modulus count spent : Nat} {before after : Env}
    (aligned : Aligned program) (accepted : HiaCountedControlBindings.Accepted program.control)
    (invariant : Invariant program.control modulus before)
    (run : Loop program modulus before after count spent) :
    HiaCountedLoopControl.Execution modulus program.finishTicks program.period
      (before program.control.counter) spent := by
  induction run with
  | @finish before tested after headerTicks finishTicks header negative finish =>
      have finished : HiaCountedControlBindings.Exit program.control modulus before := by
        refine ⟨tested, ?_, negative⟩
        simpa only [aligned.2.1] using run_erases header
      have zero := exit_zero accepted invariant finished
      rw [zero, run_ticks header, run_ticks finish]
      exact HiaCountedLoopControl.Execution.finish
  | @cycle before tested bodyAfter after count headerTicks bodyTicks remainingTicks header positive body remaining ih =>
      have cycle : HiaCountedControlBindings.Cycle program.control modulus before
          (transfer bodyAfter program.control.backArguments) := by
        refine ⟨tested, bodyAfter, ?_, positive, ?_, rfl⟩
        · simpa only [aligned.2.1] using run_erases header
        · simpa only [aligned.2.2.1] using run_erases body
      obtain ⟨nextInvariant, step⟩ := cycle_refines accepted invariant cycle
      rw [run_ticks header, run_ticks body]
      exact HiaCountedLoopControl.Execution.cycle step (ih nextInvariant)

theorem execution_add_prefix {modulus base period before spent : Nat}
    (prefixCost : Nat) (run : HiaCountedLoopControl.Execution modulus base period before spent) :
    HiaCountedLoopControl.Execution modulus (prefixCost + base) period before (prefixCost + spent) := by
  induction run with
  | finish => exact HiaCountedLoopControl.Execution.finish
  | cycle step _ ih =>
      simpa only [Nat.add_assoc, Nat.add_left_comm, Nat.add_comm] using
        HiaCountedLoopControl.Execution.cycle step ih

theorem complete_cycle_count {program : Program} {modulus count spent : Nat} {inputs after : Env}
    (aligned : Aligned program) (accepted : HiaCountedControlBindings.Accepted program.control)
    (bounded : inputs program.control.inputCounter < modulus)
    (run : Complete program modulus inputs after count spent) :
    count = inputs program.control.inputCounter := by
  cases run with
  | start setup loop =>
      rename_i setupAfter setupTicks loopTicks
      have initial : HiaCountedControlBindings.Setup program.control modulus inputs
          (transfer setupAfter program.control.setupArguments) := by
        refine ⟨setupAfter, ?_, rfl⟩
        simpa only [aligned.1] using run_erases setup
      obtain ⟨lastHeader, cycles, finished⟩ := loop_erases aligned loop
      exact complete_from_input accepted bounded initial cycles finished

theorem complete_refines {program : Program} {modulus count spent : Nat} {inputs after : Env}
    (aligned : Aligned program) (accepted : HiaCountedControlBindings.Accepted program.control)
    (bounded : inputs program.control.inputCounter < modulus)
    (run : Complete program modulus inputs after count spent) :
    HiaCountedLoopControl.Execution modulus program.base program.period
      (inputs program.control.inputCounter) spent := by
  cases run with
  | start setup loop =>
      rename_i setupAfter setupTicks loopTicks
      have initial : HiaCountedControlBindings.Setup program.control modulus inputs
          (transfer setupAfter program.control.setupArguments) := by
        refine ⟨setupAfter, ?_, rfl⟩
        simpa only [aligned.1] using run_erases setup
      obtain ⟨invariant, counter⟩ := setup_invariant accepted bounded initial
      have suffix := loop_refines aligned accepted invariant loop
      have complete := execution_add_prefix program.prefixTicks suffix
      simpa only [Program.base, Program.prefixTicks, counter, run_ticks setup] using complete

theorem complete_ticks {program : Program} {modulus count spent : Nat} {inputs after : Env}
    (aligned : Aligned program) (accepted : HiaCountedControlBindings.Accepted program.control)
    (bounded : inputs program.control.inputCounter < modulus)
    (run : Complete program modulus inputs after count spent) :
    spent = program.base + inputs program.control.inputCounter * program.period :=
  HiaCountedLoopControl.execution_ticks (complete_refines aligned accepted bounded run)

/- Without the original input-range premise, wrapping subtraction need not
   be a decreasing Step: a concrete normally evaluated subtraction can wrap
   from three to zero in modulus two, while the counter relation rejects it. -/
theorem missing_range_counterexample :
    wrapSub 2 3 1 = 0 ∧ ¬ HiaCountedLoopControl.Step 2 3 0 := by
  simp [wrapSub, HiaCountedLoopControl.Step]

end HiaCountedMeteredControl
