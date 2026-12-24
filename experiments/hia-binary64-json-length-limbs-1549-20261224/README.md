# Stage 1: HIA binary64 JSON length limb and normalized power-of-ten bridge

Finite binary64 compact JSON length work, foundational stage only, on exact
Hepta #1549 source `50fa70272c8f5528172b644b21d3d5630890e451`,
tree `7525e5bbc2edd81efe5c127950244954aa06df04`.

Adapt the integer arithmetic and compressed powers-of-ten normalization from
David Tolnay's **MIT**-licensed Rust zmij **1.0.23**, which credits Victor
Zverovich's C++ implementation, Schubfach/yy, and Dougall Johnson's compressed
power-of-ten method. Original immutable `src/lib.rs` 66,044 bytes SHA-256
`0bdb8cd6a8835af08b5ca60956df283732f1b5aa940c750b1ec5dc78bf245b61`.
Its exact MIT notice is included. Source generator refuses any other input
digest. This is a scoped independently generated HIA port, not upstream
zmij or serde_json modification.

**Actual stock HIA**: 15 primitive functions, 320 operations, 7 integer
scalar exports. The exact checked unsigned arithmetic uses 32-bit schoolbook
limbs, upper 64 of 128-bit multiplication plus addend, and high 128 bits of
192-bit multiplication. Boolean carry must be mapped with explicit
`select` (the initial bool-to-int.cast experiment correctly refused
E_HIA_TYPE; no checker changed).

Five actual Z3 4.15.4 UNSAT compositional obligations verify the exact
actual limb extraction/reconstruction and upper bounds, checked constant
shift conditions, abstract four partial-product carry reconstruction modulo
128, high-half addend carry and high-128-of-192 carry. The abstract products
are bound to the original verified Core's four specific 32-bit operand
products. Exact mathematical range bounds make each native 64-bit partial
product untruncated, and the schoolbook decomposition makes the composed
128-bit/192-bit product exact. This is a compositional source-level
arithmetic proof, not an end-to-end ISA refinement proof. One deliberately
stock-admitted incorrect carry variant has actual wrong VM result and is
never machine executed.

All 618 normalized table rows (k=-293..324) exactly match the original
28 minor / 23 major / 20 fixup compressed table algorithm and an independent
integer rational floor normalization (all source positions, not samples).
The HIA generated balanced selectors and compressed multiply/normalize
reconstruct both limbs. Checked conversion range outside the table returns
zero pair (no valid normalized high limb is zero). All 618 valid indices
and 4 explicit invalid indices are actually exercised through each
public table wrapper in both VM and native machine calls.

- 1,904 actual stock VM scalar calls.
- **43,304 actual stock x86-64 integer-register calls** across all
  arithmetic and table wrappers, exact independent arbitrary-precision
  oracle match. Original complete ELF linked text 18,002 bytes is
  independently bound through all 38 original relocations and compared
  before and after actual bounded scalar calls.
- Linux AArch64 original stock object 22,096 bytes, independently inspected
  but **not executed**. The 15,736-byte data archive contains the three
  exact original machine artifact streams; no deployment or install.

The full finite binary64 shortest decimal conversion and final JSON length
formula are **not implemented in this stage**. It is a validated primitive
foundation for that next stage; no typed FP ABI, grammar, default profile,
owner, resource, installing action, production or universal safety claim.

Reproduce using the exact clean Hepta source, original immutable zmij source
file, and independently supplied pinned Z3 4.15.4 package/library:

```sh
python3 -I -B generate_limb_table.py --zmij-source <exact-lib.rs> \
  --output <fresh-generated-source>
python3 -I -B qualify_limbs.py --hepta <exact-clean-Hepta-1549> \
  --z3-package <Z3-4.15.4-package-root> --zmij-source <exact-lib.rs> \
  --source-dir <fresh-generated-source> --output <fresh-external-results>
```
