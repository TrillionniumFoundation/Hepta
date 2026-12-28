# Word64 compiler fixed point and finite execution on two Linux hosts

[Hepta 15953e5](https://github.com/TrillionniumFoundation/Hepta/commit/15953e5f4ed37db5d45d226e5aab9745dd303d6c)
retains the earlier object producer. The selected Word64 owner uses the
351,139-byte source in the [consumer profile](../../../experiments/hia_word64_consumers/README.md).
Both runs replayed the current G3 predecessors, compiled this object owner
and used the resulting four-module pipeline to compile its own source.
All 19 fixed-point products agreed across machines, including the
491,520-byte ELF image and 491,776-byte linked payload.

The [first run](first.json) used a detached Git checkout. The
[second run](second.json) used an independently materialized index.
Both trees were checked against `6ff26137c02e554b2b3ea42755e97eb95d60aca7`.
The 11-control Core cold replay took 68.03 and 160.01 seconds respectively.
Both preserved the 180-second deadline. The modular chain counted 124 native
calls and the recursive and boolean chain counted 160. The fixed-point
reader subsequently admitted the original 20 object-owner calls.

## Program behavior

Each host ran the original [full-program behavior gate](../../../experiments/hia_word64_behavior/README.md)
with the new object owner and the G3 slot packer. Independent admission
reopened the original reports, input requests, backing files and process
records. Target machine code matched between the two hosts.

| Inputs per host | Groups | Entries | Returns | Expected signals |
| --- | ---: | ---: | ---: | ---: |
| Word accesses and boundaries | 76 | 1,027 | 959 | 68 |
| Six direct and mutual recursion programs | 12 | 156 | 150 | 6 |
| Total | 88 | 1,183 | 1,109 | 74 |

Each trial included 68 source compilation and 175 classic ABI bridge
calls. An expected signal requires the original signal, a pre-entry
record, no return record, completed child cleanup and matching physical
output bytes. It establishes neither the exact fault address nor
post-return code integrity. These finite cases do not prove arbitrary
buffer safety, termination or self-hosting of the entire toolchain.

Use `python3 -IB docs/evidence/hia-word64-15953e5/check.py` to compare
the projections. For live replay use the two linked drivers on the pinned
tree, retain each original evidence directory, and run the behavior
admission reader before changing any source or path.
