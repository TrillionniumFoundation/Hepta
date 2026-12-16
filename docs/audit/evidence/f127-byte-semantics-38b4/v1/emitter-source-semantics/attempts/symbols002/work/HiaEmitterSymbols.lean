import HiaEmitterState

namespace HiaEmitterPrimitives
open HiaInitializationPrefix HiaPrivateHeaderWord32 HiaF127Machine HiaF127LittleEndian HiaF127Contract
set_option maxRecDepth 8192
set_option maxHeartbeats 200000

def symbolHeader (name sectionIndex hidden : Nat) : Nat :=
  ((name ||| ((18 * 2^32) % modulus)) ||| ((hidden * 2^40) % modulus)) |||
    ((sectionIndex * 2^48) % modulus)

/- f20 emits the computed header, value and size in that order. This definition
uses the already stated valid selected paths for its three f70 calls. -/
def writeSymbolWords (output workspace : Memory) (outputLength workspaceLength header value size : Nat) :
    Option (Memory × Memory × Nat) := do
  let first ← selectedEmit64 output workspace outputLength workspaceLength header
  let second ← selectedEmit64 first.1 first.2.1 outputLength workspaceLength value
  selectedEmit64 second.1 second.2.1 outputLength workspaceLength size

def symbolOutput (output : Memory) (cursor header value size : Nat) : Memory :=
  store8 (store8 (store8 output cursor header) (cursor+8) value) (cursor+16) size

def symbolWorkspace (workspace : Memory) (cursor : Nat) : Memory :=
  store4 (store4 (store4 workspace 56 (cursor+8)) 56 (cursor+16)) 56 (cursor+24)

theorem symbol_header_bounded (name sectionIndex hidden : Nat) (nameBound : name < modulus) :
    symbolHeader name sectionIndex hidden < modulus := by
  have h18 : (18 * 2^32) % modulus < modulus := Nat.mod_lt _ (by decide)
  have hh : (hidden * 2^40) % modulus < modulus := Nat.mod_lt _ (by decide)
  have hs : (sectionIndex * 2^48) % modulus < modulus := Nat.mod_lt _ (by decide)
  exact Nat.or_lt_two_pow (Nat.or_lt_two_pow (Nat.or_lt_two_pow nameBound h18) hh) hs

theorem symbol_write_three_words (output workspace : Memory)
    (outputLength workspaceLength cursor header value size : Nat)
    (outputBound : outputLength ≤ modulus) (workspaceBound : workspaceLength ≤ modulus)
    (writeFits : 60 ≤ workspaceLength) (outputFits : cursor + 24 ≤ outputLength)
    (modeAt : workspace 48 = some (2 : Byte))
    (cursorReady : CursorReady workspace workspaceLength cursor)
    (cursorFits : cursor + 24 < 2^32) :
    writeSymbolWords output workspace outputLength workspaceLength header value size =
      some (symbolOutput output cursor header value size, symbolWorkspace workspace cursor, 0) := by
  have c8 : cursor+8 < 2^32 := by omega
  have c16 : cursor+16 < 2^32 := by omega
  have first := selected_mode_two output workspace outputLength workspaceLength header cursor
    outputBound workspaceBound writeFits (by omega) modeAt cursorReady c8
  have mode1 : store4 workspace 56 (cursor+8) 48 = some (2 : Byte) := by
    simpa [store4,writes,HiaInitializationPrefix.write] using modeAt
  have ready1 := cursor_ready_after_store4 workspace workspaceLength (cursor+8) workspaceBound writeFits c8
  have second := selected_mode_two (store8 output cursor header) (store4 workspace 56 (cursor+8))
    outputLength workspaceLength value (cursor+8) outputBound workspaceBound writeFits
    (by omega) mode1 ready1 (by omega)
  simp only [Nat.add_assoc, Nat.reduceAdd] at second
  have mode2 : store4 (store4 workspace 56 (cursor+8)) 56 (cursor+16) 48 = some (2 : Byte) := by
    simpa [store4,writes,HiaInitializationPrefix.write] using modeAt
  have ready2 := cursor_ready_after_store4 (store4 workspace 56 (cursor+8)) workspaceLength
    (cursor+16) workspaceBound writeFits c16
  have third := selected_mode_two (store8 (store8 output cursor header) (cursor+8) value)
    (store4 (store4 workspace 56 (cursor+8)) 56 (cursor+16)) outputLength workspaceLength size
    (cursor+16) outputBound workspaceBound writeFits (by omega) mode2 ready2 (by omega)
  simp only [Nat.add_assoc, Nat.reduceAdd] at third
  simp [writeSymbolWords,first,second,third,symbolOutput,symbolWorkspace]

theorem symbol_value_word_readback (output : Memory) (cursor header value size : Nat)
    (valueBound : value < modulus) :
    read64 (symbolOutput output cursor header value size) (cursor+8) = some value := by
  unfold symbolOutput
  rw [read64_after_separated_store8 _ (cursor+16) size (cursor+8)
    (by unfold separatedWords; omega)]
  exact read64_after_store8_bounded _ (cursor+8) value valueBound

theorem symbol_size_word_readback (output : Memory) (cursor header value size : Nat)
    (sizeBound : size < modulus) :
    read64 (symbolOutput output cursor header value size) (cursor+16) = some size := by
  exact read64_after_store8_bounded _ (cursor+16) size sizeBound

theorem symbol_fields_bounded (header start next : Nat)
    (headerBefore : header ≤ start) (startBefore : start ≤ next) (nextBound : next < modulus) :
    sub64 start header < modulus ∧ sub64 next start < modulus := by
  simp only [sub64,headerBefore,startBefore,ite_true]
  omega

theorem immediate_successor_from_symbol (header start next : Nat)
    (headerBefore : header ≤ start) (startBefore : start ≤ next) :
    sub64 start header + sub64 next start = next - header := by
  simp only [sub64,headerBefore,startBefore,ite_true]
  omega

theorem serialized_successor_readback (output workspace : Memory)
    (outputLength workspaceLength cursor encodedHeader fileHeader start next : Nat)
    (outputBound : outputLength ≤ modulus) (workspaceBound : workspaceLength ≤ modulus)
    (writeFits : 60 ≤ workspaceLength) (outputFits : cursor + 24 ≤ outputLength)
    (modeAt : workspace 48 = some (2 : Byte))
    (cursorReady : CursorReady workspace workspaceLength cursor)
    (cursorFits : cursor + 24 < 2^32)
    (headerBefore : fileHeader ≤ start) (startBefore : start ≤ next) (nextBound : next < modulus) :
    ∃ finalOutput finalWorkspace value size,
      writeSymbolWords output workspace outputLength workspaceLength encodedHeader
        (sub64 start fileHeader) (sub64 next start) = some (finalOutput,finalWorkspace,0) ∧
      read64 finalOutput (cursor+8) = some value ∧
      read64 finalOutput (cursor+16) = some size ∧ value + size = next-fileHeader := by
  have bounds := symbol_fields_bounded fileHeader start next headerBefore startBefore nextBound
  refine ⟨symbolOutput output cursor encodedHeader (sub64 start fileHeader) (sub64 next start),
    symbolWorkspace workspace cursor,sub64 start fileHeader,sub64 next start,?_,?_,?_,?_⟩
  · exact symbol_write_three_words output workspace outputLength workspaceLength cursor encodedHeader
      (sub64 start fileHeader) (sub64 next start) outputBound workspaceBound writeFits
      outputFits modeAt cursorReady cursorFits
  · exact symbol_value_word_readback _ _ _ _ _ bounds.1
  · exact symbol_size_word_readback _ _ _ _ _ bounds.2
  · exact immediate_successor_from_symbol fileHeader start next headerBefore startBefore

/- These numeric facts are instantiated from the separate complete original-data
reader. The kernel proves arithmetic; source identities and object decoding are
checked externally and are not replaced by this closed arithmetic theorem. -/
theorem actual_private_successor_coordinates :
    sub64 262962 64 = 262898 ∧ sub64 263219 262962 = 257 ∧
    262898 + 257 = 263155 ∧ 263382 - 263155 = 227 ∧
    460192 + 263155 = 723347 ∧ 460192 + 263382 = 723574 := by decide

#print axioms symbol_header_bounded
#print axioms symbol_write_three_words
#print axioms symbol_value_word_readback
#print axioms symbol_size_word_readback
#print axioms symbol_fields_bounded
#print axioms immediate_successor_from_symbol
#print axioms serialized_successor_readback
#print axioms actual_private_successor_coordinates
end HiaEmitterPrimitives
