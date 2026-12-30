import Lean.Elab.Tactic.Omega
import DualValues

set_option autoImplicit false
namespace HiaDual

/- Offsets below are relative to a successful 52 MiB mapping. Endpoints
   are exclusive. The ordinary single-source route is not live here. -/

theorem layout :
    readRequest = inputLimit + 1 ∧ inputLimit ≤ machineAt ∧
    machineAt + machineSkip + machineSize ≤ emitTemp ∧
    emitTemp + emitWork ≤ objectAt ∧ objectAt + objectSize ≤ packTemp ∧
    packTemp + packWork ≤ linkAt ∧ linkAt + capacity ≤ imageAt ∧
    imageAt + imageSize ≤ linkTemp ∧ linkTemp + linkWork ≤ stateAt ∧
    stateAt + 16 ≤ normalizedAt ∧ normalizedAt + normalSize ≤ normalTemp ∧
    normalTemp + normalWork ≤ arena ∧ arena = 52 * 2^20 := by decide

inductive Version where
  | old | prior | dual | cross
  deriving DecidableEq

def wireTag : Version → Nat
  | .old => tagOld
  | .prior => tagNew
  | .dual => tagDual
  | .cross => tagCross

def expected : Version → Nat
  | .old => oldCount
  | .prior => newCount
  | .dual => dualCount
  | .cross => newCount

def sources : Version → Nat
  | .old => 13
  | .prior => 16
  | .dual => 18
  | .cross => 16

def choose (n : Nat) : Option Version :=
  if n = tagOld then some .old else if n = tagNew then some .prior else
  if n = tagDual then some .dual else if n = tagCross then some .cross else none

def selectCount (tag : Nat) :=
  let d := tag / 2^56 % 256
  if d = cmpThree then dualCount else if d = cmpOne then oldCount else newCount

def selectPacker (tag : Nat) :=
  let d := tag / 2^56 % 256
  if d = cmpOld then packOld else if d = cmpPrior then packPrior else
  if d = cmpCross then packCross else packNew

def protocol : Version → Nat × Nat
  | .old => (0x3130444c42414948, 0x35304c4b58414948)
  | .prior => (0x3230444c42414948, 0x36304c4b58414948)
  | .dual => (0x3330444c42414948, 0x37304c4b58414948)
  | .cross => (0x3430535243414948, 0x3130535243414948)

theorem version_binding (v : Version) :
    selectCount (wireTag v) = expected v ∧ expected v = sources v + 1 ∧
    (wireTag v, selectPacker (wireTag v)) = protocol v ∧
    choose (wireTag v) = some v := by
  cases v <;> decide

theorem exact_selection (n : Nat) (v : Version) :
    choose n = some v ↔ n = wireTag v := by
  constructor
  · unfold choose
    intro h
    split at h
    · cases h
      assumption
    split at h
    · cases h
      assumption
    split at h
    · cases h
      assumption
    split at h
    · cases h
      assumption
    contradiction
  · intro h
    rw [h]
    exact (version_binding v).2.2.2

theorem packer_unique (x y : Version)
    (same : selectPacker (wireTag x) = selectPacker (wireTag y)) : x = y := by
  revert same
  cases x <;> cases y <;> decide

theorem fixed_input_bound : sourceMax = 2^20 ∧ inputLimit = 8 * 2^20 ∧
    smallLimit = 2^20 ∧ first = 8 ∧ stateAt = 48 * 2^20 := by decide

theorem shape :
    fieldBytes = 8 ∧ first = 8 ∧ machineSkip = packHeader ∧
    packSkip = packHeader ∧ objectHeader = 8 ∧ initialBytes = 32 + nameLen ∧
    fieldBytes = cursorDelta ∧ fieldBytes = remainingDelta ∧
    oldCount = 14 ∧ newCount = 17 ∧
    normalMax ≤ normalSize ∧ machineMax ≤ machineSize ∧ objectMax ≤ objectSize ∧
    imageMax ≤ imageSize := by decide

/-- The read-ahead byte detecting excess input is only live before state initialization. -/
theorem read_ahead {cur n : Nat} (hc : cur ≤ inputLimit)
    (hn : n ≤ readRequest - cur) :
    cur + n ≤ arena ∧ cur + n ≤ stateAt ∧
    (cur + n ≤ machineAt ∨ cur + n = inputLimit + 1) := by
  simp only [readRequest, inputLimit, arena, stateAt, machineAt] at *
  omega

/-- From the three checks performed before advancing to the next length. -/
def SourceGuard (lim cur n : Nat) : Prop :=
  cur ≤ lim ∧ fieldBytes ≤ lim - cur ∧ n ≤ lim - cur - fieldBytes ∧
  n ≤ sourceMax ∧ 0 < n

theorem consume {lim cur n : Nat} (hl : lim ≤ inputLimit) (h : SourceGuard lim cur n) :
    cur + fieldBytes ≤ lim ∧ cur + fieldBytes < cur + fieldBytes + n ∧
    cur + fieldBytes + n ≤ lim ∧ cur + fieldBytes + n ≤ stateAt ∧
    cur < cur + fieldBytes + n := by
  unfold SourceGuard at h
  simp only [inputLimit, fieldBytes, stateAt] at *
  omega

theorem pack_input {len : Nat} (h : len ≤ machineMax) :
    len + packSkip < 2^32 ∧ machineAt + len + packSkip ≤ emitTemp ∧
    machineAt + packHeader = machineAt + machineSkip := by
  refine ⟨?_, ?_, rfl⟩
  all_goals
    simp only [machineAt, machineMax, emitTemp, packSkip] at *
    omega

/-- The untrusted object length is checked before the cumulative comparison. -/
theorem checked_sum {used len : Nat} (a : used ≤ capacity) (b : len ≤ objectMax) :
    used + len + objectHeader < 2^64 ∧
    (used + len + objectHeader) % (2^64) = used + len + objectHeader := by
  have bound : used + len + objectHeader < 2^64 := by
    simp only [capacity, objectMax, objectHeader] at *
    omega
  exact ⟨bound, Nat.mod_eq_of_lt bound⟩

def ObjectGuard (used n : Nat) : Prop :=
  0 < n ∧ n ≤ objectMax ∧ used + n + objectHeader ≤ capacity

theorem append_object {used len : Nat} (h : ObjectGuard used len) :
    objectAt + len ≤ packTemp ∧
    linkAt + used + objectHeader + len ≤ imageAt ∧
    used < used + len + objectHeader ∧ used + len + objectHeader ≤ capacity := by
  unfold ObjectGuard at h
  simp only [objectAt, objectMax, packTemp, linkAt, imageAt, objectHeader, capacity] at *
  omega

theorem pointer {base off len : Nat}
    (hm : base + arena < 2^64) (hr : off + len ≤ arena) :
    base + off + len < 2^64 ∧
    (base + off + len) % (2^64) = base + off + len := by
  have bound : base + off + len < 2^64 := by omega
  exact ⟨bound, Nat.mod_eq_of_lt bound⟩

/-- One execution of the accepted packaging loop, abstracting each kernel by
    its returned byte count. The start object has no source field. -/
inductive Packed (v : Version) (lim : Nat) : Nat → Nat → Nat → Prop where
  | start {n : Nat} (header : first ≤ lim) (h : ObjectGuard initialBytes n) :
      Packed v lim 1 first (initialBytes + n + objectHeader)
  | more {k cur used n size : Nat}
      (prev : Packed v lim k cur used) (go : k < expected v)
      (take : SourceGuard lim cur n) (append : ObjectGuard used size) :
      Packed v lim (k+1) (cur + fieldBytes + n) (used + size + objectHeader)

theorem packed_invariant {v : Version} {lim k cur used : Nat} (hl : lim ≤ inputLimit)
    (p : Packed v lim k cur used) :
    1 ≤ k ∧ k ≤ expected v ∧ first + 9*(k-1) ≤ cur ∧ cur ≤ lim ∧ cur ≤ inputLimit ∧
    initialBytes + 9*k ≤ used ∧ used ≤ capacity := by
  induction p with
  | start header h =>
    unfold ObjectGuard at h
    have hv := (version_binding v).2.1
    simp only [objectHeader, first] at *
    omega
  | more prev go take append ih =>
    unfold ObjectGuard at append
    unfold SourceGuard at take
    simp only [objectHeader, fieldBytes] at *
    omega

theorem decreasing {v : Version} {lim k cur used : Nat} (hl : lim ≤ inputLimit)
    (p : Packed v lim k cur used) (go : k < expected v) :
    expected v - (k+1) < expected v - k ∧ k + 1 < 2^64 := by
  have hk := packed_invariant hl p
  have hmax : expected v ≤ 19 := by cases v <;> decide
  omega

/-- The done branch and final cursor equality exclude trailing data and
    require all source records of the selected version plus one startup object. -/
theorem finished {v : Version} {lim k cur used : Nat} (hl : lim ≤ inputLimit)
    (p : Packed v lim k cur used) (done : ¬ k < expected v) (allBytes : cur = lim) :
    k = selectCount (wireTag v) ∧ k - 1 = sources v ∧ 8 + 9 * sources v ≤ lim ∧
    linkAt + used ≤ imageAt ∧ 41 + 9 * (sources v + 1) ≤ used := by
  have h := packed_invariant hl p
  have hs := (version_binding v).2.1
  rw [(version_binding v).1]
  simp only [first, initialBytes, linkAt, capacity, imageAt] at *
  omega

theorem output {n : Nat} (lo : imageMin ≤ n) (hi : n ≤ imageMax) :
    imageAt < imageAt + n ∧ imageAt + n ≤ linkTemp ∧ n < 2^32 := by
  simp only [imageMin, imageMax, imageAt, linkTemp] at *
  omega

/-- Abstract the copy into the link request as a half-open range update. -/
def storeRange (old data : Nat → UInt8) (offset n : Nat) (i : Nat) : UInt8 :=
  if offset ≤ i ∧ i < offset + n then data (i-offset) else old i

theorem prefix_preserved (old data : Nat → UInt8) {used len i : Nat}
    (previous : i < linkAt + used) :
    storeRange old data (linkAt + used) (objectHeader + len) i = old i := by
  unfold storeRange
  exact if_neg (by omega)

theorem outside_link_preserved (old data : Nat → UInt8) {used len i : Nat}
    (h : ObjectGuard used len) (outside : i < linkAt ∨ imageAt ≤ i) :
    storeRange old data (linkAt + used) (objectHeader + len) i = old i := by
  have hb := append_object h
  unfold storeRange
  exact if_neg (by omega)

theorem object_payload (old data : Nat → UInt8) {used len j : Nat} (h : j < len) :
    storeRange old data (linkAt + used) (objectHeader + len) (linkAt + used + objectHeader + j)
      = data (objectHeader + j) := by
  unfold storeRange
  rw [if_pos (by omega)]
  congr 1
  omega

theorem normalized_input {lim cur n : Nat} (hl : lim ≤ inputLimit) (h : SourceGuard lim cur n) :
    n ≤ 1048576 ∧ cur + fieldBytes + n ≤ normalizedAt ∧
    lim - (cur + fieldBytes + n) < lim - cur := by
  have hs := consume hl h
  unfold SourceGuard at h
  simp only [sourceMax, stateAt, normalizedAt] at *
  omega

/-- Each repeated load agrees with the earlier store or requested output address. -/
theorem consistent_addresses :
    normalRead = normalizedAt ∧ packRead = machineAt ∧ countAt = stateAt ∧
    stateRead = stateAt ∧ linkWrite = linkAt ∧ objectRead = objectAt ∧
    stopAt = linkAt + 8 ∧ linkRead = linkAt ∧ imageRead = imageAt ∧
    oldObjectAt = objectAt ∧ oldObjectSize = objectSize ∧
    oldPackTemp = packTemp ∧ oldPackWork = packWork ∧
    priorObjectAt = objectAt ∧ priorObjectSize = objectSize ∧
    priorPackTemp = packTemp ∧ priorPackWork = packWork ∧
    crossObjectAt = objectAt ∧ crossObjectSize = objectSize ∧
    crossPackTemp = packTemp ∧ crossPackWork = packWork := by decide

theorem count_preserved (old data : Nat → UInt8) {used len j : Nat}
    (installed : initialBytes ≤ used) (slot : j < 8) :
    storeRange old data (linkWrite + used) (objectHeader + len) (stopAt + j)
    = old (linkAt + 8 + j) := by
  change storeRange old data (linkAt + used) (objectHeader + len) (linkAt + 8 + j) = _
  apply prefix_preserved
  simp only [initialBytes] at installed
  omega

/-- A fresh, zero-filled mapping and monotone reads leave byte seven zero
    after fewer than eight bytes. It cannot complete any wire tag. -/
theorem tag_minimum {n : Nat} (v : Version)
    (unreadZero : n < 8 → wireTag v / 2^56 % 256 = 0) :
    first ≤ n := by
  have nz : wireTag v / 2^56 % 256 ≠ 0 := by cases v <;> decide
  simp only [first]
  omega

/-- These modes are chosen only after all four build tags have failed. -/
theorem separate_modes :
    fpTag = 0x31464248 ∧ wideTag = 0x31574248 ∧ fpTag ≠ wideTag ∧
    fpSkip = modeBytes ∧ fpSubtract = modeBytes ∧ wideSkip = modeBytes ∧
    wideSubtract = modeBytes ∧ modeBytes = 4 ∧
    tagNew % 2^32 ≠ fpTag ∧ tagOld % 2^32 ≠ fpTag ∧
    tagNew % 2^32 ≠ wideTag ∧ tagOld % 2^32 ≠ wideTag ∧
    tagDual % 2^32 ≠ fpTag ∧ tagCross % 2^32 ≠ fpTag ∧
    tagDual % 2^32 ≠ wideTag ∧ tagCross % 2^32 ≠ wideTag := by decide

theorem input_after_tag {n : Nat} (lo : modeBytes < n) (hi : n ≤ smallLimit) :
    0 < n - fpSubtract ∧ fpSkip + (n - fpSubtract) = n ∧ n ≤ fpAt ∧
    0 < n - wideSubtract ∧ wideSkip + (n - wideSubtract) = n ∧ n ≤ jsonAt := by
  simp only [modeBytes, smallLimit, fpSubtract, fpSkip, fpAt, wideSubtract, wideSkip,
    jsonAt] at *
  omega

theorem separate_workspaces :
    fpRead = fpAt ∧ fpMax ≤ fpSize ∧ fpAt + fpSize ≤ fpScratch ∧
    fpScratch + fpWork ≤ arena ∧
    jsonRead = jsonAt ∧ jsonMax ≤ jsonSize ∧ jsonAt + jsonSize ≤ jsonScratch ∧
    jsonScratch + jsonWork ≤ wideAt ∧ wideRead = wideAt ∧ wideMax ≤ wideSize ∧
    wideAt + wideSize ≤ wideScratch ∧ wideScratch + wideWork ≤ arena := by decide

theorem wide_transition {n : Nat} (lo : 0 < n) (hi : n ≤ jsonMax) :
    jsonRead < jsonRead + n ∧ jsonRead + n ≤ wideAt ∧
    jsonRead + n ≤ jsonScratch ∧ jsonRead + n ≤ wideScratch := by
  simp only [jsonMax, jsonRead, wideAt, jsonScratch, wideScratch] at *
  omega

/-- Last checked header read accesses bytes 16 through 19. -/
theorem object_observation {n : Nat} (v : Bool)
    (hi : n ≤ if v then wideMax else fpMax) (lo : objMin ≤ n) :
    let offset := if v then wideRead else fpRead
    offset + 16 + 4 ≤ offset + n ∧ offset + n ≤ arena ∧ n < 2^32 := by
  cases v <;> simp [objMin, fpMax, fpRead, wideMax, wideRead, arena] at * <;> omega

theorem image_observation {n : Nat} (lo : imageMin ≤ n) (hi : n ≤ imageMax) :
    imageRead + 16 + 4 ≤ imageRead + n ∧ imageRead + n ≤ linkTemp := by
  simp only [imageRead, imageMin, imageMax, linkTemp] at *
  omega

/-- There is no unconditional liveness claim if the OS interrupts every write. -/
theorem positive_write {start total sent n : Nat}
    (fits : start + total ≤ arena) (cursor : sent ≤ total)
    (positive : 0 < n) (short : n ≤ total - sent) :
    start + sent + n ≤ arena ∧ sent + n ≤ total ∧
    total - (sent + n) < total - sent ∧
    start + sent + n + (total - sent - n) = start + total := by
  omega

/- Cross-target entry. Values are from a separate 10 MiB mapping. -/
theorem cross_layout :
    cRequest = cLimit + 1 ∧ cLimit ≤ cRoute ∧ cRoute = cRouteRead ∧
    cRouteMax ≤ cRouteCap ∧ cRoute + cRouteCap ≤ cScratch ∧
    cScratch + cScratchCap ≤ cCore ∧ cCoreRead = cCore ∧ cCoreMax ≤ cCoreCap ∧
    cCore + cHead + cCoreCap ≤ cCoreWork ∧ cCoreWork + cCoreSpace ≤ cObj ∧
    cObjMax ≤ cObjCap ∧ cObj + cObjCap ≤ cTemp ∧ cObjRead = cObj ∧
    cTemp + cWork ≤ cArena ∧ cArena = 10 * 2^20 := by decide

theorem route_payload {n : Nat} (lo : cMin < n) (hi : n ≤ cRouteMax) :
    cMin = 16 ∧ cMin = cSkip ∧ cSub = cSkip ∧
    cRouteRead + 8 ≤ cRouteRead + cSkip ∧
    0 < n - cSub ∧ cRouteRead + cSkip + (n - cSub) = cRoute + n ∧
    cRoute + n ≤ cScratch ∧ cRouteRead + cSkip - 8 ≥ cRoute := by
  refine ⟨by decide, by decide, by decide, ?_⟩
  simp only [cMin, cSkip, cSub, cRouteMax, cRoute, cRouteRead, cScratch] at *
  omega

def hasFrontend (i : Nat) : Prop := i ≥ cHigh ∨ i ≤ cLow
def stripWord (i : Nat) : Prop := i = cWindows ∨ i ≥ cWinBuf

theorem backend_ids :
    [cCase3, cCase4, cCase5, cCase6, cCase7, cCase8, cCase9, cCase10,
      cCase11, cCase12, cCase13, cCase14, cCase15, cCase16] = List.range' 3 14 := by
  decide

theorem classify {i : Nat} (low : 3 ≤ i) (high : i ≤ 16) :
    (hasFrontend i ↔ i = 3 ∨ i = 4 ∨ i = 5 ∨ i = 6 ∨ i = 13 ∨ 14 ≤ i) ∧
    (stripWord i ↔ i = 6 ∨ i = 14 ∨ i = 15 ∨ i = 16) ∧
    (¬hasFrontend i ↔ 7 ≤ i ∧ i ≤ 12) := by
  simp only [hasFrontend,stripWord,cHigh,cLow,cWindows,cWinBuf]
  omega

theorem cross_backend_payload {n : Nat} (lo : 0 < n) (hi : n ≤ cCoreMax) :
    cHead = 8 ∧ cExtra = cHead ∧ cBypass = cHead ∧
    cCoreRead + (n + cExtra) = cCoreRead + cBypass + n ∧
    cCoreRead + cBypass + n ≤ cCoreWork ∧ cExtra < n + cExtra ∧ n + cExtra < 2^32 ∧
    cCoreRead + 8 ≤ cCore + cHead := by
  refine ⟨by decide, by decide, by decide, ?_⟩
  simp only [cCoreRead,cCore,cBypass,cExtra,cHead,cCoreWork,cCoreMax] at *
  omega

theorem cross_output {n : Nat} (lo : 0 < n) (hi : n ≤ cObjMax) :
    cObjRead < cObjRead + n ∧ cObjRead + n ≤ cTemp ∧ cObjRead + n ≤ cArena ∧
    n < 2^32 := by
  simp only [cObjRead,cObjMax,cTemp,cArena] at *
  omega

/-- Every final call is forward. Hence the actual 32-bit immediate denotes
    the same nonnegative number under x86 signed displacement semantics. -/
def CallOK (r : Nat × Nat × Nat) : Prop :=
  256 + 5 ≤ r.1 ∧ r.2.1 < 2^31 ∧ r.1 + r.2.1 = r.2.2 ∧
  r.2.2 % 16 = 0 ∧ r.2.2 < fileBytes

instance (r : Nat × Nat × Nat) : Decidable (CallOK r) := by
  unfold CallOK
  infer_instance

theorem call_inventory :
    calls.length = 24 ∧ calls.all (fun r => decide (CallOK r)) = true := by
  decide

theorem linked_calls (r : Nat × Nat × Nat) (member : r ∈ calls)
    {base : Nat} (fits : base + fileBytes < 2^64) :
    r.2.1 < 2^31 ∧ base + r.1 + r.2.1 = base + r.2.2 ∧
    base + r.2.2 < 2^64 ∧ r.2.2 % 16 = 0 := by
  have checked := List.all_eq_true.mp call_inventory.2 r member
  have fact : CallOK r := of_decide_eq_true checked
  unfold CallOK at fact
  omega


/-- Every final call is forward. Hence the actual 32-bit immediate denotes
    the same nonnegative number under x86 signed displacement semantics. -/
def CrossCallOK (r : Nat × Nat × Nat) : Prop :=
  256 + 5 ≤ r.1 ∧ r.2.1 < 2^31 ∧ r.1 + r.2.1 = r.2.2 ∧
  r.2.2 % 16 = 0 ∧ r.2.2 < cFileBytes

instance (r : Nat × Nat × Nat) : Decidable (CrossCallOK r) := by
  unfold CrossCallOK
  infer_instance

theorem cross_inventory :
    cCalls.length = 16 ∧ cCalls.all (fun r => decide (CrossCallOK r)) = true := by
  decide

theorem cross_linked_calls (r : Nat × Nat × Nat) (member : r ∈ cCalls)
    {base : Nat} (fits : base + cFileBytes < 2^64) :
    r.2.1 < 2^31 ∧ base + r.1 + r.2.1 = base + r.2.2 ∧
    base + r.2.2 < 2^64 ∧ r.2.2 % 16 = 0 := by
  have checked := List.all_eq_true.mp cross_inventory.2 r member
  have fact : CrossCallOK r := of_decide_eq_true checked
  unfold CrossCallOK at fact
  omega



end HiaDual
