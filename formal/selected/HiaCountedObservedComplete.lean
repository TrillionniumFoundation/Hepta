import Lean.Elab.Tactic.Omega
import HiaCountedMeteredControl

/- Finite tables complete the observed, defined SSA prefix to a total Env.
   The fallback is explicit: transfer fills an unbound slot with the source
   environment's slot zero. It need not be zero. These lemmas reduce full
   environment obligations to bounded observed prefixes and a shared tail.
   They do not model the Python evaluator or concrete resource identities. -/
namespace HiaCountedObservedComplete
open HiaCountedControlBindings

def table (values : List Nat) (fallback : Nat) : Env :=
  fun name => values.getD name fallback

theorem table_tail {values : List Nat} {fallback name : Nat}
    (bound : values.length ≤ name) : table values fallback name = fallback := by
  simp [table, List.getD, List.getElem?_eq_none bound]

theorem transfer_table (env : Env) (arguments : List Nat) :
    transfer env arguments = table (arguments.map env) (env 0) := by
  funext name
  cases known : arguments[name]? <;>
    simp [transfer, table, List.getD, List.getElem?_map, known]

theorem table_transfer {values : List Nat} {fallback : Nat} {env : Env}
    {arguments : List Nat} (bindings : values = arguments.map env)
    (tail : fallback = env 0) : table values fallback = transfer env arguments := by
  rw [bindings, tail, transfer_table]

theorem table_append_footprint {before after extra outputs : List Nat} {fallback : Nat}
    (observed : after = before ++ extra)
    (slots : outputs = List.range' before.length extra.length) :
    ∀ name, name ∉ outputs → table after fallback name = table before fallback name := by
  rw [observed, slots]
  intro name unchanged
  by_cases inside : name < before.length
  · simp only [table, List.getD, List.getElem?_append_left inside]
  · have afterBound : (before ++ extra).length ≤ name := by
      simp only [List.length_append]
      by_cases enough : before.length + extra.length ≤ name
      · exact enough
      · exfalso
        apply unchanged
        rw [List.mem_range']
        exact ⟨name - before.length, by omega, by omega⟩
    rw [table_tail afterBound, table_tail (by omega)]

theorem table_append_write (before : List Nat) (fallback value : Nat) :
    table (before ++ [value]) fallback = write (table before fallback) before.length value := by
  funext name
  by_cases same : name = before.length
  · subst name
    simp [table, write, List.getD, List.getElem?_concat_length]
  · simp only [write, if_neg same]
    by_cases inside : name < before.length
    · simp only [table, List.getD, List.getElem?_append_left inside]
    · have afterBound : (before ++ [value]).length ≤ name := by
        simp only [List.length_append, List.length_singleton]
        omega
      rw [table_tail afterBound, table_tail (by omega)]

theorem table_observed_write {before after : List Nat} {fallback destination value : Nat}
    (observed : after = before ++ [value]) (slot : destination = before.length) :
    table after fallback = write (table before fallback) destination value := by
  rw [observed, slot]
  exact table_append_write before fallback value

end HiaCountedObservedComplete
