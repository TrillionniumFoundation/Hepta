import HiaF127LittleEndian

namespace HiaEmitterPrimitives
open HiaInitializationPrefix HiaPrivateHeaderWord32 HiaF127Machine HiaF127LittleEndian
set_option maxRecDepth 8192
set_option maxHeartbeats 200000

/- Explicit x86-64 buffer semantics for the four complete source functions.
Unsigned input words must be canonical when interpreting this model as HIA.
This models successful sequential operations; failed writes are not transactional.
The parser/extractor, compiler and actual ISA relation remain separate boundaries.
-/
def checkedStore (memory : Memory) (length address : Nat) (value : Byte) : Option Memory :=
  if address < length then some (HiaInitializationPrefix.write memory address value) else none

def checkedLoad (memory : Memory) (length address : Nat) : Option Byte :=
  if address < length then memory address else none

def actualPut64 (memory : Memory) (length v1 v2 : Nat) : Option (Memory × Nat) := do
  let v3 : Nat := 255
  let v4 : Nat := v2 &&& v3
  let v5 : Nat := v1 % modulus
  let v6 : Byte := BitVec.ofNat 8 v4
  let memory ← checkedStore memory length v5 v6
  let v7 : Nat := 1
  let v8 : Nat := (v1 + v7) % modulus
  let v9 : Nat := 8
  let v10 : Nat := v2 / 2^v9
  let v11 : Nat := v10 &&& v3
  let v12 : Nat := v8 % modulus
  let v13 : Byte := BitVec.ofNat 8 v11
  let memory ← checkedStore memory length v12 v13
  let v14 : Nat := 2
  let v15 : Nat := (v1 + v14) % modulus
  let v16 : Nat := 16
  let v17 : Nat := v2 / 2^v16
  let v18 : Nat := v17 &&& v3
  let v19 : Nat := v15 % modulus
  let v20 : Byte := BitVec.ofNat 8 v18
  let memory ← checkedStore memory length v19 v20
  let v21 : Nat := 3
  let v22 : Nat := (v1 + v21) % modulus
  let v23 : Nat := 24
  let v24 : Nat := v2 / 2^v23
  let v25 : Nat := v24 &&& v3
  let v26 : Nat := v22 % modulus
  let v27 : Byte := BitVec.ofNat 8 v25
  let memory ← checkedStore memory length v26 v27
  let v28 : Nat := 4
  let v29 : Nat := (v1 + v28) % modulus
  let v30 : Nat := 32
  let v31 : Nat := v2 / 2^v30
  let v32 : Nat := v31 &&& v3
  let v33 : Nat := v29 % modulus
  let v34 : Byte := BitVec.ofNat 8 v32
  let memory ← checkedStore memory length v33 v34
  let v35 : Nat := 5
  let v36 : Nat := (v1 + v35) % modulus
  let v37 : Nat := 40
  let v38 : Nat := v2 / 2^v37
  let v39 : Nat := v38 &&& v3
  let v40 : Nat := v36 % modulus
  let v41 : Byte := BitVec.ofNat 8 v39
  let memory ← checkedStore memory length v40 v41
  let v42 : Nat := 6
  let v43 : Nat := (v1 + v42) % modulus
  let v44 : Nat := 48
  let v45 : Nat := v2 / 2^v44
  let v46 : Nat := v45 &&& v3
  let v47 : Nat := v43 % modulus
  let v48 : Byte := BitVec.ofNat 8 v46
  let memory ← checkedStore memory length v47 v48
  let v49 : Nat := 7
  let v50 : Nat := (v1 + v49) % modulus
  let v51 : Nat := 56
  let v52 : Nat := v2 / 2^v51
  let v53 : Nat := v52 &&& v3
  let v54 : Nat := v50 % modulus
  let v55 : Byte := BitVec.ofNat 8 v53
  let memory ← checkedStore memory length v54 v55
  let v56 : Nat := 0
  pure (memory, v56)

def actualGet64 (memory : Memory) (length v1 : Nat) : Option (Memory × Nat) := do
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
  let v29 : Nat := 4
  let v30 : Nat := (v1 + v29) % modulus
  let v31 : Nat := v30 % modulus
  let v32 ← checkedLoad memory length v31
  let v33 : Nat := v32.toNat
  let v34 : Nat := 32
  let v35 : Nat := (v33 * 2^v34) % modulus
  let v36 : Nat := v28 ||| v35
  let v37 : Nat := 5
  let v38 : Nat := (v1 + v37) % modulus
  let v39 : Nat := v38 % modulus
  let v40 ← checkedLoad memory length v39
  let v41 : Nat := v40.toNat
  let v42 : Nat := 40
  let v43 : Nat := (v41 * 2^v42) % modulus
  let v44 : Nat := v36 ||| v43
  let v45 : Nat := 6
  let v46 : Nat := (v1 + v45) % modulus
  let v47 : Nat := v46 % modulus
  let v48 ← checkedLoad memory length v47
  let v49 : Nat := v48.toNat
  let v50 : Nat := 48
  let v51 : Nat := (v49 * 2^v50) % modulus
  let v52 : Nat := v44 ||| v51
  let v53 : Nat := 7
  let v54 : Nat := (v1 + v53) % modulus
  let v55 : Nat := v54 % modulus
  let v56 ← checkedLoad memory length v55
  let v57 : Nat := v56.toNat
  let v58 : Nat := 56
  let v59 : Nat := (v57 * 2^v58) % modulus
  let v60 : Nat := v52 ||| v59
  pure (memory, v60)

def actualPut32 (memory : Memory) (length v1 v2 : Nat) : Option (Memory × Nat) := do
  let v3 : Nat := 255
  let v4 : Nat := v2 &&& v3
  let v5 : Nat := v1 % modulus
  let v6 : Byte := BitVec.ofNat 8 v4
  let memory ← checkedStore memory length v5 v6
  let v7 : Nat := 1
  let v8 : Nat := (v1 + v7) % modulus
  let v9 : Nat := 8
  let v10 : Nat := v2 / 2^v9
  let v11 : Nat := v10 &&& v3
  let v12 : Nat := v8 % modulus
  let v13 : Byte := BitVec.ofNat 8 v11
  let memory ← checkedStore memory length v12 v13
  let v14 : Nat := 2
  let v15 : Nat := (v1 + v14) % modulus
  let v16 : Nat := 16
  let v17 : Nat := v2 / 2^v16
  let v18 : Nat := v17 &&& v3
  let v19 : Nat := v15 % modulus
  let v20 : Byte := BitVec.ofNat 8 v18
  let memory ← checkedStore memory length v19 v20
  let v21 : Nat := 3
  let v22 : Nat := (v1 + v21) % modulus
  let v23 : Nat := 24
  let v24 : Nat := v2 / 2^v23
  let v25 : Nat := v24 &&& v3
  let v26 : Nat := v22 % modulus
  let v27 : Byte := BitVec.ofNat 8 v25
  let memory ← checkedStore memory length v26 v27
  let v28 : Nat := 0
  pure (memory, v28)

def actualGet32 (memory : Memory) (length v1 : Nat) : Option (Memory × Nat) := do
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

end HiaEmitterPrimitives
