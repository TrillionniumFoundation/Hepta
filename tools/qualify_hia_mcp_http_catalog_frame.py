"""Native differential of HTTP metadata producers with an omitted opaque catalog.

The legacy metadata reader stays byte-identical. Both producer versions are
compiled from their exact HIA sources by the four original native roots. The
observer forwards their complete produced frames to that existing HIA reader.
"""
from __future__ import annotations
import argparse
import ctypes
from hashlib import sha256
import json
import mmap
from pathlib import Path
import struct
import time

from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools.qualify_hia_mcp_request_history_seed import HistorySeeds
from tools.generate_hia_mcp_service_owner_common import C as SC, SLOT
from tools.generate_hia_mcp_http_common import C as HC

ROOT = Path(__file__).resolve().parents[1]
MASK = (1 << 64)-1
POST = 'examples/hia_bootstrap/mcp_http_post.hepta'
METADATA = 'examples/hia_bootstrap/mcp_http_metadata.hepta'
SDK = 'examples/hia_bootstrap/mcp_sdk_request.hepta'
BEFORE_SOURCE = {'bytes': 66227,
    'sha256': 'aa62610edc93737133d29e7036dac33cfd2548d35cc4bd675840f09c6b89aed7'}


def pin(raw):return {'bytes':len(raw),'sha256':sha256(raw).hexdigest()}


class Region:
    def __init__(self, size):
        self.size=size
        self.data=mmap.mmap(-1,size+64,flags=mmap.MAP_PRIVATE|mmap.MAP_ANONYMOUS,
                            prot=mmap.PROT_READ|mmap.PROT_WRITE)
        self.base=ctypes.addressof(ctypes.c_char.from_buffer(self.data))+32
        self.reset()
    def reset(self):
        self.data.madvise(mmap.MADV_DONTNEED)
        ctypes.memset(self.base-32,0xa5,32)
        ctypes.memset(self.base+self.size,0xa5,32)
    def put(self,at,value):struct.pack_into('<Q',self.data,32+at,value&MASK)
    def get(self,at):return struct.unpack_from('<Q',self.data,32+at)[0]
    def write(self,at,raw):
        assert 0<=at<=self.size and len(raw)<=self.size-at
        ctypes.memmove(self.base+at,raw,len(raw))
    def read(self,at,size):
        assert 0<=at<=self.size and 0<=size<=self.size-at
        return ctypes.string_at(self.base+at,size)
    def guards(self):
        assert ctypes.string_at(self.base-32,32)==ctypes.string_at(self.base+self.size,32)==b'\xa5'*32


class Pure:
    def __init__(self, image, capacity, workspace):
        self.code=NativeHiaJsonImage(image,sha256(image).hexdigest())
        self.output=Region(capacity);self.workspace=Region(workspace)
    def call(self,raw,*,capacity=None,workspace=None):
        self.output.reset();self.workspace.reset()
        src=ctypes.create_string_buffer(raw,max(1,len(raw)))
        cap=self.output.size if capacity is None else capacity
        work=self.workspace.size if workspace is None else workspace
        status=self.code._entry(src,len(raw),self.output.base,cap,self.workspace.base,work)
        self.output.guards();self.workspace.guards()
        return status,self.output.read(0,status) if status<=cap else b''


class Producer:
    def __init__(self,before,after):
        self.images=[NativeHiaJsonImage(raw,sha256(raw).hexdigest()) for raw in (before,after)]
        self.workspace=Region(SC['STATE_BYTES'])
        self.output=Region(64)
        self.empty=ctypes.create_string_buffer(1)
    def emit(self,index,mode,header,desc,body,sdk,catalog):
        w=self.workspace;w.reset();self.output.reset()
        for at,raw in [(HC['H_HEADER'],header),(HC['H_HEADER_DESC'],desc),
                       (HC['H_INPUT'],body),(HC['H_REQUEST_DESCRIPTOR'],sdk),
                       (SC['CATALOG_RAW'],catalog)]:w.write(at,raw)
        for at,value in [(0,0 if mode==0 else 3),(8,0),(HC['H_S_FOUND'],1),
                         (HC['CR_ROUTE'],1),(HC['CR_HEADER_N'],len(header)),
                         (HC['CR_BODY_N'],len(body)),
                         (SLOT['catalog'],SC['CATALOG_RAW']),(SLOT['catalog']+8,len(catalog))]:w.put(at,value)
        start=time.process_time_ns()
        status=self.images[index]._entry(self.empty,0,self.output.base,64,w.base,w.size)
        cpu=time.process_time_ns()-start
        w.guards();self.output.guards()
        assert status==5,status
        words=struct.unpack('<8Q',self.output.read(0,64))
        assert words[:2]==(HC['P_HTTP_METADATA'],HC['H_META_INPUT']),words
        assert words[3:7]==(HC['H_META_RESULT'],8388608,SC['PURE_WORK'],46137344),words
        assert w.get(0)==(1 if mode==0 else 4)
        return w.read(words[1],words[2]),cpu


def headers(fields):
    raw=bytearray(b'POST /mcp HTTP/1.1\r\n');rows=[]
    for name,value in fields:
        name=name.encode() if isinstance(name,str) else name
        value=value.encode() if isinstance(value,str) else value
        start=len(raw);raw.extend(name+b': ');at=len(raw);raw.extend(value+b'\r\n')
        rows.append((start,len(name),at,len(value)))
    raw.extend(b'\r\n')
    desc=bytearray(128+32*len(rows))
    struct.pack_into('<Q',desc,0,int.from_bytes(b'HIAHHR01','little'))
    struct.pack_into('<Q',desc,8,len(raw))
    struct.pack_into('<Q',desc,56,len(rows))
    for i,row in enumerate(rows):struct.pack_into('<4Q',desc,128+32*i,*row)
    return bytes(raw),bytes(desc)


def requests():
    base={'jsonrpc':'2.0','id':'complete-opaque-catalog-projection','method':'tools/call',
          'params':{'name':'usage_stats','arguments':{}}}
    result=[('usage',base),('initialize',{'jsonrpc':'2.0','id':1,'method':'initialize',
      'params':{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'native-control','version':'1'}}}),
      ('ready',{'jsonrpc':'2.0','method':'notifications/initialized'}),
      ('archive',dict(base,params={'name':'request_archive','arguments':{'limit':8}})),
      ('capabilities',dict(base,_meta={'io.modelcontextprotocol/protocolVersion':'2025-11-25',
                                     'io.modelcontextprotocol/clientCapabilities':{}})),
      ('malformed-meta',dict(base,_meta={'io.modelcontextprotocol/protocolVersion':7,
                                       'io.modelcontextprotocol/clientCapabilities':'bad'}))]
    return [(name,json.dumps(value,ensure_ascii=False,separators=(',',':')).encode()) for name,value in result]


def qualify(source,bootstrap,existing,before_source,output):
    output.mkdir(mode=0o700,parents=True,exist_ok=False)
    oldraw=(existing/'qualification.json').read_bytes();old=json.loads(oldraw)
    assert old['passed'] is True
    before=before_source.read_bytes();after=(source/POST).read_bytes()
    assert pin(before)==BEFORE_SOURCE, 'independent original producer fixture differs'
    prior_post=old['sources'][POST]
    if prior_post['source']==pin(before):
        selected_profile='before'
    elif prior_post['source']==pin(after):
        selected_profile='after'
    else:
        raise AssertionError('existing POST source matches neither exact selected producer')
    inputs={POST:{'before':pin(before),'after':pin(after)}}
    selected={}
    for relative in (METADATA,SDK):
        raw=(source/relative).read_bytes();part=old['sources'][relative]
        assert pin(raw)==part['source'],relative
        image=(existing/(Path(relative).stem+'.flat')).read_bytes()
        assert pin(image)==part['image'],relative
        selected[relative]=image;inputs[relative]=part
    catalog=(existing/'controller/HIA_AGENT_NATIVE_TOOL_CATALOG.json').read_bytes()
    controller=json.loads((existing/'controller/hia-controller.json').read_bytes())
    assert sha256(catalog).hexdigest()==controller['files']['HIA_AGENT_NATIVE_TOOL_CATALOG.json']
    report={'schema':'hepta.hia.http-metadata-catalog-projection-native.v1','passed':False,
            'whole_cold_qualified':False,'existing_selected_components':pin(oldraw),
            'existing_post_profile':selected_profile,
            'sources':inputs,'catalog':pin(catalog),'reader_byte_identical':True,
            'observer':pin(Path(__file__).read_bytes()),'checks':[]}
    seeds=HistorySeeds(source,bootstrap,output/'construction')
    try:
        before_flat=seeds.compile(before,'div-word')
        after_flat=seeds.compile(after,'div-word')
        selected_flat=before_flat if selected_profile=='before' else after_flat
        assert pin(selected_flat)==prior_post['image'], 'existing producer image differs'
        assert pin((existing/'mcp_http_post.flat').read_bytes())==prior_post['image']
        for name,raw in [('before.flat',before_flat),('after.flat',after_flat),
                         ('before.hepta',before),('after.hepta',after)]:
            (output/name).write_bytes(raw)
        report['producer_images']={'before':pin(before_flat),'after':pin(after_flat)}
        producer=Producer(before_flat,after_flat)
        metadata=Pure(selected[METADATA],8388608,46137344)
        sdk=Pure(selected[SDK],160,32768)
        variants=[('none',[]),('legacy',[('Mcp-Session-Id','01234567-89ab-cdef-0123-456789abcdef'),
                                        ('MCP-Protocol-Version','2025-11-25')]),
                  ('unsupported-version',[('MCP-Protocol-Version','1900-01-01')]),
                  ('duplicate-version',[('MCP-Protocol-Version','2025-11-25'),('MCP-Protocol-Version','2024-11-05')]),
                  ('method-name',[('Mcp-Method','tools/call'),('Mcp-Name','usage_stats')]),
                  ('bad-method',[('Mcp-Method','wrong'),('Mcp-Name','=?base64?@@@?=')]),
                  ('duplicate-method',[('Mcp-Method','tools/call'),('Mcp-Method','tools/call')]),
                  ('hundred-headers',[(f'x-test-{i}','opaque') for i in range(100)])]
        output_cases=output/'responses';output_cases.mkdir()
        prepared=[]
        for name,body in requests():
            status,descriptor=sdk.call(body);assert status==160,(name,status)
            for header_name,fields in variants:
                header,desc=headers(fields)
                prepared.append((name+'-'+header_name,header,desc,body,descriptor))
        # Exercise the original body size and header byte boundaries without
        # changing the checked reader or omitting any response bytes.
        body=json.dumps({'jsonrpc':'2.0','id':1,'method':'tools/call',
                         'params':{'name':'usage_stats','arguments':{'padding':''}}},separators=(',',':')).encode()
        body=body.replace(b'"padding":""',b'"padding":"'+b'x'*((4<<20)-len(body))+b'"')
        assert len(body)==4<<20
        status,descriptor=sdk.call(body);assert status==160,status
        header,desc=headers([]);prepared.append(('maximum-body',header,desc,body,descriptor))
        body=requests()[0][1];status,descriptor=sdk.call(body);assert status==160
        header,desc=headers([('x-pad','')])
        header,desc=headers([('x-pad','x'*(417792-len(header)))])
        assert len(header)==417792
        prepared.append(('maximum-header',header,desc,body,descriptor))
        base=None
        for label,header,desc,body,descriptor in prepared:
            for mode in (0,1):
                old_frame,_=producer.emit(0,mode,header,desc,body,descriptor,catalog)
                new_frame,_=producer.emit(1,mode,header,desc,body,descriptor,catalog)
                assert old_frame[:48]+struct.pack('<Q',0)+old_frame[56:-len(catalog)]==new_frame
                assert struct.unpack_from('<Q',new_frame,48)[0]==0
                left=metadata.call(old_frame);right=metadata.call(new_frame)
                assert left==right,(label,mode,left[0],right[0])
                assert 128<=left[0]<=8388608,(label,mode,left[0])
                stem=f'{len(report["checks"]):04d}-{label}-mode-{mode}'
                (output_cases/(stem+'.before.bin')).write_bytes(left[1])
                (output_cases/(stem+'.after.bin')).write_bytes(right[1])
                report['checks'].append({'case':stem,'passed':True,'status':left[0],
                                         'before_frame':pin(old_frame),'after_frame':pin(new_frame),
                                         'complete_response':pin(left[1])})
                if base is None:base=new_frame
        assert base is not None
        baseline=metadata.call(base)
        for size in (0,1,7,8,9,4096,len(catalog),8388608-len(base)):
            raw=bytearray(base);struct.pack_into('<Q',raw,48,size);raw=bytes(raw)+b'\xa6'*size
            answer=metadata.call(raw);assert answer==baseline,('reader opaque domain',size)
            report['checks'].append({'case':'existing-reader-opaque-catalog-'+str(size),'passed':True,'frame':pin(raw),'status':answer[0],'response':pin(answer[1])})
        malformed=[('empty',b''),('truncated',base[:-1]),('trailing',base+b'\0'),
                   ('whole-input-over-max',base+b'\0'*(8388609-len(base)))]
        for label,at,value in [('magic',0,0),('mode',8,3),('reserved',56,1),
                               ('head-byte-bound',16,417793),('descriptor-byte-bound',24,3329),
                               ('body-byte-bound',32,4194305),('sdk-width',40,159),
                               ('catalog-byte-bound',48,8388609)]:
            raw=bytearray(base);struct.pack_into('<Q',raw,at,value);malformed.append((label,bytes(raw)))
        for label,raw in malformed:
            status,answer=metadata.call(raw)
            assert status==4294967293 and not answer,(label,status)
            report['checks'].append({'case':'existing-reader-refuses-'+label,'passed':True,'status':status,'frame':pin(raw)})
        for label,kw in [('output-one-short',{'capacity':8388607}),('workspace-one-short',{'workspace':46137343})]:
            status,answer=metadata.call(base,**kw);assert status==4294967293 and not answer,(label,status)
            report['checks'].append({'case':'existing-reader-refuses-'+label,'passed':True,'status':status})
        # CPU observations cover only the actual native producer entry, excluding
        # Python fixture copies, result extraction and I/O. No timing assertion.
        label,header,desc,body,descriptor=prepared[0]
        samples=[]
        for index in range(80):
            order=(0,1) if index%2==0 else (1,0);row={}
            for which in order:
                _,elapsed=producer.emit(which,index%2,header,desc,body,descriptor,catalog)
                row['before' if which==0 else 'after']=elapsed
            samples.append(row)
        report['alternating_native_producer_cpu_ns']={'samples':samples,
          'before_total':sum(r['before'] for r in samples),'after_total':sum(r['after'] for r in samples)}
        assert (source/POST).read_bytes()==after
        for relative in (METADATA,SDK):assert pin((source/relative).read_bytes())==inputs[relative]['source']
        report.update(passed=True,passed_checks=len(report['checks']),source_pins_preserved=True)
    finally:
        seeds.save()
        (output/'qualification.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=ROOT)
    for name in ('bootstrap','existing','before-source','output'):parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    report=qualify(args.source.resolve(),args.bootstrap.resolve(),args.existing.resolve(),
                   args.before_source.resolve(),args.output.resolve())
    print(json.dumps({'passed':report['passed'],'checks':report['passed_checks'],
                      'cpu':report['alternating_native_producer_cpu_ns']}))


if __name__=='__main__':main()
