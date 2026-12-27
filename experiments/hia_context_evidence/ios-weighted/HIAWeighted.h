#ifndef HIA_WEIGHTED_H
#define HIA_WEIGHTED_H

#if !defined(__clang__) || !defined(__APPLE__) || !defined(__arm64__)
#error "HIAWeighted requires Apple arm64"
#elif !__is_target_os(ios) || __is_target_environment(simulator) || __is_target_environment(macabi)
#error "HIAWeighted requires an iOS device target"
#elif __ENVIRONMENT_IPHONE_OS_VERSION_MIN_REQUIRED__ < 160000
#error "HIAWeighted requires a minimum iOS version of 16.0"
#endif

#ifdef __cplusplus
extern "C" {
#endif
typedef __UINT64_TYPE__ HIAUInt64;
HIAUInt64 weighted(HIAUInt64 x, HIAUInt64 gain, HIAUInt64 bias, HIAUInt64 charge);
#ifdef __cplusplus
}
#endif
#endif
