"""Pure Python byte-model controls over exact before/after private codec sources.
No native image, Worker, foreign pointer, process, or instruction is executed.
"""
import ast,copy,hashlib,importlib.util,json,random,time,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent
BEFORE=(ROOT/'current-policy.txt').read_text()
AFTER=(ROOT/'candidate-policy.txt').read_text()
SPEC=importlib.util.spec_from_file_location('private_word_dictionary',ROOT/'candidate/tools/hia_cold_codec_loops.py')
HELPER=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(HELPER)
SIZE=4194304
def pin(raw):
 return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())
def checked(w,at,n):
 if not isinstance(at,int) or at<0 or n<0 or at>len(w) or n>len(w)-at:raise IndexError((at,n,len(w)))
def byte(w,at):
 checked(w,at,1);return w[at]
def store(w,at,value):
 checked(w,at,1)
 if not 0<=value<=255:raise OverflowError(value)
 w[at]=value
def word_load(w,at):
 checked(w,at,8);return int.from_bytes(w[at:at+8],'little')
def word_store(w,at,value):
 checked(w,at,8)
 if not 0<=value<(1<<64):raise OverflowError(value)
 w[at:at+8]=value.to_bytes(8,'little')
def fill_range(w,at,count,value):
 checked(w,at,count)
 if not 0<=value<=255:raise OverflowError(value)
 w[at:at+count]=bytes([value])*count
def move_within(w,to,source,count):
 checked(w,to,count);checked(w,source,count);w[to:to+count]=w[source:source+count]
INTRINSICS=dict(length=len,byte=byte,store=store,word_load=word_load,word_store=word_store,
 fill_range=fill_range,move_within=move_within,choose=lambda condition,yes,no:yes if condition else no,
 mutbuf=bytearray,readbuf=bytes,u64=int,u32=int)
def namespace(source,roots):
 tree=ast.parse(source);functions={n.name:n for n in tree.body};wanted=set(roots)
 while True:
  added={n.func.id for name in wanted for n in ast.walk(functions[name])
   if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in functions}
  if added<=wanted:break
  wanted.update(added)
 assert not wanted.intersection({'advance','call','reading','writing','writing_at','sha','finish'})
 selected=[copy.deepcopy(n) for n in tree.body if n.name in wanted]
 env=dict(INTRINSICS)
 exec(compile(ast.fix_missing_locations(ast.Module(body=selected,type_ignores=[])),'<exact-private-source-functions>','exec'),env)
 return env,wanted
OLD,NAMES=namespace(BEFORE,('pack_lz','pack_chunk','unpack_chunk','chunk_equal'))
NEW,NEW_NAMES=namespace(AFTER,('pack_lz','pack_chunk','unpack_chunk','chunk_equal'))
assert NAMES==NEW_NAMES
def access_function(source):
 fn=next(n for n in ast.parse(source).body if n.name=='pack_lz')
 loop=next(n for n in fn.body if isinstance(n,ast.While))
 at=next(i for i,n in enumerate(loop.body) if isinstance(n,ast.Assign)
         and ast.unparse(n.targets[0])=='at')
 statements=copy.deepcopy(loop.body[at:at+4])
 assert ast.unparse(statements[0])=='at = 3276800 + slot * 2'
 shape=ast.parse('def access(w,slot,pos):\n return 0\n').body[0]
 shape.body=statements+ast.parse('return previous').body
 env=dict(INTRINSICS);exec(compile(ast.fix_missing_locations(ast.Module(body=[shape],type_ignores=[])),'<exact-access-subtree>','exec'),env)
 return env['access']
OLD_ACCESS=access_function(BFORE) if False else access_function(BEFORE)
NEW_ACCESS=access_function(AFTER)
COUNTS={}
class PrivateDictionarySourceControls(unittest.TestCase):
 def test_exact_current_only_inverse_and_every_other_function(self):
  self.assertEqual(HELPER.guarded_word_dictionary(BEFORE),AFTER)
  self.assertEqual(HELPER.original_word_dictionary(AFTER),BEFORE)
  old={n.name:ast.get_source_segment(BEFORE,n) for n in ast.parse(BEFORE).body}
  new={n.name:ast.get_source_segment(AFTER,n) for n in ast.parse(AFTER).body}
  self.assertEqual(set(old),set(new))
  self.assertEqual([name for name in old if old[name]!=new[name]],['pack_lz'])
  driver=(ROOT/'candidate/tools/generate_hia_cold_qualification_driver.py').read_text()
  tree=ast.parse(driver);policy=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='policy_source')
  calls=[n for n in ast.walk(policy) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='guarded_word_dictionary']
  self.assertEqual(len(calls),1)
  guards=[n for n in ast.walk(policy) if isinstance(n,ast.If) and ast.unparse(n.test)=='word is True and digest_memo is True']
  self.assertEqual(len(guards),1)
  self.assertTrue(any(calls[0] is n for n in ast.walk(guards[0])))
 def test_changed_domain_repeated_transform_and_changed_inverse_reject(self):
  for old,new in [('length(w) != 4194304','length(w) != 4194303'),('3276800','3276808'),
                  ('size > 65504','size > 65505'),('pos + 1 >> 8','pos + 2 >> 8')]:
   self.assertIn(old,BEFORE)
   with self.assertRaises(ValueError):HELPER.guarded_word_dictionary(BEFORE.replace(old,new,1))
  with self.assertRaises(ValueError):HELPER.guarded_word_dictionary(AFTER)
  with self.assertRaises(ValueError):HELPER.original_word_dictionary(AFTER.replace('18446744073709486080','18446744073709486081',1))
 def test_every_slot_all_position_edges_and_neighbor_bytes(self):
  a=bytearray(bytes(range(256))*(SIZE//256));b=bytearray(a);count=0
  for slot in range(8192):
   at=3276800+slot*2
   for pos in (0,254,255,256,65503):
    for seed in (0,85,255):
     segment=bytes(((seed+slot*29+j*37)&255) for j in range(8))
     a[at:at+8]=segment;b[at:at+8]=segment
     old=OLD_ACCESS(a,slot,pos);new=NEW_ACCESS(b,slot,pos)
     self.assertEqual(old,int.from_bytes(segment[:2],'little'))
     self.assertEqual(old,new)
     self.assertEqual(a[at:at+8],b[at:at+8])
     self.assertEqual(b[at:at+2],(pos+1).to_bytes(2,'little'))
     self.assertEqual(b[at+2:at+8],segment[2:])
     count+=1
  self.assertEqual(a,b)
  self.assertEqual(3276800+8191*2+8,3293190)
  self.assertLess(3293190,SIZE)
  COUNTS['all_slots_position_neighbor_cases']=count
 def test_original_private_function_whole_workspace_success_and_failure(self):
  randoms=random.Random(917061)
  payloads=[]
  for n in (0,1,7,8,9,15,16,63,64,65,127,255,256,257,1024,4096,16384,65504):
   payloads.extend([(str(n)+'-zero',bytes(n)),(str(n)+'-period3',(b'abc'*((n+2)//3))[:n]),
                    (str(n)+'-random',randoms.randbytes(n))])
  payloads += [('forward-overlap-'+str(distance),(bytes(range(distance))*1200)[:65504]) for distance in range(1,16)]
  cases=failures=successes=0
  for name,payload in payloads:
   for best in sorted({0,1,63,64,len(payload)}):
    a=bytearray(bytes(range(256))*(SIZE//256));a[700000:700000+len(payload)]=payload;b=bytearray(a)
    x=OLD['pack_lz'](a,len(payload),best);y=NEW['pack_lz'](b,len(payload),best)
    self.assertEqual((x,a),(y,b),(name,best))
    cases+=1;failures+=x==0;successes+=x!=0
  self.assertGreater(failures,0);self.assertGreater(successes,0)
  COUNTS.update(full_pack_lz_cases=cases,lz_failures=failures,lz_successes=successes)
 def test_complete_unchanged_pack_and_independent_decode_and_compare(self):
  randoms=random.Random(1103);cases=0;modes=set()
  payloads=[bytes(n) for n in (0,1,7,8,63,64,255,16384,65504)]
  payloads += [randoms.randbytes(n) for n in (8,63,64,255,4096,16384,65504)]
  payloads += [(b'abracadabra'*6000)[:n] for n in (64,1000,16384,65504)]
  payloads += [(bytes(range(d))*4000)[:65504] for d in (1,2,3,7,8,9,15)]
  for payload in payloads:
   a=bytearray(bytes(range(256))*(SIZE//256));a[700000:700000+len(payload)]=payload;b=bytearray(a)
   x=OLD['pack_chunk'](a,len(payload));y=NEW['pack_chunk'](b,len(payload))
   self.assertEqual((x,a),(y,b))
   if x:
    modes.add(word_load(a,800024))
    self.assertEqual(OLD['unpack_chunk'](a,x),len(payload))
    self.assertEqual(NEW['unpack_chunk'](b,y),len(payload))
    self.assertEqual(a,b)
    self.assertEqual(OLD['chunk_equal'](a,len(payload)),1)
    self.assertEqual(NEW['chunk_equal'](b,len(payload)),1)
    self.assertEqual(bytes(a[940000:940000+len(payload)]),payload)
   cases+=1
  self.assertEqual(modes,{0,1,2});COUNTS.update(full_codec_cases=cases,observed_modes=sorted(modes))
if __name__=='__main__':
 begin=time.monotonic_ns()
 result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(PrivateDictionarySourceControls))
 report=dict(schema='hepta.private-codec-python-data-equivalence.v1',source_only=True,native_executed=False,
 tests_run=result.testsRun,successful=result.wasSuccessful(),counts=COUNTS,before=pin(BEFORE.encode()),after=pin(AFTER.encode()),
 byte_model_not_native_qualification=True,no_foreign_pointer_or_worker_invocation=True,
 elapsed_ns=time.monotonic_ns()-begin)
 (ROOT/'source-controls.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
 print(json.dumps(report,sort_keys=True))
 raise SystemExit(0 if result.wasSuccessful() else 1)
