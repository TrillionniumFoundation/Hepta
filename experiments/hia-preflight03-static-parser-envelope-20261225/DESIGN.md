# HIAPRE03 prospective static parser diagnostic envelope

Source-only, not generated/compiled/executed. The exact #2047 v3 parser source
74c25f68… and native image48dd22e8… are prior artifacts. #2069 established
the unchanged static entry for a separate purpose-built diagnostic filter.

Raw request: exact assembly stdin, no inline header, zero arguments, artifact
identity selects HIAPRE03. Existing total raw cap1,048,576. Output envelope
64 LE bytes (<8s7Q>): magic HIAPRE03, native original return status,
native version3, reason, phase, physical line (0 absent), raw source length,
Core payload length. Native successful status is exactly emitted Core byte
length, payload complete wire; native FFFFFFFF/FFFFFFFE refusal has zero
payload. Existing static exit0 now means transport returned envelope,
not native parser admission or independent Core admission. No error retag.

Original host parser output cap8MiB cannot fit unchanged standalone output
1MiB. Complete payload cap 1,048,512. If original parser writes through the
provided output capacity (emitted extent reaches length(o)), it may have
stopped earlier than the original 8MiB host parser. Outer transport capacity
refusal FFFFFFFE/exit3 with no stdout, not fabricated parser status/reason.
Also outer limit for successful payload >output-minus64, too-short output or
workspace, raw oversize. Invalid protocol shape or unknown result fails
closed FFFFFFFF/exit2 empty. No positions table: original render() mode only.
Original JSON scanner region4096+672, key slots at most4096*8 at8192 (ends
40960), all below original workspace64KiB; position flag0 disables mark table.
Existing standalone workspace1MiB need not change any original parser bound.

Original 41-function parser body is unchanged except private entry rename
f0→f41, original no incoming f0 calls. New f0 wrapper uses the exact original
parser, reads workspace native status fields, shifts successful complete Core
payload right by64 using bounded backward copy, writes header. No new owner
allocation, input copy, syscall, OS behavior, default, registry or admission
change. Original source generation must fail unless exact prior body suffix
matches byte-for-byte. Core wire is not verified/executed by this filter.

Actual proof after timing release: exact historical admitted B3/observer,
two deterministic flat and static builds each; original v3 render-mode
actual native direct 8MiB output,64KiB workspace, position flag0 compared
to flat envelope and actual static stdout. For shared-domain native cases
compare actual return/version/reason/phase/line and complete Core bytes,
not inferred host grammar parity. Validate host strict physical-source
reason/line independently. Include exact recovered 13 original fixtures,
prior mixed lexical rows, canonical valid v1/v2, unknown grammar/EOF and
earlier faults/randomized controls. Explicit transport raw full1MiB valid
padded and lexical, raw1MiB+1, output saturation/64-header cap, direct short
output/workspace, argument exit64. If original 8MiB parser admits larger
output, static cap refusal must have empty stdout and no claimed native
reason; if original parser refusal follows saturation, result not claimed.
Inspect static ELF canonical unchanged entry; fresh process exact source,
result extent, no generated Core or arbitrary user-program execution.
