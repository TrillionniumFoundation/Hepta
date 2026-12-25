"""Independent exact byte-only readback of fresh W51 capture against prior W48 and standalone outputs."""
from pathlib import Path
import base64,gzip,hashlib,json
W=Path(__file__).resolve().parent;ROOT=W.parent;A=W/'actual-live-proof'
H=lambda b:hashlib.sha256(b).hexdigest()
raw=gzip.decompress((A/'ACTUAL-LIVE-CAPTURE.json.gz').read_bytes());r=json.loads(raw);report=json.loads((A/'REPORT.json').read_bytes());assert report['capture_raw_sha256']==H(raw);assert {k:v for k,v in report.items()if k!='capture_raw_sha256'}==r['report']
def decode(x):
    out={k:base64.b64decode(v['base64'],validate=True)for k,v in x['actual_byte_objects'].items()}
    assert all(H(b)==k and len(b)==x['actual_byte_objects'][k]['bytes']for k,b in out.items());return out
objects=decode(r);p=gzip.decompress((ROOT/'hia-wave48-native-transform-materialization-capture/ACTUAL-CAPTURE.json.gz').read_bytes());assert H(p)=='1074c404c80a1e7d40a4bf153cf3bd7ad1e0174bbca562d75ee1e969ed4a059f';prior=json.loads(p);old=decode(prior)
def obj(row,table):
    b=table[row['sha256']];assert len(b)==row['bytes'] and H(b)==row['sha256'];return b
assert r['graphs']==prior['graphs']
for k,row in r['graphs'].items():assert obj(row,objects)==obj(prior['graphs'][k],old)
assert gzip.decompress((A/'ACTUAL-FINAL-CORE.json.gz').read_bytes())==obj(r['graphs']['after_fold'],objects)
dirs={'liveness':('hia-wave50-liveness-materialization-prep','NATIVE-MATERIALIZATION.bin.gz','f626359c383ea211f8b378027f4002f44ff608a3607eaa0cc46bfbd973b175e0'),'forward':('hia-wave50-forward-materialization-prep','NATIVE-RECORDS.bin.gz','4fb29c6213760465f4cccd2d476907667702c52e9d125e1e7a2dfad2953a3c2c'),'fold':('hia-wave49-fold-materialization-prep','NATIVE-RECORDS.bin.gz','619774bacaedebf8c6dc9350d46fcc3437fc29aff3b62d1e72a357bbeef983da')}
counts={}
for role,(folder,artifact,joined_sha)in dirs.items():
    old_rows=prior['records'][role];sem=r['semantic_records'][role];material=r['materialization_records'][role];assert len(sem)==len(old_rows)==len(material)
    corpus=json.loads(gzip.decompress((ROOT/folder/'CORPUS.json.gz').read_bytes()))['rows'];assert len(corpus)>=len(material)
    joined=[];packets=[]
    for i,(s,b,m,c)in enumerate(zip(sem,old_rows,material,corpus)):
        assert s['ordinal']==b['ordinal']==m['ordinal']==i
        assert s['function']==b['function'] and s.get('block')==b.get('block') and s['native_return']==b['native_return']
        for key in ('frame','native_result','full_result_buffer','workspace'):
            assert s[key]==b[key] and obj(s[key],objects)==obj(b[key],old)
        packet=obj(m['packet'],objects);result=obj(m['actual_result'],objects)
        # Previous standalone packet/results compare only after actual W51 capture.
        want_packet=bytes.fromhex(c['packet_hex']) if role=='liveness' else base64.b64decode(c['packet'],validate=True)
        want_result=bytes.fromhex(c['expected_hex']) if role=='liveness' else base64.b64decode(c['expected'],validate=True)
        assert packet==want_packet and result==want_result and m['actual_status']==len(result)
        assert m['guards_exact'] and m['input_unchanged'] and m['workspace_unchanged'] and m['output_tail_exact']
        assert H(result+bytes([m['output_fill']])*(m['output_capacity']-len(result)))==m['full_output_sha256']
        assert H(bytes([m['workspace_fill']])*m['workspace_capacity'])==m['workspace_sha256']
        packets.append(packet);joined.append(result)
    actual=b''.join(joined);previous=gzip.decompress((ROOT/folder/'actual-proof'/artifact).read_bytes());assert actual==previous and H(actual)==joined_sha
    counts[role]={'semantic_calls':len(sem),'materializer_calls':len(material),'actual_materializer_packet_bytes':sum(map(len,packets)),'actual_result_bytes':len(actual),'actual_result_sha256':H(actual),'all_semantic_actual_bytes_exact_W48':True,'all_materializer_actual_bytes_exact_previous_standalone':True,'native_status_guards_padding_exact':True}
out={'status':'INDEPENDENT_EXACT_LIVE_CAPTURE_READBACK','actual_capture_raw_sha256':H(raw),'actual_capture_gzip_sha256':H((A/'ACTUAL-LIVE-CAPTURE.json.gz').read_bytes()),'actual_capture_objects':len(objects),'actual_unique_bytes_total':sum(map(len,objects.values())),'actual_graphs':r['graphs'],'stages':counts,'old_reference_replayed_as_selected':False,'independent_byte_readback_only_no_native_calls':True}
(W/'INDEPENDENT-READBACK.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(json.dumps(out,sort_keys=True))
