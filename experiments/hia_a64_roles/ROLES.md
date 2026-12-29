# Per-program results for Android ARM64

All 58 rows passed both trials. Each source name omits the .hepta suffix.
Calls cover direct invocations, continuations and semantic controls.
Return values are the unsigned HIA results in call order. A service can
return a length, operation number or rejection. Planned system calls
are data only. Readback sums the result word and all selected memory
ranges per program per trial. Times sum audited application calls in
microseconds. Compilation, linking and plain repeats are excluded.

| Original source | Observation | Calls | Return values | Readback bytes | Trial 1 µs | Trial 2 µs |
| --- | --- | ---: | --- | ---: | ---: | ---: |
| `agent_response_schema` | Accepted a read reply and rejected an empty object | 2 | 0, 1 | 3,792 | 996.510 | 668.594 |
| `job_terminal_receipt` | Classified completion, unknown effect, timeout, cancellation and failure | 5 | 16, 16, 16, 16, 16 | 3,112 | 733.751 | 778.749 |
| `mcp_input_diagnostic` | Accepted read arguments and reported a missing catalog field | 2 | 0, 128 | 134,672 | 1,396.198 | 2,243.698 |
| `mcp_job_bridge_audit` | Planned openat, openat | 2 | 1, 1 | 848 | 43.593 | 45.155 |
| `mcp_job_bridge_bootstrap` | Planned getpid, getppid | 2 | 1, 1 | 528 | 38.854 | 36.614 |
| `mcp_job_bridge_compat` | Yielded to module 4, phase 0 | 1 | 6 | 904 | 48.229 | 31.510 |
| `mcp_job_bridge_fence` | Yielded to module 2, phase 60 | 1 | 6 | 328 | 17.448 | 13.386 |
| `mcp_job_bridge_files` | Planned openat | 1 | 1 | 520 | 21.563 | 22.552 |
| `mcp_job_bridge_json` | Decoded a seven-node JSON tree | 1 | 593 | 1,032 | 178.333 | 226.510 |
| `mcp_job_bridge_packer` | Packed inert segments with checked ELF size and payload | 1 | 1595 | 1,800 | 104.844 | 155.781 |
| `mcp_job_bridge_pages` | Planned memfd_create | 1 | 1 | 968 | 51.354 | 36.093 |
| `mcp_job_bridge_process` | Yielded to module 4, phase 0 | 1 | 6 | 840 | 33.594 | 23.437 |
| `mcp_job_bridge_provider` | Requested JSON decoding at offset 0 | 1 | 4 | 456 | 21.094 | 20.781 |
| `mcp_job_bridge_registry` | Yielded to module 7, phase 0 | 1 | 6 | 520 | 19.011 | 16.979 |
| `mcp_job_bridge_replay` | Yielded to module 2, phase 83 | 1 | 6 | 392 | 37.813 | 19.271 |
| `mcp_job_bridge_result` | Yielded to module 9, phase 90 | 1 | 6 | 328 | 15.312 | 14.792 |
| `mcp_job_bridge_status` | Requested JSON decoding at offset 50,331,648 | 1 | 4 | 520 | 18.385 | 20.729 |
| `mcp_job_bridge_transactions` | Planned openat | 1 | 1 | 648 | 22.448 | 22.188 |
| `mcp_job_bridge_transport` | Planned memfd_create | 1 | 1 | 584 | 23.489 | 27.500 |
| `mcp_request_audit_archive` | Yielded to module 1, phase 0 | 1 | 6 | 4,680 | 59.115 | 35.104 |
| `mcp_request_audit_archive_query` | Planned clock_gettime | 1 | 1 | 262,728 | 985.416 | 684.375 |
| `mcp_request_audit_batch` | Requested processing of a one-byte range | 1 | 2 | 776 | 25.052 | 30.937 |
| `mcp_request_audit_files` | Yielded to module 0, phase 3 | 1 | 6 | 648 | 34.844 | 19.636 |
| `mcp_request_audit_history` | Yielded to module 11, phase 0 | 1 | 6 | 4,360 | 35.208 | 32.083 |
| `mcp_request_audit_index` | Planned clock_gettime | 1 | 1 | 392 | 22.500 | 19.844 |
| `mcp_request_audit_index_tree` | Returned a 64-byte page-read plan | 1 | 64 | 328 | 20.156 | 30.156 |
| `mcp_request_audit_intent` | Yielded to module 1, phase 0 | 1 | 6 | 4,616 | 37.605 | 39.375 |
| `mcp_request_audit_json` | Decoded a seven-node JSON tree | 1 | 593 | 1,032 | 142.813 | 228.021 |
| `mcp_request_audit_layout` | Yielded to module 4, phase 0 | 1 | 6 | 4,616 | 42.812 | 40.625 |
| `mcp_request_audit_leases` | Yielded to module 0, phase 1 | 1 | 6 | 392 | 20.520 | 29.896 |
| `mcp_request_audit_metadata` | Planned fstat and handled absence | 2 | 1, 6 | 784 | 58.021 | 48.906 |
| `mcp_request_audit_open` | Yielded to module 0, phase 1 | 1 | 6 | 456 | 20.000 | 18.854 |
| `mcp_request_audit_packer` | Packed inert segments with checked ELF size and payload | 1 | 1546 | 1,800 | 126.927 | 103.594 |
| `mcp_request_audit_records` | Reported procedure error 6 in the isolated input state | 1 | 6 | 456 | 24.531 | 49.584 |
| `mcp_request_audit_recovery` | Yielded to module 14, phase 0 | 1 | 6 | 4,488 | 33.282 | 35.313 |
| `mcp_request_audit_response` | Yielded to module 0, phase 2 | 1 | 6 | 328 | 24.531 | 18.958 |
| `mcp_request_audit_retention` | Planned fstat | 1 | 1 | 456 | 29.687 | 20.468 |
| `mcp_request_audit_root` | Reported procedure error 11 in the isolated input state | 1 | 6 | 456 | 28.281 | 34.687 |
| `mcp_request_audit_scan` | Planned openat | 1 | 1 | 456 | 41.979 | 32.709 |
| `mcp_request_audit_session` | Planned geteuid, getpid, getppid, prctl | 4 | 1, 1, 1, 1 | 9,696 | 129.010 | 114.218 |
| `mcp_request_audit_write` | Planned fstat | 1 | 1 | 392 | 30.052 | 32.187 |
| `mcp_service_admission` | Returned original arguments and refused changed catalog identity | 2 | 95, 4294967265 | 13,200 | 1,519.531 | 1,493.332 |
| `mcp_service_audit_transport` | Set the unsuccessful audit flag on an incomplete operation | 1 | 6 | 520 | 20.781 | 25.364 |
| `mcp_service_bootstrap` | Planned geteuid, getpid | 2 | 1, 1 | 784 | 35.260 | 31.354 |
| `mcp_service_config` | Rendered the synthetic configuration and refused an empty object | 2 | 1019, 4294967280 | 7,056 | 1,865.728 | 2,837.344 |
| `mcp_service_dispatch` | Routed history unavailability to module 2, phase 19 | 1 | 6 | 840 | 108.542 | 61.667 |
| `mcp_service_files` | Planned openat | 1 | 1 | 520 | 21.614 | 23.854 |
| `mcp_service_json` | Decoded a seven-node JSON tree | 1 | 593 | 1,032 | 144.114 | 226.875 |
| `mcp_service_packer` | Packed inert segments with checked ELF size and payload | 1 | 2123 | 2,376 | 185.104 | 129.323 |
| `mcp_service_response` | Requested pure operation 1 at offset 100,663,296 | 1 | 5 | 520 | 26.718 | 28.437 |
| `mcp_service_scheduler` | Planned memfd_create | 1 | 1 | 584 | 20.157 | 22.500 |
| `mcp_service_session` | Returned a complete JSON-RPC ping reply | 1 | 43 | 456 | 33.594 | 36.302 |
| `mcp_service_setup` | Selected a seven-byte key in the synthetic configuration | 1 | 4 | 1,608 | 50.573 | 45.729 |
| `mcp_service_state` | Planned openat, openat | 2 | 1, 1 | 848 | 52.970 | 47.499 |
| `mcp_service_stream` | Planned fcntl, fcntl then yielded to module 6 | 3 | 1, 1, 6 | 1,112 | 70.469 | 58.750 |
| `mcp_service_transport` | Planned memfd_create | 1 | 1 | 520 | 23.802 | 19.583 |
| `sha256_stream` | Initialized, updated twice and finalized 32 matching digest bytes | 4 | 0, 0, 0, 32 | 3,872 | 969.896 | 1,304.844 |
| `worker_config_json` | Measured three keys and nesting depth two | 1 | 0 | 328 | 32.187 | 56.510 |
