# Bind the actual Core export

The original v7 producer creates each kernel with the default function name `calculate`; the kernel kind (`sum_u8`, `all_zero_u8`, or `copy_u8`) is a distinct selector. The v8 runner now derives the exported symbol from the actual admitted Core for both HIA arms and passes that same name to the direct foreign-buffer ABI and measured loader. This matches the original v7 behavior without changing any source operation or machine-code strategy.

The full-source attempt on `68ea10e008586045b680dfcb61ffd23e0052dbed` rejected the erroneous kind-as-symbol at the first direct build with `E_HIA_BYTE_ABI: borrowed-byte export names a missing function`. No timed case or sample ran. Its complete failure stays in `direct-v8-complete-campaign-v3`; the replacement executes the full frozen 828-case protocol in another fresh output. Prior incomplete-checkout attempts also remain retained.
