import Init

/-!
Exact 32-byte pair-select leaves. Target model: x86-64 long mode, SysV integer
arguments in RDI/RSI. The result is observed in RAX on reaching the final RET.
There is no instruction fetch, stack, link, fault, timing, or OS model.
-/
namespace PairSelect

inductive Relation where
  | eq | ne | lt | le | gt | ge

/-- One literal for each (relation byte, direction byte) in the admitted domain.
    These lists are inputs to the recognizer below, independent of the encoder. -/
def body_0_0 : List UInt8 := [0xb8, 0xff, 0xff, 0xff, 0xff, 0x48, 0x21, 0xc7, 0x48, 0x21, 0xc6, 0x48, 0x31, 0xc9, 0x48, 0x39, 0xf7, 0x40, 0x0f, 0x94, 0xc1, 0x48, 0x85, 0xc9, 0x48, 0x89, 0xf0, 0x48, 0x0f, 0x45, 0xc7, 0xc3]
def body_0_1 : List UInt8 := [0xb8, 0xff, 0xff, 0xff, 0xff, 0x48, 0x21, 0xc7, 0x48, 0x21, 0xc6, 0x48, 0x31, 0xc9, 0x48, 0x39, 0xf7, 0x40, 0x0f, 0x94, 0xc1, 0x48, 0x85, 0xc9, 0x48, 0x89, 0xf8, 0x48, 0x0f, 0x45, 0xc6, 0xc3]
def body_1_0 : List UInt8 := [0xb8, 0xff, 0xff, 0xff, 0xff, 0x48, 0x21, 0xc7, 0x48, 0x21, 0xc6, 0x48, 0x31, 0xc9, 0x48, 0x39, 0xf7, 0x40, 0x0f, 0x95, 0xc1, 0x48, 0x85, 0xc9, 0x48, 0x89, 0xf0, 0x48, 0x0f, 0x45, 0xc7, 0xc3]
def body_1_1 : List UInt8 := [0xb8, 0xff, 0xff, 0xff, 0xff, 0x48, 0x21, 0xc7, 0x48, 0x21, 0xc6, 0x48, 0x31, 0xc9, 0x48, 0x39, 0xf7, 0x40, 0x0f, 0x95, 0xc1, 0x48, 0x85, 0xc9, 0x48, 0x89, 0xf8, 0x48, 0x0f, 0x45, 0xc6, 0xc3]
def body_2_0 : List UInt8 := [0xb8, 0xff, 0xff, 0xff, 0xff, 0x48, 0x21, 0xc7, 0x48, 0x21, 0xc6, 0x48, 0x31, 0xc9, 0x48, 0x39, 0xf7, 0x40, 0x0f, 0x92, 0xc1, 0x48, 0x85, 0xc9, 0x48, 0x89, 0xf0, 0x48, 0x0f, 0x45, 0xc7, 0xc3]
def body_2_1 : List UInt8 := [0xb8, 0xff, 0xff, 0xff, 0xff, 0x48, 0x21, 0xc7, 0x48, 0x21, 0xc6, 0x48, 0x31, 0xc9, 0x48, 0x39, 0xf7, 0x40, 0x0f, 0x92, 0xc1, 0x48, 0x85, 0xc9, 0x48, 0x89, 0xf8, 0x48, 0x0f, 0x45, 0xc6, 0xc3]
def body_3_0 : List UInt8 := [0xb8, 0xff, 0xff, 0xff, 0xff, 0x48, 0x21, 0xc7, 0x48, 0x21, 0xc6, 0x48, 0x31, 0xc9, 0x48, 0x39, 0xf7, 0x40, 0x0f, 0x96, 0xc1, 0x48, 0x85, 0xc9, 0x48, 0x89, 0xf0, 0x48, 0x0f, 0x45, 0xc7, 0xc3]
def body_3_1 : List UInt8 := [0xb8, 0xff, 0xff, 0xff, 0xff, 0x48, 0x21, 0xc7, 0x48, 0x21, 0xc6, 0x48, 0x31, 0xc9, 0x48, 0x39, 0xf7, 0x40, 0x0f, 0x96, 0xc1, 0x48, 0x85, 0xc9, 0x48, 0x89, 0xf8, 0x48, 0x0f, 0x45, 0xc6, 0xc3]
def body_4_0 : List UInt8 := [0xb8, 0xff, 0xff, 0xff, 0xff, 0x48, 0x21, 0xc7, 0x48, 0x21, 0xc6, 0x48, 0x31, 0xc9, 0x48, 0x39, 0xf7, 0x40, 0x0f, 0x97, 0xc1, 0x48, 0x85, 0xc9, 0x48, 0x89, 0xf0, 0x48, 0x0f, 0x45, 0xc7, 0xc3]
def body_4_1 : List UInt8 := [0xb8, 0xff, 0xff, 0xff, 0xff, 0x48, 0x21, 0xc7, 0x48, 0x21, 0xc6, 0x48, 0x31, 0xc9, 0x48, 0x39, 0xf7, 0x40, 0x0f, 0x97, 0xc1, 0x48, 0x85, 0xc9, 0x48, 0x89, 0xf8, 0x48, 0x0f, 0x45, 0xc6, 0xc3]
def body_5_0 : List UInt8 := [0xb8, 0xff, 0xff, 0xff, 0xff, 0x48, 0x21, 0xc7, 0x48, 0x21, 0xc6, 0x48, 0x31, 0xc9, 0x48, 0x39, 0xf7, 0x40, 0x0f, 0x93, 0xc1, 0x48, 0x85, 0xc9, 0x48, 0x89, 0xf0, 0x48, 0x0f, 0x45, 0xc7, 0xc3]
def body_5_1 : List UInt8 := [0xb8, 0xff, 0xff, 0xff, 0xff, 0x48, 0x21, 0xc7, 0x48, 0x21, 0xc6, 0x48, 0x31, 0xc9, 0x48, 0x39, 0xf7, 0x40, 0x0f, 0x93, 0xc1, 0x48, 0x85, 0xc9, 0x48, 0x89, 0xf8, 0x48, 0x0f, 0x45, 0xc6, 0xc3]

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

/-- A model of the source projection on unsigned u32 arguments. -/
def compareSource (r : Relation) (x y : Nat) : Bool :=
  match r with
  | .eq => decide (x = y)
  | .ne => decide (x ≠ y)
  | .lt => decide (x < y)
  | .le => decide (x ≤ y)
  | .gt => decide (x > y)
  | .ge => decide (x ≥ y)

abbrev Word := BitVec 64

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
  | movEaxOnes
  | andDiAx
  | andSiAx
  | xorCxCx
  | cmpDiSi
  | setCL (cc : CC)
  | testCxCx
  | movAx (src : Reg)
  | cmovneAx (src : Reg)

def program (cc : CC) (fallback selected : Reg) : List Op :=
  [.movEaxOnes, .andDiAx, .andSiAx, .xorCxCx, .cmpDiSi, .setCL cc,
   .testCxCx, .movAx fallback, .cmovneAx selected]

def decodeCC : UInt8 → Option CC
  | 0x92 => some .b
  | 0x93 => some .ae
  | 0x94 => some .e
  | 0x95 => some .ne
  | 0x96 => some .be
  | 0x97 => some .a
  | _ => none

/-- MOV's register source is in ModRM.reg. CMOVNE's is in ModRM.r/m.
    Admit only opposite sources, as required by the two select orders. -/
def decodeSources : UInt8 → UInt8 → Option (Reg × Reg)
  | 0xf0, 0xc7 => some (.si, .di)
  | 0xf8, 0xc6 => some (.di, .si)
  | _, _ => none

/-- Exact template recognizer. The last C3 is a mandatory observation point.
    Only the setcc opcode and the two register-source fields may vary. -/
def decode : List UInt8 → Option (List Op)
  | [0xb8, 0xff, 0xff, 0xff, 0xff, -- MOV EAX,0xffffffff
     0x48, 0x21, 0xc7,             -- AND RDI,RAX
     0x48, 0x21, 0xc6,             -- AND RSI,RAX
     0x48, 0x31, 0xc9,             -- XOR RCX,RCX
     0x48, 0x39, 0xf7,             -- CMP RDI,RSI
     0x40, 0x0f, cc, 0xc1,         -- SETcc CL
     0x48, 0x85, 0xc9,             -- TEST RCX,RCX
     0x48, 0x89, mv,               -- MOV RAX,reg
     0x48, 0x0f, 0x45, cmv,        -- CMOVNE RAX,reg
     0xc3] => do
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
    (image r reverse).length = 32 ∧ decode (image r reverse) = some (trace r reverse) := by
  cases r <;> cases reverse <;> exact ⟨rfl, rfl⟩

structure Flags where
  cf : Bool
  zf : Bool

structure State where
  rax : Word
  rcx : Word
  rdi : Word
  rsi : Word
  flags : Flags

def logicFlags (v : Word) : Flags := ⟨false, decide (v = 0#64)⟩

/-- CF is the borrow in a widened subtraction. ZF uses 64-bit subtraction. -/
def cmpFlags (x y : Word) : Flags :=
  ⟨decide (x.toNat + 2^64 - y.toNat < 2^64), decide (x - y = 0#64)⟩

def condition (c : CC) (f : Flags) : Bool :=
  match c with
  | .e  => f.zf
  | .ne => !f.zf
  | .b  => f.cf
  | .be => f.cf || f.zf
  | .a  => !f.cf && !f.zf
  | .ae => !f.cf

def putCL (old : Word) (bit : Bool) : Word :=
  (old &&& 0xffffffffffffff00#64) ||| (if bit then 1#64 else 0#64)

def readArg (reg : Reg) (di si : Word) : Word :=
  match reg with
  | .di => di
  | .si => si

def mask : Word := BitVec.zeroExtend 64 0xffffffff#32

def step (s : State) (op : Op) : State :=
  match op with
  | .movEaxOnes => { s with rax := mask }
  | .andDiAx =>
      let v := s.rdi &&& s.rax
      { s with rdi := v, flags := logicFlags v }
  | .andSiAx =>
      let v := s.rsi &&& s.rax
      { s with rsi := v, flags := logicFlags v }
  | .xorCxCx =>
      let v := s.rcx ^^^ s.rcx
      { s with rcx := v, flags := logicFlags v }
  | .cmpDiSi => { s with flags := cmpFlags s.rdi s.rsi }
  | .setCL cc => { s with rcx := putCL s.rcx (condition cc s.flags) }
  | .testCxCx => { s with flags := logicFlags (s.rcx &&& s.rcx) }
  | .movAx reg => { s with rax := readArg reg s.rdi s.rsi }
  | .cmovneAx reg =>
      { s with rax := if !s.flags.zf then readArg reg s.rdi s.rsi else s.rax }

def run (bytes : List UInt8) (s : State) : Option Nat :=
  (decode bytes).map fun ops => (ops.foldl step s).rax.toNat

theorem mask_is_u32 (x : Word) : (x &&& mask).toNat = u32 x := by
  rw [BitVec.toNat_and]
  exact Nat.and_two_pow_sub_one_eq_mod x.toNat 32

theorem borrow_iff (x y : Word) :
    x.toNat + 2^64 - y.toNat < 2^64 ↔ x.toNat < y.toNat := by
  have := y.isLt
  omega

theorem zero_diff (x y : Word) : x - y = 0#64 ↔ x.toNat = y.toNat := by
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

theorem flags_match (r : Relation) (x y : Word) :
    condition (ccFor r) (cmpFlags x y) = compareSource r x.toNat y.toNat := by
  simp only [cmpFlags, borrow_iff, zero_diff]
  exact condition_nat r x.toNat y.toNat

/-- The low-byte update may preserve arbitrary high bits in general. Here XOR
    clears them first, so TEST followed by NE recovers the selected bit. -/
theorem set_test_ne (bit : Bool) :
    (!(logicFlags (putCL 0#64 bit &&& putCL 0#64 bit)).zf) = bit := by
  cases bit <;> rfl

theorem execute_program (s : State) (cc : CC) (fallback selected : Reg) :
    ((program cc fallback selected).foldl step s).rax =
      (if condition cc (cmpFlags (s.rdi &&& mask) (s.rsi &&& mask)) then
        readArg selected (s.rdi &&& mask) (s.rsi &&& mask)
       else readArg fallback (s.rdi &&& mask) (s.rsi &&& mask)) := by
  simp only [program, List.foldl_cons, List.foldl_nil, step, BitVec.xor_self, set_test_ne]

theorem trace_result (r : Relation) (reverse : Bool) (s : State) :
    ((trace r reverse).foldl step s).rax.toNat = source r reverse s.rdi s.rsi := by
  unfold trace
  rw [execute_program, flags_match, mask_is_u32, mask_is_u32]
  unfold source
  cases reverse <;> split <;> simp only [readArg, Bool.false_eq_true, if_false, if_true, mask_is_u32]

theorem source_lt (r : Relation) (reverse : Bool) (x y : Word) :
    source r reverse x y < 2^32 := by
  have hx : u32 x < 2^32 := Nat.mod_lt _ (by decide)
  have hy : u32 y < 2^32 := Nat.mod_lt _ (by decide)
  unfold source
  split <;> split <;> assumption

/-- All possible values of RDI, RSI, RAX, RCX, CF and ZF, including arbitrary
    upper argument bits. Equality is for all 64 bits of the observed return. -/
theorem all_inputs (r : Relation) (reverse : Bool) (s : State) :
    (image r reverse).length = 32 ∧
    decode (image r reverse) = some (trace r reverse) ∧
    run (image r reverse) s = some (source r reverse s.rdi s.rsi) ∧
    source r reverse s.rdi s.rsi < 2^32 := by
  obtain ⟨len, layout⟩ := literal_layout r reverse
  refine ⟨len, layout, ?_, source_lt _ _ _ _⟩
  unfold run
  rw [layout]
  exact congrArg some (trace_result r reverse s)

end PairSelect

#print axioms PairSelect.literal_layout
#print axioms PairSelect.flags_match
#print axioms PairSelect.execute_program
#print axioms PairSelect.all_inputs
