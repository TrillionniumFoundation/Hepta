import Lean.Elab.Tactic.Omega

/-!
A mathematical model of the physical stack reserve required by the private
Core calling convention.  This file does not supply x86 instruction semantics,
a loader theorem, or a proof that every generated caller establishes the
initial mapping.  The byte recognizers below only recognize finite patterns.
-/
namespace HiaPrivateCallStack

def wordLimit : Nat := 18446744073709551616

/-- At a function body, one additional physical return-address word is
reserved outside the remaining logical stack allowance. -/
def BodyReady (low high sp remaining : Nat) : Prop :=
  low + remaining + 8 ≤ sp ∧ sp ≤ high ∧
  high ≤ wordLimit ∧ sp < wordLimit

/-- E8 has already written the return address before the callee guard runs. -/
def EntryReady (low high entry remaining : Nat) : Prop :=
  low + remaining ≤ entry ∧ entry + 8 ≤ high ∧ high ≤ wordLimit

def packBudget (remaining depth : Nat) : Nat := 512 * remaining + depth
def frameCharge (frame : Nat) : Nat := 512 * (frame + 16) + 1

theorem call_window (low high sp remaining : Nat)
    (h : BodyReady low high sp remaining) :
    low ≤ sp - 8 ∧ sp - 8 + 8 ≤ high ∧ sp - 8 + 8 = sp := by
  unfold BodyReady at h
  omega

theorem call_preserves_entry (low high sp remaining : Nat)
    (h : BodyReady low high sp remaining) :
    EntryReady low high (sp - 8) remaining := by
  unfold BodyReady at h
  unfold EntryReady
  omega

theorem prologue_restores_reserve (low high entry remaining frame : Nat)
    (h : EntryReady low high entry remaining)
    (accepted : frame + 16 ≤ remaining) :
    BodyReady low high (entry - 8 - frame) (remaining - (frame + 16)) := by
  unfold EntryReady at h
  unfold BodyReady
  omega

theorem accepted_frame_is_mapped (low high entry remaining frame : Nat)
    (h : EntryReady low high entry remaining)
    (accepted : frame + 16 ≤ remaining) :
    low ≤ entry - 8 - frame ∧ entry ≤ high ∧
    entry - 8 - frame + frame + 8 = entry := by
  unfold EntryReady at h
  omega

theorem frame_slot_is_mapped (low high entry remaining frame offset : Nat)
    (h : EntryReady low high entry remaining)
    (accepted : frame + 16 ≤ remaining)
    (lower : 8 ≤ offset) (upper : offset ≤ frame) :
    low ≤ entry - 8 - offset ∧ entry - 8 - offset + 8 ≤ high ∧
    entry - 8 - frame ≤ entry - 8 - offset ∧
    entry - 8 - offset + 8 ≤ entry - 8 := by
  unfold EntryReady at h
  omega

theorem saved_rbp_word_is_mapped (low high entry remaining frame : Nat)
    (h : EntryReady low high entry remaining)
    (accepted : frame + 16 ≤ remaining) :
    low ≤ entry - 8 ∧ entry - 8 + 8 ≤ high := by
  unfold EntryReady at h
  omega

theorem header_words_are_mapped (low high entry remaining frame : Nat)
    (h : EntryReady low high entry remaining)
    (accepted : frame + 16 ≤ remaining) (header : 16 ≤ frame) :
    low ≤ entry - 8 - 16 ∧ entry - 8 - 16 + 8 ≤ high ∧
    low ≤ entry - 8 - 8 ∧ entry - 8 - 8 + 8 ≤ high := by
  unfold EntryReady at h
  omega

theorem inadequate_reserve_counterexample (reserve : Nat) (small : reserve < 8) :
    4096 + reserve - 8 < 4096 := by
  omega

theorem packed_guard_exact (remaining depth frame : Nat) (bounded : depth < 512) :
    ((packBudget remaining depth) % 512 ≠ 0 ∧
      frameCharge frame ≤ packBudget remaining depth) ↔
    (1 ≤ depth ∧ frame + 16 ≤ remaining) := by
  unfold packBudget frameCharge
  omega

theorem packed_debit_exact (remaining depth frame : Nat)
    (depthPositive : 1 ≤ depth)
    (accepted : frame + 16 ≤ remaining) :
    packBudget remaining depth - frameCharge frame =
      packBudget (remaining - (frame + 16)) (depth - 1) := by
  unfold packBudget frameCharge
  omega

theorem budget_fits_u64 (remaining depth : Nat)
    (stackBound : remaining ≤ 6291456) (depthBound : depth < 512) :
    packBudget remaining depth < wordLimit := by
  unfold packBudget wordLimit
  omega

theorem charge_fits_positive_imm32 (frame : Nat) (bounded : frame ≤ 33424) :
    0 < frameCharge frame ∧ frameCharge frame < 2147483648 := by
  unfold frameCharge
  omega

/-- This is numerical stack-pointer restoration from the callee's frame base.
It does not prove preservation of the saved caller RBP value or return address.
Those memory-integrity and instruction-semantics obligations are separate. -/
theorem frame_base_return_arithmetic (sp frameBase : Nat) (eight : 16 ≤ sp)
    (frameEstablished : frameBase = sp - 16) :
    frameBase + 16 = sp := by
  omega

abbrev Byte := Fin 256

structure Cell where
  value : Byte
  readable : Bool
  writable : Bool

abbrev Memory := Nat → Option Cell

def MappedReadWrite (memory : Memory) (low high : Nat) : Prop :=
  ∀ address, low ≤ address ∧ address < high →
    ∃ cell, memory address = some cell ∧
      cell.readable = true ∧ cell.writable = true

/-- This model updates values only in already present cells.  It does not
grant permissions or allocate a missing page. -/
def storeEight (memory : Memory) (base : Nat) (bytes : Nat → Byte) : Memory :=
  fun address =>
    if base ≤ address ∧ address < base + 8 then
      (memory address).map (fun cell => { cell with value := bytes (address - base) })
    else memory address

def littleEndianByte (word index : Nat) : Byte :=
  ⟨(word / 256 ^ index) % 256, Nat.mod_lt _ (by decide)⟩

theorem store_outside_unchanged (memory : Memory) (base address : Nat)
    (bytes : Nat → Byte) (outside : ¬ (base ≤ address ∧ address < base + 8)) :
    storeEight memory base bytes address = memory address := by
  simp [storeEight, outside]

theorem store_preserves_mapping (memory : Memory) (base low high : Nat)
    (bytes : Nat → Byte) (mapped : MappedReadWrite memory low high) :
    MappedReadWrite (storeEight memory base bytes) low high := by
  intro address range
  obtain ⟨cell, present, readable, writable⟩ := mapped address range
  by_cases inside : base ≤ address ∧ address < base + 8
  · refine ⟨{ cell with value := bytes (address - base) }, ?_, readable, writable⟩
    simp [storeEight, inside, present]
  · refine ⟨cell, ?_, readable, writable⟩
    simp [storeEight, inside, present]

theorem call_model_effect_is_safe (memory : Memory)
    (low high sp remaining pc : Nat)
    (ready : BodyReady low high sp remaining)
    (mapped : MappedReadWrite memory low high)
    (returnFits : pc + 5 < wordLimit) :
    (∀ index, index < 8 →
      ∃ cell, memory (sp - 8 + index) = some cell ∧
        cell.readable = true ∧ cell.writable = true) ∧
    MappedReadWrite
      (storeEight memory (sp - 8) (littleEndianByte (pc + 5))) low high ∧
    (∀ address, sp ≤ address →
      storeEight memory (sp - 8) (littleEndianByte (pc + 5)) address =
        memory address) ∧
    pc + 5 < wordLimit := by
  have window := call_window low high sp remaining ready
  refine ⟨?_, store_preserves_mapping memory (sp - 8) low high
    (littleEndianByte (pc + 5)) mapped, ?_, returnFits⟩
  · intro index bounded
    apply mapped
    omega
  · intro address afterCallerSp
    apply store_outside_unchanged
    omega

/-- Recognition is deliberately separate from instruction execution.
The loaded-image affine relation and ISA semantics are external premises. -/
def little32 (a b c d : Nat) : Nat := a + 256 * b + 65536 * c + 16777216 * d

def decodeRel32 (bytes : List Nat) : Option Int :=
  match bytes with
  | [0xe8, a, b, c, d] =>
    if a < 256 ∧ b < 256 ∧ c < 256 ∧ d < 256 then
      let value := little32 a b c d
      some (if value < 2147483648 then Int.ofNat value
            else Int.ofNat value - 4294967296)
    else none
  | _ => none

/-- The accepted immediate is nonnegative after signed extension.
Strict positivity of actual frame charges is proved separately. -/
def decodeGuardCharge (bytes : List Nat) : Option Nat :=
  match bytes with
  | [0xf7, 0xc2, 0xff, 0x01, 0, 0, 0x74, 0x09,
     0x48, 0x81, 0xfa, a, b, c, d, 0x73, 0x02, 0x0f, 0x0b,
     0x48, 0x81, 0xea, e, f, g, h] =>
    if a < 256 ∧ b < 256 ∧ c < 256 ∧ d < 256 ∧
       e = a ∧ f = b ∧ g = c ∧ h = d ∧
       little32 a b c d < 2147483648 then some (little32 a b c d)
    else none
  | _ => none

theorem sample_call_displacement :
    decodeRel32 [0xe8, 0xd4, 0x93, 0x01, 0] = some 103380 := by
  decide

theorem sample_file_offset_target : (232 : Nat) + 5 + 103380 = 103617 := by
  decide

theorem sample_guard_charge :
    decodeGuardCharge
      [0xf7, 0xc2, 0xff, 0x01, 0, 0, 0x74, 0x09,
       0x48, 0x81, 0xfa, 0x01, 0x80, 0x0a, 0,
       0x73, 0x02, 0x0f, 0x0b, 0x48, 0x81, 0xea,
       0x01, 0x80, 0x0a, 0] = some (frameCharge 1328) := by
  decide

/-- A file-relative target becomes a loaded target only if the loader supplies
a common affine origin, with no wrap.  No loader is modeled here. -/
theorem affine_loaded_target (origin callFile targetFile displacement : Nat)
    (relative : callFile + 5 + displacement = targetFile)
    (mapped : origin + targetFile < wordLimit) :
    origin + callFile + 5 + displacement = origin + targetFile ∧
    origin + callFile + 5 + displacement < wordLimit := by
  omega

end HiaPrivateCallStack

#print axioms HiaPrivateCallStack.call_window
#print axioms HiaPrivateCallStack.call_preserves_entry
#print axioms HiaPrivateCallStack.prologue_restores_reserve
#print axioms HiaPrivateCallStack.accepted_frame_is_mapped
#print axioms HiaPrivateCallStack.frame_slot_is_mapped
#print axioms HiaPrivateCallStack.saved_rbp_word_is_mapped
#print axioms HiaPrivateCallStack.header_words_are_mapped
#print axioms HiaPrivateCallStack.inadequate_reserve_counterexample
#print axioms HiaPrivateCallStack.packed_guard_exact
#print axioms HiaPrivateCallStack.packed_debit_exact
#print axioms HiaPrivateCallStack.budget_fits_u64
#print axioms HiaPrivateCallStack.charge_fits_positive_imm32
#print axioms HiaPrivateCallStack.frame_base_return_arithmetic
#print axioms HiaPrivateCallStack.store_outside_unchanged
#print axioms HiaPrivateCallStack.store_preserves_mapping
#print axioms HiaPrivateCallStack.call_model_effect_is_safe
#print axioms HiaPrivateCallStack.sample_call_displacement
#print axioms HiaPrivateCallStack.sample_file_offset_target
#print axioms HiaPrivateCallStack.sample_guard_charge
#print axioms HiaPrivateCallStack.affine_loaded_target

/-!
SOURCE-ONLY SUCCESSOR: this revision has not been compiled or checked by Lean.
The original 46-declaration attempt failed elaboration; its evidence is retained.

This is a projected, sequential model of selected 64-bit near-call instructions.
It tracks RIP, RSP, RBP and byte values, with fixed external access permissions.
Arithmetic flags, all other registers, faults, CET shadow stacks, asynchronous
writers and the decoder-to-ISA refinement are outside this projection.  A Step
is admitted only with explicit mode, fetch, mapping and no-wrap premises.

The body write-footprint and preservation of the callee frame-base register are
proof obligations for each body.  They are not consequences of a stack budget.
No theorem here binds all current Core functions or a final loaded executable.
-/
set_option format.width 512

namespace HiaPrivateCallReturn

def wordLimit : Nat := 18446744073709551616
abbrev Byte := Fin 256
abbrev Bytes8 := Fin 8 → Byte
abbrev Memory := Nat → Byte

def encode64 (word : Nat) : Bytes8 :=
  fun index => ⟨(word / 256 ^ index.val) % 256, Nat.mod_lt _ (by decide)⟩

def decode64 (bytes : Bytes8) : Nat :=
  (bytes 0).val + 256 * (bytes 1).val + 65536 * (bytes 2).val +
  16777216 * (bytes 3).val + 4294967296 * (bytes 4).val +
  1099511627776 * (bytes 5).val + 281474976710656 * (bytes 6).val +
  72057594037927936 * (bytes 7).val

theorem decode_encode64 (word : Nat) (bounded : word < wordLimit) :
    decode64 (encode64 word) = word := by
  unfold wordLimit at bounded
  change (word / 1) % 256 + 256 * ((word / 256) % 256) +
    65536 * ((word / 65536) % 256) +
    16777216 * ((word / 16777216) % 256) +
    4294967296 * ((word / 4294967296) % 256) +
    1099511627776 * ((word / 1099511627776) % 256) +
    281474976710656 * ((word / 281474976710656) % 256) +
    72057594037927936 * ((word / 72057594037927936) % 256) = word
  rw [Nat.div_one]
  omega

theorem decode64_bounded (bytes : Bytes8) : decode64 bytes < wordLimit := by
  have h0 := (bytes 0).isLt
  have h1 := (bytes 1).isLt
  have h2 := (bytes 2).isLt
  have h3 := (bytes 3).isLt
  have h4 := (bytes 4).isLt
  have h5 := (bytes 5).isLt
  have h6 := (bytes 6).isLt
  have h7 := (bytes 7).isLt
  unfold decode64 wordLimit
  omega

def read8 (memory : Memory) (base : Nat) : Bytes8 :=
  fun index => memory (base + index.val)

/-- Total value update. Permission checks belong to admitted transitions;
this function does not allocate memory or change external permissions. -/
def write8 (memory : Memory) (base : Nat) (bytes : Bytes8) : Memory :=
  fun address =>
    if inside : base ≤ address ∧ address < base + 8 then
      bytes ⟨address - base, by omega⟩
    else memory address

theorem read8_write8 (memory : Memory) (base : Nat) (bytes : Bytes8) :
    read8 (write8 memory base bytes) base = bytes := by
  funext index
  have bound := index.isLt
  have inside : base ≤ base + index.val ∧ base + index.val < base + 8 := by omega
  simp only [read8, write8, dif_pos inside]
  apply congrArg bytes
  apply Fin.ext
  change base + index.val - base = index.val
  omega

theorem write8_outside (memory : Memory) (base address : Nat) (bytes : Bytes8)
    (outside : address < base ∨ base + 8 ≤ address) :
    write8 memory base bytes address = memory address := by
  have notInside : ¬ (base ≤ address ∧ address < base + 8) := by omega
  simp [write8, notInside]

theorem read8_write8_disjoint (memory : Memory) (writeBase readBase : Nat)
    (bytes : Bytes8)
    (disjoint : writeBase + 8 ≤ readBase ∨ readBase + 8 ≤ writeBase) :
    read8 (write8 memory writeBase bytes) readBase = read8 memory readBase := by
  funext index
  have bound := index.isLt
  apply write8_outside
  omega

structure ByteWrite where
  address : Nat
  value : Byte

def writeByte (memory : Memory) (write : ByteWrite) : Memory :=
  fun address => if address = write.address then write.value else memory address

def applyWrites (memory : Memory) : List ByteWrite → Memory
  | [] => memory
  | write :: rest => applyWrites (writeByte memory write) rest

def AvoidsHeader (writes : List ByteWrite) (frameBase : Nat) : Prop :=
  ∀ write, write ∈ writes → write.address < frameBase ∨ frameBase + 16 ≤ write.address

theorem applyWrites_preserves_header_byte (writes : List ByteWrite)
    (memory : Memory) (frameBase address : Nat)
    (footprint : AvoidsHeader writes frameBase)
    (inHeader : frameBase ≤ address ∧ address < frameBase + 16) :
    applyWrites memory writes address = memory address := by
  induction writes generalizing memory with
  | nil => rfl
  | cons write rest ih =>
    have first := footprint write (by simp)
    have tail : AvoidsHeader rest frameBase := by
      intro other member
      exact footprint other (by simp [member])
    have different : address ≠ write.address := by omega
    change applyWrites (writeByte memory write) rest address = memory address
    rw [ih (writeByte memory write) tail]
    simp [writeByte, different]

theorem applyWrites_preserves_saved_words (writes : List ByteWrite)
    (memory : Memory) (frameBase : Nat) (footprint : AvoidsHeader writes frameBase) :
    read8 (applyWrites memory writes) frameBase = read8 memory frameBase ∧
    read8 (applyWrites memory writes) (frameBase + 8) = read8 memory (frameBase + 8) := by
  constructor
  · funext index
    have bound := index.isLt
    apply applyWrites_preserves_header_byte writes memory frameBase _ footprint
    omega
  · funext index
    have bound := index.isLt
    apply applyWrites_preserves_header_byte writes memory frameBase _ footprint
    omega

theorem local_frame_writes_avoid_header (writes : List ByteWrite) (frameBase frame : Nat)
    (localOnly : ∀ write, write ∈ writes →
      frameBase - frame ≤ write.address ∧ write.address < frameBase) :
    AvoidsHeader writes frameBase := by
  intro write member
  exact Or.inl (localOnly write member).2

structure State where
  rsp : Nat
  rbp : Nat
  rip : Nat
  memory : Memory

def WordState (state : State) : Prop :=
  state.rsp < wordLimit ∧ state.rbp < wordLimit ∧ state.rip < wordLimit

/-- The instruction address is the address of E8, not the post-decode RIP. -/
def callEffect (state : State) (target : Nat) : State :=
  { state with
    rsp := state.rsp - 8
    rip := target
    memory := write8 state.memory (state.rsp - 8) (encode64 (state.rip + 5)) }

def pushRbpEffect (state : State) : State :=
  { state with
    rsp := state.rsp - 8
    rip := state.rip + 1
    memory := write8 state.memory (state.rsp - 8) (encode64 state.rbp) }

def movRbpRspEffect (state : State) : State :=
  { state with rbp := state.rsp, rip := state.rip + 3 }

/-- Projection of REX.W SUB RSP, imm32 for a positive immediate. Flags are
intentionally absent from State; this is not a flag-preserving transition. -/
def subRspEffect (state : State) (amount : Nat) : State :=
  { state with rsp := state.rsp - amount, rip := state.rip + 7 }

def leaveEffect (state : State) : State :=
  { state with
    rsp := state.rbp + 8
    rip := state.rip + 1
    rbp := decode64 (read8 state.memory state.rbp) }

def retEffect (state : State) : State :=
  { state with
    rsp := state.rsp + 8
    rip := decode64 (read8 state.memory state.rsp) }

inductive Instruction where
  | callRel32 (displacement : Int)
  | pushRbp
  | movRbpRsp
  | subRspImm32 (amount : Nat)
  | leave
  | retNear

def instructionLength : Instruction → Nat
  | .callRel32 _ => 5
  | .pushRbp => 1
  | .movRbpRsp => 3
  | .subRspImm32 _ => 7
  | .leave => 1
  | .retNear => 1

/-- Permissions and decoded instruction attribution are external premises.
The latter must eventually be connected to immutable fetched machine bytes.
The canonical predicate is supplied for the active paging/address-width mode. -/
structure Environment where
  canonical : Nat → Prop
  readable : Nat → Prop
  writable : Nat → Prop
  executable : Nat → Prop
  decodedAt : Nat → Instruction → Prop
  longMode : Bool
  shadowStackEnabled : Bool
  alignmentCheckEnabled : Bool

def ModeOK (environment : Environment) : Prop :=
  environment.longMode = true ∧ environment.shadowStackEnabled = false ∧
  environment.alignmentCheckEnabled = false

def AddressOK (environment : Environment) (address : Nat) : Prop :=
  address < wordLimit ∧ environment.canonical address

def Readable8 (environment : Environment) (base : Nat) : Prop :=
  ∀ index, index < 8 → AddressOK environment (base + index) ∧
    environment.readable (base + index)

def Writable8 (environment : Environment) (base : Nat) : Prop :=
  ∀ index, index < 8 → AddressOK environment (base + index) ∧
    environment.writable (base + index)

def Fetched (environment : Environment) (state : State) (instruction : Instruction) : Prop :=
  environment.decodedAt state.rip instruction ∧
  ∀ index, index < instructionLength instruction →
    AddressOK environment (state.rip + index) ∧ environment.executable (state.rip + index)

/-- Specification transitions for this projection, not an imported x86 ISA
theorem. E8, LEAVE and RET require the relevant real-byte access windows. -/
inductive Transition (environment : Environment) : Instruction → State → State → Prop where
  | call (state : State) (target : Nat) (displacement : Int)
      (relative32 : -2147483648 ≤ displacement ∧ displacement < 2147483648)
      (relativeTarget : Int.ofNat target = Int.ofNat (state.rip + 5) + displacement)
      (returnFits : state.rip + 5 < wordLimit)
      (stackFits : 8 ≤ state.rsp)
      (mapped : Writable8 environment (state.rsp - 8))
      (targetValid : AddressOK environment target) :
      Transition environment (.callRel32 displacement) state (callEffect state target)
  | push (state : State) (stackFits : 8 ≤ state.rsp)
      (mapped : Writable8 environment (state.rsp - 8)) :
      Transition environment .pushRbp state (pushRbpEffect state)
  | mov (state : State) :
      Transition environment .movRbpRsp state (movRbpRspEffect state)
  | sub (state : State) (amount : Nat)
      (positive : 0 < amount) (imm32 : amount < 2147483648)
      (noUnderflow : amount ≤ state.rsp) :
      Transition environment (.subRspImm32 amount) state (subRspEffect state amount)
  | leave (state : State) (mapped : Readable8 environment state.rbp)
      (noWrap : state.rbp + 8 < wordLimit) :
      Transition environment .leave state (leaveEffect state)
  | ret (state : State) (mapped : Readable8 environment state.rsp)
      (noWrap : state.rsp + 8 < wordLimit)
      (targetValid : AddressOK environment (decode64 (read8 state.memory state.rsp))) :
      Transition environment .retNear state (retEffect state)

def Step (environment : Environment) (instruction : Instruction)
    (before after : State) : Prop :=
  ModeOK environment ∧ WordState before ∧ WordState after ∧
  Fetched environment before instruction ∧ Transition environment instruction before after

def headerMemory (caller : State) : Memory :=
  write8
    (write8 caller.memory (caller.rsp - 8) (encode64 (caller.rip + 5)))
    (caller.rsp - 16) (encode64 caller.rbp)

theorem call_push_initialize_header (caller : State) (target : Nat) :
    (pushRbpEffect (callEffect caller target)).memory = headerMemory caller := by
  have subtraction : caller.rsp - 8 - 8 = caller.rsp - 16 := by omega
  simp [pushRbpEffect, callEffect, headerMemory, subtraction]

/-- The actual budget guard between E8 and PUSH is represented by an explicit
projection contract. Its accepted path must preserve these three components;
this theorem does not prove the guard implementation satisfies that contract. -/
theorem call_guard_push_initialize_header (caller guarded : State) (target : Nat)
    (guardRsp : guarded.rsp = (callEffect caller target).rsp)
    (guardRbp : guarded.rbp = (callEffect caller target).rbp)
    (guardMemory : guarded.memory = (callEffect caller target).memory) :
    (pushRbpEffect guarded).memory = headerMemory caller := by
  have same : (pushRbpEffect guarded).memory =
      (pushRbpEffect (callEffect caller target)).memory := by
    simp only [pushRbpEffect, guardRsp, guardRbp, guardMemory]
  rw [same]
  exact call_push_initialize_header caller target

theorem initialized_saved_words (caller : State) (stackFits : 16 ≤ caller.rsp) :
    read8 (headerMemory caller) (caller.rsp - 16) = encode64 caller.rbp ∧
    read8 (headerMemory caller) (caller.rsp - 8) = encode64 (caller.rip + 5) := by
  constructor
  · exact read8_write8 _ _ _
  · unfold headerMemory
    rw [read8_write8_disjoint]
    · exact read8_write8 _ _ _
    · omega

/-- Mov-to-frame-base and any non-wrapping local allocation do not alter
the already saved byte values. Probes need their own mapped-read premises. -/
theorem frame_allocation_preserves_header (entry : State) (frame : Nat) :
    (subRspEffect (movRbpRspEffect (pushRbpEffect entry)) frame).memory =
      (pushRbpEffect entry).memory ∧
    (subRspEffect (movRbpRspEffect (pushRbpEffect entry)) frame).rbp = entry.rsp - 8 := by
  constructor <;> rfl

theorem protected_return_effect_restores (caller body : State) (writes : List ByteWrite)
    (stackFits : 16 ≤ caller.rsp)
    (rbpFits : caller.rbp < wordLimit) (returnFits : caller.rip + 5 < wordLimit)
    (bodyFrame : body.rbp = caller.rsp - 16)
    (bodyMemory : body.memory = applyWrites (headerMemory caller) writes)
    (footprint : AvoidsHeader writes (caller.rsp - 16)) :
    (retEffect (leaveEffect body)).rsp = caller.rsp ∧
    (retEffect (leaveEffect body)).rbp = caller.rbp ∧
    (retEffect (leaveEffect body)).rip = caller.rip + 5 := by
  have initial := initialized_saved_words caller stackFits
  have preserved := applyWrites_preserves_saved_words writes
    (headerMemory caller) (caller.rsp - 16) footprint
  have returnBase : caller.rsp - 16 + 8 = caller.rsp - 8 := by omega
  have savedRbp : read8 body.memory (caller.rsp - 16) = encode64 caller.rbp := by
    rw [bodyMemory, preserved.1, initial.1]
  have savedRip : read8 body.memory (caller.rsp - 16 + 8) =
      encode64 (caller.rip + 5) := by
    rw [bodyMemory, preserved.2, returnBase, initial.2]
  change body.rbp + 8 + 8 = caller.rsp ∧
    decode64 (read8 body.memory body.rbp) = caller.rbp ∧
    decode64 (read8 body.memory (body.rbp + 8)) = caller.rip + 5
  rw [bodyFrame, savedRbp, savedRip,
    decode_encode64 caller.rbp rbpFits, decode_encode64 (caller.rip + 5) returnFits]
  exact ⟨by omega, rfl, rfl⟩

/-- Mapping/fetch/processor-mode admission is kept separate from byte integrity.
This constructs both final Steps from explicit ready-to-execute premises. -/
theorem epilogue_steps_admitted (environment : Environment) (body : State)
    (mode : ModeOK environment) (bodyWords : WordState body)
    (leaveWords : WordState (leaveEffect body)) (returnWords : WordState (retEffect (leaveEffect body)))
    (leaveFetch : Fetched environment body .leave)
    (returnFetch : Fetched environment (leaveEffect body) .retNear)
    (rbpReadable : Readable8 environment body.rbp)
    (ripReadable : Readable8 environment (body.rbp + 8))
    (leaveNoWrap : body.rbp + 8 < wordLimit) (returnNoWrap : body.rbp + 16 < wordLimit)
    (returnTarget : AddressOK environment (decode64 (read8 body.memory (body.rbp + 8)))) :
    Step environment .leave body (leaveEffect body) ∧
    Step environment .retNear (leaveEffect body) (retEffect (leaveEffect body)) := by
  constructor
  · exact ⟨mode, bodyWords, leaveWords, leaveFetch,
      Transition.leave body rbpReadable leaveNoWrap⟩
  · refine ⟨mode, leaveWords, returnWords, returnFetch, ?_⟩
    apply Transition.ret
    · exact ripReadable
    · change body.rbp + 8 + 8 < wordLimit
      omega
    · exact returnTarget

def exampleCaller : State :=
  { rsp := 8192, rbp := 512, rip := 1024, memory := fun _ => 0 }

def exampleBody : State :=
  { rsp := 8112, rbp := 8176, rip := 4096, memory := headerMemory exampleCaller }

/-- A one-byte overwrite changes saved caller RBP although RSP still restores. -/
theorem saved_rbp_corruption_counterexample :
    let body := { exampleBody with
      memory := writeByte exampleBody.memory { address := 8176, value := 1 } }
    (retEffect (leaveEffect body)).rsp = 8192 ∧
    (retEffect (leaveEffect body)).rbp = 513 ∧
    (retEffect (leaveEffect body)).rip = 1029 := by
  decide

/-- A one-byte overwrite changes the return target although RSP/RBP restore. -/
theorem return_address_corruption_counterexample :
    let body := { exampleBody with
      memory := writeByte exampleBody.memory { address := 8184, value := 6 } }
    (retEffect (leaveEffect body)).rsp = 8192 ∧
    (retEffect (leaveEffect body)).rbp = 512 ∧
    (retEffect (leaveEffect body)).rip = 1030 := by
  decide

end HiaPrivateCallReturn

#print axioms HiaPrivateCallReturn.decode_encode64
#print axioms HiaPrivateCallReturn.decode64_bounded
#print axioms HiaPrivateCallReturn.read8_write8
#print axioms HiaPrivateCallReturn.write8_outside
#print axioms HiaPrivateCallReturn.read8_write8_disjoint
#print axioms HiaPrivateCallReturn.applyWrites_preserves_header_byte
#print axioms HiaPrivateCallReturn.applyWrites_preserves_saved_words
#print axioms HiaPrivateCallReturn.local_frame_writes_avoid_header
#print axioms HiaPrivateCallReturn.call_push_initialize_header
#print axioms HiaPrivateCallReturn.call_guard_push_initialize_header
#print axioms HiaPrivateCallReturn.initialized_saved_words
#print axioms HiaPrivateCallReturn.frame_allocation_preserves_header
#print axioms HiaPrivateCallReturn.protected_return_effect_restores
#print axioms HiaPrivateCallReturn.epilogue_steps_admitted
#print axioms HiaPrivateCallReturn.saved_rbp_corruption_counterexample
#print axioms HiaPrivateCallReturn.return_address_corruption_counterexample

/-!
SOURCE-ONLY composition candidate. The old BodyReady predicate is numerical.
Actual cell mappings, permissions, canonical addresses and body behavior remain
explicit premises below. No theorem constructs a host mapping from a budget.
-/
namespace HiaPrivateCallComposition

abbrev Stack := HiaPrivateCallStack.Memory
abbrev Environment := HiaPrivateCallReturn.Environment

def EnvironmentMatchesCells (environment : Environment) (memory : Stack) : Prop :=
  ∀ address,
    (environment.readable address ↔
      ∃ cell, memory address = some cell ∧ cell.readable = true) ∧
    (environment.writable address ↔
      ∃ cell, memory address = some cell ∧ cell.writable = true)

def CanonicalInterval (environment : Environment) (low high : Nat) : Prop :=
  ∀ address, low ≤ address ∧ address < high → environment.canonical address

/-- Values at absent cells are ghost values; no mapped-access conclusion is
obtained from this projection alone. -/
def projectCells (memory : Stack) : HiaPrivateCallReturn.Memory :=
  fun address => match memory address with
    | none => 0
    | some cell => cell.value

theorem mapped_window_access (environment : Environment) (memory : Stack)
    (low high base : Nat)
    (mapped : HiaPrivateCallStack.MappedReadWrite memory low high)
    (permissions : EnvironmentMatchesCells environment memory)
    (canonical : CanonicalInterval environment low high)
    (window : low ≤ base ∧ base + 8 ≤ high)
    (wordBound : high ≤ HiaPrivateCallStack.wordLimit) :
    HiaPrivateCallReturn.Readable8 environment base ∧
    HiaPrivateCallReturn.Writable8 environment base := by
  have cellAccess : ∀ index, index < 8 →
      HiaPrivateCallReturn.AddressOK environment (base + index) ∧
      environment.readable (base + index) ∧ environment.writable (base + index) := by
    intro index bound
    have inside : low ≤ base + index ∧ base + index < high := by omega
    obtain ⟨cell, present, readable, writable⟩ := mapped (base + index) inside
    have matching := permissions (base + index)
    refine ⟨⟨?_, canonical (base + index) inside⟩,
      matching.1.mpr ⟨cell, present, readable⟩,
      matching.2.mpr ⟨cell, present, writable⟩⟩
    change base + index < 18446744073709551616
    unfold HiaPrivateCallStack.wordLimit at wordBound
    omega
  constructor
  · intro index bound
    exact ⟨(cellAccess index bound).1, (cellAccess index bound).2.1⟩
  · intro index bound
    exact ⟨(cellAccess index bound).1, (cellAccess index bound).2.2⟩

theorem body_ready_call_window_access (environment : Environment) (memory : Stack)
    (low high sp remaining : Nat)
    (ready : HiaPrivateCallStack.BodyReady low high sp remaining)
    (mapped : HiaPrivateCallStack.MappedReadWrite memory low high)
    (permissions : EnvironmentMatchesCells environment memory)
    (canonical : CanonicalInterval environment low high) :
    HiaPrivateCallReturn.Readable8 environment (sp - 8) ∧
    HiaPrivateCallReturn.Writable8 environment (sp - 8) := by
  have window := HiaPrivateCallStack.call_window low high sp remaining ready
  apply mapped_window_access environment memory low high (sp - 8)
    mapped permissions canonical ⟨window.1, window.2.1⟩
  exact ready.2.2.1

theorem accepted_saved_rbp_window_access (environment : Environment) (memory : Stack)
    (low high sp remaining frame : Nat)
    (ready : HiaPrivateCallStack.BodyReady low high sp remaining)
    (accepted : frame + 16 ≤ remaining)
    (mapped : HiaPrivateCallStack.MappedReadWrite memory low high)
    (permissions : EnvironmentMatchesCells environment memory)
    (canonical : CanonicalInterval environment low high) :
    HiaPrivateCallReturn.Readable8 environment (sp - 16) ∧
    HiaPrivateCallReturn.Writable8 environment (sp - 16) := by
  have entry := HiaPrivateCallStack.call_preserves_entry low high sp remaining ready
  have window := HiaPrivateCallStack.saved_rbp_word_is_mapped
    low high (sp - 8) remaining frame entry accepted
  apply mapped_window_access environment memory low high (sp - 16)
    mapped permissions canonical
  · omega
  · exact ready.2.2.1

theorem accepted_prologue_restores_body_ready (low high sp remaining frame : Nat)
    (ready : HiaPrivateCallStack.BodyReady low high sp remaining)
    (accepted : frame + 16 ≤ remaining) :
    HiaPrivateCallStack.BodyReady low high (sp - 16 - frame)
      (remaining - (frame + 16)) := by
  have entry := HiaPrivateCallStack.call_preserves_entry low high sp remaining ready
  have body := HiaPrivateCallStack.prologue_restores_reserve
    low high (sp - 8) remaining frame entry accepted
  have subtraction : sp - 8 - 8 - frame = sp - 16 - frame := by omega
  simpa only [subtraction] using body

/-- Bounds and separation only. A real local write additionally needs mapping
and permission facts such as those supplied by mapped_window_access. -/
theorem accepted_local_frame_is_below_saved_header
    (low high sp remaining frame address : Nat)
    (ready : HiaPrivateCallStack.BodyReady low high sp remaining)
    (accepted : frame + 16 ≤ remaining)
    (localByte : sp - 16 - frame ≤ address ∧ address < sp - 16) :
    low ≤ address ∧ address < high ∧
    ¬ (sp - 16 ≤ address ∧ address < sp) := by
  have entry := HiaPrivateCallStack.call_preserves_entry low high sp remaining ready
  have window := HiaPrivateCallStack.accepted_frame_is_mapped
    low high (sp - 8) remaining frame entry accepted
  omega

/-- These two local metadata words are below the two saved return words.
Their separation from return metadata does not prove their own integrity. -/
theorem accepted_metadata_windows_access (environment : Environment) (memory : Stack)
    (low high sp remaining frame : Nat)
    (ready : HiaPrivateCallStack.BodyReady low high sp remaining)
    (accepted : frame + 16 ≤ remaining) (header : 16 ≤ frame)
    (mapped : HiaPrivateCallStack.MappedReadWrite memory low high)
    (permissions : EnvironmentMatchesCells environment memory)
    (canonical : CanonicalInterval environment low high) :
    HiaPrivateCallReturn.Readable8 environment (sp - 32) ∧
    HiaPrivateCallReturn.Writable8 environment (sp - 32) ∧
    HiaPrivateCallReturn.Readable8 environment (sp - 24) ∧
    HiaPrivateCallReturn.Writable8 environment (sp - 24) ∧
    sp - 32 + 8 ≤ sp - 16 ∧ sp - 24 + 8 = sp - 16 := by
  have entry := HiaPrivateCallStack.call_preserves_entry low high sp remaining ready
  have windows := HiaPrivateCallStack.header_words_are_mapped
    low high (sp - 8) remaining frame entry accepted header
  have first := mapped_window_access environment memory low high (sp - 32)
    mapped permissions canonical (by omega) ready.2.2.1
  have second := mapped_window_access environment memory low high (sp - 24)
    mapped permissions canonical (by omega) ready.2.2.1
  refine ⟨first.1, first.2, second.1, second.2, ?_, ?_⟩
  · unfold HiaPrivateCallStack.BodyReady at ready
    omega
  · unfold HiaPrivateCallStack.BodyReady at ready
    omega

/-- These writes may change the local budget/output-pointer metadata itself.
Only the two return words at [frameBase, frameBase+16) are preserved here.
To preserve local metadata during a body, that body's footprint must separately
exclude [frameBase-16, frameBase); ordinary local-frame bounds do not suffice. -/
theorem metadata_writes_preserve_saved_words
    (memory : HiaPrivateCallReturn.Memory) (frameBase : Nat)
    (budgetBytes outputBytes : HiaPrivateCallReturn.Bytes8) (below : 16 ≤ frameBase) :
    let updated := HiaPrivateCallReturn.write8
      (HiaPrivateCallReturn.write8 memory (frameBase - 16) budgetBytes)
      (frameBase - 8) outputBytes
    HiaPrivateCallReturn.read8 updated frameBase = HiaPrivateCallReturn.read8 memory frameBase ∧
    HiaPrivateCallReturn.read8 updated (frameBase + 8) =
      HiaPrivateCallReturn.read8 memory (frameBase + 8) := by
  dsimp only
  constructor
  · rw [HiaPrivateCallReturn.read8_write8_disjoint _ (frameBase - 8) frameBase _ (by omega)]
    exact HiaPrivateCallReturn.read8_write8_disjoint _ (frameBase - 16) frameBase _ (by omega)
  · rw [HiaPrivateCallReturn.read8_write8_disjoint _ (frameBase - 8) (frameBase + 8) _ (by omega)]
    exact HiaPrivateCallReturn.read8_write8_disjoint _ (frameBase - 16) (frameBase + 8) _ (by omega)

/-- The old Option Cell write and the new byte write agree on an actually
present eight-byte window. Missing cells cannot be silently allocated. -/
theorem mapped_little_endian_store_projects (memory : Stack) (low high base word : Nat)
    (mapped : HiaPrivateCallStack.MappedReadWrite memory low high)
    (window : low ≤ base ∧ base + 8 ≤ high) :
    projectCells
      (HiaPrivateCallStack.storeEight memory base (HiaPrivateCallStack.littleEndianByte word)) =
    HiaPrivateCallReturn.write8 (projectCells memory) base (HiaPrivateCallReturn.encode64 word) := by
  funext address
  by_cases inside : base ≤ address ∧ address < base + 8
  · have inMapping : low ≤ address ∧ address < high := by omega
    obtain ⟨cell, present, _readable, _writable⟩ := mapped address inMapping
    simp [projectCells, HiaPrivateCallStack.storeEight, HiaPrivateCallStack.littleEndianByte,
      HiaPrivateCallReturn.write8, HiaPrivateCallReturn.encode64, inside, present]
  · simp [projectCells, HiaPrivateCallStack.storeEight,
      HiaPrivateCallReturn.write8, inside]

def unmappedEnvironment : Environment :=
  { canonical := fun _ => True, readable := fun _ => False,
    writable := fun _ => False, executable := fun _ => False,
    decodedAt := fun _ _ => False, longMode := true,
    shadowStackEnabled := false, alignmentCheckEnabled := false }

theorem numeric_body_ready_does_not_supply_mapping :
    HiaPrivateCallStack.BodyReady 4096 16384 8192 128 ∧
    ¬ HiaPrivateCallReturn.Readable8 unmappedEnvironment 8184 := by
  constructor
  · unfold HiaPrivateCallStack.BodyReady HiaPrivateCallStack.wordLimit
    decide
  · intro readable
    exact (readable 0 (by decide)).2

/-- This restores a numerical predicate for the caller's original allowance.
It does not prove that RDX or a packed-budget spill has that value on return. -/
theorem protected_return_restores_numeric_body_ready
    (caller body : HiaPrivateCallReturn.State) (writes : List HiaPrivateCallReturn.ByteWrite)
    (low high remaining : Nat)
    (ready : HiaPrivateCallStack.BodyReady low high caller.rsp remaining)
    (stackFits : 16 ≤ caller.rsp)
    (rbpFits : caller.rbp < HiaPrivateCallReturn.wordLimit)
    (returnFits : caller.rip + 5 < HiaPrivateCallReturn.wordLimit)
    (bodyFrame : body.rbp = caller.rsp - 16)
    (bodyMemory : body.memory = HiaPrivateCallReturn.applyWrites
      (HiaPrivateCallReturn.headerMemory caller) writes)
    (footprint : HiaPrivateCallReturn.AvoidsHeader writes (caller.rsp - 16)) :
    HiaPrivateCallStack.BodyReady low high
      (HiaPrivateCallReturn.retEffect (HiaPrivateCallReturn.leaveEffect body)).rsp remaining ∧
    (HiaPrivateCallReturn.retEffect (HiaPrivateCallReturn.leaveEffect body)).rbp = caller.rbp ∧
    (HiaPrivateCallReturn.retEffect (HiaPrivateCallReturn.leaveEffect body)).rip = caller.rip + 5 := by
  have restored := HiaPrivateCallReturn.protected_return_effect_restores caller body writes
    stackFits rbpFits returnFits bodyFrame bodyMemory footprint
  rw [restored.1]
  exact ⟨ready, restored.2.1, restored.2.2⟩

end HiaPrivateCallComposition

#print axioms HiaPrivateCallComposition.mapped_window_access
#print axioms HiaPrivateCallComposition.body_ready_call_window_access
#print axioms HiaPrivateCallComposition.accepted_saved_rbp_window_access
#print axioms HiaPrivateCallComposition.accepted_prologue_restores_body_ready
#print axioms HiaPrivateCallComposition.accepted_local_frame_is_below_saved_header
#print axioms HiaPrivateCallComposition.accepted_metadata_windows_access
#print axioms HiaPrivateCallComposition.metadata_writes_preserve_saved_words
#print axioms HiaPrivateCallComposition.mapped_little_endian_store_projects
#print axioms HiaPrivateCallComposition.numeric_body_ready_does_not_supply_mapping
#print axioms HiaPrivateCallComposition.protected_return_restores_numeric_body_ready

/-!
SOURCE-ONLY candidate outside the frozen 46-theorem CI input.
Uses HiaPrivateCallReturn's byte-memory operations and is intended to follow
that module. Active frames mean frames whose accepted entry initialization is
complete. Mapping, authenticated capabilities, instruction traces, preservation
of call-site RSP, and ISA refinement are separate premises.
-/
namespace HiaPrivateActiveFrames
abbrev ByteWrite := HiaPrivateCallReturn.ByteWrite
abbrev Memory := HiaPrivateCallReturn.Memory
def wordLimit : Nat := 18446744073709551616

structure Frame where
  base : Nat
  bytes : Nat
  deriving DecidableEq

structure Span where
  start : Nat
  bytes : Nat
  deriving DecidableEq

def spanEnd (span : Span) : Nat := span.start + span.bytes
def Covers (span : Span) (address : Nat) : Prop :=
  span.start ≤ address ∧ address < spanEnd span
def NoWrap (span : Span) : Prop :=
  span.start < wordLimit ∧ spanEnd span ≤ wordLimit
def localLow (frame : Frame) : Nat := frame.base - frame.bytes
def protectedLow (frame : Frame) : Nat := frame.base - 16
def protectedHigh (frame : Frame) : Nat := frame.base + 16
def FrameWellFormed (frame : Frame) : Prop :=
  16 ≤ frame.bytes ∧ frame.bytes ≤ frame.base ∧ frame.base + 16 < wordLimit
def LocalSpan (frame : Frame) (span : Span) : Prop :=
  localLow frame ≤ span.start ∧ spanEnd span ≤ protectedLow frame
def OutsideProtected (frame : Frame) (address : Nat) : Prop :=
  address < protectedLow frame ∨ protectedHigh frame ≤ address
def FramesSeparated (first second : Frame) : Prop :=
  first = second ∨ protectedHigh second ≤ localLow first ∨
    protectedHigh first ≤ localLow second
def ActiveSeparated (frames : List Frame) : Prop :=
  ∀ first, first ∈ frames → ∀ second, second ∈ frames → FramesSeparated first second
def AllFramesWellFormed (frames : List Frame) : Prop :=
  ∀ frame, frame ∈ frames → FrameWellFormed frame

/-- Newest first; this is a layout predicate, not an executed-call theorem. -/
def Descending : List Frame → Prop
  | [] => True
  | frame :: older =>
      (∀ parent, parent ∈ older → protectedHigh frame ≤ localLow parent) ∧ Descending older

def SafeAt (frames : List Frame) (address : Nat) : Prop :=
  ∀ frame, frame ∈ frames → OutsideProtected frame address
def SafeSpan (frames : List Frame) (span : Span) : Prop :=
  ∀ address, Covers span address → SafeAt frames address
def WritableSpan (writable : Nat → Prop) (span : Span) : Prop :=
  ∀ address, Covers span address → writable address
def SafeTrace (frames : List Frame) (writes : List ByteWrite) : Prop :=
  ∀ write, write ∈ writes → SafeAt frames write.address
def WritesIn (writes : List ByteWrite) (span : Span) : Prop :=
  ∀ write, write ∈ writes → Covers span write.address

theorem local_low_is_below_metadata (frame : Frame) (well : FrameWellFormed frame) :
    localLow frame ≤ protectedLow frame := by
  unfold FrameWellFormed localLow protectedLow at *
  omega

theorem accepted_frame_has_valid_geometry (low high sp remaining bytes : Nat)
    (ready : HiaPrivateCallStack.BodyReady low high sp remaining)
    (accepted : bytes + 16 ≤ remaining) (header : 16 ≤ bytes) :
    FrameWellFormed { base := sp - 16, bytes := bytes } := by
  unfold HiaPrivateCallStack.BodyReady HiaPrivateCallStack.wordLimit at ready
  unfold FrameWellFormed wordLimit
  dsimp only
  omega

/-- Real call-site RSP must be connected to localLow separately. -/
theorem call_layout_is_adjacent (parent child : Frame) (sp : Nat)
    (callSp : sp = localLow parent) (enough : 32 ≤ sp)
    (childBase : child.base = sp - 16) :
    protectedLow child = sp - 32 ∧ protectedHigh child = localLow parent := by
  unfold protectedLow protectedHigh
  omega

theorem descending_push (top : Frame) (older : List Frame) (child : Frame)
    (ordered : Descending (top :: older))
    (belowTop : protectedHigh child ≤ localLow top) :
    Descending (child :: top :: older) := by
  constructor
  · intro parent member
    rcases List.mem_cons.mp member with same | inOlder
    · subst parent
      exact belowTop
    · have belowParent := ordered.1 parent inOlder
      unfold protectedHigh localLow at *
      omega
  · exact ordered

theorem descending_implies_active_separation (frames : List Frame)
    (ordered : Descending frames) : ActiveSeparated frames := by
  revert ordered
  induction frames with
  | nil =>
    intro _ frame member
    cases member
  | cons top older ih =>
    intro ordered first firstMember second secondMember
    rcases List.mem_cons.mp firstMember with firstTop | firstOlder
    · subst first
      rcases List.mem_cons.mp secondMember with secondTop | secondOlder
      · subst second
        exact Or.inl rfl
      · exact Or.inr (Or.inr (ordered.1 second secondOlder))
    · rcases List.mem_cons.mp secondMember with secondTop | secondOlder
      · subst second
        exact Or.inr (Or.inl (ordered.1 first firstOlder))
      · exact ih ordered.2 first firstOlder second secondOlder

theorem local_span_no_wrap (frame : Frame) (span : Span)
    (well : FrameWellFormed frame) (owned : LocalSpan frame span) : NoWrap span := by
  unfold FrameWellFormed LocalSpan NoWrap protectedLow spanEnd at *
  omega

theorem owned_span_avoids_separated_frame (owner other : Frame) (span : Span)
    (otherWell : FrameWellFormed other)
    (owned : LocalSpan owner span) (separate : FramesSeparated owner other) :
    ∀ address, Covers span address → OutsideProtected other address := by
  intro address inSpan
  rcases separate with same | otherBelow | ownerBelow
  · subst other
    unfold LocalSpan Covers OutsideProtected spanEnd at *
    omega
  · unfold LocalSpan Covers OutsideProtected spanEnd at *
    omega
  · have bottom := local_low_is_below_metadata other otherWell
    unfold LocalSpan Covers OutsideProtected spanEnd protectedLow protectedHigh at *
    omega

theorem caller_owned_output_avoids_all_active_headers
    (frames : List Frame) (owner : Frame) (span : Span)
    (well : AllFramesWellFormed frames) (separated : ActiveSeparated frames)
    (ownerActive : owner ∈ frames) (owned : LocalSpan owner span) :
    NoWrap span ∧ SafeSpan frames span := by
  refine ⟨local_span_no_wrap owner span (well owner ownerActive) owned, ?_⟩
  intro address inSpan other otherActive
  exact owned_span_avoids_separated_frame owner other span (well other otherActive)
    owned (separated owner ownerActive other otherActive) address inSpan

def HeadersInside (stackLow stackHigh : Nat) (frames : List Frame) : Prop :=
  ∀ frame, frame ∈ frames →
    stackLow ≤ protectedLow frame ∧ protectedHigh frame ≤ stackHigh
def ExternalRootSeparated (stackLow stackHigh : Nat) (root : Span) : Prop :=
  spanEnd root ≤ stackLow ∨ stackHigh ≤ root.start

theorem external_root_avoids_all_active_headers
    (frames : List Frame) (root : Span) (stackLow stackHigh : Nat)
    (headers : HeadersInside stackLow stackHigh frames)
    (externalRoot : ExternalRootSeparated stackLow stackHigh root) :
    SafeSpan frames root := by
  intro address inRoot frame active
  have inside := headers frame active
  unfold Covers ExternalRootSeparated OutsideProtected spanEnd at *
  omega

def subspan (root : Span) (offset count : Nat) : Span :=
  { start := root.start + offset, bytes := count }

/-- A nonempty write is required: a zero-length one-past pointer at 2^64 is
not silently treated as a representable machine pointer. -/
theorem checked_subspan (root : Span) (offset count : Nat)
    (noWrap : NoWrap root) (positive : 0 < count) (fits : offset + count ≤ root.bytes) :
    NoWrap (subspan root offset count) ∧
    (∀ address, Covers (subspan root offset count) address → Covers root address) := by
  constructor
  · unfold NoWrap subspan spanEnd at *
    dsimp only at *
    omega
  · intro address inside
    unfold Covers subspan spanEnd at *
    dsimp only at *
    omega

theorem checked_store_retains_permissions_and_separation
    (frames : List Frame) (writable : Nat → Prop) (root : Span) (offset count : Nat)
    (noWrap : NoWrap root) (positive : 0 < count) (fits : offset + count ≤ root.bytes)
    (safeRoot : SafeSpan frames root) (mappedRoot : WritableSpan writable root) :
    NoWrap (subspan root offset count) ∧
    SafeSpan frames (subspan root offset count) ∧
    WritableSpan writable (subspan root offset count) := by
  have restricted := checked_subspan root offset count noWrap positive fits
  refine ⟨restricted.1, ?_, ?_⟩
  · intro address inside
    exact safeRoot address (restricted.2 address inside)
  · intro address inside
    exact mappedRoot address (restricted.2 address inside)

theorem bounded_trace_is_safe (frames : List Frame) (writes : List ByteWrite) (span : Span)
    (regionSafe : SafeSpan frames span) (footprint : WritesIn writes span) :
    SafeTrace frames writes := by
  intro write member
  exact regionSafe write.address (footprint write member)

/-- Supplies both old 16-byte footprints, including the local metadata words. -/
theorem strong_trace_supplies_both_header_footprints
    (frames : List Frame) (writes : List ByteWrite) (frame : Frame)
    (safe : SafeTrace frames writes) (active : frame ∈ frames) :
    HiaPrivateCallReturn.AvoidsHeader writes (frame.base - 16) ∧
    HiaPrivateCallReturn.AvoidsHeader writes frame.base := by
  constructor
  · intro write member
    have outside := safe write member frame active
    unfold OutsideProtected protectedLow protectedHigh at outside
    omega
  · intro write member
    have outside := safe write member frame active
    unfold OutsideProtected protectedLow protectedHigh at outside
    omega

theorem safe_trace_preserves_all_four_words
    (frames : List Frame) (writes : List ByteWrite) (frame : Frame) (memory : Memory)
    (well : FrameWellFormed frame) (safe : SafeTrace frames writes) (active : frame ∈ frames) :
    HiaPrivateCallReturn.read8 (HiaPrivateCallReturn.applyWrites memory writes) (frame.base - 16) =
      HiaPrivateCallReturn.read8 memory (frame.base - 16) ∧
    HiaPrivateCallReturn.read8 (HiaPrivateCallReturn.applyWrites memory writes) (frame.base - 8) =
      HiaPrivateCallReturn.read8 memory (frame.base - 8) ∧
    HiaPrivateCallReturn.read8 (HiaPrivateCallReturn.applyWrites memory writes) frame.base =
      HiaPrivateCallReturn.read8 memory frame.base ∧
    HiaPrivateCallReturn.read8 (HiaPrivateCallReturn.applyWrites memory writes) (frame.base + 8) =
      HiaPrivateCallReturn.read8 memory (frame.base + 8) := by
  have footprints := strong_trace_supplies_both_header_footprints frames writes frame safe active
  have locals := HiaPrivateCallReturn.applyWrites_preserves_saved_words
    writes memory (frame.base - 16) footprints.1
  have saved := HiaPrivateCallReturn.applyWrites_preserves_saved_words
    writes memory frame.base footprints.2
  have shift : frame.base - 16 + 8 = frame.base - 8 := by
    unfold FrameWellFormed at well
    omega
  rw [shift] at locals
  exact ⟨locals.1, locals.2, saved.1, saved.2⟩

def callerFrame : Frame := { base := 8192, bytes := 512 }
def calleeFrame : Frame := { base := 7664, bytes := 128 }
def legalCallerOutput : Span := { start := 8000, bytes := 16 }
def aliasedBudgetRoot : Span := { start := 8176, bytes := 8 }

theorem checking_only_callee_header_misses_ancestor :
    protectedHigh calleeFrame = localLow callerFrame ∧
    OutsideProtected calleeFrame 8192 ∧ ¬ OutsideProtected callerFrame 8192 := by
  unfold protectedHigh localLow OutsideProtected protectedLow callerFrame calleeFrame
  decide

theorem checking_only_return_words_misses_budget :
    (8176 < callerFrame.base ∨ callerFrame.base + 16 ≤ 8176) ∧
    ¬ OutsideProtected callerFrame 8176 := by
  unfold OutsideProtected protectedLow protectedHigh callerFrame
  decide

theorem bounds_and_writability_do_not_authorize_metadata_alias :
    NoWrap aliasedBudgetRoot ∧ Covers aliasedBudgetRoot 8176 ∧
    WritableSpan (fun _ => True) aliasedBudgetRoot ∧
    ¬ OutsideProtected callerFrame 8176 := by
  refine ⟨?_, ?_, ?_, ?_⟩
  · unfold NoWrap spanEnd aliasedBudgetRoot wordLimit
    decide
  · unfold Covers spanEnd aliasedBudgetRoot
    decide
  · intro _ _
    trivial
  · unfold OutsideProtected protectedLow protectedHigh callerFrame
    decide

/-- A legitimate result buffer can be inside the private stack while avoiding
both active frames' four-word protected intervals. -/
theorem legal_caller_output_is_inside_stack_and_separated :
    LocalSpan callerFrame legalCallerOutput ∧ NoWrap legalCallerOutput ∧
    (4096 ≤ legalCallerOutput.start ∧ spanEnd legalCallerOutput ≤ 8208) ∧
    SafeSpan [calleeFrame, callerFrame] legalCallerOutput := by
  refine ⟨?_, ?_, ?_, ?_⟩
  · unfold LocalSpan localLow protectedLow callerFrame legalCallerOutput spanEnd
    decide
  · unfold NoWrap wordLimit spanEnd legalCallerOutput
    decide
  · unfold legalCallerOutput spanEnd
    decide
  · intro address inOutput frame active
    change 8000 ≤ address ∧ address < 8016 at inOutput
    rcases List.mem_cons.mp active with callee | caller
    · subst frame
      change address < 7648 ∨ 7680 ≤ address
      omega
    · have same := List.mem_singleton.mp caller
      subst frame
      change address < 8176 ∨ 8208 ≤ address
      omega

end HiaPrivateActiveFrames

#print axioms HiaPrivateActiveFrames.local_low_is_below_metadata
#print axioms HiaPrivateActiveFrames.accepted_frame_has_valid_geometry
#print axioms HiaPrivateActiveFrames.call_layout_is_adjacent
#print axioms HiaPrivateActiveFrames.descending_push
#print axioms HiaPrivateActiveFrames.descending_implies_active_separation
#print axioms HiaPrivateActiveFrames.local_span_no_wrap
#print axioms HiaPrivateActiveFrames.owned_span_avoids_separated_frame
#print axioms HiaPrivateActiveFrames.caller_owned_output_avoids_all_active_headers
#print axioms HiaPrivateActiveFrames.external_root_avoids_all_active_headers
#print axioms HiaPrivateActiveFrames.checked_subspan
#print axioms HiaPrivateActiveFrames.checked_store_retains_permissions_and_separation
#print axioms HiaPrivateActiveFrames.bounded_trace_is_safe
#print axioms HiaPrivateActiveFrames.strong_trace_supplies_both_header_footprints
#print axioms HiaPrivateActiveFrames.safe_trace_preserves_all_four_words
#print axioms HiaPrivateActiveFrames.checking_only_callee_header_misses_ancestor
#print axioms HiaPrivateActiveFrames.checking_only_return_words_misses_budget
#print axioms HiaPrivateActiveFrames.bounds_and_writability_do_not_authorize_metadata_alias
#print axioms HiaPrivateActiveFrames.legal_caller_output_is_inside_stack_and_separated

/-!
SOURCE-ONLY parameter and private-call scratch bridge, outside the three
original 46-declaration CI inputs. The original 18 mathematical statements are
retained. Source003 made explicit predicate reductions in counterexample
proofs and renamed an unused binder; original proof bytes are not claimed to
be unchanged. No Lean execution has checked these 26 statements. This source004
revision changes this historical comment only.

The actual parser interns names into consecutive inventory indices; these
lemmas require the numerical index/inventory relation, not vN spellings.
Connecting those source predicates and byte templates to all real machine
instructions remains open. RSP=P at each call, genuine external borrow roots,
mapping stability and the active-frame invariant are explicit obligations.
-/
namespace HiaPrivateActiveFrames

def inventoryFrameBytes (count : Nat) : Nat := 16 * (count + 1) + 640

def parameterPair (frame : Frame) (index : Nat) : Span :=
  { start := frame.base - 32 - 16 * index, bytes := 16 }

def callArgumentArea (frame : Frame) (arity : Nat) : Span :=
  { start := localLow frame, bytes := 16 * arity }

def callResultWord (frame : Frame) : Span :=
  { start := localLow frame + 512, bytes := 8 }

theorem inventory_frame_bounds (count : Nat)
    (nonempty : 1 ≤ count) (capacity : count ≤ 2048) :
    672 ≤ inventoryFrameBytes count ∧ inventoryFrameBytes count ≤ 33424 := by
  unfold inventoryFrameBytes
  omega

/-- The entire 16-byte pair is above the reserved 640-byte scratch area and
below the two metadata words. The inclusive right inequality denotes the end
of a half-open interval, so equality at B-16 is allowed. -/
theorem parameter_pair_geometry (frame : Frame) (count index : Nat)
    (layout : frame.bytes = inventoryFrameBytes count)
    (indexFits : index < count) (frameFits : frame.bytes ≤ frame.base) :
    localLow frame + 640 ≤ (parameterPair frame index).start ∧
    spanEnd (parameterPair frame index) ≤ protectedLow frame := by
  unfold inventoryFrameBytes at layout
  unfold localLow parameterPair spanEnd protectedLow
  dsimp only
  omega

theorem parameter_pair_is_local (frame : Frame) (count index : Nat)
    (layout : frame.bytes = inventoryFrameBytes count)
    (indexFits : index < count) (frameFits : frame.bytes ≤ frame.base) :
    LocalSpan frame (parameterPair frame index) := by
  have geometry := parameter_pair_geometry frame count index layout indexFits frameFits
  unfold LocalSpan
  exact ⟨by omega, geometry.2⟩

theorem parameter_pair_safe_for_active_frames
    (frames : List Frame) (frame : Frame) (count index : Nat)
    (well : AllFramesWellFormed frames) (separated : ActiveSeparated frames)
    (active : frame ∈ frames) (layout : frame.bytes = inventoryFrameBytes count)
    (indexFits : index < count) :
    NoWrap (parameterPair frame index) ∧ SafeSpan frames (parameterPair frame index) := by
  have frameWell := well frame active
  have frameFits : frame.bytes ≤ frame.base := frameWell.2.1
  exact caller_owned_output_avoids_all_active_headers frames frame
    (parameterPair frame index) well separated active
    (parameter_pair_is_local frame count index layout indexFits frameFits)

/-- The second half is the actual length-slot address used by store_var.
The subtraction identity is proved only under inventory/frame-fit premises. -/
theorem parameter_length_word_address (frame : Frame) (count index : Nat)
    (layout : frame.bytes = inventoryFrameBytes count)
    (indexFits : index < count) (frameFits : frame.bytes ≤ frame.base) :
    (subspan (parameterPair frame index) 8 8).start =
      frame.base - 24 - 16 * index := by
  unfold inventoryFrameBytes at layout
  unfold subspan parameterPair
  dsimp only
  omega

theorem parameter_words_inherit_checked_contract
    (frames : List Frame) (writable : Nat → Prop) (frame : Frame) (index : Nat)
    (noWrap : NoWrap (parameterPair frame index))
    (safe : SafeSpan frames (parameterPair frame index))
    (mapped : WritableSpan writable (parameterPair frame index)) :
    (NoWrap (subspan (parameterPair frame index) 0 8) ∧
     SafeSpan frames (subspan (parameterPair frame index) 0 8) ∧
     WritableSpan writable (subspan (parameterPair frame index) 0 8)) ∧
    (NoWrap (subspan (parameterPair frame index) 8 8) ∧
     SafeSpan frames (subspan (parameterPair frame index) 8 8) ∧
     WritableSpan writable (subspan (parameterPair frame index) 8 8)) := by
  constructor
  · apply checked_store_retains_permissions_and_separation frames writable
      (parameterPair frame index) 0 8 noWrap (by decide)
    · change 0 + 8 ≤ 16
      decide
    · exact safe
    · exact mapped
  · apply checked_store_retains_permissions_and_separation frames writable
      (parameterPair frame index) 8 8 noWrap (by decide)
    · change 8 + 8 ≤ 16
      decide
    · exact safe
    · exact mapped

/-- The emitter stages at most sixteen 16-byte arguments at P=B-F, and sets
RSI to P+512 for one 8-byte scalar result. Both regions are local and precede
the SSA slot area at P+640. This is layout, not an actual-RSP theorem. -/
theorem private_call_staging_result_layout
    (frame : Frame) (count arity : Nat)
    (layout : frame.bytes = inventoryFrameBytes count)
    (_nonempty : 1 ≤ count) (arityFits : arity ≤ 16)
    (frameFits : frame.bytes ≤ frame.base) :
    LocalSpan frame (callArgumentArea frame arity) ∧
    LocalSpan frame (callResultWord frame) ∧
    spanEnd (callArgumentArea frame arity) ≤ (callResultWord frame).start ∧
    spanEnd (callResultWord frame) ≤ localLow frame + 640 := by
  unfold inventoryFrameBytes at layout
  unfold LocalSpan callArgumentArea callResultWord spanEnd localLow protectedLow
  dsimp only
  omega

theorem private_call_output_safe_for_active_frames
    (frames : List Frame) (frame : Frame) (count : Nat)
    (well : AllFramesWellFormed frames) (separated : ActiveSeparated frames)
    (active : frame ∈ frames) (layout : frame.bytes = inventoryFrameBytes count)
    (nonempty : 1 ≤ count) :
    NoWrap (callResultWord frame) ∧ SafeSpan frames (callResultWord frame) := by
  have frameWell := well frame active
  have frameFits : frame.bytes ≤ frame.base := frameWell.2.1
  have geometry := private_call_staging_result_layout frame count 0
    layout nonempty (by decide) frameFits
  exact caller_owned_output_avoids_all_active_headers frames frame
    (callResultWord frame) well separated active geometry.2.1

end HiaPrivateActiveFrames

#print axioms HiaPrivateActiveFrames.inventory_frame_bounds
#print axioms HiaPrivateActiveFrames.parameter_pair_geometry
#print axioms HiaPrivateActiveFrames.parameter_pair_is_local
#print axioms HiaPrivateActiveFrames.parameter_pair_safe_for_active_frames
#print axioms HiaPrivateActiveFrames.parameter_length_word_address
#print axioms HiaPrivateActiveFrames.parameter_words_inherit_checked_contract
#print axioms HiaPrivateActiveFrames.private_call_staging_result_layout
#print axioms HiaPrivateActiveFrames.private_call_output_safe_for_active_frames

/-!
SOURCE-ONLY ABI composition after the separately supplied active-frame model.

The three write classes are geometric/provenance obligations for a real trace:
younger stack storage below the current body's stack pointer, checked local
storage belonging to a live frame, and authenticated external buffer roots.
They are used to derive protected-byte integrity; that integrity is not an
assumption of the composition theorem. They do not themselves prove mapping,
address provenance, instruction decoding, or that a real body has this trace.

The actual retained entries spill the accepted RDX budget at RBP-16 and the RSI
output pointer at RBP-8. Each ordinary E8 prelude reloads RDX from the first
word. The return suffix instead reloads the output pointer into RDX from the
second word and stores one scalar there. No callee-saved RDX rule is asserted.
These definitions describe the value projection of those loads/stores; their
connection to fetched instruction bytes remains a refinement obligation.
-/
namespace HiaPrivateSpillReload
open HiaPrivateActiveFrames

def ClassifiedAddress (current : Frame) (older : List Frame)
    (stackLow stackHigh address : Nat) : Prop :=
  address < localLow current ∨
  (∃ owner, owner ∈ current :: older ∧
    ∃ span, LocalSpan owner span ∧ Covers span address) ∨
  (∃ root, ExternalRootSeparated stackLow stackHigh root ∧ Covers root address)

def ClassifiedTrace (current : Frame) (older : List Frame)
    (stackLow stackHigh : Nat) (writes : List ByteWrite) : Prop :=
  ∀ write, write ∈ writes → ClassifiedAddress current older stackLow stackHigh write.address

/-- This includes a younger callee's initial header writes. They occur below
the older current frame's local low bound before the new frame is added to the
active list. Permission and lower stack bounds remain separate obligations. -/
theorem younger_writes_avoid_active_protected
    (current : Frame) (older : List Frame) (address : Nat)
    (well : AllFramesWellFormed (current :: older))
    (ordered : Descending (current :: older)) (below : address < localLow current) :
    SafeAt (current :: older) address := by
  intro frame active
  have localBelow := local_low_is_below_metadata frame (well frame active)
  rcases List.mem_cons.mp active with same | olderMember
  · subst frame
    apply Or.inl
    omega
  · have higher := ordered.1 frame olderMember
    apply Or.inl
    unfold localLow protectedLow protectedHigh at *
    omega

theorem classified_trace_is_safe
    (current : Frame) (older : List Frame) (stackLow stackHigh : Nat)
    (writes : List ByteWrite)
    (well : AllFramesWellFormed (current :: older))
    (ordered : Descending (current :: older))
    (headers : HeadersInside stackLow stackHigh (current :: older))
    (classified : ClassifiedTrace current older stackLow stackHigh writes) :
    SafeTrace (current :: older) writes := by
  have separated := descending_implies_active_separation (current :: older) ordered
  intro write member
  rcases classified write member with younger | localWrite | external
  · exact younger_writes_avoid_active_protected current older write.address well ordered younger
  · obtain ⟨owner, active, span, owned, inside⟩ := localWrite
    have safe := caller_owned_output_avoids_all_active_headers
      (current :: older) owner span well separated active owned
    exact safe.2 write.address inside
  · obtain ⟨root, separate, inside⟩ := external
    exact external_root_avoids_all_active_headers (current :: older) root
      stackLow stackHigh headers separate write.address inside

def spillMetadata (memory : Memory) (base budget output : Nat) : Memory :=
  HiaPrivateCallReturn.write8
    (HiaPrivateCallReturn.write8 memory (base - 16) (HiaPrivateCallReturn.encode64 budget))
    (base - 8) (HiaPrivateCallReturn.encode64 output)

def reloadBudget (memory : Memory) (base : Nat) : Nat :=
  HiaPrivateCallReturn.decode64 (HiaPrivateCallReturn.read8 memory (base - 16))

def reloadOutput (memory : Memory) (base : Nat) : Nat :=
  HiaPrivateCallReturn.decode64 (HiaPrivateCallReturn.read8 memory (base - 8))

theorem spill_initializes_two_words (memory : Memory) (base budget output : Nat)
    (below : 16 ≤ base) :
    HiaPrivateCallReturn.read8 (spillMetadata memory base budget output) (base - 16) =
      HiaPrivateCallReturn.encode64 budget ∧
    HiaPrivateCallReturn.read8 (spillMetadata memory base budget output) (base - 8) =
      HiaPrivateCallReturn.encode64 output := by
  have apart : base - 16 + 8 ≤ base - 8 := by omega
  have first := HiaPrivateCallReturn.read8_write8_disjoint
    (HiaPrivateCallReturn.write8 memory (base - 16) (HiaPrivateCallReturn.encode64 budget))
    (base - 8) (base - 16) (HiaPrivateCallReturn.encode64 output) (Or.inr apart)
  unfold spillMetadata
  constructor
  · exact first.trans (HiaPrivateCallReturn.read8_write8
      memory (base - 16) (HiaPrivateCallReturn.encode64 budget))
  · exact HiaPrivateCallReturn.read8_write8
      (HiaPrivateCallReturn.write8 memory (base - 16) (HiaPrivateCallReturn.encode64 budget))
      (base - 8) (HiaPrivateCallReturn.encode64 output)

theorem classified_body_reloads_spilled_values
    (current : Frame) (older : List Frame) (stackLow stackHigh : Nat)
    (memory : Memory) (writes : List ByteWrite) (budget output : Nat)
    (well : AllFramesWellFormed (current :: older))
    (ordered : Descending (current :: older))
    (headers : HeadersInside stackLow stackHigh (current :: older))
    (classified : ClassifiedTrace current older stackLow stackHigh writes)
    (budgetFits : budget < HiaPrivateCallReturn.wordLimit)
    (outputFits : output < HiaPrivateCallReturn.wordLimit) :
    let after := HiaPrivateCallReturn.applyWrites
      (spillMetadata memory current.base budget output) writes
    reloadBudget after current.base = budget ∧ reloadOutput after current.base = output := by
  have active : current ∈ current :: older := by simp
  have currentWell := well current active
  have below : 16 ≤ current.base := by
    unfold FrameWellFormed at currentWell
    omega
  have safe := classified_trace_is_safe current older stackLow stackHigh writes
    well ordered headers classified
  have preserved := safe_trace_preserves_all_four_words (current :: older) writes current
    (spillMetadata memory current.base budget output) currentWell safe active
  have initial := spill_initializes_two_words memory current.base budget output below
  dsimp only
  unfold reloadBudget reloadOutput
  constructor
  · rw [preserved.1, initial.1]
    exact HiaPrivateCallReturn.decode_encode64 budget budgetFits
  · rw [preserved.2.1, initial.2]
    exact HiaPrivateCallReturn.decode_encode64 output outputFits

/-- A subsequent E8 prelude recovers the parent's stored budget, independently
of any value left in RDX by the preceding callee's return suffix. Guard
acceptance is characterized exactly; it is not assumed for every call. -/
theorem reloaded_budget_exact_guard_and_debit
    (current : Frame) (older : List Frame) (stackLow stackHigh : Nat)
    (memory : Memory) (writes : List ByteWrite) (remaining depth childFrame output : Nat)
    (well : AllFramesWellFormed (current :: older))
    (ordered : Descending (current :: older))
    (headers : HeadersInside stackLow stackHigh (current :: older))
    (classified : ClassifiedTrace current older stackLow stackHigh writes)
    (stackBound : remaining ≤ 6291456) (depthBound : depth < 512)
    (outputFits : output < HiaPrivateCallReturn.wordLimit) :
    let after := HiaPrivateCallReturn.applyWrites
      (spillMetadata memory current.base (HiaPrivateCallStack.packBudget remaining depth) output) writes
    let rdx := reloadBudget after current.base
    ((rdx % 512 ≠ 0 ∧ HiaPrivateCallStack.frameCharge childFrame ≤ rdx) ↔
      (1 ≤ depth ∧ childFrame + 16 ≤ remaining)) ∧
    ((1 ≤ depth ∧ childFrame + 16 ≤ remaining) →
      rdx - HiaPrivateCallStack.frameCharge childFrame =
        HiaPrivateCallStack.packBudget (remaining - (childFrame + 16)) (depth - 1)) := by
  have budgetFits := HiaPrivateCallStack.budget_fits_u64 remaining depth stackBound depthBound
  have reloaded := classified_body_reloads_spilled_values current older stackLow stackHigh
    memory writes (HiaPrivateCallStack.packBudget remaining depth) output
    well ordered headers classified budgetFits outputFits
  dsimp only
  rw [reloaded.1]
  constructor
  · exact HiaPrivateCallStack.packed_guard_exact remaining depth childFrame depthBound
  · intro accepted
    exact HiaPrivateCallStack.packed_debit_exact remaining depth childFrame accepted.1 accepted.2

/-- The one scalar result is written in the owning caller's reserved scratch
word at P+512. The proof derives byte exclusion from frame layout and active
separation, rather than assuming that the write preserves protected metadata. -/
theorem result_word_preserves_active_protected_byte
    (frames : List Frame) (owner frame : Frame) (count address : Nat)
    (memory : Memory) (value : HiaPrivateCallReturn.Bytes8)
    (well : AllFramesWellFormed frames) (separated : ActiveSeparated frames)
    (ownerActive : owner ∈ frames) (frameActive : frame ∈ frames)
    (layout : owner.bytes = inventoryFrameBytes count) (nonempty : 1 ≤ count)
    (inside : protectedLow frame ≤ address ∧ address < protectedHigh frame) :
    HiaPrivateCallReturn.write8 memory (callResultWord owner).start value address =
      memory address := by
  have safe := private_call_output_safe_for_active_frames frames owner count
    well separated ownerActive layout nonempty
  apply HiaPrivateCallReturn.write8_outside
  by_cases before : address < (callResultWord owner).start
  · exact Or.inl before
  · by_cases after : (callResultWord owner).start + 8 ≤ address
    · exact Or.inr after
    · have inResult : Covers (callResultWord owner) address := by
        change localLow owner + 512 ≤ address ∧ address < localLow owner + 512 + 8
        change ¬ (address < localLow owner + 512) at before
        change ¬ (localLow owner + 512 + 8 ≤ address) at after
        omega
      have outside := safe.2 address inResult frame frameActive
      unfold OutsideProtected at outside
      omega

/-- A returned RDX containing an output address need not equal the stored
budget. The next call must load the first metadata word again. -/
theorem return_rdx_role_counterexample :
    reloadBudget (spillMetadata (fun _ => 0) 8192 513 7680) 8192 = 513 ∧
    reloadOutput (spillMetadata (fun _ => 0) 8192 513 7680) 8192 = 7680 ∧
    513 ≠ 7680 := by
  have initialized := spill_initializes_two_words (fun _ => 0) 8192 513 7680 (by decide)
  unfold reloadBudget reloadOutput
  rw [initialized.1, initialized.2,
    HiaPrivateCallReturn.decode_encode64 513 (by decide),
    HiaPrivateCallReturn.decode_encode64 7680 (by decide)]
  decide

end HiaPrivateSpillReload

#print axioms HiaPrivateSpillReload.younger_writes_avoid_active_protected
#print axioms HiaPrivateSpillReload.classified_trace_is_safe
#print axioms HiaPrivateSpillReload.spill_initializes_two_words
#print axioms HiaPrivateSpillReload.classified_body_reloads_spilled_values
#print axioms HiaPrivateSpillReload.reloaded_budget_exact_guard_and_debit
#print axioms HiaPrivateSpillReload.result_word_preserves_active_protected_byte
#print axioms HiaPrivateSpillReload.return_rdx_role_counterexample
