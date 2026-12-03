import hashlib,json,struct,zipfile,heapq,os,time,tarfile,io
from pathlib import Path
ROOT=Path("/Users/qianqi/HeptaRuntimeTasks/hia-cold-decoder-inline-original-inputs-20261203-2c4ada-v1")
ROOT.mkdir(mode=0o700,exist_ok=False)
ZIP=Path("/Users/qianqi/HeptaRuntimeTasks/hia-R12-installed-original-artifact-20261203-2c4ada-v3/original-artifact.zip")
CENSUS=Path("/Users/qianqi/HeptaRuntimeTasks/hia-R12-journal-codec-work-20261203-2c4ada-v1/REPORT.json")
def sha(b):return hashlib.sha256(b).hexdigest()
def put(p,b):
 with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
 p.chmod(0o400)
 return {"path":str(p),"bytes":len(b),"sha256":sha(b)}
def js(v):return (json.dumps(v,sort_keys=True,indent=2)+"\n").encode()
before=ZIP.stat(); census_raw=CENSUS.read_bytes()
assert sha(census_raw)=="1d6a70527cb5f31fe49a5bbc2d01b50e5b9ade712ae606966266383cfbb2b1e6"
census=json.loads(census_raw);known={r["member"]:r for r in census["rows"]}
h=hashlib.sha256()
with ZIP.open("rb") as f:
 for b in iter(lambda:f.read(1<<20),b""):h.update(b)
assert before.st_size==316582213 and h.hexdigest()=="5ad012f9f8db2be3d89e1e21edb4c74ec60acb7d6d4becadb688af06a451fbb4"
OLD=b"HIAQAZ01";NEW=b"HIAQAZ02";MAX_ENCODED=65536;MAX_RAW=65504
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

heap=[];selected=set();journals=[];began=time.monotonic_ns();scanned=0
with zipfile.ZipFile(ZIP) as z:
 for name in sorted(known):
  offset=0;jh=hashlib.sha256()
  with z.open(name) as f:
   while True:
    header=f.read(32)
    if not header:break
    assert len(header)==32
    magic,size,payload,mode=struct.unpack("<8s3Q",header)
    assert 0<size<=65504 and payload<=65504
    body=f.read(payload);assert len(body)==payload
    encoded=header+body;jh.update(encoded)
    if magic==b"HIAQAZ03":
     assert mode==3 and payload==8
    else:
     assert magic in (OLD,NEW) and mode<=(1 if magic==OLD else 2)
     if mode==2:
      pos=out=matches=matchbytes=0
      while pos<len(body):
       assert len(body)-pos>=3
       token,amount=struct.unpack_from("<BH",body,pos);pos+=3
       assert amount>0 and amount<=size-out
       if token==0:
        assert amount<=len(body)-pos;pos+=amount
       else:
        assert token==1 and amount>=8 and len(body)-pos>=2
        distance=struct.unpack_from("<H",body,pos)[0];pos+=2
        assert 0<distance<=out;matches+=1;matchbytes+=amount
       out+=amount
      assert pos==len(body) and out==size
      scanned+=1
      if matches and (len(heap)<64 or (matches,matchbytes,size)>=heap[0][0][:3]):
       d=sha(encoded);rank=(matches,matchbytes,size,d)
       if d not in selected and (len(heap)<64 or rank>heap[0][0]):
        row={"member":name,"offset":offset,"encoded_bytes":len(encoded),"encoded_sha256":d,
             "raw_bytes":size,"lz_match_tokens":matches,"lz_match_bytes":matchbytes}
        if len(heap)==64:
         removed=heapq.heappop(heap);selected.remove(removed[0][3])
        heapq.heappush(heap,(rank,row,encoded));selected.add(d)
    offset+=len(encoded)
  info=z.getinfo(name)
  assert offset==info.file_size==known[name]["encoded_bytes"] and jh.hexdigest()==known[name]["sha256"]
  journals.append({"member":name,"bytes":offset,"sha256":jh.hexdigest(),"zip_crc32":info.CRC})
assert len(heap)==64 and len(journals)==34
inputs=ROOT/"inputs";inputs.mkdir(mode=0o700);rows=[]
for ordinal,(rank,row,encoded) in enumerate(sorted(heap,reverse=True)):
 wanted=decode(encoded);assert len(wanted)==row["raw_bytes"]
 encoded_name=f"{ordinal:02d}.encoded";raw_name=f"{ordinal:02d}.raw"
 put(inputs/encoded_name,encoded);put(inputs/raw_name,wanted)
 row=dict(row,ordinal=ordinal,encoded_path="inputs/"+encoded_name,
          expected_path="inputs/"+raw_name,expected_sha256=sha(wanted))
 rows.append(row)
after=ZIP.stat()
fields=("st_dev","st_ino","st_size","st_mtime_ns","st_ctime_ns")
assert all(getattr(before,n)==getattr(after,n) for n in fields)
plan={"schema":"hepta.hia.cold-private-decoder-inline-corpus.v1",
"scope":"64 actual encoded LZ chunks selected for high match-token work; stress component, not a random or whole-cold wall estimator",
"selection":{"algorithm":"top 64 distinct encoded SHA256 by descending (match token count, match decoded bytes, raw extent, encoded SHA256); first source occurrence in sorted journal/offset order",
             "physical_lz_chunks_scanned":scanned,"source_journals":34},
"source_zip":{"path":str(ZIP),"bytes":before.st_size,"sha256":h.hexdigest()},
"prior_census":{"path":str(CENSUS),"sha256":sha(census_raw)},
"source_journals":journals,"inputs":rows,
"benchmark":{"slot_order":["archive-old","archive-new","archive-new","archive-old"],"rounds_per_slot":64,
"input_order":"manifest ordinal ascending for every round","calls_per_slot":4096,
"workspace_bytes":4194304,"warmup_calls":0,
"measures":["per-call monotonic_ns","per-call process_time_ns","complete slot wall including all validation","complete observer wall including preparation"],
"validation":"each call original input bytes; exact decoded full output and return value; source/output/workspace canaries and outside-window bytes; no cached decoded result replaces execution",
"sample_scope":"two samples per arm, no repetition or arm selection after timings; preparation and interruption separately recorded"},
"source_unchanged":True,"selection_elapsed_ns":time.monotonic_ns()-began}
item=put(ROOT/"INPUTS.json",js(plan))
put(ROOT/"independent_decode.py","def decode(raw: bytes):\n    \"\"\"Independent specification decoder, with no encoder dictionary or state.\"\"\"\n    if not 33 <= len(raw) <= MAX_ENCODED:\n        raise ValueError('encoded extent')\n    magic, size, payload, mode = struct.unpack('<8s3Q', raw[:32])\n    if magic not in (OLD, NEW) or not 1 <= size <= MAX_RAW or payload != len(raw) - 32:\n        raise ValueError('header')\n    if mode > (1 if magic == OLD else 2):\n        raise ValueError('mode')\n    if mode == 0:\n        if payload != size:\n            raise ValueError('raw extent')\n        return raw[32:]\n    pos = 32\n    out = bytearray()\n    while pos < len(raw):\n        if mode == 1:\n            if len(raw) - pos < 8:\n                raise ValueError('RLE token')\n            token, = struct.unpack_from('<Q', raw, pos)\n            pos += 8\n            amount = token >> 1\n            if not amount:\n                raise ValueError('zero token')\n            if token & 1:\n                if len(raw)-pos < 8 or amount > (size-len(out)) >> 3:\n                    raise ValueError('RLE repeat')\n                out.extend(raw[pos:pos+8] * amount)\n                pos += 8\n            else:\n                if amount > len(raw)-pos or amount > size-len(out):\n                    raise ValueError('RLE literal')\n                out.extend(raw[pos:pos+amount])\n                pos += amount\n        else:\n            if len(raw)-pos < 3:\n                raise ValueError('LZ token')\n            token, amount = struct.unpack_from('<BH', raw, pos)\n            pos += 3\n            if not amount:\n                raise ValueError('zero token')\n            if token == 0:\n                if amount > len(raw)-pos or amount > size-len(out):\n                    raise ValueError('LZ literal')\n                out.extend(raw[pos:pos+amount])\n                pos += amount\n            else:\n                if token != 1 or amount < 8 or len(raw)-pos < 2:\n                    raise ValueError('LZ match')\n                distance, = struct.unpack_from('<H', raw, pos)\n                pos += 2\n                if distance == 0 or distance > len(out) or amount > size-len(out):\n                    raise ValueError('LZ distance/extent')\n                for _ in range(amount):\n                    out.append(out[-distance])\n    if pos != len(raw) or len(out) != size:\n        raise ValueError('decoded extent')\n    return bytes(out)\n\n".encode())
archive=ROOT/"input-corpus.tar.gz"
with tarfile.open(archive,"w:gz",format=tarfile.PAX_FORMAT) as tar:
 for p in sorted([ROOT/"INPUTS.json",ROOT/"independent_decode.py",*inputs.iterdir()]):
  rel=p.relative_to(ROOT).as_posix();b=p.read_bytes()
  info=tarfile.TarInfo(rel);info.size=len(b);info.mode=0o400;info.uid=info.gid=0;info.mtime=0
  tar.addfile(info,io.BytesIO(b))
archive.chmod(0o400);raw=archive.read_bytes()
report={"schema":"hepta.hia.cold-decoder-corpus-readback.v1","passed":True,"inputs":item,
        "archive":{"path":str(archive),"bytes":len(raw),"sha256":sha(raw)},"members":130,
        "source_unchanged":True,"selection_elapsed_ns":plan["selection_elapsed_ns"]}
put(ROOT/"REPORT.json",js(report))
print(json.dumps(report,sort_keys=True))
