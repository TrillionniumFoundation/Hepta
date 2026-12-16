import HiaPrivateHeaderWord32

/-!
A closed decoder for the ordinary x86-64 integer forms used by the preserved
227-byte f127 body. Unknown/truncated forms are rejected. It is not a complete
x86 decoder. The concrete byte list is copied from the separately pinned
object and linked-image slice; no machine code is executed by these proofs.
-/
set_option maxRecDepth 4096
set_option maxHeartbeats 2000000

namespace HiaF127Decoder

inductive Reg where
  | ax | cx | dx | bx | sp | bp | si | di
  deriving DecidableEq, Repr

inductive Operand where
  | reg (name : Reg)
  | mem (base : Reg) (displacement : Int)
  | imm (value : Nat)
  deriving DecidableEq, Repr

inductive Condition where
  | zero | aboveEqual | belowEqual
  deriving DecidableEq, Repr

inductive Instruction where
  | test32 (register : Reg) (mask : Nat)
  | compare (left right : Operand)
  | move (destination source : Operand)
  | subtract (destination source : Operand)
  | add (destination source : Operand)
  | bitand (destination source : Operand)
  | jump (condition : Condition) (target : Nat)
  | push (register : Reg)
  | leave
  | ret
  | ud2
  deriving DecidableEq, Repr

structure Located where
  offset : Nat
  width : Nat
  instruction : Instruction
  deriving DecidableEq, Repr

def register : Nat → Option Reg
  | 0 => some .ax | 1 => some .cx | 2 => some .dx | 3 => some .bx
  | 4 => some .sp | 5 => some .bp | 6 => some .si | 7 => some .di
  | _ => none

def unsigned : Nat → List Nat → Option (Nat × List Nat)
  | 0, rest => some (0, rest)
  | n + 1, byte :: rest => do
      if byte ≥ 256 then none else do
        let (higher, tail) ← unsigned n rest
        pure (byte + 256 * higher, tail)
  | _, [] => none

def signed (bits value : Nat) : Int :=
  if value < 2 ^ (bits - 1) then Int.ofNat value
  else Int.ofNat value - Int.ofNat (2 ^ bits)

def rmOperand (modrm : Nat) (bytes : List Nat) : Option (Operand × List Nat) := do
  if modrm ≥ 256 then none else do
    let mode := modrm / 64
    let rm := modrm % 8
    let base ← register rm
    if mode = 3 then pure (.reg base, bytes)
    else if mode = 2 then do
      -- SIB forms are accepted separately only for the actual no-displacement probe.
      if rm = 4 then none else do
        let (value, rest) ← unsigned 4 bytes
        pure (.mem base (signed 32 value), rest)
    else if mode = 1 then do
      if rm = 4 then none else do
        let (value, rest) ← unsigned 1 bytes
        pure (.mem base (signed 8 value), rest)
    else if mode = 0 then
      if rm = 5 then none
      else if rm = 4 then
        match bytes with
        | 0x24 :: rest => pure (.mem .sp 0, rest)
        | _ => none
      else pure (.mem base 0, bytes)
    else none

def jumpTarget (offset displacement : Nat) : Option Nat :=
  let target := Int.ofNat (offset + 2) + signed 8 displacement
  if target < 0 then none else some target.toNat

def decodeOne (offset : Nat) : List Nat → Option (Instruction × List Nat)
  | 0x0f :: 0x0b :: rest => some (.ud2, rest)
  | 0xc9 :: rest => some (.leave, rest)
  | 0xc3 :: rest => some (.ret, rest)
  | 0xf7 :: modrm :: rest => do
      if modrm / 64 ≠ 3 ∨ (modrm / 8) % 8 ≠ 0 then none else do
        let destination ← register (modrm % 8)
        let (mask, tail) ← unsigned 4 rest
        pure (.test32 destination mask, tail)
  | 0x48 :: opcode :: rest =>
      if 0xb8 ≤ opcode ∧ opcode ≤ 0xbf then do
        let destination ← register (opcode - 0xb8)
        let (value, tail) ← unsigned 8 rest
        pure (.move (.reg destination) (.imm value), tail)
      else match rest with
        | modrm :: tail => do
          let reg ← register ((modrm / 8) % 8)
          let (rm, afterRM) ← rmOperand modrm tail
          if opcode = 0x8b then pure (.move (.reg reg) rm, afterRM)
          else if opcode = 0x89 then pure (.move rm (.reg reg), afterRM)
          else if opcode = 0x01 then pure (.add rm (.reg reg), afterRM)
          else if opcode = 0x29 then pure (.subtract rm (.reg reg), afterRM)
          else if opcode = 0x21 then pure (.bitand rm (.reg reg), afterRM)
          else if opcode = 0x39 then pure (.compare rm (.reg reg), afterRM)
          else if opcode = 0x81 ∨ opcode = 0x83 then do
            let (value, afterImm) ← unsigned (if opcode = 0x81 then 4 else 1) afterRM
            -- This closed profile accepts the nonnegative sign-extended immediates.
            if value ≥ (if opcode = 0x81 then 2^31 else 2^7) then none else
            if (modrm / 8) % 8 = 5 then pure (.subtract rm (.imm value), afterImm)
            else if (modrm / 8) % 8 = 7 then pure (.compare rm (.imm value), afterImm)
            else none
          else none
        | [] => none
  | opcode :: rest =>
      if 0x50 ≤ opcode ∧ opcode ≤ 0x57 then do
        let name ← register (opcode - 0x50)
        pure (.push name, rest)
      else match rest with
        | displacement :: tail => do
          let target ← jumpTarget offset displacement
          if opcode = 0x74 then pure (.jump .zero target, tail)
          else if opcode = 0x73 then pure (.jump .aboveEqual target, tail)
          else if opcode = 0x76 then pure (.jump .belowEqual target, tail)
          else none
        | [] => none
  | [] => none

def decodeAll : Nat → Nat → List Nat → Option (List Located)
  | _, _, [] => some []
  | 0, _, _ :: _ => none
  | fuel + 1, offset, bytes => do
      let (instruction, tail) ← decodeOne offset bytes
      let width := bytes.length - tail.length
      if width = 0 then none else do
        let rest ← decodeAll fuel (offset + width) tail
        pure ({offset, width, instruction} :: rest)

def decode (bytes : List Nat) : Option (List Located) :=
  if bytes.all (fun byte => byte < 256) then decodeAll bytes.length 0 bytes else none

-- Populated only by exact byte extraction from the preserved linked/object pair.
def actualBytes : List Nat := [
  0xf7, 0xc2, 0xff, 0x01, 0x00, 0x00, 0x74, 0x09, 0x48, 0x81, 0xfa, 0x01, 0x00, 0x06, 0x00, 0x73,
  0x02, 0x0f, 0x0b, 0x48, 0x81, 0xea, 0x01, 0x00, 0x06, 0x00, 0x55, 0x48, 0x89, 0xe5, 0x48, 0x81,
  0xec, 0xf0, 0x02, 0x00, 0x00, 0x48, 0x8b, 0x04, 0x24, 0x48, 0x89, 0x95, 0xf0, 0xff, 0xff, 0xff,
  0x48, 0x89, 0xb5, 0xf8, 0xff, 0xff, 0xff, 0x48, 0x8b, 0x87, 0x00, 0x00, 0x00, 0x00, 0x48, 0x89,
  0x85, 0xe0, 0xff, 0xff, 0xff, 0x48, 0x8b, 0x87, 0x08, 0x00, 0x00, 0x00, 0x48, 0x89, 0x85, 0xe8,
  0xff, 0xff, 0xff, 0x48, 0x8b, 0x87, 0x10, 0x00, 0x00, 0x00, 0x48, 0x89, 0x85, 0xd0, 0xff, 0xff,
  0xff, 0x48, 0x8b, 0x85, 0xd0, 0xff, 0xff, 0xff, 0x48, 0x89, 0x85, 0xc0, 0xff, 0xff, 0xff, 0x48,
  0x8b, 0x8d, 0xc0, 0xff, 0xff, 0xff, 0x48, 0x8b, 0x95, 0xe8, 0xff, 0xff, 0xff, 0x48, 0x39, 0xd1,
  0x76, 0x02, 0x0f, 0x0b, 0x48, 0x29, 0xca, 0x48, 0x83, 0xfa, 0x08, 0x73, 0x02, 0x0f, 0x0b, 0x48,
  0x8b, 0x85, 0xe0, 0xff, 0xff, 0xff, 0x48, 0x01, 0xc8, 0x48, 0x8b, 0x00, 0x48, 0x89, 0x85, 0xb0,
  0xff, 0xff, 0xff, 0x48, 0xb8, 0xff, 0xff, 0xff, 0xff, 0x00, 0x00, 0x00, 0x00, 0x48, 0x89, 0x85,
  0xa0, 0xff, 0xff, 0xff, 0x48, 0x8b, 0x85, 0xb0, 0xff, 0xff, 0xff, 0x48, 0x8b, 0x8d, 0xa0, 0xff,
  0xff, 0xff, 0x48, 0x21, 0xc8, 0x48, 0x89, 0x85, 0x90, 0xff, 0xff, 0xff, 0x48, 0x8b, 0x85, 0x90,
  0xff, 0xff, 0xff, 0x48, 0x8b, 0xb5, 0xf8, 0xff, 0xff, 0xff, 0x48, 0x89, 0x86, 0x00, 0x00, 0x00,
  0x00, 0xc9, 0xc3
]

open Operand Instruction Condition Reg

def program : List Located := [
  ⟨0x00, 6, test32 dx 0x1ff⟩,
  ⟨0x06, 2, jump zero 0x11⟩,
  ⟨0x08, 7, compare (reg dx) (imm 0x60001)⟩,
  ⟨0x0f, 2, jump aboveEqual 0x13⟩,
  ⟨0x11, 2, ud2⟩,
  ⟨0x13, 7, subtract (reg dx) (imm 0x60001)⟩,
  ⟨0x1a, 1, push bp⟩,
  ⟨0x1b, 3, move (reg bp) (reg sp)⟩,
  ⟨0x1e, 7, subtract (reg sp) (imm 0x2f0)⟩,
  ⟨0x25, 4, move (reg ax) (mem sp 0)⟩,
  ⟨0x29, 7, move (mem bp (-16)) (reg dx)⟩,
  ⟨0x30, 7, move (mem bp (-8)) (reg si)⟩,
  ⟨0x37, 7, move (reg ax) (mem di 0)⟩,
  ⟨0x3e, 7, move (mem bp (-32)) (reg ax)⟩,
  ⟨0x45, 7, move (reg ax) (mem di 8)⟩,
  ⟨0x4c, 7, move (mem bp (-24)) (reg ax)⟩,
  ⟨0x53, 7, move (reg ax) (mem di 16)⟩,
  ⟨0x5a, 7, move (mem bp (-48)) (reg ax)⟩,
  ⟨0x61, 7, move (reg ax) (mem bp (-48))⟩,
  ⟨0x68, 7, move (mem bp (-64)) (reg ax)⟩,
  ⟨0x6f, 7, move (reg cx) (mem bp (-64))⟩,
  ⟨0x76, 7, move (reg dx) (mem bp (-24))⟩,
  ⟨0x7d, 3, compare (reg cx) (reg dx)⟩,
  ⟨0x80, 2, jump belowEqual 0x84⟩,
  ⟨0x82, 2, ud2⟩,
  ⟨0x84, 3, subtract (reg dx) (reg cx)⟩,
  ⟨0x87, 4, compare (reg dx) (imm 8)⟩,
  ⟨0x8b, 2, jump aboveEqual 0x8f⟩,
  ⟨0x8d, 2, ud2⟩,
  ⟨0x8f, 7, move (reg ax) (mem bp (-32))⟩,
  ⟨0x96, 3, add (reg ax) (reg cx)⟩,
  ⟨0x99, 3, move (reg ax) (mem ax 0)⟩,
  ⟨0x9c, 7, move (mem bp (-80)) (reg ax)⟩,
  ⟨0xa3, 10, move (reg ax) (imm 0xffffffff)⟩,
  ⟨0xad, 7, move (mem bp (-96)) (reg ax)⟩,
  ⟨0xb4, 7, move (reg ax) (mem bp (-80))⟩,
  ⟨0xbb, 7, move (reg cx) (mem bp (-96))⟩,
  ⟨0xc2, 3, bitand (reg ax) (reg cx)⟩,
  ⟨0xc5, 7, move (mem bp (-112)) (reg ax)⟩,
  ⟨0xcc, 7, move (reg ax) (mem bp (-112))⟩,
  ⟨0xd3, 7, move (reg si) (mem bp (-8))⟩,
  ⟨0xda, 7, move (mem si 0) (reg ax)⟩,
  ⟨0xe1, 1, leave⟩,
  ⟨0xe2, 1, ret⟩
]

theorem exact_decode : decode actualBytes = some program := by decide
theorem exact_extent : actualBytes.length = 227 := by decide
theorem exact_instruction_count : program.length = 44 := by decide
theorem reject_truncated_load : decode [0x48, 0x8b, 0x85, 0xff] = none := by decide
theorem reject_unknown_form : decode [0xff] = none := by decide
theorem reject_non_byte : decode [256] = none := by decide

#print axioms exact_decode
#print axioms exact_extent
#print axioms exact_instruction_count
#print axioms reject_truncated_load
#print axioms reject_unknown_form
#print axioms reject_non_byte
end HiaF127Decoder
