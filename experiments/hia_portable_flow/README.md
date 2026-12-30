# Editable HIA scalar control flow on five targets

`hia-flow` takes one explicitly selected target and a complete HIA v1 or
v2 source on stdin. The same source can define its own blocks, names,
literals, value dependencies and jumps. The output is one relocatable
object with a C-compatible scalar export. This is a separate experimental
command on Linux x86-64. Existing portable scalar and paired scan commands
retain their previous profiles.

Try editing [mix.hepta](mix.hepta), [loop.hepta](loop.hepta),
[logic.hepta](logic.hepta) or [late.hepta](late.hepta). The loop exchanges
two live values on a self edge for the requested number of rounds modulo
32. The saturation example places its entry block after a return block.

## Build and assemble

From the Hepta root set `ALL` to the trusted static `hia-all` seed from
`experiments/hia_all_pipeline`. The exact digest is in [build.sh](build.sh).
The build needs Bash, GNU coreutils, sed and patch. Output goes to a fresh
private directory.

~~~sh
set -eu
umask 077
d=experiments/hia_portable_flow
work=$(mktemp -d)
bash "$d/build.sh" "$PWD" "$ALL" "$work/bin"
"$work/bin/hia-flow" --describe
for target in x86_64-unknown-linux-gnu aarch64-unknown-linux-gnu \
    aarch64-linux-android arm64-apple-macos13 arm64-apple-ios16.0
do
    "$work/bin/hia-flow" "$target" < "$d/loop.hepta" > "$work/$target.o"
done
~~~

Only `hia-flow`, `frontend` and `flow` from the private installation are
needed for subsequent assembly. The launcher checks both program digests,
sets the target header, runs two HIA binaries and publishes bytes on
success. The first parses the original assembly into primitive Core.
The second checks the whole program, assigns stack slots and emits the
machine code, branch displacements, symbol table and object container.
Assembly needs no C, LLVM, Python, external assembler or device access.

## Language and ABI

| Feature | Admitted scope |
|---|---|
| Input | HIA v1/v2, primitive Core v8/v9, one explicitly exported function |
| Public ABI | Zero through six `u32` arguments, one `u32` result, empty effects, no return-loan metadata |
| Export name | Up to 63 admitted identifier bytes, no leading underscore, `main` and `start` reserved |
| Control flow | `jump`, `branch`, `ret`, joins, backward edges, self edges, non-first entry |
| Graph | At most 16 blocks, 12 parameters per block, 40 edge arguments summed over the graph |
| Storage | 128 block parameters and operation results combined, framed Core up to 65,536 bytes |
| Integer operations | `u32` constants, `int.add.wrap`, `int.sub.wrap`, `int.mul.wrap` |
| Bit and boolean operations | `bit.and`, `bit.or`, `bit.xor`, `bit.not`, `bool.and`, `bool.or`, `bool.not` |
| Predicates | `compare.eq`, `compare.ne`, `compare.lt`, `compare.le`, `compare.gt`, `compare.ge`, `select` |

Boolean values can flow through blocks. The inherited frontend and
admission arenas have independent limits. An input inside the numerical
caps can still be refused. There are no buffer operations, calls or checked
arithmetic in this profile. An admitted loop can run forever. Callers remain
responsible for termination and for a valid stack and platform ABI.

Every call reserves a 576-byte frame. There are 16 staging slots followed
by 128 value slots of four bytes each. All incoming edge arguments are
read into staging before any destination is written. This preserves swaps
and repeated inputs, including on backward edges. The command uses stack
slots for every definition and makes no speed or global optimization claim.

Linux x86-64 uses the SysV integer ABI. Linux ARM64 and Android share the
same AAPCS64 leaf ELF. Apple ARM64 uses Mach-O and an underscored symbol.
The minimum platform is macOS 13 or iOS 16 for devices. Results on other
CPU families, Apple simulators, loaders and application runtimes remain open.

## Replay

The recorded check used Linux x86-64, Hepta's Python dependencies, Z3
4.15.4, GNU as 2.44, Debian Clang/LLD 20.1.8 and qemu-aarch64 10.0.13.
Set LD_LIBRARY_PATH if required by the local LLVM installation.
The check refuses to run Linux test images with changed digests.

~~~sh
python3 -IB "$d/check.py" --hepta "$PWD" --install "$work/bin" \
  --llvm-bin "$LLVM_BIN" --qemu "$QEMU_AARCH64" > "$work/report.json"
diff -u "$d/observed.json" "$work/report.json"
python3 -IB "$d/author.py" "$PWD" > "$work/flow.hepta.inc"
cmp "$d/flow.hepta.inc" "$work/flow.hepta.inc"
~~~

[check.py](check.py) verifies 15 programs in both spellings on five targets,
150 object generations. The corpus exercises all 18 operations, arities
zero through six, a 127-operation chain, a 16-block graph and a loop
that exchanges arguments on a self edge. [oracle.py](oracle.py) generates
mnemonics from the checked Core graph independently of the HIA numeric
encoders. GNU as for x86 and Clang's assembler for ARM reproduce every
text byte. Both spellings produce identical complete objects per target.
The checks include 59 rejected invocations and no published partial object.

On each of native Linux x86-64 and QEMU Linux ARM64, 1,733 calls agree
with Hepta's reference VM. The Android, iOS and macOS SDK-free cross-links
retain the exact 15 exported functions each. These are unsigned or
freestanding link checks. No target device, SDK or mobile loader was used.

[bounds.py](bounds.py) checks frame separation, simultaneous moves with
arbitrary aliasing of inputs, branch displacement ranges, unsigned
condition flags, low-product arithmetic and boolean inversion. Two false
claims produce counterexamples. These are local model results. They rely
on conventional ISA semantics and do not establish universal compiler
correctness, termination or memory safety of arbitrary programs.

[flow.hepta.inc](flow.hepta.inc) is the native backend prefix. The optional
[author.py](author.py) regenerates it from typed builder source without
reading fixtures. The build appends the repository's existing Core
admission code. [offset.patch](offset.patch) reserves eight leading bytes
for the target tag in both JSON passes. It reuses the framing changes from
the earlier ARM64 scalar command.
