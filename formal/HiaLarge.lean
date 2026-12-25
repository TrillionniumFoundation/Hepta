/- Arithmetic obligations for the explicit large buffer entry. Stack costs
   describe private calls only. Instruction decoding, the loader, external
   libraries, the operating system and the compiler are outside this model. -/
namespace HiaLarge

theorem records (f : Fin 192) (b : Fin 2432) (v : Fin 2048)
    (edge : Fin 16000) (j : Fin 192) :
    4096 + f.val * 320 + 320 ≤ 65536 ∧
    65536 + b.val * 144 + 144 ≤ 415744 ∧
    415744 + v.val * 16 + 16 ≤ 448512 ∧ 448512 + 1024 = 449536 ∧
    449536 + edge.val * 24 + 24 ≤ 833536 ∧
    833536 + f.val * 192 + j.val < 870400 ∧
    870400 + f.val * 8 + 8 ≤ 871936 ∧
    871936 + b.val < 874368 ∧ 874368 ≤ 875776 := by
  omega

def slot (field : Fin 6) (i : Fin 16) := 32 + field.val * 16 + i.val

theorem block_data (a c : Fin 6) (i j : Fin 16) :
    32 ≤ slot a i ∧ slot a i < 128 ∧ 128 + 2 * 8 = 144 ∧
    (slot a i = slot c j → a = c ∧ i = j) := by
  unfold slot
  refine ⟨by omega, by omega, by decide, ?_⟩
  intro h
  constructor <;> apply Fin.ext <;> omega

theorem reach_relocations (ops f b : Nat) (ho : ops ≤ 10240)
    (hf : f ≤ 192) (hb : b ≤ 2432) :
    f + ops + 2*b + f + 2 ≤ 16000 := by
  omega

def frame (highest : Fin 2048) : Nat := (highest.val + 2) * 16 + 608
def cost (highest : Fin 2048) : Nat := frame highest + 16

theorem private_slots (highest v : Fin 2048) (hv : v.val ≤ highest.val)
    (arg : Fin 16) :
    -- The first 16 bytes below rbp store the result pointer and budget.
    16 ≤ 32 + v.val*16 - 16 ∧ 32 + v.val*16 + 608 ≤ frame highest ∧
    arg.val*16+16 ≤ 512 ∧ 512+16 ≤ 608 ∧
    656 ≤ cost highest ∧ cost highest ≤ 33408 ∧ cost highest % 16 = 0 := by
  unfold cost frame
  omega

def enter (available : Nat) (highest : Fin 2048) : Option Nat :=
  if cost highest ≤ available then some (available - cost highest) else none

def walk : Nat → List (Fin 2048) → Option Nat
  | n, [] => some n
  | n, h :: rest => (enter n h).bind fun remaining => walk remaining rest

theorem exact_accounting (n remaining : Nat) (calls : List (Fin 2048)) :
    walk n calls = some remaining ↔ (calls.map cost).sum + remaining = n := by
  induction calls generalizing n with
  | nil => simp [walk, eq_comm]
  | cons h t ih =>
    by_cases ok : cost h ≤ n
    · simp only [walk, enter, if_pos ok, Option.bind_some, List.map_cons, List.sum_cons]
      change walk (n - cost h) t = some remaining ↔ _
      rw [ih]
      omega
    · simp only [walk, enter, if_neg ok, Option.bind_none, List.map_cons, List.sum_cons]
      simp
      omega

theorem budget (remaining : Nat) (calls : List (Fin 2048))
    (ok : walk 4194304 calls = some remaining) :
    (calls.map cost).sum ≤ 4194304 ∧ remaining < 2^32 ∧
    -- Includes outer caller's return address, saved rbp, 64-byte wrapper,
    -- and one failing CALL plus saved rbp before any further reservation.
    (calls.map cost).sum + 80 + 16 ≤ 4194400 := by
  have h := (exact_accounting _ _ _).mp ok
  omega

theorem siblings (n a b : Nat) (p q : List (Fin 2048))
    (left : walk n p = some a) (right : walk n q = some b) :
    max (p.map cost).sum (q.map cost).sum ≤ n := by
  have hp := (exact_accounting _ _ _).mp left
  have hq := (exact_accounting _ _ _).mp right
  omega

end HiaLarge
