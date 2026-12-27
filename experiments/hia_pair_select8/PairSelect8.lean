import Init

/-!
x86-64 long mode, integer arguments in RDI and RSI. Observe all of RAX
on reaching RET. The recognizer and instruction model cover this leaf only.
-/
namespace PairSelect8

inductive Relation where
  | eq | ne | lt | le | gt | ge

/-- Literal images indexed by relation byte and direction byte. -/
def body_0_0 : List UInt8 := [0x89, 0xf0, 0x39, 0xf7, 0x0f, 0x44, 0xc7, 0xc3]
def body_0_1 : List UInt8 := [0x89, 0xf8, 0x39, 0xf7, 0x0f, 0x44, 0xc6, 0xc3]
def body_1_0 : List UInt8 := [0x89, 0xf0, 0x39, 0xf7, 0x0f, 0x45, 0xc7, 0xc3]
def body_1_1 : List UInt8 := [0x89, 0xf8, 0x39, 0xf7, 0x0f, 0x45, 0xc6, 0xc3]
def body_2_0 : List UInt8 := [0x89, 0xf0, 0x39, 0xf7, 0x0f, 0x42, 0xc7, 0xc3]
def body_2_1 : List UInt8 := [0x89, 0xf8, 0x39, 0xf7, 0x0f, 0x42, 0xc6, 0xc3]
def body_3_0 : List UInt8 := [0x89, 0xf0, 0x39, 0xf7, 0x0f, 0x46, 0xc7, 0xc3]
def body_3_1 : List UInt8 := [0x89, 0xf8, 0x39, 0xf7, 0x0f, 0x46, 0xc6, 0xc3]
def body_4_0 : List UInt8 := [0x89, 0xf0, 0x39, 0xf7, 0x0f, 0x47, 0xc7, 0xc3]
def body_4_1 : List UInt8 := [0x89, 0xf8, 0x39, 0xf7, 0x0f, 0x47, 0xc6, 0xc3]
def body_5_0 : List UInt8 := [0x89, 0xf0, 0x39, 0xf7, 0x0f, 0x43, 0xc7, 0xc3]
def body_5_1 : List UInt8 := [0x89, 0xf8, 0x39, 0xf7, 0x0f, 0x43, 0xc6, 0xc3]

def image : Relation → Bool → List UInt8
  | .eq, false => body_0_0
  | .eq, true  => body_0_1
  | .ne, false => body_1_0
  | .ne, true  => body_1_1
  | .lt, false => body_2_0
  | .lt, true  => body_2_1
  | .le, false => body_3_0
  | .le, true  => body_3_1
  | .gt, false => body_4_0
  | .gt, true  => body_4_1
  | .ge, false => body_5_0
  | .ge, true  => body_5_1

abbrev Word := BitVec 64
abbrev DWord := BitVec 32

/-- Source semantics on naturals, independent of the machine's flag logic. -/
def compareSource (r : Relation) (x y : Nat) : Bool :=
  match r with
  | .eq => decide (x = y)
  | .ne => decide (x ≠ y)
  | .lt => decide (x < y)
  | .le => decide (x ≤ y)
  | .gt => decide (x > y)
  | .ge => decide (x ≥ y)

def u32 (x : Word) := x.toNat % 2^32

def source (r : Relation) (reverse : Bool) (x y : Word) : Nat :=
  if compareSource r (u32 x) (u32 y) then
    if reverse then u32 y else u32 x
  else
    if reverse then u32 x else u32 y

inductive CC where
  | e | ne | b | be | a | ae

inductive Reg where
  | di | si

inductive Op where
  | movEax (src : Reg)
  | cmpEdiEsi
  | cmovEax (cc : CC) (src : Reg)

def program (cc : CC) (fallback selected : Reg) : List Op :=
  [.movEax fallback, .cmpEdiEsi, .cmovEax cc selected]

def decodeCC : UInt8 → Option CC
  | 0x42 => some .b
  | 0x43 => some .ae
  | 0x44 => some .e
  | 0x45 => some .ne
  | 0x46 => some .be
  | 0x47 => some .a
  | _ => none

/-- MOV reads ModRM.reg and CMOV reads ModRM.r/m. Require opposite sources. -/
def decodeSources : UInt8 → UInt8 → Option (Reg × Reg)
  | 0xf0, 0xc7 => some (.si, .di)
  | 0xf8, 0xc6 => some (.di, .si)
  | _, _ => none

/-- Exact recognizer. The final C3 marks the observation point. -/
def decode : List UInt8 → Option (List Op)
  | [0x89, mv, 0x39, 0xf7, 0x0f, cc, cmv, 0xc3] => do
      let c ← decodeCC cc
      let (m, n) ← decodeSources mv cmv
      return program c m n
  | _ => none

def ccFor : Relation → CC
  | .eq => .e
  | .ne => .ne
  | .lt => .b
  | .le => .be
  | .gt => .a
  | .ge => .ae

def trace (r : Relation) (reverse : Bool) :=
  program (ccFor r) (if reverse then .di else .si) (if reverse then .si else .di)

theorem literal_layout (r : Relation) (reverse : Bool) :
    (image r reverse).length = 8 ∧ decode (image r reverse) = some (trace r reverse) := by
  cases r <;> cases reverse <;> exact ⟨rfl, rfl⟩

structure Flags where
  cf : Bool
  zf : Bool

structure State where
  rax : Word
  rdi : Word
  rsi : Word
  flags : Flags

/-- CF detects borrow in a widened difference. ZF tests the wrapped 32-bit result. -/
def cmpFlags (x y : DWord) : Flags :=
  ⟨decide (x.toNat + 2^32 - y.toNat < 2^32), decide (x - y = 0#32)⟩

def condition (c : CC) (f : Flags) : Bool :=
  match c with
  | .e  => f.zf
  | .ne => !f.zf
  | .b  => f.cf
  | .be => f.cf || f.zf
  | .a  => !f.cf && !f.zf
  | .ae => !f.cf

def low (x : Word) : DWord := x.truncate 32
def writeEax (v : DWord) : Word := v.zeroExtend 64

def readArg (reg : Reg) (s : State) : DWord :=
  match reg with
  | .di => low s.rdi
  | .si => low s.rsi

def step (s : State) (op : Op) : State :=
  match op with
  | .movEax reg => { s with rax := writeEax (readArg reg s) }
  | .cmpEdiEsi => { s with flags := cmpFlags (low s.rdi) (low s.rsi) }
  | .cmovEax cc reg =>
      { s with rax := if condition cc s.flags then writeEax (readArg reg s)
                      else writeEax (low s.rax) }

def run (bytes : List UInt8) (s : State) : Option Nat :=
  (decode bytes).map fun ops => (ops.foldl step s).rax.toNat

theorem low_value (x : Word) : (low x).toNat = u32 x :=
  BitVec.toNat_setWidth 32 x

theorem write_value (v : DWord) : (writeEax v).toNat = v.toNat := by
  rw [writeEax, BitVec.toNat_setWidth, Nat.mod_eq_of_lt]
  have := v.isLt
  omega

/-- Even an untaken CMOV to EAX clears RAX[63:32] for arbitrary prior RAX. -/
theorem cmov_result (s : State) (cc : CC) (reg : Reg) :
    (step s (.cmovEax cc reg)).rax.toNat =
      if condition cc s.flags then (readArg reg s).toNat else u32 s.rax := by
  simp only [step]
  split <;> simp only [write_value, low_value]

theorem borrow_iff (x y : DWord) :
    x.toNat + 2^32 - y.toNat < 2^32 ↔ x.toNat < y.toNat := by
  have := y.isLt
  omega

theorem zero_diff (x y : DWord) : x - y = 0#32 ↔ x.toNat = y.toNat := by
  rw [← BitVec.toNat_eq]
  constructor
  · intro h
    have g := congrArg (fun t => t + y) h
    simpa only [BitVec.sub_add_cancel, BitVec.zero_add] using g
  · intro h
    rw [h, BitVec.sub_self]

theorem condition_nat (r : Relation) (a b : Nat) :
    condition (ccFor r) ⟨decide (a < b), decide (a = b)⟩ = compareSource r a b := by
  rw [Bool.eq_iff_iff]
  cases r <;> simp [ccFor, condition, compareSource] <;> omega

theorem flags_match (r : Relation) (x y : DWord) :
    condition (ccFor r) (cmpFlags x y) = compareSource r x.toNat y.toNat := by
  simp only [cmpFlags, borrow_iff, zero_diff]
  exact condition_nat r x.toNat y.toNat

theorem execute_program (s : State) (cc : CC) (fallback selected : Reg) :
    ((program cc fallback selected).foldl step s).rax.toNat =
      if condition cc (cmpFlags (low s.rdi) (low s.rsi)) then
        (readArg selected s).toNat else (readArg fallback s).toNat := by
  simp only [program, List.foldl_cons, List.foldl_nil, cmov_result]
  have small : ∀ v : DWord, u32 (writeEax v) = v.toNat := by
    intro v
    rw [u32, write_value, Nat.mod_eq_of_lt v.isLt]
  cases selected <;> simp only [step, readArg, small]

theorem trace_result (r : Relation) (reverse : Bool) (s : State) :
    ((trace r reverse).foldl step s).rax.toNat = source r reverse s.rdi s.rsi := by
  unfold trace
  rw [execute_program, flags_match, low_value, low_value]
  cases reverse <;> simp only [source, readArg, Bool.false_eq_true, if_false, if_true, low_value]

theorem source_lt (r : Relation) (reverse : Bool) (x y : Word) :
    source r reverse x y < 2^32 := by
  have hx : u32 x < 2^32 := Nat.mod_lt _ (by decide)
  have hy : u32 y < 2^32 := Nat.mod_lt _ (by decide)
  unfold source
  split <;> split <;> assumption

/-- All 12 images and all initial RDI, RSI, RAX, CF and ZF values. -/
theorem all_inputs (r : Relation) (reverse : Bool) (s : State) :
    (image r reverse).length = 8 ∧
    decode (image r reverse) = some (trace r reverse) ∧
    run (image r reverse) s = some (source r reverse s.rdi s.rsi) ∧
    source r reverse s.rdi s.rsi < 2^32 := by
  obtain ⟨len, layout⟩ := literal_layout r reverse
  refine ⟨len, layout, ?_, source_lt _ _ _ _⟩
  unfold run
  rw [layout]
  exact congrArg some (trace_result r reverse s)

end PairSelect8

#print axioms PairSelect8.literal_layout
#print axioms PairSelect8.cmov_result
#print axioms PairSelect8.flags_match
#print axioms PairSelect8.execute_program
#print axioms PairSelect8.all_inputs
