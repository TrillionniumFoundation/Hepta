/-
Independent resolution checker model. No solver or native implementation is
assumed sound here. The final theorem concerns this exact Boolean checker over
the admitted clause representation. Wire parsing, hashing, native lowering and
the connection to a captured machine query require their separate obligations.
This new development model is not part of the existing seven-model inventory.
-/
namespace HiaResolutionKernel

structure Literal where
  variable : Nat
  negative : Bool
  deriving DecidableEq

abbrev Clause := List Literal
abbrev Formula := List Clause
abbrev Assignment := Nat → Bool

def positive (variable : Nat) : Literal := ⟨variable, false⟩
def negative (variable : Nat) : Literal := ⟨variable, true⟩

def value (assignment : Assignment) (literal : Literal) : Bool :=
  if literal.negative then !(assignment literal.variable) else assignment literal.variable

def TrueClause (assignment : Assignment) (clause : Clause) : Prop :=
  ∃ literal, literal ∈ clause ∧ value assignment literal = true

def Satisfies (assignment : Assignment) (formula : Formula) : Prop :=
  ∀ clause, clause ∈ formula → TrueClause assignment clause

def Entails (formula : Formula) (clause : Clause) : Prop :=
  ∀ assignment, Satisfies assignment formula → TrueClause assignment clause

def member (literal : Literal) : Clause → Bool
  | [] => false
  | head :: tail => decide (literal = head) || member literal tail

theorem member_true (literal : Literal) (clause : Clause) :
    member literal clause = true ↔ literal ∈ clause := by
  induction clause with
  | nil => simp [member]
  | cons head tail ih => simp [member, ih]

def subset : Clause → Clause → Bool
  | [], _ => true
  | head :: tail, other => member head other && subset tail other

theorem subset_sound (left right : Clause) (checked : subset left right = true) :
    ∀ literal, literal ∈ left → literal ∈ right := by
  induction left with
  | nil => simp
  | cons head tail ih =>
    have both : member head right = true ∧ subset tail right = true := by
      simpa [subset] using checked
    intro literal present
    rcases List.mem_cons.mp present with same | later
    · subst literal
      exact (member_true head right).mp both.1
    · exact ih both.2 literal later

def sameClause (left right : Clause) : Bool := subset left right && subset right left

theorem sameClause_sound (left right : Clause) (checked : sameClause left right = true)
    (assignment : Assignment) : TrueClause assignment left ↔ TrueClause assignment right := by
  have both : subset left right = true ∧ subset right left = true := by
    simpa [sameClause] using checked
  constructor
  · rintro ⟨literal, present, trueValue⟩
    exact ⟨literal, subset_sound left right both.1 literal present, trueValue⟩
  · rintro ⟨literal, present, trueValue⟩
    exact ⟨literal, subset_sound right left both.2 literal present, trueValue⟩

def resolve (pivot : Nat) (left right : Clause) : Clause :=
  left.filter (fun literal => decide (literal ≠ positive pivot)) ++
  right.filter (fun literal => decide (literal ≠ negative pivot))

theorem resolution_sound (pivot : Nat) (left right : Clause) (assignment : Assignment)
    (leftTrue : TrueClause assignment left) (rightTrue : TrueClause assignment right) :
    TrueClause assignment (resolve pivot left right) := by
  cases bit : assignment pivot with
  | false =>
    rcases leftTrue with ⟨literal, present, trueValue⟩
    have differs : literal ≠ positive pivot := by
      intro same
      subst literal
      simp [value, positive, bit] at trueValue
    refine ⟨literal, ?_, trueValue⟩
    apply List.mem_append.mpr
    left
    exact List.mem_filter.mpr ⟨present, by simp [differs]⟩
  | true =>
    rcases rightTrue with ⟨literal, present, trueValue⟩
    have differs : literal ≠ negative pivot := by
      intro same
      subst literal
      simp [value, negative, bit] at trueValue
    refine ⟨literal, ?_, trueValue⟩
    apply List.mem_append.mpr
    right
    exact List.mem_filter.mpr ⟨present, by simp [differs]⟩

def lookup : Formula → Nat → Option Clause
  | [], _ => none
  | head :: _, 0 => some head
  | _ :: tail, index + 1 => lookup tail index

theorem lookup_member (database : Formula) (index : Nat) (clause : Clause)
    (found : lookup database index = some clause) : clause ∈ database := by
  induction database generalizing index with
  | nil => simp [lookup] at found
  | cons head tail ih =>
    cases index with
    | zero =>
      have same : head = clause := by simpa [lookup] using found
      simp [same]
    | succ index =>
      apply List.mem_cons_of_mem
      exact ih index (by simpa [lookup] using found)

structure Step where
  left : Nat
  right : Nat
  pivot : Nat
  claim : Clause

def extend (database : Formula) (step : Step) : Option Formula :=
  match lookup database step.left, lookup database step.right with
  | some left, some right =>
    if sameClause step.claim (resolve step.pivot left right) then
      some (database ++ [step.claim])
    else none
  | _, _ => none

def DatabaseSound (initial database : Formula) : Prop :=
  ∀ clause, clause ∈ database → Entails initial clause

theorem extend_sound (initial database next : Formula) (step : Step)
    (sound : DatabaseSound initial database) (checked : extend database step = some next) :
    DatabaseSound initial next := by
  cases leftLookup : lookup database step.left with
  | none => simp [extend, leftLookup] at checked
  | some left =>
    cases rightLookup : lookup database step.right with
    | none => simp [extend, leftLookup, rightLookup] at checked
    | some right =>
      cases same : sameClause step.claim (resolve step.pivot left right) with
      | false => simp [extend, leftLookup, rightLookup, same] at checked
      | true =>
        have nextIs : database ++ [step.claim] = next := by
          simpa [extend, leftLookup, rightLookup, same] using checked
        subst next
        intro clause present
        rcases List.mem_append.mp present with old | added
        · exact sound clause old
        · have isClaim : clause = step.claim := by simpa using added
          subst clause
          intro assignment satisfies
          apply (sameClause_sound step.claim (resolve step.pivot left right) same assignment).mpr
          exact resolution_sound step.pivot left right assignment
            (sound left (lookup_member database step.left left leftLookup) assignment satisfies)
            (sound right (lookup_member database step.right right rightLookup) assignment satisfies)

def run (database : Formula) : List Step → Option Formula
  | [] => some database
  | step :: rest =>
    match extend database step with
    | none => none
    | some next => run next rest

theorem run_sound (initial database final : Formula) (steps : List Step)
    (sound : DatabaseSound initial database) (checked : run database steps = some final) :
    DatabaseSound initial final := by
  induction steps generalizing database with
  | nil =>
    have same : database = final := by simpa [run] using checked
    simpa [same] using sound
  | cons step rest ih =>
    cases nextStep : extend database step with
    | none => simp [run, nextStep] at checked
    | some next =>
      apply ih next (extend_sound initial database next step sound nextStep)
      simpa [run, nextStep] using checked

def check (initial : Formula) (steps : List Step) (finalIndex : Nat) : Bool :=
  match run initial steps with
  | none => false
  | some final =>
    match lookup final finalIndex with
    | none => false
    | some clause => decide (clause = [])

theorem check_sound (initial : Formula) (steps : List Step) (finalIndex : Nat)
    (checked : check initial steps finalIndex = true) :
    ∀ assignment, ¬ Satisfies assignment initial := by
  have initialSound : DatabaseSound initial initial := by
    intro clause present assignment satisfies
    exact satisfies clause present
  cases completed : run initial steps with
  | none => simp [check, completed] at checked
  | some final =>
    cases finalLookup : lookup final finalIndex with
    | none => simp [check, completed, finalLookup] at checked
    | some clause =>
      have empty : clause = [] := by simpa [check, completed, finalLookup] using checked
      intro assignment satisfies
      have trueClause := run_sound initial initial final steps initialSound completed clause
        (lookup_member final finalIndex clause finalLookup) assignment satisfies
      rcases trueClause with ⟨literal, present, _⟩
      simp [empty] at present

#print axioms check_sound

end HiaResolutionKernel
