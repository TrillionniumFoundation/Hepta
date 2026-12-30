namespace HiaDispatch
abbrev arena : Nat := 50331648
abbrev readRequest : Nat := 4194305
abbrev inputLimit : Nat := 4194304
abbrev tagOld : Nat := 3544408001060358472
abbrev tagNew : Nat := 3616465595098286408
abbrev smallLimit : Nat := 1048576
abbrev modeBytes : Nat := 4
abbrev fpTag : Nat := 826688072
abbrev wideTag : Nat := 827802184
abbrev fpSkip : Nat := 4
abbrev fpSubtract : Nat := 4
abbrev fpAt : Nat := 2097152
abbrev fpSize : Nat := 1048576
abbrev fpScratch : Nat := 4194304
abbrev fpWork : Nat := 3145728
abbrev fpMax : Nat := 1048576
abbrev fpRead : Nat := 2097152
abbrev wideSkip : Nat := 4
abbrev wideSubtract : Nat := 4
abbrev jsonAt : Nat := 1048576
abbrev jsonSize : Nat := 1048576
abbrev jsonScratch : Nat := 3145728
abbrev jsonWork : Nat := 1048576
abbrev jsonMax : Nat := 1048576
abbrev jsonRead : Nat := 1048576
abbrev wideAt : Nat := 4194304
abbrev wideSize : Nat := 8388608
abbrev wideScratch : Nat := 12582912
abbrev wideWork : Nat := 8388608
abbrev wideMax : Nat := 1048576
abbrev wideRead : Nat := 4194304
abbrev objMin : Nat := 20
abbrev first : Nat := 8
abbrev linkAt : Nat := 16777216
abbrev oldCount : Nat := 14
abbrev newCount : Nat := 17
abbrev cmpNew : Nat := 50
abbrev nameLen : Nat := 9
abbrev stateAt : Nat := 4194304
abbrev initialBytes : Nat := 41
abbrev packHeader : Nat := 16
abbrev fieldBytes : Nat := 8
abbrev cursorDelta : Nat := 8
abbrev remainingDelta : Nat := 8
abbrev sourceMax : Nat := 1048576
abbrev normalizedAt : Nat := 5242880
abbrev normalSize : Nat := 1048576
abbrev normalTemp : Nat := 6291456
abbrev normalWork : Nat := 1048576
abbrev normalMax : Nat := 1048576
abbrev normalRead : Nat := 5242880
abbrev machineAt : Nat := 8388608
abbrev machineSkip : Nat := 16
abbrev machineSize : Nat := 1048576
abbrev emitTemp : Nat := 10485760
abbrev emitWork : Nat := 3145728
abbrev machineMax : Nat := 1048576
abbrev packSkip : Nat := 16
abbrev packRead : Nat := 8388608
abbrev countAt : Nat := 4194304
abbrev cmpOld : Nat := 49
abbrev packNew : Nat := 3904704763417151816
abbrev objectAt : Nat := 13631488
abbrev objectSize : Nat := 2097152
abbrev packTemp : Nat := 15728640
abbrev packWork : Nat := 1048576
abbrev packOld : Nat := 3832647169379223880
abbrev oldObjectAt : Nat := 13631488
abbrev oldObjectSize : Nat := 2097152
abbrev oldPackTemp : Nat := 15728640
abbrev oldPackWork : Nat := 1048576
abbrev objectMax : Nat := 1048576
abbrev stateRead : Nat := 4194304
abbrev objectHeader : Nat := 8
abbrev capacity : Nat := 8388608
abbrev linkWrite : Nat := 16777216
abbrev objectRead : Nat := 13631488
abbrev stopAt : Nat := 16777224
abbrev linkRead : Nat := 16777216
abbrev imageAt : Nat := 25165824
abbrev imageSize : Nat := 8388608
abbrev linkTemp : Nat := 33554432
abbrev linkWork : Nat := 16777216
abbrev imageMax : Nat := 8388608
abbrev imageMin : Nat := 4096
abbrev imageRead : Nat := 25165824
abbrev fileBytes : Nat := 5328896
def calls : List (Nat × Nat × Nat) := [
  (649, 2231, 2880),
  (754, 2647742, 2648496),
  (801, 3114623, 3115424),
  (878, 1677298, 1678176),
  (959, 2193665, 2194624),
  (1036, 1677140, 1678176),
  (1109, 2197051, 2198160),
  (1191, 2422137, 2423328),
  (1281, 3996863, 3998144),
  (1371, 835269, 836640),
  (1448, 4650744, 4652192),
  (1543, 835097, 836640),
  (1620, 1138108, 1139728),
  (1697, 1676479, 1678176),
  (1752, 2196408, 2198160),
  (1843, 16029, 17872),
  (1938, 161326, 163264),
  (2269, 15603, 17872),
  (2350, 160914, 163264),
  (2469, 3751387, 3753856),
  (2525, 5238275, 5240800),
  (2694, 3845962, 3848656)]
end HiaDispatch
