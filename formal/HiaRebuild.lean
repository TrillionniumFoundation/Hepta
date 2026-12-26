/-!
Bounds and fixed-point model for hia-tools rebuild. These statements
describe the schedule and stream sizes. The generation law models a
deterministic compiler whose source controls the next entry wrapper.
Establishing that law for emitted instructions is a separate obligation.
-/
namespace HiaRebuild

def limit : Nat := 1048576
def wire : Nat := 8388608
def sourcePos : Nat := 4096
def resultPos : Nat := sourcePos + limit
def packetPos : Nat := resultPos + limit
def staging : Nat := packetPos + wire
def prefixBytes : Nat := 16 + 25*16

theorem disjoint (inBytes outBytes frameBytes : Nat)
    (a : inBytes ≤ limit) (b : outBytes ≤ limit) (c : frameBytes ≤ wire) :
    16 ≤ sourcePos ∧ sourcePos + inBytes ≤ resultPos ∧
    resultPos + outBytes ≤ packetPos ∧ packetPos + frameBytes ≤ staging := by
  unfold staging packetPos resultPos sourcePos
  omega

theorem record (index : Fin 25) (atByte : Fin 16) :
    16 ≤ 16 + 16*index.val + atByte.val ∧
    16 + 16*index.val + atByte.val < prefixBytes := by
  unfold prefixBytes
  omega

theorem append (total length : Nat)
    (start : prefixBytes ≤ total) (positive : 0 < length)
    (bounded : length ≤ limit) (fits : total + length ≤ wire) :
    resultPos + length ≤ packetPos ∧ packetPos + prefixBytes ≤ packetPos + total ∧
    packetPos + total < packetPos + total + length ∧
    packetPos + total + length ≤ staging := by
  unfold staging packetPos resultPos
  omega

theorem splitLarge (total length : Nat)
    (start : prefixBytes ≤ total) (long : 542 < length)
    (bounded : length ≤ limit) (fits : total + length - 176 ≤ wire) :
    packetPos + prefixBytes ≤ packetPos + total ∧
    0 < length - 542 ∧ 366 + (length - 542) = length - 176 ∧
    resultPos + 176 + (length - 176) ≤ packetPos ∧
    packetPos + total + 366 + (length - 542) ≤ staging ∧
    16 + 23*16 + 32 = prefixBytes := by
  unfold prefixBytes at start
  unfold staging packetPos resultPos prefixBytes
  omega

-- The assembly source for slot eight is consumed once and read again for
-- the wide importer in slot nine. Slot twenty-three emits two parts.
def filesRead (k : Nat) := if k ≤ 9 then k else k - 1
def partsReady (k : Nat) := if k ≤ 23 then k else k + 1

theorem schedule (k : Fin 24) :
    filesRead (k.val+1) = filesRead k.val + (if k.val = 9 then 0 else 1) ∧
    partsReady (k.val+1) = partsReady k.val + (if k.val = 23 then 2 else 1) ∧
    filesRead 24 = 23 ∧ partsReady 24 = 25 := by
  unfold filesRead partsReady
  (repeat' split) <;> omega

structure Generation (Version : Type) where
  compiler : Version
  wrappers : Version

def next {V : Type} (s : Generation V) (source : V) : Generation V :=
  ⟨source, s.compiler⟩

theorem stabilizes {V : Type} (s : Generation V) (v : V) :
    next (next s v) v = ⟨v,v⟩ ∧ next (next (next s v) v) v = next (next s v) v :=
  ⟨rfl, rfl⟩

theorem restore {V : Type} (a b : V) :
    next (next (next (next ⟨a,a⟩ b) b) a) a = ⟨a,a⟩ := rfl

end HiaRebuild
