# F24 original bootstrap equality failure

`RESULT.json` records the actual failure at source commit
`19770161b2589ff80457482f96f8006b3da81693` and tree
`2de877afbc69f2f5dd81028499aec3d63f68014c`.

The complete original Core, Formal and native-parent transport ZIPs are retained,
including their native images, receipts and all physical journal bytes. Each
original journal has 8,000 complete encoded chunks and 1,102 complete successful
records. The next original operation is the whole-image equality assertion at
sequence 1102. Its actual operands differ by 668 bytes. All three original
builders returned exit 1 before cold qualification began. This is a failure,
with no installation or subsequent cold qualification claimed.

`INDEX.json` pins every byte of the 29,957,724-byte packet, its 87 members and all
115 bounded text carriers. Each ZIP was read completely with ZIP CRC checks;
each journal was decoded completely using the exact original pure specification
decoder and strictly checked physical backreferences. The original plan bytes
and every successful journal node input were compared in full. The next
comparison was independently evaluated from the actual live operands.

To restore all original data into a fresh, nonexistent directory:

```sh
python3 restore.py /tmp/hia-f24-original-failure-restored
```

The restored `f24-root/original-failures/decode_original_journals.py` can then be
run to decode all three journals as data. The restoration includes its exact
native-authoring construction metadata at the original relative path; this
metadata is pinned separately in `SUPPLEMENTAL.json`. Running the decoder
writes new data-readback timing reports in the restored directory. It does not
execute an ELF, compiler, workflow, original test, or qualification operation.
The original committed reports remain inside the immutable packet.

`prepare_custody.py` is the historical packaging program and additionally
references the full reviewed F24 source inventory in the engineering workspace.
It is retained as provenance, not required by the restore/decode procedure.

There is no captured 1,897-source directory in these failing original ZIPs.
Their absence is explicit. F24 source authoring and whole-tree custody are
separate evidence at commit `710e8485019dadc81486b36cadc15dd4ecb6c5bc`.
No private signed download metadata is included. The original workflows,
assertions, immutable comparison plan and original 180/3-second budgets were
not changed by this data custody publication.
