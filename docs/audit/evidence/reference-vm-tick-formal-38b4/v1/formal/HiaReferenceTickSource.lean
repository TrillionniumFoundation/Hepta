import HiaReferenceTickContract

namespace HiaReferenceTick
open HiaF127Machine

def actualUintGuard (v0 : View) (v1 : Nat) (v2 : Nat) : Bool :=
  ((decide (v2 = 8)) && ((decide (v1 ≤ (v0.length % modulus))) && (decide ((sub64 (v0.length % modulus) v1) ≥ 8))))

def actualGetGuard (v0 : View) (v1 : Nat) : Bool :=
  ((decide (v1 ≤ (v0.length % modulus))) && (decide ((sub64 (v0.length % modulus) v1) ≥ 8)))

def actualWriteGuard (v0 : View) (v1 : Nat) (v2 : Nat) (v3 : Nat) : Bool :=
  ((decide (v3 = 8)) && ((decide (v1 ≤ (v0.length % modulus))) && (decide ((sub64 (v0.length % modulus) v1) ≥ 8))))

def candidateTickGuard (v0 : View) (v1 : View) : Bool :=
  ((decide ((v1.length % modulus) ≥ 8)) && (decide ((v0.length % modulus) ≥ 16)))

def actualUintFast (v29 : View) (v30 : Nat) : Action Nat := do
  let reference_word_offset : Nat := v30 % modulus
  let v35 ← loadWord v29 reference_word_offset
  pure v35

def actualGetFast (v16 : View) (v17 : Nat) : Action Nat := do
  let reference_word_offset : Nat := v17 % modulus
  let v20 ← loadWord v16 reference_word_offset
  pure v20

def actualWriteFast (v34 : View) (v35 : Nat) (v36 : Nat) : Action Nat := do
  let reference_word_offset : Nat := v35 % modulus
  let _ ← storeWord v34 reference_word_offset v36
  let v43 : Nat := 0
  pure v43

def actualUint (slow : SlowHelpers) (v0 : View) (v1 v2 : Nat) : Action Nat :=
  if actualUintGuard v0 v1 v2 then actualUintFast v0 v1 else slow.uint v0 v1 v2

def actualGet (slow : SlowHelpers) (v0 : View) (v1 : Nat) : Action Nat :=
  if actualGetGuard v0 v1 then actualGetFast v0 v1 else slow.get v0 v1

def actualWrite (slow : SlowHelpers) (v0 : View) (v1 v2 v3 : Nat) : Action Nat :=
  if actualWriteGuard v0 v1 v2 v3 then actualWriteFast v0 v1 v2 else slow.put v0 v1 v2 v3

def actualPut (slow : SlowHelpers) (v0 : View) (v1 : Nat) (v2 : Nat) : Action Nat := do
  let v3 : Nat := 8
  let v4 ← actualWrite slow v0 v1 v2 v3
  pure v4

def originalTick (slow : SlowHelpers) (v0 : View) (v1 : View) : Action Nat := do
  let v2 : Nat := 0
  let v3 ← actualGet slow v1 v2
  let v4 : Nat := 1
  let v5 : Nat := (v3 + v4) % modulus
  let v6 ← actualPut slow v1 v2 v5
  let v7 : Nat := 8
  let v8 ← actualUint slow v0 v7 v7
  let v9 : Bool := decide (v5 > v8)
  let v10 : Nat := if v9 then v2 else v4
  pure v10

def candidateTickFast (v16 : View) (v17 : View) : Action Nat := do
  let v20 : Nat := 0
  let reference_tick_mut_offset : Nat := v20 % modulus
  let v21 ← loadWord v17 reference_tick_mut_offset
  let v22 : Nat := 1
  let v23 : Nat := (v21 + v22) % modulus
  let reference_tick_write_offset : Nat := v20 % modulus
  let _ ← storeWord v17 reference_tick_write_offset v23
  let v25 : Nat := 8
  let reference_tick_read_offset : Nat := v25 % modulus
  let v26 ← loadWord v16 reference_tick_read_offset
  let v27 : Bool := decide (v23 > v26)
  let v28 : Nat := if v27 then v20 else v22
  pure v28

def candidateTickFallback (slow : SlowHelpers) (v18 : View) (v19 : View) : Action Nat := do
  let v29 : Nat := 0
  let v30 ← actualGet slow v19 v29
  let v31 : Nat := 1
  let v32 : Nat := (v30 + v31) % modulus
  let v33 ← actualPut slow v19 v29 v32
  let v34 : Nat := 8
  let v35 ← actualUint slow v18 v34 v34
  let v36 : Bool := decide (v32 > v35)
  let v37 : Nat := if v36 then v29 else v31
  pure v37

def candidateTick (slow : SlowHelpers) (v0 v1 : View) : Action Nat :=
  if candidateTickGuard v0 v1 then candidateTickFast v0 v1 else candidateTickFallback slow v0 v1

end HiaReferenceTick
