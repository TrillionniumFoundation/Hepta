namespace HiaDual
abbrev arena : Nat := 54525952
abbrev readRequest : Nat := 8388609
abbrev inputLimit : Nat := 8388608
abbrev tagOld : Nat := 3544408001060358472
abbrev tagNew : Nat := 3616465595098286408
abbrev tagDual : Nat := 3688523189136214344
abbrev tagCross : Nat := 3760597301635139912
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
abbrev newCount : Nat := 17
abbrev oldCount : Nat := 14
abbrev cmpOne : Nat := 49
abbrev dualCount : Nat := 19
abbrev cmpThree : Nat := 51
abbrev nameLen : Nat := 9
abbrev stateAt : Nat := 50331648
abbrev initialBytes : Nat := 41
abbrev packHeader : Nat := 16
abbrev fieldBytes : Nat := 8
abbrev cursorDelta : Nat := 8
abbrev remainingDelta : Nat := 8
abbrev sourceMax : Nat := 1048576
abbrev normalizedAt : Nat := 51380224
abbrev normalSize : Nat := 1048576
abbrev normalTemp : Nat := 52428800
abbrev normalWork : Nat := 1048576
abbrev normalMax : Nat := 1048576
abbrev normalRead : Nat := 51380224
abbrev machineAt : Nat := 8388608
abbrev machineSkip : Nat := 16
abbrev machineSize : Nat := 1048576
abbrev emitTemp : Nat := 10485760
abbrev emitWork : Nat := 3145728
abbrev machineMax : Nat := 1048576
abbrev packSkip : Nat := 16
abbrev packRead : Nat := 8388608
abbrev countAt : Nat := 50331648
abbrev cmpOld : Nat := 49
abbrev cmpPrior : Nat := 50
abbrev cmpCross : Nat := 52
abbrev packNew : Nat := 3976762357455079752
abbrev objectAt : Nat := 13631488
abbrev objectSize : Nat := 2097152
abbrev packTemp : Nat := 15728640
abbrev packWork : Nat := 1048576
abbrev packPrior : Nat := 3904704763417151816
abbrev priorObjectAt : Nat := 13631488
abbrev priorObjectSize : Nat := 2097152
abbrev priorPackTemp : Nat := 15728640
abbrev priorPackWork : Nat := 1048576
abbrev packCross : Nat := 3544424519521356104
abbrev crossObjectAt : Nat := 13631488
abbrev crossObjectSize : Nat := 2097152
abbrev crossPackTemp : Nat := 15728640
abbrev crossPackWork : Nat := 1048576
abbrev packOld : Nat := 3832647169379223880
abbrev oldObjectAt : Nat := 13631488
abbrev oldObjectSize : Nat := 2097152
abbrev oldPackTemp : Nat := 15728640
abbrev oldPackWork : Nat := 1048576
abbrev objectMax : Nat := 1048576
abbrev stateRead : Nat := 50331648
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
abbrev fileBytes : Nat := 5509120
def calls : List (Nat × Nat × Nat) := [
  (689, 2383, 3072),
  (794, 2647894, 2648688),
  (841, 3114775, 3115616),
  (918, 1677450, 1678368),
  (999, 2193817, 2194816),
  (1076, 1677292, 1678368),
  (1149, 2197203, 2198352),
  (1231, 2422289, 2423520),
  (1321, 4003511, 4004832),
  (1411, 835421, 836832),
  (1488, 4657392, 4658880),
  (1583, 835249, 836832),
  (1660, 1138260, 1139920),
  (1737, 1676631, 1678368),
  (1792, 2196560, 2198352),
  (1883, 16181, 18064),
  (1978, 161478, 163456),
  (2323, 15741, 18064),
  (2404, 161052, 163456),
  (2547, 3751501, 3754048),
  (2603, 5330357, 5332960),
  (2659, 5425101, 5427760),
  (2715, 5244773, 5247488),
  (2884, 3852460, 3855344)]
abbrev cArena : Nat := 10485760
abbrev cRequest : Nat := 1048577
abbrev cLimit : Nat := 1048576
abbrev cRoute : Nat := 1048576
abbrev cRouteCap : Nat := 1048576
abbrev cScratch : Nat := 2097152
abbrev cScratchCap : Nat := 1048576
abbrev cRouteMax : Nat := 1048576
abbrev cMin : Nat := 16
abbrev cSub : Nat := 16
abbrev cRouteRead : Nat := 1048576
abbrev cSkip : Nat := 16
abbrev cHigh : Nat := 13
abbrev cLow : Nat := 6
abbrev cCore : Nat := 3145728
abbrev cHead : Nat := 8
abbrev cCoreCap : Nat := 1048576
abbrev cCoreWork : Nat := 5242880
abbrev cCoreSpace : Nat := 1048576
abbrev cCoreMax : Nat := 1048576
abbrev cCoreRead : Nat := 3145728
abbrev cWindows : Nat := 6
abbrev cWinBuf : Nat := 14
abbrev cExtra : Nat := 8
abbrev cBypass : Nat := 8
abbrev cObj : Nat := 6291456
abbrev cObjCap : Nat := 1048576
abbrev cTemp : Nat := 7340032
abbrev cWork : Nat := 3145728
abbrev cCase3 : Nat := 3
abbrev cCase4 : Nat := 4
abbrev cCase5 : Nat := 5
abbrev cCase6 : Nat := 6
abbrev cCase7 : Nat := 7
abbrev cCase8 : Nat := 8
abbrev cCase9 : Nat := 9
abbrev cCase10 : Nat := 10
abbrev cCase11 : Nat := 11
abbrev cCase12 : Nat := 12
abbrev cCase13 : Nat := 13
abbrev cCase14 : Nat := 14
abbrev cCase15 : Nat := 15
abbrev cCase16 : Nat := 16
abbrev cObjMax : Nat := 1048576
abbrev cObjRead : Nat := 6291456
abbrev cFileBytes : Nat := 6086656
def cCalls : List (Nat × Nat × Nat) := [
  (484, 684, 1168),
  (621, 125635, 126256),
  (883, 428461, 429344),
  (893, 1052179, 1053072),
  (903, 1711609, 1712512),
  (913, 2397903, 2398816),
  (923, 2999173, 3000096),
  (933, 3059019, 3059952),
  (943, 3121537, 3122480),
  (953, 3196295, 3197248),
  (963, 3249677, 3250640),
  (973, 3302563, 3303536),
  (983, 3471625, 3472608),
  (993, 4162431, 4163424),
  (1003, 4788389, 4789392),
  (1013, 5434459, 5435472)]
end HiaDual
