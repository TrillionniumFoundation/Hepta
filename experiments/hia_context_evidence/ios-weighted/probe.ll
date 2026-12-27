; Explicit equivalent of the C caller for SDK-free link testing.
; This is a caller only. The HIA body always comes from the original archive.
target triple = "arm64-apple-ios16.0.0"

declare i64 @weighted(i64, i64, i64, i64)

define i64 @hia_probe(i64 %x, i64 %gain, i64 %bias, i64 %charge) nounwind "frame-pointer"="non-leaf" {
  %value = notail call i64 @weighted(i64 %x, i64 %gain, i64 %bias, i64 %charge)
  ret i64 %value
}
