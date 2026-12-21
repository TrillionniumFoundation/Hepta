import Lean.Elab.Tactic.Omega
import HiaCountedControlBindings

/- Normal scalar/call execution with the original VM event accounting.
   Every original caller instruction costs one tick. Each nested frame additionally
   costs its entry, recursively observed blocks, each actual terminator, and its return.
   A conditional frame retains both source arms. Only the arm selected by the
   actual Boolean guard runs, starting at its simultaneous source argument
   transfer. Equal arm costs are an explicit selected-profile premise, so the
   original counted-loop period remains a constant. Unselected arms are not
   charged. Calls bind their arguments and returned projections.
   Frames are finite acyclic trees. Source CFG acceptance and completeness are
   separate reflected-source obligations; no recursive source function is
   admitted by the accompanying selected profile.
   This relation assumes normal operation/frame completion. It does not prove
   Python evaluator refinement, heap success, traps, or runtime capacity. -/
namespace HiaBranchCalleeMeteredControl
open HiaCountedControlBindings

mutual
inductive Op where
  | scalar (operation : HiaCountedControlBindings.Op)
  | call (outputs arguments : List Nat) (body : Frame)
inductive Ops where
  | nil
  | cons (operation : Op) (rest : Ops)
inductive Frame where
  | finish (operations : Ops) (returns : List Nat)
  | jump (operations : Ops) (arguments : List Nat) (rest : Frame)
  | branch (operations : Ops) (condition : Nat)
      (trueArguments : List Nat) (whenTrue : Frame)
      (falseArguments : List Nat) (whenFalse : Frame)
end

def Op.erase : Op → HiaCountedControlBindings.Op
  | .scalar operation => operation
  | .call outputs _ _ => .other outputs

def Ops.erase : Ops → List HiaCountedControlBindings.Op
  | .nil => []
  | .cons operation rest => operation.erase :: rest.erase

mutual
def Op.ticks : Op → Nat
  | .scalar _ => 1
  | .call _ _ body => 1 + 1 + body.ticks
def Ops.ticks : Ops → Nat
  | .nil => 0
  | .cons operation rest => operation.ticks + rest.ticks
def Frame.ticks : Frame → Nat
  | .finish operations _ => operations.ticks + 1
  | .jump operations _ rest => operations.ticks + 1 + rest.ticks
  | .branch operations _ _ whenTrue _ _ => operations.ticks + 1 + whenTrue.ticks
end

/- Inspect both source arms, including the unselected arm. This predicate is
   checked on the reflected source independently of the observed FrameRun. -/
mutual
def Op.balanced : Op → Bool
  | .scalar _ => true
  | .call _ _ body => body.balanced
def Ops.balanced : Ops → Bool
  | .nil => true
  | .cons operation rest => operation.balanced && rest.balanced
def Frame.balanced : Frame → Bool
  | .finish operations _ => operations.balanced
  | .jump operations _ rest => operations.balanced && rest.balanced
  | .branch operations _ _ whenTrue _ whenFalse =>
      operations.balanced && whenTrue.balanced && whenFalse.balanced &&
        decide (whenTrue.ticks = whenFalse.ticks)
end

def noCalls : Ops → Bool
  | .nil => true
  | .cons (.scalar _) rest => noCalls rest
  | .cons (.call _ _ _) _ => false

mutual
inductive OpRun (modulus : Nat) : Op → Env → Env → Nat → Prop where
  | scalar {operation before after}
      (normal : HiaCountedControlBindings.OpRun modulus operation before after) :
      OpRun modulus (.scalar operation) before after 1
  | call {outputs arguments body before after returnedValues bodyTicks}
      (callee : FrameRun modulus body (transfer before arguments) returnedValues bodyTicks)
      (footprint : HiaCountedControlBindings.OpRun modulus (.other outputs) before after)
      (returned : outputs.map after = returnedValues) :
      OpRun modulus (.call outputs arguments body) before after (1 + 1 + bodyTicks)
inductive Run (modulus : Nat) : Ops → Env → Env → Nat → Prop where
  | nil (env) : Run modulus .nil env env 0
  | cons {operation rest before middle after operationTicks restTicks} :
      OpRun modulus operation before middle operationTicks →
      Run modulus rest middle after restTicks →
      Run modulus (.cons operation rest) before after (operationTicks + restTicks)
inductive FrameRun (modulus : Nat) : Frame → Env → List Nat → Nat → Prop where
  | finish {operations returns before after ticks}
      (normal : Run modulus operations before after ticks) :
      FrameRun modulus (.finish operations returns) before (returns.map after) (ticks + 1)
  | jump {operations arguments rest before after returnedValues ticks remainingTicks}
      (normal : Run modulus operations before after ticks)
      (remaining : FrameRun modulus rest (transfer after arguments) returnedValues remainingTicks) :
      FrameRun modulus (.jump operations arguments rest) before returnedValues
        (ticks + 1 + remainingTicks)
  | branchTrue {operations condition trueArguments whenTrue falseArguments whenFalse
      before after returnedValues ticks remainingTicks}
      (normal : Run modulus operations before after ticks)
      (balanced : whenTrue.ticks = whenFalse.ticks)
      (guard : after condition = 1)
      (remaining : FrameRun modulus whenTrue (transfer after trueArguments)
        returnedValues remainingTicks) :
      FrameRun modulus (.branch operations condition trueArguments whenTrue falseArguments whenFalse)
        before returnedValues (ticks + 1 + remainingTicks)
  | branchFalse {operations condition trueArguments whenTrue falseArguments whenFalse
      before after returnedValues ticks remainingTicks}
      (normal : Run modulus operations before after ticks)
      (balanced : whenTrue.ticks = whenFalse.ticks)
      (guard : after condition = 0)
      (remaining : FrameRun modulus whenFalse (transfer after falseArguments)
        returnedValues remainingTicks) :
      FrameRun modulus (.branch operations condition trueArguments whenTrue falseArguments whenFalse)
        before returnedValues (ticks + 1 + remainingTicks)
end

theorem op_erases {modulus count : Nat} {operation : Op} {before after : Env}
    (run : OpRun modulus operation before after count) :
    HiaCountedControlBindings.OpRun modulus operation.erase before after := by
  cases run with
  | scalar normal => exact normal
  | call _ footprint _ => exact footprint

theorem run_erases {modulus count : Nat} {operations : Ops} {before after : Env}
    (run : Run modulus operations before after count) :
    HiaCountedControlBindings.Run modulus operations.erase before after :=
  match run with
  | .nil env => HiaCountedControlBindings.Run.nil env
  | .cons step rest => HiaCountedControlBindings.Run.cons (op_erases step) (run_erases rest)

mutual
theorem op_ticks {modulus count : Nat} {operation : Op} {before after : Env}
    (run : OpRun modulus operation before after count) : count = operation.ticks := by
  cases run with
  | scalar => rfl
  | call body _ _ =>
      exact congrArg (fun ticks => 1 + 1 + ticks) (frame_ticks body)
theorem run_ticks {modulus count : Nat} {operations : Ops} {before after : Env}
    (run : Run modulus operations before after count) : count = operations.ticks := by
  cases run with
  | nil => rfl
  | cons step rest => exact congr (congrArg Nat.add (op_ticks step)) (run_ticks rest)
theorem frame_ticks {modulus count : Nat} {body : Frame} {before : Env} {returnedValues : List Nat}
    (run : FrameRun modulus body before returnedValues count) : count = body.ticks := by
  cases run with
  | finish normal => exact congrArg (fun ticks => ticks + 1) (run_ticks normal)
  | jump normal remaining =>
      exact congr (congrArg Nat.add (congrArg (fun ticks => ticks + 1) (run_ticks normal)))
        (frame_ticks remaining)
  | branchTrue normal _ _ remaining =>
      exact congr (congrArg Nat.add (congrArg (fun ticks => ticks + 1) (run_ticks normal)))
        (frame_ticks remaining)
  | branchFalse normal balanced _ remaining =>
      simpa only [Frame.ticks, balanced] using
        congr (congrArg Nat.add (congrArg (fun ticks => ticks + 1) (run_ticks normal)))
          (frame_ticks remaining)
end

structure Program where
  control : HiaCountedControlBindings.Program
  setup : Ops
  header : Ops
  body : Ops
  finish : Ops
  finishArguments : List Nat

def Aligned (program : Program) : Prop :=
  program.setup.erase = program.control.setup ∧
  program.header.erase = program.control.header ∧
  program.body.erase = program.control.body ∧
  noCalls program.setup = true ∧ noCalls program.header = true ∧
  noCalls program.finish = true ∧
  program.setup.balanced = true ∧ program.header.balanced = true ∧
  program.body.balanced = true ∧ program.finish.balanced = true

def Program.prefixTicks (program : Program) : Nat := 1 + program.setup.ticks + 1
def Program.finishTicks (program : Program) : Nat :=
  program.header.ticks + 1 + program.finish.ticks + 1
def Program.base (program : Program) : Nat := program.prefixTicks + program.finishTicks
def Program.period (program : Program) : Nat :=
  program.header.ticks + 1 + program.body.ticks + 1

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

end HiaBranchCalleeMeteredControl
