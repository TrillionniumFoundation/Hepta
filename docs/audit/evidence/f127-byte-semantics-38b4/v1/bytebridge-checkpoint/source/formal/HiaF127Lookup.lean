import HiaF127Machine
namespace HiaF127Lookup
open HiaF127Decoder
open Operand Instruction Condition Reg

@[simp] theorem at_00 : program.find? (fun located => located.offset = 0x00) =
    some ⟨0x00, 6, test32 dx 0x1ff⟩ := by decide

@[simp] theorem at_06 : program.find? (fun located => located.offset = 0x06) =
    some ⟨0x06, 2, jump zero 0x11⟩ := by decide

@[simp] theorem at_08 : program.find? (fun located => located.offset = 0x08) =
    some ⟨0x08, 7, compare (reg dx) (imm 0x60001)⟩ := by decide

@[simp] theorem at_0f : program.find? (fun located => located.offset = 0x0f) =
    some ⟨0x0f, 2, jump aboveEqual 0x13⟩ := by decide

@[simp] theorem at_11 : program.find? (fun located => located.offset = 0x11) =
    some ⟨0x11, 2, ud2⟩ := by decide

@[simp] theorem at_13 : program.find? (fun located => located.offset = 0x13) =
    some ⟨0x13, 7, subtract (reg dx) (imm 0x60001)⟩ := by decide

@[simp] theorem at_1a : program.find? (fun located => located.offset = 0x1a) =
    some ⟨0x1a, 1, push bp⟩ := by decide

@[simp] theorem at_1b : program.find? (fun located => located.offset = 0x1b) =
    some ⟨0x1b, 3, move (reg bp) (reg sp)⟩ := by decide

@[simp] theorem at_1e : program.find? (fun located => located.offset = 0x1e) =
    some ⟨0x1e, 7, subtract (reg sp) (imm 0x2f0)⟩ := by decide

@[simp] theorem at_25 : program.find? (fun located => located.offset = 0x25) =
    some ⟨0x25, 4, move (reg ax) (mem sp 0)⟩ := by decide

@[simp] theorem at_29 : program.find? (fun located => located.offset = 0x29) =
    some ⟨0x29, 7, move (mem bp (-16)) (reg dx)⟩ := by decide

@[simp] theorem at_30 : program.find? (fun located => located.offset = 0x30) =
    some ⟨0x30, 7, move (mem bp (-8)) (reg si)⟩ := by decide

@[simp] theorem at_37 : program.find? (fun located => located.offset = 0x37) =
    some ⟨0x37, 7, move (reg ax) (mem di 0)⟩ := by decide

@[simp] theorem at_3e : program.find? (fun located => located.offset = 0x3e) =
    some ⟨0x3e, 7, move (mem bp (-32)) (reg ax)⟩ := by decide

@[simp] theorem at_45 : program.find? (fun located => located.offset = 0x45) =
    some ⟨0x45, 7, move (reg ax) (mem di 8)⟩ := by decide

@[simp] theorem at_4c : program.find? (fun located => located.offset = 0x4c) =
    some ⟨0x4c, 7, move (mem bp (-24)) (reg ax)⟩ := by decide

@[simp] theorem at_53 : program.find? (fun located => located.offset = 0x53) =
    some ⟨0x53, 7, move (reg ax) (mem di 16)⟩ := by decide

@[simp] theorem at_5a : program.find? (fun located => located.offset = 0x5a) =
    some ⟨0x5a, 7, move (mem bp (-48)) (reg ax)⟩ := by decide

@[simp] theorem at_61 : program.find? (fun located => located.offset = 0x61) =
    some ⟨0x61, 7, move (reg ax) (mem bp (-48))⟩ := by decide

@[simp] theorem at_68 : program.find? (fun located => located.offset = 0x68) =
    some ⟨0x68, 7, move (mem bp (-64)) (reg ax)⟩ := by decide

@[simp] theorem at_6f : program.find? (fun located => located.offset = 0x6f) =
    some ⟨0x6f, 7, move (reg cx) (mem bp (-64))⟩ := by decide

@[simp] theorem at_76 : program.find? (fun located => located.offset = 0x76) =
    some ⟨0x76, 7, move (reg dx) (mem bp (-24))⟩ := by decide

@[simp] theorem at_7d : program.find? (fun located => located.offset = 0x7d) =
    some ⟨0x7d, 3, compare (reg cx) (reg dx)⟩ := by decide

@[simp] theorem at_80 : program.find? (fun located => located.offset = 0x80) =
    some ⟨0x80, 2, jump belowEqual 0x84⟩ := by decide

@[simp] theorem at_82 : program.find? (fun located => located.offset = 0x82) =
    some ⟨0x82, 2, ud2⟩ := by decide

@[simp] theorem at_84 : program.find? (fun located => located.offset = 0x84) =
    some ⟨0x84, 3, subtract (reg dx) (reg cx)⟩ := by decide

@[simp] theorem at_87 : program.find? (fun located => located.offset = 0x87) =
    some ⟨0x87, 4, compare (reg dx) (imm 8)⟩ := by decide

@[simp] theorem at_8b : program.find? (fun located => located.offset = 0x8b) =
    some ⟨0x8b, 2, jump aboveEqual 0x8f⟩ := by decide

@[simp] theorem at_8d : program.find? (fun located => located.offset = 0x8d) =
    some ⟨0x8d, 2, ud2⟩ := by decide

@[simp] theorem at_8f : program.find? (fun located => located.offset = 0x8f) =
    some ⟨0x8f, 7, move (reg ax) (mem bp (-32))⟩ := by decide

@[simp] theorem at_96 : program.find? (fun located => located.offset = 0x96) =
    some ⟨0x96, 3, add (reg ax) (reg cx)⟩ := by decide

@[simp] theorem at_99 : program.find? (fun located => located.offset = 0x99) =
    some ⟨0x99, 3, move (reg ax) (mem ax 0)⟩ := by decide

@[simp] theorem at_9c : program.find? (fun located => located.offset = 0x9c) =
    some ⟨0x9c, 7, move (mem bp (-80)) (reg ax)⟩ := by decide

@[simp] theorem at_a3 : program.find? (fun located => located.offset = 0xa3) =
    some ⟨0xa3, 10, move (reg ax) (imm 0xffffffff)⟩ := by decide

@[simp] theorem at_ad : program.find? (fun located => located.offset = 0xad) =
    some ⟨0xad, 7, move (mem bp (-96)) (reg ax)⟩ := by decide

@[simp] theorem at_b4 : program.find? (fun located => located.offset = 0xb4) =
    some ⟨0xb4, 7, move (reg ax) (mem bp (-80))⟩ := by decide

@[simp] theorem at_bb : program.find? (fun located => located.offset = 0xbb) =
    some ⟨0xbb, 7, move (reg cx) (mem bp (-96))⟩ := by decide

@[simp] theorem at_c2 : program.find? (fun located => located.offset = 0xc2) =
    some ⟨0xc2, 3, bitand (reg ax) (reg cx)⟩ := by decide

@[simp] theorem at_c5 : program.find? (fun located => located.offset = 0xc5) =
    some ⟨0xc5, 7, move (mem bp (-112)) (reg ax)⟩ := by decide

@[simp] theorem at_cc : program.find? (fun located => located.offset = 0xcc) =
    some ⟨0xcc, 7, move (reg ax) (mem bp (-112))⟩ := by decide

@[simp] theorem at_d3 : program.find? (fun located => located.offset = 0xd3) =
    some ⟨0xd3, 7, move (reg si) (mem bp (-8))⟩ := by decide

@[simp] theorem at_da : program.find? (fun located => located.offset = 0xda) =
    some ⟨0xda, 7, move (mem si 0) (reg ax)⟩ := by decide

@[simp] theorem at_e1 : program.find? (fun located => located.offset = 0xe1) =
    some ⟨0xe1, 1, leave⟩ := by decide

@[simp] theorem at_e2 : program.find? (fun located => located.offset = 0xe2) =
    some ⟨0xe2, 1, ret⟩ := by decide
#print axioms at_00
#print axioms at_06
#print axioms at_08
#print axioms at_0f
#print axioms at_11
#print axioms at_13
#print axioms at_1a
#print axioms at_1b
#print axioms at_1e
#print axioms at_25
#print axioms at_29
#print axioms at_30
#print axioms at_37
#print axioms at_3e
#print axioms at_45
#print axioms at_4c
#print axioms at_53
#print axioms at_5a
#print axioms at_61
#print axioms at_68
#print axioms at_6f
#print axioms at_76
#print axioms at_7d
#print axioms at_80
#print axioms at_82
#print axioms at_84
#print axioms at_87
#print axioms at_8b
#print axioms at_8d
#print axioms at_8f
#print axioms at_96
#print axioms at_99
#print axioms at_9c
#print axioms at_a3
#print axioms at_ad
#print axioms at_b4
#print axioms at_bb
#print axioms at_c2
#print axioms at_c5
#print axioms at_cc
#print axioms at_d3
#print axioms at_da
#print axioms at_e1
#print axioms at_e2
end HiaF127Lookup
