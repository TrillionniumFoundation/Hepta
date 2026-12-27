/-
Append to the selected named SSA model and the concrete export certificate.
A closed projection of x86-64 bytes, with one append-only QWORD per SSA slot.
We model the return value of the internal function, not the SysV wrapper,
physical memory, flags, traps, or the processor. The frame, argument and
output-pointer conventions are assumptions, checked separately by Safe Core.
-/
namespace HiaSelectedX64
open HiaSelectedCore HiaNamedSelectedCore

abbrev Qword := BitVec 64
def wide (x : Word) := x.setWidth 64
def norm (x : Qword) := (x <<< 32) >>> 32

theorem normalize (x : Qword) : norm x = wide (x.setWidth 32) := by
  apply BitVec.eq_of_getLsbD_eq
  intro i hi
  simp only [norm, wide, BitVec.getLsbD_shiftLeft, BitVec.getLsbD_ushiftRight,
    BitVec.getLsbD_setWidth, hi, decide_true, Bool.true_and]
  by_cases h : i < 32
  · have h' : 32 + i < 64 := by omega
    simp [h, h', Nat.add_sub_cancel_left]
  · have h' : ¬ 32 + i < 64 := by omega
    simp [h, h']

theorem add32 (a b : Word) : norm (wide a + wide b) = wide (a + b) := by
  rw [normalize, BitVec.setWidth_add _ _ (by decide)]
  simp [wide, BitVec.setWidth_setWidth_of_le]

theorem sub32 (a b : Word) : norm (wide a - wide b) = wide (a - b) := by
  rw [normalize]
  apply congrArg wide
  apply BitVec.eq_of_toNat_eq
  have hb := b.isLt
  have ha := a.isLt
  simp only [wide, BitVec.toNat_setWidth, BitVec.toNat_sub]
  omega

/- A chunk terminates in an eight-byte store to the next frame slot.
   Slot n is at rbp - 16 - 8*n. Slot rbp - 8 holds the output pointer. -/
inductive Chunk where
  | imm (value : Qword)
  | add (rax rcx : Nat)
  | sub (rax rcx : Nat)

def alu : Chunk → List Qword → Option Qword
  | .imm v, _ => some v
  | .add i j, s => do
      let a ← s[i]?
      let b ← s[j]?
      pure (norm (a + b))
  | .sub i j, s => do
      let a ← s[i]?
      let b ← s[j]?
      pure (norm (a - b))

def dispatch : List Chunk → List Qword → Option (List Qword)
  | [], s => some s
  | op :: ops, s => (alu op s).bind fun v => dispatch ops (s ++ [v])

def lower : Operation → Chunk
  | .literal v => .imm (wide v)
  | .add i j => .add i j
  | .sub i j => .sub i j

theorem alu_refines (op : Operation) (s : List Word) :
    alu (lower op) (s.map wide) = (evaluate op s).map wide := by
  cases op with
  | literal v => rfl
  | add i j | sub i j =>
    cases h : s[i]? <;> cases k : s[j]? <;>
      simp [evaluate, HiaSelectedCore.read, alu, lower, h, k, add32, sub32]

theorem dispatch_refines (ops : List Operation) (s : List Word) :
    dispatch (ops.map lower) (s.map wide) = (run ops s).map (List.map wide) := by
  induction ops generalizing s with
  | nil => rfl
  | cons op ops ih =>
    simp only [List.map_cons, dispatch, alu_refines, run, executeOne]
    cases h : evaluate op s with
    | none => rfl
    | some v => simpa using ih (s ++ [v])

/- Only low-byte negative displacements in a frame of at most 240 bytes
   are admitted. Every remaining byte of each disp32 is matched below. -/
abbrev Bytes := List Nat

def slot (frame d : Nat) : Option Nat :=
  let distance := 256 - d
  if 16 ≤ distance ∧ distance ≤ frame ∧ distance % 8 = 0 then
    some ((distance - 16) / 8)
  else none

def store (d : Nat) : Bytes := [0x48, 0x89, 0x85, d, 255, 255, 255]

def readChunk (frame next : Nat) (bs : Bytes) : Option (Chunk × Bytes) := do
  if bs.take 2 == [0x48, 0xb8] then
    -- MOVABS imm64,RAX with a zero high half.
    let a := bs[2]?.getD 0
    let b := bs[3]?.getD 0
    let c := bs[4]?.getD 0
    let d := bs[5]?.getD 0
    let dst := bs[13]?.getD 0
    guard (bs.take 17 == [0x48, 0xb8, a,b,c,d,0,0,0,0] ++ store dst)
    guard ((← slot frame dst) == next)
    pure (.imm (BitVec.ofNat 64 (a + b*256 + c*65536 + d*16777216)), bs.drop 17)
  else
    -- MOV two frame slots, ADD/SUB rcx into rax, SHL 32, SHR 32, MOV.
    let x := bs[3]?.getD 0
    let y := bs[10]?.getD 0
    let opcode := bs[15]?.getD 0
    let dst := bs[28]?.getD 0
    guard (bs.take 32 == [0x48,0x8b,0x85,x,255,255,255,0x48,0x8b,0x8d,y,255,255,255,
      0x48,opcode,0xc8,0x48,0xc1,0xe0,32,0x48,0xc1,0xe8,32] ++ store dst)
    let i ← slot frame x
    let j ← slot frame y
    guard (i < next ∧ j < next)
    guard ((← slot frame dst) == next)
    guard (opcode == 0x01 || opcode == 0x29)
    pure (if opcode == 0x01 then .add i j else .sub i j, bs.drop 32)

def body (frame next : Nat) : Nat → Bytes → Option (List Chunk × Nat)
  | 0, bs => do
      -- Reload output pointer, load result, write it, LEAVE and RET.
      let d := bs[10]?.getD 0
      guard (bs == [0x4c,0x8b,0x95,248,255,255,255,0x48,0x8b,0x85,d,255,255,255,
        0x49,0x89,0x82,0,0,0,0,0xc9,0xc3])
      let result ← slot frame d
      guard (result < next)
      pure ([], result)
  | n+1, bs => do
      let (op, rest) ← readChunk frame next bs
      let (ops, result) ← body frame (next+1) n rest
      pure (op :: ops, result)

def decode (n : Nat) (bs : Bytes) : Option (List Chunk × Nat) := do
  guard (bs.all (· < 256))
  let f := bs[7]?.getD 0
  guard (24 ≤ f ∧ f ≤ 240 ∧ f % 16 = 0)
  -- Frame setup, stack touch, save output pointer, copy both input
  -- words into slots 0 and 1 and jump to the next instruction.
  guard (bs.take 59 == [0x55,0x48,0x89,0xe5,0x48,0x81,0xec,f,0,0,0,
    0x4c,0x8b,0x9c,0x24,0,0,0,0,0x48,0x89,0xb5,248,255,255,255,
    0x48,0x8b,0x87,0,0,0,0,0x48,0x89,0x85,240,255,255,255,
    0x48,0x8b,0x87,8,0,0,0,0x48,0x89,0x85,232,255,255,255,0xe9,0,0,0,0])
  body f 2 n (bs.drop 59)

def executeBytes (n : Nat) (bs : Bytes) (x y : Word) : Option Qword := do
  let (ops, result) ← decode n bs
  let slots ← dispatch ops [wide x, wide y]
  slots[result]?

theorem bytes_refine_named (source : NamedProgram) (p : Program) (bs : Bytes)
    (accepted : compileNamed source = some p)
    (decoded : decode p.code.length bs = some (p.code.map lower, p.result)) (x y : Word) :
    ∃ v, executeNamed source x y = some v ∧
      executeBytes p.code.length bs x y = some (wide v) := by
  obtain ⟨v, named, target⟩ := accepted_program_total_and_refines source p accepted x y
  refine ⟨v, named, ?_⟩
  have sim := dispatch_refines p.code [x, y]
  cases h : run p.code [x, y] with
  | none => simp [execute, h] at target
  | some regs =>
    simp [execute, HiaSelectedCore.read, h] at target
    simp [h] at sim
    simp [executeBytes, decoded, sim, target]

end HiaSelectedX64
