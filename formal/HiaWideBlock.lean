/- Numeric representation facts for the explicit wide CFG profile.
   The six byte arrays share no addresses. The entry/function signature
   has the original limit. Scalar edge staging ends before every result. -/
namespace HiaWideBlock

def offset (field : Fin 6) (slot : Fin 32) : Nat :=
  32 + field.val * 32 + slot.val

theorem block_region (b : Fin 1536) (field : Fin 6) (slot : Fin 32) :
    let base := 45056 + b.val * 320
    base + 32 ≤ base + offset field slot ∧
    base + offset field slot < base + 224 ∧
    base + 224 ≤ base + 288 ∧ base + 320 ≤ 536576 := by
  unfold offset
  omega

theorem disjoint (a b : Fin 6) (i j : Fin 32)
    (same : offset a i = offset b j) : a = b ∧ i = j := by
  unfold offset at same
  constructor <;> apply Fin.ext <;> omega

theorem private_frame (i : Fin 32) (j : Fin 5) :
    16 * i.val + 16 ≤ 512 ∧ 512 ≤ 512 + 16 * j.val ∧
    512 + 16 * j.val + 16 ≤ 608 ∧ 569344 + 8 * i.val + 8 ≤ 570368 := by
  omega

def nameEncoding (n : Nat) : Prop :=
  (n >>> 8) < 256 ∧ ((n &&& 255) ||| ((n >>> 8) <<< 8)) = n

instance (n : Nat) : Decidable (nameEncoding n) := by
  unfold nameEncoding
  infer_instance

set_option maxHeartbeats 5000000 in
set_option maxRecDepth 2048 in
private theorem chunks :
    ∀ hi : Fin 32, ∀ lo : Fin 64, nameEncoding (hi.val * 64 + lo.val) := by decide

theorem name_bytes (i : Fin 2048) : nameEncoding i.val := by
  have split := chunks ⟨i.val / 64, by omega⟩ ⟨i.val % 64, by omega⟩
  change nameEncoding (i.val / 64 * 64 + i.val % 64) at split
  rw [show i.val / 64 * 64 + i.val % 64 = i.val by omega] at split
  exact split

set_option maxHeartbeats 3000000 in
set_option maxRecDepth 2048 in
theorem loan_fields : ∀ root parent : Fin 32,
    let word := root.val ||| (parent.val <<< 5)
    word &&& 31 = root.val ∧ word >>> 5 = parent.val := by decide

#print axioms block_region
#print axioms disjoint
#print axioms private_frame
#print axioms name_bytes
#print axioms loan_fields
end HiaWideBlock
