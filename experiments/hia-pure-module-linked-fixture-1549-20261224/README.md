# Original stock pure u32 two-module graph/interface/direct-machine functional check

This is a separate **original stock functional check** of one already supported pure numeric module fixture. Exact Hepta source #1549 50fa70272c8f5528172b644b21d3d5630890e451 tree 7525e5bbc2edd81efe5c127950244954aa06df04. It complements prior #1856 detached closed module/interface evidence: this one bounded pure consumer/provider import is actually resolved by the original native graph path. It does not change any previous declaration, raw module interface, open import rejection, owner, primitive type/effect/loan/target gate, default/installed service or authority. General imports, typed FP/vector/aggregate admission, owner/resource/loan modules, production and whole selfhost are not qualified by this fixture.

## Exact original fixture and original path

Use unchanged tests.test_hia_core_module_graph_native.project(increment=7), exactly the pure u32 project used by stock NativeModuleInterfaceTests. The two user-source modules only contain a statically resolved call, u32 constant and wrapping u32 addition, no resource, effect, loan, dynamic pointer or external user operation:

- app.work(a:u32)->u32 calls imported alias use;
- lib.work(a:u32)->u32 computes (a+7) mod2^32;
- original import declaration app.use→lib.work, exact public parameter/result u32, effects empty, nonloan result null.

Stock describe/validate closed provider interface first verified. Then original exact B0 seed and original stock compile_stage interface-graph seed-shared path, exactly as original test fixture (no alternative compiler or fallback). B0 seed719,784 bytes SHA256 453d7169e99cad0d26fa8d888f8607ba756e0c0b054fc171bdff779823509ea7. Original graph HIA source61,190 bytes SHA 35b7a42093ea22ab67ec27c5109646cf90de21ac83209920286c4a191a549452, actually compiled by that seed to88,396-byte native graph image SHA b0c888d84dacf24ca391ec6dc36fcdf2e21005476fa3f570aa8c8edce62150b8. Original seed-shared compiler child returned success at unchanged CPU10s / AS256MiB / output1MiB / workspace1MiB / stack8MiB, source unchanged and forbidden compiler module imports empty. No install or new owner selection.

Original native graph adapt_workspace_interfaces actually inferred provider contract in one observed native graph invocation; original link_module_workspace used one actual native graph invocation and whole-Core admission; original legacy_link used one actual invocation with exact same canonical linked Core bytes. Native graph actual module order [1,0], import target function index1, provider namespace lib, symbol work, linked name f1, signature SHA 5ea06b5b3a5ffe9b07e059cfe35108106e14cc429658682f140933358acc2d52. Typed original source, legacy original input, checked linked Core and import resolution are bound by actual stock reports. Linked Core776 bytes SHA 379f5479559ab6c647dced57cf9288b9505fd9ba97be202322e35242038eab2b, exports work only. Exact original workspace, typed wrapper and linked Core JSON retained.

Stock build_module_workspace object and shared output each used one observed original graph invocation and unchanged direct machine backend, exact linked Core identity:

- object SHA f0c5ad4408ccfd5a16e074b7d0c1f519536e33b48277201a0ab781b39ea00514, identical to actual stock direct emitted object (object route no linker);
- shared SHA e4d860036f541723d606a2277173faa49c744bb1737f947731ed01420739294f, exact sealed loaded shared bytes and observed work symbol verified pre/post independent arithmetic observer.
- **4,109 actual native u32 calls against independent integer result and128 actual stock VM** all PASS. No compiler-generated execution claim conflated with original build receipt.

Independent check_link_binding.py decodes exact already observed linked Core with only pure u32 const/add.wrap/static call; all-input counterexample to (x+7) mod2^32 UNSAT. Independent direct original object/shared ELF parser verifies full non-relocation text equality, exact function spans, actual internal CALL relocation targets work→__hia_native_fn_0→__hia_native_fn_1, two mutated internal CALL targets refused without execution. Stock defensive abort PLT stubs are distinguished from source calls and not executed. This is not a universal machine refinement theorem.

## Original refusal gates, unmodified

Four actual original refusals, no output on failed build and no fallback: changed import parameter type E_HIA_MODULE_CONTRACT after one real graph; private provider import E_HIA_CORE_MODULE after one real graph; unsupported AArch64 stock target E_HIA_MODULE_TARGET before graph/emission (zero graph calls); closed-validator open import E_HIA_MODULE_INTERFACE (requires correctly selected original native graph; zero graph calls). No attempt to bypass or repair unsupported input. Actual pure authorized stock path first attempt passed.

Actual terminal raw report SHA256 9c712dce359e1a3790ed8e16a8d9459819b428467c32d2932370c53ebe64674d, compact actual/PUBLIC_REPORT.json.gz. Complete independent source/relative-call proof in actual/LINK_BINDING.json. Tiny object/shared artifact copies for independent byte inspection only; not installed or selected as an owner. Original full local seed/graph/compiler receipts retained privately; compact report excludes private paths.

Reproduce the original stock functional test route in a fresh isolated directory with exact clean stock source:

    PYTHONDONTWRITEBYTECODE=1 python -B qualify.py --hepta /path/to/stock --output /fresh/private/output
    PYTHONDONTWRITEBYTECODE=1 python -B check_link_binding.py /fresh/private/output --z3-package /path/to/z3-4.15.4

No ordinary gate changes, no fallback route, no production registration or installation, no general native/typed module acceptance or full self-host qualification.
