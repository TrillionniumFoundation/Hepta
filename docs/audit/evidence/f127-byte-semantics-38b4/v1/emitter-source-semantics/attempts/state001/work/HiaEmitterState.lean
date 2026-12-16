import HiaEmitterLoop

namespace HiaEmitterPrimitives
open HiaInitializationPrefix HiaPrivateHeaderWord32 HiaF127Machine HiaF127LittleEndian
set_option maxRecDepth 8192
set_option maxHeartbeats 200000

/- Selected valid f70/f71 paths. Output and workspace are distinct logical
buffers. A caller must establish that physical interpretation separately.
Other modes and the slow capacity-failure path are deliberately not modeled.
-/
def selectedEmit64 (output workspace : Memory) (outputLength workspaceLength word : Nat) :
    Option (Memory × Memory × Nat) := do
  let mode ← checkedLoad workspace workspaceLength 48
  if mode.toNat = 0 then pure (output, workspace, 0)
  else
    let current ← actualGet32 workspace workspaceLength 56
    let cursor := current.2
    if mode.toNat = 1 then
      let changed ← actualPut32 current.1 workspaceLength 56 ((cursor + 8) % modulus)
      pure (output, changed.1, 0)
    else if mode.toNat = 2 then
      if cursor ≤ outputLength ∧ 8 ≤ outputLength - cursor then
        let written ← runEmitLoop outputLength cursor 8 9 output word 0
        let changed ← actualPut32 current.1 workspaceLength 56 ((cursor + 8) % modulus)
        pure (written.1, changed.1, 0)
      else none
    else none

def CursorReady (workspace : Memory) (workspaceLength cursor : Nat) : Prop :=
  actualGet32 workspace workspaceLength 56 = some (workspace, cursor)

theorem cursor_ready_after_store4 (workspace : Memory) (workspaceLength cursor : Nat)
    (lengthBound : workspaceLength ≤ modulus) (writeFits : 60 ≤ workspaceLength)
    (cursorBound : cursor < 2^32) :
    CursorReady (store4 workspace 56 cursor) workspaceLength cursor := by
  unfold CursorReady
  rw [actualGet32_after_store4 workspace workspaceLength 56 cursor writeFits lengthBound,
    Nat.mod_eq_of_lt cursorBound]

theorem selected_mode_zero (output workspace : Memory) (outputLength workspaceLength word : Nat)
    (modeFits : 48 < workspaceLength) (modeAt : workspace 48 = some (0 : Byte)) :
    selectedEmit64 output workspace outputLength workspaceLength word = some (output,workspace,0) := by
  simp [selectedEmit64,checkedLoad,modeFits,modeAt]

theorem cursor_increment64_nowrap (cursor : Nat) (fits32 : cursor + 8 < 2^32) :
    (cursor + 8) % modulus = cursor + 8 := by
  apply Nat.mod_eq_of_lt
  simp only [modulus]
  omega

theorem selected_mode_one (output workspace : Memory) (outputLength workspaceLength word cursor : Nat)
    (lengthBound : workspaceLength ≤ modulus) (writeFits : 60 ≤ workspaceLength)
    (modeAt : workspace 48 = some (1 : Byte))
    (cursorReady : CursorReady workspace workspaceLength cursor)
    (cursorFits : cursor + 8 < 2^32) :
    selectedEmit64 output workspace outputLength workspaceLength word =
      some (output,store4 workspace 56 (cursor+8),0) := by
  have modeFits : 48 < workspaceLength := by omega
  have put := actualPut32_exact workspace workspaceLength 56 (cursor+8) writeFits lengthBound
  have ready := cursorReady
  unfold CursorReady at ready
  simp [selectedEmit64,checkedLoad,modeFits,modeAt,ready,
    cursor_increment64_nowrap cursor cursorFits,put]

theorem selected_mode_two (output workspace : Memory) (outputLength workspaceLength word cursor : Nat)
    (outputBound : outputLength ≤ modulus) (workspaceBound : workspaceLength ≤ modulus)
    (writeFits : 60 ≤ workspaceLength) (outputFits : cursor + 8 ≤ outputLength)
    (modeAt : workspace 48 = some (2 : Byte))
    (cursorReady : CursorReady workspace workspaceLength cursor)
    (cursorFits : cursor + 8 < 2^32) :
    selectedEmit64 output workspace outputLength workspaceLength word =
      some (store8 output cursor word,store4 workspace 56 (cursor+8),0) := by
  have modeFits : 48 < workspaceLength := by omega
  have cursorFitsLength : cursor ≤ outputLength := by omega
  have eightFits : 8 ≤ outputLength - cursor := by omega
  have put := actualPut32_exact workspace workspaceLength 56 (cursor+8) writeFits workspaceBound
  have ready := cursorReady
  unfold CursorReady at ready
  simp [selectedEmit64,checkedLoad,modeFits,modeAt,ready,cursorFitsLength,eightFits,
    cursor_increment64_nowrap cursor cursorFits,
    actual_emit_eight_loop output outputLength cursor word outputFits outputBound,put]

theorem selected_mode_two_cursor_progress (output workspace : Memory) (outputLength workspaceLength word cursor : Nat)
    (outputBound : outputLength ≤ modulus) (workspaceBound : workspaceLength ≤ modulus)
    (writeFits : 60 ≤ workspaceLength) (outputFits : cursor + 8 ≤ outputLength)
    (modeAt : workspace 48 = some (2 : Byte))
    (cursorReady : CursorReady workspace workspaceLength cursor)
    (cursorFits : cursor + 8 < 2^32) :
    ∃ resultOutput resultWorkspace,
      selectedEmit64 output workspace outputLength workspaceLength word = some (resultOutput,resultWorkspace,0) ∧
      CursorReady resultWorkspace workspaceLength (cursor+8) := by
  exact ⟨store8 output cursor word,store4 workspace 56 (cursor+8),
    selected_mode_two output workspace outputLength workspaceLength word cursor outputBound workspaceBound
      writeFits outputFits modeAt cursorReady cursorFits,
    cursor_ready_after_store4 workspace workspaceLength (cursor+8) workspaceBound writeFits cursorFits⟩

#print axioms cursor_ready_after_store4
#print axioms selected_mode_zero
#print axioms cursor_increment64_nowrap
#print axioms selected_mode_one
#print axioms selected_mode_two
#print axioms selected_mode_two_cursor_progress
end HiaEmitterPrimitives
