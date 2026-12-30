// Copyright 2026 TrillionniumFoundation
// SPDX-License-Identifier: Apache-2.0
#![no_std]

#[inline]
fn fold(a: u32, b: u32) -> u32 { a.wrapping_add(b) ^ a.wrapping_sub(b) }

#[inline]
fn scale(x: u32, y: u32) -> u32 { x.wrapping_mul(3).wrapping_add(y) }

#[unsafe(no_mangle)]
pub extern "C" fn step(a: u32, b: u32) -> u32 {
    scale(fold(a, b), a) ^ b
}

#[unsafe(no_mangle)]
pub extern "C" fn hot(mut seed: u32, n: u32) -> u32 {
    for i in 0..n { seed = step(seed, i); }
    seed
}
