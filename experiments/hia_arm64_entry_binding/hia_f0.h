/* Copyright 2026 TrillionniumFoundation
 * SPDX-License-Identifier: Apache-2.0
 * Linux AArch64 LP64. Declare, for example, extern hia_f0_fn hia_probe.
 * The three live byte spans must be disjoint and accessible for the call.
 * This type carries no application-specific format, return or failure policy.
 */
#ifndef HIA_ARM64_F0_H
#define HIA_ARM64_F0_H

#include <stdint.h>

#if !defined(__aarch64__) || !defined(__linux__) || !defined(__LP64__) || !defined(__AARCH64EL__)
#error "This interface requires little-endian Linux AArch64 LP64"
#endif

#ifdef __cplusplus
extern "C" {
#endif
typedef uint32_t hia_f0_fn(const uint8_t *input, uint64_t input_bytes,
                           uint8_t *output, uint64_t output_bytes,
                           uint8_t *scratch, uint64_t scratch_bytes);
#ifdef __cplusplus
}
#endif

#endif
