import Init

/- Run from the proof directory with Lean 4.19.0. Each test passes an
   in-memory copy to the same Lean executable, with warnings made fatal. -/
private def expected : List String := [
  "'PairSelect8.literal_layout' depends on axioms: [propext]",
  "'PairSelect8.cmov_result' depends on axioms: [propext, Quot.sound]",
  "'PairSelect8.flags_match' depends on axioms: [propext, Classical.choice, Quot.sound]",
  "'PairSelect8.execute_program' depends on axioms: [propext, Quot.sound]",
  "'PairSelect8.all_inputs' depends on axioms: [propext, Classical.choice, Quot.sound]"]

private structure Mutation where
  owner : String
  label : String
  before : String
  after : String

private def mutations : List Mutation := [
  ⟨"literal_layout", "use CMOVNE for EQ in body_0_0", "0x44, 0xc7", "0x45, 0xc7"⟩,
  ⟨"low_value", "discard argument bit 31", "x.truncate 32", "(x &&& 0x7fffffff#64).truncate 32"⟩,
  ⟨"flags_match", "count equality as borrow", "decide (x.toNat + 2^32 - y.toNat < 2^32)",
     "decide (x.toNat + 2^32 - y.toNat ≤ 2^32)"⟩,
  ⟨"cmov_result", "retain high RAX on false CMOV", "else writeEax (low s.rax)", "else s.rax"⟩]

private def invoke (src : String) : IO (UInt32 × String) := do
  let child ← IO.Process.spawn {
    cmd := (← IO.appPath).toString
    args := #["-DwarningAsError=true", "--stdin"]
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
  let src ← IO.FS.readFile "PairSelect8.lean"
  -- Accidental-change check only. See README for the SHA-256 digest.
  unless src.hash == 1423955177781588710 do
    throw (IO.userError "PairSelect8.lean changed")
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
