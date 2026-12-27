# One, two and three simultaneous M3 qualifications

Hepta [0ef53ce](https://github.com/TrillionniumFoundation/Hepta/tree/0ef53ce37e3faf910b85c13d7d74c731cc16f481)
ran against [Runtime 6a03cb4](https://github.com/TrillionniumFoundation/hepta-runtime/tree/6a03cb4030f40aad6bacecc6c8a67f4a0cc66356)
on the same Linux development host A as the [earlier runs](../capacity-m3).
The release build used Cargo 1.95.0 and the repository lockfile. The change
keeps a stopped observation channel separate from the state of the job.
Loss of an observation leaves the original handle intact. No second effect
is submitted by this path.

| Concurrent driver processes | Profiles | MCP calls | Checks | Terminal jobs | CLI refusals |
| ---: | --- | ---: | ---: | ---: | ---: |
| 1 | Direct | 106 | 21 | 29 | 9 |
| 2 | Direct, Core | 215 | 47 | 59 | 20 |
| 3 | Direct, Core, JSON/Core | 370 | 77 | 91 | 33 |

Each driver used the official Hepta observer with a private loopback SSH
fixture and three transport sessions. The concurrent drivers have separate
processes, workspaces and test roots. Direct took about 300, 290 and 331 s
respectively. In the last group Core took 478 s and JSON/Core 843 s.
All original jobs in these six reports have terminal publication, success
and exit 0. All expected refusals happened outside MCP. Cleanup errors and
generated-object invocations were both zero. The three driver processes
do not establish concurrency within a single long-running server. These
runs neither explain nor replace the [two earlier failures](../owner-recovery).
No installed service was modified. The later unified build has its own checks.

## Verification

Run `python3 -I -B check.py` for pinned local summaries. This uses only
published fields. The private reports contain machine names and paths.
`extract.py` checks the originals, including binary, sources, manifests,
both actual object hashes and sizes, owner lifecycles and cleanup. Its input
paths refer to separate Hepta and Runtime development workspaces.

```sh
python3 -I -B extract.py "$INSTALLATION" --runtime-root "$RUNTIME_BUILD" | cmp - observed.json
```

For a new trial use an independent installation at those exact commits with
the same build and the prerequisites in the scripts. Run the following only
on a prepared Linux development host with permission to use temporary local
sshd instances. Each width has its own output names. A changed binary
requires a separately reviewed pin and will fail this reproduction.

```sh
for width in 1 2 3
do
  python3 -I -B replay.py "$INSTALLATION" --runtime-root "$RUNTIME_BUILD" --width "$width" || exit 1
done
```

New report hashes and wall times will differ. The installation and transport
roots must be private, outside the source trees, and writable by the owner.
