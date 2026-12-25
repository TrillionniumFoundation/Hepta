/- A local refinement rule for deleting unused scalar block arguments.

The model has named input positions, deterministic block transitions and
an arbitrary world. The block sees exactly the read list. Events may include
memory effects, calls or traps. The theorem preserves every finite prefix
including loop repetitions. It assumes the same block implementation and
read order on both sides. It does not formalize the JSON decoder, x86-64,
or the connection of a particular external checker to these hypotheses. -/
namespace HiaBlockProjection

abbrev Frame (V : Type) := Nat → V

def project {V : Type} (zero : V) (keep : Nat → Bool) (env : Frame V) : Frame V :=
  fun i => if keep i then env i else zero

theorem kept_reads {V : Type} (zero : V) (keep : Nat → Bool) (env : Frame V)
    (positions : List Nat) (ok : ∀ i ∈ positions, keep i = true) :
    positions.map (project zero keep env) = positions.map env := by
  induction positions with
  | nil => rfl
  | cons i tail ih =>
    have head : keep i = true := ok i (by simp)
    have rest : ∀ j ∈ tail, keep j = true := by
      intro j hj
      exact ok j (by simp [hj])
    rw [List.map_cons, List.map_cons, ih rest]
    simp [project, head]

/-- Parallel substitution reads the predecessor frame before defining
    the destination. Repeated actual arguments and permutations are legal. -/
def transfer {V : Type} (bind : Nat → Nat) (env : Frame V) : Frame V :=
  fun i => env (bind i)

theorem transfer_project {V : Type} (zero : V) (keepFrom keepTo : Nat → Bool)
    (bind : Nat → Nat) (env : Frame V)
    (needed : ∀ i, keepTo i = true → keepFrom (bind i) = true) :
    project zero keepTo (transfer bind (project zero keepFrom env)) =
      project zero keepTo (transfer bind env) := by
  funext i
  cases h : keepTo i with
  | false => simp [project, h]
  | true => simp [project, h, transfer, needed i h]

inductive Move (V S E O : Type) where
  | finish (world : S) (event : E) (result : O)
  | jump (pc : Nat) (args : Frame V) (world : S) (event : E)

structure Program (V S E O : Type) where
  reads : Nat → List Nat
  execute : Nat → List V → S → Move V S E O

variable {V S E O : Type}

def run (p : Program V S E O) (place : Nat → Frame V → Frame V) :
    Nat → Nat → Frame V → S → List E × S × Option O
  | 0, _, _, s => ([], s, none)
  | n+1, pc, env, s =>
    match p.execute pc ((p.reads pc).map (place pc env)) s with
    | .finish s' e o => ([e], s', some o)
    | .jump pc' args s' e =>
      let tail := run p place n pc' args s'
      (e :: tail.1, tail.2)

theorem preserved_prefix (p : Program V S E O) (zero : V) (keep : Nat → Nat → Bool)
    (reads_kept : ∀ pc, ∀ i ∈ p.reads pc, keep pc i = true)
    (fuel pc : Nat) (env : Frame V) (s : S) :
    run p (fun b => project zero (keep b)) fuel pc env s =
    run p (fun _ f => f) fuel pc env s := by
  induction fuel generalizing pc env s with
  | zero => rfl
  | succ n ih =>
    rw [run, run, kept_reads zero (keep pc) env (p.reads pc) (reads_kept pc)]
    cases p.execute pc ((p.reads pc).map env) s with
    | finish _ _ _ => rfl
    | jump pc' args s' _ => simp only [ih pc' args s']

/- Numeric facts for the experimental five-result layout. These bounds
   constrain the layout constants, independently of semantic preservation. -/
theorem five_slots :
    ∀ i : Fin 5, 192 + i.val * 8 + 8 ≤ 240 ∧ 272 + i.val * 8 + 8 ≤ 320 ∧
      1040576 + i.val * 16 + 16 ≤ 1040656 ∧ 1040656 + i.val * 8 + 8 ≤ 1048568 ∧
      512 + i.val * 16 + 16 ≤ 608 := by decide

theorem distinct_results :
    ∀ i j : Fin 5, i.val < j.val →
      512 + i.val * 16 + 16 ≤ 512 + j.val * 16 := by decide

#print axioms kept_reads
#print axioms transfer_project
#print axioms preserved_prefix
#print axioms five_slots
#print axioms distinct_results

end HiaBlockProjection
