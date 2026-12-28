# iOS probe preflight, 2026-12-28

[The Mac preflight](../../../experiments/hia_ios_scan/device_preflight.py)
repeats the [native guard, linker and code checks](README.md) and checks
the linked Probe with `codesign --verify --strict`. It reads CoreDevice's
local JSON inventory with `devicectl list devices`. It requests no pairing,
device preparation, application installation or process launch. The
inventory can contain cached state. This command cannot establish a live
device connection or certify application execution.

[The recorded run](ios-preflight.json) returned **2**. Xcode listed
one physical arm64-compatible iOS device as paired with developer mode
enabled. Its tunnel was disconnected and developer disk image services
were unavailable. The Mac's developer tool also reported that its local
package setup failed for lack of authorization. No elevated installation
was requested. The linked payload matched all 18 machine-code bodies.
The existing build explicitly disables ad hoc signing, so signature
verification failed as expected.

Run on an Apple Silicon Mac with Xcode and Python 3.14.

```sh
python3 -IB experiments/hia_ios_scan/test_device_preflight.py
python3 -IB experiments/hia_ios_scan/device_preflight.py
```

The parser targets CoreDevice JSON version 5. It filters for physical iOS
hardware, refuses ambiguous selection and leaves absent DDI evidence
unconfirmed. It publishes no device identifiers. The five parser tests
use isolated data. No test fixture can serve as the tool's inventory.

Exit 2 reports preflight blockers. A link or native check failure stops
the program before it prints a complete report. The current unsigned
build cannot pass a signature prerequisite. A signed, provisioned
application must still be installed and executed on a connected phone,
and its four rounds of 234 checks must be independently verified before
recording a physical pass.
