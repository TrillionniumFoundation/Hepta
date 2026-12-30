-- Copyright 2026 TrillionniumFoundation
-- SPDX-License-Identifier: Apache-2.0
import Calls

namespace RoundHost
open PlatformBoot

-- One-step specification of the paired byte loads and mismatch branch.
def gate : List UInt8 → List UInt8 → Bool
  | [], [] => true
  | a::as, b::bs => decide (a = b) && gate as bs
  | _, _ => false

theorem exactGate (left right : List UInt8) : gate left right = true ↔ left = right := by
  induction left generalizing right with
  | nil => cases right <;> simp [gate]
  | cons a as ih => cases right <;> simp [gate, ih]

-- A successful bounded length check leaves both post-indexed byte reads in range.
theorem loadBounds (header size i : Nat)
    (bounded : header + size ≤ 1048576) (live : i < size) :
    header + i < 1048576 ∧ 0x1640000 + i < 0x1740000 ∧
    size - (i + 1) < size - i ∧ (size - (i + 1) = 0 ↔ i+1 = size) := by
  omega

-- At the input limit, JSON node records, key slots, stack and guard words fit.
theorem resources (n : Nat) (bound : n ≤ 1048576) :
    64 + ((n+1)/2+1)*56 + n ≤ 0x2000000 ∧
    (n/4+1)*2 ≤ 1048576 ∧ 1048576*8 ≤ 0x2000000 ∧
    128+(128+1)*48 ≤ 0x2000000 ∧ 48+16 ≤ 0x2000000 := by
  omega

-- Loader-declared zero-fill relative ranges. x28 is moved past input.
def maker : List (Nat × Nat) := (0,0x800001) ::
  [(0x410000,0x400000),(0x820000,0x400000),(0x1640000,0x100000),
   (0x1750000,0x100000),(0x1c70000,0x2000000),(0x3c80000,0x1000000),
   (0x4d00000,0x400000),(0x5100000,0x800000),(0x5900000,0x800000),
   (0x6200000,0x2000000),(0x8200000,0x2000000)].map
    (fun a => (a.1 + 0x810000,a.2))

def fits (n : Nat) (regions : List (Nat × Nat)) : Prop :=
  regions.Pairwise (fun a b => a.1 + a.2 ≤ b.1) ∧
  ∀ area ∈ regions, area.1 % 16 = 0 ∧ area.1 + area.2 ≤ n


theorem layout : fits (172 * 1048576) maker := by
  simp [fits,maker]

def rows : List (Nat × Nat × Nat) := [
  (16436, 0x940eefe3, 3932096),
  (16528, 0x94000019, 16628),
  (16560, 0x940eefc7, 3932108),
  (16764, 0x940ba5be, 3070068),
  (16892, 0x940ba59e, 3070068),
  (16940, 0x9408ba37, 2304776),
  (16992, 0x940000f6, 17976),
  (17004, 0x940000ed, 17952),
  (17052, 0x94000033, 17256),
  (17140, 0x940ba560, 3070068),
  (17148, 0x940d01ae, 3426740),
  (17172, 0x9408b9fd, 2304776),
  (17288, 0x940b0604, 2907032),
  (17304, 0x940000b6, 18032),
  (17392, 0x94007149, 133396),
  (17400, 0x94021c8b, 570916),
  (17436, 0x94000087, 17976),
  (17452, 0x940467ff, 1172520),
  (17464, 0x94000080, 17976),
  (17472, 0x9400007e, 17976),
  (17496, 0x94063f8c, 1655432),
  (17548, 0x940642ba, 1658740),
  (17628, 0x9408b98b, 2304776),
  (17660, 0x9400004f, 17976),
  (17704, 0x9409ce82, 2588464),
  (17740, 0x940b0593, 2907032),
  (17800, 0x9409ce6a, 2588464),
  (17880, 0x94000012, 17952),
  (17888, 0x94000010, 17952),
  (17944, 0x940b0560, 2907032)]

def callOK (row : Nat × Nat × Nat) : Bool :=
  let (pc,w,dst) := row
  decide (16384 ≤ pc ∧ pc % 4 = 0 ∧ dst % 4 = 0 ∧ pc < dst ∧ dst < 0x3c0000 ∧
          w = encode pc dst ∧ w / 67108864 = 37 ∧
          field w < 33554432 ∧ step pc w = (dst,pc+4))

set_option maxRecDepth 16384 in
theorem table : rows.length = 30 ∧ rows.all callOK = true := by decide

end RoundHost
