/-!
A local algebra for complete eight-byte little-endian state words.
"replace" combines the upper four bytes of old with the low four of value.
The buffer owner is exclusive. Reads have no side effects. No claim about
the implementation of buffer operations or the entire compiler is made here.
-/
namespace HiaPrivateWord

def octet (x i : Nat) := (x / 256^i) % 256
def low (x : Nat) := x % 4294967296
def replace (old value : Nat) := old / 4294967296 * 4294967296 + low value
def full (size atPos : Nat) := atPos ≤ size ∧ 8 ≤ size - atPos

theorem guard (size atPos : Nat) :
    full size atPos ↔ atPos + 8 ≤ size := by
  unfold full
  omega

theorem lowBytes (x : Nat) :
    low x = octet x 0 + 256*octet x 1 + 65536*octet x 2 + 16777216*octet x 3 := by
  unfold low octet
  simp only [Nat.pow_zero, Nat.pow_succ]
  omega

theorem readWrite (old value : Nat) :
    low (replace old value) = low value ∧
    replace old value / 4294967296 = old / 4294967296 := by
  unfold replace low
  omega

theorem bytes (old value : Nat) (i : Fin 8) :
    octet (replace old value) i.val = if i.val < 4 then octet value i.val else octet old i.val := by
  have h : i.val = 0 ∨ i.val = 1 ∨ i.val = 2 ∨ i.val = 3 ∨
           i.val = 4 ∨ i.val = 5 ∨ i.val = 6 ∨ i.val = 7 := by omega
  rcases h with h|h|h|h|h|h|h|h <;> rw [h] <;>
    simp [octet, replace, low] <;> omega

theorem closed (old value : Nat) (h : old < 18446744073709551616) :
    replace old value < 18446744073709551616 := by
  unfold replace low
  omega

-- When fewer than eight bytes are available, the existing byte path
-- remains responsible for its original partial writes and first fault.
theorem short (size atPos : Nat) (h : size < atPos + 8) :
    ¬full size atPos := by
  rw [guard]
  omega

theorem privateHeader (size atPos : Nat) (workspace : 1048576 ≤ size)
    (header : atPos ≤ 248) :
    full size atPos ∧ atPos + 8 ≤ 256 := by
  rw [guard]
  omega

theorem nonoverlap (a b : Nat) (h : a ≠ b) :
    8*a + 8 ≤ 8*b ∨ 8*b + 8 ≤ 8*a := by omega

-- One header word starts clear on each pass. A framed low write,
-- including any sequence of such writes, preserves a zero upper half.
theorem clearWrite (old value : Nat) (h : old < 4294967296) :
    replace old value = low value ∧ replace old value < 4294967296 := by
  unfold replace low
  omega

theorem clearReads (values : List Nat) (old : Nat) (h : old < 4294967296) :
    values.foldl replace old = low (values.foldl replace old) := by
  induction values generalizing old with
  | nil =>
    simp only [List.foldl_nil, low]
    omega
  | cons x xs ih =>
    exact ih (replace old x) (clearWrite old x h).2

end HiaPrivateWord
