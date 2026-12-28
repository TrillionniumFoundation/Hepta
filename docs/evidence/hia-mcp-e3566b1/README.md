# Worker transport on e3566b1

The [two-machine trial](CROSS_HOST.md) ran the ordinary Worker from a
separate macOS controller. Its independent receipt checks cover every
original job and the restart sample. The [local SSH trial](local_ssh.json)
used a different binary and private environment. It recorded 39 calls
across four transport sessions and a separate 42-call Assembly trial.
The results describe separate runs. Neither result qualifies the native
M3 combination or the production service.

## Local SSH profiles

The [four-profile receipt](local_ssh_full.json) contains the same default
record shown above. Count that record once. The private Linux trial passed
168 checks across 41 transport sessions. It used local SSH. The separate
Mac-to-Linux result has its own controller, operation and replay digests.

| Profile | Checks | Sessions | Observed scope |
| --- | ---: | ---: | --- |
| Default | 16 | 4 | 39 baseline calls, plus 42 Assembly calls |
| Extended | 44 | 11 | 76 shared and 105 leaf calls with lease release |
| Typed | 18 | 6 | 71 workspace calls with pinned graph, object and linker |
| ARM64 | 90 | 20 | 16 object and proof cases on the x86-64 host |

The ARM64 objects did not run on target hardware in this trial. The
[physical Android run](../hia-service-846f109/README.md) used a separate
service fixture and source identity.
