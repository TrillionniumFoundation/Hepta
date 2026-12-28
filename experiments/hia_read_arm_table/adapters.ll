; Native vector implementations of the Rust intrinsic adapters.
; The calling convention disappears after inlining.
declare <16 x i8> @llvm.aarch64.neon.tbl4.v16i8(<16 x i8>, <16 x i8>, <16 x i8>, <16 x i8>, <16 x i8>)
declare <16 x i8> @llvm.aarch64.neon.tbx4.v16i8(<16 x i8>, <16 x i8>, <16 x i8>, <16 x i8>, <16 x i8>, <16 x i8>)
declare <8 x i16> @llvm.aarch64.neon.uaddlp.v8i16.v16i8(<16 x i8>)
declare <4 x i32> @llvm.aarch64.neon.uaddlp.v4i32.v8i16(<8 x i16>)
declare i32 @llvm.vector.reduce.add.v4i32(<4 x i32>)

define linkonce_odr <2 x i64> @tbl4(<2 x i64> %a,<2 x i64> %b,<2 x i64> %c,<2 x i64> %d,<2 x i64> %x) alwaysinline nounwind {
  %v0 = bitcast <2 x i64> %a to <16 x i8>
  %v1 = bitcast <2 x i64> %b to <16 x i8>
  %v2 = bitcast <2 x i64> %c to <16 x i8>
  %v3 = bitcast <2 x i64> %d to <16 x i8>
  %v4 = bitcast <2 x i64> %x to <16 x i8>
  %vec = call <16 x i8> @llvm.aarch64.neon.tbl4.v16i8(<16 x i8> %v0, <16 x i8> %v1, <16 x i8> %v2, <16 x i8> %v3, <16 x i8> %v4)
  %r = bitcast <16 x i8> %vec to <2 x i64>
  ret <2 x i64> %r
}
define linkonce_odr <2 x i64> @tbx4(<2 x i64> %old,<2 x i64> %a,<2 x i64> %b,<2 x i64> %c,<2 x i64> %d,<2 x i64> %x) alwaysinline nounwind {
  %prev = bitcast <2 x i64> %old to <16 x i8>
  %v0 = bitcast <2 x i64> %a to <16 x i8>
  %v1 = bitcast <2 x i64> %b to <16 x i8>
  %v2 = bitcast <2 x i64> %c to <16 x i8>
  %v3 = bitcast <2 x i64> %d to <16 x i8>
  %v4 = bitcast <2 x i64> %x to <16 x i8>
  %vec = call <16 x i8> @llvm.aarch64.neon.tbx4.v16i8(<16 x i8> %prev, <16 x i8> %v0, <16 x i8> %v1, <16 x i8> %v2, <16 x i8> %v3, <16 x i8> %v4)
  %r = bitcast <16 x i8> %vec to <2 x i64>
  ret <2 x i64> %r
}
define linkonce_odr <2 x i64> @test_bits(<2 x i64> %a,<2 x i64> %b) alwaysinline nounwind {
  %x = bitcast <2 x i64> %a to <16 x i8>
  %y = bitcast <2 x i64> %b to <16 x i8>
  %vec = and <16 x i8> %x, %y
  %pred = icmp ne <16 x i8> %vec, zeroinitializer
  %mask = sext <16 x i1> %pred to <16 x i8>
  %r = bitcast <16 x i8> %mask to <2 x i64>
  ret <2 x i64> %r
}
define linkonce_odr <2 x i64> @equals(<2 x i64> %a,<2 x i64> %b) alwaysinline nounwind {
  %v0 = bitcast <2 x i64> %a to <16 x i8>
  %v1 = bitcast <2 x i64> %b to <16 x i8>
  %pred = icmp eq <16 x i8> %v0, %v1
  %mask = sext <16 x i1> %pred to <16 x i8>
  %r = bitcast <16 x i8> %mask to <2 x i64>
  ret <2 x i64> %r
}
define linkonce_odr <2 x i64> @precede(<2 x i64> %a,<2 x i64> %b) alwaysinline nounwind {
  %v0 = bitcast <2 x i64> %a to <16 x i8>
  %v1 = bitcast <2 x i64> %b to <16 x i8>
  %vec = shufflevector <16 x i8> %v0, <16 x i8> %v1, <16 x i32> <i32 15,i32 16,i32 17,i32 18,i32 19,i32 20,i32 21,i32 22,i32 23,i32 24,i32 25,i32 26,i32 27,i32 28,i32 29,i32 30>
  %r = bitcast <16 x i8> %vec to <2 x i64>
  ret <2 x i64> %r
}
define linkonce_odr i64 @compact(<2 x i64> %a) alwaysinline nounwind {
  %lanes = bitcast <2 x i64> %a to <8 x i16>
  %shift = lshr <8 x i16> %lanes, splat (i16 4)
  %bytes = trunc <8 x i16> %shift to <8 x i8>
  %r = bitcast <8 x i8> %bytes to i64
  ret i64 %r
}
define linkonce_odr <2 x i64> @accumulate(<2 x i64> %sum,<2 x i64> %counts) alwaysinline nounwind {
  %lanes = bitcast <2 x i64> %counts to <16 x i8>
  %prev = bitcast <2 x i64> %sum to <4 x i32>
  %partial = call <8 x i16> @llvm.aarch64.neon.uaddlp.v8i16.v16i8(<16 x i8> %lanes)
  %delta = call <4 x i32> @llvm.aarch64.neon.uaddlp.v4i32.v8i16(<8 x i16> %partial)
  %next = add <4 x i32> %prev, %delta
  %r = bitcast <4 x i32> %next to <2 x i64>
  ret <2 x i64> %r
}
define linkonce_odr i32 @total(<2 x i64> %sum) alwaysinline nounwind {
  %lanes = bitcast <2 x i64> %sum to <4 x i32>
  %r = call i32 @llvm.vector.reduce.add.v4i32(<4 x i32> %lanes)
  ret i32 %r
}

define linkonce_odr <2 x i64> @v_and(<2 x i64> %a,<2 x i64> %b) alwaysinline nounwind {
  %x = bitcast <2 x i64> %a to <16 x i8>
  %y = bitcast <2 x i64> %b to <16 x i8>
  %vec = and <16 x i8> %x, %y
  %r = bitcast <16 x i8> %vec to <2 x i64>
  ret <2 x i64> %r
}

define linkonce_odr <2 x i64> @v_or(<2 x i64> %a,<2 x i64> %b) alwaysinline nounwind {
  %x = bitcast <2 x i64> %a to <16 x i8>
  %y = bitcast <2 x i64> %b to <16 x i8>
  %vec = or <16 x i8> %x, %y
  %r = bitcast <16 x i8> %vec to <2 x i64>
  ret <2 x i64> %r
}

define linkonce_odr <2 x i64> @v_xor(<2 x i64> %a,<2 x i64> %b) alwaysinline nounwind {
  %x = bitcast <2 x i64> %a to <16 x i8>
  %y = bitcast <2 x i64> %b to <16 x i8>
  %vec = xor <16 x i8> %x, %y
  %r = bitcast <16 x i8> %vec to <2 x i64>
  ret <2 x i64> %r
}

define linkonce_odr <2 x i64> @load_unaligned(ptr %p) alwaysinline nounwind {
  %vec = load <16 x i8>, ptr %p, align 1
  %r = bitcast <16 x i8> %vec to <2 x i64>
  ret <2 x i64> %r
}
