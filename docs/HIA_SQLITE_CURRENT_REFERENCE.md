# Current SQLite component qualification

This source domain restores the complete SQLite platform component from commit
831110b8659a48bf9636997212ca67d5360530f9 into the current source tree. Existing
current Service, Store, JSON admission and common HIA helpers remain current.
The three SQLite HIA files are produced by the original SQLite author using
the current shared authoring library.

## Reference domain

The original thirteen test methods and their complete test files remain
unchanged. Their metadata reference helper explicitly supplies three empty
selector values. The original JSON preflight implementation treats an empty
selector as unselected; the current public implementation rejects an empty
selector. The first current-source run retained all 256 subtests and recorded
this difference as a failure.

`tests/hia_sqlite_current_reference.py` provides an explicit QA reference
scope. It captures the complete original 9,696-byte preflight module from
`tests/fixtures/hia_sqlite_original_preflight_831110.py.txt`, verifies its fixed
whole-file digest, and executes those captured bytes. Only the Store reference
scanner used within the original metadata helper is bound to that implementation.
The helper body, its environment values, all request bytes, all native effects
and all assertions remain unchanged. The native route continues to prohibit
host SQLite, Store, file-policy and JSON implementations during its calls.

The current public preflight function remains unchanged and continues to reject
an empty selector before, during and after the reference scope. Independent
controls verify this boundary, exception cleanup, complete fixture admission
and the unchanged thirteen original methods. The adapter records every actual
reference input, budget and outcome and verifies the captured source and
dispatch at completion.

A result using this scope is a current-component result against an explicitly
retained reference domain. It is not an unchanged-environment rerun of the
original historical test package. The historical complete-source result and
the first failed current-source result remain separate evidence.

## Construction and source registration

The component builder constructs all nine HIA images and the fixed SQLite ABI
bridge from the selected current source. Its compiler and cold report are
explicitly supplied as a separate qualified compiler dependency. Development
construction does not qualify the current source as matching-source cold.

The restored source, author, tests, assembly and reference fixture are listed
in the host source and source-distribution inventories. This development
component is not added to the default Agent package resource inventory or
the independent cold native-source authority. Default package registration
requires the still-open ordinary owner and installation closure.

## Installation boundary

`NativeSqliteStore` is currently an explicit component interface for attach,
release-slot and close, with the original private qualification operations.
The ordinary `AgentStore(native_store=...)` argument selects the separate
`NativeStoreConnection` implementation. It does not select this SQLite
component.

Ordinary SQLite owner creation and selection, complete Store operations,
shared budget/lease ownership and default service deployment still require
their own implementation and full qualification. Component construction or
the thirteen methods must not set ordinary default cutover, whole native
delivery or legacy retirement flags to true.
