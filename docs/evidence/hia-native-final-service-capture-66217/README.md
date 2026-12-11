# Final-source service capture fixture selection

This component provides a new, explicit test scope for the current 1878-source authority. It adds files only. The original service reader, original capture tests, historical fixtures, counts, pins, both physical workflows and the preceding workflow-history component are unchanged.

## Why the scope is needed

The retained `tests.test_hia_service_source_capture` imports a historical scope that expects the complete 1911-source authority. The physical current authority has 1878 sources after an explicitly recorded retirement and final additions. Passing those current bytes directly to the historical reader correctly fails; changing the old reader or its expected count would destroy the retained obligation.

The new scope walks the existing complete byte relations in their declared order: 1878 final, 1876 retirement, 1934 public/typed, 1924 typed, 1912 current, and 1911 service. Every boundary invokes its existing inverse and complete forward replay. The service reader receives its original exact 1911 bytes. Nested common and frontend fixtures receive their original 1898, 1907, and 1910 bytes through the existing retained scopes. No physical authority is rewritten, and no retired source is represented as a current physical source.

## What is preserved

The full original service module is authenticated by its fixed byte count and SHA256. Exactly two named AST statements select the private historical data view: the retained-scope import and the service test setup authority read. Reversing those two selections must restore the entire original AST before the module is discovered. Nested existing scopes retain their own complete source pins and AST inverses.

The new `tests.test_hia_native_final_service_source_capture` exposes all four original classes and all 18 original test methods. Their assertions, historical counts, source observers, refusal controls, and command bodies remain present. The ordinary checks performed here discover those methods but do not execute them; later full workflow qualification remains required.

## Executed validation

`python3 -B -m unittest tests.test_hia_native_final_service_capture_scope -v` ran once: **4 tests passed in 2.210 seconds**. The command ran with guards covering child-process creation and network connections during project imports and every test.

The checks verify the complete authority chain, all 18 original method names and original fixture counts, and the actual final selector's full 1878-path domain. A separate ordinary positive fixture creates 1878 small files and invokes the existing final capture function with its entire code object unchanged. A private in-memory Git oracle is the sole global override; the production module and function globals remain unchanged. The 11 expected identity/tree/blob queries return explicitly synthetic fixture data. The real file descriptor reads, Git blob computations, manifest framing, output publication, and terminal readback run against those ordinary files. The complete output manifest is independently reconstructed and compared byte-for-byte.

This is source-only positive capture evidence. It is not an actual repository Git capture, native execution, cold replay, installed-worker test, or full CI result. No original historical test method or native load was executed. All qualification remains **HOLD**; no previous qualification is inherited.

## Next boundary

The workflows still name their old entrypoints in this component. A following independently recorded workflow successor must select this complete retained test module and the existing final current-source capture/prepare/products/frontend/export chain, while retaining full workflow history and every original budget, phase, node, owner and qualification requirement.
