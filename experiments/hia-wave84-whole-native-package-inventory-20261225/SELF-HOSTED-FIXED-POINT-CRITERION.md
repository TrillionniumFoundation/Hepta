# Whole-native self-hosted fixed-point acceptance criterion (planning only)

The original HIA cold qualification remains authoritative and unchanged. This is a separate future acceptance condition for the user’s stronger goal: a full HIA-native toolchain capable of producing itself, not merely a native leaf reached through a Python-hosted selected compiler.

Let S denote one frozen complete HIA-native toolchain source closure and E one declared reproducible environment, tool inputs and invocation. Let C0 denote the exact authorized prior bootstrap compiler. Define C1 = build(C0,S,E), C2 = build(C1,S,E), C3 = build(C2,S,E). Retain original stage outputs, process terminal records and actual artifact hashes. After independently qualifying language semantics and all supported backend profiles, require the complete specified artifact roster and bitwise equality C2=C3 for each separately declared reproducible build profile. This is a compiler fixed-point check, not a proof of semantic correctness. Also require a fresh independent reproduction from the exact published source and specified environment, independent original-language conformance and no old hosted compiler role in the declared production toolchain path; reference-only tooling may remain in a separately labeled qualification tree until retirement is safe.

The input source/target semantics, standard/toolchain component roster and artifact comparison domain must be fixed before the run. Record which toolchain components are required by the production path and explicitly distinguish independent qualification utilities. Never count a prior candidate or staged placeholder as a fresh C1/C2/C3. Preserve original cold timing results as-is; a new fixed point experiment does not waive the original qualification gate, claim a successful cold start, or authorize deletion/default changes.

Method precedent (official technical documentation, checked 2026-12-25):
- GCC’s native three-stage compiler bootstrap and stage2/stage3 comparison: https://gcc.gnu.org/install/build.html
- Rust compiler stage definitions and same-result stage3 test: https://rustc-dev-guide.rust-lang.org/building/bootstrapping/what-bootstrapping-does.html
- Reproducible Builds definition and specified artifact/environment comparison: https://reproducible-builds.org/docs/definition/
- Independent environment variation and scope: https://reproducible-builds.org/docs/adding-build-variance/

Current HIA status: OPEN. The W62 candidate's original cold run timed out; W79 combined proposal is static only and W82 first selected path is still in progress. No additional self-hosted execution, package change, or closure is claimed by this plan.
