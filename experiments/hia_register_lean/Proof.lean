-- Copyright 2026 TrillionniumFoundation
-- SPDX-License-Identifier: Apache-2.0
import Std.Tactic.BVDecide
import RegisterValues
namespace HiaReg


-- Register numbers in assembly order. RCX, RDX, RSI and RDI are
-- deliberately different from their positions in the register language.
def abi (n : BitVec 64) : BitVec 64 :=
  if n = 0 then 0 else if n = 1 then 7 else if n = 2 then 6 else
  if n = 3 then 2 else if n = 4 then 1 else n + 3

theorem mapping (i : BitVec 64) (h : i ≤ 8) :
    4 * i < 64 ∧ hiaReg i = abi i := by
  unfold hiaReg abi
  bv_decide

theorem noAlias (i j : BitVec 64) (hi : i ≤ 8) (hj : j ≤ 8)
    (e : hiaReg i = hiaReg j) : i = j := by
  rw [(mapping i hi).2, (mapping j hj).2] at e
  unfold abi at e
  bv_decide

theorem scratch (i : BitVec 64) (h : i ≤ 8) :
    hiaReg i < 12 ∧ hiaReg i ≠ 3 ∧ hiaReg i ≠ 4 ∧ hiaReg i ≠ 5 := by
  rw [(mapping i h).2]
  unfold abi
  bv_decide

-- Use 0 to represent no REX byte. The decoder uses the actual R and B
-- extension bits and hardware field locations, independently of HIA.
def decodeReg (rex byte : BitVec 64) : BitVec 64 :=
  ((rex &&& 4) <<< 1) ||| ((byte >>> 3) &&& 7)
def decodeRm (rex byte : BitVec 64) : BitVec 64 :=
  ((rex &&& 1) <<< 3) ||| (byte &&& 7)

theorem noMemoryMode (r m : BitVec 64) (hr : r < 16) (hm : m < 16) :
    (hiaMod r m >>> 6) = 3 ∧
    (hiaRex r m = 0 ∨ hiaRex r m = 65 ∨ hiaRex r m = 68 ∨ hiaRex r m = 69) ∧
    (hiaRex r m = 0 ↔ r < 8 ∧ m < 8) := by
  unfold hiaMod hiaRex
  bv_decide

theorem decodeOperands (r m : BitVec 64) (hr : r < 16) (hm : m < 16) :
    decodeReg (hiaRex r m) (hiaMod r m) = r ∧
    decodeRm (hiaRex r m) (hiaMod r m) = m := by
  unfold decodeReg decodeRm hiaRex hiaMod
  bv_decide

theorem unaryOperands (m : BitVec 64) (hm : m < 16) :
    decodeReg (hiaRex 0 m) (208 ||| (m &&& 7)) = 2 ∧
    decodeRm (hiaRex 0 m) (208 ||| (m &&& 7)) = m ∧
    decodeRm (hiaRex 0 m) (184 ||| (m &&& 7)) = m := by
  unfold decodeReg decodeRm hiaRex
  bv_decide

-- Four little-endian bytes are read back before the next opcode. The
-- actual 8-byte scratch store extends beyond this instruction's span.
def joinLE (a b c d : BitVec 32) : BitVec 32 :=
  a ||| (b <<< 8) ||| (c <<< 16) ||| (d <<< 24)

theorem immediate (x : BitVec 32) :
    joinLE (x &&& 255) ((x >>> 8) &&& 255) ((x >>> 16) &&& 255) (x >>> 24) = x := by
  unfold joinLE
  bv_decide

theorem maximumWrite (pc steps : Nat) (h : steps < 128) (p : pc ≤ 64 + 6 * steps) :
    pc + 1 + 1 + 8 ≤ 4096 ∧ pc + 6 ≤ 64 + 6 * (steps + 1) := by
  omega

-- Widened unsigned addition reads the carry independently of the
-- branch condition used by the original portable saturating function.
def carry (a b : BitVec 32) : Bool :=
  (((a.zeroExtend 33 + b.zeroExtend 33) >>> 32) == (1 : BitVec 33))

theorem carrySpec (a b : BitVec 32) : carry a b = true ↔ a + b < a := by
  have ha := a.isLt
  have hb := b.isLt
  have equ (x : BitVec 33) : x = 1 ↔ x.toNat = 1 := by
    constructor
    · intro h
      rw [h]
      rfl
    · exact fun h => BitVec.eq_of_toNat_eq h
  unfold carry
  rw [beq_iff_eq, equ, BitVec.lt_def]
  simp only [BitVec.toNat_ushiftRight, Nat.shiftRight_eq_div_pow, BitVec.toNat_add,
    BitVec.zeroExtend, BitVec.toNat_setWidth]
  omega

theorem subConditions (a b : BitVec 32) :
    ((a - b = 0) ↔ a = b) ∧
    ((((a.zeroExtend 33 - b.zeroExtend 33) >>> 32) = (1 : BitVec 33)) ↔ a < b) := by
  bv_decide

theorem arithmeticFlags (a b : BitVec 32) :
    ((a < b ∨ a - b = 0) ↔ a ≤ b) ∧
    ((¬ a < b ∧ a - b ≠ 0) ↔ b < a) ∧ ((¬ a < b) ↔ b ≤ a) := by
  bv_decide

-- The values on the left come from the 14 token comparisons in f4.
def opSpec (t : BitVec 64) : BitVec 64 :=
  if t = 0x766f6d then 0x89 else if t = 0x646461 then 1 else
  if t = 0x627573 then 0x29 else if t = 0x6c756d then 0xaf else
  if t = 0x726f78 then 0x31 else if t = 0x706d63 then 0x39 else
  if t = 0x746c63 then 0x42 else if t = 0x656763 then 0x43 else
  if t = 0x716563 then 0x44 else if t = 0x656e63 then 0x45 else
  if t = 0x656c63 then 0x46 else if t = 0x746763 then 0x47 else
  if t = 0x646e61 then 0x21 else if t = 0x726f69 then 9 else 0

theorem opcodeLookup (t : BitVec 64) : hiaOp t = opSpec t := by
  unfold hiaOp opSpec
  bv_decide

-- Decoder for just the two carry alternatives of the observed four
-- instruction leaf. Reject every different register or extra byte.
def executeLeaf (text : List Nat) (a b : BitVec 32) : Option (BitVec 32) :=
  match text with
  | [184,x,y,z,w,1,247,15,cc,199,195] =>
    let old := joinLE (BitVec.ofNat 32 x) (BitVec.ofNat 32 y)
      (BitVec.ofNat 32 z) (BitVec.ofNat 32 w)
    if cc = 67 then some (if carry a b then old else a + b)
    else if cc = 66 then some (if carry a b then a + b else old)
    else none
  | _ => none

-- Portable v2 source compares the wrapped sum with its first input.
def sourceLeaf (a b : BitVec 32) : BitVec 32 :=
  if a + b < a then 0xffffffff else a + b

theorem saturation (a b : BitVec 32) :
    executeLeaf observed a b = some (sourceLeaf a b) := by
  change some (if carry a b then (0xffffffff : BitVec 32) else a + b) = _
  unfold sourceLeaf
  simp only [carrySpec]

theorem unsignedClamp (a b : BitVec 32) :
    sourceLeaf a b =
      (if a.zeroExtend 33 + b.zeroExtend 33 > (0xffffffff : BitVec 33)
       then 0xffffffff else (a.zeroExtend 33 + b.zeroExtend 33).truncate 32) := by
  have ha := a.isLt
  have hb := b.isLt
  have max32 : (0xffffffff : BitVec 33).toNat = 4294967295 := by decide
  unfold sourceLeaf
  split <;> split
  · rfl
  · rename_i h1 h2
    simp only [GT.gt, BitVec.lt_def, BitVec.toNat_add, BitVec.zeroExtend,
      BitVec.toNat_setWidth, max32] at h1 h2
    omega
  · rename_i h1 h2
    simp only [GT.gt, BitVec.lt_def, BitVec.toNat_add, BitVec.zeroExtend,
      BitVec.toNat_setWidth, max32] at h1 h2
    omega
  · apply BitVec.eq_of_toNat_eq
    simp only [BitVec.toNat_add, BitVec.zeroExtend, BitVec.truncate, BitVec.toNat_setWidth]
    omega

theorem wrongCarry :
    executeLeaf [184,255,255,255,255,1,247,15,66,199,195] 3 5 ≠
    some (sourceLeaf 3 5) := by
  decide

end HiaReg
