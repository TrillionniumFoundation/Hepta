# Physical Android Wi-Fi loss and original-session cold recovery

This observer extends the separately installed Android LAN component qualified
at `0c58990a73875458c913a6639da910e5dac33af9`. It uses the original APK,
both original final ELFs, the original authenticated LAN client, and the four
already committed requests. It does not rebuild, reinstall, clear application
data, change a saved network, or transfer business calls over ADB.

## Exact observation

The observer first checks the complete original qualification report and
eleven transferred source/asset files, the selected physical USB device,
the installed APK and both ELF hashes, the original state and every original
receipt. A fresh 600-second observation session starts only after the preceding
session is explicitly disabled.

It executes a new v8 request over the real WLAN, verifies the complete original
receipt, then disables that phone's Wi-Fi. It must observe the disabled setting,
absence of the original WLAN address, and failure of an original 10-second
client connection before acceptance. The application is then stopped and
restarted while offline. Its listener must retain HOLD and its original bound
address, session, key, sequence, connection allowance and elapsed deadline.

After Wi-Fi returns to the same original network and address, a local status
operation resumes the retained listener. Authenticated LAN calls recover the
original new and historical v8/v9 receipts, adopt v9, execute a second new native
request, roll back to v8 and replay the old identities. All four historical
receipts must remain byte-identical. The final state has six committed requests,
v8 selected, generation four and no pending execution.

The original native CPU 2-second, address-space 256 MiB and 3-second total
work/cleanup bounds remain unchanged. The original 96-connection/600-second
session, 8-second server watchdog and 10-second client deadline remain unchanged.
A physical run retains every command and complete client/server wire record.

## Recovery observer

Before disabling Wi-Fi, a separate process must publish and fsync READY with its
actual PID, original parent identity and the original 60-second total deadline.
That total reserves 31 seconds for selecting the exact USB device, restoring
Wi-Fi and observing its enabled setting. Parent disappearance triggers early
restoration. Normal completion restores the original state and disarms the
guard. This is a bounded task-owned child guard; it does not claim survival of
host failure or termination of the entire containing runtime unit.

Private session keys, USB inventory and Wi-Fi identity remain in the private
custody directory. Public output has only their hashes or selected non-secret
projections. A source failure never upgrades the previous parent qualification.

## Validation and claim boundary

```sh
python -I -B tools/test_hia_android_wifi_observer.py -v
python -I -B tools/qualify_hia_android_wifi_recovery.py \
  --input-dir /exact/original/qualified/android-lan-inputs \
  --output /fresh/separate/observation
```

The three guard controls use real local processes and a temporary isolated USB
command double. They cover durable READY/disarm without any USB call, actual
owner death with only the selected restoration commands, and refusal to mutate
a different USB identity. They provide no physical-device qualification.

A physical PASS requires the actual radio and WLAN observations, original
request/receipt identity, complete loaded byte verification and final cleanup.
It does not claim an inflight radio cut after authenticated acceptance, phone
reboot, physical Linux distribution qualification, iOS qualification or a
complete common Runtime/Hepta delivery. The original TCP-reset test keeps its
separate evidence scope.

## Executed physical qualification

The original observer frozen at `4a9955d9ef504fa67ebdef5a442fc88641462c82` completed the physical Motorola radio-loss/cold-recovery profile with empty cleanup errors. A separate physical Mac independently verified both final ELFs, all six distinct original native receipts and twelve refusal controls. The exact execution, original limits, full archives, earlier reference failures, and qualification boundary are retained in [the evidence record](../evidence/hia-android-wifi-cold-recovery-20261203-2c4ada/README.md). The source and installed product identified above remain the authority for that observation.
