-- Copyright 2026 TrillionniumFoundation
-- SPDX-License-Identifier: Apache-2.0
import Std

namespace PlatformBoot

-- Restrict to forward immediate BL. Model offsets relative to the image base.
def opcode : Nat := 0x94000000
def encode (pc dst : Nat) : Nat := opcode + (dst - pc) / 4
def field (w : Nat) : Nat := w % 67108864
def step (pc w : Nat) : Nat × Nat := (pc + 4 * field w, pc + 4)

theorem forward (pc dst : Nat) (lo : pc ≤ dst) (hi : dst < pc + 134217728)
    (align : (dst - pc) % 4 = 0) :
    encode pc dst < 4294967296 ∧ encode pc dst / 67108864 = 37 ∧
    field (encode pc dst) < 33554432 ∧ step pc (encode pc dst) = (dst,pc + 4) := by
  unfold step
  simp only [Prod.mk.injEq, and_true, field, encode, opcode]
  omega

theorem grow (pc dst delta : Nat) (lo : pc ≤ dst)
    (align : (dst - pc) % 4 = 0) (multiple : delta % 4 = 0) :
    encode pc (dst + delta) = encode pc dst + delta / 4 := by
  unfold encode opcode
  omega

theorem relocated (pc dst delta : Nat) (lo : pc ≤ dst) (bound : dst + delta ≤ 3145728)
    (align : (dst - pc) % 4 = 0) (multiple : delta % 4 = 0) :
    step pc (encode pc dst + delta / 4) = (dst + delta,pc + 4) := by
  rw [← grow pc dst delta lo align multiple]
  exact (forward pc (dst + delta) (by omega) (by omega) (by omega)).2.2.2

theorem samePageExtent (diff : Nat) (h : diff ≤ 6940) :
    (3138788 + diff + 65535) / 65536 * 65536 = 3145728 := by
  omega

-- All immediate BL sites in the 864-byte bridge, including calls to its local helpers.
def calls : List (Nat × Nat × Nat) := [
  (8220, 0x940b53c9, 2977600),
  (8288, 0x9400001c, 8400),
  (8372, 0x940b53a3, 2977600),
  (8380, 0x940b9df0, 3053692),
  (8420, 0x9400009f, 9056),
  (8504, 0x94007133, 124420),
  (8512, 0x94021c75, 561940),
  (8544, 0x94000073, 9004),
  (8560, 0x940467ea, 1163544),
  (8572, 0x9400006c, 9004),
  (8580, 0x9400006a, 9004),
  (8600, 0x94063f78, 1646456),
  (8640, 0x940642a9, 1649764),
  (8712, 0x9408b97c, 2295800),
  (8740, 0x94000042, 9004),
  (8780, 0x9409ce75, 2579488),
  (8812, 0x940b0587, 2898056),
  (8864, 0x9409ce60, 2579488),
  (8932, 0x9400000c, 8980),
  (8940, 0x9400000a, 8980),
  (8972, 0x940b055f, 2898056)]

def checked (row : Nat × Nat × Nat) : Bool :=
  let (pc,w,dst) := row
  decide (8192 ≤ pc ∧ pc < 9056 ∧ pc % 4 = 0 ∧ pc ≤ dst ∧ dst ≤ 3138788 ∧
          dst % 4 = 0 ∧ w = encode pc dst ∧ w / 67108864 = 37 ∧
          field w < 33554432 ∧ step pc w = (dst,pc+4))

set_option maxRecDepth 4096 in
theorem imageCalls : calls.length = 21 ∧ calls.all checked = true := by decide

end PlatformBoot
