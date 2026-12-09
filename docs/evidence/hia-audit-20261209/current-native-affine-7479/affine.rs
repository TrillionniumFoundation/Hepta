#![deny(unsafe_op_in_unsafe_fn)]

#[no_mangle]
pub extern "C" fn affine(x: u8) -> u8 {
    x.wrapping_mul(3).wrapping_add(1)
}

// The foreign caller supplies valid, disjoint buffers, as for HIA and C++.
// Safe slice indexing retains Rust's ordinary bounds checks. Measurements use
// valid nonempty input/output buffers; trap behavior is not equated here.
#[no_mangle]
pub unsafe extern "C" fn affine_buffer(
    input: *const u8, input_size: u64,
    output: *mut u8, output_size: u64,
    _workspace: *mut u8, _workspace_size: u64,
) -> u64 {
    let input = unsafe { core::slice::from_raw_parts(input, input_size as usize) };
    let output = unsafe { core::slice::from_raw_parts_mut(output, output_size as usize) };
    let value = input[0].wrapping_mul(3).wrapping_add(1);
    output[0] = value;
    value as u64
}
