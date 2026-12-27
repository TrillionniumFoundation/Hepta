import Init

/- Run from the proof directory with Lean 4.19.0. Each test passes an
   in-memory copy to the same Lean executable, with warnings made fatal. -/
private def expected : List String := [
  "'PairSelect12.literal_layout' depends on axioms: [propext]",
  "'PairSelect12.reject_others' depends on axioms: [propext]",
  "'PairSelect12.flags_match' depends on axioms: [propext, Classical.choice, Quot.sound]",
  "'PairSelect12.csel_value' depends on axioms: [propext, Quot.sound]",
  "'PairSelect12.trace_state' depends on axioms: [propext, Classical.choice, Quot.sound]",
  "'PairSelect12.all_inputs' depends on axioms: [propext, Classical.choice, Quot.sound]"]

private structure Mutation where
  owner : String
  label : String
  before : String
  after : String

private def mutations : List Mutation := [
  ⟨"literal_layout", "replace EQ with NE in body_0_0",
     "0x6b, 0x00, 0x00, 0x81", "0x6b, 0x00, 0x10, 0x81"⟩,
  ⟨"reject_others", "accept signed LT as unsigned LO",
     "| 9 => some .ls", "| 9 => some .ls\n  | 11 => some .lo"⟩,
  ⟨"low_value", "discard argument bit 31", "x.truncate 32", "(x &&& 0x7fffffff#64).truncate 32"⟩,
  ⟨"wide_value", "drop carry-in one", "(~~~y).toNat + 1", "(~~~y).toNat + 0"⟩,
  ⟨"flags_match", "exclude equality from carry", "decide (wide x y ≥ 2^32)", "decide (wide x y > 2^32)"⟩,
  ⟨"csel_value", "reverse the CSEL operands", "then readReg s yes else readReg s no",
     "then readReg s no else readReg s yes"⟩,
  ⟨"csel_value", "sign extend W0 into X0", "x0 := value.zeroExtend 64", "x0 := value.signExtend 64"⟩,
  ⟨"trace_state", "clobber SP", "x0 := value.zeroExtend 64", "sp := 0, x0 := value.zeroExtend 64"⟩,
  ⟨"trace_state", "advance PC past RET", "pc := s.pc + 4, x0", "pc := s.pc + 8, x0"⟩]

private def invoke (src : String) : IO (UInt32 × String) := do
  let child ← IO.Process.spawn {
    cmd := (← IO.appPath).toString
    args := #["-j1", "-DwarningAsError=true", "--stdin"]
    stdin := .piped
    stdout := .piped
  }
  let (input, proc) ← child.takeStdin
  input.putStr src
  input.flush
  let out ← proc.stdout.readToEnd
  return (← proc.wait, out)

private def firstError (output : String) : Option Nat := do
  for line in output.splitOn "\n" do
    if let "<stdin>" :: n :: _ :: " error" :: _ := line.splitOn ":" then
      return ← n.toNat?
  none

def main : IO Unit := do
  unless Lean.versionString == "4.19.0" &&
      Lean.githash == "6caaee842e9495688c1567e78c0e68dbb96942aa" do
    throw (IO.userError "requires Lean 4.19.0, commit 6caaee842e94")
  let src ← IO.FS.readFile "PairSelect12.lean"
  -- Accidental-change check only. See replay_lean12.py for the SHA-256 digest.
  unless src.hash == 8851201303665043702 do
    throw (IO.userError "PairSelect12.lean changed")
  let (rc, out) ← invoke src
  unless rc == 0 && out.trim.splitOn "\n" == expected do
    throw (IO.userError s!"unexpected proof result\n{out}")
  IO.println s!"Lean {Lean.versionString} ({Lean.githash})"
  IO.print out
  for edit in mutations do
    unless (src.splitOn edit.before).length == 2 do
      throw (IO.userError s!"mutation site missing or ambiguous for {edit.label}")
    let (exitCode, response) ← invoke (src.replace edit.before edit.after)
    let some n := firstError response
      | throw (IO.userError s!"missing rejection for {edit.label}\n{response}")
    let owner := ((src.splitOn "\n").take n).reverse.find? (·.startsWith "theorem ")
    unless exitCode == 1 && owner.any (·.startsWith s!"theorem {edit.owner} ") do
      throw (IO.userError s!"unexpected rejection for {edit.label}\n{response}")
    IO.println s!"Rejected at {edit.owner} line {n} — {edit.label}"
  IO.println "PASS"
