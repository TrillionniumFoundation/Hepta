import HiaF127Lookup
namespace HiaF127Registers
open HiaF127Decoder HiaF127Machine

def registerFile (a c d b s p i j : Nat) : Registers
  | .ax => a
  | .cx => c
  | .dx => d
  | .bx => b
  | .sp => s
  | .bp => p
  | .si => i
  | .di => j

@[simp] theorem get_ax (a c d b s p i j : Nat) :
    registerFile a c d b s p i j .ax = a := by rfl

@[simp] theorem get_cx (a c d b s p i j : Nat) :
    registerFile a c d b s p i j .cx = c := by rfl

@[simp] theorem get_dx (a c d b s p i j : Nat) :
    registerFile a c d b s p i j .dx = d := by rfl

@[simp] theorem get_bx (a c d b s p i j : Nat) :
    registerFile a c d b s p i j .bx = b := by rfl

@[simp] theorem get_sp (a c d b s p i j : Nat) :
    registerFile a c d b s p i j .sp = s := by rfl

@[simp] theorem get_bp (a c d b s p i j : Nat) :
    registerFile a c d b s p i j .bp = p := by rfl

@[simp] theorem get_si (a c d b s p i j : Nat) :
    registerFile a c d b s p i j .si = i := by rfl

@[simp] theorem get_di (a c d b s p i j : Nat) :
    registerFile a c d b s p i j .di = j := by rfl

@[simp] theorem set_ax (a c d b s p i j value : Nat) :
    setReg (registerFile a c d b s p i j) .ax value =
      registerFile value c d b s p i j := by
  funext register
  cases register <;> rfl

@[simp] theorem set_cx (a c d b s p i j value : Nat) :
    setReg (registerFile a c d b s p i j) .cx value =
      registerFile a value d b s p i j := by
  funext register
  cases register <;> rfl

@[simp] theorem set_dx (a c d b s p i j value : Nat) :
    setReg (registerFile a c d b s p i j) .dx value =
      registerFile a c value b s p i j := by
  funext register
  cases register <;> rfl

@[simp] theorem set_bx (a c d b s p i j value : Nat) :
    setReg (registerFile a c d b s p i j) .bx value =
      registerFile a c d value s p i j := by
  funext register
  cases register <;> rfl

@[simp] theorem set_sp (a c d b s p i j value : Nat) :
    setReg (registerFile a c d b s p i j) .sp value =
      registerFile a c d b value p i j := by
  funext register
  cases register <;> rfl

@[simp] theorem set_bp (a c d b s p i j value : Nat) :
    setReg (registerFile a c d b s p i j) .bp value =
      registerFile a c d b s value i j := by
  funext register
  cases register <;> rfl

@[simp] theorem set_si (a c d b s p i j value : Nat) :
    setReg (registerFile a c d b s p i j) .si value =
      registerFile a c d b s p value j := by
  funext register
  cases register <;> rfl

@[simp] theorem set_di (a c d b s p i j value : Nat) :
    setReg (registerFile a c d b s p i j) .di value =
      registerFile a c d b s p i value := by
  funext register
  cases register <;> rfl
#print axioms get_ax
#print axioms set_ax
#print axioms get_cx
#print axioms set_cx
#print axioms get_dx
#print axioms set_dx
#print axioms get_bx
#print axioms set_bx
#print axioms get_sp
#print axioms set_sp
#print axioms get_bp
#print axioms set_bp
#print axioms get_si
#print axioms set_si
#print axioms get_di
#print axioms set_di
end HiaF127Registers
