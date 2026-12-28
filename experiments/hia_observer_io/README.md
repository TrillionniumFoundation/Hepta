# Cold qualification timing and native observer transfers

## Five retained runs

The [read-only summary](profile_cold.py) reads receipts from existing M3
chain directories. [The observations](profiles.json) contain no source
or output paths. The four failed attempts used the same source manifest.
The earlier pass used a different manifest. The observer host and
qualification driver have identical hashes in all five records.

| Run | Last reference | B0 receipt | Last control | Phase process receipts | Cold report total |
| --- | ---: | ---: | ---: | ---: | ---: |
| Host A, 1 | 26.70 | 57.63 | 112.83 | 0 / 38 | 183.66 |
| Host A, 2 | 21.23 | 24.86 | 46.42 | 2 / 38 | 194.26 |
| Host B, 1 | 24.67 | 28.70 | 36.67 | 18 / 38 | 181.14 |
| Host B, 2 | 32.47 | 36.71 | 46.70 | 12 / 38 | 180.95 |
| Host A, historical pass | 11.69 | 13.49 | 17.19 | 38 / 38 | 72.36 |

All times in seconds. The first three columns are approximate file
modification offsets from the cold request. File copies that reset
timestamps can invalidate the offsets. The last column is the outer
reported elapsed time, including supervision and follow-up checks.
Every attempt retained the 180-second admission deadline and 3-second
cleanup budget. Cleanup was unconfirmed for Host A, attempt 2. Its two
phase process receipts had no completed archive timestamp. No timeout
or incomplete process receipt establishes acceptance.

Host A, attempt 2 spent 123.10 seconds inside each of two concurrent
names workers. The matching historical workers took 6.91 seconds each.
In the first failed attempt the gap between B0 and the final control
exceeded the sum of individual control intervals by about 37.4 seconds.
The corresponding historical gap was about 0.1 seconds. The gap also
includes host work outside timed calls and scheduler delays. These
observations cannot identify a single cause.

## Independent transport comparison

[bench.py](bench.py) checks an experimental memory-file route against
the ordinary pipe route on a separate Linux x86-64 host. The observer
ELF and B3 compiler were taken from the historical passing qualification.
All four input hashes are fixed. Each trial launches a fresh child,
checks the complete response apart from its native duration word, and
compares stderr, process exit, ABI result and shared-output behavior.
The memory-file route seals the request before launch and the response
after termination. It keeps the existing 20-second execution timeout,
observer image, child limits and environment. It changes the seekability
of the input and output descriptors. This experiment leaves the normal
qualification path untouched.

[Run 1](run1.json) and [run 2](run2.json) each interleave 48 pairs per
case, reversing order on each pair. The table shows medians in milliseconds.
Intervals include setup, launch, transfer and collection. The comparison
excludes the surrounding phase orchestration, archive work and disk writes.

| Case | Pipe 1 | Memory file 1 | Pipe 2 | Memory file 2 |
| --- | ---: | ---: | ---: | ---: |
| Compile bytesum | 8.941 | 4.735 | 9.517 | 5.748 |
| Invalid source | 8.661 | 3.504 | 7.054 | 3.144 |
| Insufficient output | 3.711 | 2.967 | 3.787 | 3.022 |
| Small execution | 0.353 | 0.380 | 0.359 | 0.404 |
| Truncated frame | 1.328 | 0.782 | 1.342 | 0.838 |

Large transfers improved in both runs. Small executions regressed.
The results support further testing on large frames. The speed change
for a whole cold qualification remains unknown. The observer comparison
does not launch a cold chain or reuse a live process.

## Repeat

The evidence directory must contain the pinned `native-observer.elf`
and `B3.image.bin` from a verified earlier qualification. Retain original
file times for the separate profile command.

```sh
python3 -IB experiments/hia_observer_io/profile_cold.py "$CHAIN_A" "$CHAIN_B"
python3 -IB experiments/hia_observer_io/bench.py "$EVIDENCE" --pairs 48
```
