import Lean.Elab.Tactic.Omega
import HiaExtracted
set_option autoImplicit false
namespace HiaShared

/-- All ranges are byte ranges with the upper endpoint excluded. -/
def Apart (x n y m : Nat) : Prop := x + n ≤ y ∨ y + m ≤ x

def patch (mem : Nat → UInt8) (x n : Nat) (data : Nat → UInt8) (i : Nat) : UInt8 :=
  if x ≤ i ∧ i < x+n then data (i-x) else mem i

theorem preserved (mem data : Nat → UInt8) {x n y m k : Nat} (sep : Apart x n y m) (inY : k < m) :
    patch mem x n data (y+k) = mem (y+k) := by
  unfold Apart at sep
  exact if_neg (by omega)

/-- Guards hold at each parsed position from 0 up to the count. -/
theorem cfg_width {n signature block entry mode : Nat} (t : Nat → Nat)
    (params : ∀ i < n, ¬ paramReject i signature block entry (t i))
    (args : ∀ i < n, ¬ argReject i mode (t i)) :
    n ≤ 25 ∧ (16 < n → signature ≠ 1 ∧ block ≠ entry ∧ mode = 1) ∧
    (∀ i < n, 16 ≤ i → (integer_type (t i) = 1 ∨ t i = 5) ∧ resource_type (t i) = 0) := by
  constructor
  · by_cases le : n ≤ 25
    · exact le
    have bad := params 25 (by omega)
    unfold paramReject at bad
    omega
  constructor
  · intro more
    have p := params 16 more
    have a := args 16 more
    unfold paramReject at p
    unfold argReject at a
    omega
  · intro i hi extra
    have p := params i hi
    unfold paramReject at p
    constructor
    · omega
    unfold integer_type at p
    unfold resource_type
    split at p <;> split <;> omega

theorem param_width {n signature block entry : Nat} (t : Nat → Nat)
    (guards : ∀ i < n, ¬ paramReject i signature block entry (t i)) :
    n ≤ 25 ∧ ((signature = 1 ∨ block = entry) → n ≤ 16) := by
  constructor
  · by_cases h : n ≤ 25
    · exact h
    have p := guards 25 (by omega)
    unfold paramReject at p
    omega
  · intro short
    by_cases h : n ≤ 16
    · exact h
    have p := guards 16 (by omega)
    unfold paramReject at p
    omega

theorem arg_width {n mode : Nat} (t : Nat → Nat)
    (guards : ∀ i < n, ¬ argReject i mode (t i)) :
    n ≤ 25 ∧ (mode ≠ 1 → n ≤ 16) := by
  constructor
  · by_cases h : n ≤ 25
    · exact h
    have p := guards 25 (by omega)
    unfold argReject at p
    omega
  · intro short
    by_cases h : n ≤ 16
    · exact h
    have p := guards 16 (by omega)
    unfold argReject at p
    omega

theorem return_width {outputs returns : Nat}
    (out : ∀ i < outputs, ¬ outReject i) (ret : ∀ i < returns, ¬ returnReject i) :
    outputs ≤ 5 ∧ returns ≤ 5 := by
  have o := out 5
  have r := ret 5
  unfold outReject at o
  unfold returnReject at r
  omega

theorem cfg_layout {bid i arm k : Nat}
    (block : bid < 3072) (slot : i < 25) (branch : arm < 2) (resource : k < 16) :
    blockBase bid + 32 ≤ cfgName bid i ∧
    cfgName bid i + 4 = cfgType bid i ∧ cfgType bid i + 4 ≤ blockBase bid + 232 ∧
    blockBase bid + 232 ≤ successor bid arm ∧ successor bid arm + 8 ≤ relation (blockBase bid) k ∧
    relation (blockBase bid) k + 1 ≤ blockBase (bid+1) ∧ blockBase (bid+1) ≤ 2031616 := by
  unfold cfgName cfgType successor relation blockBase
  omega

theorem cfg_separate {b c i j : Nat} (hi : i < 25) (hj : j < 25)
    (different : b ≠ c ∨ i ≠ j) : Apart (cfgName b i) 8 (cfgName c j) 8 := by
  unfold Apart cfgName
  omega

theorem signature_layout {fn p i : Nat} (valid : fn < 192) (param : p < 16) (result : i < 5) :
    formalTag (functionBase fn) p + 8 ≤ functionBase fn + 176 ∧
    functionBase fn + 192 ≤ resultTag (functionBase fn) i ∧
    resultTag (functionBase fn) i + 8 ≤ functionBase fn + 232 ∧
    functionBase fn + 232 ≤ functionBase fn + 240 ∧
    functionBase fn + 264 + 8 ≤ resultRoot (functionBase fn) i ∧
    resultRoot (functionBase fn) i + 8 ≤ functionBase fn + 312 ∧
    functionBase fn + 312 ≤ functionBase (fn + 1) ∧ functionBase (fn + 1) ≤ 65536 := by
  unfold formalTag resultTag resultRoot functionBase
  omega

theorem records_separate {base i j : Nat} (different : i ≠ j) :
    Apart (resultTag base i) 8 (resultTag base j) 8 ∧
    Apart (resultRoot base i) 8 (resultRoot base j) 8 ∧
    Apart (outID i) 16 (outID j) 16 ∧ Apart (consumeID i) 8 (consumeID j) 8 ∧
    Apart (argTemp i) 8 (argTemp j) 8 := by
  unfold Apart resultTag resultRoot outID consumeID argTemp
  omega

theorem scratch_layout {p i j : Nat} (arg : p < 25) (out : i < 5) (ret : j < 5) :
    argTemp p + 8 ≤ 569544 ∧ 3001344 + 8 ≤ outID i ∧ outID i + 8 = outTag i ∧
    outTag i + 8 ≤ 3001488 ∧ 3001488 ≤ consumeID j ∧ consumeID j + 8 ≤ 3145728 := by
  unfold argTemp outID outTag consumeID
  omega

theorem frame_size {high : Nat} (bounded : high < 4096) :
    608 ≤ frame high ∧ frame high ≤ 66128 ∧ frame high % 16 = 0 := by
  unfold frame
  omega

theorem arg_area {i : Nat} (hi : i < 25) :
    arg0 i + 8 = arg1 i ∧ arg1 i + 8 ≤ 400 ∧ (i < 16 → arg1 i + 8 ≤ 256) := by
  unfold arg0 arg1
  omega

theorem return_area {n i : Nat} (count : n ≤ 5) (slot : i < n) :
    out0 n i = outBase n + write0 i ∧ out1 n i = outBase n + write1 i ∧
    out0 n i + 8 = out1 n i ∧ 480 ≤ out0 n i ∧ out1 n i + 8 ≤ 576 ∧
    (n = 5 → out1 n i + 8 ≤ 560) ∧ (n ≤ 4 → outBase n = 512) := by
  unfold out0 out1 outBase write0 write1
  split <;> omega

theorem ssa_area {h v : Nat} (bound : v ≤ h) :
    576 ≤ ssa (frame h) v 0 ∧ ssa (frame h) v 0 + 8 = ssa (frame h) v 1 ∧
    ssa (frame h) v 1 + 8 ≤ frame h - 16 ∧
    frame h - 16 + 8 = frame h - 8 ∧ frame h - 8 + 8 = frame h := by
  unfold ssa frame
  omega

theorem frame_separate {n i p h v : Nat} (count : n ≤ 5)
    (result : i < n) (slot : p < 25) (bound : v ≤ h) :
    Apart (arg0 p) 16 (out0 n i) 16 ∧
    Apart (out0 n i) 16 (ssa (frame h) v 0) 16 ∧
    Apart (arg0 p) 16 (ssa (frame h) v 0) 16 ∧
    Apart (ssa (frame h) v 0) 16 (frame h - 16) 16 := by
  unfold Apart arg0 out0 ssa frame
  split <;> omega

theorem slot_separate {n i j : Nat} (different : i ≠ j) :
    Apart (arg0 i) 16 (arg0 j) 16 ∧ Apart (out0 n i) 16 (out0 n j) 16 := by
  unfold Apart arg0 out0
  omega

theorem ssa_separate {h v u : Nat} (bound : v ≤ h) (other : u ≤ h) (neq : v ≠ u) :
    Apart (ssa (frame h) v 0) 16 (ssa (frame h) u 0) 16 := by
  unfold Apart ssa frame
  omega

theorem cfg_preserves_successor (mem data : Nat → UInt8) {b i arm k : Nat}
    (slot : i < 25) (byte : k < 8) :
    patch mem (cfgName b i) 8 data (successor b arm + k) = mem (successor b arm + k) := by
  apply preserved mem data _ byte
  unfold Apart cfgName successor
  omega

theorem output_preserves_consumes (mem data : Nat → UInt8) {i j k : Nat}
    (slot : i < 5) (byte : k < 8) :
    patch mem (outID i) 16 data (consumeID j + k) = mem (consumeID j + k) := by
  apply preserved mem data _ byte
  unfold Apart outID consumeID
  omega

/-- A concrete preservation instance, with no requirement for a second SSA variable. -/
theorem output_preserves_ssa (mem data : Nat → UInt8) {h v n i k : Nat}
    (bound : v ≤ h) (count : n ≤ 5) (slot : i < n) (byte : k < 16) :
    patch mem (out0 n i) 16 data (ssa (frame h) v 0 + k) =
      mem (ssa (frame h) v 0 + k) := by
  apply preserved mem data _ byte
  have ret := return_area count slot
  have s := ssa_area bound
  exact Or.inl (by omega)

/-- Signed disp32 recovers a frame-relative negative byte displacement. -/
theorem displacement {size offset : Nat} (fits : size ≤ 66128) (inside : offset < size) :
    (18446744073709551616 - size + offset) % 4294967296 = 4294967296 - size + offset ∧
    2147483648 ≤ 4294967296 - size + offset ∧
    (size + (18446744073709551616 - size + offset)) % 18446744073709551616 = offset := by
  omega

theorem ssa_rebase {h v word : Nat} (size : h < 4096) (bound : v ≤ h) (w : word < 2) :
    18446744073709551616 - 32 - v*16 + word*8 =
    18446744073709551616 - frame h + ssa (frame h) v word ∧
    ssa (frame h) v word + 8 ≤ frame h - 16 := by
  unfold ssa frame
  omega

example : ¬ argReject 24 1 15 := by decide
example : argReject 25 1 15 := by decide
example : paramReject 16 0 2 2 1 := by decide
example : paramReject 16 1 2 3 1 := by decide
example : argReject 16 1 7 := by decide
example : outReject 5 := by decide
example : out1 5 4 + 8 = 560 := by decide
example : out1 4 3 + 8 = 576 := by decide
example : 576 < 512 + 5 * 16 := by decide

end HiaShared
