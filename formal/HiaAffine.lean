/-!
An arithmetic model for one explicitly selected x86-64 affine form.
The decoder and the machine's LEA, MOVZX and RET semantics are assumptions.
A byte bias is interpreted as a signed disp8. Writing EAX clears bits 32..63.
-/
namespace HiaAffine

def extendDisp (d : Nat) := if d < 128 then d else 2^64 + d - 256

def run (x s d : Nat) :=
  let address := (x + x*s + extendDisp d) % 2^64
  let eax := address % 2^32
  eax % 256

def allowed (s : Nat) := s = 1 ∨ s = 2 ∨ s = 4 ∨ s = 8

theorem exact (x s d : Nat) (scale : allowed s) (signedByte : d < 256) :
    run x s d = ((x % 256) * (1 + s) + d) % 256 := by
  dsimp only [run, extendDisp]
  unfold allowed at scale
  rcases scale with rfl | rfl | rfl | rfl <;> split <;> omega

-- The four admissible scale-index-base bytes encode RDI twice.
def sib (s : Nat) := if s = 1 then 63 else if s = 2 then 127 else if s = 4 then 191 else 255

theorem decode (s : Nat) (scale : allowed s) :
    sib s % 64 = 63 ∧ sib s < 256 ∧ 2 ^ (sib s / 64) = s := by
  unfold allowed at scale
  rcases scale with rfl | rfl | rfl | rfl <;> decide

-- Once all 256 results agree, the high bits of the original ABI argument
-- cannot affect the full-width result.
theorem table (f : Fin 256 → Fin 256) (s d : Nat) (hs : allowed s) (hd : d < 256)
    (agree : ∀ b, (f b).val = (b.val * (s+1) + d) % 256)
    (x : Fin (2^64)) :
    run x.val s d = (f ⟨x.val % 256, by omega⟩).val := by
  rw [exact _ _ _ hs hd, agree, Nat.add_comm 1 s]

theorem unique (s t b c : Nat) (hs : allowed s) (ht : allowed t)
    (hb : b < 256) (hc : c < 256)
    (agree : ∀ x : Fin 256, run x.val s b = run x.val t c) :
    s = t ∧ b = c := by
  have h0 := agree 0
  have h1 := agree 1
  rw [exact _ _ _ hs hb, exact _ _ _ ht hc] at h0 h1
  change (0 * (1 + s) + b) % 256 = (0 * (1 + t) + c) % 256 at h0
  change (1 * (1 + s) + b) % 256 = (1 * (1 + t) + c) % 256 at h1
  unfold allowed at *
  omega

end HiaAffine
