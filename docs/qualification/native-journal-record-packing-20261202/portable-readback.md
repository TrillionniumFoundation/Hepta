# Additional component readback

The published observer was executed without --sha-flat against clean 9a. It independently reconstructed the unchanged SHA companion as well as both policies and packers in 34 original native-seed calls. It completed with status 0, complete durable logs, and empty stderr. All 13 retained integrity controls, 12 new callback controls, and six complete logical-byte comparisons passed. The generated source, policy and executable bytes are exactly those published at 74b70936b36d0a52e6a72e36803b00d982b68cf1.

- component-portable.json: 31,091 bytes, SHA-256 940c8244cfaf5ffe400e2f6cb49679d98cf65e235ce2b6d020632841597cfba3.
- construction-portable.json: 17,482 bytes, SHA-256 5a9d78d969ae4a31213d237908d4cf210ecdb25dd616e84b72bb80ced0b492d2.

The initial observer failure is retained in initial-observer-refusal-mismatch.json. Its last sample incorrectly expected the existing comparison refusal to exit 74 and append a failed node. The unchanged original actually exits 1 before journalling that node. The observer was corrected to require exit 1, no success receipt, and the exact two prior records. No production change was made for this expectation correction. V2 then passed; its producer excluded process prefixes. V3 additionally combines each node header with its arguments while preserving the independent process/result path, and its full evidence is in component-v3.json. All slower measured samples remain in their original reports.

These are finite component experiments. They do not replace the unchanged full native 180+3-second gate or qualify an installation.
