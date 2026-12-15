"""Finite current-source LZ controls; no HIA image or native execution.
The candidate is unselected. Read counts and arbitrary fuel are not equivalent.
"""
from pathlib import Path
import ast, base64, hashlib, json, runpy, struct, sys, unittest
ROOT=Path(__file__).resolve().parent
BASE=ROOT/"baseline"
sys.path.insert(0,str(BASE))
from tools import hia_cold_archive_payload_readback as control
PINS={
 "tools/generate_hia_cold_master_archive.py":"b68a8f9fca2a69b9e6ed68b082785dde0a71d298",
 "tools/generate_hia_cold_master_common.py":"a5ebb4e05b9f32cbfc50b879a3bfb2afa37f25a2",
 "tools/generate_hia_release_owner.py":"4bc18f0fe9fbd8aca898068a8e66711575018d1d",
 "tools/hia_cold_byte_loops.py":"b6c5c59c996a47ba19e0318a8ea18993096cb57f",
 "tools/hia_cold_codec_loops.py":"97d5b567d78a8e3d3e6ec1994f8f5dd195378e32",
 "tools/hia_cold_journal_backrefs.py":"761ff13fb2517dc0598c4a43c9a81ba6780b91d2",
 "tools/hia_cold_archive_payload.py":"210edef908a0b2f2d1e8bfaf563b5927fa94d823",
 "tools/hia_cold_archive_lz_word.py":"1b99ae855d2bf28c0e9666f7852938eb23cddcc1",
 "tools/hia_cold_archive_payload_readback.py":"d3b3e9f53e6335ca82a4e01388c80f79e42c3048",
}
HELPER_GIT="0671be2d2854ab12bb31e3191bfd3bdca222f2b0"
CORPUS_GIT="3ce3e3b5e0cdf6435567486a4cd04cfe5eb69b0f"
def frame(body,size,mode=2,magic=b"HIAQAZ02"):
 return struct.pack("<8s3Q",magic,size,len(body),mode)+body
def literal(raw):return struct.pack("<BH",0,len(raw))+raw
def match(amount,distance):return struct.pack("<BHH",1,amount,distance)
def dumped(node):return ast.dump(node,include_attributes=False)

class ObservedWorkspace(control.Workspace):
 def __init__(self,source):
  self.active=False;self.input_calls=[];self.writes=[];self.neighbor=b"\xa5"*8
  self.encoded_end=None
  super().__init__(source)
 def _range(self,buffer,at,count,*,write=False):
  super()._range(buffer,at,count,write=write)
  if self.active and write:self.writes.append((buffer is self.state,at,count))
 def word(self,buffer,at):
  if self.active and buffer is self.state and control.ENCODED<=at<control.ENCODED+65544:
   self.input_calls.append(("word",at,8))
  return super().word(buffer,at)
 def byte(self,buffer,at):
  if self.active and buffer is self.state and control.ENCODED<=at<control.ENCODED+65544:
   self.input_calls.append(("byte",at,1))
  return super().byte(buffer,at)
 def load(self,raw):
  self.active=False;super().load(raw)
  self.encoded_end=control.ENCODED+len(raw)
  self.state[self.encoded_end:self.encoded_end+8]=self.neighbor
  self.input_calls=[];self.writes=[]
 def decode(self,raw,*,candidate=True):
  self.load(raw);self.active=True
  try:return self.functions["archive_unpack_chunk"](self.state,len(raw))
  finally:self.active=False
 def token_words(self):
  return [row for row in self.input_calls if row[0]=="word" and row[1]>=control.ENCODED+32]

class ArchiveLZBranchTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  inputs={}
  for name,expected in PINS.items():
   raw=control.source_bytes(BASE/name)
   control.require(control.pin(raw)["git_blob"]==expected,"exact current input "+name)
   inputs[name]=raw
  raw=control.source_bytes(ROOT/"tools/hia_cold_archive_lz_branches.py")
  control.require(control.pin(raw)["git_blob"]==HELPER_GIT,"exact candidate helper")
  cls.author=runpy.run_path(str(ROOT/"tools/hia_cold_archive_lz_branches.py"))
  cls.before=control.policy_source(inputs[control.AUTHOR],inputs)
  control.require(control.pin(cls.before.encode())["git_blob"]=="fc14affd404ab0138499dfd013b33031c31d6131","normal source predecessor")
  cls.after=cls.author["specialize_archive_lz_branches"](cls.before)
  control.require(control.pin(cls.after.encode())["git_blob"]=="57e86989060e41bfe2f76f2662542375ea1c6916","selected whole source")
 def pair(self):return ObservedWorkspace(self.before),ObservedWorkspace(self.after)
 def equal_pair(self,raw,remaining,expected,*,neighbor=b"\xa5"*8,pair=None):
  old,new=pair or self.pair()
  for item in (old,new):
   item.neighbor=neighbor;item.set_word(2056,remaining)
  self.assertEqual((old.decode(raw),new.decode(raw)),(expected,expected))
  self.assertEqual(old.state,new.state);self.assertEqual(old.output,new.output);self.assertEqual(old.request,new.request)
  self.assertEqual((old.decoded_reads,old.decoded_writes),(new.decoded_reads,new.decoded_writes))
  self.assertEqual(old.writes,new.writes)
  cursor=iter(old.input_calls)
  for current in new.input_calls:self.assertTrue(any(prior==current for prior in cursor),current)
  return old,new
 def test_complete_source_inverse_and_only_one_private_function_changes(self):
  self.assertEqual(self.author["restore_archive_lz_branches"](self.after),self.before)
  old={n.name:n for n in ast.parse(self.before).body};new={n.name:n for n in ast.parse(self.after).body}
  self.assertEqual(old.keys(),new.keys());self.assertEqual(len(old),45)
  self.assertEqual([name for name in old if dumped(old[name])!=dumped(new[name])],["archive_unpack_chunk"])
  names={n.func.id for n in ast.walk(new["archive_unpack_chunk"]) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name)}
  self.assertEqual(names,{"word_load","get","unpack_chunk","archive_validate_chunk_rle"})
  for name in ("journal_scan","journal_bytes","hashing","sealing","admission","archiving","unpack_chunk","unpack_chunk_rle","chunk_fingerprint"):
   self.assertEqual(dumped(old[name]),dumped(new[name]),name)
 def test_transform_rejects_changed_guards_entry_duplicate_or_second_application(self):
  replacements=(("length(w) != 4194304","length(w) != 8388608"),
   ("get(w, 2056) < size","get(w, 2056) <= size"),("amount < 8","amount < 7"),
   ("distance > out","distance >= out"),("payload != encoded - 32","payload > encoded - 32"),
   ("end - pos < 2","end - pos < 1"))
  for old,new in replacements:
   self.assertIn(old,self.before)
   with self.subTest(old=old),self.assertRaises(ValueError):
    self.author["specialize_archive_lz_branches"](self.before.replace(old,new))
  for text in (self.after,self.before+"\n"+self.author["BASELINE_VALIDATOR"]):
   with self.assertRaises(ValueError):self.author["specialize_archive_lz_branches"](text)
  with self.assertRaises(ValueError):
   self.author["restore_archive_lz_branches"](self.after.replace("amount < 8","amount < 7"))
 def test_every_u16_literal_amount_preserves_return_and_has_no_state_writes(self):
  old,new=self.pair()
  for item in (old,new):item.set_word(2056,65504)
  for amount in range(65536):
   raw=frame(struct.pack("<BH",0,amount)+b"\xff"*64,64)
   expected=64 if amount==64 else 0
   self.assertEqual((old.decode(raw),new.decode(raw)),(expected,expected),amount)
   self.assertEqual(old.input_calls,new.input_calls,amount)
   self.assertFalse(old.writes or new.writes,amount)
   self.assertEqual((old.decoded_reads,new.decoded_reads,old.decoded_writes,new.decoded_writes),(0,0,0,0))
  self.assertEqual(old.state,new.state);self.assertEqual(old.output,new.output)
 def test_every_u16_match_amount_preserves_return_and_has_no_state_writes(self):
  old,new=self.pair();prefix=literal(b"ABCDEFGH")
  for item in (old,new):item.set_word(2056,65504)
  for amount in range(65536):
   size=min(65504,8+amount);raw=frame(prefix+match(amount,8),size)
   expected=8+amount if 8<=amount<=65496 else 0
   self.assertEqual((old.decode(raw),new.decode(raw)),(expected,expected),amount)
   self.assertFalse(old.writes or new.writes,amount)
   self.assertEqual((old.decoded_reads,new.decoded_reads,old.decoded_writes,new.decoded_writes),(0,0,0,0))
   if amount>=8:self.assertEqual(len(old.token_words())-len(new.token_words()),1)
   else:self.assertEqual(old.input_calls,new.input_calls)
  self.assertEqual(old.state,new.state);self.assertEqual(old.output,new.output)
 def test_all_unknown_token_bytes_zero_amounts_and_distance_refusals(self):
  pair=self.pair();prefix=literal(b"ABCDEFGH")
  for token in range(2,256):
   for amount in (0,1,7,8,255,65535):
    raw=frame(prefix+struct.pack("<BHH",token,amount,8),64)
    old,new=pair
    for item in pair:item.set_word(2056,64)
    self.assertEqual((old.decode(raw),new.decode(raw)),(0,0),(token,amount))
    self.assertEqual(old.input_calls,new.input_calls);self.assertFalse(old.writes or new.writes)
  for body in (match(8,0),match(8,9),match(8,65535),match(7,1),struct.pack("<BH",1,8)+b"\x01"):
   self.equal_pair(frame(prefix+body,16),16,0,pair=pair)
  self.assertEqual(pair[0].state,pair[1].state)
 def test_five_six_seven_byte_match_tails_reuse_only_existing_distance_bits(self):
  pair=self.pair()
  for distance in (1,7,8,17,255,256,257,4097):
   seed=bytes((i*37+11)&255 for i in range(distance))
   for extra in (0,1,2):
    raw=frame(literal(seed)+match(257,distance)+b"\xfe"*extra,distance+257)
    for neighbor in (b"\0"*8,b"\xff"*8,bytes(range(8))):
     with self.subTest(distance=distance,extra=extra,neighbor=neighbor):
      old,new=self.equal_pair(raw,distance+257,distance+257 if extra==0 else 0,neighbor=neighbor,pair=pair)
      token=control.ENCODED+32+3+distance
      self.assertIn(("word",token+3,8),old.token_words())
      self.assertNotIn(("word",token+3,8),new.token_words())
      self.assertIn(("word",token,8),new.token_words())
 def test_fallback_minus_one_equal_plus_one_preserves_general_decoder(self):
  raw=frame(literal(b"ABCDEFGH")+match(48,8)+literal(b"12345678"),64)
  pair=self.pair()
  for remaining in (63,64,65):
   old,new=self.equal_pair(raw,remaining,64,pair=pair)
   if remaining<64:self.assertEqual(old.input_calls,new.input_calls);self.assertGreater(new.decoded_writes,0)
   else:self.assertEqual(new.decoded_writes,0)
 def test_raw_and_rle_modes_keep_complete_reads_writes_and_results(self):
  cases=[frame(b"12345678",8,mode=0),frame(struct.pack("<QQ",17,0x0807060504030201),64,mode=1),
         frame(struct.pack("<QQ",17,0xaaaaaaaaaaaaaaaa),64,mode=1)]
  pair=self.pair()
  for raw in cases:
   size=struct.unpack_from("<Q",raw,8)[0]
   for remaining in (size-1,size,size+1):
    old,new=self.equal_pair(raw,remaining,size,pair=pair)
    self.assertEqual(old.input_calls,new.input_calls)
 def test_invalid_headers_still_reject_before_any_token_read(self):
  valid=frame(literal(b"ABCDEFGH"),8)
  cases=[valid[:n] for n in (0,1,8,31,32)]
  for offset,value in ((0,0),(8,0),(8,65505),(16,0),(16,65535),(24,3)):
   raw=bytearray(valid);struct.pack_into("<Q",raw,offset,value);cases.append(bytes(raw))
  cases.append(frame(literal(b"ABCDEFGH"),8,magic=b"HIAQAZ01"))
  for raw in cases:
   old,new=self.equal_pair(raw,control.U64,0)
   self.assertEqual(old.input_calls,new.input_calls);self.assertEqual(new.token_words(),[])
 def test_scanner_first_refusal_still_finishes_74_before_parser(self):
  raw=frame(literal(b"ABCDEFGH")+struct.pack("<BH",2,8)+b"\0"*8,64)
  for phase in (503,507):
   old,new=self.pair()
   for item in (old,new):
    item.load(raw);item.set_word(2056,64);item.set_word(2032,128)
    if phase==507:
     item.set_word(2272,0);item.set_word(2280,len(raw));item.set_word(2256,64)
     fp=item.functions["chunk_fingerprint"](item.state,control.ENCODED,len(raw))
     item.functions["chunk_cache_store"](item.state,fp,0,len(raw))
    def forbidden(*args):raise AssertionError("invalid token reached journal parser")
    item.functions["journal_bytes"]=forbidden
    self.assertEqual(item.scan(phase),1)
    self.assertEqual(struct.unpack_from("<2Q",item.output),(60,74))
    self.assertEqual(item.get_word(2032),128);self.assertEqual(item.decoded_writes,0)
   self.assertEqual(old.state,new.state);self.assertEqual(old.output,new.output);self.assertEqual(old.request,new.request)
 def test_maximum_encoded_tail_preserves_full_workspace_neighbor_bytes(self):
  raw=frame(literal(b"X"*65496)+match(8,1),65504)
  self.assertEqual(len(raw),65536)
  for neighbor in (b"\0"*8,b"\xff"*8,b"ABCDEFGH"):
   old,new=self.equal_pair(raw,65504,65504,neighbor=neighbor)
   end=control.ENCODED+len(raw)
   self.assertIn(("word",end-2,8),old.input_calls)
   self.assertNotIn(("word",end-2,8),new.input_calls)
   self.assertIn(("word",end-5,8),new.input_calls)
   self.assertLess(end+6,len(new.state))
 def test_full_original_journal_samples_have_identical_results_and_observables(self):
  raw=control.source_bytes(ROOT/"REAL_CORPUS.json")
  self.assertEqual(control.pin(raw)["git_blob"],CORPUS_GIT)
  corpus=json.loads(raw);self.assertEqual(len(corpus["samples"]),32)
  pair=self.pair()
  for row in corpus["samples"]:
   encoded=base64.b64decode(row["base64"],validate=True)
   self.assertEqual(control.pin(encoded),row["encoded"])
   with self.subTest(journal=row["journal"],offset=row["physical_offset"]):
    old,new=self.equal_pair(encoded,row["decoded_size"],row["decoded_size"],pair=pair)
    self.assertEqual((new.decoded_reads,new.decoded_writes),(0,0))
 def test_original_document_lowering_changes_only_the_same_private_function(self):
  output=ROOT/"normal-pair-v2"
  old=json.loads((output/"original.json").read_bytes());new=json.loads((output/"candidate.json").read_bytes())
  self.assertEqual(old.keys(),new.keys())
  self.assertEqual(old["schema"],new["schema"]);self.assertEqual(old["module"],new["module"])
  self.assertEqual([a["name"] for a,b in zip(old["functions"],new["functions"]) if a!=b],["f44"])
  self.assertEqual(len(old["functions"]),45);self.assertEqual(len(new["functions"]),45)
  self.assertEqual(control.pin((output/"original.hepta").read_bytes())["git_blob"],"9e25e4121e0c444e3d552cf2112bff8a9b2678b5")
  self.assertEqual(control.pin((output/"candidate.hepta").read_bytes())["git_blob"],"e1fbdc0ed0fbbfc8cc7faf328194330401ed7467")
  self.assertEqual(sum(len(b["ops"]) for f in old["functions"] for b in f["blocks"]),3496)
  self.assertEqual(sum(len(b["ops"]) for f in new["functions"] for b in f["blocks"]),3489)

if __name__=="__main__":unittest.main(verbosity=2)
