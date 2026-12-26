/-!
Bounded MCP direct assembly model. The dispatcher consumes one complete
line at a time. Events stand for already classified requests. A successful
compiler call returns a bounded byte array. These are preconditions of the
model, not claims about a particular decoder or machine-code implementation.
-/
namespace HiaToolsMcp

inductive Session where
  | start | negotiated | ready
  deriving DecidableEq

inductive Event where
  | beginSession | initialized | verify | assemble | compareByte | planByte | affineByte | other
  deriving DecidableEq, BEq

open Session Event

def step : Session → Event → Session
  | start, beginSession => negotiated
  | negotiated, initialized => ready
  | s, _ => s

def active (s : Session) (e : Event) : Bool :=
  decide (s = ready ∧ (e = verify ∨ e = assemble ∨ e = compareByte ∨ e = planByte ∨ e = affineByte))

-- Proof over chronological traces, by induction on the reversed history.
theorem activatedRev (xs : List Event) :
    (xs.reverse.foldl step start ≠ start → beginSession ∈ xs.reverse) ∧
    (xs.reverse.foldl step start = ready →
        ∃ pre post, xs.reverse = pre ++ initialized :: post ∧ beginSession ∈ pre) := by
  induction xs with
  | nil => simp
  | cons e xs ih =>
    rw [List.reverse_cons, List.foldl_append]
    simp only [List.foldl_cons, List.foldl_nil]
    constructor
    · intro h
      by_cases hs : xs.reverse.foldl step start = start
      · rw [hs] at h
        cases e <;> simp_all [step]
      · exact List.mem_append_left _ (ih.1 hs)
    · intro h
      by_cases hs : xs.reverse.foldl step start = ready
      · obtain ⟨p, q, hx, hi⟩ := ih.2 hs
        exact ⟨p, q ++ [e], by simp [hx], hi⟩
      · have init : xs.reverse.foldl step start = negotiated ∧ e = initialized := by
          cases ht : xs.reverse.foldl step start <;> cases e <;> simp_all [step]
        exact ⟨xs.reverse, [], by rw [init.2], ih.1 (by simp [init.1])⟩

def consume (xs : List Event) := xs.foldl step start

theorem compileRequiresHandshake (xs : List Event) (e : Event) (h : active (consume xs) e = true) :
    (e = verify ∨ e = assemble ∨ e = compareByte ∨ e = planByte ∨ e = affineByte) ∧
    ∃ pre post, xs = pre ++ initialized :: post ∧ beginSession ∈ pre := by
  have hs : consume xs = ready ∧ (e = verify ∨ e = assemble ∨ e = compareByte ∨ e = planByte ∨ e = affineByte) := by
    simpa [active] using h
  have trace := (activatedRev xs.reverse).2
  rw [List.reverse_reverse] at trace
  exact ⟨hs.2, trace hs.1⟩

def mib : Nat := 1048576
def state : Nat := 3*mib
def source : Nat := state + 4096
def product : Nat := source + mib
def secondInput : Nat := product + mib
def table : Nat := secondInput + 65536
def saved : Nat := table + 65536
def work : Nat := saved + 4096
def reply : Nat := 2*mib + 8192

theorem memory (nodes wire n : Nat) (hn : nodes ≤ 8192) (hw : wire ≤ 2*mib)
    (hp : n ≤ mib) :
    64 + nodes*72 + wire ≤ state ∧ state + 320 ≤ source ∧
    source + n ≤ product ∧ product + n ≤ secondInput ∧
    secondInput + 65536 ≤ table ∧ table + 65536 ≤ saved ∧ saved + 2656 ≤ work ∧
    2*mib + reply + work + 2*mib + 262144 + 65536 + 2*mib < 2^31 := by
  unfold work saved table secondInput product source state reply
  unfold mib at *
  omega

-- frontBytes includes response id, header includes the hex-opening JSON string,
-- suffix includes final LF. The last literal word can touch seven spare bytes.
theorem render (frontBytes header suffix n : Nat)
    (a : frontBytes ≤ 1024 + 64) (b : header ≤ 256) (c : suffix ≤ 256) (d : n ≤ mib) :
    frontBytes + header + 2*n + suffix + 7 ≤ reply ∧
    (∀ i, i < n → frontBytes + header + 2*i + 1 < frontBytes + header + 2*n) := by
  unfold reply
  unfold mib at *
  constructor
  · omega
  · intro i hi
    omega

def hex (n : Nat) := if n ≤ 9 then n + 48 else n + 87
def nibble (d : Nat) := if d ≤ 57 then d - 48 else d - 87

theorem nibbleRoundtrip (n : Nat) (h : n < 16) : nibble (hex n) = n := by
  unfold nibble hex
  (repeat' split) <;> omega

theorem byteRoundtrip (n : Fin 256) :
    nibble (hex (n.val / 16)) * 16 + nibble (hex (n.val % 16)) = n.val := by
  rw [nibbleRoundtrip _ (by omega), nibbleRoundtrip _ (by omega)]
  omega

end HiaToolsMcp
