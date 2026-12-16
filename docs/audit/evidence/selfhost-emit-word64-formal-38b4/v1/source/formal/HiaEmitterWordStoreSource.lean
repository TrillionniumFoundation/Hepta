import HiaEmitterState

namespace HiaEmitterPrimitives
open HiaInitializationPrefix HiaPrivateHeaderWord32 HiaF127Machine HiaF127LittleEndian
set_option maxRecDepth 8192
set_option maxHeartbeats 200000

/- Bound to 24fecafeee44f6ab6af1826b016d9765e94792fc and parent 352d4edc.
The f38/f39 statements are mechanically extracted in full. The f45 loop and
word-store branch are checked finite source shapes under the opcode contract.
None for unavailable bytes is mathematical; it does not assert runtime
uninitialized-memory detection or failure rollback. -/
def candidateCursorPut32 (memory : Memory) (length v1 v2 : Nat) : Option (Memory × Nat) := do
  let v3 : Nat := v1 % modulus
  let v4 : Byte := BitVec.ofNat 8 v2
  let memory ← checkedStore memory length v3 v4
  let v5 : Nat := 1
  let v6 : Nat := (v1 + v5) % modulus
  let v7 : Nat := 8
  let v8 : Nat := v2 / 2^v7
  let v9 : Nat := v6 % modulus
  let v10 : Byte := BitVec.ofNat 8 v8
  let memory ← checkedStore memory length v9 v10
  let v11 : Nat := 2
  let v12 : Nat := (v1 + v11) % modulus
  let v13 : Nat := 16
  let v14 : Nat := v2 / 2^v13
  let v15 : Nat := v12 % modulus
  let v16 : Byte := BitVec.ofNat 8 v14
  let memory ← checkedStore memory length v15 v16
  let v17 : Nat := 3
  let v18 : Nat := (v1 + v17) % modulus
  let v19 : Nat := 24
  let v20 : Nat := v2 / 2^v19
  let v21 : Nat := v18 % modulus
  let v22 : Byte := BitVec.ofNat 8 v20
  let memory ← checkedStore memory length v21 v22
  let v23 : Nat := 0
  pure (memory, v23)

def candidateCursorGet32 (memory : Memory) (length v1 : Nat) : Option (Memory × Nat) := do
  let v2 : Nat := v1 % modulus
  let v3 ← checkedLoad memory length v2
  let v4 : Nat := v3.toNat
  let v5 : Nat := 1
  let v6 : Nat := (v1 + v5) % modulus
  let v7 : Nat := v6 % modulus
  let v8 ← checkedLoad memory length v7
  let v9 : Nat := v8.toNat
  let v10 : Nat := 8
  let v11 : Nat := (v9 * 2^v10) % modulus
  let v12 : Nat := v4 ||| v11
  let v13 : Nat := 2
  let v14 : Nat := (v1 + v13) % modulus
  let v15 : Nat := v14 % modulus
  let v16 ← checkedLoad memory length v15
  let v17 : Nat := v16.toNat
  let v18 : Nat := 16
  let v19 : Nat := (v17 * 2^v18) % modulus
  let v20 : Nat := v12 ||| v19
  let v21 : Nat := 3
  let v22 : Nat := (v1 + v21) % modulus
  let v23 : Nat := v22 % modulus
  let v24 ← checkedLoad memory length v23
  let v25 : Nat := v24.toNat
  let v26 : Nat := 24
  let v27 : Nat := (v25 * 2^v26) % modulus
  let v28 : Nat := v20 ||| v27
  pure (memory, v28)

def candidateByteLoop (length cursor count : Nat) :
    Nat → Memory → Nat → Nat → Option (Memory × Nat × Nat)
  | 0, _, _, _ => none
  | fuel + 1, memory, word, index =>
    if index < count then do
      let memory' ← checkedStore memory length (((cursor + index) % modulus) % modulus)
        (BitVec.ofNat 8 word)
      candidateByteLoop length cursor count fuel memory' (word / 256) ((index + 1) % modulus)
    else some (memory, word, index)

def candidateWordStore (memory : Memory) (length cursor word : Nat) : Option Memory :=
  let address := cursor % modulus
  if address ≤ length ∧ 8 ≤ length - address then some (store8 memory address word) else none

end HiaEmitterPrimitives
