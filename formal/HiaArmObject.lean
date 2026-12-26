/-!
Bounds for the finite AArch64 object path. The name is retained outside
the packet passed to the lowerer. The proof assumes the Core admission
and the returned sizes. It does not model OS loading or execution.
-/
namespace HiaArmObject

def packet (p n : Nat) := 192 + (p+n)*432
def objectInput (s t : Nat) := 64 + s + t

theorem scratch (bytes nodes : Nat) (small : bytes ≤ 262144) (bound : nodes ≤ 4096) :
    64 + nodes*56 + bytes ≤ 1048576 ∧ 2*4096*8 ≤ 65536 ∧
    128 + 65*48 ≤ 65536 := by omega

theorem admissionSpace (nodes slots : Nat) (n : nodes ≤ 4096) (s : slots ≤ 16384) :
    128 + slots * 24 + 4096 * 40 + nodes * 120 ≤ 2 * 1048576 := by omega

theorem handoff (p n s t : Nat) (params : p ≤ 6) (ops : n ≤ 64)
    (lo : 0 < s) (hi : s ≤ 128) (head : 4 ≤ t) (tail : t ≤ 2464) :
    192 ≤ packet p n ∧ packet p n ≤ 30432 ∧
    30440 + s ≤ 65536 ∧ 16+t ≤ 2480 ∧
    69 ≤ objectInput s t ∧ objectInput s t ≤ 2656 ∧ objectInput s t ≤ 4096 := by
  unfold packet objectInput
  omega

theorem record (p n i j : Nat) (current : i < p+n) (inside : j < 432) :
    192 ≤ 192 + i*432 + j ∧ 192 + i*432 + j < packet p n := by
  unfold packet
  omega

theorem symbolAndText (s t : Nat) (i : Fin s) (j : Fin t) :
    64 + i.val < 64+s+j.val ∧ 64+s+j.val < objectInput s t := by
  unfold objectInput
  omega

def pad8 (x : Nat) := ((x + 7) / 8) * 8

-- Container lengths include the symbol and all string/section tables.
def elf (s t : Nat) := pad8 (pad8 (64 + t) + 96 + s + 5 + 60) + 448
def macho (s t : Nat) := pad8 (320 + t) + 16 + s + 3

theorem objectSize (s t : Nat) (name : s ≤ 128) (code : t ≤ 2464) :
    64 ≤ elf s t ∧ elf s t ≤ 4096 ∧ 64 ≤ macho s t ∧ macho s t ≤ 4096 ∧
    8 + elf s t ≤ 4104 ∧ 8 + macho s t ≤ 4104 := by
  unfold elf macho pad8
  omega

end HiaArmObject
