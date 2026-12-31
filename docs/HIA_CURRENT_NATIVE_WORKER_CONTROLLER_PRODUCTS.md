# Current native MCP controller construction

This component builds three named products from the explicitly selected Core:
hia-mcp-job-bridge, hia-mcp-request-audit, and hia-mcp-service. Its profile is
current-Core-native-MCP-controller-v1. It does not select the historical
jobs-v1 route extension and does not change the installed public tool catalog.

The source plan reads the actual current bridge, audit and service authors,
their exact ordered roles, their checked-in HIA policies and their syscall
adapter sources. Existing Core paths cannot be shadowed by historical inputs.
Current templates use the admitted assembler only to derive an independent
comparison value. All shipped policy objects and the final packer output come
from the actual cold-admitted B3 and HIA packers.

Each original B3 invocation retains its 20-second, 1 MiB compiler limits.
Composition has the pre-existing separate bridge/audit/service capacities
8/16/64 MiB. The caller must provide the original bounded process owner;
the component does not extend its wall-clock budget. Bridge and audit build
first; service consumes their exact complete BUILD.json receipts and actual
retained ELF bytes from the same Core, cold compiler and source plan. Service
recompiles every bridge/audit role with the current cold-admitted B3 and
independently reconstructs each complete ELF before accepting it. A self-consistent
BUILD.json, file hash and ELF prefix do not prove source-to-byte correspondence.
These additional compilations remain inside the original finite owner.

The whole generated ELF is compared with the independent current template,
all role bytes, CALL rel32 destinations, total file sizes, and embedded bridge
and audit hashes. The native packer then receives empty, truncated, trailing,
wrong-magic and every zero-length role frame. Published products remain held
by file descriptor until every remaining native rejection and every input
closure finishes. Replacement, byte changes, mode changes or physical identity
changes fail the build. Reports preserve partial outputs and closure failures.

The unit suite is an envelope and byte-binding suite. It uses explicitly
synthetic data and grants no native execution qualification. Native compilation
and the positive/negative packer calls are recorded by the real bounded build.
Neither result qualifies full Worker installation, ordinary requests, old-key
recovery, a release subject, or the default sealed memfd route.

Dependencies are the independently reviewed current Worker manifest author
and the closed current Worker product writer (including strict JSON and held
output closure). The target Core identity is supplied explicitly by context.
The implementation prepared in this task is to be tested against acf6643;
8954 and future unions require their own complete source/compile binding.

The boundary suite exposes the standard unittest load_tests hook and a direct
unittest.main entry. It also rejects forged but internally consistent embedded
receipts whose actual ELF differs from the freshly compiled current role bytes.

After explicitly adding this component to a candidate, its standalone standard
suite can be selected with the existing gate runner:

    python tools/run_hia_unittest_gate.py tests.test_hia_current_worker_controller_products

That selection is a new finite component control. The existing 895 workflow's
explicit module list is unchanged and does not cover this component. The retained
manifest-author controls still require their original explicit current-source
context through configure(context); no synthetic context replaces that admission.

## Standalone source-admission scope

The functions and CLI validate captured bytes, raw commit identity and the
declared source rows they consume. They do not independently establish that
the full row map is the selected Git tree. The bounded outer producer must
first admit the ordinary Git repository and complete source rows, then retain
the complete source and Git before/after closure. A context or BUILD.json by
itself does not provide that admission. Reports carry this scope explicitly.

Fresh B3 recompilation and whole-byte comparison are construction evidence
for the captured compiler and current inputs. They do not constitute a
separate semantic or machine-refinement proof. Dependency construction always
uses bridge followed by audit, including after sorted JSON serialization.

The public script entry is also available directly:

    python tools/build_hia_current_worker_controller_products.py --help
    python tools/build_hia_current_worker_controller_products.py --input ABSOLUTE_JSON --input-sha256 SHA256

The standard unit entry can run directly from the repository:

    python tests/test_hia_current_worker_controller_products.py
