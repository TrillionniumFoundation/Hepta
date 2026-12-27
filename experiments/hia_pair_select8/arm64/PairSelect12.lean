import Init

/-!
AArch64 little-endian unsigned pair selector. Decode the entire literal, execute
CMP and CSEL, and observe architectural state immediately before RET X30.
-/
namespace PairSelect12

inductive Relation where
  | eq | ne | lt | le | gt | ge

/-- Twelve fixed images, indexed by unsigned relation and operand order. -/
def body_0_0 : List UInt8 := [0x1f, 0x00, 0x01, 0x6b, 0x00, 0x00, 0x81, 0x1a, 0xc0, 0x03, 0x5f, 0xd6]
def body_0_1 : List UInt8 := [0x1f, 0x00, 0x01, 0x6b, 0x20, 0x00, 0x80, 0x1a, 0xc0, 0x03, 0x5f, 0xd6]
def body_1_0 : List UInt8 := [0x1f, 0x00, 0x01, 0x6b, 0x00, 0x10, 0x81, 0x1a, 0xc0, 0x03, 0x5f, 0xd6]
def body_1_1 : List UInt8 := [0x1f, 0x00, 0x01, 0x6b, 0x20, 0x10, 0x80, 0x1a, 0xc0, 0x03, 0x5f, 0xd6]
def body_2_0 : List UInt8 := [0x1f, 0x00, 0x01, 0x6b, 0x00, 0x30, 0x81, 0x1a, 0xc0, 0x03, 0x5f, 0xd6]
def body_2_1 : List UInt8 := [0x1f, 0x00, 0x01, 0x6b, 0x20, 0x30, 0x80, 0x1a, 0xc0, 0x03, 0x5f, 0xd6]
def body_3_0 : List UInt8 := [0x1f, 0x00, 0x01, 0x6b, 0x00, 0x90, 0x81, 0x1a, 0xc0, 0x03, 0x5f, 0xd6]
def body_3_1 : List UInt8 := [0x1f, 0x00, 0x01, 0x6b, 0x20, 0x90, 0x80, 0x1a, 0xc0, 0x03, 0x5f, 0xd6]
def body_4_0 : List UInt8 := [0x1f, 0x00, 0x01, 0x6b, 0x00, 0x80, 0x81, 0x1a, 0xc0, 0x03, 0x5f, 0xd6]
def body_4_1 : List UInt8 := [0x1f, 0x00, 0x01, 0x6b, 0x20, 0x80, 0x80, 0x1a, 0xc0, 0x03, 0x5f, 0xd6]
def body_5_0 : List UInt8 := [0x1f, 0x00, 0x01, 0x6b, 0x00, 0x20, 0x81, 0x1a, 0xc0, 0x03, 0x5f, 0xd6]
def body_5_1 : List UInt8 := [0x1f, 0x00, 0x01, 0x6b, 0x20, 0x20, 0x80, 0x1a, 0xc0, 0x03, 0x5f, 0xd6]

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

abbrev X := BitVec 64
abbrev W := BitVec 32

def u32 (x : X) : Nat := x.toNat % 2^32

def compareSource (r : Relation) (a b : Nat) : Bool :=
  match r with
  | .eq => decide (a = b)
  | .ne => decide (a ≠ b)
  | .lt => decide (a < b)
  | .le => decide (a ≤ b)
  | .gt => decide (a > b)
  | .ge => decide (a ≥ b)

def source (r : Relation) (reverse : Bool) (x y : X) : Nat :=
  if compareSource r (u32 x) (u32 y) then
    if reverse then u32 y else u32 x
  else
    if reverse then u32 x else u32 y

inductive Cond where
  | eq | ne | hs | lo | hi | ls

inductive Reg where
  | w0 | w1

inductive Op where
  | cmpW0W1
  | cselW0 (cc : Cond) (yes no : Reg)

def decodeCond : Nat → Option Cond
  | 0 => some .eq
  | 1 => some .ne
  | 2 => some .hs
  | 3 => some .lo
  | 8 => some .hi
  | 9 => some .ls
  | _ => none

def decodeRegs : Nat → Nat → Option (Reg × Reg)
  | 0, 1 => some (.w0, .w1)
  | 1, 0 => some (.w1, .w0)
  | _, _ => none

def little (a b c d : UInt8) : Nat :=
  a.toNat + 256*b.toNat + 65536*c.toNat + 16777216*d.toNat

/-- Extract Rn, Rm and cond. Require the complete W form of CSEL with Rd = 0.
The RET word marks the observation point and is not itself executed. -/
def decode : List UInt8 → Option (List Op)
  | [a,b,c,d,e,f,g,h,i,j,k,l] => do
      guard (little a b c d == 0x6b01001f && little i j k l == 0xd65f03c0)
      let w := little e f g h
      let rn := w / 32 % 32
      let rm := w / 65536 % 32
      let cond := w / 4096 % 16
      guard (w == 0x1a800000 + 65536*rm + 4096*cond + 32*rn)
      let cc ← decodeCond cond
      let (yes, no) ← decodeRegs rn rm
      return [.cmpW0W1, .cselW0 cc yes no]
  | _ => none

def ccFor : Relation → Cond
  | .eq => .eq
  | .ne => .ne
  | .lt => .lo
  | .le => .ls
  | .gt => .hi
  | .ge => .hs

def trace (r : Relation) (reverse : Bool) : List Op :=
  [.cmpW0W1, .cselW0 (ccFor r) (if reverse then .w1 else .w0)
                               (if reverse then .w0 else .w1)]

theorem literal_layout (r : Relation) (reverse : Bool) :
    (image r reverse).length = 12 ∧ decode (image r reverse) = some (trace r reverse) := by
  cases r <;> cases reverse <;> exact ⟨rfl, rfl⟩

/-- Nearby out-of-profile instructions, including a signed LT instead of LO. -/
theorem reject_others :
    decode [0x1f,0,1,0xeb,0,0x30,0x81,0x1a,0xc0,3,0x5f,0xd6] = none ∧
    decode [0x1f,0,1,0x6b,0,0x30,0x81,0x9a,0xc0,3,0x5f,0xd6] = none ∧
    decode [0x1f,0,1,0x6b,0,0xb0,0x81,0x1a,0xc0,3,0x5f,0xd6] = none ∧
    decode [0x1f,0,1,0x6b,1,0x30,0x81,0x1a,0xc0,3,0x5f,0xd6] = none ∧
    decode [0x1f,0,1,0x6b,0,0x30,0x80,0x1a,0xc0,3,0x5f,0xd6] = none ∧
    decode [0x1f,0,1,0x6b,0,0x30,0x81,0x1a,0,0,0x5f,0xd6] = none ∧
    decode (body_2_0 ++ [0]) = none ∧ decode (body_2_0.take 11) = none := by
  exact ⟨rfl, rfl, rfl, rfl, rfl, rfl, rfl, rfl⟩

structure NZCV where
  n : Bool
  z : Bool
  c : Bool
  v : Bool

structure State where
  x0 : X
  x1 : X
  rest : Fin 29 → X  -- X2 to X30, including LR
  sp : X
  pc : X
  flags : NZCV
  vectors : Fin 32 → BitVec 128
  memory : X → UInt8

def low (x : X) : W := x.truncate 32
def readReg (s : State) (reg : Reg) : W :=
  match reg with
  | .w0 => low s.x0
  | .w1 => low s.x1

/-- W-width SUBS to WZR. Use the unwrapped sum of x, NOT y and carry-in one. -/
def wide (x y : W) := x.toNat + (~~~y).toNat + 1

def cmpFlags (x y : W) : NZCV :=
  let d := BitVec.ofNat 32 (wide x y)
  ⟨d.msb, decide (d = 0#32), decide (wide x y ≥ 2^32),
   (x.msb != y.msb) && (d.msb != x.msb)⟩

def condition (cc : Cond) (f : NZCV) : Bool :=
  match cc with
  | .eq => f.z
  | .ne => !f.z
  | .hs => f.c
  | .lo => !f.c
  | .hi => f.c && !f.z
  | .ls => !f.c || f.z

def step (s : State) (op : Op) : State :=
  match op with
  | .cmpW0W1 => { s with pc := s.pc + 4, flags := cmpFlags (low s.x0) (low s.x1) }
  | .cselW0 cc yes no =>
      let value := if condition cc s.flags then readReg s yes else readReg s no
      { s with pc := s.pc + 4, x0 := value.zeroExtend 64 }

def beforeRet (bytes : List UInt8) (s : State) : Option State :=
  (decode bytes).map fun ops => ops.foldl step s

theorem low_value (x : X) : (low x).toNat = u32 x :=
  BitVec.toNat_setWidth 32 x

theorem wide_value (x y : W) : wide x y = 2^32 - y.toNat + x.toNat := by
  rw [wide, BitVec.toNat_not]
  have := y.isLt
  omega

theorem difference (x y : W) : BitVec.ofNat 32 (wide x y) = x - y := by
  rw [BitVec.toNat_eq, BitVec.toNat_ofNat, BitVec.toNat_sub, wide_value]

theorem zero_diff (x y : W) : x - y = 0#32 ↔ x.toNat = y.toNat := by
  rw [← BitVec.toNat_eq]
  constructor
  · intro h
    have g := congrArg (fun t => t + y) h
    simpa only [BitVec.sub_add_cancel, BitVec.zero_add] using g
  · intro h
    rw [h, BitVec.sub_self]

theorem flags_match (r : Relation) (x y : W) :
    condition (ccFor r) (cmpFlags x y) = compareSource r x.toNat y.toNat := by
  have carry : wide x y ≥ 2^32 ↔ x.toNat ≥ y.toNat := by
    rw [wide_value]
    have := y.isLt
    omega
  simp only [cmpFlags, difference, zero_diff, carry]
  rw [Bool.eq_iff_iff]
  cases r <;> simp [ccFor, condition, compareSource] <;> omega

theorem csel_value (s : State) (cc : Cond) (yes no : Reg) :
    (step s (.cselW0 cc yes no)).x0.toNat =
      if condition cc s.flags then (readReg s yes).toNat else (readReg s no).toNat := by
  have z : ∀ v : W, (v.zeroExtend 64).toNat = v.toNat := by
    intro v
    rw [BitVec.toNat_setWidth, Nat.mod_eq_of_lt]
    have := v.isLt
    omega
  simp only [step, z]
  split <;> rfl

theorem trace_value (r : Relation) (reverse : Bool) (s : State) :
    ((trace r reverse).foldl step s).x0.toNat = source r reverse s.x0 s.x1 := by
  simp only [trace, List.foldl_cons, List.foldl_nil, csel_value]
  cases reverse <;> simp only [source, step, readReg, flags_match, low_value,
                                Bool.false_eq_true, if_false, if_true]

theorem trace_state (r : Relation) (reverse : Bool) (s : State) :
    (trace r reverse).foldl step s =
      { s with pc := s.pc + 8, flags := cmpFlags (low s.x0) (low s.x1),
               x0 := BitVec.ofNat 64 (source r reverse s.x0 s.x1) } := by
  have v := trace_value r reverse s
  have xzero := congrArg (BitVec.ofNat 64) v
  rw [BitVec.ofNat_toNat, BitVec.setWidth_eq] at xzero
  rw [← xzero]
  simp only [trace, List.foldl_cons, List.foldl_nil, step, BitVec.add_assoc]
  rfl

theorem source_lt (r : Relation) (reverse : Bool) (x y : X) :
    source r reverse x y < 2^32 := by
  have hx : u32 x < 2^32 := Nat.mod_lt _ (by decide)
  have hy : u32 y < 2^32 := Nat.mod_lt _ (by decide)
  unfold source
  split <;> split <;> assumption

/-- Arbitrary initial architectural state, including all 64 bits of both
inputs. A successful observation leaves every unmentioned field unchanged. -/
theorem all_inputs (r : Relation) (reverse : Bool) (s : State) :
    (image r reverse).length = 12 ∧
    decode (image r reverse) = some (trace r reverse) ∧
    source r reverse s.x0 s.x1 < 2^32 ∧
    beforeRet (image r reverse) s = some
      { s with pc := s.pc + 8, flags := cmpFlags (low s.x0) (low s.x1),
               x0 := BitVec.ofNat 64 (source r reverse s.x0 s.x1) } := by
  obtain ⟨len, layout⟩ := literal_layout r reverse
  refine ⟨len, layout, source_lt _ _ _ _, ?_⟩
  unfold beforeRet
  rw [layout]
  exact congrArg some (trace_state r reverse s)

end PairSelect12

#print axioms PairSelect12.literal_layout
#print axioms PairSelect12.reject_others
#print axioms PairSelect12.flags_match
#print axioms PairSelect12.csel_value
#print axioms PairSelect12.trace_state
#print axioms PairSelect12.all_inputs
