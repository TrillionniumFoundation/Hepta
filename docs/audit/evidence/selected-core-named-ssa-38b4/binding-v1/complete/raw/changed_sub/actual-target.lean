def selectedProgram : Program := {
  code := [.sub 0 1, .literal (BitVec.ofNat 32 17), .add 2 3, .sub 4 3],
  result := 5
}
