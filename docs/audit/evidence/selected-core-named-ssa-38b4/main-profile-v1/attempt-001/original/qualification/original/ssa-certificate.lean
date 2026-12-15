def actualSsa : SsaProgram :=
  toSsa HiaNamedSelectedBinding.actualNamedSource

def actualCertificate : Certificate :=
  { inputRegisters := [0, 1],
    rows := [
      ⟨0, [0, 1], 2, .add 0 1⟩,
      ⟨1, [], 3, .literal (BitVec.ofNat 32 17)⟩,
      ⟨2, [2, 3], 4, .add 2 3⟩,
      ⟨3, [4, 3], 5, .sub 4 3⟩
    ],
    resultRegister := 5 }
