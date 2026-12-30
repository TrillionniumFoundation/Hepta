namespace HiaReg
def hiaReg (i : BitVec 64) : BitVec 64 :=
  ((50088453744 : BitVec 64) >>> (4 * i)) &&& 15
def hiaMod (r m : BitVec 64) : BitVec 64 :=
  192 ||| ((r &&& 7) <<< 3) ||| (m &&& 7)
def hiaRex (r m : BitVec 64) : BitVec 64 :=
  let v := ((r >>> 3) <<< 2) ||| (m >>> 3)
  if v = 0 then 0 else 64 ||| v
def hiaOp (t : BitVec 64) : BitVec 64 :=
  if t = 7761773 then 137 else
  if t = 6579297 then 1 else
  if t = 6452595 then 41 else
  if t = 7107949 then 175 else
  if t = 7499640 then 49 else
  if t = 7368035 then 57 else
  if t = 7629923 then 66 else
  if t = 6645603 then 67 else
  if t = 7431523 then 68 else
  if t = 6647395 then 69 else
  if t = 6646883 then 70 else
  if t = 7628643 then 71 else
  if t = 6581857 then 33 else
  if t = 7499625 then 9 else
  0
def observed : List Nat := [184, 255, 255, 255, 255, 1, 247, 15, 67, 199, 195]
end HiaReg
