/-!
A local model for the explicit u8 machine plan. The result is conditional
on the producer's checked record order, operand reads and last-use analysis.
It concerns value preservation, not a proof about executable bytes.
-/
namespace HiaBytePlan

-- A high-bit 8-bit immediate is sign extended by the instruction. The
-- explicit producer only accepts the encoding when it denotes the full
-- unsigned byte as well as its low 8 bits.
def extend (width n : Nat) := if n < width/2 then n else n + (2^64 - width)

theorem exactImmediate (v : Fin 256) :
    (extend 256 v.val = v.val ↔ v.val ≤ 127) ∧
    extend 4294967296 v.val = v.val := by
  unfold extend
  (repeat' split) <;> omega

-- Register codes supplied by the agent are one-based indices, separate
-- from the physical register numbers used by the HIA leaf producer.
def reg (n : Nat) := if n = 1 then 2 else n + 6

theorem legal (n : Nat) (a : 1 ≤ n) (b : n ≤ 3) :
    reg n = 2 ∨ reg n = 8 ∨ reg n = 9 := by
  unfold reg
  split <;> omega

theorem distinct (a b : Nat) (ha : 1 ≤ a) (hb : 1 ≤ b) :
    reg a = reg b ↔ a = b := by
  unfold reg
  (repeat' split) <;> omega

-- The frame precedes the exported name. The first 392 bytes remain
-- unchanged while the plan fills destination and form words.
theorem layout (n len : Nat) (ops : n ≤ 64) (ok : 1 ≤ len) (lim : len ≤ 128) :
    65 ≤ 64 + n * 64 + len ∧ 64 + n * 64 + len ≤ 4288 ∧
    392 + 64 + n * 64 + len ≤ 4680 ∧
    128 + n < 256 ∧ 256 + n ≤ 320 ∧
    (∀ i, i < n →
      392 ≤ 456 + i * 64 + 8 ∧
      456 + i * 64 + 8 + 8 ≤ 456 + i * 64 + 40 ∧
      456 + i * 64 + 40 + 8 ≤ 456 + (i+1)*64 ∧
      456 + (i+1)*64 ≤ 456 + n * 64) := by
  refine ⟨by omega, by omega, by omega, by omega, by omega, ?_⟩
  intro i hi
  omega

-- Value 0 is the input. Each record i defines one new value.
-- A constant used only as immediate needs no physical value. Its
-- reservation is retained in the inclusive interference condition.
abbrev Byte := Fin 256
abbrev Registers := Nat → Byte

structure Plan where
  atReg : Nat → Nat
  last : Nat → Nat
  embedded : Nat → Bool
  apart : ∀ i j, i < j → j ≤ last i → atReg i ≠ atReg j

def Holds (p : Plan) (v : Nat → Byte) (r : Registers) (step : Nat) :=
  ∀ i, i < step → step ≤ p.last i → p.embedded i = false → r (p.atReg i) = v i

def set (r : Registers) (k : Nat) (x : Byte) : Registers :=
  fun j => if j = k then x else r j

def storeResult (p : Plan) (r : Registers) (step : Nat) (x : Byte) : Registers :=
  if p.embedded step then r else set r (p.atReg step) x

theorem preserves (p : Plan) (v : Nat → Byte) (r : Registers) (j : Nat)
    (prev : Holds p v r j) (x : Byte) (correct : p.embedded j = false → x = v j) :
    Holds p v (storeResult p r j x) (j+1) := by
  intro i old live materialized
  by_cases h : i = j
  · subst i
    simp [storeResult, materialized, set, correct materialized]
  · have lt : i < j := by omega
    have bound : j ≤ p.last i := by omega
    have neq := p.apart i j lt bound
    have saved := prev i lt bound materialized
    unfold storeResult
    split
    · exact saved
    · simp [set, neq, saved]

theorem allSteps (p : Plan) (v : Nat → Byte) (r : Nat → Registers)
    (eval : Nat → Byte)
    (step : ∀ j, r (j+1) = storeResult p (r j) j (eval j))
    (correct : ∀ j, Holds p v (r j) j → p.embedded j = false → eval j = v j)
    (n : Nat) : Holds p v (r n) n := by
  induction n with
  | zero => intro i hi; omega
  | succ n ih =>
    rw [step]
    exact preserves p v (r n) n ih (eval n) (correct n ih)

end HiaBytePlan
