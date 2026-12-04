from pathlib import Path,PurePosixPath
import base64,gzip,hashlib,io,json,os,stat,tarfile,time
BASE=Path('/home/qian-qi/HeptaRuntimeTasks/hia-d29-cold-sync-diagnostic-a0c846c577cc-v1')
ROWS=[{"path":"D29-sync-diagnostic-terminal-v1/carriers/part-0000.base64","bytes":699053,"sha256":"7c45b14f92e4eb82373de284f439342b9e7e785eed8f442c72aa3e950b7235d5","git_blob":"dda56b897b01db0ae1b4bb51f00e9716044223e1","raw":{"bytes":524288,"sha256":"1cc7b498d05886d501074c675a2a14547c08133299088d136c0fa619d016de9b","git_blob":"c86e301a730eea5c0f21c66de4db46accd940745"},"offset":0,"remote_name":"git-part-0000.base64"},{"path":"D29-sync-diagnostic-terminal-v1/carriers/part-0001.base64","bytes":699053,"sha256":"997c3cdaec8076ebf86f9277058a5250a92987dab52c41bb07a1d68f3e7f8c33","git_blob":"572409c3c2a826223baa349057ebe996ea7e8969","raw":{"bytes":524288,"sha256":"2c75cd7829b1fe4182f62dd38e778236fbcb343aa268aca8d771646b5d8eb3c4","git_blob":"8a542063cf09dd5bc79051e3dbe8a1ab5afac848"},"offset":524288,"remote_name":"git-part-0001.base64"},{"path":"D29-sync-diagnostic-terminal-v1/carriers/part-0002.base64","bytes":699053,"sha256":"36c0f9a39f7e9d2dfd7ece8e36d076a4d9de90b242e26737d18a441eb882cc03","git_blob":"6f4a38aa1d0821cef5d66ed437d472c144814cde","raw":{"bytes":524288,"sha256":"f20a8acb895f4447ba02747ea94b96f7535b1a4b36fd77df551247eb875168f3","git_blob":"9e220267a1f45adf4fc3a76bdd4ee70b4468d1ae"},"offset":1048576,"remote_name":"git-part-0002.base64"},{"path":"D29-sync-diagnostic-terminal-v1/carriers/part-0003.base64","bytes":699053,"sha256":"327510c9098a9da4c36ffc4f518cb5f4c288ba2ef50e7feacb329a9b7a79592c","git_blob":"a700aaab16d9d6eca30d07b22f7b49c8bb45b47f","raw":{"bytes":524288,"sha256":"ab0ee60014cf0a462069f0dedbd586c1ecec698128da322c045f55ed8194f395","git_blob":"33bf046af2da35428c6ef60e12b404e70a5752b1"},"offset":1572864,"remote_name":"git-part-0003.base64"},{"path":"D29-sync-diagnostic-terminal-v1/carriers/part-0004.base64","bytes":699053,"sha256":"998a443aba4893ccd18ce682957386b5eb330661daac01a0e0922992bf4a3128","git_blob":"17760e7b5899ac0fcce5ebbbcd0fd95663cfca66","raw":{"bytes":524288,"sha256":"02836e0e3fc8d212852f7933053738863b084518ad1364c1fe3a84b17bf22563","git_blob":"8bdf6b4d2d0fa7aca61f689e72c1982e693fa0ce"},"offset":2097152,"remote_name":"git-part-0004.base64"},{"path":"D29-sync-diagnostic-terminal-v1/carriers/part-0005.base64","bytes":699053,"sha256":"530ad3ba6cad14e08a6564bc5cb82d39676702e7dd8f6b7bd33032513b100db0","git_blob":"e96f319a8e73c090227a8285bac256ab6d730a72","raw":{"bytes":524288,"sha256":"dbc3ea32019ea9df055052d8ddbe21726a3511f495888f47a172aa6148fe04a0","git_blob":"b46e8a649aa59cb46175a02b812417669dc850fc"},"offset":2621440,"remote_name":"git-part-0005.base64"},{"path":"D29-sync-diagnostic-terminal-v1/carriers/part-0006.base64","bytes":699053,"sha256":"f97079035657068667e247c0117edad44c46ca5a2da099d46170c89d54a32e19","git_blob":"9a6b0c4f40223ad02fa3ffd970f3d6d86c58f949","raw":{"bytes":524288,"sha256":"0185bd45fc1a9e68c3a4a8fab7d94341b4acba290a08ec20a1362826ffd05e31","git_blob":"de301d303d26754a69d19a9b149ce6e50637ff5f"},"offset":3145728,"remote_name":"git-part-0006.base64"},{"path":"D29-sync-diagnostic-terminal-v1/carriers/part-0007.base64","bytes":699053,"sha256":"a90318103511d719c0c9ac5f0c45e2b2c0cee4242c13772e4d5526c4f20a16f6","git_blob":"1a908ecec799a7b83a10f47df1cb18003b38579f","raw":{"bytes":524288,"sha256":"9a0115180104c87c68c56c00e8b69d64c599714ea7ee6cd7ccf01d9edd265565","git_blob":"3851f8d89cd3efe4a048486ac7253cd980747fd2"},"offset":3670016,"remote_name":"git-part-0007.base64"},{"path":"D29-sync-diagnostic-terminal-v1/carriers/part-0008.base64","bytes":652157,"sha256":"736e6ad7f5949e067d126e8c3df704fa3f038ff973ac61d824194f6272e86349","git_blob":"0ff8afcec0a208f3c024f9bde513fb990708f4e3","raw":{"bytes":489115,"sha256":"74ebd828e5eb780852665c070315f270ed9fcdefcb076a29ae26c787330b4fdf","git_blob":"53a4bff53a8a5820a69acde132269533a0bec776"},"offset":4194304,"remote_name":"git-part-0008.base64"}]
def pin(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest())
def read(path):
 assert path.is_relative_to(BASE) and not any(p.is_symlink() for p in (path,*path.parents))
 a=path.stat();assert stat.S_ISREG(a.st_mode) and a.st_nlink==1
 b=path.read_bytes();z=path.stat();assert (a.st_ino,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(z.st_ino,z.st_size,z.st_mtime_ns,z.st_ctime_ns)
 return b
start=time.monotonic_ns();chunks=[];offset=0
for row in ROWS:
 raw=read(BASE/'terminal-stage-v1'/row['remote_name']);assert pin(raw)=={k:row[k] for k in ('bytes','sha256','git_blob')}
 assert raw.endswith(b'\n');chunk=base64.b64decode(raw[:-1],validate=True);assert pin(chunk)==row['raw']
 assert row['offset']==offset;offset+=len(chunk);chunks.append(chunk)
packet=b''.join(chunks);assert pin(packet)==dict(bytes=4683419,sha256='9278bcea879d898956e50cec071e47d098bbc0a72d7d3145ffdc7d3b1beb4077',git_blob='2b243df971a7626bb56f40700c46c7c350c4389b')
indexraw=read(BASE/'terminal-data-v1/INDEX.json');assert pin(indexraw)['git_blob']=='a9ca04b0b7c3bc74caa856263f34fb6a96b63f26'
expected=json.loads(indexraw);actual=[];seen=set()
with tarfile.open(fileobj=io.BytesIO(packet),mode='r:gz') as archive:
 for item in archive:
  path=PurePosixPath(item.name);assert item.isfile() and item.name not in seen and not path.is_absolute() and '..' not in path.parts
  seen.add(item.name);raw=archive.extractfile(item).read();assert len(raw)==item.size
  actual.append(dict(path=item.name,**pin(raw)))
assert actual==[{k:r[k] for k in ('path','bytes','sha256','git_blob')} for r in expected['members']]
with gzip.GzipFile(fileobj=io.BytesIO(packet)) as stream:
 while stream.read(1048576):pass
result=dict(schema='hepta.D29.actual-timed-terminal-full-fresh-git-readback.v1',data_only=True,no_native_rerun=True,
 fresh_git_blob_carriers=ROWS,complete_packet=pin(packet),original_index=pin(indexraw),members=actual,member_count=len(actual),
 decoded_bytes=sum(r['bytes'] for r in actual),all_full_fresh_git_bytes_decoded_and_member_sha256_git_crc_verified=True,
 qualification_granted=False,elapsed_ns=time.monotonic_ns()-start)
raw=(json.dumps(result,sort_keys=True,indent=2)+'\n').encode()
with (BASE/'terminal-stage-v1/full-git-readback.json').open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
print(json.dumps(dict(report=pin(raw),member_count=len(actual),decoded_bytes=result['decoded_bytes'],elapsed_ns=result['elapsed_ns'],no_native_rerun=True),sort_keys=True),flush=True)
