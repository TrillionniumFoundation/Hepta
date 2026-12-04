#!/usr/bin/env python3
"""Read-only diagnostics for retained native cold journals; never qualification.

Physical inputs are captured through ZipFile.read (CRC checked) and pinned by
SHA256. AZ01/02 use the exact independent D4 specification decoder below.
AZ03 references are accepted only at prior independently decoded physical
boundaries still present in the original 8192-slot bounded table. Every
reference is independently decoded again. No execution result is reused.
Incomplete final chunks/records remain explicitly partial; their incomplete
records never contribute to the completed execution totals.
"""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import struct
import time
import zipfile

SOURCE_HEAD = "c981ee2e9a51406803735c230177321c5cdf59b4"
OLD = b"HIAQAZ01"
NEW = b"HIAQAZ02"
REF = b"HIAQAZ03"
MAX_RAW = 65504
MAX_ENCODED = 65536
MAX_PHYSICAL = 256 << 20
MASK = (1 << 64) - 1

def decode(raw: bytes):
    """Independent specification decoder, with no encoder dictionary or state."""
    if not 33 <= len(raw) <= MAX_ENCODED:
        raise ValueError('encoded extent')
    magic, size, payload, mode = struct.unpack('<8s3Q', raw[:32])
    if magic not in (OLD, NEW) or not 1 <= size <= MAX_RAW or payload != len(raw) - 32:
        raise ValueError('header')
    if mode > (1 if magic == OLD else 2):
        raise ValueError('mode')
    if mode == 0:
        if payload != size:
            raise ValueError('raw extent')
        return raw[32:]
    pos = 32
    out = bytearray()
    while pos < len(raw):
        if mode == 1:
            if len(raw) - pos < 8:
                raise ValueError('RLE token')
            token, = struct.unpack_from('<Q', raw, pos)
            pos += 8
            amount = token >> 1
            if not amount:
                raise ValueError('zero token')
            if token & 1:
                if len(raw)-pos < 8 or amount > (size-len(out)) >> 3:
                    raise ValueError('RLE repeat')
                out.extend(raw[pos:pos+8] * amount)
                pos += 8
            else:
                if amount > len(raw)-pos or amount > size-len(out):
                    raise ValueError('RLE literal')
                out.extend(raw[pos:pos+amount])
                pos += amount
        else:
            if len(raw)-pos < 3:
                raise ValueError('LZ token')
            token, amount = struct.unpack_from('<BH', raw, pos)
            pos += 3
            if not amount:
                raise ValueError('zero token')
            if token == 0:
                if amount > len(raw)-pos or amount > size-len(out):
                    raise ValueError('LZ literal')
                out.extend(raw[pos:pos+amount])
                pos += amount
            else:
                if token != 1 or amount < 8 or len(raw)-pos < 2:
                    raise ValueError('LZ match')
                distance, = struct.unpack_from('<H', raw, pos)
                pos += 2
                if distance == 0 or distance > len(out) or amount > size-len(out):
                    raise ValueError('LZ distance/extent')
                for _ in range(amount):
                    out.append(out[-distance])
    if pos != len(raw) or len(out) != size:
        raise ValueError('decoded extent')
    return bytes(out)


def require(ok, why):
    if not ok:
        raise ValueError(why)


def fingerprint(raw):
    value = 14695981039346656037
    n = len(raw) & ~7
    for (word,) in struct.iter_unpack("<Q", raw[:n]):
        value = ((value ^ word) * 1099511628211) & MASK
    for byte in raw[n:]:
        value = ((value ^ byte) * 1099511628211) & MASK
    return value


def signed(value):
    return value if value < (1 << 63) else value - (1 << 64)


def receipt_observation(result_head, result_size):
    require(len(result_head) >= 64, "run result header incomplete")
    h = struct.unpack_from("<8Q", result_head)
    require(h[0] == int.from_bytes(b"HIAQRR01", "little")
            and h[5] in (0, 1) and h[7] == 0, "run result header differs")
    require(result_size == 64 + sum(h[i] for i in (1, 2, 3, 4, 6)),
            "run result extent differs")
    require(128 <= h[3] <= 1048576 and len(result_head) >= 64 + h[3],
            "run receipt extent differs")
    raw = bytes(result_head[64:64+h[3]])
    row = dict(mode=h[5], stdout_bytes=h[1], stderr_bytes=h[2],
               owner_receipt_bytes=h[3], shared_bytes=h[4],
               request_bytes=h[6], receipt_sha256=sha256(raw).hexdigest())
    if h[5] == 0:
        require(len(raw) == 128 and raw[:8] == b"HIASBR01", "subprocess receipt differs")
        w = struct.unpack("<16Q", raw)
        row.update(status=w[2], status_kind="HIASBR01.stop_reason",
                   returncode=signed(w[1]), exit_code=signed(w[1]), stop_reason=w[2],
                   wait_status=w[3], elapsed_ns=w[14], cleanup_ns=None,
                   output_complete=w[12], output_durable=w[13], child_reaped=w[15])
    else:
        require(len(raw) >= 256 and raw[:8] == b"HIACOR01", "owner receipt differs")
        w = struct.unpack_from("<32Q", raw)
        require(w[16] <= 16384 and w[18] <= 4096
                and len(raw) == 256 + w[16]*40 + w[18]*48,
                "owner receipt table extent differs")
        require(w[19] >= w[4] and w[23] >= w[19], "owner monotonic extent differs")
        row.update(status=w[1], status_kind="HIACOR01.owner_status",
                   returncode=signed(w[9]), external_signal=w[15],
                   elapsed_ns=w[19]-w[4], cleanup_ns=w[23]-w[19],
                   original_work_budget_seconds=w[6], timed_out=w[10],
                   cleanup_timed_out=w[21], echild=w[13], final_empty=w[12],
                   remaining_processes=w[24])
    return row


class Records:
    def __init__(self):
        self.header = bytearray()
        self.active = None
        self.complete = 0
        self.logical_bytes = 0
        self.operations = Counter()
        self.result_bytes = Counter()
        self.handles = {}
        self.runs = []
        self.last_records = []

    def feed(self, data):
        self.logical_bytes += len(data)
        require(self.logical_bytes <= 8 << 30, "diagnostic logical bound exceeded")
        at = 0
        while at < len(data):
            if self.active is None:
                take = min(64-len(self.header), len(data)-at)
                self.header.extend(data[at:at+take])
                at += take
                if len(self.header) < 64:
                    continue
                h = struct.unpack("<8Q", self.header)
                require(h[0] == int.from_bytes(b"HIAQJL01", "little")
                        and h[1] == self.complete, "node journal magic/index differs")
                require(0 < h[2] <= 17 and h[3] <= 4096
                        and h[4] <= 128 and h[5] <= 1048576
                        and h[6] <= (1 << 40), "node journal domain differs")
                require(self.complete < 65536, "node journal original count bound exceeded")
                self.header.clear()
                self.active = dict(h=h, prefix_left=h[4]*8+h[5],
                                   prefix=bytearray(), result_left=h[6],
                                   result_head=bytearray(), result_hash=sha256())
            a = self.active
            if a["prefix_left"]:
                take = min(a["prefix_left"], len(data)-at)
                a["prefix"].extend(data[at:at+take])
                a["prefix_left"] -= take
                at += take
                if a["prefix_left"]:
                    continue
            if a["result_left"]:
                take = min(a["result_left"], len(data)-at)
                chunk = data[at:at+take]
                a["result_hash"].update(chunk)
                cap = 1048640 if a["h"][2] == 5 else 64
                keep = min(take, cap-len(a["result_head"]))
                if keep:
                    a["result_head"].extend(chunk[:keep])
                if a["h"][2] != 5 and len(a["result_head"]) >= 56 and a["result_head"][:8] == b"HIAOBS02":
                    words = struct.unpack_from("<6Q", a["result_head"], 8)
                    require(0 < words[0] <= 4*1048576 and words[1] <= 1048576 and words[2] <= 1048576 and words[3] <= 1048576 and words[4] <= 255 and (words[5] == MASK or 3 <= words[5] <= 2147483647), "observed native byte ABI request domain")
                    require(a["h"][6] == 56 + words[0] + words[1], "observed native byte ABI request extent")
                    if "native_byte_abi" not in a:
                        a["native_byte_abi"] = dict(image_bytes=words[0], source_bytes=words[1], capacity=words[2], workspace_size=words[3], workspace_fill=words[4], output_fd=words[5])
                        a["inner_image_hash"] = sha256()
                        a["inner_source_hash"] = sha256()
                    begin = a["h"][6] - a["result_left"]
                    for field, lo, hi in (("inner_image_hash", 56, 56+words[0]), ("inner_source_hash", 56+words[0], 56+words[0]+words[1])):
                        first = max(begin, lo); last = min(begin+take, hi)
                        if first < last:
                            a[field].update(chunk[first-begin:last-begin])
                a["result_left"] -= take
                at += take
                if a["result_left"]:
                    continue
            self.finish_record()

    def finish_record(self):
        a = self.active
        h = a["h"]
        args = list(struct.unpack_from("<"+"Q"*h[4], a["prefix"])) if h[4] else []
        payload = bytes(a["prefix"][h[4]*8:])
        row = dict(index=h[1], op=h[2], id=h[3], failure=h[7],
                   args=args, payload_bytes=h[5], payload_sha256=sha256(payload).hexdigest(),
                   result_bytes=h[6], result_sha256=a["result_hash"].hexdigest())
        if h[2] == 5:
            observed = receipt_observation(a["result_head"], h[6])
            row.update(observed)
            row["image_handle"] = args[0] if args else None
            row["source_handle"] = args[1] if len(args) > 1 else None
            row["image_origin"] = self.handles.get(row["image_handle"])
            row["source_origin"] = self.handles.get(row["source_handle"])
            self.runs.append(row)
        if h[3]:
            self.handles[h[3]] = dict(node=h[1], op=h[2], bytes=h[6],
                                     sha256=row["result_sha256"])
            if "native_byte_abi" in a:
                self.handles[h[3]]["native_byte_abi"] = dict(a["native_byte_abi"], image_sha256=a["inner_image_hash"].hexdigest(), source_sha256=a["inner_source_hash"].hexdigest())
        self.operations[str(h[2])] += 1
        self.result_bytes[str(h[2])] += h[6]
        self.last_records.append({k:row[k] for k in
                                  ("index","op","id","failure","result_bytes")})
        self.last_records = self.last_records[-8:]
        self.complete += 1
        self.active = None

    def report(self):
        partial = None
        if self.active is not None:
            a = self.active
            h = a["h"]
            partial = dict(index=h[1], op=h[2], id=h[3], failure=h[7],
                           prefix_remaining=a["prefix_left"],
                           result_expected=h[6], result_remaining=a["result_left"],
                           result_prefix_sha256=sha256(a["result_head"]).hexdigest(),
                           completed_result_bytes=h[6]-a["result_left"])
            if h[2] == 5 and a["prefix_left"] == 0 and len(a["result_head"]) >= 64:
                try:
                    partial["retained_run_receipt_not_counted"] = receipt_observation(a["result_head"],h[6])
                except ValueError as e:
                    partial["retained_run_receipt_error"] = str(e)
        elif self.header:
            partial = dict(incomplete_header_bytes=len(self.header),
                           incomplete_header_sha256=sha256(self.header).hexdigest())
        grouped = {}
        for r in self.runs:
            origin = r["image_origin"]
            key = (origin or {}).get("sha256") or "unresolved-import-handle:"+str(r["image_handle"])
            row = grouped.setdefault(key, dict(count=0, elapsed_ns=0, cleanup_ns=0,
                                                returncodes={}, max_elapsed_ns=0,
                                                image_origin=origin, examples=[]))
            row["count"] += 1
            row["elapsed_ns"] += r["elapsed_ns"]
            row["cleanup_ns"] += r["cleanup_ns"] or 0
            row["max_elapsed_ns"] = max(row["max_elapsed_ns"], r["elapsed_ns"])
            rc = str(r["returncode"])
            row["returncodes"][rc] = row["returncodes"].get(rc,0)+1
            if len(row["examples"]) < 3:
                row["examples"].append(dict(node=r["index"], args=r["args"],
                                            source_origin=r["source_origin"]))
        return dict(complete_records=self.complete,
                    complete_run_records=len(self.runs),
                    complete_target_elapsed_ns=sum(r["elapsed_ns"] for r in self.runs),
                    complete_target_cleanup_ns=sum(r["cleanup_ns"] or 0 for r in self.runs),
                    logical_bytes=self.logical_bytes, operations=dict(self.operations),
                    result_bytes_by_operation=dict(self.result_bytes),
                    partial_record=partial, last_records=self.last_records,
                    image_groups=dict(sorted(grouped.items(),
                          key=lambda kv:kv[1]["elapsed_ns"],reverse=True)),
                    longest_runs=sorted(self.runs,key=lambda r:r["elapsed_ns"],reverse=True)[:16],
                    runs=self.runs)


def analyze(raw):
    require(len(raw) <= MAX_PHYSICAL, "diagnostic physical bound exceeded")
    cursor = 0
    chunks = Counter()
    table = {}
    boundaries = {}
    records = Records()
    physical_partial = None
    while cursor < len(raw):
        remaining = len(raw)-cursor
        if remaining < 32:
            physical_partial = dict(offset=cursor, available=remaining, expected_header=32,
                                    sha256=sha256(raw[cursor:]).hexdigest())
            break
        magic,size,payload,mode = struct.unpack_from("<8s3Q", raw, cursor)
        require(magic in (OLD, NEW, REF) and 1 <= size <= MAX_RAW,
                "physical chunk magic/size differs at "+str(cursor))
        if magic == REF:
            require(payload == 8 and mode == 3, "reference header differs")
        else:
            require(1 <= payload <= 65504 and mode <= (1 if magic == OLD else 2),
                    "ordinary physical chunk extent/mode differs")
        extent = 32+payload
        if remaining < extent:
            physical_partial = dict(offset=cursor, available=remaining, expected_extent=extent,
                                    magic=magic.decode(), sha256=sha256(raw[cursor:]).hexdigest())
            break
        if magic == REF:
            prior, = struct.unpack_from("<Q",raw,cursor+32)
            require(prior in boundaries and prior < cursor, "reference target is not prior normal boundary")
            prior_extent,prior_size = boundaries[prior]
            require(prior_extent >= 64 and prior+prior_extent <= cursor and prior_size == size,
                    "reference target extent/size differs")
            encoded = raw[prior:prior+prior_extent]
            fp = fingerprint(encoded)
            require(table.get(fp & 8191) == (fp,prior,prior_extent),
                    "reference target evicted or cache differs")
            decoded = decode(encoded)
            require(len(decoded) == size, "reference decoded size differs")
        else:
            encoded = raw[cursor:cursor+extent]
            decoded = decode(encoded)
            require(len(decoded) == size, "normal decoded size differs")
            boundaries[cursor] = (extent,size)
            if extent >= 64:
                fp = fingerprint(encoded)
                table[fp & 8191] = (fp,cursor,extent)
        records.feed(decoded)
        chunks[magic.decode()] += 1
        cursor += extent
    result = records.report()
    result.update(physical_bytes=len(raw), physical_sha256=sha256(raw).hexdigest(),
                  complete_physical_bytes=cursor, physical_chunks=dict(chunks),
                  partial_physical_chunk=physical_partial,
                  diagnostic_complete=physical_partial is None and result["partial_record"] is None)
    return result


def control_tests():
    def normal(data, magic=NEW, mode=0):
        return struct.pack("<8s3Q",magic,len(data),len(data),mode)+data
    def ref(size, prior):
        return struct.pack("<8s4Q",REF,size,8,3,prior)
    header = struct.pack("<8Q",int.from_bytes(b"HIAQJL01","little"),0,1,1,0,0,128,0)
    first = normal(header)
    body = normal(b"x"*64)
    valid = first+body+ref(64,len(first))
    report = analyze(valid)
    require(report["complete_records"] == 1 and report["diagnostic_complete"]
            and report["physical_chunks"]["HIAQAZ03"] == 1, "valid reference control")
    require(analyze(first+body)["partial_record"]["result_remaining"] == 64,
            "partial logical control")
    require(analyze(valid[:-3])["partial_physical_chunk"] is not None,
            "partial physical control")
    negative = {
        "interior-target": first+body+ref(64,len(first)+1),
        "forward-target": first+body+ref(64,len(valid)+1),
        "target-size": first+body+ref(63,len(first)),
        "reference-chain": valid+ref(64,len(first)+len(body)),
        "reference-mode": first+body+struct.pack("<8s4Q",REF,64,8,2,len(first)),
        "unknown-magic": b"NOPE0000"+valid[8:],
        "node-index": normal(struct.pack("<8Q",int.from_bytes(b"HIAQJL01","little"),1,1,0,0,0,0,0)),
        "ordinary-invalid-mode": normal(header,magic=OLD,mode=2),
    }
    for label, raw in negative.items():
        try:
            analyze(raw)
        except ValueError:
            pass
        else:
            raise AssertionError("negative accepted: "+label)
    # A distinct complete physical boundary which selects the same cache slot
    # must evict the prior one before a later reference can use it.
    target_slot = fingerprint(body) & 8191
    collision = None
    for n in range(65536):
        candidate = normal(struct.pack("<Q",n)+b"y"*56)
        if candidate != body and fingerprint(candidate) & 8191 == target_slot:
            collision = candidate
            break
    require(collision is not None, "collision construction")
    larger_header = struct.pack("<8Q",int.from_bytes(b"HIAQJL01","little"),0,1,1,0,0,192,0)
    try:
        analyze(normal(larger_header)+body+collision+ref(64,len(first)))
    except ValueError as e:
        require("evicted" in str(e), "eviction rejected for wrong reason")
    else:
        raise AssertionError("evicted cache accepted")
    # The exact D4 decoder's overlapping LZ rule: literal 'a', then distance 1.
    encoded = struct.pack("<8s3Q",NEW,9,9,2)+b"\0\1\0a\1\10\0\1\0"
    require(decode(encoded) == b"a"*9, "overlapping LZ independent control")
    empty_node = struct.pack("<8Q",int.from_bytes(b"HIAQJL01","little"),0,1,0,0,0,0,0)
    require(analyze(normal(empty_node,magic=OLD))["complete_records"] == 1,
            "original AZ01 positive control")
    for exit_code,stop_reason,wait_status in ((17,0,17<<8),(-15,1,15)):
        words=[int.from_bytes(b"HIASBR01","little"),exit_code & MASK,
               stop_reason,wait_status,123,0,0,0,0,0,0,0,1,1,12345,1]
        receipt=struct.pack("<16Q",*words)
        frame=struct.pack("<8s7Q",b"HIAQRR01",0,0,len(receipt),0,0,0,0)+receipt
        observed=receipt_observation(frame,len(frame))
        require(observed["returncode"] == exit_code
                and observed["stop_reason"] == stop_reason
                and observed["wait_status"] == wait_status
                and observed["elapsed_ns"] == 12345
                and observed["output_durable"] == observed["child_reaped"] == 1,
                "signed exit/stop/wait receipt field control")
    return dict(status="PASS_DIAGNOSTIC_READER_CONTROLS", positive=7, negative=9,
                synthetic_controls=True, source_qualification=False)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--zip",type=Path)
    p.add_argument("--output",type=Path)
    p.add_argument("--phase",action="append",default=[])
    p.add_argument("--controls-only",action="store_true")
    a=p.parse_args()
    controls=control_tests()
    print(json.dumps({"reader_controls":controls}),flush=True)
    if a.controls_only:
        return
    require(a.zip is not None and a.output is not None,"zip and output required")
    require(not a.output.exists(),"output already exists")
    a.output.mkdir(parents=True)
    before=a.zip.stat()
    report=dict(schema="hepta.hia.native-cold-journal-readonly-diagnostic.v1",
                source_head=SOURCE_HEAD, qualification=False,
                original_failure_preserved=True, input_zip=str(a.zip.resolve()),
                input_zip_bytes=before.st_size, controls=controls,
                elapsed_sums_are_not_wall_time=True, phases=[])
    started=time.monotonic()
    with zipfile.ZipFile(a.zip) as z:
        entries=sorted((i for i in z.infolist() if
                        i.filename.endswith("/evidence.hiaqj") and
                        ".native-cold/cold/qualification/" in i.filename),
                       key=lambda i:i.filename)
        for info in entries:
            phase=info.filename.split("/")[-2]
            if a.phase and phase not in a.phase:
                continue
            require(info.file_size <= MAX_PHYSICAL,"ZIP journal physical bound")
            begin=time.monotonic()
            raw=z.read(info)
            require(len(raw)==info.file_size,"ZIP member size differs")
            row=dict(phase=phase, member=info.filename, zip_crc32=info.CRC)
            try:
                row.update(analyze(raw))
            except Exception as e:
                row.update(diagnostic_error=type(e).__name__+": "+str(e),
                           physical_sha256=sha256(raw).hexdigest(),
                           physical_bytes=len(raw), diagnostic_complete=False)
            runs=row.pop("runs",[])
            runfile=a.output/(phase+"-runs.json")
            runraw=(json.dumps(runs,sort_keys=True,separators=(",",":"))+"\n").encode()
            runfile.write_bytes(runraw)
            row["runs_file"]=dict(path=str(runfile),bytes=len(runraw),
                                  sha256=sha256(runraw).hexdigest())
            row["analysis_wall_seconds"]=time.monotonic()-begin
            report["phases"].append(row)
            print(json.dumps({k:row[k] for k in (
                "phase","complete_records","complete_run_records","complete_target_elapsed_ns",
                "physical_bytes","logical_bytes","diagnostic_complete",
                "partial_record","partial_physical_chunk","diagnostic_error")
                if k in row}),flush=True)
            del raw
    after=a.zip.stat()
    require((before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns)==
            (after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns),
            "input ZIP identity changed during diagnostic")
    report["analysis_wall_seconds"]=time.monotonic()-started
    report["aggregate_complete_records"]=sum(x.get("complete_records",0) for x in report["phases"])
    report["aggregate_complete_run_records"]=sum(x.get("complete_run_records",0) for x in report["phases"])
    report["aggregate_complete_target_elapsed_ns"]=sum(x.get("complete_target_elapsed_ns",0) for x in report["phases"])
    out=a.output/"diagnostic.json"
    raw=(json.dumps(report,sort_keys=True,indent=2)+"\n").encode()
    out.write_bytes(raw)
    print(json.dumps({"report":str(out),"bytes":len(raw),"sha256":sha256(raw).hexdigest(),
                      "phases":len(report["phases"]),
                      "complete_records":report["aggregate_complete_records"],
                      "complete_run_records":report["aggregate_complete_run_records"],
                      "complete_target_elapsed_ns":report["aggregate_complete_target_elapsed_ns"]}),
          flush=True)


if __name__=="__main__":
    main()
