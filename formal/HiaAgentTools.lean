/-!
The native tools linker builds one file with a fixed prefix and ordered
component bodies. These Nat lemmas describe the checked layout, including
the composed syntax stage. They assume the specified byte spans, ABI and
matching branch sites. No native code correctness is assumed as a result.
-/
namespace HiaAgentTools

def offset (sizes : List Nat) (i : Nat) : Nat := (sizes.take i).sum

theorem advance (sizes : List Nat) (i : Nat) (hi : i < sizes.length) :
    offset sizes (i+1) = offset sizes i + sizes[i] := by
  unfold offset
  induction sizes generalizing i with
  | nil => simp at hi
  | cons a rest ih =>
    cases i with
    | zero => simp
    | succ i =>
      have h : i < rest.length := by simpa using hi
      simp [ih i h, Nat.add_assoc]

theorem monotone (sizes : List Nat) {i j : Nat} (h : i ≤ j) (hj : j ≤ sizes.length) :
    offset sizes i ≤ offset sizes j := by
  induction j with
  | zero => have : i = 0 := by omega
            simp [this]
  | succ j ih =>
    by_cases he : i = j+1
    · simp [he]
    · have hp := ih (by omega) (by omega)
      rw [advance sizes j (by omega)]
      omega

theorem disjoint (sizes : List Nat) {i j : Nat} (h : i < j) (hj : j < sizes.length)
    (w : Nat) :
    w + offset sizes i + sizes[i]'(by omega) ≤ w + offset sizes j := by
  have hi : i < sizes.length := by omega
  have hh := monotone sizes (i := i+1) (j := j) (by omega) (by omega)
  rw [advance sizes i hi] at hh
  omega

theorem last (sizes : List Nat) (i : Nat) (hi : i < sizes.length) :
    offset sizes i + sizes[i] ≤ sizes.sum := by
  have h := monotone sizes (i := i+1) (j := sizes.length) (by omega) (by omega)
  rw [advance sizes i hi] at h
  simpa [offset] using h

theorem call_target (lead site base total : Nat) (hs : site + 4 ≤ lead)
    (hb : base < total) (fit : lead + total ≤ 8388608) :
    let disp := lead - site - 4 + base
    disp < 2147483648 ∧ site + 4 + disp = lead + base ∧ lead + base < lead + total := by
  dsimp
  omega

theorem table (slots index filled : Nat) (h : slots ≤ 64)
    (hi : index < slots) (hf : filled ≤ index * 1048576) :
    24 + index*16 + 8 ≤ 16 + 16*slots ∧ 8*index + 8 ≤ 8*slots ∧
    filled + 1048576 ≤ 67108864 ∧ 67108864 + 1040 < 18446744073709551616 := by
  omega

theorem composed (raw json text : Nat) (hr : raw ≤ 8388608)
    (hj : json ≤ 8388608) (ht : text ≤ 1048576) :
    raw + 1 ≤ 8392704 ∧ 8392704 + text ≤ 25169920 ∧
    25169920 + 67112960 ≤ 92282880 ∧
    92282880 + json ≤ 100671488 ∧
    100671488 + 16777216 ≤ 117448704 := by
  omega

end HiaAgentTools
